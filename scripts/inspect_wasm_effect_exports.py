#!/usr/bin/env python3
"""Print the existing optional-effect WASM bridge patterns for extension work."""

from __future__ import annotations

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PATTERN = re.compile(
    r"tf_chain_.*(?:acoustic|tesselator|effect_memory|effect_enabled|set_enabled)|"
    r"(?:acoustic|tesselator)_delay?",
    re.IGNORECASE,
)


def main() -> int:
    app = ROOT / "web" / "app.js"
    app_lines = app.read_text(encoding="utf-8").splitlines()
    smoke_start = next(
        (i for i, line in enumerate(app_lines) if line.startswith("async function runAcousticSimulatorBrowserSmokeTest")),
        None,
    )
    if smoke_start is not None:
        smoke_end = next(
            (
                i
                for i in range(smoke_start + 1, len(app_lines))
                if app_lines[i].startswith("async function ")
                or app_lines[i].startswith("function ")
            ),
            len(app_lines),
        )
        print("===== existing prerecorded-DI browser smoke =====")
        for i in range(smoke_start, smoke_end):
            print(f"{i + 1:5}: {app_lines[i]}")
    for hit, line in enumerate(app_lines):
        if "141 ordered, categorized effects" in line:
            print("===== overall effect picker self-test =====")
            for i in range(max(0, hit - 200), min(len(app_lines), hit + 2)):
                print(f"{i + 1:5}: {app_lines[i]}")
    count_pattern = re.compile(r"(?:EFFECT_NAMES|effectRows|effectIds|effectMemory)\.length\s*[!=]=")
    for hit, line in enumerate(app_lines):
        if count_pattern.search(line):
            print(f"===== picker count condition · line {hit + 1} =====")
            for i in range(max(0, hit - 18), min(len(app_lines), hit + 5)):
                print(f"{i + 1:5}: {app_lines[i]}")
    smoke = ROOT / "web" / "worklet-smoke.js"
    smoke_lines = smoke.read_text(encoding="utf-8").splitlines()
    smoke_pattern = re.compile(
        r"effect|names|rows|tesselator|acoustic|nonlinear|heliosphere|dynamic|crystal|crisscross|memory",
        re.IGNORECASE,
    )
    smoke_hits = [i for i, line in enumerate(smoke_lines) if smoke_pattern.search(line)]
    print(f"===== worklet smoke checks · {len(smoke_hits)} matching lines =====")
    shown_smoke: set[int] = set()
    for hit in smoke_hits:
        lo, hi = max(0, hit - 2), min(len(smoke_lines), hit + 4)
        if any(i in shown_smoke for i in range(lo, hi)):
            continue
        for i in range(lo, hi):
            print(f"{i + 1:5}: {smoke_lines[i]}")
            shown_smoke.add(i)
        print("...")
    for hit, line in enumerate(app_lines):
        if "acoustic-simulator" in line and "selftest" in line:
            print(f"===== browser self-test route · line {hit + 1} =====")
            for i in range(max(0, hit - 12), min(len(app_lines), hit + 16)):
                print(f"{i + 1:5}: {app_lines[i]}")

    chain = ROOT / "src" / "web" / "wasm_chain.cpp"
    chain_lines = chain.read_text(encoding="utf-8").splitlines()
    for title, start, end in (
        ("optional effect configure methods", 5595, 5665),
        ("optional effect exported setters", 6515, 6595),
    ):
        print(f"===== {title} =====")
        for i in range(start - 1, min(len(chain_lines), end)):
            print(f"{i + 1:5}: {chain_lines[i]}")

    for directory in (ROOT / "src", ROOT / "include"):
        for path in sorted(directory.rglob("*")):
            if not path.is_file() or path.suffix not in {
                ".cpp", ".cc", ".cxx", ".c", ".hpp", ".h", ".inc", ".inl", ".def"
            }:
                continue
            lines = path.read_text(encoding="utf-8").splitlines()
            hits = [i for i, line in enumerate(lines) if PATTERN.search(line)]
            if not hits:
                continue
            print(f"===== {path.relative_to(ROOT)} · {len(hits)} bridge matches =====")
            shown: set[int] = set()
            for hit in hits:
                lo, hi = max(0, hit - 2), min(len(lines), hit + 4)
                if any(i in shown for i in range(lo, hi)):
                    continue
                for i in range(lo, hi):
                    print(f"{i + 1:5}: {lines[i]}")
                    shown.add(i)
                print("...")

    for relative in ("scripts/web.py", "web/audio-worklet.js"):
        path = ROOT / relative
        lines = path.read_text(encoding="utf-8").splitlines()
        hits = [
            i
            for i, line in enumerate(lines)
            if PATTERN.search(line) or "_tf_chain_set_acoustic_simulator" in line
        ]
        print(f"===== {relative} · {len(hits)} bridge matches =====")
        shown: set[int] = set()
        for hit in hits:
            lo, hi = max(0, hit - 2), min(len(lines), hit + 4)
            if any(i in shown for i in range(lo, hi)):
                continue
            for i in range(lo, hi):
                print(f"{i + 1:5}: {lines[i]}")
                shown.add(i)
            print("...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
