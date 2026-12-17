#!/usr/bin/env python3
"""Build the bounded, isolated NAM metadata-inspector WebAssembly module."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess


ROOT = Path(__file__).resolve().parents[1]
SDK_ROOT = Path(os.environ.get("TABLETFX_EMSDK_ROOT", "/tmp/multifx-emsdk"))
OUTPUT_DIR = ROOT / "build" / "web-nam-inspector"


def main() -> None:
    compiler = shutil.which("em++")
    if compiler is None:
        compiler_path = SDK_ROOT / "upstream" / "emscripten" / "em++"
        if not compiler_path.is_file():
            raise SystemExit("Emscripten 7.0.0 is required; run `make web-toolchain-bootstrap` first.")
        compiler = str(compiler_path)

    version = subprocess.run(
        [compiler, "--version"], capture_output=True, text=True, check=True,
    )
    version_text = (version.stdout + version.stderr).strip().splitlines()[0]
    if "7.0.0" not in version_text:
        raise SystemExit(f"Expected Emscripten 7.0.0, found {version_text}.")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output = OUTPUT_DIR / "nam_inspector.mjs"
    command = [
        compiler,
        "-std=c++20", "-O3", "-flto", "-fexceptions",
        "-Wall", "-Wextra", "-Wpedantic", "-Wconversion", "-Wshadow",
        "-I", str(ROOT / "include"),
        str(ROOT / "src/web/nam_inspector_wasm.cpp"),
        str(ROOT / "src/nam/model_inspector.cpp"),
        str(ROOT / "src/nam/sha256.cpp"),
        "-Wl,--gc-sections",
        "-sMODULARIZE=1", "-sEXPORT_ES6=1",
        "-sEXPORT_NAME=createNamInspectorModule",
        "-sENVIRONMENT=worker", "-sFILESYSTEM=0",
        "-sALLOW_MEMORY_GROWTH=1",
        "-sINITIAL_MEMORY=16777216", "-sMAXIMUM_MEMORY=33554432",
        "-sSTACK_SIZE=1048576", "-sDISABLE_EXCEPTION_CATCHING=0",
        "-sEXPORTED_FUNCTIONS=['_malloc','_free','_tf_nam_inspect','_tf_nam_free_result']",
        "-sEXPORTED_RUNTIME_METHODS=['UTF8ToString','HEAPU8']",
        "-o", str(output),
    ]
    print(f"Using Emscripten: {compiler} ({version_text})", flush=True)
    print("+ " + " ".join(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)
    wasm = OUTPUT_DIR / "nam_inspector.wasm"
    if not output.is_file() or not wasm.is_file():
        raise SystemExit("Emscripten did not produce both inspector module files.")
    print(f"Built isolated NAM metadata inspector: {output.stat().st_size} JS bytes, "
          f"{wasm.stat().st_size} WASM bytes; linear memory capped at 32 MiB.")


if __name__ == "__main__":
    main()
