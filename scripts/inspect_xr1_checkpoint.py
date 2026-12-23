#!/usr/bin/env python3
"""Inspect current C++ versus Goose DSP benchmark wiring and source inputs."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    print(f"Full goal prompt available: {(Path('/tmp') / 'TabletFX_Full_Goal_Prompt.md').is_file()}")
    for relative in ("make/performance.mk", "make/effects.mk", "make/research.mk", "Makefile", "CMakeLists.txt"):
        path = ROOT / relative
        print(f"--- {relative}: benchmark-related wiring ---")
        if not path.is_file():
            print("(missing)")
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            lowered = line.lower()
            if any(term in lowered for term in ("language-dsp", "language_dsp", "goose-host", "goose_host", "bench-goose", "benchmark_language")):
                print(f"{number}: {line}")
    for relative in (
        "scripts/benchmark_language_dsp.py",
        "scripts/test_goose_host_bridge.py",
        "benchmarks/language_dsp_cpp.cpp",
        "benchmarks/language_dsp_goose.goose",
        "benchmarks/fractal_sweep_delay_goose_host.cpp",
        "benchmarks/goose_host_bridge.goose",
        "benchmarks/goose_host_bridge_native.cpp",
        "benchmarks/goose_host_bridge_wasm.cpp",
        "benchmarks/goose_host_bridge_windows.cpp",
    ):
        path = ROOT / relative
        print(f"--- {relative} ---")
        if not path.is_file():
            print("(missing)")
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines[:100], 1):
            print(f"{number}: {line}")
        if len(lines) > 100:
            print(f"... ({len(lines)} total lines)")
    for relative in (
        "DSP_PERFORMANCE_REQUIREMENTS.md",
        "LATENCY_AND_QUALITY.md",
        "IMPLEMENTATION_CHECKLIST.md",
        "research-state.json",
    ):
        path = ROOT / relative
        print(f"--- {relative}: language benchmark references ---")
        if not path.is_file():
            print("(missing)")
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        found = False
        for number, line in enumerate(lines, 1):
            lowered = line.casefold()
            if "goose" in lowered and ("c++" in lowered or "language" in lowered or "dsp" in lowered):
                print(f"{number}: {line}")
                found = True
        if not found:
            print("(no matching reference)")
    for relative, first, last in (
        ("DSP_PERFORMANCE_REQUIREMENTS.md", 80, 165),
        ("scripts/benchmark_language_dsp.py", 90, 260),
    ):
        path = ROOT / relative
        print(f"--- {relative}:{first}-{last} ---")
        if not path.is_file():
            print("(missing)")
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        for number in range(first, min(last, len(lines)) + 1):
            print(f"{number}: {lines[number - 1]}")


if __name__ == "__main__":
    main()
