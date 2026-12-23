#!/usr/bin/env python3
"""Print existing Make and Python routes that build the browser/WASM app."""

from __future__ import annotations

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
PATTERN = re.compile(r"web|wasm", re.IGNORECASE)


def print_matching_lines(path: Path, *, context: int = 0) -> None:
    lines = path.read_text(encoding="utf-8").splitlines()
    matches = [index for index, line in enumerate(lines) if PATTERN.search(line)]
    print(f"===== {path.relative_to(ROOT)} =====")
    if not matches:
        print("(no web/WASM lines)")
        return
    emitted: set[int] = set()
    for index in matches:
        start = max(0, index - context)
        end = min(len(lines), index + context + 1)
        for line_index in range(start, end):
            if line_index not in emitted:
                print(f"{line_index + 1:5}: {lines[line_index]}")
                emitted.add(line_index)
        if context:
            print()


def main() -> None:
    for path in [ROOT / "Makefile", *sorted((ROOT / "make").glob("*.mk"))]:
        if path.exists():
            print_matching_lines(path, context=1)
    print_matching_lines(ROOT / "scripts" / "web.py", context=2)


if __name__ == "__main__":
    main()
