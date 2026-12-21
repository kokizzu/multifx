#!/usr/bin/env python3
"""Record the published browser recording-start tone apply checkpoint."""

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
DATE = "2026-12-22"
NAME = "ToneGrid source adoption — catalog-validated browser recording-start tone apply"
IMPLEMENTATION_COMMIT = "0e2c1dc4bb4669ffd505248107540eab36bdc3ee"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SNAPSHOT_NAME = "ToneGrid source adoption — privacy-safe browser recording-start tone snapshot"
SNAPSHOT_COMMIT = "79890d1b61fe2663c0b7cb195b9c5f3263632ec3"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}"

STATUS = (
    f"The catalog-validated browser recording-start tone apply action is published "
    f"in {IMPLEMENTATION_COMMIT}. Imported take audio stays inert until the user "
    "explicitly applies the supported tone subset. Exact browser catalog ID, "
    "version, slot count, scene schema, and strict supported fields are validated "
    "before the action is exposed. Apply uses the existing scene transition; a "
    "mismatch leaves the active route and capture unchanged. HeadlessChrome 151 "
    "with local Guitar-TECHS stereo DI verifies the same Worklet remains active "
    "and capture continues, with RMS changing from 0.194666 to 0.041494. The "
    "feature adds 0 DSP stages, 0 WASM bytes, and 0 in-chain PCM conversions. "
    "It does not restore NAM/Cabinet assets, calibration, controller bindings, or "
    "the complete graph required to guarantee full take re-rendering."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public main {TONEGRID_REVISION}; this is an independent "
        "browser-only apply action for Multifx's supported recording-start subset."
    ),
    "feature": (
        "Allow an imported recording-start tone snapshot to explicitly apply only "
        "the browser scene fields supported by the exact current effect catalog."
    ),
    "category": "browser RECORD snapshot application",
    "documented_controls": (
        "The pinned ToneGrid main has RECORD/session/tone state. Multifx's browser "
        "snapshot apply is project-authored and does not claim the ToneGrid file "
        "format, full graph restoration, or DSP/sound parity."
    ),
    "project_controls": (
        "An imported four-file take remains inert until the user explicitly clicks "
        "Apply supported start tone. The bounded parser requires the exact current "
        "browser effect-catalog ID/version/slot count and scene schema, rejects "
        "unknown fields, and projects only serialized browser scene settings. "
        "Application reuses the existing frame-boundary scene transition. NAM and "
        "Cabinet model/IR assets, device calibration, and controller bindings are "
        "excluded. The subset cannot reconstruct every source graph dependency or "
        "guarantee a full re-render of the recorded take."
    ),
    "verification": {
        "schema_tests": (
            "`make -s test-session-recorder-codec` passes 32 recorder, manifest, "
            "session, and snapshot tests. Snapshot cases cover exact catalog ID, "
            "version and slot count, scene version, unknown-field rejection, and "
            "inconsistent capture metadata."
        ),
        "browser_worklet": (
            "`make -s web-test-session-recorder-cached` passes HeadlessChrome 151 "
            "with local 48 kHz stereo Guitar-TECHS DI. The supported subset stays "
            "inert before the click. Applying it keeps the same Worklet and live "
            "capture running; output RMS changes from 0.194666 to 0.041494 and the "
            "boundary-window RMS is 0.166604. A mismatched catalog version imports "
            "the audio pair but reports the snapshot unsupported, exposes no apply "
            "action, and preserves the active route while capture continues."
        ),
        "resources_and_boundary": (
            "The browser replay reports 0 added DSP stages, 0 added WASM bytes, and "
            "0 PCM conversions inside the effect chain. Apply reuses the existing "
            "scene path and adds no new audio buffer or graph stage. Control-path "
            "validation CPU and peak browser heap are unmeasured; target-device "
            "timing and physical endpoint checks remain manual."
        ),
        "documentation": (
            "README.md and IMPLEMENTATION_CHECKLIST.md describe exact catalog "
            "validation, explicit apply, excluded state, browser verification, and "
            "the full-restore limitation. The docs validator passes 325 source "
            "requirements / 354 rows."
        ),
    },
    "remaining": [
        "Full graph reconstruction and a guarantee of deterministic take re-rendering remain open.",
        "Equivalent recording-start snapshot application in Windows, Linux, and Android remains open.",
        "Control-path validation CPU, peak JavaScript/Blob heap, physical endpoints, and target-device timing remain unmeasured or manual.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
            f"{SOURCE_BASE}/README.md",
            f"{SOURCE_BASE}/Source/Modules/Record/RecordController.cpp",
            f"{SOURCE_BASE}/Source/Modules/Record/Model/RecordSession.h",
        ]
    },
    "source_urls": [
        f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
        f"{SOURCE_BASE}/README.md",
        f"{SOURCE_BASE}/Source/Modules/Record/RecordController.cpp",
        f"{SOURCE_BASE}/Source/Modules/Record/Model/RecordSession.h",
    ],
    "qualification": (
        "This is a strict, bounded user-triggered apply of the serialized browser "
        "scene subset, not a full restorable project or complete ToneGrid workflow. "
        "No ToneGrid code, licensed content, captures, models, presets, or assets "
        "are copied."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": STATUS,
}


def find_prior(state: dict[str, object]) -> None:
    checkpoints = state.get("completed_checkpoints")
    if not isinstance(checkpoints, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [item for item in checkpoints if item.get("name") == SNAPSHOT_NAME]
    if len(matches) != 1 or matches[0].get("implementation_commit") != SNAPSHOT_COMMIT:
        raise ValueError("published browser tone snapshot checkpoint is missing or changed")
    if not any(TONEGRID_REVISION in url for url in matches[0].get("source_urls", [])):
        raise ValueError("browser tone snapshot source pin changed; re-audit before recording")


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    checkpoints = state.get("completed_checkpoints")
    if not isinstance(checkpoints, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [item for item in checkpoints if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate browser tone apply checkpoints found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing browser tone apply checkpoint differs; inspect it")
    return matches[0]


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    find_prior(source)
    existing = matching_record(source)
    if existing is not None:
        return copy.deepcopy(source)
    queue = source.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("independent research queue changed; inspect before recording")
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
        cwd=ROOT, check=True, capture_output=True,
    )


def write_atomic(content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=STATE_PATH.parent,
        prefix=".research-state-tone-apply-", suffix=".tmp", delete=False,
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
            raise ValueError("published browser tone apply is not recorded")
        print(
            "Verified browser recording-start tone apply checkpoint; "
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
        print("Browser tone apply checkpoint is already applied; no state changed.")
    else:
        write_atomic(json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded browser tone apply implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
