#!/usr/bin/env python3
"""List only XR1 Wow Flutter changed lines from mixed publication files."""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATHS = ()
COUNT_PATHS = (
    "apps/xr1_wow_flutter_bench.cpp",
    "include/tabletfx/effects/xr1_wow_flutter.hpp",
    "make/xr1_wow_flutter.mk",
    "make/xr1_wow_flutter_browser.mk",
    "scripts/verify_xr1_wow_flutter.py",
    "src/effects/xr1_wow_flutter.cpp",
    "tests/test_xr1_wow_flutter.cpp",
)


def main() -> int:
    result = subprocess.run(
        ["git", "diff", "--no-ext-diff", "--unified=0", "HEAD", "--", *PATHS],
        cwd=ROOT, check=True, text=True, stdout=subprocess.PIPE,
    )
    base = subprocess.run(
        ["git", "show", "HEAD:web/app.js"], cwd=ROOT, check=True,
        text=True, stdout=subprocess.PIPE,
    ).stdout.splitlines()
    for index, line in enumerate(base):
        if any(term in line for term in (
            "focusedEffectOnly", "expectedEffectIds", "multibandCompressorFocusedOnly",
            "EFFECT_NAMES.length !==",
        )):
            print(f"HEAD:web/app.js:{index + 1}: {line}")
    for relative in COUNT_PATHS:
        lines = (ROOT / relative).read_text(encoding="utf-8").splitlines()
        print(f"{relative}: {len(lines)} lines; first={lines[0]!r}; last={lines[-1]!r}")
    if not PATHS:
        return 0
    path = hunk = ""
    changed: list[str] = []

    def emit() -> None:
        if any("xr1" in line.lower() or "wow flutter" in line.lower() or "wowflutter" in line.lower()
               for line in changed):
            print(path)
            print(hunk)
            for line in changed:
                print(line)

    for line in result.stdout.splitlines():
        if line.startswith("diff --git "):
            emit()
            path, hunk, changed = line, "", []
        elif line.startswith("@@"):
            emit()
            hunk, changed = line, []
        elif line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
            changed.append(line)
    emit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
