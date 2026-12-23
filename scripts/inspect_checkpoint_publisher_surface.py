#!/usr/bin/env python3
"""Print publisher registrations and selectors for a small set of checkpoints."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCES = (
    "make/publish.mk",
    "make/inspect.mk",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
    "scripts/publish_isolated_paths.py",
    "scripts/checkpoint_line_selectors.py",
)
TERMS_BY_SOURCE = {
    "make/publish.mk": (
        "glooper", "headrush-cverb-ten-second-ir", "fractal-crystal-echoes",
        "inspect-checkpoint-publisher-surface",
    ),
    "make/inspect.mk": (
        "glooper", "headrush-cverb-ten-second-ir", "fractal-crystal-echoes",
    ),
    "scripts/publish_checkpoint.py": (
        "GLOOPER_CHECKPOINT_PATHS", 'CHECKPOINTS["glooper"]',
        "HEADRUSH_CVERB_TEN_SECOND_IR_CHECKPOINT_PATHS",
        "FRACTAL_CRYSTAL_ECHOES_CHECKPOINT_PATHS",
        '"headrush-cverb-ten-second-ir":',
        '"fractal-crystal-echoes":',
        'PARTIAL_CHECKPOINT_HUNKS["glooper"]',
        'PARTIAL_CHECKPOINT_HUNKS["fractal-crystal-echoes"]',
        'PARTIAL_CHECKPOINT_LINE_SELECTORS["glooper"]',
        'PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-crystal-echoes"]',
    ),
    "scripts/publish_isolated_checkpoint.py": (
        "def _prepare", '"tesselator-delay"', '"acoustic-simulator"',
        '"porta-box424-effect"', '"glooper"', '"fractal-crystal-echoes"',
        '"headrush-cverb-ten-second-ir"', "publisher.plan(checkpoint)",
    ),
    "scripts/publish_isolated_paths.py": ("def plan", "def publish", "def _isolated_patch"),
    "scripts/checkpoint_line_selectors.py": (
        '["glooper"]', '["headrush-cverb-ten-second-ir"]',
        '["fractal-crystal-echoes"]',
    ),
}


def main() -> None:
    for relative in SOURCES:
        path = ROOT / relative
        if not path.exists():
            print(f"===== {relative}: absent =====")
            continue

        lines = path.read_text(encoding="utf-8").splitlines()
        terms = TERMS_BY_SOURCE[relative]
        hits = [i for i, line in enumerate(lines) if any(term in line for term in terms)]
        if relative == "scripts/checkpoint_line_selectors.py":
            start = next(
                (i for i, line in enumerate(lines)
                 if 'PARTIAL_CHECKPOINT_LINE_SELECTORS["glooper"] = {' in line),
                None,
            )
            if start is not None:
                stop = next(
                    (i for i in range(start + 1, len(lines))
                     if lines[i].startswith("def _glooper_staged_spans")),
                    len(lines),
                )
                focused = [start]
                for i in range(start, stop):
                    if any(
                        marker in lines[i]
                        for marker in (
                            '"brand/FENDER.md"', '"FLAGSHIP_EFFECT_COMPARISON.md"',
                            '"research-state.json"',
                        )
                    ):
                        focused.extend(range(max(start, i - 2), min(stop, i + 4)))
                hits = sorted(set(focused))
        print(f"===== {relative}: {len(hits)} matching lines =====")
        if not hits:
            continue

        # Keep enough surrounding context to identify tuple and selector
        # boundaries without printing unrelated registrations.
        spans: list[tuple[int, int]] = []
        for hit in hits:
            radius = 30 if relative == "scripts/publish_checkpoint.py" else 10
            start, end = max(0, hit - radius), min(len(lines), hit + radius + 1)
            if spans and start <= spans[-1][1]:
                spans[-1] = (spans[-1][0], max(spans[-1][1], end))
            else:
                spans.append((start, end))

        printed = 0
        for start, end in spans:
            if printed >= 180:
                print("... output capped after 180 source lines ...")
                break
            print(f"--- lines {start + 1}-{end} ---")
            for index in range(start, end):
                print(f"{index + 1}: {lines[index]}")
                printed += 1
                if printed >= 180:
                    print("... output capped after 180 source lines ...")
                    break


if __name__ == "__main__":
    main()
