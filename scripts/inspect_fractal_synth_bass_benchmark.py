#!/usr/bin/env python3
"""Print the deterministic Fractal synth Bass benchmark source for review."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "apps/fractal_three_voice_synth_bass_latency_bench.cpp"


def main() -> int:
    print(f"===== {SOURCE.relative_to(ROOT)} =====")
    for line_number, line in enumerate(SOURCE.read_text(encoding="utf-8").splitlines(), 1):
        print(f"{line_number:4}: {line}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
