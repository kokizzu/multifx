#!/usr/bin/env python3
"""Compare current and HEAD browser effect registry slots around ID 146."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout


def names(source: str) -> list[str]:
    match = re.search(r"const EFFECT_NAMES\s*=\s*\[(.*?)\n\];", source, re.S)
    if not match:
        raise RuntimeError("could not find the EFFECT_NAMES array")
    result = []
    for line in match.group(1).splitlines():
        value = re.match(r'\s*("(?:\\.|[^"])*")\s*,?\s*$', line)
        if value:
            result.append(json.loads(value.group(1)))
    return result


def report(label: str, source: str) -> None:
    entries = names(source)
    print(f"{label}: {len(entries)} effect names; last index {len(entries) - 1}")
    for index in range(138, min(len(entries), 147)):
        print(f"  {index}: {entries[index]}")
    for line_number, line in enumerate(source.splitlines(), start=1):
        if "EFFECT_NAMES.push" in line:
            print(f"  push at {line_number}: {line.strip()}")
        if "Crystal Echoes" in line:
            print(f"  Crystal Echoes source line {line_number}: {line.strip()}")


def rows(label: str, source: str) -> None:
    found = re.findall(
        r'<label class="effect-row" data-category="([^"]+)">'
        r'<input type="checkbox" data-effect="(\d+)"[^>]*>.*?'
        r'<span class="effect-name">([^<]+)</span>',
        source,
        re.S,
    )
    print(f"{label}: {len(found)} static effect rows")
    for category, raw_index, name in found:
        index = int(raw_index)
        if index >= 138:
            print(f"  {index}: {category} / {name}")


def main() -> None:
    head_app = git("show", "HEAD:web/app.js")
    worktree_app = (ROOT / "web/app.js").read_text(encoding="utf-8")
    head_html = git("show", "HEAD:web/index.html")
    worktree_html = (ROOT / "web/index.html").read_text(encoding="utf-8")
    report("HEAD web/app.js", head_app)
    report("Worktree web/app.js", worktree_app)
    rows("HEAD web/index.html", head_html)
    rows("Worktree web/index.html", worktree_html)
    print("HEAD registry source lines:")
    source = git("show", "HEAD:web/audio-worklet.js").splitlines()
    for index, line in enumerate(source, start=1):
        if 'EFFECTS.push(' in line:
            print(f"  {index}: {line.strip()}")
    print("Worktree registry source lines around recent effects:")
    source = (ROOT / "web/audio-worklet.js").read_text(encoding="utf-8").splitlines()
    for index, line in enumerate(source, start=1):
        if any(token in line for token in (
            "fractal-custom-shifter", "barber-pole-phaser", "reverse-reverb",
            "porta-box424", "fractal-custom-shifter",
        )):
            print(f"  {index}: {line.strip()}")


if __name__ == "__main__":
    main()
