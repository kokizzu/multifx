#!/usr/bin/env python3
"""Print the isolated Crisscross Delay draft for a read-only checkpoint review."""

from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
FILES = (
    "include/tabletfx/effects/crisscross_delay.hpp",
    "src/effects/crisscross_delay.cpp",
    "tests/test_crisscross_delay.cpp",
    "apps/crisscross_delay_bench.cpp",
)


def main() -> None:
    for relative in FILES:
        path = ROOT / relative
        if not path.exists():
            print(f"===== {relative} (missing) =====")
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        print(f"===== {relative} ({len(lines)} lines) =====")
        for number, line in enumerate(lines, start=1):
            print(f"{number:5}: {line}")


if __name__ == "__main__":
    main()
