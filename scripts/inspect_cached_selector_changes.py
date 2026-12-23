#!/usr/bin/env python3
"""Show exact selector and publisher diffs for the cached-index repair review."""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

for path in (
    "scripts/checkpoint_line_selectors.py",
    "scripts/test_checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
):
    result = subprocess.run(
        ["git", "diff", "--no-ext-diff", "--unified=0", "--", path],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    if result.returncode:
        raise SystemExit(result.stderr.strip())
    print(f"===== {path} exact worktree diff =====")
    print(result.stdout or "(no unstaged diff)", end="" if result.stdout.endswith("\n") else "\n")

for rev in ("HEAD", "origin/main"):
    source = subprocess.run(
        ["git", "show", f"{rev}:scripts/publish_checkpoint.py"],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    if source.returncode:
        raise SystemExit(source.stderr.strip())
    lines = source.stdout.splitlines()
    hits = [i for i, line in enumerate(lines) if "verify_partial_staging(checkpoint, staged_paths)" in line]
    print(f"===== {rev} cached-index validation =====")
    if not hits:
        print("missing staged-path validation")
    for index in hits:
        for line_no in range(max(0, index - 6), min(len(lines), index + 5)):
            print(f"{line_no + 1}: {lines[line_no]}")

source = subprocess.run(
    ["git", "show", "HEAD:scripts/checkpoint_line_selectors.py"],
    cwd=ROOT, capture_output=True, text=True, check=True,
).stdout.splitlines()
marker = 'STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-flanger-auto-depth"]'
matches = [i for i, line in enumerate(source) if line.startswith(marker)]
print("===== HEAD Auto Depth cached selector block =====")
print("HEAD Flanger selector assignments:")
for index, line in enumerate(source):
    if "STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS" in line and "flanger" in line:
        print(f"{index + 1}: {line}")
if len(matches) != 1:
    print(f"expected one block, found {len(matches)}")
else:
    for index in range(matches[0], min(len(source), matches[0] + 70)):
        print(f"{index + 1}: {source[index]}")

tests = (ROOT / "scripts/test_checkpoint_line_selectors.py").read_text(encoding="utf-8").splitlines()
print("===== selector test insertion context =====")
for index, line in enumerate(tests[:70], 1):
    print(f"{index}: {line}")
print("===== selector test tail =====")
for index, line in enumerate(tests[-45:], max(0, len(tests) - 45) + 1):
    print(f"{index}: {line}")
