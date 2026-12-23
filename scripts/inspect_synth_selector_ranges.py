#!/usr/bin/env python3
"""Print zero-context hunk indexes and exact line-range digests for Synthverb."""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATHS = (
    "CMakeLists.txt",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "research-state.json",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/web.py",
    "src/web/wasm_chain.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
KEYWORDS = (
    "synth-texture-reverb", "synth_texture_reverb", "Synth Texture Reverb",
    "Synthverb", "synthTextureReverb", "SYNTH_TEXTURE_REVERB",
    "line selector", "line_partial", "select_checkpoint_line_patch",
    "PUBLISH_CHECKPOINTS += synth-texture-reverb",
)


def diff_for(path: str) -> str:
    result = subprocess.run(
        ["git", "diff", "--no-ext-diff", "--unified=0", "--", path],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def main() -> None:
    for path in PATHS:
        diff = diff_for(path)
        if not diff:
            continue
        print(f"===== {path} =====")
        header: str | None = None
        body: list[str] = []

        def flush() -> None:
            if header is None:
                return
            print(f"{header} operations={len(body)}")
            hits = [i for i, line in enumerate(body) if any(key in line for key in KEYWORDS)]
            indices: set[int] = set()
            for index in hits:
                indices.update(range(max(0, index - 3), min(len(body), index + 4)))
            if path in {
                "FLAGSHIP_EFFECT_COMPARISON.md", "IMPLEMENTATION_CHECKLIST.md",
                "LATENCY_AND_QUALITY.md", "research-state.json", "CMakeLists.txt",
                "make/publish.mk", "scripts/web.py",
            }:
                indices.update(range(len(body)))
            if path == "web/app.js":
                for index, line in enumerate(body):
                    if 'get("selftest") === "synth-texture-reverb"' in line:
                        boundary = next(
                            (j for j in range(index + 1, len(body))
                             if 'get("selftest") === "euclidean-delay"' in body[j]),
                            len(body),
                        )
                        indices.update(range(index, boundary))
            for index in sorted(indices):
                line = body[index]
                if line.startswith(("+", "-")):
                    print(f"  {index}: {line}")
            if body:
                digest = hashlib.sha256("".join(body).encode("utf-8")).hexdigest()
                print(f"  FULL_HUNK_SHA256 {digest}")

        for line in diff.splitlines(keepends=True):
            if line.startswith("@@"):
                flush()
                header = line.rstrip("\n")
                body = []
            elif header is not None:
                if line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
                    body.append(line)
        flush()


if __name__ == "__main__":
    main()
