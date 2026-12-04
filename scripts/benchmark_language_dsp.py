#!/usr/bin/env python3
"""Compare fixed-buffer Goose and C++ DSP kernels without fetching packages."""

from __future__ import annotations

import math
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
CPP_SOURCE = ROOT / "benchmarks" / "language_dsp_cpp.cpp"
GOOSE_SOURCE = ROOT / "benchmarks" / "language_dsp_goose.goose"
CALLBACK_BUDGET_NS = 128 / 48_000 * 1_000_000_000
EXPECTED = {"noop": 0, "drive": 0, "filter": 8, "delay": 520, "chain": 528}
REPETITIONS = 5


def run(args: list[str], *, capture: bool = True) -> str:
    completed = subprocess.run(
        args,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
        check=False,
    )
    if completed.returncode:
        detail = (completed.stderr or completed.stdout or "").strip()
        raise RuntimeError(f"command failed ({completed.returncode}): {args!r}\n{detail}")
    return completed.stdout or ""


def find_goose() -> str:
    home = Path.home()
    candidates = {
        shutil.which("goose"),
        str(home / "go" / "bin" / "goose"),
        str(home / ".local" / "bin" / "goose"),
        "/usr/local/bin/goose",
        "/opt/goose/goose",
        "/tmp/multifx-goose-v2026.5/goose",
        str(home / "go" / "src" / "goose" / "build" / "goose"),
        str(home / "go" / "src" / "goose" / "build" / "Release" / "goose"),
        str(home / "go" / "src" / "goose" / "build" / "Debug" / "goose"),
    }
    for pattern in ("*/build/goose", "*/build/Release/goose", "*/build/Debug/goose"):
        candidates.update(str(path) for path in (home / "go" / "src").glob(pattern))
    candidates.update(
        str(path) for path in Path("/tmp/multifx-goose-v2026.5").rglob("goose")
    )
    rejected: list[str] = []
    for candidate in sorted(path for path in candidates if path):
        if not Path(candidate).is_file() or not os.access(candidate, os.X_OK):
            continue
        for args in ([candidate, "toolchain", "--json"],):
            try:
                toolchain = run(list(args)).strip().lower()
            except RuntimeError:
                continue
            if "compiler" in toolchain or '"cc"' in toolchain or "goose_home" in toolchain:
                return candidate
        rejected.append(candidate)
    message = "Goose language compiler not found; no downloads or installs were attempted"
    if rejected:
        message += "; non-language executable(s) rejected: " + ", ".join(rejected)
    return _raise(message)


def _raise(message: str) -> str:
    raise RuntimeError(message)


def compiler_version(compiler: str) -> str:
    for args in ([compiler, "-dumpfullversion"], [compiler, "--version"]):
        try:
            output = run(list(args)).strip().splitlines()
        except RuntimeError:
            continue
        if output:
            return output[0]
    return "unknown"


def parse_results(output: str) -> dict[str, dict[str, float | int]]:
    parsed: dict[str, dict[str, float | int]] = {}
    for line in output.splitlines():
        fields = line.split()
        if not fields or fields[0] != "RESULT":
            continue
        if len(fields) != 11:
            raise RuntimeError(f"unexpected benchmark output: {line!r}")
        name = fields[1]
        values = [int(value) for value in fields[2:10]]
        checksum = float(fields[10])
        parsed[name] = {
            "p50_ns": values[0],
            "p95_ns": values[1],
            "p99_ns": values[2],
            "p999_ns": values[3],
            "max_ns": values[4],
            "avg_ns": values[5],
            "deadline_misses": values[6],
            "state_bytes": values[7],
            "checksum": checksum,
        }
    if set(parsed) != set(EXPECTED):
        raise RuntimeError(f"expected {sorted(EXPECTED)}, got {sorted(parsed)}")
    for name, result in parsed.items():
        if result["state_bytes"] != EXPECTED[name]:
            raise RuntimeError(f"incorrect {name} state byte count: {result['state_bytes']}")
        if not math.isfinite(float(result["checksum"])):
            raise RuntimeError(f"non-finite {name} checksum")
    return parsed


def median_results(runs: list[dict[str, dict[str, float | int]]]) -> dict[str, dict[str, float | int]]:
    result: dict[str, dict[str, float | int]] = {}
    for name in EXPECTED:
        result[name] = {}
        for key in runs[0][name]:
            samples = [float(run[name][key]) for run in runs]
            result[name][key] = statistics.median(samples)
    return result


def compile_and_measure() -> int:
    goose = find_goose()
    cxx = shutil.which("g++") or shutil.which("clang++")
    cc = shutil.which("gcc") or shutil.which("clang")
    if not cxx or not cc:
        raise RuntimeError("a matching C++ and C compiler are required; nothing was installed")

    cxx_version = compiler_version(cxx)
    cc_version = compiler_version(cc)
    if cxx_version != cc_version:
        raise RuntimeError(
            "compiler versions differ; use matching C/C++ compiler drivers for a fair comparison: "
            f"C++={cxx_version}, C={cc_version}"
        )

    goose_version = run([goose, "version"]).strip().replace("\n", " / ")
    with tempfile.TemporaryDirectory(prefix="multifx-language-dsp-") as temp_dir:
        temp = Path(temp_dir)
        cpp_exe = temp / "dsp-cpp"
        goose_exe = temp / "dsp-goose"
        run(
            [
                cxx,
                "-std=c++20",
                "-O2",
                "-DNDEBUG",
                "-ffp-contract=off",
                "-fno-fast-math",
                str(CPP_SOURCE),
                "-o",
                str(cpp_exe),
            ]
        )
        run(
            [
                goose,
                "build",
                "--offline",
                "-O2",
                "--cc",
                cc,
                "-o",
                str(goose_exe),
                str(GOOSE_SOURCE),
            ]
        )

        cpp_runs: list[dict[str, dict[str, float | int]]] = []
        goose_runs: list[dict[str, dict[str, float | int]]] = []
        raw_first: dict[str, str] = {}
        for repetition in range(REPETITIONS):
            order = ((goose_exe, goose_runs), (cpp_exe, cpp_runs))
            if repetition % 2:
                order = tuple(reversed(order))
            for exe, destination in order:
                output = run([str(exe)])
                if repetition == 0:
                    raw_first[exe.name] = output
                destination.append(parse_results(output))

        cpp = median_results(cpp_runs)
        goose_data = median_results(goose_runs)
        for name in EXPECTED:
            csum = float(cpp[name]["checksum"])
            gsum = float(goose_data[name]["checksum"])
            if not math.isclose(csum, gsum, rel_tol=1e-5, abs_tol=1e-3):
                raise RuntimeError(
                    f"Goose/C++ output mismatch for {name}: Goose={gsum}, C++={csum}; "
                    f"first-run records: Goose={goose_runs[0][name]}, C++={cpp_runs[0][name]}\n"
                    f"Goose diagnostic:\n{raw_first.get('dsp-goose', '')}\n"
                    f"C++ diagnostic:\n{raw_first.get('dsp-cpp', '')}"
                )

        print("DSP language comparison: same fixed-buffer kernels, 5 alternating runs")
        print(f"Goose: {goose_version}")
        print(f"C++ compiler: {cxx} ({cxx_version}); Goose C compiler: {cc} ({cc_version})")
        print("Compiler optimization: -O2; fast-math off; no package fetches during benchmark")
        print("Audio shape: stereo, 48 kHz, 128 frames; callback budget: 2.667 ms")
        print(f"Executable size: C++={cpp_exe.stat().st_size} bytes, Goose={goose_exe.stat().st_size} bytes")
        print("Latency buckets: 10 ns; displayed percentiles are medians across five runs")
        print()
        print(
            "workload  state B  C++ avg %  Goose avg %  avg ratio G/C  C++ p99 %  "
            "Goose p99 %  p99 ratio G/C  misses C/G"
        )
        for name in EXPECTED:
            c = cpp[name]
            g = goose_data[name]
            c_avg = float(c["avg_ns"]) / CALLBACK_BUDGET_NS * 100
            c_p99 = float(c["p99_ns"]) / CALLBACK_BUDGET_NS * 100
            g_avg = float(g["avg_ns"]) / CALLBACK_BUDGET_NS * 100
            g_p99 = float(g["p99_ns"]) / CALLBACK_BUDGET_NS * 100
            avg_ratio = float(g["avg_ns"]) / max(1.0, float(c["avg_ns"]))
            ratio = float(g["p99_ns"]) / max(1.0, float(c["p99_ns"]))
            print(
                f"{name:<8} {EXPECTED[name]:>7} {c_avg:>10.4f} {g_avg:>12.4f} "
                f"{avg_ratio:>13.3f} {c_p99:>10.4f} {g_p99:>12.4f} {ratio:>13.3f} "
                f"{int(c['deadline_misses'])}/{int(g['deadline_misses'])}"
            )
        print()
        print("Median callback timing (ns): avg / p50 / p95 / p99 / p99.9 / max")
        for name in EXPECTED:
            c = cpp[name]
            g = goose_data[name]
            keys = ("avg_ns", "p50_ns", "p95_ns", "p99_ns", "p999_ns", "max_ns")
            print(f"{name:<8} C++   " + " / ".join(str(int(c[key])) for key in keys))
            print(f"{name:<8} Goose " + " / ".join(str(int(g[key])) for key in keys))
        print()
        print(
            "State bytes count only effect-owned mutable state: drive 0, filter 8, "
            "delay 520, combined chain 528. They exclude shared audio buffers and benchmark histograms."
        )
        print(
            "The percentage is one audio callback thread's execution time divided by its 128-frame "
            "deadline; full application RSS and Windows audio-device behavior are not measured here."
        )
        print(
            "Callback timing includes the two clock reads. The no-op row shows their measurement "
            "floor; very small effects should be treated as upper-bound estimates."
        )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(compile_and_measure())
    except (OSError, RuntimeError) as exc:
        print(f"benchmark failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
