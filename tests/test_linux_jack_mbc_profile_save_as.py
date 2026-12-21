#!/usr/bin/env python3
"""Exercise offline Linux/JACK MBC profile Save As without opening JACK."""

from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASE_FIXTURE = ROOT / "tests/fixtures/linux_jack_host_cli.preset.json"


def run_host(host: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(host), *arguments], check=False, capture_output=True,
        text=True, timeout=30,
    )


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def number(id: str, value: float) -> dict[str, object]:
    return {"id": id, "type": "number", "value": value}


def boolean(id: str, value: bool) -> dict[str, object]:
    return {"id": id, "type": "boolean", "value": value}


def choice(id: str, value: str) -> dict[str, object]:
    return {"id": id, "type": "choice", "value": value}


def make_mbc_stage() -> dict[str, object]:
    parameters = [
        number("low_mid_crossover_hz", 220),
        number("mid_high_crossover_hz", 2800),
        choice("crossover_slope", "12db-per-octave"),
        boolean("auto_attack_release", False),
    ]
    for band in ("low", "mid", "high"):
        parameters.extend([
            number(f"{band}_threshold_db", -24),
            number(f"{band}_ratio", 4),
            number(f"{band}_knee_db", 6),
            number(f"{band}_attack_ms", 5),
            number(f"{band}_release_ms", 120),
            number(f"{band}_level_db", 0),
            choice(f"{band}_detector", "peak"),
            boolean(f"{band}_muted", False),
        ])
    parameters.extend([
        number("output_level_db", 0),
        number("balance_percent", 0),
        choice("bypass_mode", "thru"),
        number("cross_band_link", 0),
        boolean("low_band_audio_high_pass", False),
        boolean("peak_maximize", False),
        number("mix", 1),
        choice("low_harmonic_mode", "clean"),
        choice("mid_harmonic_mode", "clean"),
        choice("high_harmonic_mode", "clean"),
    ])
    return {
        "id": "stage.mbc",
        "effect_id": "multiband-compressor",
        "effect_version": 2,
        "enabled": True,
        "parameters": parameters,
    }


def make_input(path: Path) -> bytes:
    document = json.loads(BASE_FIXTURE.read_text(encoding="utf-8"))
    document.update({
        "schema_version": 11,
        "id": "preset.linux-mbc-profile-save-as-test",
        "name": "Linux MBC profile Save As test",
        "stages": [make_mbc_stage()],
        "assets": [],
        "controllers": [],
        "output_dsp": {
            "modulation": {
                "enabled": False,
                "type": "chorus",
                "voices": {
                    "chorus": {"rate_hz": 1, "depth_percent": 35,
                               "level_percent": 35},
                    "tremolo": {"rate_hz": 4, "depth_percent": 55,
                                "level_percent": 100},
                    "phaser": {"rate_hz": 0.6, "depth_percent": 55,
                               "level_percent": 65},
                    "flanger": {"rate_hz": 0.25, "depth_percent": 35,
                                "level_percent": 35},
                },
            },
            "delay": {"enabled": False, "time_ms": 320,
                      "feedback_percent": 25, "mix_percent": 18},
            "reverb": {"enabled": False, "mode": "room",
                       "time_seconds": 1.5, "predelay_ms": 12,
                       "color_percent": 40, "mix_percent": 15},
            "spread": {"enabled": False, "offset_ms": 15,
                       "wobble_percent": 25, "crossover_hz": 130,
                       "mix_percent": 100, "wobble_enabled": True,
                       "crossover_enabled": True, "diffuse_enabled": True},
        },
        "scenes": [{
            "id": "scene.mbc",
            "name": "MBC scene",
            "overrides": [],
        }],
    })
    encoded = (json.dumps(document, indent=2) + "\n").encode("utf-8")
    path.write_bytes(encoded)
    return encoded


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", type=Path, required=True)
    options = parser.parse_args()
    host = options.host.resolve(strict=True)

    with tempfile.TemporaryDirectory(prefix="multifx-linux-mbc-profile-") as temporary:
        root = Path(temporary)
        source = root / "input.preset.json"
        source_bytes = make_input(source)
        destination = root / "profiled.preset.json"

        saved = run_host(
            host,
            "--preset", str(source),
            "--mbc-profile", "stage.mbc", "parallel-density",
            "--save-as", str(destination),
        )
        require(saved.returncode == 0,
                "MBC profile Save As failed: " + saved.stderr.strip())
        require(source.read_bytes() == source_bytes,
                "profile Save As changed the source preset")
        require(destination.is_file(), "profile Save As did not create its destination")
        output = json.loads(destination.read_text(encoding="utf-8"))
        stage = next((item for item in output["stages"]
                      if item.get("id") == "stage.mbc"), None)
        require(stage is not None and stage["effect_version"] == 2,
                "saved preset lost the selected versioned MBC stage")
        parameters = {item["id"]: item for item in stage["parameters"]}
        require(len(parameters) == 38,
                "saved profile did not materialize all 38 MBC values")
        require(parameters["low_mid_crossover_hz"]["value"] == 160
                and parameters["mid_high_crossover_hz"]["value"] == 2400
                and parameters["low_ratio"]["value"] == 4
                and abs(parameters["mix"]["value"] - 0.68) < 1e-6,
                "saved profile values do not match the selected project snapshot")

        scene_destination = root / "scene-profiled.preset.json"
        scene_saved = run_host(
            host,
            "--preset", str(source), "--scene", "scene.mbc",
            "--mbc-profile", "stage.mbc", "parallel-density",
            "--save-as", str(scene_destination),
        )
        require(scene_saved.returncode == 0,
                "scene MBC profile Save As failed: " + scene_saved.stderr.strip())
        scene_output = json.loads(scene_destination.read_text(encoding="utf-8"))
        scene_stage = next(item for item in scene_output["stages"]
                           if item["id"] == "stage.mbc")
        scene_overrides = scene_output["scenes"][0]["overrides"]
        scene_override = next((item for item in scene_overrides
                               if item["stage_id"] == "stage.mbc"), None)
        require(scene_stage["parameters"][0]["value"] == 220 and
                scene_override is not None and len(scene_override["parameters"]) == 38 and
                scene_override["parameters"][0]["value"] == 160,
                "scene profile did not stay local to its selected preset scene")

        missing_destination = root / "missing-save-as.preset.json"
        missing_save_as = run_host(
            host, "--preset", str(source),
            "--mbc-profile", "stage.mbc", "parallel-density",
        )
        require(missing_save_as.returncode == 2 and not missing_destination.exists(),
                "MBC profile selection without explicit Save As was not rejected")

        occupied = root / "occupied.preset.json"
        occupied.write_bytes(b"preserve existing user file\n")
        occupied_result = run_host(
            host, "--preset", str(source),
            "--mbc-profile", "stage.mbc", "parallel-density",
            "--save-as", str(occupied),
        )
        require(occupied_result.returncode == 2 and
                occupied.read_bytes() == b"preserve existing user file\n",
                "MBC profile Save As overwrote an existing destination")

        unknown = root / "unknown.preset.json"
        unknown_result = run_host(
            host, "--preset", str(source),
            "--mbc-profile", "stage.mbc", "unknown-profile",
            "--save-as", str(unknown),
        )
        require(unknown_result.returncode == 2 and not unknown.exists() and
                source.read_bytes() == source_bytes,
                "unknown profile changed or wrote preset data")

    print("Linux JACK MBC profile Save As CLI tests passed without JACK startup.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
