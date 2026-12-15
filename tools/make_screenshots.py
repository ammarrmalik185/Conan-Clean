"""Generate Microsoft Store screenshots of the real UI using a fake Conan cache.

Usage: python tools/make_screenshots.py   (Windows only; needs Pillow)
Output: packaging/store/screenshot-*.png (1600x900, 16:9)

Nothing touches a real Conan cache: core.* is patched with demo data.
"""
from __future__ import annotations

import ctypes
import os
import sys
import time
from ctypes import wintypes

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "packaging", "store")
W, H = 1600, 900

from PIL import ImageGrab  # noqa: E402

from conan_clean import app as appmod  # noqa: E402
from conan_clean import core  # noqa: E402

CACHE = """
zlib/1.2.11 zlib/1.2.13 zlib/1.3.1
openssl/1.1.1w openssl/3.0.13 openssl/3.2.1 openssl/3.3.2
boost/1.78.0 boost/1.81.0 boost/1.83.0 boost/1.85.0
fmt/8.1.1 fmt/9.1.0 fmt/10.2.1 fmt/11.0.2
spdlog/1.9.2 spdlog/1.12.0 spdlog/1.14.1
protobuf/3.21.12 protobuf/4.25.3
grpc/1.48.4 grpc/1.54.3 grpc/1.62.0
gtest/1.11.0 gtest/1.13.0 gtest/1.14.0
nlohmann_json/3.10.5 nlohmann_json/3.11.2 nlohmann_json/3.11.3
sqlite3/3.40.1 sqlite3/3.45.0
libcurl/7.88.1 libcurl/8.5.0 libcurl/8.7.1
catch2/2.13.10 catch2/3.4.0 catch2/3.5.4
eigen/3.3.9 eigen/3.4.0
opencv/4.5.5 opencv/4.8.1
benchmark/1.7.1 benchmark/1.8.3
abseil/20220623.1 abseil/20230802.1
cli11/2.3.2 cli11/2.4.1
""".split()

PROJECT_REQS = {"zlib/1.3.1", "openssl/3.3.2", "fmt/11.0.2", "spdlog/1.14.1",
                "gtest/1.14.0", "nlohmann_json/3.11.3", "libcurl/8.7.1"}


def fake_remove(refs, progress=None, cancelled=None):
    ok = 0
    for r in refs:
        if cancelled and cancelled():
            break
        time.sleep(0.12)
        ok += 1
        if progress:
            progress(r, True, "")
    return ok, 0


core.conan_version = lambda: "Conan version 2.9.2"
core.list_cache = lambda: list(CACHE)
core.project_requirements = lambda _d: set(PROJECT_REQS)
core.remove_packages = fake_remove
appmod.messagebox.askyesno = lambda *a, **k: True
appmod.messagebox.showinfo = lambda *a, **k: None


def window_rect(app) -> tuple[int, int, int, int]:
    hwnd = ctypes.windll.user32.GetParent(app.winfo_id()) or app.winfo_id()
    r = wintypes.RECT()
    # DWMWA_EXTENDED_FRAME_BOUNDS = 9 (excludes the invisible resize shadow)
    ctypes.windll.dwmapi.DwmGetWindowAttribute(
        hwnd, 9, ctypes.byref(r), ctypes.sizeof(r))
    return r.left, r.top, r.right, r.bottom


def pump(app, secs: float) -> None:
    end = time.time() + secs
    while time.time() < end:
        app.update()
        time.sleep(0.01)


def shot(app, name: str) -> None:
    pump(app, 0.4)
    app.lift()
    app.attributes("-topmost", True)
    pump(app, 0.3)
    img = ImageGrab.grab(bbox=window_rect(app), all_screens=True).convert("RGB")
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    img.save(path)
    print(f"{name}: {img.size[0]}x{img.size[1]}")


def main() -> None:
    proj = r"C:\Projects\MyGame"  # display only; core is patched

    app = appmod.App()
    app.geometry(f"{W - 2}x{H - 32}+300+120")  # frame adds ~2x32px chrome
    app.focus_force()
    pump(app, 1.2)
    app.update_idletasks()

    # 1. first launch
    shot(app, "screenshot-1-start.png")

    # 2. latest-version cleanup analysed
    app._analyze()
    pump(app, 1.0)
    app.tree.selection_set(app.tree.get_children()[3:6])
    shot(app, "screenshot-2-review.png")

    # 3. filtering
    app.tree.selection_remove(app.tree.selection())
    app.filter_entry.focus_force()
    app.filter_entry.delete(0, "end")
    app.filter_entry.insert(0, "boost")
    app.filter_var.set("boost")
    shot(app, "screenshot-3-filter.png")

    # 4. project mode
    app.filter_var.set("")
    app.mode.set("project")
    app.project_dir.set(proj)
    app._mode_changed()
    app._analyze()
    pump(app, 1.0)
    shot(app, "screenshot-4-project.png")

    # 5. deleting with progress
    app.mode.set("latest")
    app.project_dir.set("")
    app._mode_changed()
    app._analyze()
    pump(app, 1.0)
    app._delete()
    pump(app, 2.2)
    shot(app, "screenshot-5-cleaning.png")
    app.cancel.set()
    pump(app, 0.5)
    app.destroy()


if __name__ == "__main__":
    main()
