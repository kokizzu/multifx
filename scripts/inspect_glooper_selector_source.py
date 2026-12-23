#!/usr/bin/env python3
"""Print concise source excerpts for standalone drive effects."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
for relative in (
    "include/tabletfx/effects/three_stage_distortion.hpp",
    "src/effects/three_stage_distortion.cpp",
    "tests/test_three_stage_distortion.cpp",
    "include/tabletfx/effects/muff_fuzz.hpp",
    "src/effects/muff_fuzz.cpp",
):
    path = ROOT / relative
    if path.exists():
        print(f"--- {relative} ---")
        print("\n".join(path.read_text(encoding="utf-8").splitlines()[:180]))

print("--- Glooper integration anchors ---")
for relative in (
    "include/tabletfx/effects.hpp",
    "src/effects.cpp",
    "CMakeLists.txt",
    "make/effects.mk",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/web/wasm_chain.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
):
    path = ROOT / relative
    if not path.exists():
        continue
    lines = path.read_text(encoding="utf-8").splitlines()
    indexes = [i for i, line in enumerate(lines) if "glooper" in line.lower()]
    if not indexes:
        continue
    print(f"--- {relative} ---")
    wanted = set()
    for index in indexes[:8]:
        wanted.update(range(max(0, index - 2), min(len(lines), index + 3)))
    for index in sorted(wanted):
        print(f"{index + 1}: {lines[index]}")

print("--- Muff Fuzz integration anchors ---")
for relative in ("include/tabletfx/effects.hpp", "src/effects.cpp", "CMakeLists.txt", "make/effects.mk"):
    path = ROOT / relative
    if not path.exists():
        continue
    lines = path.read_text(encoding="utf-8").splitlines()
    indexes = [i for i, line in enumerate(lines) if "muff_fuzz" in line.lower() or "MuffFuzz" in line]
    if indexes:
        print(f"--- {relative} ---")
        wanted = set()
        for index in indexes:
            wanted.update(range(max(0, index - 3), min(len(lines), index + 4)))
        for index in sorted(wanted):
            print(f"{index + 1}: {lines[index]}")
