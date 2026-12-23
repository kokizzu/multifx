from __future__ import annotations

import hashlib
from pathlib import Path
import sys


def main() -> None:
    path = Path(sys.argv[1])
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    patch_lines = ["+" + line for line in lines]
    print(f"path={path} lines={len(lines)} bytes={path.stat().st_size}")
    print(f"patch_sha256={hashlib.sha256(''.join(patch_lines).encode()).hexdigest()}")
    print(f"first_line={lines[0].rstrip()!r}")
    print(f"last_line={lines[-1].rstrip()!r}")


if __name__ == "__main__":
    main()
