#!/usr/bin/env python3
"""Record the reviewed browser native-preset sharing checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess

import record_tonegrid_browser_preset_v2_checkpoint as previous


ROOT = previous.ROOT
STATE_PATH = previous.STATE_PATH
DATE = "2026-12-17"
NAME = "ToneGrid source adoption — reviewed browser native preset share v1"
IMPLEMENTATION_COMMIT = "24971bf9271cdee993d73e94778978cf270178dc"
TONEGRID_REVISION = previous.TONEGRID_REVISION
SOURCE_BASE = previous.SOURCE_BASE
ROADMAP_NAME = previous.ROADMAP_NAME
write_atomic = previous.v3.v2.write_atomic

PROJECT_CONTROLS_APPENDIX = (
    " Reviewed browser native-preset sharing now covers the full graph/settings "
    "accepted by the browser v2/v3 importer: ordered stages, parameters, base "
    "state, scenes/overrides, and v3 output DSP. Its bounded share envelope "
    "records schema and effect versions; sanitizes preset/stage/scene names and "
    "IDs; rejects duplicate JSON keys and non-empty asset/controller lists; "
    "requires review before local download; and routes imports back through the "
    "native browser validator without auto-applying. The feature adds no audio "
    "buffer, DSP callback work, network request, or per-effect format conversion. "
    "External assets/controllers, native attachments, and full Windows/Android/"
    "Linux preset-library parity remain open."
)
DOCUMENTATION_APPENDIX = (
    " Reviewed portable native-preset v1 sharing passes HeadlessChrome coverage "
    "for v2/v3 graphs, ordered versioned effect dependencies, name/ID "
    "normalization, duplicate-key/size/effect/order/dependency/asset/controller "
    "rejection, exact preview/download bytes, and app-import handoff without "
    "apply. The 4,432-byte fixture built in 0.885 ms; the harness import path "
    "took 11.285 ms. It adds 0% DSP callback load and 0 audio-buffer bytes; "
    "serialized/control data is bounded to 1 MiB. No network, device request, "
    "or AudioContext was created."
)
STATUS_APPENDIX = (
    f" Reviewed full browser-supported native v2/v3 preset sharing is published "
    f"in {IMPLEMENTATION_COMMIT}; it is not native attachment or complete "
    "cross-platform preset-library parity."
)

CHECKPOINT_STATUS = (
    f"Implementation/docs commit {IMPLEMENTATION_COMMIT} is published and "
    "verified on upstream main. `make -s web-test-preset-share` passes in "
    "HeadlessChrome 151: schema v2/v3 round-trip, ordered versioned effects, "
    "private name/ID normalization, duplicate key and 1 MiB bounds, unsupported "
    "assets/controllers/effects/order/dependencies, preview/review gating, "
    "byte-identical local download, and validated import handoff without Apply. "
    "The 4,432-byte v3 fixture built in 0.885 ms; UI preview took 0.265 ms and "
    "the test harness import route took 11.285 ms. No network/device requests "
    "or AudioContext were created. `make -s "
    "web-test-effect-switch-continuity-cached` passes with prerecorded local "
    "Guitar-TECHS DI; existing scene/preset changes retain the tested 256-frame "
    "no-silent-block transitions and stable chain/WASM memory. `make -s "
    "web-test-scene-share`, `make -s test-docs` (326/354), "
    "`make -s research-verify` (304/19 before this record), JSON parsing, and "
    "diff checks pass. This share UI adds 0% DSP callback load and 0 audio-buffer "
    "bytes."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source snapshot {TONEGRID_REVISION}; this is an "
        "independent portable browser-preset workflow, not source parity."
    ),
    "feature": (
        "Share the full graph/settings accepted by the browser's native v2/v3 "
        "preset importer through a reviewed, versioned, local JSON package."
    ),
    "category": "browser/WASM preset sharing",
    "documented_controls": (
        "The pinned ToneGrid README and source crosswalk document local "
        "preset/scene workflows. They do not prescribe Multifx's preset "
        "envelope, browser feature subset, privacy projection, or import path."
    ),
    "project_controls": (
        "The `multifx.preset-share` v1 package preserves all browser-importable "
        "native-v2/v3 graph fields: ordered supported effects and typed "
        "parameters, base state, scene overrides, and schema-v3 output DSP. "
        "It includes the schema version and ordered effect IDs/versions, "
        "replaces preset/stage/scene names and IDs with neutral labels, caps the "
        "serialized file at 1 MiB, rejects duplicate JSON keys, and requires "
        "empty asset/controller dependencies. Import hands a normalized "
        "document to the existing native browser parser and does not apply it; "
        "the user selects Apply separately. Download requires review of the "
        "exact JSON preview."
    ),
    "verification": {
        "browser": (
            "`make -s web-test-preset-share` passes in HeadlessChrome 151 for "
            "native schema v2 and v3, stage/scene parameter round-trip, "
            "schema/effect-version dependencies, name/ID privacy, duplicate-key "
            "and 1 MiB bounds, wrong order/effect/version, assets/controllers, "
            "review gating, exact download bytes, and app-import handoff without "
            "applying the preset. `make -s "
            "web-test-effect-switch-continuity-cached` also passes with local "
            "prerecorded 48 kHz stereo Guitar-TECHS DI."
        ),
        "resource_and_privacy": (
            "A representative 4,432-byte package took 0.885 ms to generate; "
            "the UI preview took 0.265 ms and the harness import route took "
            "11.285 ms. These are desktop browser samples, not device guarantees. "
            "The share path creates no AudioContext, network request, device "
            "request, audio buffer, or DSP callback work (0% DSP callback load). "
            "Serialized/control data is bounded by the 1 MiB file cap and the "
            "native preset limits; process RSS was not measured."
        ),
        "audio_boundary": (
            "The share UI does not change playback or create an audio graph. "
            "The existing processor remains Float32 between host endpoints; "
            "no per-effect PCM or ADC/DAC conversion is introduced."
        ),
        "documentation": (
            "README.md, PRESET_FORMAT.md, IMPLEMENTATION_CHECKLIST.md, and the "
            "browser UI describe the supported subset, reviewed transfer, "
            "privacy normalization, rejection rules, resource limits, and "
            "remaining host gaps. `make -s test-docs` passes 326 requirements / "
            "354 tracked rows; the research ledger is updated separately with "
            "guarded plan/apply/verify operations."
        ),
    },
    "remaining": [
        "External assets and controller assignments remain rejected because the browser preset importer cannot load/persist them.",
        "Native preset attachments and full Windows/Android/Linux saved preset-library parity remain open.",
        "Manual Windows browser review, human listening, and physical target-device checks remain separate from HeadlessChrome coverage.",
    ],
    "official_source": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
            f"{SOURCE_BASE}/README.md",
            f"{SOURCE_BASE}/LICENSING.md",
        ]
    },
    "source_urls": [
        f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
        f"{SOURCE_BASE}/README.md",
        f"{SOURCE_BASE}/LICENSING.md",
    ],
    "qualification": (
        "This is independently authored browser functionality and does not "
        "claim ToneGrid UI, source, preset, DSP, or sound parity. No ToneGrid "
        "AGPL application code, preset, model, capture, IR, illustration, or "
        "lesson asset is copied or bundled. Unsupported assets/controllers, "
        "native attachments, other hosts, and manual playback remain open."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": CHECKPOINT_STATUS,
}


def records(state: dict[str, object]) -> list[dict[str, object]]:
    return previous.records(state)


def roadmap(state: dict[str, object]) -> dict[str, object]:
    return previous.roadmap(state)


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate browser-preset-share checkpoints found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing browser-preset-share record differs; inspect it")
    return matches[0]


def require_published_implementation() -> None:
    previous.require_published_implementation()
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def append_once(target: dict[str, object], key: str, appendix: str, label: str) -> None:
    value = target.get(key)
    if not isinstance(value, str):
        raise ValueError(f"roadmap {key} must remain a string")
    if appendix not in value:
        if appendix.strip() in value:
            raise ValueError(f"partial browser-preset-share {label} note found")
        target[key] = value.rstrip() + appendix


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    result = previous.build_updated_state(source)
    existing = matching_record(result)
    result = copy.deepcopy(result)
    target = roadmap(result)
    append_once(target, "project_controls", PROJECT_CONTROLS_APPENDIX, "controls")
    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("roadmap verification must remain an object")
    old_status = verification.get("browser_native_preset_share_v1")
    if old_status is not None and old_status != CHECKPOINT_STATUS:
        raise ValueError("existing browser-preset-share verification differs")
    verification["browser_native_preset_share_v1"] = CHECKPOINT_STATUS
    documentation = verification.get("documentation")
    if not isinstance(documentation, str):
        raise ValueError("roadmap documentation verification must remain a string")
    append_once(verification, "documentation", DOCUMENTATION_APPENDIX, "documentation")
    append_once(target, "status", STATUS_APPENDIX, "status")
    if existing is None:
        records(result).insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if build_updated_state(state) != state:
        raise ValueError("published browser-preset-share checkpoint is not recorded")
    print(
        "Verified published browser-preset-share checkpoint; "
        f"completed={len(records(state))}, queue={len(state['next_research'])}, "
        "independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if action == "verify":
        verify_state()
        return 0
    if updated == state:
        print("Browser preset share checkpoint is already applied; no state changed.")
        return 0
    if action == "plan":
        already_recorded = matching_record(state) is not None
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            "will validate the existing checkpoint" if already_recorded else
            f"will prepend one checkpoint ({len(records(state))} -> "
            f"{len(records(updated))}) and update the ToneGrid roadmap"
        )
        print(
            "will preserve all earlier records, current flagship checkpoint, "
            "independent cursors, and all queued research items"
        )
    elif action == "apply":
        write_atomic(
            STATE_PATH,
            json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Recorded browser preset-share implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
