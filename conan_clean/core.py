"""Conan cache analysis and removal logic (no UI, no prompts)."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from typing import Callable, Iterable

# Hide the console window that would otherwise flash for each conan call
# when running as a windowed (GUI) app on Windows.
_CREATIONFLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0


class ConanError(RuntimeError):
    pass


def _run(args: list[str]) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            ["conan", *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            creationflags=_CREATIONFLAGS,
        )
    except FileNotFoundError as e:
        raise ConanError(
            "Conan was not found. Install Conan 2.x and make sure it is on your PATH."
        ) from e


def conan_version() -> str | None:
    try:
        r = _run(["--version"])
    except ConanError:
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def list_cache() -> list[str]:
    """Return all `name/version[@user/channel]` references in the local cache."""
    r = _run(["list", "*/*", "--format=json"])
    if r.returncode != 0:
        raise ConanError(f"conan list failed: {r.stderr.strip()}")
    try:
        data = json.loads(r.stdout)
    except json.JSONDecodeError as e:
        raise ConanError("Could not parse Conan output. Is this Conan 2.x?") from e
    return [k for k in data.get("Local Cache", {}) if "/" in k]


def _natural_key(ref: str):
    ver = ref.split("/")[1].split("@")[0]
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", ver)]


def analyze_latest(refs: Iterable[str] | None = None) -> dict:
    """Keep the newest version of every package; flag the rest for deletion."""
    refs = list(refs) if refs is not None else list_cache()
    groups: dict[str, list[str]] = defaultdict(list)
    for ref in refs:
        groups[ref.split("/")[0]].append(ref)

    keep, delete = [], []
    for group in groups.values():
        ordered = sorted(group, key=_natural_key)
        keep.append(ordered[-1])
        delete.extend(ordered[:-1])
    return _result(keep, delete, total=len(groups))


_REQUIRES_RE = re.compile(r"""self\.requires\s*\(\s*["']([^"']+)["']""")


def project_requirements(project_dir: str) -> set[str]:
    conanfile = os.path.join(project_dir, "conanfile.py")
    if not os.path.isfile(conanfile):
        raise ConanError(f"No conanfile.py found in {project_dir}")

    required: set[str] = set()

    # Graph evaluation (resolved dependencies, including transitive ones).
    r = _run(["graph", "info", project_dir, "--format=json"])
    if r.returncode == 0:
        try:
            data = json.loads(r.stdout)
            nodes = data.get("graph", data).get("nodes", {})
            for node in nodes.values():
                ref = node.get("ref")
                if ref and ref != "conanfile.py":
                    required.add(ref)
        except (json.JSONDecodeError, AttributeError):
            pass

    # Static scan, so references inside every if/else branch are protected too.
    with open(conanfile, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line.startswith("#"):
                continue
            m = _REQUIRES_RE.search(line)
            if m:
                required.add(m.group(1).strip())

    if not required:
        raise ConanError("Could not identify any requirements in conanfile.py.")
    return required


def _matches(cache_ref: str, required: set[str]) -> bool:
    """Cache refs may carry a revision/user suffix; match on exact or name/version."""
    if cache_ref in required:
        return True
    return any("@" not in req and req == cache_ref.split("@")[0] for req in required)


def analyze_project(project_dir: str, refs: Iterable[str] | None = None) -> dict:
    """Keep only what the project needs; flag everything else for deletion."""
    required = project_requirements(project_dir)
    refs = list(refs) if refs is not None else list_cache()
    keep = [r for r in refs if _matches(r, required)]
    delete = [r for r in refs if not _matches(r, required)]
    return _result(keep, delete, total=len(refs))


def _result(keep: list[str], delete: list[str], total: int) -> dict:
    return {
        "summary": {
            "total_scanned": total,
            "count_to_keep": len(keep),
            "count_to_delete": len(delete),
        },
        "keep_list_latest_versions": sorted(keep),
        "delete_list_older_versions": sorted(delete),
    }


def remove_packages(
    refs: Iterable[str],
    progress: Callable[[str, bool, str], None] | None = None,
    cancelled: Callable[[], bool] | None = None,
) -> tuple[int, int]:
    """Remove references via `conan remove`. Returns (succeeded, failed)."""
    ok = failed = 0
    for ref in refs:
        if cancelled and cancelled():
            break
        r = _run(["remove", ref, "-c"])
        good = r.returncode == 0
        ok += good
        failed += not good
        if progress:
            progress(ref, good, "" if good else r.stderr.strip())
    return ok, failed
