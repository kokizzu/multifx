#!/usr/bin/env python3
"""List Prime v5.2-related worktree diff operations for exact isolation review."""

import re
import subprocess


PATHS = (
    "brand/HEADRUSH.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
)
FILTERS = {
    "brand/HEADRUSH.md": re.compile(
        r"v5\.2|Eleven Reverb|Splicer|Spring Guru|Kill Seq|Hybrid Synth|"
        r"Electric Piano|DB-33 Organ",
        re.IGNORECASE,
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": re.compile(
        r"RESO DELAY|Spring Guru|Kill Seq|Splicer|Prime's current official download",
        re.IGNORECASE,
    ),
    "IMPLEMENTATION_CHECKLIST.md": re.compile(
        r"v5\.2|Spring Guru|Kill Seq|Splicer|Acoustic Sim|De-Esser",
        re.IGNORECASE,
    ),
}


def main() -> int:
    result = subprocess.run(
        ["git", "diff", "--no-ext-diff", "--unified=0", "--", *PATHS],
        check=True,
        capture_output=True,
        text=True,
    )
    active_path = ""
    count = 0
    for line in result.stdout.splitlines():
        if line.startswith("+++ b/"):
            active_path = line[6:]
            print(f"===== {active_path} =====")
        elif line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
            if FILTERS.get(active_path, re.compile("$^")).search(line[1:]):
                print(line)
                count += 1
    print(f"Relevant changed diff operations printed: {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
