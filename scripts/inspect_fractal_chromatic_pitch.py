#!/usr/bin/env python3
"""Print the isolated Fractal chromatic-pitch core and test sources."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "include/tabletfx/effects/fractal_chromatic_harmonizer.hpp",
    "src/effects/fractal_chromatic_harmonizer.cpp",
    "tests/test_fractal_chromatic_harmonizer.cpp",
)
WIRING_FILES = (
    "web/app.js",
    "web/index.html",
    "src/web/wasm_chain.cpp",
    "CMakeLists.txt",
    "make/effects.mk",
    "scripts/run_cmake.py",
    "research-state.json",
)
WIRE_TERMS = (
    "fractalchromaticharmonizercontrols",
    "fractal-chromatic-harmonizer",
    "fractalchromaticharmonizer",
    "porta-box424",
    "prime-eleven-reverb",
    "fractal_chromatic_pitch",
    "fractal-chromatic-pitch",
    "Line 6 Helix Stadium PortaBox 424 Inspired project-authored distortion",
)
DOC_FILES = (
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
)


def main() -> None:
    for name in FILES:
        path = ROOT / name
        print(f"===== {name} =====")
        if not path.exists():
            print("<missing>")
            continue
        print(path.read_text(encoding="utf-8"), end="")

    for name in WIRING_FILES:
        path = ROOT / name
        print(f"===== existing wiring matches: {name} =====")
        if not path.exists():
            print("<missing>")
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        terms = (
            ("Line 6 Helix Stadium PortaBox 424 Inspired project-authored distortion",)
            if name == "research-state.json"
            else WIRE_TERMS
        )
        matched = [
            index
            for index, line in enumerate(lines)
            if any(term.casefold() in line.casefold() for term in terms)
        ]
        if not matched:
            print("<no matching lines>")
            continue
        emitted: set[int] = set()
        for index in matched:
            start = max(0, index - 4)
            end = min(len(lines), index + 5)
            for current in range(start, end):
                if current not in emitted:
                    print(f"{current + 1}: {lines[current]}")
                    emitted.add(current)
            print("...")

    for name in DOC_FILES:
        path = ROOT / name
        print(f"===== document headings: {name} =====")
        if not path.exists():
            print("<missing>")
            continue
        for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.startswith("#"):
                print(f"{line_number}: {line}")


if __name__ == "__main__":
    main()
