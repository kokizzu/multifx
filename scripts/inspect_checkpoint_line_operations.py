#!/usr/bin/env python3
"""Read-only staged-diff verifier for an explicitly selected checkpoint."""

from __future__ import annotations

import argparse
import importlib.util
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        check=True,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return result.stdout


def checkpoint_registry():
    path = Path(__file__).resolve().parent / "publish_checkpoint.py"
    spec = importlib.util.spec_from_file_location("publish_checkpoint", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load checkpoint selectors from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def sections(diff: str) -> list[tuple[str, list[str]]]:
    result: list[tuple[str, list[str]]] = []
    current_path: str | None = None
    current_lines: list[str] = []
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            if current_path is not None:
                result.append((current_path, current_lines))
            match = re.match(r"diff --git a/(.+) b/(.+)$", line)
            current_path = match.group(2) if match else None
            current_lines = []
        elif current_path is not None:
            current_lines.append(line)
    if current_path is not None:
        result.append((current_path, current_lines))
    return result


def changed_lines(lines: list[str]) -> list[str]:
    return [
        line[1:]
        for line in lines
        if line.startswith(("+", "-")) and not line.startswith(("+++", "---"))
    ]


def hunks(lines: list[str]) -> list[tuple[str, list[str]]]:
    result: list[tuple[str, list[str]]] = []
    header: str | None = None
    body: list[str] = []
    for line in lines:
        if line.startswith("@@ "):
            if header is not None:
                result.append((header, body))
            header = line
            body = []
        elif header is not None:
            body.append(line)
    if header is not None:
        result.append((header, body))
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--path", action="append", default=[],
                        help="Limit displayed shared hunks to an allowed staged path")
    args = parser.parse_args()
    registry = checkpoint_registry()
    try:
        allowed_paths, _message = registry.CHECKPOINTS[args.checkpoint]
    except KeyError:
        parser.error(f"unknown checkpoint: {args.checkpoint}")
    partial_markers = registry.PARTIAL_CHECKPOINT_HUNKS.get(args.checkpoint, {})
    allowed = set(allowed_paths)
    unknown_review_paths = sorted(set(args.path) - allowed)
    if unknown_review_paths:
        parser.error("review path is outside the checkpoint allowlist: " + ", ".join(unknown_review_paths))
    staged = set(filter(None, git("diff", "--cached", "--name-only").splitlines()))
    unexpected = sorted(staged - allowed)
    if unexpected:
        print("FAIL: staged paths outside checkpoint allowlist:")
        for path in unexpected:
            print(f"  {path}")
        return 1
    if any(path.startswith(".github/workflows/") for path in staged):
        print("FAIL: a GitHub Actions workflow is staged")
        return 1
    missing_review_paths = sorted(set(args.path) - staged)
    if missing_review_paths:
        parser.error("review path is not staged: " + ", ".join(missing_review_paths))

    diff = git("diff", "--cached", "--no-ext-diff", "--unified=0", "--", *sorted(staged))
    staged_sections = sections(diff)
    errors: list[str] = []
    changes = {path: changed_lines(lines) for path, lines in staged_sections}
    if {path for path, _lines in staged_sections} != staged:
        errors.append("staged diff paths do not match the staged name-only inventory")

    for path, lines in staged_sections:
        for index, (_header, body) in enumerate(hunks(lines), start=1):
            markers = partial_markers.get(path, ())
            additions_deletions = changed_lines(body)
            if markers and not any(
                marker in line for marker in markers for line in additions_deletions
            ):
                errors.append(f"{path}: staged hunk {index} has no checkpoint selector marker")

    if args.checkpoint == "crisscross-delay":
        wasm_lines = changes.get("src/web/wasm_chain.cpp", [])
        added_count = [line for line in wasm_lines if "effects_.size() + 46" in line]
        removed_count = [line for line in wasm_lines if "effects_.size() + 45" in line]
        if len(added_count) != 1 or "Crisscross Delay at optional ID 139" not in added_count[0]:
            errors.append("expected exactly one +46 effect slot-count line for optional ID 139")
        if len(removed_count) != 1 or "Crystal Echoes at optional ID 138" not in removed_count[0]:
            errors.append("expected the preceding +45 Crystal slot-count line to be replaced")
        forbidden = (
            "MultibandCompressor", "multiband", "band_parameters.mute",
            "band_parameters.muted", "Db12", "Db24",
            "TwelveDbPerOctave", "TwentyFourDbPerOctave",
        )
        for token in forbidden:
            if any(token in line for line in wasm_lines):
                errors.append(f"src/web/wasm_chain.cpp: unexpected Multiband marker {token!r}")
        if "src/web/wasm_chain.cpp" not in staged:
            errors.append("Crisscross WASM bridge is not staged")
        if "offline_render.cpp" in staged:
            errors.append("web-only Crisscross stage must not change native CLI parity")
        documentation = "\n".join(
            line for path in ("EFFECTS_MATRIX.md", "RESEARCH.md", "LATENCY_AND_QUALITY.md")
            for line in changes.get(path, [])
        )
        if "web-only" not in documentation or "79-stage native CLI parity" not in documentation:
            errors.append("documentation must retain web-only status and the 79-stage CLI parity count")
        required_shared = {
            "web/app.js": ("Crisscross Delay", "139", "140"),
            "web/audio-worklet.js": ("crisscross-delay",),
            "scripts/web.py": ("crisscross_delay", "crisscross-delay"),
            "make/effects.mk": ("test-crisscross-delay", "web-test-crisscross-delay", "bench-crisscross-delay"),
            "research-state.json": ("Line 6 Crisscross Delay",),
        }
        for path, markers in required_shared.items():
            joined = "\n".join(changes.get(path, []))
            for marker in markers:
                if marker not in joined:
                    errors.append(f"{path}: required Crisscross marker {marker!r} is absent")
    elif args.checkpoint == "fractal-crystal-echoes":
        wasm_lines = changes.get("src/web/wasm_chain.cpp", [])
        if not any("effects_.size() + 45" in line and "Crystal Echoes at optional ID 138" in line for line in wasm_lines):
            errors.append("Crystal slot-count correction (+45) is absent from staged WASM changes")
        if "src/web/wasm_chain.cpp" not in staged:
            errors.append("Crystal WASM integration is not staged")
        forbidden = (
            "MultibandCompressor", "multiband", "band_parameters.mute",
            "band_parameters.muted", "Db12", "Db24",
            "TwelveDbPerOctave", "TwentyFourDbPerOctave",
        )
        for token in forbidden:
            if any(token in line for line in wasm_lines):
                errors.append(f"src/web/wasm_chain.cpp: unexpected Multiband marker {token!r}")

    print(f"Checkpoint: {args.checkpoint}")
    print(f"Index-only staged paths: {len(staged)}")
    for path in sorted(staged):
        print(f"  {path}")
    review_paths = set(args.path) or {
        "CMakeLists.txt", "EFFECTS_MATRIX.md", "FLAGSHIP_EFFECT_COMPARISON.md",
        "IMPLEMENTATION_CHECKLIST.md", "LATENCY_AND_QUALITY.md", "RESEARCH.md",
        "research-state.json", "make/effects.mk", "make/publish.mk",
        "scripts/publish_checkpoint.py", "scripts/run_cmake.py", "scripts/web.py",
        "src/web/wasm_chain.cpp", "web/app.js", "web/audio-worklet.js", "web/index.html",
    }
    print("Index-only shared-file hunks:")
    for path, lines in staged_sections:
        if path not in review_paths:
            continue
        for header, body in hunks(lines):
            print(f"  {path} {header}")
            for line in changed_lines(body):
                print(f"    {line}")
    if errors:
        print("FAIL:")
        for error in errors:
            print(f"  {error}")
        return 1
    print("PASS: index-only allowlist, Crisscross shared hunks, web-only CLI parity, no workflows/Multiband changes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
