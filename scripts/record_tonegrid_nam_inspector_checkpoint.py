#!/usr/bin/env python3
"""Record the published bounded NAM metadata inspector in research-state.json."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-16"
NAME = "ToneGrid source adoption — bounded NAM metadata inspector"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
IMPLEMENTATION_COMMIT = "d0f6209c56622428397921a4ce6d42e2b82a8505"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_URL = f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}"
NAM_FORMAT_URL = "https://neural-amp-modeler.readthedocs.io/en/latest/model-file.html"
PENDING_NAM_INSPECTOR = (
    "Audit supported NAM architectures including A2 Fast, then implement model "
    "metadata, calibration, off-callback loading, and provenance."
)
ROADMAP_REMAINING_NAM = (
    "Integrate and test supported NAM playback including A2 Fast; verify the "
    "architecture-aware weights_hash; add calibration, off-callback loading and "
    "prewarm, and model provenance. Metadata-only inspection is now published."
)
ROADMAP_PROJECT_CONTROLS = (
    "Multifx keeps the existing 162-row categorized picker. The separate "
    "pre-pedal Off/Transpose/Octaver stage is published after input gating and "
    "before the pedal slots; it uses the existing EcoV1 shifter and does not "
    "claim ToneGrid tracking or sound parity. Existing generic boost/drive/fuzz "
    "and wah/compression/EQ/reverb/pitch roles do not reproduce ToneGrid's "
    "capture identities. Audio remains float32 between effects; device format "
    "conversion stays at the input/output boundaries. The bounded NAM inspector "
    "reads user-supplied JSON metadata only and records an exact-file SHA-256; "
    "it does not load or execute weights or verify the optional weights_hash."
)
ROADMAP_STATUS = (
    f"The pre-pedal PitchEngine is published in "
    "0f0e06800b04057c20490fb593be50027411c5cf and the bounded metadata-only NAM "
    f"inspector is published in {IMPLEMENTATION_COMMIT}. The wider ToneGrid "
    "adoption remains in progress; full NAM playback/A2 Fast, presets, rate "
    "adaptation, calibration, output processing, recording, and app workflows "
    "remain open."
)
ROADMAP_VERIFICATION = (
    "README.md and IMPLEMENTATION_CHECKLIST.md distinguish existing generic "
    "roles, implemented Tone Tilt/ADT/PitchEngine/NAM inspection, and remaining "
    "runtime/application features. make -s test-docs passes with 326 source "
    "requirements / 354 tracked rows; after this update, make -s research-verify "
    "should report 273 completed checkpoints / 19 queued."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source snapshot {TONEGRID_REVISION}; the NAM format "
        "contract is separately verified against the current NAM documentation."
    ),
    "feature": (
        "Add a bounded metadata-only inspector for local, user-supplied NAM model "
        "files; do not load or execute model weights."
    ),
    "category": "NAM import safety and provenance",
    "documented_controls": (
        "The NAM format uses a JSON object with version, architecture, config, "
        "and weights. An absent sample_rate is generally assumed to be 48 kHz. "
        "Metadata is descriptive; weights_hash may be a string or null and its "
        "documented algorithm traverses architecture-specific leaves."
    ),
    "project_controls": (
        "The inspector caps the input at 64 MiB, 8,388,608 weights, JSON depth "
        "at 64, members per object at 1,024, and strings at 8,192 bytes. It "
        "rejects duplicate keys, invalid UTF-8/JSON, non-finite or non-float32 "
        "weights, and out-of-range sample rates. It records exact-file SHA-256, "
        "keeps unknown architectures unknown, treats weights_hash:null as no "
        "claim, and checks string-claim encoding only. No model is loaded, "
        "executed, prewarmed, or claimed as runtime-supported."
    ),
    "verification": {
        "native": (
            "make -s test-nam-model-inspector passes native tests for required "
            "fields, duplicate keys, malformed JSON/UTF-8 and surrogates, weight "
            "and rate bounds, nested weight counting, metadata, resource caps, "
            "unknown architecture handling, null/encoded weights_hash, file "
            "provenance, and empty/short/multi-block SHA-256 vectors."
        ),
        "windows": (
            "make -s windows-cross-build compiles tabletfx_nam_inspector for "
            "MinGW. This verifies the shared library compiles for Windows; the "
            "test executable was not run on Windows hardware."
        ),
        "continuity_and_audio_boundary": (
            "make -s test-realtime-graph-switcher and "
            "make -s test-windows-switch-continuity pass 1/1 each. "
            "make -s web-test-effect-switch-continuity-cached passes on "
            "HeadlessChrome 151 with 48 kHz stereo prerecorded local guitar DI: "
            "effect and effect-mask scene transitions have no silent block or "
            "worklet restart, use 256-frame ramps, and keep chain/WASM memory at "
            "102,694,180 B / 120,848,384 B. These are not complete preset loads. "
            "WASAPI still decodes PCM once at input and encodes the final float "
            "block once at output; all effects process float32."
        ),
        "performance_and_resources": (
            "The inspector is a setup/import API and is not called by the audio "
            "render path, so added DSP and callback CPU are 0% by design. The "
            "64 MiB file cap bounds the source buffer; import-time CPU and peak "
            "heap were not profiled. No model, dependency, or capture asset was "
            "downloaded."
        ),
        "documentation": (
            "make -s test-docs passes with 326 source requirements / 354 tracked "
            "rows; make -s research-verify reports 273 completed checkpoints / "
            "19 queued after the ledger update. jq parsing and git diff --check "
            "pass."
        ),
    },
    "remaining": [
        "Implement supported user-supplied NAM playback with actual content-hash verification, explicit architecture/version/sample-rate support, off-callback load/prewarm, provenance, and native/browser/Windows automated resource measurements.",
        "Complete the 13-slot graph, production preset/scene persistence, and tested no-gap graph loading with tail, overlap CPU, and overlap memory coverage.",
    ],
    "official_source": {"urls": [TONEGRID_URL, NAM_FORMAT_URL]},
    "source_urls": [TONEGRID_URL, NAM_FORMAT_URL],
    "qualification": (
        "This is an independently authored metadata-inspection path, not NAM "
        "inference or ToneGrid application parity. No ToneGrid code, captures, "
        "IRs, presets, artwork, or lesson content is copied or bundled. A full "
        "file SHA-256 identifies the imported bytes; a well-formed optional "
        "weights_hash is not verified against architecture-aware weight content. "
        "No DSP, latency, or sound-parity claim is made."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Implementation/docs commit {IMPLEMENTATION_COMMIT} is published and "
        "verified on origin/main. The focused native test, MinGW cross-build, "
        "effect/graph continuity checks, docs, JSON, research, and whitespace "
        "checks pass; NAM runtime, full preset loading, and physical device checks "
        "remain open."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_implementation() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "origin/main") or head != git("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def _records(state: dict[str, object]) -> list[dict[str, object]]:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return records


def _roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [item for item in _records(state) if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid adoption roadmap record")
    return matches[0]


def has_matching_record(state: dict[str, object]) -> bool:
    matches = [item for item in _records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate ToneGrid NAM inspector checkpoint records found")
    if not matches:
        return False
    if matches[0] != RECORD:
        raise ValueError("an existing ToneGrid NAM inspector record differs; inspect it")
    roadmap = _roadmap(state)
    remaining = roadmap.get("remaining")
    verification = roadmap.get("verification")
    if (not isinstance(remaining, list) or PENDING_NAM_INSPECTOR in remaining or
            ROADMAP_REMAINING_NAM not in remaining or
            roadmap.get("project_controls") != ROADMAP_PROJECT_CONTROLS or
            roadmap.get("status") != ROADMAP_STATUS or
            not isinstance(verification, dict) or
            verification.get("nam_metadata_inspector") != RECORD["status"] or
            verification.get("documentation") != ROADMAP_VERIFICATION):
        raise ValueError("ToneGrid roadmap update is incomplete or changed")
    return True


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    current = source.get("current_checkpoint")
    latest = source.get("latest_audit")
    if not isinstance(current, dict) or current.get("name") != CURRENT_CHECKPOINT:
        raise ValueError("current flagship checkpoint changed; inspect before applying")
    if not isinstance(latest, dict) or latest.get("name") != CURRENT_CHECKPOINT:
        raise ValueError("latest audit no longer matches the independent checkpoint")
    queue = source.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    if has_matching_record(source):
        return copy.deepcopy(source)

    roadmap = _roadmap(source)
    remaining = roadmap.get("remaining")
    if not isinstance(remaining, list) or remaining.count(PENDING_NAM_INSPECTOR) != 1:
        raise ValueError("the roadmap NAM inspection item changed")
    verification = roadmap.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")

    result = copy.deepcopy(source)
    updated_roadmap = _roadmap(result)
    updated_remaining = [
        item for item in updated_roadmap["remaining"]
        if item != PENDING_NAM_INSPECTOR
    ]
    updated_remaining.insert(0, ROADMAP_REMAINING_NAM)
    updated_roadmap["remaining"] = updated_remaining
    updated_roadmap["project_controls"] = ROADMAP_PROJECT_CONTROLS
    updated_roadmap["status"] = ROADMAP_STATUS
    updated_verification = updated_roadmap["verification"]
    updated_verification["nam_metadata_inspector"] = RECORD["status"]
    updated_verification["documentation"] = ROADMAP_VERIFICATION
    result["updated"] = DATE
    _records(result).insert(0, copy.deepcopy(RECORD))
    return result


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        newline="\n",
        dir=path.parent,
        prefix=f".{path.name}-",
        suffix=".tmp",
        delete=False,
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if not has_matching_record(state):
        raise ValueError("published NAM inspector research record has not been applied")
    print(
        "Verified published ToneGrid NAM inspector record; "
        f"completed={len(_records(state))}, queue={len(state['next_research'])}, "
        "independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()

    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if args.action == "verify":
        verify_state()
        return 0
    if has_matching_record(state):
        print("ToneGrid NAM inspector record is already applied; no state changed.")
        return 0
    updated = build_updated_state(state)
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            "will append one NAM inspector checkpoint "
            f"({len(state['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])})"
        )
        print("will update only the ToneGrid roadmap's NAM-inspection item and status")
        print("will preserve the current checkpoint, both cursors, and all 19 queued items")
    else:
        write_atomic(
            STATE_PATH,
            json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Recorded ToneGrid NAM inspector commit {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
