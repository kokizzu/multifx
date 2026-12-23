#!/usr/bin/env python3
"""Show PortaBox-related diff hunks without touching Git's staging index."""

from __future__ import annotations

import subprocess
import sys


PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "Makefile",
    "apps/porta_box424_bench.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/porta_box424.hpp",
    "make/effects.mk",
    "make/publish.mk",
    "research-state.json",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects.cpp",
    "src/effects/porta_box424.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_porta_box424.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
MARKERS = (
    "porta_box424", "porta-box424", "PortaBox 424", "PortaBox424",
    "PortaBox 424 browser", "porta-box424-effect",
)


def main() -> None:
    paths = tuple(sys.argv[1:]) or PATHS
    for path in paths:
        result = subprocess.run(
            ["git", "diff", "--no-ext-diff", "--unified=0", "HEAD", "--", path],
            check=True,
            capture_output=True,
            text=True,
        )
        diff_lines = result.stdout.splitlines()
        active = False
        section: list[str] = []
        sections: list[list[str]] = []
        for line in diff_lines:
            if line.startswith("@@ "):
                if section:
                    sections.append(section)
                section = [line]
                active = False
            elif line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
                section.append(line)
                if any(marker in line for marker in MARKERS):
                    active = True
            elif section:
                section.append(line)
        if section:
            sections.append(section)
        relevant = [
            lines for lines in sections
            if any(any(marker in line for marker in MARKERS) for line in lines)
        ]
        if relevant:
            print(f"===== {path} =====")
            for lines in relevant:
                print("\n".join(lines))
    print("===== untracked PortaBox files =====")
    for path in (
        "apps/porta_box424_bench.cpp",
        "include/tabletfx/effects/porta_box424.hpp",
        "src/effects/porta_box424.cpp",
        "tests/test_porta_box424.cpp",
    ):
        result = subprocess.run(
            ["git", "status", "--short", "--", path],
            check=True,
            capture_output=True,
            text=True,
        )
        if result.stdout.strip():
            print(result.stdout.rstrip())


if __name__ == "__main__":
    main()
