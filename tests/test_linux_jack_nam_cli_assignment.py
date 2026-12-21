#!/usr/bin/env python3
"""Exercise the Linux JACK host's NAM assignment CLI without a JACK server."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path


def run_host(host: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(host), *arguments],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def make_source_preset(path: Path, model_bytes: bytes, digest: str) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    source_model = path.parent / "models" / "source.nam"
    source_model.parent.mkdir(parents=True, exist_ok=True)
    source_model.write_bytes(model_bytes)
    preset = {
        "format": "multifx.preset",
        "schema_version": 10,
        "id": "preset.linux-nam-cli-assignment",
        "name": "Linux NAM CLI assignment test",
        "revision": 1,
        "routing": {
            "mode": "serial",
            "input_layout": "stereo",
            "output_layout": "stereo",
        },
        "tempo": {"bpm": 120, "sync": False},
        "quality": {"profile": "balanced", "oversampling": 1},
        "output_dsp": {
            "modulation": {
                "enabled": False,
                "type": "chorus",
                "voices": {
                    "chorus": {
                        "rate_hz": 1,
                        "depth_percent": 35,
                        "level_percent": 35,
                    },
                    "tremolo": {
                        "rate_hz": 4,
                        "depth_percent": 55,
                        "level_percent": 100,
                    },
                    "phaser": {
                        "rate_hz": 0.6,
                        "depth_percent": 55,
                        "level_percent": 65,
                    },
                    "flanger": {
                        "rate_hz": 0.25,
                        "depth_percent": 35,
                        "level_percent": 35,
                    },
                },
            },
            "delay": {
                "enabled": False,
                "time_ms": 320,
                "feedback_percent": 25,
                "mix_percent": 18,
            },
            "reverb": {
                "enabled": False,
                "mode": "room",
                "time_seconds": 1.5,
                "predelay_ms": 12,
                "color_percent": 40,
                "mix_percent": 15,
            },
            "spread": {
                "enabled": False,
                "offset_ms": 15,
                "wobble_percent": 25,
                "crossover_hz": 130,
                "mix_percent": 100,
                "wobble_enabled": True,
                "crossover_enabled": True,
                "diffuse_enabled": True,
            },
        },
        "stages": [
            {
                "id": "stage.nam",
                "effect_id": "nam-amp",
                "effect_version": 1,
                "enabled": True,
                "parameters": [
                    {"id": "model", "type": "asset", "value": "asset.source"},
                    {
                        "id": "input_compensation_db",
                        "type": "number",
                        "value": 0,
                    },
                    {"id": "tone_tilt_gain_db", "type": "number", "value": 0},
                ],
            }
        ],
        "assets": [
            {
                "id": "asset.source",
                "kind": "nam_model",
                "path": "models/source.nam",
                "sha256": digest,
                "provenance": {
                    "origin": "repository-local test fixture",
                    "license": "fixture terms remain external",
                    "attribution": "NeuralAmpModelerCore example_models/A2.nam",
                },
            }
        ],
        "controllers": [],
        "scenes": [],
    }
    encoded = (json.dumps(preset, indent=2) + "\n").encode("utf-8")
    path.write_bytes(encoded)
    return encoded


def prepare_input(root: Path, model_bytes: bytes, digest: str) -> tuple[Path, bytes]:
    input_path = root / "input.preset.json"
    expected_bytes = make_source_preset(input_path, model_bytes, digest)
    return input_path, expected_bytes


def make_second_model_fixture(root: Path, model_bytes: bytes) -> Path:
    marker = b'"year": 2026'
    require(marker in model_bytes, "local A2 fixture metadata marker is missing")
    path = root / "second-a2.nam"
    path.write_bytes(model_bytes.replace(marker, b'"year": 2025', 1))
    return path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    options = parser.parse_args()
    host = options.host.resolve(strict=True)
    model_path = options.model.resolve(strict=True)
    model_bytes = model_path.read_bytes()
    digest = hashlib.sha256(model_bytes).hexdigest()

    with tempfile.TemporaryDirectory(prefix="multifx-linux-nam-cli-") as temporary:
        root = Path(temporary)
        library = root / "model-library"
        missing_provenance_library = root / "missing-provenance-library"
        missing_provenance = run_host(
            host,
            "--nam-model-library-user",
            str(missing_provenance_library),
            "--nam-import",
            "1",
            str(model_path),
        )
        require(
            missing_provenance.returncode == 2
            and "NAM import requires --nam-origin, --nam-license, and --nam-attribution"
            in missing_provenance.stderr
            and not missing_provenance_library.exists(),
            "NAM import without complete provenance was not rejected before filesystem mutation",
        )

        provenance = {
            "origin": "https://example.invalid/local-a2.nam",
            "license": "CC0-1.0 (test fixture declaration)",
            "attribution": "Recorded by the CLI acceptance test",
        }
        imported = run_host(
            host,
            "--nam-model-library-user",
            str(library),
            "--nam-import",
            "1",
            str(model_path),
            "--nam-origin",
            provenance["origin"],
            "--nam-license",
            provenance["license"],
            "--nam-attribution",
            provenance["attribution"],
        )
        require(
            imported.returncode == 0,
            "NAM fixture import failed: " + imported.stderr.strip(),
        )
        require(
            f"sha256={digest}" in imported.stdout,
            "NAM import did not report the expected exact model hash",
        )
        library_model = library / "slot-0" / digest / "model.nam"
        require(library_model.is_file(), "imported model file is missing")
        require(
            library_model.read_bytes() == model_bytes
            and hashlib.sha256(library_model.read_bytes()).hexdigest() == digest,
            "imported model bytes or hash differ from the local A2 fixture",
        )
        listed = run_host(
            host,
            "--nam-model-library-user",
            str(library),
            "--list-nam-models",
        )
        require(
            listed.returncode == 0
            and all(
                f"{field}={value}" in listed.stdout
                for field, value in provenance.items()
            ),
            "Linux NAM model listing did not display the stored provenance",
        )
        sidecar = json.loads(
            (library_model.parent / "metadata.json").read_text(encoding="utf-8")
        )
        require(
            sidecar.get("provenance") == provenance,
            "library sidecar did not retain the entered origin, license, and attribution",
        )

        sidecar["provenance"]["license"] = ""
        sidecar_path = library_model.parent / "metadata.json"
        sidecar_path.write_text(json.dumps(sidecar), encoding="utf-8")
        replacement = {
            "origin": "changed origin must not replace the declaration",
            "license": "MIT (user-declared backfill)",
            "attribution": "changed attribution must not replace the declaration",
        }
        duplicate = run_host(
            host,
            "--nam-model-library-user",
            str(library),
            "--nam-import",
            "1",
            str(model_path),
            "--nam-origin",
            replacement["origin"],
            "--nam-license",
            replacement["license"],
            "--nam-attribution",
            replacement["attribution"],
        )
        require(
            duplicate.returncode == 0 and f"sha256={digest}" in duplicate.stdout,
            "same-hash import did not complete its safe provenance backfill",
        )
        expected_provenance = {
            "origin": provenance["origin"],
            "license": replacement["license"],
            "attribution": provenance["attribution"],
        }
        listed_after_backfill = run_host(
            host,
            "--nam-model-library-user",
            str(library),
            "--list-nam-models",
        )
        require(
            listed_after_backfill.returncode == 0
            and all(
                f"{field}={value}" in listed_after_backfill.stdout
                for field, value in expected_provenance.items()
            ),
            "Linux listing did not show only the newly filled provenance field",
        )
        sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
        require(
            sidecar.get("provenance") == expected_provenance
            and library_model.read_bytes() == model_bytes,
            "Linux provenance backfill changed existing declarations or model bytes",
        )

        metadata_label = "Reviewed A2 capture"
        metadata_provenance = {
            "origin": "https://example.invalid/reviewed-a2",
            "license": "",
            "attribution": "Metadata reviewed by the fixture owner",
        }
        metadata_before_edit = sidecar_path.read_bytes()
        edited_metadata = run_host(
            host,
            "--nam-model-library-user",
            str(library),
            "--nam-edit-metadata",
            "1",
            digest,
            metadata_label,
            metadata_provenance["origin"],
            metadata_provenance["license"],
            metadata_provenance["attribution"],
        )
        require(
            edited_metadata.returncode == 0
            and "Updated NAM model metadata: slot=1 " in edited_metadata.stdout
            and f"sha256={digest}" in edited_metadata.stdout
            and f"label={metadata_label}" in edited_metadata.stdout,
            "offline exact-hash metadata edit failed or did not report the updated identity: "
            + edited_metadata.stderr.strip(),
        )
        metadata_after_edit_bytes = sidecar_path.read_bytes()
        metadata_after_edit = json.loads(
            metadata_after_edit_bytes.decode("utf-8")
        )
        require(
            metadata_after_edit.get("label") == metadata_label
            and metadata_after_edit.get("provenance") == metadata_provenance
            and metadata_after_edit_bytes != metadata_before_edit,
            "metadata command did not update the requested label and provenance sidecar",
        )
        require(
            library_model.read_bytes() == model_bytes
            and hashlib.sha256(library_model.read_bytes()).hexdigest() == digest,
            "offline metadata edit changed the stored NAM model bytes",
        )
        listed_after_metadata_edit = run_host(
            host,
            "--nam-model-library-user",
            str(library),
            "--list-nam-models",
        )
        before_embedded_levels = re.search(
            r"input_dbu=\S+ output_dbu=\S+", listed_after_backfill.stdout
        )
        after_embedded_levels = re.search(
            r"input_dbu=\S+ output_dbu=\S+", listed_after_metadata_edit.stdout
        )
        require(
            listed_after_metadata_edit.returncode == 0
            and f"label={metadata_label}" in listed_after_metadata_edit.stdout
            and all(
                f"{field}={value}" in listed_after_metadata_edit.stdout
                for field, value in metadata_provenance.items()
                if value
            )
            and before_embedded_levels is not None
            and after_embedded_levels is not None
            and before_embedded_levels.group(0) == after_embedded_levels.group(0),
            "fresh listing lost edited metadata or changed embedded NAM dBu values",
        )

        for arguments, expected_error, description in (
            (("0", digest, "Invalid slot", "", "", ""),
             "slot must be from 1 through 9", "out-of-range slot"),
            (("1", "not-a-sha256", "Invalid hash", "", "", ""),
             "lowercase 64-character SHA-256", "malformed hash"),
        ):
            before_rejection = sidecar_path.read_bytes()
            rejected_metadata = run_host(
                host,
                "--nam-model-library-user",
                str(library),
                "--nam-edit-metadata",
                *arguments,
            )
            require(
                rejected_metadata.returncode == 2
                and expected_error in rejected_metadata.stderr
                and sidecar_path.read_bytes() == before_rejection,
                f"offline metadata edit accepted {description}",
            )

        before_nonmatching_hash = sidecar_path.read_bytes()
        nonmatching_hash_edit = run_host(
            host,
            "--nam-model-library-user",
            str(library),
            "--nam-edit-metadata",
            "1",
            hashlib.sha256(b"not the model in this slot").hexdigest(),
            "Wrong identity",
            "",
            "",
            "",
        )
        require(
            nonmatching_hash_edit.returncode == 2
            and sidecar_path.read_bytes() == before_nonmatching_hash,
            "offline metadata edit accepted a valid-shaped hash that does not "
            "identify the slot model",
        )

        before_missing_argument = sidecar_path.read_bytes()
        missing_metadata_argument = run_host(
            host,
            "--nam-model-library-user",
            str(library),
            "--nam-edit-metadata",
            "1",
            digest,
            "Incomplete declaration",
            "",
            "",
        )
        require(
            missing_metadata_argument.returncode == 2
            and "missing value after --nam-edit-metadata"
            in missing_metadata_argument.stderr
            and sidecar_path.read_bytes() == before_missing_argument,
            "incomplete offline metadata command changed the library",
        )

        rejected_metadata_with_playback = run_host(
            host,
            "--nam-model-library-user",
            str(library),
            "--nam-edit-metadata",
            "1",
            digest,
            "Should not apply",
            "",
            "",
            "",
            "--preset",
            str(root / "missing.preset.json"),
        )
        require(
            rejected_metadata_with_playback.returncode == 2
            and "offline library command" in rejected_metadata_with_playback.stderr
            and sidecar_path.read_bytes() == metadata_after_edit_bytes,
            "offline metadata command accepted playback options or mutated the sidecar",
        )

        missing_metadata_library = run_host(
            host,
            "--nam-edit-metadata",
            "1",
            digest,
            "No library configured",
            "",
            "",
            "",
        )
        require(
            missing_metadata_library.returncode == 2
            and "requires --nam-model-library-user" in missing_metadata_library.stderr,
            "offline metadata command without a library root was accepted",
        )

        pack_root = root / "pack-without-provenance"
        rejected_pack = run_host(
            host,
            "--nam-model-library-user",
            str(pack_root),
            "--nam-pack-source",
            str(model_path),
            "Unattributed pack model",
        )
        require(
            rejected_pack.returncode == 2
            and "NAM import requires --nam-origin, --nam-license, and --nam-attribution"
            in rejected_pack.stderr
            and not pack_root.exists(),
            "NAM pack import without provenance was not rejected before filesystem mutation",
        )

        missing_pack_label_root = root / "pack-with-option-as-label"
        missing_pack_label = run_host(
            host,
            "--nam-model-library-user",
            str(missing_pack_label_root),
            "--nam-pack-source",
            str(model_path),
            "--list-nam-packs",
        )
        require(
            missing_pack_label.returncode == 2
            and "--nam-pack-source requires a FILE and LABEL that do not start with '-'"
            in missing_pack_label.stderr
            and not missing_pack_label_root.exists(),
            "option flag was consumed as the pack source label or created a library",
        )

        option_pack_source_root = root / "pack-with-option-as-source"
        option_pack_source = run_host(
            host,
            "--nam-model-library-user",
            str(option_pack_source_root),
            "--nam-pack-source",
            "--list-nam-packs",
            "Misparsed source label",
        )
        require(
            option_pack_source.returncode == 2
            and "--nam-pack-source requires a FILE and LABEL that do not start with '-'"
            in option_pack_source.stderr
            and not option_pack_source_root.exists(),
            "option flag was accepted as a pack source path or created a library",
        )

        pack_library = root / "pack-library"
        second_model = make_second_model_fixture(root, model_bytes)
        pack_provenance = {
            "origin": "repository-local A2 fixtures",
            "license": "fixture terms remain external",
            "attribution": "NeuralAmpModelerCore example_models/A2.nam",
        }
        imported_pack = run_host(
            host,
            "--nam-model-library-user",
            str(pack_library),
            "--nam-pack-source",
            str(model_path),
            "Local A2 fixture",
            "--nam-pack-source",
            str(second_model),
            "Second A2 fixture",
            "--nam-origin",
            pack_provenance["origin"],
            "--nam-license",
            pack_provenance["license"],
            "--nam-attribution",
            pack_provenance["attribution"],
        )
        require(
            imported_pack.returncode == 0
            and "Imported NAM pack: id=" in imported_pack.stdout
            and "models=2" in imported_pack.stdout
            and "label=Local A2 fixture" in imported_pack.stdout
            and "label=Second A2 fixture" in imported_pack.stdout,
            "Linux CLI did not import and report both NAM pack entries: "
            + imported_pack.stderr.strip(),
        )
        pack_match = re.search(
            r"Imported NAM pack: id=([0-9a-f]{64}) models=2",
            imported_pack.stdout,
        )
        first_member_match = re.search(
            r"^  model path=\S+ sha256=([0-9a-f]{64}) bytes=\d+ "
            r"label=Local A2 fixture(?: |$)",
            imported_pack.stdout,
            flags=re.MULTILINE,
        )
        require(
            pack_match is not None
            and first_member_match is not None
            and first_member_match.group(1) == digest,
            "Linux NAM pack import omitted its content ID or exact member hash",
        )
        pack_id = pack_match.group(1)
        listed_packs = run_host(
            host,
            "--nam-model-library-user",
            str(pack_library),
            "--list-nam-packs",
        )
        require(
            listed_packs.returncode == 0
            and "pack id=" in listed_packs.stdout
            and "models=2" in listed_packs.stdout
            and "label=Local A2 fixture" in listed_packs.stdout
            and "label=Second A2 fixture" in listed_packs.stdout
            and all(
                f"{field}={value}" in listed_packs.stdout
                for field, value in pack_provenance.items()
            ),
            "Linux NAM pack list omitted a model or its provenance",
        )

        pack_assignment_root = root / "pack-assignment"
        pack_input, pack_source_before = prepare_input(
            pack_assignment_root, model_bytes, digest
        )
        pack_output = pack_assignment_root / "assigned-from-pack.preset.json"
        pack_assignment = run_host(
            host,
            "--nam-model-library-user",
            str(pack_library),
            "--preset",
            str(pack_input),
            "--nam-pack-assign",
            pack_id,
            digest,
            "stage.nam",
            "--save-as",
            str(pack_output),
        )
        require(
            pack_assignment.returncode == 0
            and f"Saved NAM pack assignment: pack_id={pack_id} "
            f"stage=stage.nam sha256={digest}" in pack_assignment.stdout,
            "Linux host did not save the exact NAM pack assignment: "
            + pack_assignment.stderr.strip(),
        )
        require(
            pack_output.is_file() and pack_input.read_bytes() == pack_source_before,
            "pack assignment did not create Save As or changed the source preset",
        )
        assigned_pack_preset = json.loads(pack_output.read_text(encoding="utf-8"))
        assigned_pack_stage = next(
            stage for stage in assigned_pack_preset["stages"]
            if stage["id"] == "stage.nam"
        )
        assigned_pack_model = next(
            parameter for parameter in assigned_pack_stage["parameters"]
            if parameter["id"] == "model"
        )
        expected_pack_asset_id = "nam-" + digest[:60]
        require(
            assigned_pack_model["value"] == expected_pack_asset_id,
            "saved stage does not reference the selected pack model hash",
        )
        assigned_pack_asset = next(
            asset for asset in assigned_pack_preset["assets"]
            if asset["id"] == expected_pack_asset_id
        )
        require(
            assigned_pack_asset["kind"] == "nam_model"
            and assigned_pack_asset["path"] == f"nam-models/{digest}.nam"
            and assigned_pack_asset["sha256"] == digest
            and assigned_pack_asset.get("provenance") == pack_provenance,
            "saved preset lost the selected pack member's exact hash or provenance",
        )
        assigned_pack_bytes = pack_assignment_root / assigned_pack_asset["path"]
        require(
            assigned_pack_bytes.is_file()
            and assigned_pack_bytes.read_bytes() == model_bytes
            and hashlib.sha256(assigned_pack_bytes.read_bytes()).hexdigest() == digest,
            "pack assignment did not copy the exact NAM model bytes",
        )

        missing_library_assignment = run_host(
            host,
            "--preset",
            str(pack_input),
            "--nam-pack-assign",
            pack_id,
            digest,
            "stage.nam",
            "--save-as",
            str(pack_assignment_root / "missing-library.preset.json"),
        )
        require(
            missing_library_assignment.returncode == 2
            and "requires --nam-model-library-user" in missing_library_assignment.stderr,
            "pack assignment without a library was accepted",
        )
        missing_preset_assignment = run_host(
            host,
            "--nam-model-library-user",
            str(pack_library),
            "--nam-pack-assign",
            pack_id,
            digest,
            "stage.nam",
            "--save-as",
            str(pack_assignment_root / "missing-preset.preset.json"),
        )
        require(
            missing_preset_assignment.returncode == 2
            and "--nam-pack-assign requires --preset" in missing_preset_assignment.stderr,
            "pack assignment without a preset was accepted",
        )
        missing_save_as_assignment = run_host(
            host,
            "--nam-model-library-user",
            str(pack_library),
            "--preset",
            str(pack_input),
            "--nam-pack-assign",
            pack_id,
            digest,
            "stage.nam",
        )
        require(
            missing_save_as_assignment.returncode == 2
            and "--nam-pack-assign requires an explicit --save-as destination"
            in missing_save_as_assignment.stderr,
            "pack assignment without Save As was accepted",
        )

        pack_failure_root = root / "pack-assignment-failures"
        pack_failure_input, pack_failure_source = prepare_input(
            pack_failure_root, model_bytes, digest
        )
        malformed_pack_hash = run_host(
            host,
            "--nam-model-library-user",
            str(pack_library),
            "--preset",
            str(pack_failure_input),
            "--nam-pack-assign",
            pack_id,
            "not-a-sha256",
            "stage.nam",
            "--save-as",
            str(pack_failure_root / "malformed-hash.preset.json"),
        )
        require(
            malformed_pack_hash.returncode == 2
            and "lowercase 64-character model SHA-256" in malformed_pack_hash.stderr
            and not (pack_failure_root / "malformed-hash.preset.json").exists()
            and not (pack_failure_root / f"nam-models/{digest}.nam").exists()
            and pack_failure_input.read_bytes() == pack_failure_source,
            "malformed pack hash changed the source, wrote an asset, or created Save As",
        )
        nonmember_hash = hashlib.sha256(b"not a member of this NAM pack").hexdigest()
        rejected_pack_hash = run_host(
            host,
            "--nam-model-library-user",
            str(pack_library),
            "--preset",
            str(pack_failure_input),
            "--nam-pack-assign",
            pack_id,
            nonmember_hash,
            "stage.nam",
            "--save-as",
            str(pack_failure_root / "wrong-hash.preset.json"),
        )
        require(
            rejected_pack_hash.returncode == 2
            and "not a valid member" in rejected_pack_hash.stderr
            and not (pack_failure_root / "wrong-hash.preset.json").exists()
            and not (pack_failure_root / f"nam-models/{digest}.nam").exists()
            and pack_failure_input.read_bytes() == pack_failure_source,
            "nonmember hash changed the source, wrote an asset, or created Save As",
        )
        rejected_pack_stage = run_host(
            host,
            "--nam-model-library-user",
            str(pack_library),
            "--preset",
            str(pack_failure_input),
            "--nam-pack-assign",
            pack_id,
            digest,
            "stage.missing",
            "--save-as",
            str(pack_failure_root / "wrong-stage.preset.json"),
        )
        require(
            rejected_pack_stage.returncode == 2
            and "does not name an existing NAM stage" in rejected_pack_stage.stderr
            and not (pack_failure_root / "wrong-stage.preset.json").exists()
            and not (pack_failure_root / f"nam-models/{digest}.nam").exists()
            and pack_failure_input.read_bytes() == pack_failure_source,
            "missing stage changed the source, wrote an asset, or created Save As",
        )

        conflict_root = root / "pack-assignment-conflict"
        conflict_input, conflict_source = prepare_input(
            conflict_root, model_bytes, digest
        )
        conflict_output = conflict_root / "already-exists.preset.json"
        conflict_bytes = b"preserve this existing Save As destination"
        conflict_output.write_bytes(conflict_bytes)
        rejected_conflict = run_host(
            host,
            "--nam-model-library-user",
            str(pack_library),
            "--preset",
            str(conflict_input),
            "--nam-pack-assign",
            pack_id,
            digest,
            "stage.nam",
            "--save-as",
            str(conflict_output),
        )
        require(
            rejected_conflict.returncode == 2
            and "Save As destination already exists" in rejected_conflict.stderr
            and conflict_output.read_bytes() == conflict_bytes
            and conflict_input.read_bytes() == conflict_source
            and not (conflict_root / f"nam-models/{digest}.nam").exists(),
            "Save As conflict overwrote a file or copied pack data before rejection",
        )

        good_root = root / "success"
        input_path, source_before = prepare_input(good_root, model_bytes, digest)
        output_path = good_root / "assigned.preset.json"
        assignment = run_host(
            host,
            "--nam-model-library-user",
            str(library),
            "--preset",
            str(input_path),
            "--nam-select",
            "1",
            digest,
            "stage.nam",
            "--save-as",
            str(output_path),
        )
        require(
            assignment.returncode == 0,
            "valid exact-hash assignment failed: " + assignment.stderr.strip(),
        )
        require(
            f"Saved NAM assignment: stage=stage.nam slot=1 sha256={digest}"
            in assignment.stdout,
            "host did not confirm the exact stage, slot, and model hash",
        )
        require(output_path.is_file(), "Save As did not create the sibling preset")
        require(input_path.read_bytes() == source_before, "source preset changed")
        require(output_path.parent == input_path.parent, "output is not a sibling")

        saved = json.loads(output_path.read_text(encoding="utf-8"))
        assigned_stage = next(
            stage for stage in saved["stages"] if stage["id"] == "stage.nam"
        )
        model_parameter = next(
            parameter
            for parameter in assigned_stage["parameters"]
            if parameter["id"] == "model"
        )
        expected_asset_id = "nam-" + digest[:60]
        require(
            model_parameter["value"] == expected_asset_id,
            "saved NAM stage does not reference the selected exact-hash asset",
        )
        selected_asset = next(
            asset for asset in saved["assets"] if asset["id"] == expected_asset_id
        )
        expected_selected_asset_provenance = {
            field: value if value else "Unknown"
            for field, value in metadata_provenance.items()
        }
        require(
            selected_asset["kind"] == "nam_model"
            and selected_asset["path"] == f"nam-models/{digest}.nam"
            and selected_asset["sha256"] == digest
            and selected_asset.get("provenance") == expected_selected_asset_provenance,
            "saved asset reference does not preserve the exact selected hash/path and provenance",
        )
        packaged_model = good_root / selected_asset["path"]
        require(
            packaged_model.is_file()
            and packaged_model.read_bytes() == model_bytes
            and hashlib.sha256(packaged_model.read_bytes()).hexdigest() == digest,
            "preset model package bytes or hash differ from the local A2 fixture",
        )

        failure_root = root / "failures"
        failure_input, failure_source_before = prepare_input(
            failure_root, model_bytes, digest
        )
        bad_hash_output = failure_root / "bad-hash.preset.json"
        bad_hash = "0" * 64 if digest != "0" * 64 else "1" * 64
        rejected_hash = run_host(
            host,
            "--nam-model-library-user",
            str(library),
            "--preset",
            str(failure_input),
            "--nam-select",
            "1",
            bad_hash,
            "stage.nam",
            "--save-as",
            str(bad_hash_output),
        )
        require(rejected_hash.returncode != 0, "bad model hash was accepted")
        require(not bad_hash_output.exists(), "bad hash created an output preset")
        require(
            failure_input.read_bytes() == failure_source_before,
            "bad hash changed the source preset",
        )
        require(
            not (failure_root / f"nam-models/{digest}.nam").exists(),
            "bad hash wrote a packaged model asset",
        )

        bad_stage_output = failure_root / "bad-stage.preset.json"
        rejected_stage = run_host(
            host,
            "--nam-model-library-user",
            str(library),
            "--preset",
            str(failure_input),
            "--nam-select",
            "1",
            digest,
            "stage.missing",
            "--save-as",
            str(bad_stage_output),
        )
        require(rejected_stage.returncode != 0, "missing NAM stage was accepted")
        require(not bad_stage_output.exists(), "bad stage created an output preset")
        require(
            failure_input.read_bytes() == failure_source_before,
            "bad stage changed the source preset",
        )
        require(
            not (failure_root / f"nam-models/{digest}.nam").exists(),
            "bad stage wrote a packaged model asset",
        )

    print(
        "Linux JACK NAM CLI assignment passed: exact-hash Save As, byte/hash "
        "verification, source preservation, pack import/list with provenance, "
        "pack-member Save As, and malformed/nonmember/hash/stage rejection."
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # the assertion detail is the test failure output
        raise SystemExit(f"Linux JACK NAM CLI assignment failed: {exc}") from exc
