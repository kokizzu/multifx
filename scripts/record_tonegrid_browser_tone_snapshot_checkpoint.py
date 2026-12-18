#!/usr/bin/env python3
"""Record the published browser recording-start tone snapshot checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-19"
NAME = "ToneGrid source adoption — privacy-safe browser recording-start tone snapshot"
IMPLEMENTATION_COMMIT = "79890d1b61fe2663c0b7cb195b9c5f3263632ec3"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
PAIRED_RECORDER_NAME = "ToneGrid source adoption — paired browser DI and processed recording"
PAIRED_RECORDER_COMMIT = "6beac12a5c9ca03dc56decdffffb6c4541f41b9f"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}"

STATUS = (
    f"The browser recording-start tone snapshot is published in {IMPLEMENTATION_COMMIT}. "
    "A HeadlessChrome 151 test changes the live effect mask after recording starts "
    "and verifies the downloaded JSON retains the original mask and shares its "
    "take UUID with both WAVs. The sidecar records supported browser tone fields, "
    "audio dimensions, and exact frame/drop counts while excluding scene names, "
    "assets, calibration, device identity, and controller bindings. This browser "
    "subset adds no audio DSP, ring/chain/WASM memory, fixed latency, or PCM "
    "conversion. Full graph/session persistence, editing, multitrack recording, "
    "non-browser sidecars, and physical endpoint checks remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source snapshot {TONEGRID_REVISION}; the browser "
        "recording-start sidecar is independently implemented in Multifx."
    ),
    "feature": (
        "Pair an immutable snapshot of supported browser tone settings with "
        "the dry-input and processed-output recording files."
    ),
    "category": "browser session recording",
    "documented_controls": (
        "The pinned ToneGrid source has a RECORD workflow and session/tone "
        "concepts. This JSON schema and browser field subset are project-authored "
        "and do not claim ToneGrid format or full session parity."
    ),
    "project_controls": (
        "At Record start the browser captures its supported effect mask, output "
        "DSP, clean boost, and serialized per-effect parameters. A versioned "
        "JSON sidecar and both PCM16 WAV names share one UUID. Later tone edits "
        "do not mutate the captured settings. The sidecar includes sample rate, "
        "channel counts, exact frame count, and dropped-frame count. Its strict "
        "allowlist omits scene names, model/IR assets, device identities, input "
        "calibration, controller bindings, and parameters without a browser "
        "scene serializer. Generation occurs on the browser control path; "
        "finalization occurs after recording."
    ),
    "verification": {
        "browser_worklet": (
            "`make -s web-test-session-recorder-cached` passes HeadlessChrome 151 "
            "with local prerecorded 48 kHz stereo Guitar-TECHS DI. It records "
            "48,128 frames with zero drops, verifies the start mask stays intact "
            "after a live effect toggle, checks the UUID across the JSON and both "
            "WAV names, and validates matching rate/channels/frame/drop metadata "
            "with no private source/device/controller fields. The JSON sidecar "
            "is 5,446 bytes; ring size remains 1,048,612 B, with no added DSP "
            "stage, WASM bytes, or in-chain conversion."
        ),
        "schema_tests": (
            "`make -s test-session-recorder-codec` passes 13 paired-recorder "
            "codec tests and 3 snapshot tests. Coverage includes exact frame "
            "metadata, take identity, immutability after tone edits, allowlisted "
            "modulation/delay/reverb/spread settings, private-field omission, "
            "malformed UUID/mask rejection, and audio-dimension mismatch."
        ),
        "resources_and_boundary": (
            "The Node v24.18 Linux V8 ring-helper run at 48 kHz stereo/128 frames "
            "measured 0.044002% processed-only and 0.091009% paired of a 2.667 ms "
            "callback budget, with zero drops. This is not browser/device callback "
            "CPU and does not isolate JSON serialization. Snapshot generation "
            "adds no AudioWorklet callback work, audio ring/chain/WASM memory, "
            "fixed latency, or PCM conversion; control-path serialization time "
            "and browser Blob backing storage are unmeasured."
        ),
        "documentation": (
            "README.md, PROJECT_REQUIREMENTS.md, LATENCY_AND_QUALITY.md, and "
            "IMPLEMENTATION_CHECKLIST.md describe the supported fields, take-ID "
            "pairing, privacy exclusions, test evidence, memory boundary, and "
            "remaining full-session work. Documentation and research validators "
            "pass with the 19-item queue and independent cursors preserved."
        ),
    },
    "remaining": [
        "Full persistent graph/session snapshots, editable takes, multitrack audio, and broader formats remain open.",
        "Equivalent tone sidecars for native Windows, Android, and Linux recording remain open.",
        "Browser control-path serialization CPU, peak Blob/JavaScript heap, physical endpoints, and target-device timing remain unmeasured or manual.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
            f"{SOURCE_BASE}/README.md",
            f"{SOURCE_BASE}/Source/Modules/Record/RecordController.cpp",
            f"{SOURCE_BASE}/Source/Core/RecordAudioEngine.h",
            f"{SOURCE_BASE}/Source/Modules/Record/Model/RecordSession.h",
        ]
    },
    "source_urls": [
        f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
        f"{SOURCE_BASE}/README.md",
        f"{SOURCE_BASE}/Source/Modules/Record/RecordController.cpp",
        f"{SOURCE_BASE}/Source/Core/RecordAudioEngine.h",
        f"{SOURCE_BASE}/Source/Modules/Record/Model/RecordSession.h",
    ],
    "qualification": (
        "The browser sidecar is an independent, bounded reference to supported "
        "browser scene fields; it is not a full restorable project, ToneGrid "
        "schema, or DSP/sound parity. No ToneGrid source code, licensed content, "
        "models, presets, or assets are copied."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": STATUS,
}


def find_prior(state: dict[str, object]) -> dict[str, object]:
    checkpoints = state.get("completed_checkpoints")
    if not isinstance(checkpoints, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [item for item in checkpoints if item.get("name") == PAIRED_RECORDER_NAME]
    if len(matches) != 1 or matches[0].get("implementation_commit") != PAIRED_RECORDER_COMMIT:
        raise ValueError("published paired browser recorder checkpoint is missing or changed")
    if not any(TONEGRID_REVISION in url for url in matches[0].get("source_urls", [])):
        raise ValueError("paired recorder source pin changed; re-audit before recording")
    return matches[0]


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in state["completed_checkpoints"] if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate browser tone snapshot checkpoints found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing browser tone snapshot checkpoint differs; inspect it")
    return matches[0]


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    find_prior(source)
    existing = matching_record(source)
    if existing is not None:
        return copy.deepcopy(source)
    queue = source.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("independent research queue changed; inspect before applying")
    for cursor in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(cursor), dict):
            raise ValueError(f"{cursor} must remain an independent cursor object")
    result = copy.deepcopy(source)
    result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def require_published_implementation() -> None:
    branch = subprocess.run(
        ["git", "branch", "--show-current"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    if branch != "main":
        raise ValueError("record the ToneGrid checkpoint only from primary branch main")
    remote = subprocess.run(
        ["git", "remote", "get-url", "origin"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    if remote != "ssh://git@github.com/kokizzu/multifx.git":
        raise ValueError("origin identity changed; verify the kokizzu/multifx repository")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "refs/remotes/origin/main"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )


def write_atomic(content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=STATE_PATH.parent,
        prefix=".research-state-tone-snapshot-", suffix=".tmp", delete=False,
    ) as handle:
        temporary = Path(handle.name)
        handle.write(content)
        handle.flush()
    os.chmod(temporary, STATE_PATH.stat().st_mode & 0o777)
    temporary.replace(STATE_PATH)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if args.action == "verify":
        if updated != state:
            raise ValueError("published browser tone snapshot is not recorded")
        print(
            "Verified published browser tone snapshot checkpoint; "
            f"completed={len(state['completed_checkpoints'])}, "
            f"queue={len(state['next_research'])}, independent cursors preserved."
        )
    elif args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            f"completed checkpoints: {len(state['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])}"
        )
        print("preserves the full 19-item queue, independent cursors, and all older records")
    elif updated == state:
        print("Browser tone snapshot checkpoint is already applied; no state changed.")
    else:
        write_atomic(json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded browser tone snapshot implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
