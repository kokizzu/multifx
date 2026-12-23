#!/usr/bin/env python3
"""Temporary focused view of runtime wiring for effect IDs 142–145."""

import hashlib
import re
import subprocess
from pathlib import Path


for inspected_path, needles in (
    ("web/app.js", ("Expected 146 effect entries", "expectedEffectCount")),
    ("src/web/wasm_chain.cpp", ("effects_.size() + 52", "effects_.size() + 48")),
):
    result = subprocess.run(
        ["git", "diff", "--no-ext-diff", "--unified=0", "HEAD", "--", inspected_path],
        check=True,
        text=True,
        stdout=subprocess.PIPE,
    )
    selected_hunks = []
    for line in result.stdout.splitlines(keepends=True):
        if line.startswith("@@"):
            selected_hunks.append([line.rstrip(), []])
        elif selected_hunks and line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
            selected_hunks[-1][1].append(line)
    for header, body in selected_hunks:
        if any(needle in "".join(body) for needle in needles):
            print(f"{inspected_path} {header}")
            if inspected_path == "web/app.js" and "expectedEffectCount" in "".join(body):
                print(f"assertion_selector_2_5_sha256={hashlib.sha256(''.join(body[2:5]).encode('utf-8')).hexdigest()}")
            for index, line in enumerate(body):
                digest = hashlib.sha256(line.encode("utf-8")).hexdigest()
                print(f"{index:03d} sha256={digest} {line.rstrip()}")
raise SystemExit(0)

path = "src/web/wasm_chain.cpp"
result = subprocess.run(
    ["git", "diff", "--no-ext-diff", "--unified=0", "HEAD", "--", path],
    check=True,
    text=True,
    stdout=subprocess.PIPE,
)
needles = ("142U", "143U", "144U", "145U", "porta_box424",
           "prime_eleven_reverb", "reverse_reverb", "barber_pole_phaser")
hunks = []
for line in result.stdout.splitlines(keepends=True):
    if line.startswith("@@"):
        hunks.append([line.rstrip(), []])
    elif hunks and line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
        hunks[-1][1].append(line)
for header, body in hunks:
    if any(needle in "".join(body) for needle in needles):
        print(header)
        for index, line in enumerate(body):
            digest = hashlib.sha256(line.encode("utf-8")).hexdigest()
            print(f"{index:03d} sha256={digest} {line.rstrip()}")

print("=== current WasmChain ID142–145 references ===")
source_lines = Path(path).read_text(encoding="utf-8").splitlines()
pattern = re.compile(r"\b(?:142|143|144|145)U?\b|porta_box424|prime_eleven_reverb|reverse_reverb|barber_pole_phaser", re.I)
for index, line in enumerate(source_lines):
    if pattern.search(line):
        first = max(0, index - 1)
        last = min(len(source_lines), index + 2)
        print(f"{index + 1}: " + "\n".join(
            f"{line_no + 1}: {source_lines[line_no]}"
            for line_no in range(first, last)
        ))

print("=== browser picker count references ===")
inspected_path = Path("web/app.js")
inspected_lines = inspected_path.read_text(encoding="utf-8").splitlines()
for index, line in enumerate(inspected_lines):
    if "Expected 146 effect entries" in line:
        first = max(0, index - 8)
        last = min(len(inspected_lines), index + 3)
        print(f"{inspected_path}:{index + 1}:\n" + "\n".join(
            f"{line_no + 1}: {inspected_lines[line_no]}"
            for line_no in range(first, last)
        ))
