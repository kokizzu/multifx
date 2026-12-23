#!/usr/bin/env python3
"""Print focused integration context for the active authored-effect drafts."""

from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CRYSTAL_FILES = (
    "include/tabletfx/effects/crystal_echoes.hpp",
    "src/effects/crystal_echoes.cpp",
    "tests/test_crystal_echoes.cpp",
    "apps/crystal_echoes_bench.cpp",
)
OTHER_DRAFT_FILES = (
    "include/tabletfx/effects/crisscross_delay.hpp",
    "src/effects/crisscross_delay.cpp",
    "tests/test_crisscross_delay.cpp",
    "apps/crisscross_delay_bench.cpp",
    "include/tabletfx/effects/multiband_compressor.hpp",
    "src/effects/multiband_compressor.cpp",
    "tests/test_multiband_compressor.cpp",
    "apps/multiband_compressor_bench.cpp",
)
REGISTRY_FILES = (
    "CMakeLists.txt",
    "include/tabletfx/effects.hpp",
    "src/effects.cpp",
    "make/effects.mk",
    "scripts/run_cmake.py",
)
WASM_FILES = ("src/web/wasm_chain.cpp",)
WEB_SCRIPT_FILES = ("scripts/web.py",)
APP_FILES = ("web/app.js",)
WORKLET_FILES = ("web/audio-worklet.js",)
HTML_FILES = ("web/index.html",)
DOC_FILES = (
    "EFFECTS_MATRIX.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "RESEARCH.md",
    "research-state.json",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
TERMS = (
    "crystal_echoes",
    "crystal echoes",
    "crystal-echoes",
    "heliosphere",
    "heliospheredelay",
    "dynamic_bloom",
    "dynamicbloom",
    "dynamic bloom",
    "dynamic-bloom",
    "crisscross_delay",
    "crisscrossdelay",
    "crisscross delay",
    "crisscross-delay",
    "multiband_compressor",
    "multibandcompressor",
    "three-band compressor",
    "test_filter",
    "test-target",
    "test-delay-unit",
    "def test",
    "choices=",
    "add_argument",
)
RADIUS = 3
FULL_FILES = {
    "include/tabletfx/effects/crystal_echoes.hpp",
    "src/effects/crystal_echoes.cpp",
    "tests/test_crystal_echoes.cpp",
    "apps/crystal_echoes_bench.cpp",
}
GROUPS = {
    "core": CRYSTAL_FILES + REGISTRY_FILES,
    "crystal": CRYSTAL_FILES,
    "registry": REGISTRY_FILES,
    "wasm": WASM_FILES,
    "webscript": WEB_SCRIPT_FILES,
    "app": APP_FILES,
    "app-dynamic": APP_FILES,
    "worklet": WORKLET_FILES,
    "html": HTML_FILES,
    "html-control": HTML_FILES,
    "other-drafts": OTHER_DRAFT_FILES,
    "docs": DOC_FILES,
}


def main() -> int:
    group = sys.argv[1] if len(sys.argv) > 1 else "all"
    files = GROUPS.get(
        group,
        CRYSTAL_FILES + OTHER_DRAFT_FILES + REGISTRY_FILES + WASM_FILES +
        WEB_SCRIPT_FILES + APP_FILES + WORKLET_FILES + HTML_FILES + DOC_FILES,
    )
    if group == "app-dynamic":
        path = ROOT / "web/app.js"
        lines = path.read_text(encoding="utf-8").splitlines()
        start = next(
            (i for i, line in enumerate(lines)
             if line.startswith("async function runDynamicBloomBrowserSmokeTest")),
            None,
        )
        if start is None:
            raise SystemExit("Dynamic Bloom browser smoke function was not found")
        end = next(
            (i for i in range(start + 1, len(lines))
             if lines[i].startswith("async function ")),
            len(lines),
        )
        print("===== web/app.js · Dynamic Bloom smoke reference =====")
        for index in range(start, end):
            print(f"{index + 1:5}: {lines[index]}")
        return 0
    if group == "crystal-kernel":
        path = ROOT / "src/effects/crystal_echoes.cpp"
        lines = path.read_text(encoding="utf-8").splitlines()
        start = next(
            (i for i, line in enumerate(lines)
             if "CrystalEchoes::process_voice" in line),
            None,
        )
        if start is None:
            raise SystemExit("Crystal Echoes voice processor was not found")
        end = next(
            (i for i in range(start + 1, len(lines))
             if lines[i].startswith("void CrystalEchoes::")),
            min(len(lines), start + 120),
        )
        print("===== src/effects/crystal_echoes.cpp · process_voice =====")
        for index in range(max(0, start - 18), end):
            print(f"{index + 1:5}: {lines[index]}")
        return 0
    if group == "html-control":
        path = ROOT / "web/index.html"
        lines = path.read_text(encoding="utf-8").splitlines()
        start = next(
            (i for i, line in enumerate(lines)
             if 'aria-label="Dynamic Bloom Reverb controls"' in line),
            None,
        )
        if start is None:
            raise SystemExit("Dynamic Bloom control group was not found")
        end = next(
            (i for i in range(start + 1, len(lines))
             if '<div class="effect-parameter-group"' in lines[i]),
            len(lines),
        )
        print("===== web/index.html · Dynamic Bloom control group =====")
        for index in range(start, end):
            print(f"{index + 1:5}: {lines[index]}")
        return 0
    for relative in files:
        path = ROOT / relative
        if not path.is_file():
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        if relative in FULL_FILES:
            print(f"===== {relative} =====")
            for index, line in enumerate(lines):
                print(f"{index + 1:5}: {line}")
            continue
        selected: set[int] = set()
        for index, line in enumerate(lines):
            lowered = line.casefold()
            if any(term in lowered for term in TERMS):
                radius = 14 if relative == "web/index.html" else 7 if relative == "web/audio-worklet.js" else RADIUS
                selected.update(
                    range(max(0, index - radius), min(len(lines), index + radius + 1))
                )
        if not selected:
            continue
        print(f"===== {relative} =====")
        previous = -2
        for index in sorted(selected):
            if index > previous + 1:
                print("...")
            print(f"{index + 1:5}: {lines[index]}")
            previous = index
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
