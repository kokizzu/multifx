#!/usr/bin/env python3
"""Verify Feedback Generator selectors with isolated unified-diff fixtures."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import checkpoint_line_selectors as selectors  # noqa: E402


CHECKPOINT = "feedback-generator-benchmark-20261203"
EXPECTED_PARTIAL = {
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "RESEARCH.md",
    "LATENCY_AND_QUALITY.md",
    "IMPLEMENTATION_CHECKLIST.md",
}
EXPECTED_STAGED: set[str] = set()


def fixture_patch(path: str, operations: tuple[dict[str, object], ...]) -> str:
    hunks: list[str] = []
    for index, operation in enumerate(operations):
        span = operation["span"]
        assert isinstance(span, dict)
        start = span.get("start", span.get("start_prefix"))
        line_count = span.get("line_count")
        assert isinstance(start, str) and isinstance(line_count, int)
        if path == "IMPLEMENTATION_CHECKLIST.md":
            checklist_line = next(
                (
                    line for line in (ROOT / path).read_text(encoding="utf-8").splitlines()
                    if line.startswith("- [x] **2026-12-03 benchmark rerun:**")
                ),
                None,
            )
            if checklist_line is None:
                raise AssertionError("published checklist entry is missing")
            start = "+" + checklist_line
        body = [start]
        for offset in range(1, line_count):
            if path == "RESEARCH.md" and index == 0 and offset == 1:
                body.append("+2026-12-03 isolated benchmark evidence is recorded.")
            elif path == "RESEARCH.md" and index == 1 and offset == 1:
                body.append("+the current release now exposes the eight project-authored modes.")
            else:
                body.append(f"{start[0]} synthetic selector line {offset}.")
        old_count = sum(line.startswith("-") for line in body)
        new_count = sum(line.startswith("+") for line in body)
        hunks.append(
            f"@@ -1,{old_count} +1,{new_count} @@ fixture {index}\n"
            + "".join(f"{line}\n" for line in body)
        )
    return (
        f"diff --git a/{path} b/{path}\n"
        f"--- a/{path}\n+++ b/{path}\n"
        + "".join(hunks)
    )


def changed_lines(patch: str) -> list[str]:
    return [
        line for line in patch.splitlines()
        if (line.startswith("+") or line.startswith("-"))
        and not line.startswith(("+++", "---"))
    ]


def main() -> int:
    partial = selectors.PARTIAL_CHECKPOINT_LINE_SELECTORS[CHECKPOINT]
    staged = selectors.STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS[CHECKPOINT]
    if set(partial) != EXPECTED_PARTIAL:
        raise AssertionError(f"unexpected partial selector paths: {sorted(partial)}")
    if set(staged) != EXPECTED_STAGED:
        raise AssertionError(f"unexpected staged selector paths: {sorted(staged)}")

    for path, operations in partial.items():
        selected = selectors.select_checkpoint_line_patch(
            CHECKPOINT, path, fixture_patch(path, operations),
        )
        if not selected:
            raise AssertionError(f"partial selector returned no patch for {path}")
        lines = changed_lines(selected)
        expected = (
            19 if path == "LATENCY_AND_QUALITY.md"
            else 2 if path == "FLAGSHIP_EFFECT_COMPARISON.md"
            else 1 if path == "IMPLEMENTATION_CHECKLIST.md"
            else 4
        )
        if len(lines) != expected:
            raise AssertionError(f"{path}: selected {len(lines)} changed lines, expected {expected}")
        if "768,200" in selected or "768,160" in selected:
            raise AssertionError(f"{path}: selected the unrelated 768k benchmark")
        if path == "FLAGSHIP_EFFECT_COMPARISON.md":
            if not any("Feedback generation" in line for line in lines):
                raise AssertionError("FLAGSHIP selection is not the Feedback generation row")
            if any("Dynamics / compression / gate" in line for line in lines):
                raise AssertionError("FLAGSHIP selection included an unrelated BBD comparison row")
        elif path == "RESEARCH.md":
            if sum("2026-12-03 isolated benchmark" in line for line in lines) != 1:
                raise AssertionError("RESEARCH selection is missing the exact benchmark replacement")
            if sum("now exposes the eight project-authored" in line for line in lines) != 1:
                raise AssertionError("RESEARCH selection is missing the exact current-status replacement")
        elif path == "LATENCY_AND_QUALITY.md":
            if not any("Feedback Generator isolated callback benchmark (2026-12-03)" in line for line in lines):
                raise AssertionError("LATENCY selection is missing the 2026-12-03 benchmark section")
            if sum(line.startswith("+") for line in lines) != 19 or any(line.startswith("-") for line in lines):
                raise AssertionError("LATENCY selection is not exactly the 19-line appended section")
        elif path == "IMPLEMENTATION_CHECKLIST.md":
            if len(lines) != 1 or not lines[0].startswith("+"):
                raise AssertionError("checklist selector must select one added line")
            if "2026-12-03 benchmark rerun" not in lines[0] or "1,028,992 B" not in lines[0]:
                raise AssertionError("checklist selector missed the exact 1,028,992 B rerun")

    print("Feedback Generator docs selectors passed isolated diff fixtures.")
    print("Selected partial paths:", ", ".join(sorted(partial)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
