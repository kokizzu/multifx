#!/usr/bin/env python3
"""Replace the stale Glooper comparison-row selector with its current prefix."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SELECTORS = ROOT / "scripts/checkpoint_line_selectors.py"
START = (
    "+| Looper / performance | — | [~] Glooper was introduced in v1.4.71; Fender's feature article "
    "describes multiple loops at different speeds that can be adjusted, pitch-shifted, frozen, and reversed. "
    "The current official Model Guide-H PDF is linked but its body could not be inspected."
)


def main() -> int:
    lines = SELECTORS.read_text(encoding="utf-8").splitlines(keepends=True)
    begin = next(
        index for index, line in enumerate(lines)
        if line.startswith('PARTIAL_CHECKPOINT_LINE_SELECTORS["glooper"] = {')
    )
    finish = next(
        index for index in range(begin + 1, len(lines))
        if lines[index].startswith('STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["glooper"] =')
    )
    flagship = next(
        index for index in range(begin + 1, finish)
        if lines[index].strip() == '"FLAGSHIP_EFFECT_COMPARISON.md": ('
    )
    matches = [
        index for index in range(flagship + 1, finish)
        if '"start": "+| Looper / performance |' in lines[index]
    ]
    if len(matches) != 1:
        raise SystemExit(f"expected one stale Glooper row selector, found {len(matches)}")
    indent = lines[matches[0]][: len(lines[matches[0]]) - len(lines[matches[0]].lstrip())]
    lines[matches[0]:matches[0] + 1] = [
        f'{indent}"start_prefix": {START!r},\n',
        f'{indent}"line_count": 1,\n',
    ]
    SELECTORS.write_text("".join(lines), encoding="utf-8")
    print("Updated only the Glooper Fender comparison-row span to the current unique prefix.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
