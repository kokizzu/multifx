#!/usr/bin/env python3
"""Print only the publisher flow and selector context used by Chorus."""

from pathlib import Path
import os
import re
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]


def show(path: str, start_marker: str, end_marker: str | None = None) -> None:
    lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
    start = next((i for i, line in enumerate(lines) if start_marker in line), None)
    if start is None:
        raise SystemExit(f"missing marker {start_marker!r} in {path}")
    end = len(lines)
    if end_marker is not None:
        found = next((i for i in range(start + 1, len(lines)) if end_marker in lines[i]), None)
        if found is not None:
            end = found
    print(f"===== {path}:{start + 1}-{end} =====")
    for index in range(start, end):
        print(f"{index + 1}: {lines[index]}")


def show_lines(path: str, first: int, last: int) -> None:
    lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
    print(f"===== {path}:{first}-{min(last, len(lines))} =====")
    for index in range(first - 1, min(last, len(lines))):
        print(f"{index + 1}: {lines[index]}")


def show_matches(path: str, needle: str, before: int = 5, after: int = 18) -> None:
    lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
    print(f"===== {path} matches for {needle!r} =====")
    for index, line in enumerate(lines):
        if needle in line:
            first, last = max(0, index - before), min(len(lines), index + after)
            print(f"-- around line {index + 1} --")
            for pos in range(first, last):
                print(f"{pos + 1}: {lines[pos]}")


def show_private_diff(path: str, needle: str) -> None:
    with tempfile.TemporaryDirectory(prefix="multifx-chorus-selector-inspect-") as tmp:
        index_path = Path(tmp) / "index"
        environment = os.environ.copy()
        environment["GIT_INDEX_FILE"] = str(index_path)
        subprocess.run(["git", "read-tree", "HEAD"], cwd=ROOT, env=environment, check=True)
        diff = subprocess.run(
            ["git", "diff", "--no-ext-diff", "--unified=0", "--", path],
            cwd=ROOT, env=environment, check=True, capture_output=True, text=True,
        ).stdout
    print(f"===== private-index diff hunks: {path} matching {needle!r} =====")
    for hunk in re.split(r"(?m)(?=^@@ )", diff):
        if needle in hunk:
            print(hunk, end="" if hunk.endswith("\n") else "\n")


def main() -> None:
    status = subprocess.run(
        ["git", "status", "--porcelain=v1", "--untracked-files=all"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )
    print("===== current git status =====")
    print(status.stdout, end="")
    for doc in ("FLAGSHIP_EFFECT_COMPARISON.md", "IMPLEMENTATION_CHECKLIST.md", "LATENCY_AND_QUALITY.md"):
        print(f"===== {doc} matching documentation lines =====")
        for label, content in (
            ("HEAD", subprocess.run(["git", "show", f"HEAD:{doc}"], cwd=ROOT, check=True, capture_output=True, text=True).stdout),
            ("WORKTREE", (ROOT / doc).read_text(encoding="utf-8")),
        ):
            for line in content.splitlines():
                if "chorus" in line.lower() and ("Multi-Delay" in line or "Fractal" in line or "DLY-24" in line):
                    print(f"{label}: {line}")
    show_lines("scripts/publish_isolated_checkpoint.py", 276, 435)
    show_lines("scripts/publish_isolated_checkpoint.py", 2091, 2151)
    show_lines("scripts/publish_isolated_checkpoint.py", 2246, 2400)
    show_lines("scripts/checkpoint_line_selectors.py", 6389, 6450)
    show_lines("scripts/publish_checkpoint.py", 9629, 9683)
    show_lines("scripts/publish_checkpoint.py", 5470, 5520)
    show_lines("scripts/publish_checkpoint.py", 6140, 6245)
    show_matches("scripts/publish_isolated_checkpoint.py", 'ISOLATED_CHECKPOINT_PATHS["fractal-multitap-chorus"]', 0, 24)
    show_private_diff(
        "scripts/publish_isolated_checkpoint.py",
        'ISOLATED_CHECKPOINT_PATHS["fractal-multitap-chorus"]',
    )
    show_matches("scripts/publish_isolated_checkpoint.py", 'fractal-multitap-ring-mod', 4, 18)
    show_matches("scripts/publish_checkpoint.py", "stage_checkpoint", 2, 8)
    show_matches("scripts/publish_checkpoint.py", "select_checkpoint_line_patch", 2, 8)


if __name__ == "__main__":
    main()
