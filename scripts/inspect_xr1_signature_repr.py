#!/usr/bin/env python3
"""Print exact operation representations for the mixed XR1 web signature."""

from __future__ import annotations

import subprocess


def main() -> int:
    result = subprocess.run(
        ["git", "diff", "HEAD", "--no-ext-diff", "--unified=0", "--", "scripts/web.py"],
        check=True,
        text=True,
        capture_output=True,
    )
    for line in result.stdout.splitlines():
        if line.startswith("@@") or "multiband_compressor_only: bool" in line or "phrase_looper_only" in line or "crisscross_delay_only" in line or "Phrase Looper browser/WASM" in line:
            print(repr(line), "length=", len(line), "after-prefix=", len(line[1:]) - len(line[1:].lstrip()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
