#!/usr/bin/env python3
"""Exercise the Linux host's offline portable preset-share commands."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def run(host: Path, arguments: list[str], expected: int = 0) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [str(host), *arguments], capture_output=True, text=True, check=False
    )
    if result.returncode != expected:
        raise AssertionError(
            f"{arguments!r} returned {result.returncode}, expected {expected}\n"
            f"stdout: {result.stdout}\nstderr: {result.stderr}"
        )
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", type=Path, required=True)
    arguments = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="multifx-linux-preset-share-") as raw:
        directory = Path(raw)
        source = directory / "source.preset.json"
        share = directory / "share.json"
        imported = directory / "imported.preset.json"
        original = {
            "format": "multifx.preset",
            "schema_version": 2,
            "id": "private.preset-id",
            "name": "Private Linux share fixture",
            "revision": 1,
            "routing": {
                "mode": "serial", "input_layout": "mono",
                "output_layout": "stereo",
            },
            "tempo": {"bpm": 120, "sync": False},
            "quality": {"profile": "balanced", "oversampling": 1},
            "stages": [], "assets": [], "controllers": [], "scenes": [],
        }
        source.write_text(json.dumps(original), encoding="utf-8")
        run(arguments.host, ["--preset-share-export", str(source), str(share)])
        exported = json.loads(share.read_text(encoding="utf-8"))
        assert exported["format"] == "multifx.preset-share"
        assert exported["preset"]["id"] == "shared-preset"
        assert exported["preset"]["name"] == "Shared preset"
        assert "private.preset-id" not in share.read_text(encoding="utf-8")
        assert "Private Linux share fixture" not in share.read_text(encoding="utf-8")

        run(arguments.host, ["--preset-share-import", str(share), str(imported)])
        imported_document = json.loads(imported.read_text(encoding="utf-8"))
        assert imported_document["schema_version"] == 11
        assert imported_document["id"] == "shared-preset"
        assert imported_document["name"] == "Shared preset"

        sentinel = directory / "sentinel.preset.json"
        sentinel.write_text("keep this file", encoding="utf-8")
        malformed = directory / "malformed.json"
        malformed.write_text(
            '{"format":"multifx.preset-share",'
            '"format":"multifx.preset-share"}', encoding="utf-8"
        )
        run(arguments.host,
            ["--preset-share-import", str(malformed), str(sentinel)], expected=1)
        assert sentinel.read_text(encoding="utf-8") == "keep this file"
        run(arguments.host,
            ["--preset-share-import", str(share), str(share)], expected=1)
        assert json.loads(share.read_text(encoding="utf-8"))["format"] == \
            "multifx.preset-share"

    print("Linux preset-share CLI passed without opening JACK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
