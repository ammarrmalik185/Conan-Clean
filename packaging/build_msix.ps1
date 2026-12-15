<#
.SYNOPSIS  Builds ConanClean.exe with PyInstaller and packs it into an .msix.
.PARAMETER IdentityName   Package/Identity/Name from Partner Center (e.g. 12345Publisher.ConanClean)
.PARAMETER Publisher      Package/Identity/Publisher from Partner Center (e.g. CN=XXXXXXXX-XXXX-...)
.PARAMETER PublisherDisplayName  Publisher display name from Partner Center
.PARAMETER Version        4-part version, last part must be 0 for Store (e.g. 1.0.0.0)
.PARAMETER Sign           Self-sign for LOCAL testing only (Store submissions are signed by Microsoft)
#>
param(
  [string]$IdentityName = "ParadoXSoftware.ConanClean",
  [string]$Publisher = "CN=CEBC21D3-3E31-4AAD-B8E1-7267402882D7",
  [string]$PublisherDisplayName = "ParadoXSoftware",
  [string]$Version = "1.0.0.0",
  [switch]$Sign
)
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root

if (-not $Sign -and ($IdentityName -like "CHANGE_ME*" -or $Publisher -like "*CHANGE_ME*")) {
  throw "Pass the Identity values from Partner Center (Product management > Product identity)."
}

# 1. Assets + exe
python tools/make_icons.py
python -m pip install --quiet pyinstaller
python -m PyInstaller --noconfirm --clean --onedir --windowed --name ConanClean `
  --icon packaging/assets/icon.ico --add-data "packaging/assets/icon.ico;packaging/assets" run_app.py

# 2. Stage package layout
$stage = "build/msix"
Remove-Item $stage -Recurse -Force -ErrorAction SilentlyContinue
New-Item $stage -ItemType Directory | Out-Null
Copy-Item dist/ConanClean/* $stage -Recurse
New-Item "$stage/assets" -ItemType Directory -Force | Out-Null
Get-ChildItem packaging/assets -Exclude icon-1024.png | Copy-Item -Destination "$stage/assets"

$manifest = Get-Content packaging/AppxManifest.xml -Raw
$manifest = $manifest.Replace("{IDENTITY_NAME}", $IdentityName).Replace("{PUBLISHER}", $Publisher).
  Replace("{PUBLISHER_DISPLAY_NAME}", $PublisherDisplayName).Replace("{VERSION}", $Version)
if ($Sign) { $manifest = $manifest.Replace($IdentityName, "ConanClean.Dev") }
Set-Content "$stage/AppxManifest.xml" $manifest -Encoding utf8

# 3. Pack (needs the Windows 10/11 SDK)
$makeappx = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin" -Recurse -Filter makeappx.exe -ErrorAction SilentlyContinue |
  Where-Object FullName -like "*x64*" | Sort-Object FullName -Descending | Select-Object -First 1
if (-not $makeappx) { throw "makeappx.exe not found. Install the Windows SDK: winget install Microsoft.WindowsSDK.10.0.26100" }
New-Item dist -ItemType Directory -Force | Out-Null
$out = "dist/ConanClean_$Version`_x64.msix"
& $makeappx.FullName pack /d $stage /p $out /o
if ($LASTEXITCODE) { throw "makeappx failed" }

if ($Sign) {
  $cert = New-SelfSignedCertificate -Type Custom -Subject $Publisher -KeyUsage DigitalSignature `
    -FriendlyName "ConanClean Dev" -CertStoreLocation Cert:\CurrentUser\My `
    -TextExtension @("2.5.29.37={text}1.3.6.1.5.5.7.3.3", "2.5.29.19={text}")
  $signtool = Join-Path (Split-Path $makeappx.FullName) signtool.exe
  & $signtool sign /fd SHA256 /a /sha1 $cert.Thumbprint $out
  Write-Host "Signed with a dev cert. Trust it (Cert:\LocalMachine\TrustedPeople) to install locally."
}
Write-Host "Built $out"
