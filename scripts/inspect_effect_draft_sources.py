#!/usr/bin/env python3
"""Print source for the isolated, unintegrated DSP draft modules."""

from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SOURCES = (
    "include/tabletfx/effects/phaser.hpp",
    "src/effects/phaser.cpp",
    "tests/test_phaser.cpp",
    "include/tabletfx/effects/prime_drum_machine.hpp",
    "src/effects/prime_drum_machine.cpp",
    "tests/test_prime_drum_machine.cpp",
    "apps/prime_drum_machine_bench.cpp",
    "include/tabletfx/effects/loop_quantizer.hpp",
    "src/effects/loop_quantizer.cpp",
    "tests/test_loop_quantizer.cpp",
    "include/tabletfx/effects/studio_pan_delay.hpp",
    "src/effects/studio_pan_delay.cpp",
    "tests/test_studio_pan_delay.cpp",
    "apps/studio_pan_delay_bench.cpp",
)


def main() -> int:
    if sys.argv[1:] == ["--phaser-integration"]:
        return print_phaser_integration()
    requested = sys.argv[1:]
    sources = requested or list(SOURCES)
    unknown = [relative for relative in sources if relative not in SOURCES]
    if unknown:
        print("Refusing paths outside the inspection allowlist:")
        for relative in unknown:
            print(f"  {relative}")
        return 2
    missing = []
    for relative in sources:
        path = ROOT / relative
        print(f"===== {relative} =====")
        if not path.is_file():
            print("[missing]")
            missing.append(relative)
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            print(f"{number:5}: {line}")
    if missing:
        print("Missing draft files:")
        for relative in missing:
            print(f"  {relative}")
        return 1
    return 0


def print_phaser_integration() -> int:
    sources = (
        ("src/web/wasm_chain.cpp", ("configure_phaser", "tabletfx_configure_phaser")),
        ("web/audio-worklet.js", ("configurePhaser", "phaser")),
        ("web/app.js", ("function updatePhaser", "phaserStereo", "phaserMix")),
        ("web/index.html", ("phaser-mix", "phaser-stereo")),
    )
    missing = []
    for relative, markers in sources:
        path = ROOT / relative
        print(f"===== {relative} =====")
        if not path.is_file():
            print("[missing]")
            missing.append(relative)
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        selected = set()
        for index, line in enumerate(lines):
            if any(marker in line for marker in markers):
                selected.update(range(max(0, index - 4), min(len(lines), index + 16)))
        previous = -2
        for index in sorted(selected):
            if index > previous + 1:
                print("     …")
            print(f"{index + 1:5}: {lines[index]}")
            previous = index
    if missing:
        print("Missing integration files:")
        for relative in missing:
            print(f"  {relative}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
