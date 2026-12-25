#!/usr/bin/env python3
"""Run the focused Windows Pick Burst callback test under Wine."""

from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
EXE = ROOT / "build/windows-mingw/tabletfx_wasapi_live_processor_tests.exe"
PERF_PATTERN = re.compile(
    r"WASAPI_PICK_BURST_PERF block_frames=128 state_bytes=(\d+) "
    r"fixed_latency_frames=(\d+) mean_callback_us=([0-9.]+) "
    r"callback_budget_percent=([0-9.]+)"
)


def main() -> int:
    wine = shutil.which("wine")
    if wine is None:
        print("effect-specific Windows test requires Wine", file=sys.stderr)
        return 2
    if not EXE.is_file():
        print(f"cross-built Windows processor test is missing: {EXE}", file=sys.stderr)
        return 2

    with tempfile.TemporaryDirectory(prefix="multifx-pick-burst-wine-") as prefix:
        environment = os.environ.copy()
        environment["WINEPREFIX"] = prefix
        environment.setdefault("WINEDEBUG", "-all")
        result = subprocess.run(
            [wine, str(EXE), "--pick-burst-only"],
            cwd=ROOT,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
            timeout=180,
        )

    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, file=sys.stderr, end="")
    match = PERF_PATTERN.search(result.stdout)
    if result.returncode != 0 or "PICK_BURST_WINDOWS_TEST_PASS" not in result.stdout:
        print(
            "focused Windows Pick Burst test failed with status "
            f"{result.returncode}",
            file=sys.stderr,
        )
        return 1
    if match is None or int(match.group(1)) < 1 or int(match.group(2)) != 0:
        print("effect resource metrics were missing or unexpected", file=sys.stderr)
        return 1
    if float(match.group(3)) < 0.0 or float(match.group(4)) <= 0.0:
        print("effect callback timing metrics were missing or invalid", file=sys.stderr)
        return 1

    print("Windows Pick Burst test passed under Wine.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
