#!/usr/bin/env python3
"""Configure and run the offline Android audio boundary contract tests."""

from __future__ import annotations

import argparse
import pathlib
import subprocess
import sys


ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_BUILD = pathlib.Path("/tmp/multifx-android-audio-boundary-build")
CMAKE = "/usr/bin/cmake"
CTEST = "/usr/bin/ctest"


def run(command: list[str], cwd: pathlib.Path) -> None:
    print("ANDROID_HOST_COMMAND", " ".join(command), flush=True)
    subprocess.run(command, cwd=cwd, check=True)


def test(build_dir: pathlib.Path) -> None:
    run([CMAKE, "-S", str(ROOT / "android"), "-B", str(build_dir),
         "-DCMAKE_BUILD_TYPE=Release", "-DBUILD_TESTING=ON"], ROOT)
    run([CMAKE, "--build", str(build_dir), "--parallel", "2"], ROOT)
    run([CTEST, "--test-dir", str(build_dir), "--output-on-failure"], ROOT)
    run([str(build_dir / "tabletfx_android_audio_boundary_tests")], ROOT)
    run([str(build_dir / "tabletfx_android_audio_boundary_tests"), "--bench"],
        ROOT)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("test",))
    parser.add_argument("--build-dir", type=pathlib.Path, default=DEFAULT_BUILD)
    args = parser.parse_args()
    try:
        test(args.build_dir)
    except subprocess.CalledProcessError as error:
        return error.returncode or 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
