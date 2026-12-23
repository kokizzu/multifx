#!/usr/bin/env python3
"""Show the existing PortaBox research-state record and its insertion point."""

from pathlib import Path

path = Path("research-state.json")
lines = path.read_text(encoding="utf-8").splitlines()
needle = '"name": "Line 6 Helix Stadium PortaBox 424 control-role mapping"'
matches = [index for index, line in enumerate(lines) if needle in line]
if len(matches) != 1:
    raise SystemExit(f"expected one existing PortaBox research record; found {len(matches)}")
center = matches[0]
start = max(0, center - 2)
end = min(len(lines), center + 48)
for index in range(start, end):
    print(f"{index + 1:5}: {lines[index]}")

bench_path = Path("apps/porta_box424_bench.cpp")
bench_lines = bench_path.read_text(encoding="utf-8").splitlines()
bench_matches = [
    index for index, line in enumerate(bench_lines)
    if any(marker in line for marker in (
        "percentile", "p95", "deadline", "timing_batches", "local_cpu_estimate",
    ))
]
bench_selected = {
    near for index in bench_matches
    for near in range(max(0, index - 10), min(len(bench_lines), index + 11))
}
print("===== apps/porta_box424_bench.cpp =====")
previous = -2
for index in sorted(bench_selected):
    if index > previous + 1:
        print("...")
    print(f"{index + 1:5}: {bench_lines[index]}")
    previous = index
