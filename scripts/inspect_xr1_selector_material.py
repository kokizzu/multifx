#!/usr/bin/env python3
"""Print only mixed source hunks needed to construct XR1 selectors."""

from __future__ import annotations

import subprocess
import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    paths = ("scripts/run_cmake.py", "scripts/web.py", "web/app.js")
    for path in paths:
        result = subprocess.run(
            ["git", "diff", "--no-ext-diff", "--unified=0", "--", path],
            cwd=ROOT, text=True, capture_output=True, check=True,
        )
        lines = result.stdout.splitlines()
        groups: list[tuple[str, list[str]]] = []
        header = ""
        current: list[str] = []
        for line in lines:
            if line.startswith("@@"):
                if current:
                    groups.append((header, current))
                    current = []
                header = line
            elif line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
                current.append(line)
            elif current:
                groups.append((header, current))
                current = []
        if current:
            groups.append((header, current))
        for group_header, group in groups:
            content = "\n".join(group).lower()
            keep = (
                (path == "scripts/run_cmake.py" and "bench_phrase_looper" in content)
                or (path == "scripts/web.py" and (
                    "phrase_looper" in content or "phrase-looper" in content
                ))
                or (path == "web/app.js" and (
                    "focusedeffectonly" in content
                    or 'selftest") === "phrase-looper' in content
                    or "looper-cut" in content
                    or "phrase looper" in content
                    or "looperShortCutButton" in "\n".join(group)
                    or "looperCutKeepPercent" in "\n".join(group)
                    or "looperQuantize" in "\n".join(group)
                ))
            )
            if keep:
                digest = hashlib.sha256(("\n".join(group) + "\n").encode()).hexdigest()
                print(f"=== {path} {group_header} sha256={digest} ===")
                for line in group:
                    print(line)
                markers = (
                    ("+def bench_phrase_looper(cmake: str) -> None:", 12),
                    ('+      if (new URLSearchParams(location.search).get("selftest") === "phrase-looper") {', 17),
                )
                for marker, count in markers:
                    for start, candidate in enumerate(group):
                        if candidate == marker and start + count <= len(group):
                            selected = group[start:start + count]
                            digest = hashlib.sha256(
                                ("\n".join(selected) + "\n").encode()
                            ).hexdigest()
                            print(f"SPAN {marker} lines={count} sha256={digest}")


if __name__ == "__main__":
    main()
