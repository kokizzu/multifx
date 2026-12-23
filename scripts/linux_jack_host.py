#!/usr/bin/env python3
"""Build and test the Linux JACK host in its own ignored build directory."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
BUILD_DIR = ROOT / "build" / "linux-jack-host"
TARGETS = (
    "tabletfx_linux_jack_host",
    "tabletfx_linux_jack_host_tests",
    "tabletfx_linux_jack_host_control_tests",
)
GRAPH_TARGETS = (
    "tabletfx_linux_jack_preset_graph_bridge",
    "tabletfx_linux_jack_preset_graph_bridge_tests",
)


def executable(name: str) -> str:
    candidates = [Path("/usr/bin") / name, Path("/usr/local/bin") / name]
    found = shutil.which(name)
    if found:
        candidates.append(Path(found))
    for candidate in candidates:
        if not candidate.is_file():
            continue
        try:
            result = subprocess.run([str(candidate), "--version"],
                                     capture_output=True, text=True,
                                     check=False)
        except OSError:
            continue
        if result.returncode == 0:
            return str(candidate)
    raise SystemExit(f"No working {name} executable was found")


def run(command: list[str]) -> None:
    print("+ " + " ".join(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def configure(cmake: str) -> None:
    command = [cmake, "-S", str(ROOT), "-B", str(BUILD_DIR),
               "-DCMAKE_BUILD_TYPE=Release", "-DBUILD_TESTING=ON"]
    if shutil.which("ninja"):
        command.extend(["-G", "Ninja"])
    run(command)


def build_targets(cmake: str, targets: tuple[str, ...]) -> None:
    run([cmake, "--build", str(BUILD_DIR), "--target", *targets,
         "--parallel", str(min(4, os.cpu_count() or 1))])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=("build", "test", "graph-build", "graph-test",
                           "nam-library-test", "preset-share-test",
                           "mbc-profile-save-as-test",
                           "stage-parameter-save-as-test"))
    args = parser.parse_args()
    if sys.platform != "linux":
        raise SystemExit("The JACK host build target is Linux-only")
    cmake = executable("cmake")
    configure(cmake)
    graph_action = args.action.startswith("graph-")
    build_targets(cmake, GRAPH_TARGETS if graph_action else TARGETS)
    if args.action.endswith("test"):
        ctest = executable("ctest")
        if args.action == "nam-library-test":
            test_regex = (
                "^tabletfx_linux_jack_host_nam_"
                "(import|list|select_requires_preset|cli_assignment)$")
        elif args.action == "preset-share-test":
            test_regex = "^tabletfx_linux_jack_host_preset_share_cli$"
        elif args.action == "mbc-profile-save-as-test":
            test_regex = "^tabletfx_linux_jack_host_mbc_profile_save_as$"
        elif args.action == "stage-parameter-save-as-test":
            test_regex = "^tabletfx_linux_jack_host_stage_parameter_save_as$"
        elif graph_action:
            test_regex = "^tabletfx_linux_jack_preset_graph_bridge_tests$"
        else:
            test_regex = (
                "^tabletfx_linux_jack_host_"
                "(tests|control_tests|help|effect_list|cabinet_ir_.*|"
                "scene_list|session_recordings_parse|missing_preset|unknown_scene|calibration_.*)$")
        run([ctest, "--test-dir", str(BUILD_DIR), "-C", "Release",
             "--output-on-failure", "-V", "-R",
             test_regex])


if __name__ == "__main__":
    main()
