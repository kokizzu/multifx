#!/usr/bin/env python3
"""Report active TabletFX build, browser, and benchmark processes."""

import subprocess
import sys


TOKENS = (
    "make web-browser-test",
    "scripts/web.py test",
    "headless=new",
    "tabletfx_wasm",
    "cmake --build",
    "ninja",
    "windows-cross-build",
    "fractal_three_voice_synth_bass_latency_bench",
)


def main() -> int:
    result = subprocess.run(
        ["ps", "-eo", "pid,etime,stat,args"],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode:
        sys.stderr.write(result.stderr)
        return result.returncode
    matches = [
        line for line in result.stdout.splitlines()[1:]
        if any(token in line.casefold() for token in TOKENS)
    ]
    if not matches:
        print("No active TabletFX build/browser/benchmark process found.")
        return 0
    print("Active TabletFX build/browser/benchmark processes:")
    print("\n".join(matches))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
