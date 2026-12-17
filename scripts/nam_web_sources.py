"""Shared Neural Amp Modeler source list for browser WebAssembly builds."""

from __future__ import annotations

from pathlib import Path


NAM_CORE_SOURCE_FILES = (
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
)

NAM_RUNTIME_SOURCE_FILES = (
    "src/nam/model_runtime.cpp",
    "src/nam/post_processor.cpp",
    "src/nam/weights_hash.cpp",
    "src/nam/model_inspector.cpp",
    "src/nam/sha256.cpp",
)


def nam_source_paths(root: Path) -> list[str]:
    core_root = root / "third_party" / "NeuralAmpModelerCore"
    return [
        *(str(root / source) for source in NAM_RUNTIME_SOURCE_FILES),
        *(str(core_root / "NAM" / source) for source in NAM_CORE_SOURCE_FILES),
    ]


def nam_include_arguments(root: Path) -> list[str]:
    core_root = root / "third_party" / "NeuralAmpModelerCore"
    return [
        "-DNAM_SAMPLE_FLOAT",
        "-DNAM_ENABLE_A2_FAST",
        "-isystem", str(core_root / "NAM"),
        "-isystem", str(core_root / "Dependencies" / "eigen"),
        "-isystem", str(core_root / "Dependencies" / "nlohmann"),
    ]
