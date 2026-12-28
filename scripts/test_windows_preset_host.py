#!/usr/bin/env python3
"""Smoke-test the Windows preset-host CLI in an isolated Wine prefix."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import wave


ROOT = Path(__file__).resolve().parents[1]
EXE = ROOT / "build/windows-mingw/tabletfx_windows_preset_host.exe"


def run_case(
    wine: str,
    environment: dict[str, str],
    arguments: list[str],
    expected_status: int,
    expected_texts: tuple[str, ...],
    expected_stream: str,
) -> bool:
    result = subprocess.run(
        [wine, str(EXE), *arguments],
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    actual_stream = result.stdout if expected_stream == "stdout" else result.stderr
    if result.returncode == expected_status and all(
        expected_text in actual_stream for expected_text in expected_texts
    ):
        return True
    print(
        f"Windows preset-host {arguments!r} exited with status "
        f"{result.returncode}; expected {expected_status} and "
        f"{expected_texts!r} in {expected_stream}",
        file=sys.stderr,
    )
    print(result.stdout, end="")
    print(result.stderr, end="", file=sys.stderr)
    return False


def write_minimal_preset(path: Path) -> None:
    path.write_text(
        json.dumps(
            {
                "format": "multifx.preset",
                "schema_version": 2,
                "id": "preset.smoke",
                "name": "Preset host smoke",
                "revision": 1,
                "routing": {
                    "mode": "serial",
                    "input_layout": "mono",
                    "output_layout": "stereo",
                },
                "tempo": {"bpm": 120, "sync": False},
                "quality": {"profile": "balanced", "oversampling": 1},
                "stages": [],
                "assets": [],
                "controllers": [],
                "scenes": [],
            }
        ),
        encoding="utf-8",
    )


def write_nam_preset(path: Path) -> None:
    path.write_text(
        json.dumps(
            {
                "format": "multifx.preset",
                "schema_version": 2,
                "id": "preset.nam-host-smoke",
                "name": "NAM host smoke",
                "revision": 1,
                "routing": {
                    "mode": "serial",
                    "input_layout": "mono",
                    "output_layout": "stereo",
                },
                "tempo": {"bpm": 120, "sync": False},
                "quality": {"profile": "balanced", "oversampling": 1},
                "stages": [
                    {
                        "id": "stage.nam",
                        "effect_id": "nam-amp",
                        "effect_version": 2,
                        "enabled": True,
                        "parameters": [
                            {"id": "model", "type": "asset", "value": "asset.old"},
                            {"id": "input_compensation_db", "type": "number", "value": 0},
                            {"id": "normalization_enabled", "type": "boolean", "value": False},
                            {"id": "normalization_trim_db", "type": "number", "value": 0},
                            {"id": "amp_eq_enabled", "type": "boolean", "value": False},
                            {"id": "model_quality", "type": "choice", "value": "full"},
                            {"id": "model_quality_sha256", "type": "string", "value": "0" * 64},
                        ],
                    }
                ],
                "assets": [
                    {
                        "id": "asset.old",
                        "kind": "nam_model",
                        "path": "nam/old.nam",
                        "sha256": "0" * 64,
                        "provenance": {
                            "origin": "Original smoke asset",
                            "license": "test-only",
                            "attribution": "host smoke fixture",
                        },
                    }
                ],
                "controllers": [],
                "scenes": [],
            }
        ),
        encoding="utf-8",
    )


def write_poly_pitch_preset(path: Path) -> None:
    parameters = [
        ("mode", 0), ("pitch_semitones", 7.5),
        ("expression_target_semitones", -12),
        ("expression_position_percent", 60), ("mix", 0.7),
        ("level_db", -1.5), ("global_mix_enabled", 1),
        ("global_mix_offset_pp", -20),
        ("pre_drop_pitch_semitones", 7.5), ("pre_drop_mix", 0.7),
    ]
    path.write_text(json.dumps({
        "format": "multifx.preset", "schema_version": 13,
        "id": "preset.poly-pitch-host-smoke", "name": "Poly Pitch host smoke",
        "revision": 1,
        "routing": {"mode": "serial", "input_layout": "stereo",
                    "output_layout": "stereo"},
        "tempo": {"bpm": 120, "sync": False},
        "quality": {"profile": "balanced", "oversampling": 1},
        "output_dsp": {
            "modulation": {"enabled": False, "type": "chorus", "voices": {
                "chorus": {"rate_hz": 1, "depth_percent": 35, "level_percent": 35},
                "tremolo": {"rate_hz": 4, "depth_percent": 55, "level_percent": 100},
                "phaser": {"rate_hz": 0.6, "depth_percent": 55, "level_percent": 65},
                "flanger": {"rate_hz": 0.25, "depth_percent": 35, "level_percent": 35},
            }},
            "delay": {"enabled": False, "time_ms": 320,
                      "feedback_percent": 25, "mix_percent": 18},
            "reverb": {"enabled": False, "mode": "room", "time_seconds": 1.5,
                       "predelay_ms": 12, "color_percent": 40, "mix_percent": 15},
            "spread": {"enabled": False, "offset_ms": 0,
                       "wobble_percent": 0, "crossover_hz": 200,
                       "mix_percent": 100, "wobble_enabled": False,
                       "crossover_enabled": False, "diffuse_enabled": False},
        },
        "stages": [{
            "id": "stage.poly-pitch", "effect_id": "poly-pitch",
            "effect_version": 1, "enabled": True,
            "parameters": [{"id": key, "type": "number", "value": value}
                           for key, value in parameters],
        }],
        "assets": [], "controllers": [],
        "scenes": [{
            "id": "scene.drop", "name": "Drop Tune",
            "overrides": [{"stage_id": "stage.poly-pitch", "enabled": True,
                           "parameters": [
                               {"id": "mode", "type": "number", "value": 2},
                               {"id": "pitch_semitones", "type": "number", "value": -12},
                               {"id": "mix", "type": "number", "value": 1},
                               {"id": "global_mix_enabled", "type": "number", "value": 1},
                           ]}],
        }],
    }), encoding="utf-8")


def write_parameter_preset(path: Path) -> None:
    drive_parameters: list[dict[str, object]] = [
        {"id": "low_mid_crossover_hz", "type": "number", "value": 220},
        {"id": "mid_high_crossover_hz", "type": "number", "value": 2800},
        {"id": "mid_drive", "type": "number", "value": 2.25},
        {"id": "high_drive", "type": "number", "value": 3.5},
        {"id": "low_level_db", "type": "number", "value": 0},
        {"id": "mid_level_db", "type": "number", "value": 0},
        {"id": "high_level_db", "type": "number", "value": 0},
        {"id": "low_mute", "type": "boolean", "value": False},
        {"id": "mid_mute", "type": "boolean", "value": False},
        {"id": "high_mute", "type": "boolean", "value": False},
        {"id": "low_solo", "type": "boolean", "value": False},
        {"id": "mid_solo", "type": "boolean", "value": False},
        {"id": "high_solo", "type": "boolean", "value": False},
        {"id": "mid_character", "type": "choice", "value": "soft"},
        {"id": "high_character", "type": "choice", "value": "soft"},
        {"id": "oversampling_4x", "type": "boolean", "value": False},
    ]
    for frequency in (80, 180, 400, 800, 1600, 3000, 5000):
        drive_parameters.append({
            "id": f"post_eq_{frequency}_hz_db", "type": "number", "value": 0,
        })
    drive_parameters.append({
        "id": "custom_cabinet_ir_enabled", "type": "boolean", "value": False,
    })
    path.write_text(
        json.dumps(
            {
                "format": "multifx.preset",
                "schema_version": 2,
                "id": "preset.parameter-host-smoke",
                "name": "Parameter host smoke",
                "revision": 1,
                "routing": {
                    "mode": "serial",
                    "input_layout": "mono",
                    "output_layout": "mono",
                },
                "tempo": {"bpm": 120, "sync": False},
                "quality": {"profile": "balanced", "oversampling": 1},
                "stages": [
                    {
                        "id": "boost-main",
                        "effect_id": "clean-boost",
                        "effect_version": 1,
                        "enabled": True,
                        "parameters": [
                            {"id": "gain_db", "type": "number", "value": 3}
                        ],
                    },
                    {
                        "id": "space-main",
                        "effect_id": "dattorro-reverb",
                        "effect_version": 1,
                        "enabled": True,
                        "parameters": [
                            {"id": "mode", "type": "choice", "value": "room"},
                            {"id": "time_seconds", "type": "number", "value": 1.5},
                            {"id": "predelay_ms", "type": "number", "value": 12},
                            {"id": "color_percent", "type": "number", "value": 40},
                            {"id": "mix_percent", "type": "number", "value": 15},
                        ],
                    },
                    {
                        "id": "stage.drive",
                        "effect_id": "three-band-drive",
                        "effect_version": 2,
                        "enabled": True,
                        "parameters": drive_parameters,
                        "cabinet_fir_coefficients": [0.72, -0.19, 0.11, 0.035, -0.015],
                        "cabinet_fir_sample_rate_hz": 48000,
                    },
                ],
                "assets": [],
                "controllers": [],
                "scenes": [
                    {
                        "id": "scene.lift",
                        "name": "Lift",
                        "overrides": [
                            {
                                "stage_id": "boost-main",
                                "parameters": [
                                    {"id": "gain_db", "type": "number", "value": 9}
                                ],
                            }
                        ],
                    },
                    {"id": "scene.drive", "name": "Drive", "overrides": []},
                ],
            }
        ),
        encoding="utf-8",
    )


def test_poly_pitch_preset_save_as(
    wine: str, environment: dict[str, str], root: Path,
) -> bool:
    source = root / "poly-pitch-source.preset.json"
    destination = root / "poly-pitch-edited.preset.json"
    write_poly_pitch_preset(source)
    source_bytes = source.read_bytes()
    result = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(source),
         "--set-stage-parameter", "stage.poly-pitch", "pitch_semitones", "12",
         "--set-scene-parameter", "scene.drop", "stage.poly-pitch",
         "pitch_semitones", "-11", "--save-as", wine_path(destination)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if result.returncode != 0 or "Saved 2 typed preset parameter edit(s)" not in result.stdout:
        print("Windows Poly Pitch preset Save As failed", file=sys.stderr)
        print(result.stdout, end="")
        print(result.stderr, end="", file=sys.stderr)
        return False
    if source.read_bytes() != source_bytes or not destination.is_file():
        print("Windows Poly Pitch Save As changed its source or missed its output", file=sys.stderr)
        return False
    saved = json.loads(destination.read_text(encoding="utf-8"))
    stage = saved["stages"][0]
    base = {parameter["id"]: parameter["value"] for parameter in stage["parameters"]}
    override = saved["scenes"][0]["overrides"][0]
    scene = {parameter["id"]: parameter["value"] for parameter in override["parameters"]}
    if (saved.get("schema_version") != 13 or stage.get("effect_id") != "poly-pitch" or
            base.get("pitch_semitones") != 12 or scene.get("pitch_semitones") != -11 or
            scene.get("global_mix_enabled") != 1):
        print("Windows Poly Pitch base/Drop Tune state did not survive native preset Save As", file=sys.stderr)
        return False
    return True


def test_parameter_save_as(wine: str, environment: dict[str, str], root: Path) -> bool:
    source = root / "parameter-source.preset.json"
    destination = root / "parameter-edited.preset.json"
    write_parameter_preset(source)
    source_bytes = source.read_bytes()
    arguments = [
        "--preset", wine_path(source),
        "--set-stage-parameter", "boost-main", "gain_db", "6.5",
        "--set-scene-parameter", "scene.lift", "boost-main", "gain_db", "12",
        "--set-stage-parameter", "space-main", "mode", "large",
        "--set-scene-parameter", "scene.drive", "stage.drive", "low_mute", "true",
        "--set-scene-parameter", "scene.drive", "stage.drive",
        "custom_cabinet_ir_enabled", "true",
        "--save-as", wine_path(destination),
    ]
    result = subprocess.run(
        [wine, str(EXE), *arguments],
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0 or "Saved 5 typed preset parameter edit(s)" not in result.stdout:
        print("Windows offline parameter Save As failed", file=sys.stderr)
        print(result.stdout, end="")
        print(result.stderr, end="", file=sys.stderr)
        return False
    if source.read_bytes() != source_bytes or not destination.is_file():
        print("Windows parameter Save As did not preserve source/create output", file=sys.stderr)
        return False
    saved = json.loads(destination.read_text(encoding="utf-8"))
    stages = {stage["id"]: stage for stage in saved["stages"]}
    scene_overrides = {
        scene["id"]: {item["stage_id"]: item for item in scene["overrides"]}
        for scene in saved["scenes"]
    }
    values = {
        item["id"]: item["value"] for item in stages["boost-main"]["parameters"]
    }
    lift_values = {
        item["id"]: item["value"]
        for item in scene_overrides["scene.lift"]["boost-main"]["parameters"]
    }
    reverb_values = {
        item["id"]: item["value"] for item in stages["space-main"]["parameters"]
    }
    drive_scene_values = {
        item["id"]: item["value"]
        for item in scene_overrides["scene.drive"]["stage.drive"]["parameters"]
    }
    drive_stage = stages["stage.drive"]
    expected_fir = [0.72, -0.19, 0.11, 0.035, -0.015]
    actual_fir = drive_stage.get("cabinet_fir_coefficients")
    fir_matches = (
        isinstance(actual_fir, list)
        and len(actual_fir) == len(expected_fir)
        and all(
            isinstance(actual, (int, float))
            and math.isclose(actual, expected, rel_tol=0.0, abs_tol=1.0e-7)
            for actual, expected in zip(actual_fir, expected_fir)
        )
    )
    if not (
        values["gain_db"] == 6.5
        and lift_values["gain_db"] == 12
        and reverb_values["mode"] == "large"
        and drive_scene_values["low_mute"] is True
        and drive_scene_values["custom_cabinet_ir_enabled"] is True
        and drive_stage["effect_version"] == 2
        and fir_matches
        and drive_stage["cabinet_fir_sample_rate_hz"] == 48000
    ):
        print("Windows parameter Save As did not preserve ThreeBandDrive FIR v2 or typed scene edits", file=sys.stderr)
        print(
            "ThreeBandDrive stage: "
            f"effect_version={drive_stage.get('effect_version')!r}, "
            f"cabinet_fir_coefficients={drive_stage.get('cabinet_fir_coefficients')!r}, "
            f"cabinet_fir_sample_rate_hz={drive_stage.get('cabinet_fir_sample_rate_hz')!r}; "
            f"scene values={drive_scene_values!r}",
            file=sys.stderr,
        )
        return False

    missing_save_as = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(source),
         "--set-stage-parameter", "boost-main", "gain_db", "6"],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if missing_save_as.returncode != 2 or "require --save-as FILE" not in missing_save_as.stderr:
        print("Windows parameter edit without explicit Save As was not rejected", file=sys.stderr)
        return False
    invalid_value = root / "invalid-parameter-output.preset.json"
    invalid = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(source),
         "--set-stage-parameter", "boost-main", "gain_db", "25",
         "--save-as", wine_path(invalid_value)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if invalid.returncode != 1 or invalid_value.exists():
        print("Windows out-of-range parameter edit was saved", file=sys.stderr)
        return False

    removal_source = root / "stage-removal-source.preset.json"
    removal_destination = root / "stage-removal-edited.preset.json"
    removal_document = json.loads(source_bytes)
    drive_scene = next(
        scene for scene in removal_document["scenes"]
        if scene["id"] == "scene.drive"
    )
    drive_scene["overrides"] = [
        {
            "stage_id": "space-main",
            "parameters": [{"id": "mode", "type": "choice", "value": "room"}],
        },
        {
            "stage_id": "stage.drive",
            "parameters": [{"id": "low_mute", "type": "boolean", "value": False}],
        },
    ]
    removal_document["controllers"] = [
        {
            "id": "controller.reverb", "source_id": "expression.1",
            "target_stage_id": "space-main", "target_parameter_id": "mix_percent",
            "minimum": 0, "maximum": 1, "curve": "linear", "inverted": False,
        },
        {
            "id": "controller.drive", "source_id": "expression.2",
            "target_stage_id": "stage.drive", "target_parameter_id": "mid_drive",
            "minimum": 0, "maximum": 1, "curve": "linear", "inverted": False,
        },
        {
            "id": "controller.boost", "source_id": "expression.3",
            "target_stage_id": "boost-main", "target_parameter_id": "gain_db",
            "minimum": 0, "maximum": 12, "curve": "linear", "inverted": False,
        },
    ]
    removal_source.write_text(
        json.dumps(removal_document, indent=2) + "\n", encoding="utf-8"
    )
    removal_source_bytes = removal_source.read_bytes()
    removed = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(removal_source),
         "--remove-stage", "space-main", "--remove-stage", "stage.drive",
         "--save-as", wine_path(removal_destination)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if (
        removed.returncode != 0
        or "Saved 2 stage removal(s)" not in removed.stdout
        or removal_source.read_bytes() != removal_source_bytes
        or not removal_destination.is_file()
    ):
        print("Windows offline stage-removal Save As failed", file=sys.stderr)
        print(removed.stdout, end="")
        print(removed.stderr, end="", file=sys.stderr)
        return False
    removed_document = json.loads(removal_destination.read_text(encoding="utf-8"))
    removed_scenes = {
        scene["id"]: scene["overrides"] for scene in removed_document["scenes"]
    }
    if not (
        [stage["id"] for stage in removed_document["stages"]] == ["boost-main"]
        and [controller["id"] for controller in removed_document["controllers"]]
        == ["controller.boost"]
        and removed_scenes["scene.drive"] == []
        and removed_scenes["scene.lift"][0]["stage_id"] == "boost-main"
    ):
        print("Windows stage removal did not preserve unrelated references", file=sys.stderr)
        return False

    missing_remove_save_as = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(removal_source),
         "--remove-stage", "space-main"],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if (
        missing_remove_save_as.returncode != 2
        or "require --save-as FILE" not in missing_remove_save_as.stderr
        or removal_source.read_bytes() != removal_source_bytes
    ):
        print("Windows stage removal without Save As was not rejected safely", file=sys.stderr)
        return False

    invalid_removal_output = root / "invalid-stage-removal.preset.json"
    invalid_removal = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(removal_source),
         "--remove-stage", "missing.stage", "--save-as",
         wine_path(invalid_removal_output)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if (
        invalid_removal.returncode != 1
        or invalid_removal_output.exists()
        or removal_source.read_bytes() != removal_source_bytes
    ):
        print("Windows unknown-stage removal was saved or changed its source", file=sys.stderr)
        return False

    duplicate_removal_output = root / "duplicate-stage-removal.preset.json"
    duplicate_removal = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(removal_source),
         "--remove-stage", "stage.drive", "--remove-stage", "stage.drive",
         "--save-as", wine_path(duplicate_removal_output)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if (
        duplicate_removal.returncode != 2
        or not duplicate_removal.stderr
        or duplicate_removal_output.exists()
        or removal_source.read_bytes() != removal_source_bytes
    ):
        print("Windows duplicate stage removal was not rejected safely", file=sys.stderr)
        return False

    occupied_removal_output = root / "occupied-stage-removal.preset.json"
    occupied_removal_bytes = b"keep this existing file\n"
    occupied_removal_output.write_bytes(occupied_removal_bytes)
    occupied_removal = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(removal_source),
         "--remove-stage", "space-main", "--save-as",
         wine_path(occupied_removal_output)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    occupied_removal_backups = list(
        root.glob(occupied_removal_output.name + ".bak.*")
    )
    if (
        occupied_removal.returncode != 0
        or not occupied_removal_output.is_file()
        or len(occupied_removal_backups) != 1
        or occupied_removal_backups[0].read_bytes() != occupied_removal_bytes
        or removal_source.read_bytes() != removal_source_bytes
    ):
        print("Windows stage-removal Save As did not preserve its previous destination", file=sys.stderr)
        print(occupied_removal.stdout, end="")
        print(occupied_removal.stderr, end="", file=sys.stderr)
        return False

    reordered_destination = root / "stage-reordered.preset.json"
    reordered = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(removal_source),
         "--move-stage", "stage.drive", "0",
         "--save-as", wine_path(reordered_destination)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if (
        reordered.returncode != 0
        or "Saved 1 stage reorder(s)" not in reordered.stdout
        or removal_source.read_bytes() != removal_source_bytes
        or not reordered_destination.is_file()
    ):
        print("Windows offline stage-reorder Save As failed", file=sys.stderr)
        print(reordered.stdout, end="")
        print(reordered.stderr, end="", file=sys.stderr)
        return False
    reordered_document = json.loads(reordered_destination.read_text(encoding="utf-8"))
    if not (
        [stage["id"] for stage in reordered_document["stages"]]
        == ["stage.drive", "boost-main", "space-main"]
        and reordered_document["controllers"] == removal_document["controllers"]
        and reordered_document["scenes"] == removal_document["scenes"]
    ):
        print("Windows stage reordering changed order or stable references", file=sys.stderr)
        return False

    multi_reordered_destination = root / "stage-multi-reordered.preset.json"
    multi_reordered = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(removal_source),
         "--move-stage", "stage.drive", "0",
         "--move-stage", "space-main", "1",
         "--save-as", wine_path(multi_reordered_destination)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if (
        multi_reordered.returncode != 0
        or [stage["id"] for stage in json.loads(
            multi_reordered_destination.read_text(encoding="utf-8"))["stages"]]
        != ["stage.drive", "space-main", "boost-main"]
    ):
        print("Windows sequential stage moves did not apply in command order", file=sys.stderr)
        print(multi_reordered.stdout, end="")
        print(multi_reordered.stderr, end="", file=sys.stderr)
        return False

    missing_move_save_as = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(removal_source),
         "--move-stage", "stage.drive", "0"],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if (
        missing_move_save_as.returncode != 2
        or "require --save-as FILE" not in missing_move_save_as.stderr
        or removal_source.read_bytes() != removal_source_bytes
    ):
        print("Windows stage move without Save As was not rejected safely", file=sys.stderr)
        return False

    invalid_move_destination = root / "invalid-stage-move.preset.json"
    invalid_move = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(removal_source),
         "--move-stage", "stage.drive", "3", "--save-as",
         wine_path(invalid_move_destination)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if (
        invalid_move.returncode != 1
        or invalid_move_destination.exists()
        or removal_source.read_bytes() != removal_source_bytes
    ):
        print("Windows out-of-range stage move was saved or changed its source", file=sys.stderr)
        return False

    unknown_move_destination = root / "unknown-stage-move.preset.json"
    unknown_move = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(removal_source),
         "--move-stage", "missing.stage", "0", "--save-as",
         wine_path(unknown_move_destination)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if (
        unknown_move.returncode != 1
        or unknown_move_destination.exists()
        or removal_source.read_bytes() != removal_source_bytes
    ):
        print("Windows unknown-stage move was saved or changed its source", file=sys.stderr)
        return False

    for label, position in (("negative", "-1"), ("non-numeric", "first")):
        invalid_position_destination = root / f"invalid-stage-move-{label}.preset.json"
        invalid_position = subprocess.run(
            [wine, str(EXE), "--preset", wine_path(removal_source),
             "--move-stage", "stage.drive", position, "--save-as",
             wine_path(invalid_position_destination)],
            cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
        )
        if (
            invalid_position.returncode != 2
            or invalid_position_destination.exists()
            or removal_source.read_bytes() != removal_source_bytes
        ):
            print(f"Windows {label} stage position was not rejected safely", file=sys.stderr)
            return False

    duplicate_move_destination = root / "duplicate-stage-move.preset.json"
    duplicate_move = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(removal_source),
         "--move-stage", "stage.drive", "0",
         "--move-stage", "stage.drive", "1",
         "--save-as", wine_path(duplicate_move_destination)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if (
        duplicate_move.returncode != 2
        or duplicate_move_destination.exists()
        or removal_source.read_bytes() != removal_source_bytes
    ):
        print("Windows duplicate stage movement was not rejected safely", file=sys.stderr)
        return False

    occupied_move_destination = root / "occupied-stage-move.preset.json"
    occupied_move_bytes = b"keep this existing file\n"
    occupied_move_destination.write_bytes(occupied_move_bytes)
    occupied_move = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(removal_source),
         "--move-stage", "stage.drive", "0", "--save-as",
         wine_path(occupied_move_destination)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    occupied_move_backups = list(
        root.glob(occupied_move_destination.name + ".bak.*")
    )
    if (
        occupied_move.returncode != 0
        or not occupied_move_destination.is_file()
        or len(occupied_move_backups) != 1
        or occupied_move_backups[0].read_bytes() != occupied_move_bytes
        or removal_source.read_bytes() != removal_source_bytes
    ):
        print("Windows stage-move Save As did not preserve its previous destination", file=sys.stderr)
        print(occupied_move.stdout, end="")
        print(occupied_move.stderr, end="", file=sys.stderr)
        return False

    donor_document = json.loads(json.dumps(removal_document))
    donor_stage = next(
        stage for stage in donor_document["stages"]
        if stage["id"] == "space-main"
    )
    donor_stage["id"] = "donor.space"
    donor_document["id"] = "preset.stage-insert-donor"
    donor_document["stages"] = [donor_stage]
    donor_document["scenes"] = [
        {
            "id": "scene.donor",
            "name": "Donor Scene",
            "overrides": [
                {
                    "stage_id": "donor.space",
                    "parameters": [
                        {"id": "mix_percent", "type": "number", "value": 91}
                    ],
                }
            ],
        }
    ]
    donor_document["controllers"] = [
        {
            "id": "controller.donor-space",
            "source_id": "expression.9",
            "target_stage_id": "donor.space",
            "target_parameter_id": "mix_percent",
            "minimum": 0,
            "maximum": 1,
            "curve": "linear",
            "inverted": False,
        }
    ]
    donor_source = root / "stage-insert-donor.preset.json"
    donor_source.write_text(
        json.dumps(donor_document, indent=2) + "\n", encoding="utf-8"
    )
    donor_source_bytes = donor_source.read_bytes()

    inserted_destination = root / "stage-inserted.preset.json"
    inserted = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(removal_source),
         "--insert-stage", wine_path(donor_source), "donor.space",
         "inserted.space", "1", "--save-as", wine_path(inserted_destination)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if (
        inserted.returncode != 0
        or "Saved 1 stage insertion(s)" not in inserted.stdout
        or removal_source.read_bytes() != removal_source_bytes
        or donor_source.read_bytes() != donor_source_bytes
        or not inserted_destination.is_file()
    ):
        print("Windows offline configured-stage insertion Save As failed", file=sys.stderr)
        print(inserted.stdout, end="")
        print(inserted.stderr, end="", file=sys.stderr)
        return False
    inserted_document = json.loads(
        inserted_destination.read_text(encoding="utf-8")
    )
    expected_inserted_stage = json.loads(json.dumps(donor_stage))
    expected_inserted_stage["id"] = "inserted.space"
    expected_inserted_stage["enabled"] = False
    if not (
        [stage["id"] for stage in inserted_document["stages"]]
        == ["boost-main", "inserted.space", "space-main", "stage.drive"]
        and inserted_document["stages"][1] == expected_inserted_stage
        and inserted_document["assets"] == removal_document["assets"]
        and inserted_document["scenes"] == removal_document["scenes"]
        and inserted_document["controllers"] == removal_document["controllers"]
    ):
        print(
            "Windows stage insertion changed donor settings or target references",
            file=sys.stderr,
        )
        return False

    repeated_insert_destination = root / "stage-repeated-insertion.preset.json"
    repeated_insert = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(removal_source),
         "--insert-stage", wine_path(donor_source), "donor.space",
         "first.space", "0", "--insert-stage", wine_path(donor_source),
         "donor.space", "last.space", "4", "--save-as",
         wine_path(repeated_insert_destination)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    repeated_document = json.loads(
        repeated_insert_destination.read_text(encoding="utf-8")
    )
    if (
        repeated_insert.returncode != 0
        or [stage["id"] for stage in repeated_document["stages"]]
        != [
            "first.space", "boost-main", "space-main", "stage.drive",
            "last.space",
        ]
        or repeated_document["stages"][0]["enabled"]
        or repeated_document["stages"][-1]["enabled"]
    ):
        print(
            "Windows repeated stage insertions did not preserve command order "
            "or bypass defaults",
            file=sys.stderr,
        )
        print(repeated_insert.stdout, end="")
        print(repeated_insert.stderr, end="", file=sys.stderr)
        return False

    missing_insert_save_as = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(removal_source),
         "--insert-stage", wine_path(donor_source), "donor.space",
         "inserted.no-save", "1"],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if (
        missing_insert_save_as.returncode != 2
        or "require --save-as FILE" not in missing_insert_save_as.stderr
        or removal_source.read_bytes() != removal_source_bytes
        or donor_source.read_bytes() != donor_source_bytes
    ):
        print("Windows stage insertion without Save As was not rejected safely", file=sys.stderr)
        return False

    for label, source_stage_id, new_stage_id, position in (
        ("unknown-source", "missing.space", "missing.copy", "0"),
        ("duplicate-target-id", "donor.space", "space-main", "0"),
        ("out-of-range", "donor.space", "outside.copy", "4"),
    ):
        invalid_insert_destination = (
            root / f"invalid-stage-insertion-{label}.preset.json"
        )
        invalid_insert = subprocess.run(
            [wine, str(EXE), "--preset", wine_path(removal_source),
             "--insert-stage", wine_path(donor_source), source_stage_id,
             new_stage_id, position, "--save-as",
             wine_path(invalid_insert_destination)],
            cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
        )
        if (
            invalid_insert.returncode != 1
            or invalid_insert_destination.exists()
            or removal_source.read_bytes() != removal_source_bytes
            or donor_source.read_bytes() != donor_source_bytes
        ):
            print(
                f"Windows {label} stage insertion was not rejected safely",
                file=sys.stderr,
            )
            print(invalid_insert.stdout, end="")
            print(invalid_insert.stderr, end="", file=sys.stderr)
            return False

    duplicate_insert_destination = root / "duplicate-stage-insertion.preset.json"
    duplicate_insert = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(removal_source),
         "--insert-stage", wine_path(donor_source), "donor.space",
         "duplicate.copy", "0", "--insert-stage", wine_path(donor_source),
         "donor.space", "duplicate.copy", "1", "--save-as",
         wine_path(duplicate_insert_destination)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if (
        duplicate_insert.returncode != 2
        or duplicate_insert_destination.exists()
        or removal_source.read_bytes() != removal_source_bytes
        or donor_source.read_bytes() != donor_source_bytes
    ):
        print("Windows duplicate inserted stage IDs were not rejected safely", file=sys.stderr)
        return False

    for label, position in (("negative", "-1"), ("non-numeric", "first")):
        invalid_insert_destination = (
            root / f"invalid-stage-insertion-position-{label}.preset.json"
        )
        invalid_insert = subprocess.run(
            [wine, str(EXE), "--preset", wine_path(removal_source),
             "--insert-stage", wine_path(donor_source), "donor.space",
             f"bad-{label}.space", position, "--save-as",
             wine_path(invalid_insert_destination)],
            cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
        )
        if (
            invalid_insert.returncode != 2
            or invalid_insert_destination.exists()
            or removal_source.read_bytes() != removal_source_bytes
            or donor_source.read_bytes() != donor_source_bytes
        ):
            print(
                f"Windows {label} stage insertion position was not rejected safely",
                file=sys.stderr,
            )
            return False

    asset_donor = root / "stage-insert-asset-donor.preset.json"
    write_nam_preset(asset_donor)
    asset_donor_bytes = asset_donor.read_bytes()
    asset_insert_destination = root / "stage-insert-asset-rejected.preset.json"
    asset_insert = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(removal_source),
         "--insert-stage", wine_path(asset_donor), "stage.nam",
         "inserted.nam", "0", "--save-as", wine_path(asset_insert_destination)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if (
        asset_insert.returncode != 1
        or "asset-backed stages cannot be inserted" not in asset_insert.stderr
        or asset_insert_destination.exists()
        or asset_donor.read_bytes() != asset_donor_bytes
        or removal_source.read_bytes() != removal_source_bytes
    ):
        print(
            "Windows asset-backed stage insertion was not rejected safely",
            file=sys.stderr,
        )
        print(asset_insert.stdout, end="")
        print(asset_insert.stderr, end="", file=sys.stderr)
        return False

    string_asset_document = json.loads(json.dumps(donor_document))
    string_asset_document["assets"] = [
        {
            "id": "room",
            "kind": "other",
            "path": "donor/room.bin",
            "sha256": "0" * 64,
            "provenance": {
                "origin": "Windows host smoke fixture",
                "license": "test-only",
                "attribution": "stage insertion reference test",
            },
        }
    ]
    string_asset_source = root / "stage-insert-string-asset-donor.preset.json"
    string_asset_source.write_text(
        json.dumps(string_asset_document, indent=2) + "\n", encoding="utf-8"
    )
    string_asset_source_bytes = string_asset_source.read_bytes()
    string_asset_destination = root / "stage-insert-string-asset-rejected.preset.json"
    string_asset_insert = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(removal_source),
         "--insert-stage", wine_path(string_asset_source), "donor.space",
         "inserted.string-asset", "0", "--save-as",
         wine_path(string_asset_destination)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if (
        string_asset_insert.returncode != 1
        or "asset-backed stages cannot be inserted" not in string_asset_insert.stderr
        or string_asset_destination.exists()
        or string_asset_source.read_bytes() != string_asset_source_bytes
        or removal_source.read_bytes() != removal_source_bytes
    ):
        print(
            "Windows stage insertion copied a string-valued donor asset reference",
            file=sys.stderr,
        )
        print(string_asset_insert.stdout, end="")
        print(string_asset_insert.stderr, end="", file=sys.stderr)
        return False

    donor_overwrite = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(removal_source),
         "--insert-stage", wine_path(donor_source), "donor.space",
         "protected.copy", "1", "--save-as", wine_path(donor_source)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if (
        donor_overwrite.returncode == 0
        or donor_source.read_bytes() != donor_source_bytes
        or removal_source.read_bytes() != removal_source_bytes
    ):
        print("Windows stage insertion overwrote its donor preset", file=sys.stderr)
        return False

    occupied_insert_destination = root / "occupied-stage-insertion.preset.json"
    occupied_insert_bytes = b"keep this existing file\n"
    occupied_insert_destination.write_bytes(occupied_insert_bytes)
    occupied_insert = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(removal_source),
         "--insert-stage", wine_path(donor_source), "donor.space",
         "occupied.copy", "1", "--save-as",
         wine_path(occupied_insert_destination)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    occupied_insert_backups = list(
        root.glob(occupied_insert_destination.name + ".bak.*")
    )
    if (
        occupied_insert.returncode != 0
        or not occupied_insert_destination.is_file()
        or len(occupied_insert_backups) != 1
        or occupied_insert_backups[0].read_bytes() != occupied_insert_bytes
        or removal_source.read_bytes() != removal_source_bytes
        or donor_source.read_bytes() != donor_source_bytes
    ):
        print(
            "Windows stage-insertion Save As did not preserve its previous "
            "destination",
            file=sys.stderr,
        )
        print(occupied_insert.stdout, end="")
        print(occupied_insert.stderr, end="", file=sys.stderr)
        return False
    return True


def write_pcm16_wav(path: Path, sample_rate: int, samples: list[float]) -> None:
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes(b"".join(
            struct.pack("<h", round(max(-1.0, min(1.0, value)) * 32767.0))
            for value in samples
        ))


def write_stereo_pcm16_wav(
    path: Path, sample_rate: int, samples: list[float]
) -> None:
    with wave.open(str(path), "wb") as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        frames = []
        for sample in samples:
            value = round(max(-1.0, min(1.0, sample)) * 32767.0)
            frames.append(struct.pack("<hh", value, value))
        output.writeframes(b"".join(frames))


def test_fir_authoring_save_as(
    wine: str, environment: dict[str, str], root: Path
) -> bool:
    help_result = subprocess.run(
        [wine, str(EXE), "--help"], cwd=ROOT, env=environment,
        capture_output=True, text=True, check=False,
    )
    if (help_result.returncode != 0
            or "--set-stage-cabinet-fir STAGE-ID WAV on|off"
            not in help_result.stdout
            or "48000 Hz PCM/float32" not in help_result.stdout):
        print("Windows FIR authoring command and limits are missing from help",
              file=sys.stderr)
        return False
    source = root / "fir-authoring-source.preset.json"
    write_parameter_preset(source)
    source_document = json.loads(source.read_text(encoding="utf-8"))
    drive = next(stage for stage in source_document["stages"]
                 if stage["id"] == "stage.drive")
    drive["effect_version"] = 1
    drive["parameters"] = [
        parameter for parameter in drive["parameters"]
        if parameter["id"] != "custom_cabinet_ir_enabled"
    ]
    drive.pop("cabinet_fir_coefficients")
    drive.pop("cabinet_fir_sample_rate_hz")
    source_document["stages"] = [drive]
    source_document["scenes"] = []
    source_document["controllers"] = []
    source.write_text(json.dumps(source_document, indent=2) + "\n",
                      encoding="utf-8")
    source_bytes = source.read_bytes()

    wav = root / "linear-phase-48k.wav"
    expected_taps = [0.0625, 0.25, 0.5, 0.25, 0.0625]
    write_pcm16_wav(wav, 48000, expected_taps)
    destination = root / "fir-authoring-on.preset.json"
    imported = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(source),
         "--set-stage-cabinet-fir", "stage.drive", wine_path(wav), "on",
         "--save-as", wine_path(destination)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if (
        imported.returncode != 0
        or "Saved 1 ThreeBandDrive cabinet FIR edit(s)" not in imported.stdout
        or not destination.is_file()
        or source.read_bytes() != source_bytes
    ):
        print("Windows custom cabinet FIR authoring Save As failed", file=sys.stderr)
        print(imported.stdout, end="")
        print(imported.stderr, end="", file=sys.stderr)
        return False
    saved = json.loads(destination.read_text(encoding="utf-8"))
    stage = saved["stages"][0]
    enabled = {item["id"]: item["value"] for item in stage["parameters"]}
    taps = stage.get("cabinet_fir_coefficients")
    if not (
        stage["effect_version"] == 2
        and stage["cabinet_fir_sample_rate_hz"] == 48000
        and isinstance(taps, list)
        and len(taps) == len(expected_taps)
        and all(math.isclose(actual, expected, rel_tol=0.0, abs_tol=5.0e-5)
                for actual, expected in zip(taps, expected_taps))
        and enabled["custom_cabinet_ir_enabled"] is True
    ):
        print("Windows custom FIR authoring did not save expected v2 state",
              file=sys.stderr)
        return False

    off_destination = root / "fir-authoring-off.preset.json"
    disabled = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(source),
         "--set-stage-cabinet-fir", "stage.drive", wine_path(wav), "off",
         "--save-as", wine_path(off_destination)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if disabled.returncode != 0 or not off_destination.is_file():
        print("Windows explicit-off custom FIR Save As failed", file=sys.stderr)
        print(disabled.stdout, end="")
        print(disabled.stderr, end="", file=sys.stderr)
        return False
    off_stage = json.loads(off_destination.read_text(encoding="utf-8"))["stages"][0]
    off_parameters = {item["id"]: item["value"] for item in off_stage["parameters"]}
    if off_parameters.get("custom_cabinet_ir_enabled") is not False:
        print("Windows custom FIR import did not preserve explicit bypass",
              file=sys.stderr)
        return False

    missing_save_as = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(source),
         "--set-stage-cabinet-fir", "stage.drive", wine_path(wav), "on"],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if (missing_save_as.returncode != 2
            or "offline graph edits require --save-as FILE"
            not in missing_save_as.stderr
            or source.read_bytes() != source_bytes):
        print("Windows FIR authoring without Save As was not rejected safely",
              file=sys.stderr)
        return False

    wrong_rate = root / "linear-phase-44k.wav"
    stereo = root / "stereo-fir.wav"
    oversized = root / "oversized-513-tap.wav"
    write_pcm16_wav(wrong_rate, 44100, expected_taps)
    write_stereo_pcm16_wav(stereo, 48000, expected_taps)
    write_pcm16_wav(oversized, 48000, [0.25] * 513)
    for label, invalid_wav in (("wrong rate", wrong_rate),
                               ("stereo WAV", stereo),
                               ("oversized tap count", oversized)):
        invalid_destination = root / f"invalid-{label.replace(' ', '-')}.preset.json"
        invalid = subprocess.run(
            [wine, str(EXE), "--preset", wine_path(source),
             "--set-stage-cabinet-fir", "stage.drive", wine_path(invalid_wav), "on",
             "--save-as", wine_path(invalid_destination)],
            cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
        )
        if (invalid.returncode != 1 or invalid_destination.exists()
                or source.read_bytes() != source_bytes):
            print(f"Windows FIR authoring accepted {label} or changed source",
                  file=sys.stderr)
            print(invalid.stdout, end="")
            print(invalid.stderr, end="", file=sys.stderr)
            return False

    unsupported_destination = root / "unsupported-stage.preset.json"
    unsupported = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(source),
         "--set-stage-cabinet-fir", "missing.stage", wine_path(wav), "on",
         "--save-as", wine_path(unsupported_destination)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if (unsupported.returncode != 1 or unsupported_destination.exists()
            or source.read_bytes() != source_bytes):
        print("Windows FIR authoring accepted an unknown stage or changed source",
              file=sys.stderr)
        return False

    duplicate_destination = root / "duplicate-fir-stage.preset.json"
    duplicate = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(source),
         "--set-stage-cabinet-fir", "stage.drive", wine_path(wav), "on",
         "--set-stage-cabinet-fir", "stage.drive", wine_path(wav), "off",
         "--save-as", wine_path(duplicate_destination)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if duplicate.returncode != 2 or duplicate_destination.exists():
        print("Windows duplicate FIR stage assignment was not rejected",
              file=sys.stderr)
        return False

    maximum_wav = root / "maximum-512-tap.wav"
    maximum_destination = root / "maximum-512-tap.preset.json"
    write_pcm16_wav(maximum_wav, 48000, [0.5] + [0.0] * 511)
    maximum = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(source),
         "--set-stage-cabinet-fir", "stage.drive", wine_path(maximum_wav), "off",
         "--save-as", wine_path(maximum_destination)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if maximum.returncode != 0 or not maximum_destination.is_file():
        print("Windows maximum 512-tap FIR authoring failed", file=sys.stderr)
        print(maximum.stdout, end="")
        print(maximum.stderr, end="", file=sys.stderr)
        return False
    maximum_stage = json.loads(
        maximum_destination.read_text(encoding="utf-8"))["stages"][0]
    if len(maximum_stage["cabinet_fir_coefficients"]) != 512:
        print("Windows authoring did not save the maximum 512 taps", file=sys.stderr)
        return False

    mixed_destination = root / "mixed-fir-parameter-edit.preset.json"
    mixed = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(source),
         "--set-stage-cabinet-fir", "stage.drive", wine_path(wav), "on",
         "--set-stage-parameter", "stage.drive", "mid_drive", "2.0",
         "--save-as", wine_path(mixed_destination)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if (mixed.returncode != 2 or mixed_destination.exists()
            or source.read_bytes() != source_bytes):
        print("Windows accepted combined FIR and parameter edits", file=sys.stderr)
        return False
    return True


def test_scene_creation_save_as(
    wine: str, environment: dict[str, str], root: Path
) -> bool:
    source = root / "scene-create-source.preset.json"
    destination = root / "scene-create-output.preset.json"
    write_parameter_preset(source)
    source_bytes = source.read_bytes()
    created = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(source),
         "--create-scene", "scene.clean", "Clean channel",
         "--create-scene", "scene.lead", "Lead channel",
         "--save-as", wine_path(destination)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if (
        created.returncode != 0
        or "Saved 2 scene creation(s)" not in created.stdout
        or source.read_bytes() != source_bytes
        or not destination.is_file()
    ):
        print("Windows scene-creation Save As failed", file=sys.stderr)
        print(created.stdout, end="")
        print(created.stderr, end="", file=sys.stderr)
        return False
    saved = json.loads(destination.read_text(encoding="utf-8"))
    scenes = {scene["id"]: scene for scene in saved["scenes"]}
    if not (
        scenes["scene.clean"]["name"] == "Clean channel"
        and scenes["scene.clean"]["overrides"] == []
        and scenes["scene.lead"]["overrides"] == []
        and scenes["scene.lift"]["name"] == "Lift"
        and scenes["scene.drive"]["name"] == "Drive"
    ):
        print("Windows scene creation changed or populated unrelated scenes", file=sys.stderr)
        return False

    edited_destination = root / "scene-create-reopened-edit.preset.json"
    edited = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(destination),
         "--set-scene-parameter", "scene.clean", "boost-main", "gain_db", "7.5",
         "--save-as", wine_path(edited_destination)],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if edited.returncode != 0 or not edited_destination.is_file():
        print("Windows could not edit the saved new scene", file=sys.stderr)
        print(edited.stdout, end="")
        print(edited.stderr, end="", file=sys.stderr)
        return False
    edited_scenes = {
        scene["id"]: scene
        for scene in json.loads(edited_destination.read_text(encoding="utf-8"))["scenes"]
    }
    if edited_scenes["scene.clean"]["overrides"] != [{
        "stage_id": "boost-main",
        "parameters": [{"id": "gain_db", "type": "number", "value": 7.5}],
    }]:
        print("Windows reopened scene parameter edit did not persist", file=sys.stderr)
        return False

    missing_save_as = subprocess.run(
        [wine, str(EXE), "--preset", wine_path(source),
         "--create-scene", "scene.unsaved", "Unsaved"],
        cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
    )
    if (
        missing_save_as.returncode != 2
        or "offline graph edits require --save-as FILE" not in missing_save_as.stderr
        or source.read_bytes() != source_bytes
    ):
        print("Windows scene creation without Save As was not rejected", file=sys.stderr)
        return False

    for scene_id, name in (("scene.lift", "Duplicate ID"),
                           ("scene.other", "Lift")):
        invalid_destination = root / f"invalid-{scene_id.replace('.', '-')}.preset.json"
        invalid = subprocess.run(
            [wine, str(EXE), "--preset", wine_path(source),
             "--create-scene", scene_id if name != "Lift" else "scene.other", name,
             "--save-as", wine_path(invalid_destination)],
            cwd=ROOT, env=environment, capture_output=True, text=True, check=False,
        )
        if invalid.returncode != 1 or invalid_destination.exists():
            print("Windows duplicate scene ID/name was not rejected safely", file=sys.stderr)
            print(invalid.stdout, end="")
            print(invalid.stderr, end="", file=sys.stderr)
            return False
    return True


def wine_path(path: Path) -> str:
    return "Z:" + str(path.resolve()).replace("/", "\\")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--fir-persistence-only", action="store_true",
        help="run only the native ThreeBandDrive v2 Windows host persistence check",
    )
    parser.add_argument(
        "--fir-authoring-only", action="store_true",
        help="run only the Windows offline FIR WAV-to-preset authoring check",
    )
    args = parser.parse_args()
    wine = shutil.which("wine")
    if wine is None:
        print("Windows preset-host smoke test requires Wine", file=sys.stderr)
        return 2
    if not EXE.is_file():
        print(f"Windows preset host is missing: {EXE}", file=sys.stderr)
        return 2
    image = EXE.read_bytes()
    for runtime_dll in (b"libgcc_s_seh-1.dll", b"libstdc++-6.dll"):
        if runtime_dll in image:
            print(
                f"Windows preset host still requires {runtime_dll.decode()}",
                file=sys.stderr,
            )
            return 1

    with tempfile.TemporaryDirectory(prefix="multifx-preset-host-wine-") as prefix:
        environment = os.environ.copy()
        environment["WINEPREFIX"] = prefix
        environment.setdefault("WINEDEBUG", "-all")
        if args.fir_authoring_only:
            if not test_fir_authoring_save_as(wine, environment, Path(prefix)):
                return 1
            print("Windows ThreeBandDrive FIR authoring test passed")
            return 0
        if args.fir_persistence_only:
            if not test_parameter_save_as(wine, environment, Path(prefix)):
                return 1
            print("Windows ThreeBandDrive FIR v2 preset persistence test passed")
            return 0
        if not run_case(
            wine, environment, ["--help"], 0,
            ("Usage:", "Controls:", "switch to the next loaded preset",
             "edit a selected stage's numeric or choice parameter",
             "move the selected stage left / right",
             "--input-gate on|off", "--input-gate-threshold-db -80..-20",
             "g       toggle the global input gate",
             "v       consume and display post-trim input / final output peaks",
             "f       refresh the configured Cabinet IR library without changing the active graph",
             "--cabinet-ir-recommendations FILE", "--cabinet-ir-lock on|off",
             "c       remember the active exact NAM/Cabinet pair",
             "l       toggle the persistent automatic Cabinet recommendation lock",
             "Cabinet recommendations default to %LOCALAPPDATA%\\Multifx\\cabinet-ir-recommendations.json",
             "--list-nam-packs", "--nam-pack-model SOURCE LABEL",
             "--nam-pack-assign PACK_ID SHA256 STAGE_ID",
             "--update-nam-model-metadata SLOT_1_TO_9 SHA256 LABEL",
             "--create-scene SCENE-ID NAME",
             "--insert-stage SOURCE-PRESET STAGE-ID NEW-STAGE-ID POSITION",
             "--set-stage-cabinet-fir STAGE-ID WAV on|off", "48000 Hz",
             "--input-calibration-profile FILE",
             "Global gains and input gate default to %LOCALAPPDATA%\\Multifx\\global-audio.json",
             "Input calibration defaults to %LOCALAPPDATA%\\Multifx\\input-calibration.json",
             "--calibration-reference-recording WAV",
             "--calibration-reference-source manual|manufacturer"),
            "stdout"
        ):
            return 1
        if not run_case(
            wine, environment, ["--not-a-real-option"], 2,
            ("unknown option",), "stderr"
        ):
            return 1
        if not run_case(
            wine, environment, [], 2,
            ("at least one --preset file is required",), "stderr"
        ):
            return 1
        if not run_case(
            wine, environment, ["--preset"], 2,
            ("--preset requires a file path",), "stderr"
        ):
            return 1
        if not run_case(
            wine, environment, ["--save-as"], 2,
            ("--save-as requires a file path",), "stderr"
        ):
            return 1
        if not run_case(
            wine, environment, ["--input-calibration-profile"], 2,
            ("--input-calibration-profile requires a file path",), "stderr"
        ):
            return 1
        if not run_case(
            wine, environment, ["--cabinet-ir-recommendations"], 2,
            ("--cabinet-ir-recommendations requires a file path",), "stderr"
        ):
            return 1
        if not run_case(
            wine, environment, ["--cabinet-ir-lock", "maybe"], 2,
            ("--cabinet-ir-lock must be on or off",), "stderr"
        ):
            return 1
        recommendation_file = (
            Path(prefix) / "user-config" / "cabinet-ir-recommendations.json"
        )
        if not run_case(
            wine, environment,
            ["--cabinet-ir-recommendations", wine_path(recommendation_file),
             "--cabinet-ir-lock", "on"],
            0,
            ("Cabinet IR recommendation lock saved: on.",), "stdout"
        ):
            return 1
        recommendation_document = json.loads(
            recommendation_file.read_text(encoding="utf-8")
        )
        if recommendation_document.get("locked") is not True:
            print("Windows preset-host did not persist the Cabinet recommendation lock", file=sys.stderr)
            return 1
        if not run_case(
            wine, environment,
            ["--cabinet-ir-recommendations", wine_path(recommendation_file),
             "--cabinet-ir-lock", "off"],
            0,
            ("Cabinet IR recommendation lock saved: off.",), "stdout"
        ):
            return 1
        recommendation_document = json.loads(
            recommendation_file.read_text(encoding="utf-8")
        )
        if recommendation_document.get("locked") is not False:
            print("Windows preset-host did not persist the Cabinet recommendation unlock", file=sys.stderr)
            return 1
        invalid_recommendation_file = Path(prefix) / "invalid-cabinet-recommendations.json"
        invalid_recommendation_bytes = b"not valid json\n"
        invalid_recommendation_file.write_bytes(invalid_recommendation_bytes)
        if not run_case(
            wine, environment,
            ["--cabinet-ir-recommendations", wine_path(invalid_recommendation_file),
             "--cabinet-ir-lock", "on"],
            1,
            ("existing Cabinet IR recommendation file is invalid and was left untouched",),
            "stderr"
        ):
            return 1
        if invalid_recommendation_file.read_bytes() != invalid_recommendation_bytes:
            print("Windows preset-host overwrote an invalid Cabinet recommendation file", file=sys.stderr)
            return 1
        if not run_case(
            wine, environment, ["--calibration-reference-recording"], 2,
            ("--calibration-reference-recording requires a WAV path",), "stderr"
        ):
            return 1
        missing_preset = Path(prefix) / "not-created-by-preset-host-test.json"
        wine_missing_preset = "Z:" + str(missing_preset).replace("/", "\\")
        if not run_case(
            wine, environment,
            ["--preset", wine_missing_preset,
             "--input-gain-db", "-24", "--output-gain-db", "12",
             "--input-gate", "on", "--input-gate-threshold-db", "-40"],
            1,
            ("Could not load preset",), "stderr"
        ):
            return 1
        for arguments, expected in (
            (["--input-gain-db", "-24.1"], "--input-gain-db requires"),
            (["--output-gain-db", "12.1"], "--output-gain-db requires"),
            (["--input-gate", "maybe"], "--input-gate must be on or off"),
            (["--input-gate-threshold-db", "-81"],
             "--input-gate-threshold-db requires"),
        ):
            if not run_case(
                wine, environment, arguments, 2, (expected,), "stderr"
            ):
                return 1
        if not run_case(
            wine, environment, ["--preset", wine_missing_preset], 1,
            ("Could not load preset",), "stderr"
        ):
            return 1
        source_preset = Path(prefix) / "source-preset.json"
        write_minimal_preset(source_preset)
        wine_source_preset = "Z:" + str(source_preset).replace("/", "\\")
        if not test_parameter_save_as(wine, environment, Path(prefix)):
            return 1
        if not test_poly_pitch_preset_save_as(wine, environment, Path(prefix)):
            return 1
        if not test_scene_creation_save_as(wine, environment, Path(prefix)):
            return 1
        if not run_case(
            wine, environment,
            ["--preset", wine_source_preset,
             "--save-as", wine_source_preset],
            2,
            ("Invalid --save-as destination", "must not overwrite a loaded preset"),
            "stderr",
        ):
            return 1
        share_source_preset = Path(prefix) / "poly-pitch-share-source.json"
        write_poly_pitch_preset(share_source_preset)
        wine_share_source_preset = wine_path(share_source_preset)
        share_file = Path(prefix) / "portable-preset-share.json"
        imported_share = Path(prefix) / "imported-shared-preset.json"
        if not run_case(
            wine, environment,
            ["--preset-share-export", wine_share_source_preset,
             wine_path(share_file)],
            0, ("Exported portable preset share to",), "stdout",
        ):
            return 1
        shared_document = json.loads(share_file.read_text(encoding="utf-8"))
        if (
            shared_document.get("format") != "multifx.preset-share"
            or shared_document.get("preset", {}).get("id") != "shared-preset"
            or shared_document.get("preset", {}).get("name") != "Shared preset"
            or "private.preset-id" in share_file.read_text(encoding="utf-8")
        ):
            print("Windows preset-share export is not sanitized or portable", file=sys.stderr)
            return 1
        if not run_case(
            wine, environment,
            ["--preset-share-import", wine_path(share_file),
             wine_path(imported_share)],
            0, ("Imported portable preset to",), "stdout",
        ):
            return 1
        imported_share_document = json.loads(
            imported_share.read_text(encoding="utf-8")
        )
        if (
            imported_share_document.get("schema_version") != 13
            or imported_share_document.get("id") != "shared-preset"
            or imported_share_document.get("stages", [{}])[0].get("effect_id") != "poly-pitch"
            or imported_share_document.get("stages", [{}])[0].get("parameters", [{}])[6].get("value") != 1
        ):
            print("Windows preset-share import did not write a current sanitized preset", file=sys.stderr)
            return 1
        if not run_case(
            wine, environment,
            ["--preset-share-import", wine_path(share_file),
             wine_path(share_file)],
            1, ("must not overwrite a loaded preset",), "stderr",
        ):
            return 1

        nam_library = Path(prefix) / "nam-user-library"
        nam_source = ROOT / "third_party/NeuralAmpModelerCore/example_models/A2.nam"
        if not nam_source.is_file():
            print(f"NAM host smoke fixture is missing: {nam_source}", file=sys.stderr)
            return 2
        missing_pack_provenance_library = Path(prefix) / "nam-pack-no-provenance-library"
        if not run_case(
            wine,
            environment,
            ["--nam-library-user", wine_path(missing_pack_provenance_library),
             "--import-nam-pack", "--nam-pack-model", wine_path(nam_source),
             "Local A2 pack fixture"],
            2,
            ("NAM import requires --nam-origin, --nam-license, and --nam-attribution",),
            "stderr",
        ):
            return 1
        if missing_pack_provenance_library.exists():
            print("Rejected Windows NAM pack import created its library directory", file=sys.stderr)
            return 1

        empty_pack_library = Path(prefix) / "nam-empty-pack-library"
        empty_pack_provenance = [
            "--nam-origin", "https://example.invalid/local-a2.nam",
            "--nam-license", "CC0-1.0 (test fixture declaration)",
            "--nam-attribution", "Recorded by the CLI acceptance test",
        ]
        if not run_case(
            wine,
            environment,
            ["--nam-library-user", wine_path(empty_pack_library),
             "--import-nam-pack", *empty_pack_provenance],
            2,
            ("--import-nam-pack requires at least one --nam-pack-model SOURCE LABEL",),
            "stderr",
        ):
            return 1
        if empty_pack_library.exists():
            print("Rejected empty Windows NAM pack import created its library directory", file=sys.stderr)
            return 1

        missing_pack_label_library = Path(prefix) / "nam-pack-missing-label-library"
        if not run_case(
            wine,
            environment,
            ["--nam-library-user", wine_path(missing_pack_label_library),
             "--import-nam-pack", "--nam-pack-model", wine_path(nam_source),
             "--list-nam-packs"],
            2,
            ("--nam-pack-model requires SOURCE and LABEL",),
            "stderr",
        ):
            return 1
        if missing_pack_label_library.exists():
            print("Rejected Windows NAM pack with a missing label created its library directory", file=sys.stderr)
            return 1

        missing_provenance_library = Path(prefix) / "nam-no-provenance-library"
        if not run_case(
            wine,
            environment,
            ["--nam-library-user", wine_path(missing_provenance_library),
             "--import-nam-model", "4", wine_path(nam_source), "Local A2 fixture"],
            2,
            ("NAM import requires --nam-origin, --nam-license, and --nam-attribution",),
            "stderr",
        ):
            return 1
        if missing_provenance_library.exists():
            print("Rejected Windows NAM import created its library directory", file=sys.stderr)
            return 1

        provenance = {
            "origin": "https://example.invalid/local-a2.nam",
            "license": "CC0-1.0 (test fixture declaration)",
            "attribution": "Recorded by the CLI acceptance test",
        }
        second_nam_source = Path(prefix) / "second-a2.nam"
        first_nam_bytes = nam_source.read_bytes()
        second_nam_bytes = first_nam_bytes.replace(b'"year": 2026', b'"year": 2025', 1)
        if second_nam_bytes == first_nam_bytes:
            print("NAM pack smoke fixture no longer contains its year marker", file=sys.stderr)
            return 2
        second_nam_source.write_bytes(second_nam_bytes)
        pack_library = Path(prefix) / "nam-pack-library"
        pack_import = subprocess.run(
            [wine, str(EXE),
             "--nam-library-user", wine_path(pack_library),
             "--nam-pack-model", wine_path(nam_source), "Local A2 pack fixture",
             "--nam-pack-model", wine_path(second_nam_source), "Second A2 pack fixture",
             "--import-nam-pack",
             "--nam-origin", provenance["origin"],
             "--nam-license", provenance["license"],
             "--nam-attribution", provenance["attribution"]],
            cwd=ROOT,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )
        pack_match = re.search(
            r"^Imported NAM pack: pack=([0-9a-f]{64}) models=2$",
            pack_import.stdout,
            flags=re.MULTILINE,
        )
        if pack_import.returncode != 0 or pack_match is None or "Imported NAM pack:" not in pack_import.stdout:
            print("Windows preset-host could not import the local NAM pack", file=sys.stderr)
            print(pack_import.stdout, end="")
            print(pack_import.stderr, end="", file=sys.stderr)
            return 1
        pack_id = pack_match.group(1)
        pack_hashes = [
            hashlib.sha256(first_nam_bytes).hexdigest(),
            hashlib.sha256(second_nam_bytes).hexdigest(),
        ]
        for source_bytes, digest in zip((first_nam_bytes, second_nam_bytes), pack_hashes):
            pack_model = pack_library / ".packs" / pack_id / "models" / f"{digest}.nam"
            if not pack_model.is_file() or pack_model.read_bytes() != source_bytes:
                print("Windows NAM pack import changed or omitted a local model", file=sys.stderr)
                return 1
        listed_packs = subprocess.run(
            [wine, str(EXE), "--nam-library-user", wine_path(pack_library),
             "--list-nam-packs"],
            cwd=ROOT,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )
        if (
            listed_packs.returncode != 0
            or re.search(
                rf"^pack={pack_id} models=2$",
                listed_packs.stdout,
                flags=re.MULTILINE,
            ) is None
            or any(f"sha256={digest}" not in listed_packs.stdout for digest in pack_hashes)
            or "label=Local A2 pack fixture" not in listed_packs.stdout
            or "label=Second A2 pack fixture" not in listed_packs.stdout
            or any(f"{field}={value}" not in listed_packs.stdout for field, value in provenance.items())
        ):
            print("Windows preset-host did not list the imported NAM pack and provenance", file=sys.stderr)
            print(listed_packs.stdout, end="")
            print(listed_packs.stderr, end="", file=sys.stderr)
            return 1

        pack_preset = Path(prefix) / "source-pack-preset.json"
        pack_assigned_preset = Path(prefix) / "assigned-pack-preset.json"
        write_nam_preset(pack_preset)
        pack_preset_bytes_before = pack_preset.read_bytes()
        pack_member_hash = pack_hashes[1]
        pack_member_asset = pack_preset.parent / "nam-models" / f"{pack_member_hash}.nam"

        def pack_assignment_arguments(
            output: Path,
            *,
            pack_value: str = pack_id,
            hash_value: str = pack_member_hash,
            stage_value: str = "stage.nam",
            include_preset: bool = True,
            include_save_as: bool = True,
            include_library: bool = True,
        ) -> list[str]:
            arguments: list[str] = []
            if include_preset:
                arguments.extend(["--preset", wine_path(pack_preset)])
            if include_save_as:
                arguments.extend(["--save-as", wine_path(output)])
            if include_library:
                arguments.extend(["--nam-library-user", wine_path(pack_library)])
            arguments.extend(["--nam-pack-assign", pack_value, hash_value, stage_value])
            return arguments

        missing_preset_output = Path(prefix) / "missing-pack-preset.json"
        if not run_case(
            wine, environment,
            pack_assignment_arguments(missing_preset_output, include_preset=False),
            2,
            ("--nam-pack-assign requires exactly one --preset file",),
            "stderr",
        ):
            return 1
        missing_save_as_output = Path(prefix) / "missing-pack-save-as.json"
        if not run_case(
            wine, environment,
            pack_assignment_arguments(missing_save_as_output, include_save_as=False),
            2,
            ("--nam-pack-assign requires --save-as FILE",),
            "stderr",
        ):
            return 1
        missing_library_output = Path(prefix) / "missing-pack-library.json"
        if not run_case(
            wine, environment,
            pack_assignment_arguments(missing_library_output, include_library=False),
            2,
            ("NAM pack assignment requires --nam-library-user DIR",),
            "stderr",
        ):
            return 1
        if any(path.exists() for path in (
            missing_preset_output, missing_save_as_output, missing_library_output,
        )):
            print("Missing NAM pack assignment options wrote a preset", file=sys.stderr)
            return 1

        missing_stage_value_output = Path(prefix) / "missing-pack-stage-value.json"
        if not run_case(
            wine, environment,
            ["--preset", wine_path(pack_preset),
             "--save-as", wine_path(missing_stage_value_output),
             "--nam-library-user", wine_path(pack_library),
             "--nam-pack-assign", pack_id, pack_member_hash,
             "--input-calibration-profile"],
            2,
            ("--nam-pack-assign requires PACK_ID, SHA256, and STAGE_ID",),
            "stderr",
        ):
            return 1
        if missing_stage_value_output.exists() or pack_member_asset.exists():
            print("Missing NAM pack assignment stage wrote a preset or asset", file=sys.stderr)
            return 1

        malformed_hash_output = Path(prefix) / "malformed-pack-hash.json"
        if not run_case(
            wine, environment,
            pack_assignment_arguments(malformed_hash_output, hash_value="not-a-hash"),
            2,
            ("--nam-pack-assign requires 64-character lowercase hexadecimal",),
            "stderr",
        ):
            return 1
        if malformed_hash_output.exists() or pack_member_asset.exists():
            print("Malformed NAM pack assignment changed preset assets", file=sys.stderr)
            return 1

        nonmember_hash = hashlib.sha256(b"not a member of this pack").hexdigest()
        nonmember_output = Path(prefix) / "nonmember-pack-assignment.json"
        nonmember_asset = pack_preset.parent / "nam-models" / f"{nonmember_hash}.nam"
        if not run_case(
            wine, environment,
            pack_assignment_arguments(nonmember_output, hash_value=nonmember_hash),
            1,
            ("Could not assign NAM pack member to stage",),
            "stderr",
        ):
            return 1
        if nonmember_output.exists() or nonmember_asset.exists() or pack_member_asset.exists():
            print("Nonmember NAM pack hash created an output or model asset", file=sys.stderr)
            return 1

        missing_stage_output = Path(prefix) / "missing-pack-stage.json"
        if not run_case(
            wine, environment,
            pack_assignment_arguments(missing_stage_output, stage_value="missing.stage"),
            1,
            ("Could not assign NAM pack member to stage 'missing.stage'",),
            "stderr",
        ):
            return 1
        if missing_stage_output.exists() or pack_member_asset.exists():
            print("Invalid NAM pack stage created an output or model asset", file=sys.stderr)
            return 1

        source_conflict_output = pack_preset
        if not run_case(
            wine, environment,
            pack_assignment_arguments(source_conflict_output),
            2,
            ("Invalid --save-as destination", "must not overwrite a loaded preset"),
            "stderr",
        ):
            return 1
        other_asset_root_output = Path(prefix) / "other-pack-asset-root" / "assigned.json"
        if not run_case(
            wine, environment,
            pack_assignment_arguments(other_asset_root_output),
            2,
            ("NAM pack assignment Save As must stay in the source preset asset root",),
            "stderr",
        ):
            return 1
        if (
            pack_preset.read_bytes() != pack_preset_bytes_before
            or other_asset_root_output.exists()
            or pack_member_asset.exists()
        ):
            print("Rejected Save As conflict changed the source or model assets", file=sys.stderr)
            return 1

        if not run_case(
            wine, environment,
            pack_assignment_arguments(pack_assigned_preset),
            0,
            ("Assigned NAM pack member", f"pack={pack_id}",
             f"sha256={pack_member_hash}", "stage=stage.nam"),
            "stdout",
        ):
            return 1
        assigned_pack = json.loads(pack_assigned_preset.read_text(encoding="utf-8"))
        assigned_pack_assets = [
            asset for asset in assigned_pack["assets"]
            if asset.get("kind") == "nam_model" and
            asset.get("sha256") == pack_member_hash
        ]
        if len(assigned_pack_assets) != 1:
            print("Pack assignment did not save exactly one asset with the selected hash", file=sys.stderr)
            return 1
        selected_pack_asset = assigned_pack_assets[0]
        assigned_pack_stage = next(
            stage for stage in assigned_pack["stages"] if stage["id"] == "stage.nam"
        )
        assigned_pack_model_parameter = next(
            parameter for parameter in assigned_pack_stage["parameters"]
            if parameter["id"] == "model"
        )
        selected_pack_model_bytes = (
            pack_assigned_preset.parent / selected_pack_asset["path"]
        ).read_bytes()
        if (
            selected_pack_asset.get("provenance") != provenance
            or selected_pack_asset.get("path") != f"nam-models/{pack_member_hash}.nam"
            or selected_pack_asset.get("id") != assigned_pack_model_parameter.get("value")
            or hashlib.sha256(selected_pack_model_bytes).hexdigest() != pack_member_hash
            or selected_pack_model_bytes != second_nam_bytes
            or pack_preset.read_bytes() != pack_preset_bytes_before
        ):
            print("Saved NAM pack assignment lost provenance, exact bytes, or source preservation", file=sys.stderr)
            return 1

        if not run_case(
            wine,
            environment,
            ["--nam-library-user", wine_path(nam_library),
             "--import-nam-model", "4", wine_path(nam_source), "Local A2 fixture",
             "--nam-origin", provenance["origin"],
             "--nam-license", provenance["license"],
             "--nam-attribution", provenance["attribution"]],
            0,
            ("Imported NAM model:", "slot=4", "sha256=", "bytes="),
            "stdout",
        ):
            return 1
        listed = subprocess.run(
            [wine, str(EXE), "--nam-library-user", wine_path(nam_library),
             "--list-nam-models"],
            cwd=ROOT,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )
        model_match = re.search(
            r"^slot=4 path=(\S+) sha256=([0-9a-f]{64}) bytes=(\d+) "
            r"label=Local A2 fixture calibration=Partial "
            r"input_dbu=14\.76 output_dbu=missing(?: |$)",
            listed.stdout,
            flags=re.MULTILINE,
        )
        if listed.returncode != 0 or model_match is None:
            print("Windows preset-host could not list the exact imported NAM model", file=sys.stderr)
            print(listed.stdout, end="")
            print(listed.stderr, end="", file=sys.stderr)
            return 1
        for field, value in provenance.items():
            if f"{field}={value}" not in listed.stdout:
                print(f"Windows NAM model listing omitted {field}", file=sys.stderr)
                print(listed.stdout, end="")
                return 1
        sidecar = json.loads(
            (nam_library / "slot-3" / model_match.group(2) / "metadata.json")
            .read_text(encoding="utf-8")
        )
        if sidecar.get("provenance") != provenance:
            print("Windows NAM library sidecar lost entered provenance", file=sys.stderr)
            return 1

        sidecar_path = nam_library / "slot-3" / model_match.group(2) / "metadata.json"
        sidecar["provenance"]["license"] = ""
        sidecar_path.write_text(json.dumps(sidecar), encoding="utf-8")
        replacement = {
            "origin": "changed origin must not replace the declaration",
            "license": "MIT (user-declared backfill)",
            "attribution": "changed attribution must not replace the declaration",
        }
        if not run_case(
            wine,
            environment,
            ["--nam-library-user", wine_path(nam_library),
             "--import-nam-model", "4", wine_path(nam_source), "Replacement label",
             "--nam-origin", replacement["origin"],
             "--nam-license", replacement["license"],
             "--nam-attribution", replacement["attribution"]],
            0,
            ("Reused NAM model:", f"sha256={model_match.group(2)}"),
            "stdout",
        ):
            return 1
        expected_provenance = {
            "origin": provenance["origin"],
            "license": replacement["license"],
            "attribution": provenance["attribution"],
        }
        listed_after_backfill = subprocess.run(
            [wine, str(EXE), "--nam-library-user", wine_path(nam_library),
             "--list-nam-models"],
            cwd=ROOT,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )
        if listed_after_backfill.returncode != 0 or any(
            f"{field}={value}" not in listed_after_backfill.stdout
            for field, value in expected_provenance.items()
        ):
            print("Windows NAM listing did not show the safe provenance backfill", file=sys.stderr)
            print(listed_after_backfill.stdout, end="")
            print(listed_after_backfill.stderr, end="", file=sys.stderr)
            return 1
        sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
        library_model = nam_library / "slot-3" / model_match.group(2) / "model.nam"
        if (
            sidecar.get("provenance") != expected_provenance
            or sidecar.get("label") != "Local A2 fixture"
            or library_model.read_bytes() != nam_source.read_bytes()
        ):
            print("Windows provenance backfill changed existing metadata or model bytes", file=sys.stderr)
            return 1

        original_model_bytes = library_model.read_bytes()
        original_sidecar_bytes = sidecar_path.read_bytes()
        metadata_arguments = [
            "--nam-library-user", wine_path(nam_library),
            "--nam-origin", "Edited user declaration",
            "--nam-license", "CC0-1.0 (user declared)",
            "--nam-attribution", "",
        ]
        if not run_case(
            wine,
            environment,
            [*metadata_arguments,
             "--update-nam-model-metadata", "0", model_match.group(2),
             "Must not update"],
            2,
            ("SLOT must be from 1 through 9",),
            "stderr",
        ):
            return 1
        if not run_case(
            wine,
            environment,
            [*metadata_arguments,
             "--update-nam-model-metadata", "4", "A" * 64,
             "Must not update"],
            2,
            ("64-character lowercase hexadecimal SHA256",),
            "stderr",
        ):
            return 1
        if not run_case(
            wine,
            environment,
            ["--nam-origin", "Edited user declaration",
             "--nam-license", "CC0-1.0 (user declared)",
             "--nam-attribution", "",
             "--update-nam-model-metadata", "4", model_match.group(2),
             "Must not update"],
            2,
            ("requires --nam-library-user DIR",),
            "stderr",
        ):
            return 1
        if not run_case(
            wine,
            environment,
            [*metadata_arguments,
             "--update-nam-model-metadata", "4", "0" * 64,
             "Must not update"],
            1,
            ("Could not update NAM model metadata:",),
            "stderr",
        ):
            return 1
        if sidecar_path.read_bytes() != original_sidecar_bytes or library_model.read_bytes() != original_model_bytes:
            print("A failed exact-hash metadata update changed the NAM model or sidecar", file=sys.stderr)
            return 1
        if not run_case(
            wine,
            environment,
            ["--nam-library-user", wine_path(nam_library),
             "--nam-origin", "Edited user declaration",
             "--nam-license", "CC0-1.0 (user declared)",
             "--update-nam-model-metadata", "4", model_match.group(2),
             "Missing attribution"],
            2,
            ("requires --nam-origin, --nam-license, and --nam-attribution",),
            "stderr",
        ):
            return 1
        if not run_case(
            wine,
            environment,
            ["--preset", wine_path(Path(prefix) / "must-not-open.json"),
             *metadata_arguments,
             "--update-nam-model-metadata", "4", model_match.group(2),
             "Must not update"],
            2,
            ("offline standalone operation",),
            "stderr",
        ):
            return 1

        expected_provenance = {
            "origin": "Edited user declaration",
            "license": "CC0-1.0 (user declared)",
            "attribution": "",
        }
        updated_label = "Updated local A2 label"
        if not run_case(
            wine,
            environment,
            [*metadata_arguments,
             "--update-nam-model-metadata", "4", model_match.group(2),
             updated_label],
            0,
            ("Updated NAM model metadata:", f"sha256={model_match.group(2)}",
             f"label={updated_label}", "input_dbu=14.76 output_dbu=missing",
             "origin=Edited user declaration", "license=CC0-1.0 (user declared)",
             "attribution=missing"),
            "stdout",
        ):
            return 1
        listed_after_metadata_update = subprocess.run(
            [wine, str(EXE), "--nam-library-user", wine_path(nam_library),
             "--list-nam-models"],
            cwd=ROOT,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )
        expected_updated_line = (
            f"sha256={model_match.group(2)} bytes={model_match.group(3)} "
            f"label={updated_label} calibration=Partial input_dbu=14.76 "
            "output_dbu=missing origin=Edited user declaration "
            "license=CC0-1.0 (user declared) attribution=missing"
        )
        if (
            listed_after_metadata_update.returncode != 0
            or expected_updated_line not in listed_after_metadata_update.stdout
            or sidecar_path.read_bytes() == original_sidecar_bytes
            or library_model.read_bytes() != original_model_bytes
            or hashlib.sha256(library_model.read_bytes()).hexdigest() != model_match.group(2)
        ):
            print("Windows NAM metadata update did not preserve model bytes/hash and calibration metadata", file=sys.stderr)
            print(listed_after_metadata_update.stdout, end="")
            print(listed_after_metadata_update.stderr, end="", file=sys.stderr)
            return 1
        sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
        if sidecar.get("label") != updated_label or sidecar.get("provenance") != expected_provenance:
            print("Windows NAM metadata update did not persist its exact sidecar fields", file=sys.stderr)
            return 1

        nam_preset = Path(prefix) / "source-nam-preset.json"
        assigned_preset = Path(prefix) / "assigned-nam-preset.json"
        write_nam_preset(nam_preset)
        source_bytes_before = nam_preset.read_bytes()
        relative_model_path, expected_hash, expected_length = model_match.groups()
        if not run_case(
            wine,
            environment,
            ["--preset", wine_path(nam_preset),
             "--save-as", wine_path(assigned_preset),
             "--nam-library-user", wine_path(nam_library),
             "--nam-model-assign", "4", relative_model_path, "stage.nam"],
            0,
            ("Assigned NAM model", f"sha256={expected_hash}", "stage=stage.nam"),
            "stdout",
        ):
            return 1
        assigned = json.loads(assigned_preset.read_text(encoding="utf-8"))
        matching_assets = [
            asset for asset in assigned["assets"]
            if asset.get("kind") == "nam_model" and
            asset.get("sha256") == expected_hash
        ]
        if len(matching_assets) != 1:
            print("Saved NAM preset did not contain exactly one model with the listed hash", file=sys.stderr)
            return 1
        selected_model = matching_assets[0]
        expected_assigned_provenance = {
            key: value if value else "Unknown"
            for key, value in expected_provenance.items()
        }
        if selected_model.get("provenance") != expected_assigned_provenance:
            print("Windows assigned NAM asset lost library provenance", file=sys.stderr)
            return 1
        model_bytes = (assigned_preset.parent / selected_model["path"]).read_bytes()
        selected_stage = next(stage for stage in assigned["stages"] if stage["id"] == "stage.nam")
        selected_model_parameter = next(
            parameter for parameter in selected_stage["parameters"]
            if parameter["id"] == "model"
        )
        if (
            len(model_bytes) != int(expected_length)
            or hashlib.sha256(model_bytes).hexdigest() != expected_hash
            or model_bytes != nam_source.read_bytes()
            or selected_model_parameter["value"] != selected_model["id"]
            or nam_preset.read_bytes() != source_bytes_before
        ):
            print("NAM assignment changed the wrong preset or failed exact-byte/hash verification", file=sys.stderr)
            return 1

        failed_output = Path(prefix) / "failed-nam-assignment.json"
        if not run_case(
            wine,
            environment,
            ["--preset", wine_path(nam_preset),
             "--save-as", wine_path(failed_output),
             "--nam-library-user", wine_path(nam_library),
             "--nam-model-assign", "4", "slot-4/missing.nam", "stage.nam"],
            1,
            ("Could not select NAM library model",),
            "stderr",
        ):
            return 1
        if nam_preset.read_bytes() != source_bytes_before or failed_output.exists():
            print("Failed NAM selection changed the source preset or wrote an output", file=sys.stderr)
            return 1

        failed_stage_output = Path(prefix) / "failed-nam-stage-assignment.json"
        if not run_case(
            wine,
            environment,
            ["--preset", wine_path(nam_preset),
             "--save-as", wine_path(failed_stage_output),
             "--nam-library-user", wine_path(nam_library),
             "--nam-model-assign", "4", relative_model_path, "missing.stage"],
            1,
            ("Could not select NAM model for stage 'missing.stage'",),
            "stderr",
        ):
            return 1
        if nam_preset.read_bytes() != source_bytes_before or failed_stage_output.exists():
            print("Failed NAM stage assignment changed the source preset or wrote an output", file=sys.stderr)
            return 1
        wine_profile = "Z:" + str(Path(prefix) / "calibration.json").replace("/", "\\")
        if not run_case(
            wine, environment,
            ["--preset", wine_source_preset,
             "--input-calibration-profile", wine_profile,
             "--calibration-reference-recording", "Z:\\tone.wav"],
            2,
            ("calibration reference recording and --calibration-reference-dbu must be supplied together",),
            "stderr",
        ):
            return 1
        if not run_case(
            wine, environment,
            ["--preset", wine_source_preset,
             "--input-calibration-profile", wine_profile,
             "--calibration-reference-recording", "Z:\\tone.wav",
             "--calibration-reference-dbu", "not-a-number"],
            2,
            ("--calibration-reference-dbu requires a finite number",),
            "stderr",
        ):
            return 1

    print(
        "Windows preset-host CLI smoke test passed (self-contained runtime, "
        "help, invalid options, required arguments, bounded global gain/gate options, "
        "portable preset-share round trip, calibration option validation, "
        "missing-file paths, loaded-preset Save As protection, NAM import/list, "
        "transactional NAM pack import/list, "
        "exact-hash assignment, offline graph edits, and failure rollback)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
