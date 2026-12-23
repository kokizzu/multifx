#!/usr/bin/env python3
"""Print only the fixed source files for a registered effect draft."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
DRAFTS: dict[str, tuple[str, ...]] = {
    "octobot": (
        "include/tabletfx/effects/octobot.hpp",
        "src/effects/octobot.cpp",
        "tests/test_octobot.cpp",
    ),
    "pitch_ring_mod": (
        "include/tabletfx/effects/pitch_ring_mod.hpp",
        "src/effects/pitch_ring_mod.cpp",
        "tests/test_pitch_ring_mod.cpp",
    ),
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("draft", choices=sorted(DRAFTS))
    args = parser.parse_args()

    for relative in DRAFTS[args.draft]:
        path = ROOT / relative
        try:
            resolved = path.resolve(strict=True)
            resolved.relative_to(ROOT)
            if not resolved.is_file():
                raise OSError("not a regular file")
            contents = resolved.read_text(encoding="utf-8")
        except (OSError, ValueError, UnicodeError) as error:
            print(f"Cannot inspect {relative}: {error}", file=sys.stderr)
            return 1
        print(f"===== {relative} =====")
        print(contents, end="" if contents.endswith("\n") else "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
