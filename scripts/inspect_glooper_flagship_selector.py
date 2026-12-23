#!/usr/bin/env python3
"""Show the Glooper publish selector and current comparison-table context."""

from pathlib import Path
import re
import json


ROOT = Path(__file__).resolve().parents[1]
PUBLISHER_FILES = (
    ROOT / "scripts/publish_isolated_checkpoint.py",
    ROOT / "scripts/publish_checkpoint.py",
    ROOT / "scripts/checkpoint_line_selectors.py",
    ROOT / "scripts/test_checkpoint_line_selectors.py",
)
COMPARISON = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"


def print_context(label: str, lines: list[str], matching: list[int], radius: int) -> None:
    print(f"## {label}")
    shown: set[int] = set()
    for index in matching:
        start = max(0, index - radius)
        end = min(len(lines), index + radius + 1)
        for line_index in range(start, end):
            if line_index in shown:
                continue
            shown.add(line_index)
            print(f"{line_index + 1}: {lines[line_index]}")


def main() -> int:
    comparison_lines = COMPARISON.read_text(encoding="utf-8").splitlines()
    for publisher_path in PUBLISHER_FILES:
        publisher_lines = publisher_path.read_text(encoding="utf-8").splitlines()
        label = str(publisher_path.relative_to(ROOT))
        if publisher_path.name == "checkpoint_line_selectors.py":
            start = next(i for i, line in enumerate(publisher_lines) if line.startswith('PARTIAL_CHECKPOINT_LINE_SELECTORS["glooper"] ='))
            end = next(i for i in range(start + 1, len(publisher_lines)) if publisher_lines[i].startswith('STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["glooper"] ='))
            print(f"## {label} Glooper selector block")
            for i in range(start, min(end + 12, len(publisher_lines))):
                print(f"{i + 1}: {publisher_lines[i]}")
        elif publisher_path.name == "test_checkpoint_line_selectors.py":
            start = next(i for i, line in enumerate(publisher_lines) if line.startswith("class GlooperCheckpointSelectorTests"))
            end = next(i for i in range(start + 1, len(publisher_lines)) if publisher_lines[i].startswith("class "))
            print(f"## {label} Glooper selector tests")
            for i in range(start, end):
                print(f"{i + 1}: {publisher_lines[i]}")
        elif publisher_path.name == "publish_isolated_checkpoint.py":
            matches = [
                i for i, line in enumerate(publisher_lines)
                if any(token in line for token in (
                    "DOC_ONLY_CHECKPOINT_PATHS", "ISOLATED_CHECKPOINT_PATHS",
                    "select_checkpoint", "STAGED_PARTIAL", "def plan", "def _prepare",
                ))
            ]
            print_context(label, publisher_lines, matches, 7)
        else:
            selector_matches = [
                i for i, line in enumerate(publisher_lines)
                if '["glooper"]' in line
                or '"glooper":' in line
                or "GLOOPER_NAME" in line
            ]
            print_context(label, publisher_lines, selector_matches, 3)
    comparison_matches = [
        i for i, line in enumerate(comparison_lines)
        if "glooper" in line.lower()
    ]
    print_context("current Glooper comparison context", comparison_lines, comparison_matches, 1)
    print("## existing Make targets for selector/checkpoint tests")
    makefiles = (ROOT / "Makefile", *sorted((ROOT / "make").glob("*.mk")))
    for makefile in makefiles:
        for index, line in enumerate(makefile.read_text(encoding="utf-8").splitlines(), start=1):
            if re.match(r"^[A-Za-z0-9_.%/-]+:\s*(?:#.*)?$", line) and re.search(r"selector|checkpoint|glooper|isolated", line, re.I):
                print(f"{makefile.relative_to(ROOT)}:{index}: {line}")
    plans = sorted(Path("/tmp").glob("multifx-isolated-glooper-*.json"), key=lambda path: path.stat().st_mtime)
    if plans:
        print(f"## latest isolated plan: {plans[-1].name}")
        print(json.dumps(json.loads(plans[-1].read_text(encoding="utf-8")), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
