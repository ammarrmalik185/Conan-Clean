# Microsoft Store listing (copy into Partner Center)

**Name:** Conan Clean
**Category:** Developer tools
**Short description (≤100 chars):** Free up disk space by safely pruning old and unused packages from your Conan 2.x cache.

**Description:**
Conan's local cache grows with every version you ever installed. Conan Clean shows you exactly what can go, lets you protect anything you want to keep, then removes the rest.

• Keep newest only – keeps the latest version of every package, flags older ones
• Project mode – keeps only what a chosen conanfile.py needs (including transitive dependencies and every conditional branch), flags everything else
• Review before deleting – protect individual packages, export the list as JSON
• Progress and cancel while cleaning
• Fully offline, no telemetry

Requires Conan 2.x installed and available on your PATH.

**Keywords:** conan, c++, package manager, cache, cleanup, disk space, developer
**Privacy policy URL:** host PRIVACY.md publicly (e.g. GitHub Pages / raw GitHub URL) and paste the link
**Screenshots:** at least 1 (1366x768+). Generated in packaging/store/ (1600x900) by `python tools/make_screenshots.py`.
**Store logo (1:1):** packaging/assets/icon-1024.png (Store accepts 300x300 up to 2400x2400; use this one)

## Certification notes (paste in "Notes for certification")
The app declares runFullTrust because it launches the user's installed `conan` CLI and modifies the user's Conan cache directory (~/.conan2), which lives outside the app container. To test: install Conan 2.x (pip install conan), run `conan install --requires=zlib/1.3.1 --build=missing` for a couple of versions, then open the app and click "Analyze cache". Without Conan installed the app shows a clear "Conan not found" message.

## Partner Center checklist
1. Reserve the name "Conan Clean" (Apps and games > New product > MSIX or PWA app).
2. Product management > Product identity: copy Package/Identity/Name, Publisher, Publisher display name into the build command.
3. Age rating questionnaire (no objectionable content → 3+). Pricing: free or paid.
4. Build, then upload dist/ConanClean_1.0.0.0_x64.msix:
   `./packaging/build_msix.ps1 -IdentityName "<Name>" -Publisher "<CN=...>" -PublisherDisplayName "<Name>"`
5. Submit. The Store signs the package; no certificate purchase needed.
