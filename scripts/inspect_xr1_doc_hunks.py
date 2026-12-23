#!/usr/bin/env python3
"""Print only current XR1 documentation diff operations for exact selection."""

from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]
PATHS = (
    "scripts/publish_isolated_checkpoint.py",
)
TERMS = (
    "xr1",
    "looper",
    "play once",
    "phrase",
    "Loop & performance / routing",
    "XRecer XR1 — Looper",
    "PRC-07",
    "XRecer XR1-inspired Shuffling Looper beat quantization",
    "Loop Double",
    "V1.1.0",
    "manual revision",
    "Phrase Looper Double",
    "make test-phrase-looper",
    "make web-test-phrase-looper",
    "192,000 frames",
)


def main() -> None:
    for label, mode in (("combined against HEAD", ["HEAD"]),):
        print(f"=== {label} ===")
        for path in PATHS:
            command = ["git", "diff", *mode, "--no-ext-diff", "--unified=0", "--", path]
            result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, check=True)
            sections = result.stdout.split("diff --git ")
            for section in sections:
                if not section:
                    continue
                lines = section.splitlines()
                hunk = []
                current_header = None
                selected = []
                for line in lines:
                    if line.startswith("@@"):
                        if current_header and any(any(term in item for term in TERMS) for item in hunk):
                            selected.append((current_header, hunk))
                        current_header = line
                        hunk = []
                    elif current_header and (line.startswith("+") or line.startswith("-")):
                        hunk.append(line)
                if current_header and any(any(term in item for term in TERMS) for item in hunk):
                    selected.append((current_header, hunk))
                for header, operations in selected:
                    print(f"--- {path} {header} ---")
                    for index, operation in enumerate(operations):
                        print(f"{index}: {operation}")


if __name__ == "__main__":
    main()
