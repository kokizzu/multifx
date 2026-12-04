#!/usr/bin/env python3
"""Test Goose C ABI on an audio worker thread and through Emscripten/WASM."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
GOOSE_SOURCE = ROOT / "benchmarks" / "goose_host_bridge.goose"
NATIVE_HOST = ROOT / "benchmarks" / "goose_host_bridge_native.cpp"
WASM_HOST = ROOT / "benchmarks" / "goose_host_bridge_wasm.cpp"
WINDOWS_HOST = ROOT / "benchmarks" / "goose_host_bridge_windows.cpp"


def run(args: list[str], *, cwd: Path, capture: bool = True) -> str:
    try:
        completed = subprocess.run(
            args,
            cwd=cwd,
            text=True,
            stdout=subprocess.PIPE if capture else None,
            stderr=subprocess.PIPE if capture else None,
            check=False,
        )
    except OSError as exc:
        raise RuntimeError(f"could not start {args[0]!r}: {exc}") from exc
    if completed.returncode:
        raise RuntimeError(
            f"command failed ({completed.returncode}): {args!r}\n"
            f"{(completed.stderr or completed.stdout or '').strip()}"
        )
    return completed.stdout or ""


def find_goose() -> str:
    candidates = [
        shutil.which("goose"),
        "/tmp/multifx-goose-v2026.5/goose-v2026.5-linux-x64/goose",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file() and os.access(candidate, os.X_OK):
            check = subprocess.run([candidate, "toolchain", "--json"], capture_output=True, text=True)
            if check.returncode == 0 and ("compiler" in check.stdout.lower() or '"cc"' in check.stdout.lower()):
                return candidate
    raise RuntimeError("verified Goose language compiler v2026.5 is unavailable")


def compile_goose_c(goose: str, temp: Path, reserve: str) -> tuple[Path, Path]:
    generated_c = temp / "goose_host_bridge.c"
    header = temp / "goose_host_bridge.h"
    run(
        [
            goose,
            "--offline",
            "--standalone",
            "--stack-reserve",
            reserve,
            "--header",
            str(header),
            "-o",
            str(generated_c),
            str(GOOSE_SOURCE),
        ],
        cwd=ROOT,
    )
    if not generated_c.is_file() or not header.is_file():
        raise RuntimeError("Goose did not generate the host C source and ABI header")
    return generated_c, header


def test_native_bridge(goose: str, temp: Path) -> None:
    generated_c, _ = compile_goose_c(goose, temp, "4M")
    c_object = temp / "goose_host_bridge.o"
    executable = temp / "goose_host_bridge_native"
    gcc = shutil.which("gcc")
    gxx = shutil.which("g++")
    if not gcc or not gxx:
        raise RuntimeError("GCC/G++ required for the local native ABI test")
    run([gcc, "-O2", "-fno-fast-math", "-c", str(generated_c), "-o", str(c_object)], cwd=ROOT)
    run(
        [
            gxx,
            "-std=c++20",
            "-O2",
            "-fno-fast-math",
            "-I",
            str(temp),
            str(NATIVE_HOST),
            str(c_object),
            "-pthread",
            "-Wl,--wrap=malloc",
            "-Wl,--wrap=calloc",
            "-Wl,--wrap=realloc",
            "-o",
            str(executable),
        ],
        cwd=ROOT,
    )
    output = run([str(executable)], cwd=ROOT)
    if "GOOSE_HOST_BRIDGE_PASS callbacks=1000 allocations=0 state=8" not in output:
        raise RuntimeError(f"native worker-thread bridge assertion failed: {output.strip()}")
    print(output.strip())


def test_wasm_bridge(goose: str, temp: Path) -> None:
    emxx = shutil.which("em++")
    if not emxx:
        candidate = Path("/tmp/multifx-emsdk/upstream/emscripten/em++")
        emxx = str(candidate) if candidate.is_file() else None
    emcc = shutil.which("emcc")
    if not emcc and emxx:
        candidate = Path(emxx).with_name("emcc")
        emcc = str(candidate) if candidate.is_file() else None
    node = shutil.which("node")
    if not emxx or not emcc or not Path(emcc).is_file() or not node:
        raise RuntimeError("local Emscripten emcc/em++ and Node.js are required for the WASM ABI test")
    generated_c, _ = compile_goose_c(goose, temp, "4M")
    c_object = temp / "goose_host_bridge_wasm.o"
    js = temp / "goose_host_bridge_wasm.js"
    run(
        [
            emcc,
            "-std=c11",
            "-O2",
            "-fno-fast-math",
            "-c",
            str(generated_c),
            "-o",
            str(c_object),
        ],
        cwd=ROOT,
    )
    run(
        [
            emxx,
            "-std=c++20",
            "-O2",
            "-fno-fast-math",
            "-I",
            str(temp),
            "-sWASM=1",
            "-sEXIT_RUNTIME=1",
            "-sINITIAL_MEMORY=33554432",
            "-sMAXIMUM_MEMORY=33554432",
            str(c_object),
            str(WASM_HOST),
            "-o",
            str(js),
        ],
        cwd=ROOT,
    )
    output = run([node, str(js)], cwd=ROOT)
    if "GOOSE_WASM_BRIDGE_PASS callbacks=64 state=8" not in output:
        raise RuntimeError(f"WASM bridge assertion failed: {output.strip()}")
    wasm = js.with_suffix(".wasm")
    if not wasm.is_file():
        raise RuntimeError("Emscripten did not emit the Goose WebAssembly module")
    print(f"{output.strip()} wasm_bytes={wasm.stat().st_size} fixed_heap_bytes=33554432")


def test_windows_cross_build(goose: str, temp: Path) -> None:
    gcc = shutil.which("x86_64-w64-mingw32-gcc")
    gxx = shutil.which("x86_64-w64-mingw32-g++")
    if not gcc or not gxx:
        raise RuntimeError("MinGW-w64 C and C++ compilers are required for the Windows cross-build")
    generated_c, _ = compile_goose_c(goose, temp, "4M")
    c_object = temp / "goose_host_bridge_windows.o"
    executable = temp / "goose_host_bridge_windows.exe"
    run([gcc, "-O2", "-fno-fast-math", "-c", str(generated_c), "-o", str(c_object)], cwd=ROOT)
    run(
        [
            gxx,
            "-std=c++20",
            "-O2",
            "-fno-fast-math",
            "-I",
            str(temp),
            str(WINDOWS_HOST),
            str(c_object),
            "-o",
            str(executable),
        ],
        cwd=ROOT,
    )
    if not executable.is_file() or executable.stat().st_size == 0:
        raise RuntimeError("MinGW did not emit the Goose Windows bridge executable")
    print(f"GOOSE_WINDOWS_BRIDGE_CROSS_BUILD_PASS exe_bytes={executable.stat().st_size} runtime=not-executed")


def main() -> int:
    goose = find_goose()
    with tempfile.TemporaryDirectory(prefix="multifx-goose-bridge-") as temp_dir:
        temp = Path(temp_dir)
        native_temp = temp / "native"
        wasm_temp = temp / "wasm"
        native_temp.mkdir()
        wasm_temp.mkdir()
        windows_temp = temp / "windows"
        windows_temp.mkdir()
        test_native_bridge(goose, native_temp)
        test_wasm_bridge(goose, wasm_temp)
        test_windows_cross_build(goose, windows_temp)
    print("Goose C ABI: native/WASM executed; Windows cross-built only; fixed-buffer callback")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError) as exc:
        print(f"Goose host bridge test failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
