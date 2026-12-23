#!/usr/bin/env python3
"""Print a numbered, bounded source range for Makefile-backed inspection."""

from __future__ import annotations

import pathlib
import sys


def main() -> int:
    if len(sys.argv) != 4:
        print("usage: inspect_source_lines.py PATH START END", file=sys.stderr)
        return 2
    path = pathlib.Path(sys.argv[1])
    start = int(sys.argv[2])
    end = int(sys.argv[3])
    if start < 1 or end < start:
        print("invalid line range", file=sys.stderr)
        return 2
    lines = path.read_text(encoding="utf-8").splitlines()
    for number in range(start, min(end, len(lines)) + 1):
        print(f"{number:5}: {lines[number - 1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
