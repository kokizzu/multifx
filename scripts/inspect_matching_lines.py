#!/usr/bin/env python3
"""Print clipped literal matches from a text file for make-backed inspection."""

from __future__ import annotations

import sys
from pathlib import Path


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("usage: inspect_matching_lines.py PATH LITERAL")
    path = Path(sys.argv[1])
    needle = sys.argv[2]
    found = False
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        position = line.find(needle)
        if position < 0:
            continue
        found = True
        start = max(0, position - 160)
        end = min(len(line), position + len(needle) + 240)
        print(f"{path}:{number}: {line[start:end]}")
    if not found:
        print(f"{path}: no match for {needle!r}")


if __name__ == "__main__":
    main()
