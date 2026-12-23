#!/usr/bin/env python3
"""Print the current flagship-audit sections without dumping entire docs."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
)


def main() -> None:
    for name in FILES:
        path = ROOT / name
        print(f"===== {name}: current flagship/PortaBox sections =====")
        lines = path.read_text(encoding="utf-8").splitlines()
        if name == "research-state.json":
            marker = "Line 6 Helix Stadium PortaBox 424 Inspired project-authored distortion"
            start = next((i for i, line in enumerate(lines) if marker in line), None)
            if start is None:
                print("<PortaBox checkpoint not found>")
                continue
            end = next(
                (i for i in range(start + 1, len(lines)) if '"name":' in lines[i]),
                min(len(lines), start + 60),
            )
            for index in range(max(0, start - 2), end + 1):
                print(f"{index + 1}: {lines[index]}")
            continue
        sections = [
            index
            for index, line in enumerate(lines)
            if line.startswith("#")
            and (
                "six-model effect audit and implementation checklist" in line.casefold()
                or "six-model flagship effects checklist" in line.casefold()
                or "line 6 helix stadium xl — portabox 424 inspired" in line.casefold()
            )
        ]
        if not sections:
            print("<no matching heading>")
        for section_index, start in enumerate(sections):
            end = sections[section_index + 1] if section_index + 1 < len(sections) else len(lines)
            print(f"--- lines {start + 1}-{end} ---")
            for index in range(start, end):
                print(f"{index + 1}: {lines[index]}")


if __name__ == "__main__":
    main()
