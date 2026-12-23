#!/usr/bin/env python3
"""Show only the current XR1 HTML worktree diff for exact selectors."""

from __future__ import annotations

import subprocess


def main() -> int:
    result = subprocess.run(
        ["git", "diff", "--no-ext-diff", "--unified=0", "--", "web/index.html"],
        check=True,
        text=True,
        capture_output=True,
    )
    print(result.stdout, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
