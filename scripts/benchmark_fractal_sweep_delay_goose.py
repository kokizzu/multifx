#!/usr/bin/env python3
"""Build and validate the Goose/C++ ID42 SweepDelay A/B harness."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "dsp/fractal_sweep_delay.goose"
HOST = ROOT / "benchmarks/fractal_sweep_delay_goose_host.cpp"
LIB_TARGET = "tabletfx_core"
TEST_TARGET = "tabletfx_sweep_delay_tests"
PARITY_TARGET = "tabletfx_sweep_delay_goose_parity_tests"


def run(command: list[str], *, cwd: Path, capture: bool = True) -> str:
    result = subprocess.run(
        command,
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.STDOUT if capture else None,
        check=False,
    )
    if result.returncode != 0:
        output = result.stdout or ""
        raise RuntimeError(
            f"command failed ({result.returncode}): {' '.join(command)}\n{output[-12000:]}"
        )
    return result.stdout or ""


def find_tool(name: str, env_name: str, candidates: list[Path]) -> str:
    override = os.environ.get(env_name)
    if override:
        path = Path(override)
        if path.is_file():
            return str(path)
        found = shutil.which(override)
        if found:
            return found
        raise RuntimeError(f"{env_name} points to an unavailable tool: {override}")
    for path in candidates:
        if path.is_file():
            return str(path)
    found = shutil.which(name)
    if found:
        return found
    raise RuntimeError(f"{name} was not found; set {env_name} to its executable path")


def find_goose() -> str:
    candidates = [
        Path("/tmp/goose"),
        Path("/tmp/goose-v2026.5/goose"),
        Path("/tmp/goose-v2026.5/bin/goose"),
        Path("/tmp/goose/bin/goose"),
        Path("/tmp/goose/build/goose"),
        Path("/tmp/goose/build/Release/goose"),
        Path.home() / ".local/bin/goose",
    ]
    tmp = Path("/tmp")
    if tmp.is_dir():
        candidates.extend(path for path in tmp.rglob("*goose*") if path.is_file())
    override = os.environ.get("GOOSE")
    if override:
        candidates.insert(0, Path(override))
    path_tool = shutil.which("goose")
    if path_tool:
        candidates.append(Path(path_tool))
    seen: set[Path] = set()
    diagnostics: list[str] = []
    for path in candidates:
        try:
            path = path.resolve()
        except OSError:
            continue
        if path in seen or not path.is_file() or not os.access(path, os.X_OK):
            continue
        seen.add(path)
        try:
            probe = subprocess.run([str(path), "help", "c"], text=True,
                                   stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, timeout=10,
                                   check=False)
            version = subprocess.run([str(path), "version"], text=True,
                                     stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, timeout=10,
                                     check=False)
        except (OSError, subprocess.TimeoutExpired):
            continue
        help_text = probe.stdout or ""
        version_text = version.stdout or ""
        diagnostics.append(f"{path}: {version_text[:50].strip()} {help_text[:150].replace(chr(10), ' ')}")
        if ("--standalone" in help_text and "--header" in help_text and
                ("2026.5" in version_text or "v2026.5" in version_text)):
            return str(path)
    tried = " | ".join(diagnostics[:5])
    raise RuntimeError(
        "Goose v2026.5 compiler was not found (or only the Goose DB migration CLI "
        f"was found); set GOOSE to the compiler executable. Tried: {tried}"
    )


def create_release_build(build_dir: Path, cmake: str) -> Path:
    run([
        cmake, "-S", str(ROOT), "-B", str(build_dir),
        "-DCMAKE_BUILD_TYPE=Release", "-DBUILD_TESTING=ON",
    ], cwd=ROOT)
    return build_dir


def build_core(build_dir: Path, mode: str, cmake: str) -> tuple[Path, Path | None, Path | None]:
    run([cmake, "--build", str(build_dir), "--target", LIB_TARGET,
         "--config", "Release", "--parallel", "2"], cwd=ROOT)
    libraries = list(build_dir.rglob("libtabletfx_core.a"))
    if not libraries:
        raise RuntimeError(f"CMake built {LIB_TARGET}, but libtabletfx_core.a was not found")
    library = libraries[0]
    test_executable = None
    parity_executable = None
    if mode in ("test", "bench"):
        run([cmake, "--build", str(build_dir), "--target", TEST_TARGET, PARITY_TARGET,
             "--config", "Release", "--parallel", "2"], cwd=ROOT)
        possible = list(build_dir.rglob(TEST_TARGET))
        if not possible:
            raise RuntimeError(f"CMake built {TEST_TARGET}, but its executable was not found")
        test_executable = possible[0]
        parity_possible = list(build_dir.rglob(PARITY_TARGET))
        if not parity_possible:
            raise RuntimeError(f"CMake built {PARITY_TARGET}, but its executable was not found")
        parity_executable = parity_possible[0]
    return library, test_executable, parity_executable


def compile_harness(temp: Path, goose: str, library: Path, cxx: str, cc: str) -> Path:
    executable = temp / "fractal_sweep_delay_goose_host"
    common = ["-O2", "-DNDEBUG", "-fno-fast-math"]
    run([
        cxx, "-std=c++20", *common,
        "-I", str(ROOT / "include"),
        "-I", str(ROOT / "src" / "effects" / "generated"),
        "-I", str(ROOT / "tests" / "support"),
        str(HOST), str(ROOT / "tests" / "support" / "sweep_delay_cpp_reference.cpp"),
        str(library),
        "-Wl,--wrap=malloc", "-Wl,--wrap=calloc", "-Wl,--wrap=realloc",
        "-pthread", "-ldl", "-lm", "-o", str(executable),
    ], cwd=ROOT)
    return executable


def report(output: str, mode: str) -> None:
    tests = []
    production_equivalence = []
    noalloc = []
    memory = []
    benchmarks = []
    for line in output.splitlines():
        line = line.strip()
        if line.startswith("TEST "):
            tests.append(line)
        elif line.startswith("PRODUCTION_EQUIV "):
            production_equivalence.append(line)
        elif line.startswith("NOALLOC "):
            noalloc.append(line)
        elif line.startswith("MEMORY "):
            memory.append(line)
        elif line.startswith("BENCH "):
            benchmarks.append(line)

    if mode == "test":
        if not tests:
            raise RuntimeError("host emitted no output-equivalence results")
        if len(production_equivalence) != len(tests):
            raise RuntimeError("host emitted a missing production-wrapper comparison")
        if not noalloc or any("allocations=0" not in line for line in noalloc):
            raise RuntimeError("host emitted a missing or failing no-allocation result")
        print("SweepDelay validation: PASS")
        for line in tests:
            print(line)
        for line in production_equivalence:
            print(line)
        for line in noalloc:
            print(line)
    if mode == "bench":
        if len(benchmarks) != 4 or len(memory) != 2:
            raise RuntimeError("expected two profiles, each with C++ and Goose timing and memory results")
        print("SweepDelay full-path benchmark (48 kHz stereo, 128 frames):")
        for line in memory:
            print(line)
        for line in benchmarks:
            print(line)
    if mode == "test" and not tests:
        raise RuntimeError("test mode did not report comparisons")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("test", "bench", "all"), default="test")
    parser.add_argument("--iterations", type=int, default=2500)
    args = parser.parse_args()
    if not SOURCE.is_file() or not HOST.is_file():
        raise RuntimeError("Goose source or native host is missing")
    goose = find_goose()
    cmake = find_tool("cmake", "CMAKE", [Path("/usr/bin/cmake"), Path("/usr/local/bin/cmake")])
    cxx = find_tool("c++", "CXX", [])
    cc = find_tool("cc", "CC", [])
    with tempfile.TemporaryDirectory(prefix="multifx-sweep-delay-") as temp_name:
        temp = Path(temp_name)
        build_dir = Path("/tmp/multifx-sweep-delay-goose-release")
        build_dir.mkdir(parents=True, exist_ok=True)
        build_dir = create_release_build(build_dir, cmake)
        library, test_executable, parity_executable = build_core(build_dir, args.mode, cmake)
        if test_executable is not None:
            test_output = run([str(test_executable)], cwd=ROOT)
            print(f"PROJECT_TEST {TEST_TARGET}: PASS")
            if test_output.strip():
                print(test_output.rstrip())
        if parity_executable is not None:
            parity_output = run([str(parity_executable)], cwd=ROOT)
            print(f"PROJECT_TEST {PARITY_TARGET}: PASS")
            if parity_output.strip():
                print(parity_output.rstrip())
        executable = compile_harness(temp, goose, library, cxx, cc)
        if args.mode == "all":
            test_output = run([str(executable), "test"], cwd=ROOT)
            report(test_output, "test")
            bench_output = run([str(executable), "bench", str(args.iterations)], cwd=ROOT)
            report(bench_output, "bench")
        elif args.mode == "bench":
            test_output = run([str(executable), "test"], cwd=ROOT)
            report(test_output, "test")
            bench_output = run([str(executable), "bench", str(args.iterations)], cwd=ROOT)
            report(bench_output, "bench")
        else:
            output = run([str(executable), "test"], cwd=ROOT)
            report(output, "test")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:  # surfaced through the Make target as a useful failure
        print(f"sweep-delay-goose: {error}", file=sys.stderr)
        raise SystemExit(1)
