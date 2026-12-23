#!/usr/bin/env python3
"""Print XR1 checkpoint registry entries and code selector candidates."""

from __future__ import annotations

import hashlib
import importlib
import inspect
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"


def main() -> None:
    sys.path.insert(0, str(SCRIPTS))
    selectors = importlib.import_module("checkpoint_line_selectors")
    publisher = importlib.import_module("publish_checkpoint")
    isolated = importlib.import_module("publish_isolated_checkpoint")
    print("=== generic publisher entry points ===")
    for module in (isolated,):
        for attribute in dir(module):
            value = getattr(module, attribute)
            if callable(value) and not attribute.startswith("_"):
                try:
                    signature = inspect.signature(value)
                except (TypeError, ValueError):
                    signature = "<unknown>"
                print(f"{module.__name__}.{attribute}{signature}")
    print("=== isolated publisher main ===")
    print(inspect.getsource(isolated.main))
    print("=== isolated prepare/load ===")
    print(inspect.getsource(isolated._prepare))
    print(inspect.getsource(isolated._load_publisher))
    return
    selector_source = (SCRIPTS / "checkpoint_line_selectors.py").read_text(
        encoding="utf-8"
    ).splitlines()
    print("=== selector replacement schema ===")
    for number in range(1400, min(1520, len(selector_source))):
        print(f"{number + 1}: {selector_source[number]}")
    print("=== existing replacement selector examples ===")
    examples = 0
    for checkpoint, path_map in selectors.PARTIAL_CHECKPOINT_LINE_SELECTORS.items():
        for path, operations in path_map.items():
            for operation in operations:
                if isinstance(operation, dict) and "replace" in operation:
                    print(f"{checkpoint} {path}: {operation['replace']!r}")
                    examples += 1
                    if examples >= 3:
                        break
            if examples >= 3:
                break
        if examples >= 3:
            break
    publish_source = (ROOT / "make" / "publish.mk").read_text(
        encoding="utf-8"
    ).splitlines()
    print("=== existing publish plan targets ===")
    for number, line in enumerate(publish_source, 1):
        if "plan" in line.lower() and not line.startswith("\t"):
            print(f"make/publish.mk:{number}: {line}")
    return
    for name, module in (("publish_checkpoint", publisher),
                         ("publish_isolated_checkpoint", isolated)):
        print(f"=== {name} ===")
        for attribute in dir(module):
            value = getattr(module, attribute)
            if isinstance(value, dict):
                matches = {key: item for key, item in value.items()
                           if "xr1-phrase-looper" in str(key)}
                if matches:
                    print(f"{attribute}={matches!r}")
            elif isinstance(value, (tuple, list, set, frozenset)):
                matches = [item for item in value if "xr1-phrase-looper" in str(item)]
                if matches:
                    print(f"{attribute}={matches!r}")
    print("=== selector maps ===")
    for attribute in dir(selectors):
        value = getattr(selectors, attribute)
        if isinstance(value, dict):
            matches = {key: item for key, item in value.items()
                       if "xr1-phrase-looper" in str(key)}
            if matches:
                print(f"{attribute}={matches!r}")

    for path, needles in {
        "CMakeLists.txt": ("tabletfx_phrase_looper_bench",),
        "scripts/run_cmake.py": ("bench-phrase-looper", "bench_phrase_looper"),
        "make/effects.mk": ("test-phrase-looper", "tabletfx_looper_tests", "web-test-phrase-looper",
                             "bench-phrase-looper"),
        "src/web/wasm_chain.cpp": ("looper_cut", "looper_double"),
        "web/audio-worklet.js": ("looper-cut", "looper-double"),
        "web/index.html": ("looper-double", "looper-cut"),
        "web/app.js": ("test-phrase-looper", "sendLooperCut"),
        "scripts/web.py": ("test-phrase-looper",),
    }.items():
        file_path = ROOT / path
        if not file_path.exists():
            continue
        lines = file_path.read_text(encoding="utf-8").splitlines()
        print(f"=== {path} candidate line hashes ===")
        for index, line in enumerate(lines, 1):
            if any(needle in line for needle in needles):
                added = ("+" + line + "\n").encode("utf-8")
                print(f"{index}: sha256={hashlib.sha256(added).hexdigest()} {line}")

    print("=== changed code groups (cached and worktree independently) ===")
    code_paths = (
        "CMakeLists.txt", "include/tabletfx/effects/looper.hpp",
        "make/effects.mk", "scripts/run_cmake.py", "tests/test_looper.cpp",
        "src/web/wasm_chain.cpp", "web/app.js", "web/audio-worklet.js",
        "web/index.html", "scripts/web.py",
    )
    for source_name, args in (("HEAD→index", ["diff", "--cached"]),
                              ("index→worktree", ["diff"])):
        print(f"--- {source_name} ---")
        for path in code_paths:
            result = subprocess.run(
                ["git", *args, "--no-ext-diff", "--unified=0", "--", path],
                cwd=ROOT, text=True, capture_output=True, check=True,
            )
            lines = result.stdout.splitlines(keepends=True)
            groups: list[tuple[str, list[str]]] = []
            current: list[str] = []
            current_header = ""
            for line in lines:
                if line.startswith("@@"):
                    if current:
                        groups.append((current_header, current))
                        current = []
                    current_header = line.rstrip("\n")
                elif line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
                    current.append(line)
                else:
                    if current:
                        groups.append((current_header, current))
                        current = []
            if current:
                groups.append((current_header, current))
            if not groups:
                continue
            print(f"{path}: {len(groups)} changed groups")
            for group_index, (header, group) in enumerate(groups, 1):
                content = "".join(group).lower()
                terms_by_path = {
                    "CMakeLists.txt": ("tabletfx_phrase_looper",),
                    "include/tabletfx/effects/looper.hpp": ("double_loop", "cut_after_frames"),
                    "make/effects.mk": ("phrase-looper",),
                    "scripts/run_cmake.py": ("bench-phrase-looper", "phrase_looper"),
                    "tests/test_looper.cpp": ("cut_after_frames", "double_and_cut", "looper_double", "looper_cut"),
                    "src/web/wasm_chain.cpp": ("looper_cut", "looper_double"),
                    "web/app.js": ("looper-cut", "looper-double", "phrase looper", "phrase-looper"),
                    "web/audio-worklet.js": ("looper-cut", "looper-double"),
                    "web/index.html": ("looper-cut", "looper-double", "double copies", "short cut", "quantize", "data-looper-command=\"7\""),
                    "scripts/web.py": ("phrase_looper", "test-phrase-looper"),
                }
                if not any(term in content for term in terms_by_path.get(path, ())):
                    continue
                digest = hashlib.sha256("".join(group).encode("utf-8")).hexdigest()
                first = group[0].rstrip("\n")
                last = group[-1].rstrip("\n")
                print(f"  group={group_index} hunk={header} lines={len(group)} sha256={digest}")
                print(f"    first={first[:180]}")
                if last != first:
                    print(f"    last={last[:180]}")
                if len(group) <= 24 or (
                    path == "scripts/run_cmake.py" and "bench_phrase_looper" in content
                ) or (
                    path == "web/app.js" and "focusedeffectonly" in content
                ):
                    for changed_line in group:
                        print(f"    {hashlib.sha256(changed_line.encode('utf-8')).hexdigest()} {changed_line.rstrip()}")


if __name__ == "__main__":
    main()
