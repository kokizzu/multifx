#!/usr/bin/env python3
"""Exercise typed Linux/JACK preset parameter edits without opening JACK."""

from __future__ import annotations

import argparse
import json
import struct
import subprocess
import tempfile
import wave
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


def make_mbc_stage() -> dict[str, object]:
    parameters: list[dict[str, object]] = [
        {"id": "low_mid_crossover_hz", "type": "number", "value": 220},
        {"id": "mid_high_crossover_hz", "type": "number", "value": 2800},
        {"id": "crossover_slope", "type": "choice", "value": "12db-per-octave"},
        {"id": "auto_attack_release", "type": "boolean", "value": False},
    ]
    for band in ("low", "mid", "high"):
        parameters.extend([
            {"id": f"{band}_threshold_db", "type": "number", "value": -24},
            {"id": f"{band}_ratio", "type": "number", "value": 4},
            {"id": f"{band}_knee_db", "type": "number", "value": 6},
            {"id": f"{band}_attack_ms", "type": "number", "value": 5},
            {"id": f"{band}_release_ms", "type": "number", "value": 120},
            {"id": f"{band}_level_db", "type": "number", "value": 0},
            {"id": f"{band}_detector", "type": "choice", "value": "peak"},
            {"id": f"{band}_muted", "type": "boolean", "value": False},
        ])
    parameters.extend([
        {"id": "output_level_db", "type": "number", "value": 0},
        {"id": "balance_percent", "type": "number", "value": 0},
        {"id": "bypass_mode", "type": "choice", "value": "thru"},
        {"id": "cross_band_link", "type": "number", "value": 0},
        {"id": "low_band_audio_high_pass", "type": "boolean", "value": False},
        {"id": "peak_maximize", "type": "boolean", "value": False},
        {"id": "mix", "type": "number", "value": 1},
        {"id": "low_harmonic_mode", "type": "choice", "value": "clean"},
        {"id": "mid_harmonic_mode", "type": "choice", "value": "clean"},
        {"id": "high_harmonic_mode", "type": "choice", "value": "clean"},
    ])
    return {
        "id": "stage.mbc", "effect_id": "multiband-compressor",
        "effect_version": 2, "enabled": True, "parameters": parameters,
    }


def make_three_band_drive_v1_stage() -> dict[str, object]:
    parameters: list[dict[str, object]] = [
        {"id": "low_mid_crossover_hz", "type": "number", "value": 220},
        {"id": "mid_high_crossover_hz", "type": "number", "value": 2800},
        {"id": "mid_drive", "type": "number", "value": 1.25},
        {"id": "high_drive", "type": "number", "value": 2.5},
        {"id": "low_level_db", "type": "number", "value": -6},
        {"id": "mid_level_db", "type": "number", "value": 3},
        {"id": "high_level_db", "type": "number", "value": -2},
    ]
    for parameter in (
        "low_mute", "mid_mute", "high_mute", "low_solo", "mid_solo",
        "high_solo", "oversampling_4x",
    ):
        parameters.append({"id": parameter, "type": "boolean", "value": False})
    parameters.extend([
        {"id": "mid_character", "type": "choice", "value": "soft"},
        {"id": "high_character", "type": "choice", "value": "soft"},
    ])
    for frequency in (80, 180, 400, 800, 1600, 3000, 5000):
        parameters.append({
            "id": f"post_eq_{frequency}_hz_db", "type": "number", "value": 0,
        })
    return {
        "id": "stage.drive", "effect_id": "three-band-drive",
        "effect_version": 1, "enabled": True, "parameters": parameters,
    }


def write_mono_pcm16_wav(
    path: Path, sample_rate: int, samples: list[float]
) -> None:
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes(b"".join(
            struct.pack("<h", round(max(-1.0, min(1.0, sample)) * 32767.0))
            for sample in samples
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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", type=Path, required=True)
    options = parser.parse_args()
    host = options.host.resolve(strict=True)

    with tempfile.TemporaryDirectory(prefix="multifx-linux-stage-edit-") as temporary:
        root = Path(temporary)
        help_result = run_host(host, "--help")
        require(help_result.returncode == 0 and
                "--create-scene SCENE-ID NAME" in help_result.stdout and
                "--move-stage STAGE-ID POSITION" in help_result.stdout and
                "--set-stage-cabinet-fir STAGE-ID WAV on|off" in help_result.stdout and
                "in command order" in help_result.stdout and
                "--insert-stage SOURCE-PRESET STAGE-ID NEW-STAGE-ID POSITION" in
                help_result.stdout and "bypassed" in help_result.stdout,
                "stage move/insertion usage is missing or unclear")
        source = root / "input.preset.json"
        document = json.loads(BASE_FIXTURE.read_text(encoding="utf-8"))
        document["schema_version"] = 11
        document["stages"].append(make_mbc_stage())
        document["output_dsp"] = {
            "modulation": {
                "enabled": False, "type": "chorus",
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
        }
        document["scenes"].append({
            "id": "scene.mbc", "name": "MBC scene", "overrides": [
                {"stage_id": "stage.mbc", "parameters": [
                    {"id": "low_muted", "type": "boolean", "value": True},
                ]},
            ],
        })
        source_bytes = (json.dumps(document, indent=2) + "\n").encode("utf-8")
        source.write_bytes(source_bytes)

        fir_document = json.loads(json.dumps(document))
        fir_document["stages"] = [make_three_band_drive_v1_stage()]
        fir_document["assets"] = []
        fir_document["controllers"] = []
        fir_document["scenes"] = []
        fir_source = root / "fir-source-v1.preset.json"
        fir_source_bytes = (json.dumps(fir_document, indent=2) + "\n").encode("utf-8")
        fir_source.write_bytes(fir_source_bytes)
        valid_fir = root / "linear-phase-48k.wav"
        write_mono_pcm16_wav(valid_fir, 48000, [0.0625, 0.25, 0.5, 0.25, 0.0625])
        fir_destination = root / "fir-imported-on.preset.json"
        fir_import = run_host(
            host, "--preset", str(fir_source),
            "--set-stage-cabinet-fir", "stage.drive", str(valid_fir), "on",
            "--save-as", str(fir_destination),
        )
        require(fir_import.returncode == 0 and fir_destination.is_file(),
                "custom FIR authoring Save As failed: " + fir_import.stderr.strip())
        require(fir_source.read_bytes() == fir_source_bytes,
                "custom FIR authoring changed its source preset")
        fir_output = json.loads(fir_destination.read_text(encoding="utf-8"))
        fir_stage = fir_output["stages"][0]
        fir_parameters = {item["id"]: item for item in fir_stage["parameters"]}
        require(fir_stage["effect_version"] == 2 and
                fir_stage["cabinet_fir_sample_rate_hz"] == 48000 and
                fir_stage["cabinet_fir_coefficients"] ==
                    [0.0625, 0.25, 0.5, 0.25, 0.0625] and
                fir_parameters["custom_cabinet_ir_enabled"]["value"] is True,
                "custom FIR coefficients, exact rate, v2 upgrade, or enable state were not saved")

        fir_off_destination = root / "fir-imported-off.preset.json"
        fir_off = run_host(
            host, "--preset", str(fir_source),
            "--set-stage-cabinet-fir", "stage.drive", str(valid_fir), "off",
            "--save-as", str(fir_off_destination),
        )
        require(fir_off.returncode == 0 and fir_off_destination.is_file(),
                "custom FIR off-default Save As failed: " + fir_off.stderr.strip())
        off_parameters = {
            item["id"]: item
            for item in json.loads(fir_off_destination.read_text(encoding="utf-8"))
                ["stages"][0]["parameters"]
        }
        require(off_parameters["custom_cabinet_ir_enabled"]["value"] is False,
                "custom FIR import must preserve an explicitly off state")

        missing_fir_save_as = run_host(
            host, "--preset", str(fir_source),
            "--set-stage-cabinet-fir", "stage.drive", str(valid_fir), "on",
        )
        require(missing_fir_save_as.returncode == 2 and
                fir_source.read_bytes() == fir_source_bytes,
                "custom FIR authoring without Save As was not rejected safely")
        wrong_rate_wav = root / "linear-phase-44k.wav"
        stereo_fir_wav = root / "stereo-fir.wav"
        write_mono_pcm16_wav(wrong_rate_wav, 44100,
                             [0.0625, 0.25, 0.5, 0.25, 0.0625])
        write_stereo_pcm16_wav(stereo_fir_wav, 48000,
                               [0.0625, 0.25, 0.5, 0.25, 0.0625])
        oversized_fir_wav = root / "oversized-513-tap.wav"
        write_mono_pcm16_wav(oversized_fir_wav, 48000, [0.25] * 513)
        for label, wav_path in (("wrong rate", wrong_rate_wav),
                                ("stereo WAV", stereo_fir_wav),
                                ("oversized FIR", oversized_fir_wav)):
            rejected_destination = root / f"rejected-{label.replace(' ', '-')}.preset.json"
            rejected = run_host(
                host, "--preset", str(fir_source),
                "--set-stage-cabinet-fir", "stage.drive", str(wav_path), "on",
                "--save-as", str(rejected_destination),
            )
            require(rejected.returncode != 0 and not rejected_destination.exists() and
                    fir_source.read_bytes() == fir_source_bytes,
                    f"invalid custom FIR {label} was saved or changed its source")
        non_drive_destination = root / "non-drive-fir-target.preset.json"
        non_drive = run_host(
            host, "--preset", str(fir_source),
            "--set-stage-cabinet-fir", "missing.stage", str(valid_fir), "on",
            "--save-as", str(non_drive_destination),
        )
        require(non_drive.returncode != 0 and not non_drive_destination.exists() and
                fir_source.read_bytes() == fir_source_bytes,
                "custom FIR authoring accepted an unsupported stage or changed its source")

        maximum_fir_wav = root / "maximum-512-tap.wav"
        write_mono_pcm16_wav(maximum_fir_wav, 48000, [0.5] + [0.0] * 511)
        maximum_fir_destination = root / "maximum-512-tap.preset.json"
        maximum_fir = run_host(
            host, "--preset", str(fir_source),
            "--set-stage-cabinet-fir", "stage.drive", str(maximum_fir_wav), "off",
            "--save-as", str(maximum_fir_destination),
        )
        require(maximum_fir.returncode == 0 and maximum_fir_destination.is_file(),
                "the maximum 512-tap FIR could not be saved: " +
                maximum_fir.stderr.strip())
        maximum_fir_stage = json.loads(
            maximum_fir_destination.read_text(encoding="utf-8"))["stages"][0]
        require(len(maximum_fir_stage["cabinet_fir_coefficients"]) == 512,
                "the maximum 512-tap FIR was not accepted and saved")

        mixed_destination = root / "mixed-fir-parameter-edit.preset.json"
        mixed = run_host(
            host, "--preset", str(fir_source),
            "--set-stage-cabinet-fir", "stage.drive", str(valid_fir), "on",
            "--set-stage-parameter", "stage.drive", "mid_drive", "2.0",
            "--save-as", str(mixed_destination),
        )
        require(mixed.returncode == 2 and not mixed_destination.exists() and
                fir_source.read_bytes() == fir_source_bytes,
                "a custom FIR edit was combined with another graph edit")

        scene_destination = root / "scenes-created.preset.json"
        created_scenes = run_host(
            host, "--preset", str(source),
            "--create-scene", "scene.clean", "Clean channel",
            "--create-scene", "scene.lead", "Lead channel",
            "--save-as", str(scene_destination),
        )
        require(created_scenes.returncode == 0,
                "scene creation Save As failed: " + created_scenes.stderr.strip())
        require(source.read_bytes() == source_bytes and scene_destination.is_file(),
                "scene creation changed the source or missed its Save As output")
        scene_output = json.loads(scene_destination.read_text(encoding="utf-8"))
        scene_by_id = {scene["id"]: scene for scene in scene_output["scenes"]}
        require(scene_by_id["scene.clean"]["name"] == "Clean channel" and
                scene_by_id["scene.clean"]["overrides"] == [] and
                scene_by_id["scene.lead"]["overrides"] == [] and
                scene_by_id["scene.lift"] == document["scenes"][0] and
                scene_by_id["scene.mbc"] == document["scenes"][1],
                "created scenes were not empty or existing scenes changed")

        scene_edit_destination = root / "scene-reopened-edit.preset.json"
        edited_scene = run_host(
            host, "--preset", str(scene_destination),
            "--set-scene-parameter", "scene.clean", "boost-main", "gain_db", "7.5",
            "--save-as", str(scene_edit_destination),
        )
        require(edited_scene.returncode == 0 and scene_edit_destination.is_file(),
                "created scene could not be reopened and edited: " +
                edited_scene.stderr.strip())
        edited_scene_output = json.loads(
            scene_edit_destination.read_text(encoding="utf-8"))
        clean_override = next(
            item for item in edited_scene_output["scenes"]
            if item["id"] == "scene.clean"
        )["overrides"]
        require(clean_override == [{
            "stage_id": "boost-main",
            "parameters": [{"id": "gain_db", "type": "number", "value": 7.5}],
        }], "saved scene parameter edit did not persist on the reopened scene")

        missing_scene_save_as = run_host(
            host, "--preset", str(source), "--create-scene",
            "scene.no-save", "No save",
        )
        require(missing_scene_save_as.returncode == 2 and
                "--create-scene requires an explicit --save-as destination" in
                missing_scene_save_as.stderr and source.read_bytes() == source_bytes,
                "scene creation without explicit Save As was not rejected safely")
        duplicate_scene_destination = root / "duplicate-scene.preset.json"
        duplicate_scene = run_host(
            host, "--preset", str(source), "--create-scene",
            "scene.lift", "Duplicate ID", "--save-as",
            str(duplicate_scene_destination),
        )
        require(duplicate_scene.returncode == 2 and
                not duplicate_scene_destination.exists() and
                source.read_bytes() == source_bytes,
                "duplicate scene ID was not rejected transactionally")

        destination = root / "edited.preset.json"
        edited = run_host(
            host, "--preset", str(source),
            "--set-stage-parameter", "boost-main", "gain_db", "6.5",
            "--set-scene-parameter", "scene.lift", "boost-main", "gain_db", "12",
            "--set-stage-parameter", "stage.mbc", "crossover_slope",
            "24db-per-octave",
            "--set-scene-parameter", "scene.mbc", "stage.mbc", "low_muted", "true",
            "--save-as", str(destination),
        )
        require(edited.returncode == 0,
                "typed parameter Save As failed: " + edited.stderr.strip())
        require(source.read_bytes() == source_bytes,
                "parameter Save As changed the source preset")
        require(destination.is_file(), "parameter Save As did not create its destination")
        output = json.loads(destination.read_text(encoding="utf-8"))
        stages = {stage["id"]: stage for stage in output["stages"]}
        boost_parameters = {item["id"]: item for item in stages["boost-main"]["parameters"]}
        mbc_parameters = {item["id"]: item for item in stages["stage.mbc"]["parameters"]}
        lift_overrides = output["scenes"][0]["overrides"]
        lift = next(item for item in lift_overrides if item["stage_id"] == "boost-main")
        lift_parameters = {item["id"]: item for item in lift["parameters"]}
        mbc_scene = output["scenes"][1]["overrides"]
        mbc = next(item for item in mbc_scene if item["stage_id"] == "stage.mbc")
        mbc_scene_parameters = {item["id"]: item for item in mbc["parameters"]}
        require(boost_parameters["gain_db"]["value"] == 6.5 and
                lift_parameters["gain_db"]["value"] == 12 and
                mbc_parameters["crossover_slope"]["value"] == "24db-per-octave" and
                mbc_scene_parameters["low_muted"]["value"] is True,
                "base/scene numeric, choice, or boolean edits were not preserved")

        missing_save_as = run_host(
            host, "--preset", str(source), "--set-stage-parameter",
            "boost-main", "gain_db", "6",
        )
        require(missing_save_as.returncode == 2 and source.read_bytes() == source_bytes,
                "parameter edit without explicit Save As was not rejected safely")

        occupied = root / "occupied.preset.json"
        occupied_bytes = b"preserve this existing user file\n"
        occupied.write_bytes(occupied_bytes)
        conflict = run_host(
            host, "--preset", str(source), "--set-stage-parameter",
            "boost-main", "gain_db", "6", "--save-as", str(occupied),
        )
        require(conflict.returncode == 2 and occupied.read_bytes() == occupied_bytes,
                "parameter Save As overwrote an existing destination")

        invalid = run_host(
            host, "--preset", str(source), "--set-scene-parameter",
            "missing-scene", "boost-main", "gain_db", "6",
            "--save-as", str(root / "invalid.preset.json"),
        )
        require(invalid.returncode == 2 and
                not (root / "invalid.preset.json").exists() and
                source.read_bytes() == source_bytes,
                "unknown scene created or changed a preset")

        invalid_choice_path = root / "invalid-choice.preset.json"
        invalid_choice = run_host(
            host, "--preset", str(source), "--set-stage-parameter",
            "stage.mbc", "crossover_slope", "unsupported-slope",
            "--save-as", str(invalid_choice_path),
        )
        require(invalid_choice.returncode == 2 and
                not invalid_choice_path.exists() and source.read_bytes() == source_bytes,
                "runtime-invalid choice created or changed a preset")

        invalid_number_path = root / "invalid-number.preset.json"
        invalid_number = run_host(
            host, "--preset", str(source), "--set-stage-parameter",
            "boost-main", "gain_db", "999", "--save-as", str(invalid_number_path),
        )
        require(invalid_number.returncode == 2 and
                not invalid_number_path.exists() and source.read_bytes() == source_bytes,
                "runtime-invalid numeric parameter created or changed a preset")

        removal_document = json.loads(json.dumps(document))
        removal_document["controllers"] = [
            {
                "id": "controller.mbc", "source_id": "expression.1",
                "target_stage_id": "stage.mbc",
                "target_parameter_id": "output_level_db",
                "minimum": -12, "maximum": 12, "curve": "linear",
                "inverted": False,
            },
            {
                "id": "controller.boost", "source_id": "expression.2",
                "target_stage_id": "boost-main",
                "target_parameter_id": "gain_db",
                "minimum": 0, "maximum": 12, "curve": "linear",
                "inverted": False,
            },
        ]
        removal_source = root / "input-removal.preset.json"
        removal_source_bytes = (
            json.dumps(removal_document, indent=2) + "\n"
        ).encode("utf-8")
        removal_source.write_bytes(removal_source_bytes)

        removed_path = root / "removed-stage.preset.json"
        removed = run_host(
            host, "--preset", str(removal_source),
            "--remove-stage", "stage.mbc",
            "--save-as", str(removed_path),
        )
        require(removed.returncode == 0,
                "stage removal Save As failed: " + removed.stderr.strip())
        require(removal_source.read_bytes() == removal_source_bytes,
                "stage removal Save As changed the source preset")
        require(removed_path.is_file(),
                "stage removal Save As did not create its destination")
        removed_document = json.loads(removed_path.read_text(encoding="utf-8"))
        removed_stages = [stage["id"] for stage in removed_document["stages"]]
        removed_scenes = {
            scene["id"]: scene["overrides"]
            for scene in removed_document["scenes"]
        }
        require(removed_stages == ["boost-main"] and
                [controller["id"] for controller in removed_document["controllers"]]
                == ["controller.boost"] and
                removed_scenes["scene.mbc"] == [] and
                removed_scenes["scene.lift"][0]["stage_id"] == "boost-main",
                "stage removal did not clear only its scene/controller references")

        missing_remove_save_as = run_host(
            host, "--preset", str(removal_source),
            "--remove-stage", "stage.mbc",
        )
        require(missing_remove_save_as.returncode == 2 and
                removal_source.read_bytes() == removal_source_bytes,
                "stage removal without explicit Save As was not rejected safely")

        invalid_remove_path = root / "invalid-remove.preset.json"
        invalid_remove = run_host(
            host, "--preset", str(removal_source),
            "--remove-stage", "missing.stage",
            "--save-as", str(invalid_remove_path),
        )
        require(invalid_remove.returncode == 2 and
                not invalid_remove_path.exists() and
                removal_source.read_bytes() == removal_source_bytes,
                "unknown stage created or changed a preset")

        remove_occupied_path = root / "remove-occupied.preset.json"
        remove_occupied_bytes = b"preserve this existing user file\n"
        remove_occupied_path.write_bytes(remove_occupied_bytes)
        remove_conflict = run_host(
            host, "--preset", str(removal_source),
            "--remove-stage", "stage.mbc",
            "--save-as", str(remove_occupied_path),
        )
        require(remove_conflict.returncode == 2 and
                remove_occupied_path.read_bytes() == remove_occupied_bytes and
                removal_source.read_bytes() == removal_source_bytes,
                "stage removal overwrote an existing destination")

        reordered_path = root / "reordered-stage.preset.json"
        reordered = run_host(
            host, "--preset", str(removal_source),
            "--move-stage", "stage.mbc", "0",
            "--save-as", str(reordered_path),
        )
        require(reordered.returncode == 0,
                "stage move Save As failed: " + reordered.stderr.strip())
        require(removal_source.read_bytes() == removal_source_bytes and
                reordered_path.is_file(),
                "stage move changed its input or failed to create Save As")
        reordered_document = json.loads(reordered_path.read_text(encoding="utf-8"))
        require([stage["id"] for stage in reordered_document["stages"]] ==
                ["stage.mbc", "boost-main"] and
                reordered_document["controllers"] == removal_document["controllers"] and
                reordered_document["scenes"] == removal_document["scenes"],
                "stage move changed preset order or stable scene/controller references")
        reloaded_reorder = run_host(
            host, "--preset", str(reordered_path), "--list-scenes",
        )
        require(reloaded_reorder.returncode == 0 and "scene.mbc" in
                reloaded_reorder.stdout,
                "the reordered Save As preset did not reopen with its scenes")

        multi_reordered_path = root / "multi-reordered-stage.preset.json"
        multi_reordered = run_host(
            host, "--preset", str(removal_source),
            "--move-stage", "stage.mbc", "0",
            "--move-stage", "boost-main", "0",
            "--save-as", str(multi_reordered_path),
        )
        require(multi_reordered.returncode == 0,
                "sequential stage moves failed: " + multi_reordered.stderr.strip())
        multi_reordered_document = json.loads(
            multi_reordered_path.read_text(encoding="utf-8"))
        require([stage["id"] for stage in multi_reordered_document["stages"]] ==
                ["boost-main", "stage.mbc"],
                "sequential zero-based stage positions were not applied in command order")

        missing_move_save_as = run_host(
            host, "--preset", str(removal_source),
            "--move-stage", "stage.mbc", "0",
        )
        require(missing_move_save_as.returncode == 2 and
                removal_source.read_bytes() == removal_source_bytes,
                "stage move without explicit Save As was not rejected safely")

        for label, stage_id, position in (
            ("unknown stage", "missing.stage", "0"),
            ("position at the stage count", "stage.mbc", "2"),
            ("negative position", "stage.mbc", "-1"),
            ("non-numeric position", "stage.mbc", "first"),
        ):
            invalid_move_path = root / f"invalid-move-{label.replace(' ', '-')}.preset.json"
            invalid_move = run_host(
                host, "--preset", str(removal_source),
                "--move-stage", stage_id, position,
                "--save-as", str(invalid_move_path),
            )
            require(invalid_move.returncode == 2 and
                    not invalid_move_path.exists() and
                    removal_source.read_bytes() == removal_source_bytes,
                    f"{label} created or changed a preset")

        duplicate_move = run_host(
            host, "--preset", str(removal_source),
            "--move-stage", "stage.mbc", "0",
            "--move-stage", "stage.mbc", "1",
            "--save-as", str(root / "duplicate-move.preset.json"),
        )
        require(duplicate_move.returncode == 2 and
                not (root / "duplicate-move.preset.json").exists() and
                removal_source.read_bytes() == removal_source_bytes,
                "repeated stage movement was not rejected safely")

        move_occupied_path = root / "move-occupied.preset.json"
        move_occupied_bytes = b"preserve this existing user file\n"
        move_occupied_path.write_bytes(move_occupied_bytes)
        move_conflict = run_host(
            host, "--preset", str(removal_source),
            "--move-stage", "stage.mbc", "0",
            "--save-as", str(move_occupied_path),
        )
        require(move_conflict.returncode == 2 and
                move_occupied_path.read_bytes() == move_occupied_bytes and
                removal_source.read_bytes() == removal_source_bytes,
                "stage move overwrote an existing destination")

        donor_document = json.loads(json.dumps(document))
        donor_stage = make_mbc_stage()
        donor_stage["id"] = "donor.mbc"
        donor_document["stages"] = [donor_stage]
        donor_document["assets"] = []
        donor_document["controllers"] = [{
            "id": "controller.donor", "source_id": "expression.3",
            "target_stage_id": "donor.mbc", "target_parameter_id": "output_level_db",
            "minimum": -12, "maximum": 12, "curve": "linear", "inverted": False,
        }]
        donor_document["scenes"] = [{
            "id": "scene.donor", "name": "Donor scene", "overrides": [{
                "stage_id": "donor.mbc", "parameters": [
                    {"id": "low_muted", "type": "boolean", "value": True},
                ],
            }],
        }]
        donor_path = root / "donor.preset.json"
        donor_bytes = (json.dumps(donor_document, indent=2) + "\n").encode("utf-8")
        donor_path.write_bytes(donor_bytes)

        inserted_path = root / "inserted-stage.preset.json"
        inserted = run_host(
            host, "--preset", str(removal_source),
            "--insert-stage", str(donor_path), "donor.mbc", "inserted.mbc", "1",
            "--save-as", str(inserted_path),
        )
        require(inserted.returncode == 0,
                "configured stage insertion Save As failed: " + inserted.stderr.strip())
        require(removal_source.read_bytes() == removal_source_bytes and
                donor_path.read_bytes() == donor_bytes and inserted_path.is_file(),
                "stage insertion modified a source preset or missed Save As")
        inserted_document = json.loads(inserted_path.read_text(encoding="utf-8"))
        inserted_stages = inserted_document["stages"]
        expected_inserted_stage = dict(donor_stage)
        expected_inserted_stage["id"] = "inserted.mbc"
        expected_inserted_stage["enabled"] = False
        require([stage["id"] for stage in inserted_stages] ==
                ["boost-main", "inserted.mbc", "stage.mbc"] and
                inserted_stages[1] == expected_inserted_stage and
                inserted_document["assets"] == removal_document["assets"] and
                inserted_document["scenes"] == removal_document["scenes"] and
                inserted_document["controllers"] == removal_document["controllers"],
                "stage insertion changed settings, did not default to bypass, or rewrote target references")
        reopened_inserted = run_host(
            host, "--preset", str(inserted_path), "--list-scenes",
        )
        require(reopened_inserted.returncode == 0 and "scene.mbc" in
                reopened_inserted.stdout,
                "the inserted Save As preset did not reopen with target scenes")

        repeated_insert_path = root / "repeated-insert-stage.preset.json"
        repeated_insert = run_host(
            host, "--preset", str(removal_source),
            "--insert-stage", str(donor_path), "donor.mbc", "inserted.first", "0",
            "--insert-stage", str(donor_path), "donor.mbc", "inserted.last", "3",
            "--save-as", str(repeated_insert_path),
        )
        require(repeated_insert.returncode == 0 and
                [stage["id"] for stage in json.loads(
                    repeated_insert_path.read_text(encoding="utf-8"))["stages"]] ==
                ["inserted.first", "boost-main", "stage.mbc", "inserted.last"] and
                removal_source.read_bytes() == removal_source_bytes and
                donor_path.read_bytes() == donor_bytes,
                "repeatable insertion or append-position ordering failed")

        missing_insert_save_as = run_host(
            host, "--preset", str(removal_source),
            "--insert-stage", str(donor_path), "donor.mbc", "inserted.mbc", "1",
        )
        require(missing_insert_save_as.returncode == 2 and
                removal_source.read_bytes() == removal_source_bytes,
                "stage insertion without explicit Save As was not rejected safely")

        for label, source_stage, new_stage, position in (
            ("unknown donor stage", "missing.stage", "new.stage", "1"),
            ("duplicate new ID", "donor.mbc", "boost-main", "1"),
            ("position beyond stage count", "donor.mbc", "new.stage", "3"),
            ("negative position", "donor.mbc", "new.stage", "-1"),
            ("non-numeric position", "donor.mbc", "new.stage", "first"),
        ):
            invalid_insert_path = root / f"invalid-insert-{label.replace(' ', '-')}.preset.json"
            invalid_insert = run_host(
                host, "--preset", str(removal_source),
                "--insert-stage", str(donor_path), source_stage, new_stage, position,
                "--save-as", str(invalid_insert_path),
            )
            require(invalid_insert.returncode == 2 and
                    not invalid_insert_path.exists() and
                    removal_source.read_bytes() == removal_source_bytes,
                    f"{label} created or changed a preset")

        insert_occupied_path = root / "insert-occupied.preset.json"
        insert_occupied_bytes = b"preserve this existing user file\n"
        insert_occupied_path.write_bytes(insert_occupied_bytes)
        insert_conflict = run_host(
            host, "--preset", str(removal_source),
            "--insert-stage", str(donor_path), "donor.mbc", "inserted.mbc", "1",
            "--save-as", str(insert_occupied_path),
        )
        require(insert_conflict.returncode == 2 and
                insert_occupied_path.read_bytes() == insert_occupied_bytes and
                removal_source.read_bytes() == removal_source_bytes,
                "stage insertion overwrote an existing destination")

        asset_donor_document = json.loads(json.dumps(document))
        asset_donor_document["stages"] = [{
            "id": "donor.nam", "effect_id": "nam-amp", "effect_version": 1,
            "enabled": False, "parameters": [
                {"id": "model", "type": "asset", "value": "asset.source"},
                {"id": "tone_tilt_gain_db", "type": "number", "value": 0},
            ],
        }]
        asset_donor_document["assets"] = [{
            "id": "asset.source", "kind": "nam_model", "path": "models/source.nam",
            "sha256": "0" * 64,
            "provenance": {
                "origin": "local regression fixture",
                "license": "fixture-only terms",
                "attribution": "test source",
            },
        }]
        asset_donor_document["controllers"] = []
        asset_donor_document["scenes"] = []
        asset_donor_path = root / "asset-donor.preset.json"
        asset_donor_path.write_text(
            json.dumps(asset_donor_document, indent=2) + "\n", encoding="utf-8")
        asset_insert_path = root / "asset-insert.preset.json"
        asset_insert = run_host(
            host, "--preset", str(removal_source),
            "--insert-stage", str(asset_donor_path), "donor.nam", "new.nam", "1",
            "--save-as", str(asset_insert_path),
        )
        require(asset_insert.returncode == 2 and not asset_insert_path.exists() and
                removal_source.read_bytes() == removal_source_bytes,
                "asset-backed stage insertion was accepted without copying its exact-hash asset")

    print("Linux JACK offline preset Save As tests, including custom FIR authoring, passed without JACK startup.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
