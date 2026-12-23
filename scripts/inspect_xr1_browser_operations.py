#!/usr/bin/env python3
"""Print exact Phrase Looper browser/WASM diff operations from HEAD."""

from __future__ import annotations

import subprocess


PATHS = (
    "src/web/wasm_chain.cpp",
    "web/audio-worklet.js",
    "web/index.html",
    "web/app.js",
)


def main() -> int:
    result = subprocess.run(
        ["git", "diff", "HEAD", "--no-ext-diff", "--unified=0", "--", *PATHS],
        check=True,
        text=True,
        capture_output=True,
    )
    current_path = ""
    current_hunk = ""
    print_hunk = False
    for line in result.stdout.splitlines():
        if line.startswith("diff --git"):
            current_path = line.rsplit(" b/", 1)[-1]
            if current_path == "web/audio-worklet.js":
                print(line)
        elif line.startswith("@@"):
            current_hunk = line
            print_hunk = current_path == "web/audio-worklet.js" and "1801" in line
        elif line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
            lowered = line.lower()
            if (current_path == "web/audio-worklet.js" and print_hunk) or (
                current_path == "web/app.js" and "focusedEffectOnly" in line
            ):
                print(current_path, current_hunk)
                print(repr(line))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
