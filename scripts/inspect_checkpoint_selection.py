#!/usr/bin/env python3
"""Read-only diagnostics for a staged checkpoint selector mismatch."""

from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]
PUBLISHER = ROOT / "scripts/publish_checkpoint.py"


def main() -> int:
    lines = PUBLISHER.read_text(encoding="utf-8").splitlines()
    print("PUBLISHER FUNCTIONS")
    starts = [
        index for index, line in enumerate(lines)
        if line.startswith(("def select_patch_hunks(", "def verify_partial_staging(", "def inspect("))
    ]
    for start in starts:
        end = next((index for index in range(start + 1, len(lines))
                    if lines[index].startswith("def ")), len(lines))
        print(f"--- {start + 1}:{lines[start].strip()} ---")
        for number in range(start, end):
            print(f"{number + 1:5}: {lines[number]}")
    print("PHASER MARKERS")
    for index, line in enumerate(lines):
        if "fractal-phaser-global-mix" in line:
            for number in range(max(0, index - 2), min(len(lines), index + 15)):
                print(f"{number + 1:5}: {lines[number]}")
    mapping_start = next(
        index for index, line in enumerate(lines)
        if line.startswith('PARTIAL_CHECKPOINT_HUNKS["fractal-phaser-global-mix"] = {')
    )
    mapping_end = next(
        index for index in range(mapping_start + 1, len(lines))
        if lines[index].startswith('PARTIAL_CHECKPOINT_CONTEXT["fractal-phaser-global-mix"] = {')
    )
    print("COMPLETE PHASER PARTIAL MARKER MAP")
    for number in range(mapping_start, mapping_end):
        print(f"{number + 1:5}: {lines[number]}")
    result = subprocess.run(
        ["git", "diff", "--cached", "--unified=0", "--", "web/app.js"],
        cwd=ROOT, text=True, capture_output=True, check=True,
    )
    print("STAGED APP ADDED LINES")
    for line in result.stdout.splitlines():
        if line.startswith(("@@", "+")) and not line.startswith("+++"):
            print(line)
    print("CURRENT PHASER UI LENGTH/DEFAULT CHECKS")
    app_lines = (ROOT / "web/app.js").read_text(encoding="utf-8").splitlines()
    for number, line in enumerate(app_lines, 1):
        if "DEFAULT_PARAMETERS.phaser.length" in line or "phaserGlobalMixEnabled.checked ||" in line:
            print(f"{number:5}: {line}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
