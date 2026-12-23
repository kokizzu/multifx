#!/usr/bin/env python3
"""Print bounded MBC app.js selector and self-test context without modifying files."""

from pathlib import Path
import subprocess
import sys

from checkpoint_line_selectors import (
    PARTIAL_CHECKPOINT_LINE_SELECTORS,
    select_exact_line_operations,
)


ROOT = Path(__file__).resolve().parents[1]
SPECS = {
    "scripts/publish_checkpoint.py": (
        'CHECKPOINTS["multiband-compressor"]',
        'PARTIAL_CHECKPOINT_HUNKS["multiband-compressor"]',
    ),
    "scripts/checkpoint_line_selectors.py": (
        'PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"]',
        "LineSelectorOperation",
        "def select_exact_line_operations",
    ),
    "scripts/test_multiband_checkpoint_selector.py": (
        "def test_mixed_repository_files_select_only_the_mbc_ranges",
        'elif path == "web/app.js"',
    ),
    "web/app.js": (
        "expectedEffectIds",
        "focusedEffectOnly",
        "multibandCompressorFocusedOnly",
    ),
}
MBC_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "apps/multiband_compressor_bench.cpp",
    "include/tabletfx/effects/multiband_compressor.hpp",
    "src/effects/multiband_compressor.cpp",
    "tests/test_multiband_compressor.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "scripts/publish_checkpoint.py",
    "scripts/checkpoint_line_selectors.py",
    "scripts/run_cmake.py",
    "make/effects.mk",
    "scripts/test_multiband_checkpoint_selector.py",
)


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--matcher":
        selector_source = (ROOT / "scripts/checkpoint_line_selectors.py").read_text(encoding="utf-8").splitlines()
        for index, line in enumerate(selector_source):
            if "header_line.rstrip" in line or "hunk_header" in line and "==" in line:
                start = max(0, index - 2)
                end = min(len(selector_source), index + 4)
                print(f"--- lines {start + 1}-{end} ---")
                for line_number in range(start, end):
                    print(f"{line_number + 1:5}: {selector_source[line_number]}")
        return 0
    for relative, needles in SPECS.items():
        path = ROOT / relative
        lines = path.read_text(encoding="utf-8").splitlines()
        if relative == "scripts/test_multiband_checkpoint_selector.py":
            print(f"===== {relative} · imports =====")
            for line_number in range(min(len(lines), 40)):
                print(f"{line_number + 1:5}: {lines[line_number]}")
        if relative == "scripts/checkpoint_line_selectors.py":
            start = next(
                index for index, line in enumerate(lines)
                if 'PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"] = {' in line
            )
            app_index = next(
                index for index in range(start, len(lines))
                if '"web/app.js":' in lines[index]
            )
            print(f"===== {relative} · MBC web/app.js selector =====")
            for line_number in range(app_index, min(len(lines), app_index + 100)):
                print(f"{line_number + 1:5}: {lines[line_number]}")
            for needle in (
                "LineSelectorOperation",
                "def select_exact_line_operations",
                "for replacement in replacements:",
            ):
                index = next(i for i, line in enumerate(lines) if needle in line)
                width = 250 if needle in ("def select_exact_line_operations", "for replacement in replacements:") else 80
                start_index = index
                print(f"--- {relative} · {needle} · lines {start_index + 1}-{min(len(lines), start_index + width)} ---")
                for line_number in range(start_index, min(len(lines), start_index + width)):
                    print(f"{line_number + 1:5}: {lines[line_number]}")
            print(f"--- {relative} · range-selector matching · lines 1490-{min(len(lines), 1560)} ---")
            for line_number in range(1489, min(len(lines), 1560)):
                print(f"{line_number + 1:5}: {lines[line_number]}")
            continue
        spans: set[tuple[int, int]] = set()
        for index, line in enumerate(lines):
            if any(needle in line for needle in needles):
                start = max(0, index - 5)
                end = min(len(lines), index + 9)
                spans.add((start, end))
        merged: list[tuple[int, int]] = []
        for start, end in sorted(spans):
            if merged and start <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], end))
            else:
                merged.append((start, end))
        print(f"===== {relative} =====")
        for start, end in merged:
            print(f"--- lines {start + 1}-{end} ---")
            for line_number in range(start, end):
                print(f"{line_number + 1:5}: {lines[line_number]}")
    selector_source = (ROOT / "scripts/checkpoint_line_selectors.py").read_text(encoding="utf-8").splitlines()
    print("===== checkpoint_line_selectors.py · hunk matcher =====")
    for line_number in range(1489, min(len(selector_source), 1560)):
        print(f"{line_number + 1:5}: {selector_source[line_number]}")
    diff = subprocess.run(
        ["git", "diff", "HEAD", "--unified=0", "--", "web/app.js"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    print("===== HEAD→worktree web/app.js focused hunks =====")
    head_source = subprocess.run(
        ["git", "show", "HEAD:web/app.js"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.splitlines()
    print("===== HEAD web/app.js around selected first hunk =====")
    for line_number in range(536, min(546, len(head_source))):
        print(f"{line_number + 1:5}: {head_source[line_number]}")
    current_hunk: list[str] = []
    for line in diff.splitlines():
        if line.startswith("@@"):
            if any("focusedEffectOnly" in hunk_line or "expectedEffectIds" in hunk_line
                   or "multibandCompressorFocusedOnly" in hunk_line for hunk_line in current_hunk):
                print("\n".join(current_hunk))
            current_hunk = [line]
        elif current_hunk and (
            "focusedEffectOnly" in line
            or "expectedEffectIds" in line
            or "multibandCompressorFocusedOnly" in line
            or "multiband-compressor" in line
        ):
            current_hunk.append(line)
    if any("focusedEffectOnly" in hunk_line or "expectedEffectIds" in hunk_line
           or "multibandCompressorFocusedOnly" in hunk_line for hunk_line in current_hunk):
        print("\n".join(current_hunk))
    selected = select_exact_line_operations(
        diff, PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"]["web/app.js"]
    )
    print("===== selected MBC app.js patch operations =====")
    for line in selected.splitlines():
        if line.startswith(("diff --git ", "index ", "--- ", "+++ ", "@@", "+", "-")):
            print(line)
    print("===== HEAD→worktree MBC path hunk headers =====")
    for relative in MBC_PATHS:
        path_diff = subprocess.run(
            ["git", "diff", "HEAD", "--unified=0", "--", relative],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        headers = [line for line in path_diff.splitlines() if line.startswith("@@")]
        if headers:
            print(f"{relative}: {len(headers)} hunks")
            for header in headers:
                print(f"  {header}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
