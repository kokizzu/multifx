#!/usr/bin/env python3
"""Build and verify the isolated XR1 Wow Flutter core without polluting the tree."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src/effects/xr1_wow_flutter.cpp"
HEADER = ROOT / "include/tabletfx/effects/xr1_wow_flutter.hpp"
TEST = ROOT / "tests/test_xr1_wow_flutter.cpp"
BENCH = ROOT / "apps/xr1_wow_flutter_bench.cpp"


def run(command: list[str]) -> None:
    print("+", " ".join(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def compile_and_run(mode: str) -> None:
    for path in (SOURCE, HEADER):
        if not path.is_file():
            raise FileNotFoundError(path)

    compiler = os.environ.get("CXX", "c++")
    with tempfile.TemporaryDirectory(prefix="xr1-wow-flutter-") as temp_dir:
        output = Path(temp_dir) / ("xr1-wow-flutter-" + mode)
        if mode == "test":
            if not TEST.is_file():
                raise FileNotFoundError(TEST)
            sources = [str(SOURCE), str(TEST)]
        elif mode == "bench":
            if not BENCH.is_file():
                raise FileNotFoundError(BENCH)
            sources = [str(SOURCE), str(BENCH)]
        else:
            raise ValueError(mode)
        run([
            compiler,
            "-std=c++20",
            "-O2",
            "-Wall",
            "-Wextra",
            "-Wpedantic",
            "-I",
            str(ROOT / "include"),
            *sources,
            "-o",
            str(output),
        ])
        run([str(output)])


def compile_windows() -> None:
    compiler = shutil.which("x86_64-w64-mingw32-g++")
    if compiler is None:
        raise RuntimeError("x86_64-w64-mingw32-g++ is not installed; Windows cross-compilation was not verified")
    with tempfile.TemporaryDirectory(prefix="xr1-wow-flutter-win-") as temp_dir:
        output = str(Path(temp_dir) / "xr1_wow_flutter.o")
        run([
            compiler,
            "-std=c++20",
            "-O2",
            "-Wall",
            "-Wextra",
            "-Wpedantic",
            "-I",
            str(ROOT / "include"),
            "-c",
            str(SOURCE),
            "-o",
            output,
        ])


def inspect_integration() -> None:
    targets = {
        "CMakeLists.txt": r"add_library\(tabletfx_core|add_executable\(tabletfx_tests|wasm_chain",
        "include/tabletfx/effects.hpp": r"^#include |enum class Effect|class .*Effect",
        "src/web/wasm_chain.cpp": r"^#include|^class .*Chain|^struct .*Chain|effects_\.reserve|effect_type|EffectType|^extern \"C\"",
        "web/app.js": r"effectTypes|effectCatalog|effectCategories|effectPicker|addEffect|selectedEffect|effectType|category.*filter",
        "web/audio-worklet.js": r"effectType|effectKind|effectProcessor|wasm.*effect|addEffect",
        "web/index.html": r"effect-picker|effectPicker|effect-category|category-filter|data-effect",
    }
    for relative_path, pattern in targets.items():
        path = ROOT / relative_path
        if not path.is_file():
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        matches = [index for index, line in enumerate(lines) if re.search(pattern, line, re.IGNORECASE)]
        selected: set[int] = set()
        if relative_path == "CMakeLists.txt":
            selected.update(range(min(len(lines), 165)))
            selected.update(range(365, min(len(lines), 410)))
        elif relative_path == "include/tabletfx/effects.hpp":
            selected.update(range(min(len(lines), 105)))
        elif relative_path == "src/web/wasm_chain.cpp":
            selected.update(range(130, min(len(lines), 330)))
        elif relative_path == "web/app.js":
            selected.update(range(min(len(lines), 180)))
            for index in matches:
                selected.update(range(max(0, index - 2), min(len(lines), index + 3)))
        elif relative_path == "web/audio-worklet.js":
            for index in matches:
                selected.update(range(max(0, index - 2), min(len(lines), index + 3)))
        elif relative_path == "web/index.html":
            selected.update(range(190, min(len(lines), 280)))
        else:
            for index in matches:
                selected.update(range(max(0, index - 2), min(len(lines), index + 3)))
        print(f"\n--- {relative_path} ({len(lines)} lines; showing {len(selected)} relevant lines) ---")
        for index in sorted(selected)[:180]:
            print(f"{index + 1}: {lines[index]}")
        if len(selected) > 180:
            print("[output capped at 180 lines]")


def inspect_file_range(relative_path: str, start: int, end: int) -> None:
    path = (ROOT / relative_path).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        raise ValueError(f"not a repository file: {relative_path}")
    if start < 1 or end < start:
        raise ValueError("line range must be a positive inclusive range")
    lines = path.read_text(encoding="utf-8").splitlines()
    print(f"--- {relative_path}:{start}-{min(end, len(lines))} ({len(lines)} total lines) ---")
    for index in range(start - 1, min(end, len(lines))):
        print(f"{index + 1}: {lines[index]}")


def search_file(relative_path: str, needle: str, context: int = 3) -> None:
    path = (ROOT / relative_path).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        raise ValueError(f"not a repository file: {relative_path}")
    lines = path.read_text(encoding="utf-8").splitlines()
    pattern = re.compile(needle, re.IGNORECASE)
    matches = [index for index, line in enumerate(lines) if pattern.search(line)]
    selected: set[int] = set()
    for index in matches:
        selected.update(range(max(0, index - context), min(len(lines), index + context + 1)))
    print(f"--- {relative_path} search {needle!r}: {len(matches)} matches ---")
    for index in sorted(selected):
        print(f"{index + 1}: {lines[index]}")


def inspect_integration_seams() -> None:
    ranges = {
        "CMakeLists.txt": [(125, 160), (380, 410)],
        "include/tabletfx/effects.hpp": [(1, 95)],
        "include/tabletfx/effects/xr1_wow_flutter.hpp": [(1, 180)],
        "src/web/wasm_chain.cpp": [
            (975, 1005), (1575, 1600), (1690, 1710), (3040, 3080),
            (5375, 5390), (5732, 5748), (5810, 5826), (6288, 6305), (6926, 6942),
        ],
        "web/app.js": [(430, 530), (1610, 1630), (9980, 10010), (32738, 32750), (32858, 32890)],
        "web/audio-worklet.js": [(1, 18), (60, 78), (516, 529), (2114, 2128)],
        "web/index.html": [(214, 280), (1364, 1389)],
        "scripts/web.py": [(945, 960), (1038, 1054), (1600, 1612), (1998, 2012), (2275, 2290)],
    }
    for relative_path, windows in ranges.items():
        for start, end in windows:
            inspect_file_range(relative_path, start, end)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("test", "bench", "windows", "inspect", "inspect-file", "search-file", "inspect-seams"))
    parser.add_argument("file", nargs="?")
    parser.add_argument("start", nargs="?", type=int)
    parser.add_argument("end", nargs="?", type=int)
    parser.add_argument("needle", nargs="?")
    args = parser.parse_args()
    if args.mode == "windows":
        compile_windows()
    elif args.mode == "inspect":
        inspect_integration()
    elif args.mode == "inspect-file":
        if args.file is None or args.start is None or args.end is None:
            raise ValueError("inspect-file requires a repo-relative path and inclusive start/end line numbers")
        inspect_file_range(args.file, args.start, args.end)
    elif args.mode == "search-file":
        if args.file is None or args.needle is None:
            raise ValueError("search-file requires a repo-relative path and regex")
        search_file(args.file, args.needle)
    elif args.mode == "inspect-seams":
        inspect_integration_seams()
    else:
        compile_and_run(args.mode)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
