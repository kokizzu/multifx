#!/usr/bin/env python3
"""Show current browser self-test context around focusedEffectOnly."""

from __future__ import annotations

from pathlib import Path


def main() -> int:
    lines = (Path(__file__).resolve().parents[1] / "web" / "app.js").read_text().splitlines()
    hits = [index for index, line in enumerate(lines) if "focusedEffectOnly" in line]
    for hit in hits:
        print(f"--- web/app.js:{hit + 1} ---")
        start = max(0, hit - 8)
        end = min(len(lines), hit + 58)
        for index in range(start, end):
            print(f"{index + 1}: {lines[index]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
