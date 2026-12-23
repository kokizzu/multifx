#!/usr/bin/env python3
"""Print the exact XR1 Phrase Looper capture records for reconciliation."""

import sys
import hashlib
import inspect
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from xr1_phrase_looper_checkpoint import DOCS_KEY  # noqa: E402
import checkpoint_line_selectors as selector_module  # noqa: E402
from checkpoint_line_selectors import PARTIAL_CHECKPOINT_LINE_SELECTORS  # noqa: E402

for name, needles in (
    ("LATENCY_AND_QUALITY.md", ("Phrase Looper Double",)),
    ("FLAGSHIP_EFFECT_COMPARISON.md", ("Loop & performance / routing",)),
    ("IMPLEMENTATION_CHECKLIST.md", ("XRecer XR1 — Looper / Double",)),
    ("research-state.json", ('"name": "XRecer XR1-inspired Shuffling Looper beat quantization"',)),
):
    print(f"===== {name} =====")
    lines = (ROOT / name).read_text(encoding="utf-8").splitlines()
    found = False
    for index, line in enumerate(lines):
        if any(needle in line for needle in needles):
            found = True
            print(f"{index + 1}: {line}")
            if name == "LATENCY_AND_QUALITY.md":
                for offset, following in enumerate(lines[index + 1:index + 15], index + 2):
                    if following.startswith("## "):
                        break
                    print(f"{offset}: {following}")
    if not found:
        print("No matching record found")

print(f"===== current docs selectors ({DOCS_KEY}) =====")
for path, operations in PARTIAL_CHECKPOINT_LINE_SELECTORS[DOCS_KEY].items():
    print(path)
    for operation in operations:
        print(operation)

        span = operation.get("span") if isinstance(operation, dict) else None
        if not span or "start_prefix" not in span:
            continue
        result = subprocess.run(
            ["git", "diff", "--no-ext-diff", "--unified=0", "--", path],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True,
        )
        body_lines = []
        in_hunk = False
        for line in result.stdout.splitlines(keepends=True):
            if line.startswith("@@"):
                in_hunk = True
                body_lines.append(None)
            elif line.startswith("diff --git"):
                in_hunk = False
            elif in_hunk and line.startswith(("+", "-", "\\")):
                body_lines.append(line)
        matches = [
            index for index, line in enumerate(body_lines)
            if line is not None and line.rstrip("\n").startswith(span["start_prefix"])
        ]
        for index in matches:
            count = span.get("line_count", 1)
            selected = body_lines[index:index + count]
            if len(selected) == count and all(line is not None for line in selected):
                digest = hashlib.sha256("".join(selected).encode("utf-8")).hexdigest()
                print(f"  current worktree span hash: {digest} (lines={count})")

print("===== selector span helper implementations =====")
for name in dir(selector_module):
    if any(word in name.lower() for word in ("span", "selector", "line_patch", "exact_line")) and callable(getattr(selector_module, name)):
        print(f"--- {name} ---")
        print(inspect.getsource(getattr(selector_module, name)))

print("===== selector map source lines =====")
selector_source = (ROOT / "scripts/checkpoint_line_selectors.py").read_text(encoding="utf-8").splitlines()
for index, line in enumerate(selector_source):
    if DOCS_KEY in line or "XR1_PHRASE_LOOPER_DOUBLE_CUT_SELECTORS" in line:
        start = max(0, index - 2)
        end = min(len(selector_source), index + 90)
        for line_number in range(start, end):
            print(f"{line_number + 1}: {selector_source[line_number]}")
