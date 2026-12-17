#!/usr/bin/env python3
"""Build the isolated, bounded NAM A2 WebAssembly runtime probe."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess


ROOT = Path(__file__).resolve().parents[1]
SDK_ROOT = Path(os.environ.get("TABLETFX_EMSDK_ROOT", "/tmp/multifx-emsdk"))
OUTPUT_DIR = ROOT / "build" / "web-nam-runtime"
OUTPUT_JS = OUTPUT_DIR / "nam_runtime.mjs"
OUTPUT_WASM = OUTPUT_DIR / "nam_runtime.wasm"

INITIAL_MEMORY_BYTES = 16 * 1024 * 1024
MAXIMUM_MEMORY_BYTES = 128 * 1024 * 1024
MAX_DOCUMENT_BYTES = 16 * 1024 * 1024

CORE_ROOT = ROOT / "third_party" / "NeuralAmpModelerCore"
CORE_SOURCES = [
    "activations.cpp",
    "conv1d.cpp",
    "convnet.cpp",
    "container.cpp",
    "dsp.cpp",
    "get_dsp.cpp",
    "linear.cpp",
    "lstm.cpp",
    "nam_file.cpp",
    "ring_buffer.cpp",
    "sequential.cpp",
    "util.cpp",
    "wav.cpp",
    "wavenet/a2_fast.cpp",
    "wavenet/model.cpp",
    "wavenet/slimmable.cpp",
]


def emscripten_compiler() -> str:
    compiler = shutil.which("em++")
    if compiler is None:
        compiler_path = SDK_ROOT / "upstream" / "emscripten" / "em++"
        if not compiler_path.is_file():
            raise SystemExit(
                "Emscripten 7.0.0 is required; run `make web-toolchain-bootstrap` first."
            )
        compiler = str(compiler_path)

    version = subprocess.run(
        [compiler, "--version"], capture_output=True, text=True, check=True,
    )
    version_text = (version.stdout + version.stderr).strip().splitlines()[0]
    if "7.0.0" not in version_text:
        raise SystemExit(f"Expected Emscripten 7.0.0, found {version_text}.")
    print(f"Using Emscripten: {compiler} ({version_text})", flush=True)
    return compiler


def build_command(compiler: str) -> list[str]:
    nam_root = CORE_ROOT / "NAM"
    dependencies = CORE_ROOT / "Dependencies"
    sources = [
        ROOT / "src" / "web" / "nam_runtime_wasm.cpp",
        ROOT / "src" / "nam" / "model_runtime.cpp",
        ROOT / "src" / "nam" / "post_processor.cpp",
        ROOT / "src" / "nam" / "weights_hash.cpp",
        ROOT / "src" / "nam" / "model_inspector.cpp",
        ROOT / "src" / "nam" / "sha256.cpp",
        *(nam_root / source for source in CORE_SOURCES),
    ]
    return [
        compiler,
        "-std=c++20", "-O3", "-flto", "-fexceptions",
        "-Wall", "-Wextra", "-Wpedantic", "-Wconversion", "-Wshadow",
        "-DNAM_SAMPLE_FLOAT", "-DNAM_ENABLE_A2_FAST",
        "-I", str(ROOT / "include"),
        "-isystem", str(nam_root),
        "-isystem", str(dependencies / "eigen"),
        "-isystem", str(dependencies / "nlohmann"),
        *(str(source) for source in sources),
        "-Wl,--gc-sections",
        "-sMODULARIZE=1", "-sEXPORT_ES6=1",
        "-sEXPORT_NAME=createNamRuntimeModule",
        "-sENVIRONMENT=worker", "-sFILESYSTEM=0",
        "-sALLOW_MEMORY_GROWTH=1",
        f"-sINITIAL_MEMORY={INITIAL_MEMORY_BYTES}",
        f"-sMAXIMUM_MEMORY={MAXIMUM_MEMORY_BYTES}",
        "-sSTACK_SIZE=2097152", "-sDISABLE_EXCEPTION_CATCHING=0",
        "-sEXPORTED_FUNCTIONS=['_malloc','_free','_tf_nam_create_document','_tf_nam_process','_tf_nam_memory_lower_bound_bytes','_tf_nam_processing_failed','_tf_nam_destroy','_tf_nam_last_error_code','_tf_nam_last_error_message']",
        "-sEXPORTED_RUNTIME_METHODS=['UTF8ToString','HEAPU8','HEAPF32']",
        "-o", str(OUTPUT_JS),
    ]


def main() -> None:
    required_sources = [
        CORE_ROOT / "NAM" / "get_dsp.cpp",
        CORE_ROOT / "Dependencies" / "eigen" / "Eigen" / "Core",
        CORE_ROOT / "Dependencies" / "nlohmann" / "json.hpp",
    ]
    missing = [path for path in required_sources if not path.is_file()]
    if missing:
        missing_lines = "\n".join(f"  {path}" for path in missing)
        raise SystemExit(f"Vendored NAM Core is incomplete; missing:\n{missing_lines}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    compiler = emscripten_compiler()
    command = build_command(compiler)
    print("+ " + " ".join(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)

    if not OUTPUT_JS.is_file() or not OUTPUT_WASM.is_file():
        raise SystemExit("Emscripten did not produce both NAM runtime module files.")
    if OUTPUT_JS.stat().st_size == 0 or OUTPUT_WASM.stat().st_size == 0:
        raise SystemExit("Emscripten produced an empty NAM runtime module file.")

    print(
        "Built offline NAM A2 runtime probe: "
        f"{OUTPUT_JS.stat().st_size} JS bytes, "
        f"{OUTPUT_WASM.stat().st_size} WASM bytes; "
        f"linear memory {INITIAL_MEMORY_BYTES // (1024 * 1024)} MiB initial / "
        f"{MAXIMUM_MEMORY_BYTES // (1024 * 1024)} MiB maximum (growth enabled); "
        f"document limit {MAX_DOCUMENT_BYTES // (1024 * 1024)} MiB; filesystem disabled.",
        flush=True,
    )


if __name__ == "__main__":
    main()
