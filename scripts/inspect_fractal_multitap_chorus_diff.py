from __future__ import annotations

import subprocess
import re
from pathlib import Path


PATHS = (
    "apps/fractal_multitap_global_mix_bench.cpp",
    "include/tabletfx/effects/multi_delay.hpp",
    "scripts/web.py",
    "src/effects/multi_delay.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_multi_delay.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/fractal_multitap_global_mix_test.js",
    "web/index.html",
    "DSP_PERFORMANCE_REQUIREMENTS.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "make/publish.mk",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
)
PUBLISHER_PATHS = (
    "make/publish.mk",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
)
CHORUS_MARKER = re.compile(
    r"chorus|Chorus|Multi-Delay per-voice|per-voice Chorus|"
    r"When adding an optional feature to an existing processor",
    re.IGNORECASE,
)


def run_diff(*args: str) -> str:
    completed = subprocess.run(
        ["git", "diff", "--no-ext-diff", "--unified=3", *args, "--", *PATHS],
        check=True,
        capture_output=True,
        text=True,
    )
    return completed.stdout


def run_git(*args: str) -> str:
    completed = subprocess.run(
        ["git", *args], check=True, capture_output=True, text=True
    )
    return completed.stdout


def main() -> None:
    for label, arguments in (
        ("publisher staged status", ("diff", "--cached", "--name-status")),
        ("publisher worktree status", ("diff", "--name-status")),
    ):
        result = subprocess.run(
            ["git", *arguments, "--", *PUBLISHER_PATHS],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        print(f"===== {label} =====")
        print(result if result else "<clean>")

    for label, arguments in (
        ("staged vs HEAD", ("--cached",)),
        ("working tree vs index", ()),
    ):
        diff = run_diff(*arguments)
        print(f"===== {label} =====")
        if not diff:
            print("<no changes in the selected Chorus paths>")
            continue
        current_file = ""
        current_hunk = ""
        changed = []
        emitted = False

        def flush() -> None:
            nonlocal emitted
            if not changed or not any(
                line.startswith("+")
                and not line.startswith("+++")
                and CHORUS_MARKER.search(line)
                for line in changed
            ):
                return
            if current_file:
                print(current_file)
            if current_hunk:
                print(current_hunk)
            for line in changed:
                if line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
                    if CHORUS_MARKER.search(line):
                        print(line)
            emitted = True

        for line in diff.splitlines():
            if line.startswith("diff --git "):
                flush()
                current_file = line
                current_hunk = ""
                changed = []
            elif line.startswith("@@"):
                flush()
                current_hunk = line
                changed = []
            elif line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
                changed.append(line)
        flush()
        if not emitted:
            print("<no Chorus-related additions in this diff side>")

    for filename, markers in (
        (
            "research-state.json",
            (
                "Fractal FM9-family Multi-Delay per-tap Ring Mod",
                "Fractal FM9-family Multi-Delay per-voice Chorus",
            ),
        ),
        (
            "scripts/publish_isolated_checkpoint.py",
            (
                "def _stage_fractal_multitap_ring_mod_research_state",
                'ISOLATED_CHECKPOINT_PATHS["fractal-multitap-ring-mod"]',
            ),
        ),
    ):
        lines = Path(filename).read_text(encoding="utf-8").splitlines()
        print(f"===== source context: {filename} =====")
        shown: set[int] = set()
        for marker in markers:
            for index, line in enumerate(lines):
                if marker not in line:
                    continue
                print(f"-- {marker} at line {index + 1} --")
                for context_index in range(max(0, index - 3), min(len(lines), index + 75)):
                    if context_index in shown:
                        continue
                    shown.add(context_index)
                    print(f"{context_index + 1}: {lines[context_index]}")

    for filename, marker in (
        ("FLAGSHIP_EFFECT_COMPARISON.md", "per-line filter/comb/chorus processing"),
        ("IMPLEMENTATION_CHECKLIST.md", "BPF, comb, ring-mod, and chorus processing"),
    ):
        print(f"===== exact row provenance: {filename} =====")
        for label, text in (
            ("HEAD", run_git("show", f"HEAD:{filename}")),
            ("index", run_git("show", f":{filename}")),
            ("worktree", Path(filename).read_text(encoding="utf-8")),
        ):
            matches = [line for line in text.splitlines() if marker in line]
            print(f"-- {label}: {len(matches)} matching lines --")
            for line in matches:
                print(line)


if __name__ == "__main__":
    for path_text, markers in (
        ("make/publish.mk", ("isolated-fractal-multitap", "test-fractal-multitap")),
        ("scripts/checkpoint_line_selectors.py", ('PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-multitap-ring-mod"]',)),
        ("scripts/publish_checkpoint.py", ("FRACTAL_MULTITAP_RING_MOD_CHECKPOINT_PATHS =",)),
        ("scripts/publish_isolated_checkpoint.py", ('ISOLATED_CHECKPOINT_PATHS["fractal-multitap-ring-mod"]', "def _stage_fractal_multitap_ring_mod_research_state")),
    ):
        path = Path(__file__).resolve().parents[1] / path_text
        lines = path.read_text(encoding="utf-8").splitlines()
        print(f"===== publisher config context: {path_text} =====")
        if path_text == "scripts/publish_isolated_checkpoint.py":
            for start, end in ((275, 435), (2245, 2360)):
                print(f"FLOW-RANGE {start + 1}-{min(end, len(lines))}")
                for line_number in range(start, min(end, len(lines))):
                    print(f"{line_number + 1}: {lines[line_number]}")
        if path_text.endswith("publish_isolated_checkpoint.py"):
            print("top-level defs:", ", ".join(
                f"{index + 1}:{line.strip()}" for index, line in enumerate(lines)
                if line.startswith("def ")
            ))
        shown = set()
        for marker in markers:
            indices = [index for index, line in enumerate(lines) if marker in line]
            for index in indices:
                start, end = max(0, index - 7), min(len(lines), index + 28)
                if (start, end) in shown:
                    continue
                shown.add((start, end))
                print(f"-- {marker!r} at line {index + 1} --")
                for line_number in range(start, end):
                    print(f"{line_number + 1}: {lines[line_number]}")
        if path_text == "scripts/publish_isolated_checkpoint.py":
            for start, end in ((250, 430), (2240, 2345)):
                print(f"-- lines {start + 1}-{min(end, len(lines))} --")
                for line_number in range(start, min(end, len(lines))):
                    print(f"{line_number + 1}: {lines[line_number]}")
        elif path_text == "scripts/publish_checkpoint.py":
            marker = 'PARTIAL_CHECKPOINT_HUNKS["fractal-multitap-ring-mod"]'
            for index, line in enumerate(lines):
                if marker in line:
                    print(f"-- Ring Mod hunk selectors from line {index + 1} --")
                    for line_number in range(index, min(index + 80, len(lines))):
                        print(f"{line_number + 1}: {lines[line_number]}")
                    break
    publisher_path = Path(__file__).resolve().parents[1] / "scripts/publish_isolated_checkpoint.py"
    publisher_lines = publisher_path.read_text(encoding="utf-8").splitlines()
    print("===== publisher flow focused ranges =====")
    for start, end in ((250, 430), (2245, 2370)):
        print(f"-- lines {start + 1}-{min(end, len(publisher_lines))} --")
        for line_number in range(start, min(end, len(publisher_lines))):
            print(f"{line_number + 1}: {publisher_lines[line_number]}")
    main()
