#!/usr/bin/env python3
"""Print the existing XR1 selector schema for adapting narrow private plans."""

from __future__ import annotations

import pprint
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import checkpoint_line_selectors  # noqa: E402


def main() -> int:
    key = "xr1-phrase-looper-double-cut"
    print("selector module:", checkpoint_line_selectors.__file__)
    print("registry:", checkpoint_line_selectors.PARTIAL_CHECKPOINT_LINE_SELECTORS)
    print("XR1 docs selectors:")
    pprint.pp(
        checkpoint_line_selectors.PARTIAL_CHECKPOINT_LINE_SELECTORS.get(key),
        sort_dicts=False,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
