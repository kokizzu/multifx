#!/usr/bin/env python3
"""Inspect the Prime BBD isolated-publisher selectors and affected changes."""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATHS = (
    "include/tabletfx/effects/prime_bbd_delay.hpp",
    "src/effects/prime_bbd_delay.cpp",
    "tests/test_prime_bbd_delay.cpp",
    "apps/prime_bbd_delay_bench.cpp",
    "CMakeLists.txt",
    "src/web/wasm_chain.cpp",
    "scripts/run_cmake.py",
    "make/effects.mk",
    "web/index.html",
    "web/app.js",
    "web/audio-worklet.js",
    "scripts/web.py",
    "IMPLEMENTATION_CHECKLIST.md",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
)


def main() -> int:
    for source in ("scripts/publish_checkpoint.py", "scripts/checkpoint_line_selectors.py"):
        lines = (ROOT / source).read_text(encoding="utf-8").splitlines()
        matches = [index for index, line in enumerate(lines) if "prime-bbd-delay" in line]
        print(f"===== {source}: {len(matches)} prime-bbd-delay matches =====")
        for index in matches:
            start, end = max(0, index - 2), min(len(lines), index + 8)
            print(f"--- lines {start + 1}-{end} ---")
            for line_no in range(start, end):
                print(f"{line_no + 1}: {lines[line_no]}")
        if source.endswith("checkpoint_line_selectors.py"):
            print(f"===== {source}: final 20 lines =====")
            for line_no, line in enumerate(lines[-20:], start=len(lines) - 19):
                print(f"{line_no}: {line}")

    app_path = ROOT / "web" / "app.js"
    base_app = subprocess.run(
        ["git", "show", "HEAD:web/app.js"],
        cwd=ROOT,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    ).stdout
    print("===== HEAD/worktree JavaScript lines relevant to focused-only merge =====")
    for label, source in (("HEAD", base_app), ("worktree", app_path.read_text(encoding="utf-8"))):
        for line in source.splitlines():
            if "const focusedEffectOnly =" in line or '"Prime BBD Delay · project-authored"' in line:
                print(f"{label}: {line}")
        names_block = source.split("const EFFECT_NAMES = [", 1)[1].split("];", 1)[0]
        effect_names = [
            line.strip().rstrip(",")[1:-1]
            for line in names_block.splitlines()
            if line.strip().startswith('"')
        ]
        print(f"{label} effect-name count/max-index: {len(effect_names)}/{len(effect_names) - 1}")
        print(f"{label} effect-name tail: {names_block.splitlines()[-8:]}")

    publisher_path = ROOT / "scripts" / "publish_isolated_checkpoint.py"
    publisher_lines = publisher_path.read_text(encoding="utf-8").splitlines()
    for source, markers in (
        ("scripts/publish_isolated_checkpoint.py", ('"fractal-custom-shifter": (',)),
        ("scripts/publish_checkpoint.py", (
            "FRACTAL_CUSTOM_SHIFTER_CHECKPOINT_PATHS = (",
            'CHECKPOINTS["fractal-custom-shifter"]',
            '"fractal-custom-shifter": (',
        )),
        ("scripts/checkpoint_line_selectors.py", ('PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-custom-shifter"]',)),
    ):
        source_lines = (ROOT / source).read_text(encoding="utf-8").splitlines()
        for marker in markers:
            matches = [index for index, line in enumerate(source_lines) if marker in line]
            for index in matches:
                start = max(0, index - 2)
                end = min(len(source_lines), index + 55)
                print(f"===== {source}:{start + 1}-{end} ({marker}) =====")
                for line_no in range(start, end):
                    print(f"{line_no + 1}: {source_lines[line_no]}")
    print("===== scripts/publish_isolated_checkpoint.py:1-55 =====")
    for line_no, line in enumerate(publisher_lines[:55], start=1):
        print(f"{line_no}: {line}")
    print("===== scripts/publish_isolated_checkpoint.py:85-180 =====")
    for line_no, line in enumerate(publisher_lines[84:180], start=85):
        print(f"{line_no}: {line}")
    print("===== scripts/publish_isolated_checkpoint.py:201-260 =====")
    for line_no, line in enumerate(publisher_lines[200:260], start=201):
        print(f"{line_no}: {line}")
    for index, line in enumerate(publisher_lines):
        if "not allowlisted" in line or "allowlisted for" in line:
            print(f"===== scripts/publish_isolated_checkpoint.py:{index + 1} =====")
            print(f"{index + 1}: {line}")
    for marker in ("elif checkpoint == \"prime-bbd-delay\":", "def _stage_prime_bbd_delay_research_state"):
        matches = [index for index, line in enumerate(publisher_lines) if marker in line]
        for index in matches:
            start, end = max(0, index - 3), min(len(publisher_lines), index + 35)
            print(f"===== scripts/publish_isolated_checkpoint.py:{start + 1}-{end} =====")
            for line_no in range(start, end):
                print(f"{line_no + 1}: {publisher_lines[line_no]}")

    result = subprocess.run(
        ["git", "diff", "--no-ext-diff", "--unified=0", "HEAD", "--", *PATHS],
        cwd=ROOT,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    print("===== BBD-matching zero-context worktree hunks =====")
    current_file = ""
    current_hunk: list[str] = []
    markers = ("prime_bbd_delay", "prime-bbd-delay", "Prime BBD", "primeBbdDelay")

    def flush_hunk() -> None:
        if current_hunk and any(
            line.startswith(("+", "-")) and any(marker in line for marker in markers)
            for line in current_hunk
        ):
            operations = [
                line for line in current_hunk
                if (line.startswith("+") and not line.startswith("+++"))
                or (line.startswith("-") and not line.startswith("---"))
            ]
            print(f"{current_file} {current_hunk[0]} changed_operations={len(operations)}")
            for operation in operations[:4]:
                print(operation[:220])

    for line in result.stdout.splitlines():
        if line.startswith("diff --git "):
            flush_hunk()
            current_file = line
            current_hunk = []
        elif line.startswith("@@ "):
            flush_hunk()
            current_hunk = [line]
        elif current_hunk:
            current_hunk.append(line)
    flush_hunk()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
