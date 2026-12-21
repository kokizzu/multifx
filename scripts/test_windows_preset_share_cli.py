#!/usr/bin/env python3
"""Focused Wine smoke test for Windows preset-share import and export."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
EXE = ROOT / "build/windows-mingw/tabletfx_windows_preset_host.exe"


def wine_path(path: Path) -> str:
    return "Z:" + str(path.resolve()).replace("/", "\\")


def run(wine: str, environment: dict[str, str], arguments: list[str],
        status: int) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [wine, str(EXE), *arguments], cwd=ROOT, env=environment,
        capture_output=True, text=True, check=False,
    )
    if result.returncode != status:
        raise AssertionError(
            f"{arguments!r} returned {result.returncode}, expected {status}\n"
            f"stdout: {result.stdout}\nstderr: {result.stderr}"
        )
    return result


def main() -> int:
    wine = shutil.which("wine")
    if wine is None or not EXE.is_file():
        print("Windows preset-share smoke needs Wine and the MinGW host build",
              file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(prefix="multifx-windows-preset-share-") as prefix:
        root = Path(prefix)
        environment = os.environ.copy()
        environment["WINEPREFIX"] = prefix
        environment.setdefault("WINEDEBUG", "-all")
        source = root / "source.preset.json"
        share = root / "share.json"
        imported = root / "imported.preset.json"
        source.write_text(json.dumps({
            "format": "multifx.preset", "schema_version": 2,
            "id": "private.windows-preset", "name": "Private Windows fixture",
            "revision": 1,
            "routing": {"mode": "serial", "input_layout": "mono",
                        "output_layout": "stereo"},
            "tempo": {"bpm": 120, "sync": False},
            "quality": {"profile": "balanced", "oversampling": 1},
            "stages": [], "assets": [], "controllers": [], "scenes": [],
        }), encoding="utf-8")

        run(wine, environment,
            ["--preset-share-export", wine_path(source), wine_path(share)], 0)
        share_text = share.read_text(encoding="utf-8")
        envelope = json.loads(share_text)
        assert envelope["format"] == "multifx.preset-share"
        assert envelope["preset"]["id"] == "shared-preset"
        assert "private.windows-preset" not in share_text
        assert "Private Windows fixture" not in share_text

        run(wine, environment,
            ["--preset-share-import", wine_path(share), wine_path(imported)], 0)
        imported_document = json.loads(imported.read_text(encoding="utf-8"))
        assert imported_document["schema_version"] == 11
        assert imported_document["id"] == "shared-preset"

        sentinel = root / "sentinel.preset.json"
        sentinel.write_text("keep this file", encoding="utf-8")
        malformed = root / "malformed.json"
        malformed.write_text(
            '{"format":"multifx.preset-share",'
            '"format":"multifx.preset-share"}', encoding="utf-8"
        )
        run(wine, environment,
            ["--preset-share-import", wine_path(malformed),
             wine_path(sentinel)], 1)
        assert sentinel.read_text(encoding="utf-8") == "keep this file"
        run(wine, environment,
            ["--preset-share-import", wine_path(share), wine_path(share)], 1)
        assert json.loads(share.read_text(encoding="utf-8"))["format"] == \
            "multifx.preset-share"

    print("Windows preset-share import/export and rejection paths passed under Wine")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
