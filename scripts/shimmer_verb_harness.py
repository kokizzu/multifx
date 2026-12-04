#!/usr/bin/env python3
"""Build and run the isolated native Shimmer Verb test or benchmark harness."""

from __future__ import annotations

import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in {"test", "bench"}:
        print("usage: shimmer_verb_harness.py test|bench", file=sys.stderr)
        return 2

    compiler = shlex.split(os.environ.get("CXX", "c++"))
    if not compiler:
        print("CXX must name a C++ compiler", file=sys.stderr)
        return 2

    with tempfile.TemporaryDirectory(prefix="tabletfx-shimmer-verb-") as temp:
        executable = Path(temp) / "test_shimmer_verb"
        command = [
            *compiler,
            "-std=c++20",
            "-O3",
            "-DNDEBUG",
            "-Wall",
            "-Wextra",
            "-Wpedantic",
            "-Werror",
            "-I",
            str(ROOT / "include"),
            str(ROOT / "tests" / "test_shimmer_verb.cpp"),
            str(ROOT / "src" / "effects" / "shimmer_verb.cpp"),
            "-o",
            str(executable),
        ]
        print("Compiling isolated native Shimmer Verb harness")
        subprocess.run(command, cwd=ROOT, check=True)
        run_command = [str(executable)]
        if sys.argv[1] == "bench":
            run_command.append("--bench")
        return subprocess.run(run_command, cwd=ROOT, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
