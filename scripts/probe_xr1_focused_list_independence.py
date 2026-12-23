#!/usr/bin/env python3
"""Verify Phrase Looper's browser route without its allowlist entry, restoring safely."""

from __future__ import annotations

import hashlib
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "web" / "app.js"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    original = APP.read_bytes()
    original_text = original.decode("utf-8")
    lines = original_text.splitlines(keepends=True)
    matching = [
        index for index, line in enumerate(lines)
        if "const focusedEffectOnly =" in line and '"phrase-looper"' in line
    ]
    if len(matching) != 1:
        raise SystemExit(f"expected one focusedEffectOnly list with Phrase, found {len(matching)}")
    line_index = matching[0]
    updated_line = lines[line_index].replace('"phrase-looper", ', "", 1)
    if updated_line == lines[line_index]:
        raise SystemExit("could not remove only the Phrase Looper smoke-list entry")
    lines[line_index] = updated_line
    temporary = "".join(lines).encode("utf-8")
    temporary_hash = digest(temporary)

    with tempfile.NamedTemporaryFile(
        mode="wb", prefix=".app.js.xr1-probe.", dir=APP.parent, delete=False,
    ) as staged:
        staged.write(temporary)
        staged_path = Path(staged.name)
    os.replace(staged_path, APP)

    result: subprocess.CompletedProcess[str] | None = None
    restoration_ok = False
    try:
        result = subprocess.run(
            ["make", "web-test-phrase-looper"],
            cwd=ROOT,
            check=False,
            text=True,
            capture_output=True,
            timeout=600,
        )
    finally:
        current = APP.read_bytes()
        if digest(current) == temporary_hash:
            with tempfile.NamedTemporaryFile(
                mode="wb", prefix=".app.js.xr1-restore.", dir=APP.parent, delete=False,
            ) as restored:
                restored.write(original)
                restored_path = Path(restored.name)
            os.replace(restored_path, APP)
            restoration_ok = digest(APP.read_bytes()) == digest(original)

    if not restoration_ok:
        raise SystemExit(
            "refused to restore over a concurrent web/app.js edit; inspect the file and restore the saved original manually"
        )
    if result is None:
        raise SystemExit("browser target did not return")

    output_lines = (result.stdout + result.stderr).splitlines()
    print(f"Temporary focusedEffectOnly Phrase-entry removal: {temporary_hash}")
    print(f"Restored exact web/app.js bytes: {digest(original)}")
    print(f"Nested make web-test-phrase-looper exit: {result.returncode}")
    for line in output_lines[-35:]:
        print(line)
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
