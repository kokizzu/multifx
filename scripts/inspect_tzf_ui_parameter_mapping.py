#!/usr/bin/env python3
"""Print the exact Through-Zero Flanger browser-to-WASM parameter mapping."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RANGES = {
    "web/app.js": ((922, 941), (6891, 6975), (12640, 12770)),
    "web/audio-worklet.js": ((480, 535), (869, 884), (1928, 1955)),
    "src/web/wasm_chain.cpp": ((3328, 3365),),
    "src/effects/manual_thru_zero_flanger.cpp": ((1, 220),),
    "include/tabletfx/effects/manual_thru_zero_flanger.hpp": ((1, 180),),
}


for relative_path, ranges in RANGES.items():
    path = ROOT / relative_path
    lines = path.read_text(encoding="utf-8").splitlines()
    print(f"===== {relative_path} =====")
    for start, end in ranges:
        print(f"--- lines {start}-{end} ---")
        for number in range(start, min(end, len(lines)) + 1):
            print(f"{number}: {lines[number - 1]}")

for base in (ROOT / "src", ROOT / "include", ROOT / "tests"):
    for path in base.rglob("*"):
        if not path.is_file() or path.suffix not in {".cpp", ".hpp", ".h"}:
            continue
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        hits = [i for i, line in enumerate(lines) if "flanger_auto_depth_scale" in line]
        if not hits:
            continue
        print(f"===== {path.relative_to(ROOT)} auto-depth implementation =====")
        shown = set()
        for hit in hits:
            for index in range(max(0, hit - 6), min(len(lines), hit + 42)):
                if index not in shown:
                    print(f"{index + 1}: {lines[index]}")
                    shown.add(index)

for path in (ROOT / "tests").rglob("*.cpp"):
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    hits = [i for i, line in enumerate(lines) if "test_auto_depth_profiles" in line]
    if hits:
        print(f"===== {path.relative_to(ROOT)} Auto Depth test =====")
        shown = set()
        for hit in hits:
            for index in range(max(0, hit - 5), min(len(lines), hit + 38)):
                if index not in shown:
                    print(f"{index + 1}: {lines[index]}")
                    shown.add(index)
