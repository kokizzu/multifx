#!/usr/bin/env python3
"""Build and compare the C++ Dattorro core with its standalone Goose kernel."""

from __future__ import annotations

import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import time


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "dsp" / "dattorro_reverb.goose"
HOST = ROOT / "benchmarks" / "dattorro_reverb_goose_host.cpp"
CPP = ROOT / "src" / "effects" / "dattorro_reverb.cpp"


def find_tool(name: str, environment_name: str, extra: list[Path]) -> Path:
    candidates: list[Path] = []
    override = os.environ.get(environment_name)
    if override:
        candidates.append(Path(override))
    candidates.extend(extra)
    found = shutil.which(name)
    if found:
        candidates.append(Path(found))
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
        except OSError:
            continue
        if resolved.is_file() and os.access(resolved, os.X_OK):
            return resolved
    raise RuntimeError(f"{name} compiler was not found; set {environment_name} if needed")


def find_goose() -> tuple[Path, str]:
    candidates = [
        Path.home() / "go/bin/goose",
        Path.home() / ".local/bin/goose",
        Path("/tmp/goose"),
        Path("/tmp/multifx-goose-v2026.5/goose-v2026.5-linux-x64/goose"),
        Path("/tmp/goose-v2026.5/goose"),
        Path("/tmp/goose-v2026.5/bin/goose"),
    ]
    override = os.environ.get("GOOSE_COMPILER")
    if override:
        candidates.insert(0, Path(override))
    path_tool = shutil.which("goose")
    if path_tool:
        candidates.append(Path(path_tool))
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
        except OSError:
            continue
        if not resolved.is_file() or not os.access(resolved, os.X_OK):
            continue
        version_result = subprocess.run(
            [str(resolved), "version"], capture_output=True, text=True,
            check=False, timeout=10,
        )
        help_result = subprocess.run(
            [str(resolved), "help", "c"], capture_output=True, text=True,
            check=False, timeout=10,
        )
        version = (version_result.stdout + version_result.stderr).strip()
        help_text = (help_result.stdout + help_result.stderr).lower()
        if help_result.returncode == 0 and "standalone" in help_text:
            if not version:
                version = "compiler version unreported"
            return resolved, version
    raise RuntimeError("No executable Goose compiler was found; no download was attempted")


def run(command: list[str], cwd: Path = ROOT) -> None:
    print("+ " + " ".join(command), flush=True)
    subprocess.run(command, cwd=cwd, check=True)


def main() -> int:
    if not SOURCE.is_file() or not HOST.is_file() or not CPP.is_file():
        raise RuntimeError("Goose source, benchmark host, or C++ core is missing")
    goose, version = find_goose()
    cc = find_tool("cc", "CC", [Path("/usr/bin/cc")])
    cxx = find_tool("c++", "CXX", [Path("/usr/bin/c++")])
    print(f"Goose compiler: {version}")
    print("No dependency or model downloads are performed.")

    with tempfile.TemporaryDirectory(prefix="multifx-dattorro-goose-") as temp_name:
        temp = Path(temp_name)
        generated_c = temp / "dattorro_reverb_goose.c"
        generated_h = temp / "dattorro_reverb_goose.h"
        object_file = temp / "dattorro_reverb_goose.o"
        executable = temp / "dattorro_reverb_goose_bench"

        generation_start = time.monotonic()
        run([
            str(goose), "--offline", "--standalone", "--header", str(generated_h),
            "-o", str(generated_c), str(SOURCE),
        ])
        print(f"Goose generation seconds: {time.monotonic() - generation_start:.3f}")

        compile_start = time.monotonic()
        run([
            str(cc), "-std=c11", "-O3", "-DNDEBUG", "-c", str(generated_c),
            "-o", str(object_file),
        ])
        run([
            str(cxx), "-std=c++20", "-O3", "-DNDEBUG", "-Wall", "-Wextra",
            "-Wpedantic", "-I", str(ROOT / "include"), "-I", str(temp),
            str(HOST), str(CPP), str(object_file), "-lm", "-o", str(executable),
        ])
        print(f"Compile seconds: {time.monotonic() - compile_start:.3f}")

        load = os.getloadavg() if hasattr(os, "getloadavg") else (0.0, 0.0, 0.0)
        cpu_name = platform.processor() or platform.machine()
        try:
            for line in Path("/proc/cpuinfo").read_text().splitlines():
                if line.lower().startswith("model name"):
                    cpu_name = line.split(":", 1)[1].strip()
                    break
        except OSError:
            pass
        print(
            f"Benchmark host: {cpu_name}; logical_cpus={os.cpu_count()}; "
            f"load_average={load[0]:.2f}/{load[1]:.2f}/{load[2]:.2f}",
            flush=True,
        )
        benchmark_start = time.monotonic()
        run([str(executable)])
        print(f"Benchmark wall seconds: {time.monotonic() - benchmark_start:.3f}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"benchmark-dattorro-reverb-goose: {error}", file=sys.stderr)
        raise SystemExit(1)
