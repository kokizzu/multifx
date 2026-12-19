#!/usr/bin/env python3
"""Append a guarded ToneGrid NAM A2 Full/Lite implementation checkpoint."""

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
DATE = "2026-12-20"
NAME = "ToneGrid NAM A2 Full/Lite quality implementation"
IMPLEMENTATION_COMMIT = "40c46e04542e8709ca4301be81ea3d345649c8e4"
TONEGRID_COMMIT = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"
PREVIOUS_CHECKPOINT_COMMIT = "39bb5fc6907b1f3f40512536245b3be86ab57462"

ROADMAP_OLD_NAM_ITEM = (
    "Complete cross-host NAM preset/library integration: native, Windows, and "
    "Linux saved graphs resolve supported user assets under canonical roots, "
    "and browser IndexedDB can persist exact-hash A2 attachments for its "
    "supported native-v2–v8 subset. Full graph editing, broader model-shape "
    "coverage, post-import edit persistence, asset-copy/portable packaging, "
    "safe live replacement, Android integration, and cross-host library parity "
    "remain incomplete. Keep loading/retirement off callback and measure "
    "overlap memory/CPU and no-gap transitions."
)
ROADMAP_NEW_NAM_ITEM = ROADMAP_OLD_NAM_ITEM + (
    " Native preset NAM stage v2 now persists Full/Lite for compatible "
    "SlimmableModel A2 files by exact AssetRef SHA-256 and applies the choice "
    "before prewarm; the browser/WASM selector and preset round-trip remain open."
)
ROADMAP_STATUS_SUFFIX = (
    " Project-authored NAM A2 Full/Lite selection is published in "
    f"{IMPLEMENTATION_COMMIT}: Full is the default, compatible SlimmableModel "
    "choices are applied before prewarm and persisted by exact asset hash, and "
    "A1/non-slimmable models remain unchanged. One local Guitar-TECHS desktop "
    "run measured Lite p95 at 1.0658% versus Full 5.9721% of a 2.667 ms callback "
    "budget with zero misses; the 59,116 B reported memory lower bound is "
    "unchanged. Browser UI/preset support and the Cabinet IR library remain open."
)

SOURCE_URLS = [
    f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_COMMIT}",
    f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_COMMIT}/Source/NamQuality.h",
    f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_COMMIT}/Source/NamAmp.h",
    f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_COMMIT}/Source/App/PresetLoadingHost.inl",
]

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "NAM model quality selection",
    "source_revision": {
        "branch": "main",
        "commit": TONEGRID_COMMIT,
        "tree": TONEGRID_TREE,
        "verified_at": "2026-12-19",
    },
    "feature": (
        "Implement project-authored Full/Lite selection for compatible NAM A2 "
        "SlimmableModel files, with strict exact-model identity persistence."
    ),
    "project_controls": {
        "default": "Full",
        "scope": (
            "The runtime calls the Core size selector only when the loaded model "
            "implements nam::SlimmableModel. A1 and non-slimmable A2 models are "
            "unchanged."
        ),
        "application_point": (
            "The selection runs on the control thread after reset and before "
            "prewarm/publication; no size change runs in the audio callback."
        ),
        "persistence": (
            "Native preset NAM stage v2 stores model_quality and a lowercase "
            "whole-file model_quality_sha256 equal to the exact nam_model "
            "AssetRef digest. Legacy stage v1 defaults to Full."
        ),
    },
    "verification": {
        "native": (
            "make -s test-nam-model-runtime test-preset-document "
            "test-preset-graph-runtime passes. Tests cover Full default, Lite "
            "selection, missing/mismatched identity rejection, native preset "
            "round-trip, A1 rejection, and unchanged non-slimmable A2 output."
        ),
        "windows": (
            "make -s windows-cross-build completes all 147 MinGW targets. This "
            "is a compile check, not physical WASAPI playback."
        ),
        "performance_and_memory": (
            "AMD Ryzen 9 5950X Release; vendored A2 SlimmableContainer example; "
            "local prerecorded Guitar-TECHS stereo DI; 48 kHz stereo/128-frame "
            "callbacks; 2.6667 ms budget; 1,000 warm-up and 5,000 measured "
            "callbacks in separate Full and Lite processes. Full p50/p95/p99/"
            "p99.9/max is 5.1125/5.9721/6.2124/7.6619/7.8981%, with 0/5,000 "
            "misses; Lite is 1.0140/1.0658/1.3767/1.6553/3.3886%, with 0/5,000 "
            "misses. Lite p95 is about 82% lower in this run. Both have 56,068 B "
            "weight payload and 59,116 B reported memory lower bound. RSS rises "
            "3,653,632 B Full and 3,686,400 B Lite, including Core/runtime "
            "overhead; no memory saving is claimed. Host-load metadata was not "
            "captured, and one desktop run is not a device guarantee."
        ),
        "audio_boundary": (
            "The quality option changes model computation before publication; "
            "both modes use the existing Float32 graph, endpoint-only input and "
            "output conversion, no extra audio buffer, and no fixed latency."
        ),
        "browser": (
            "Browser/WASM Full/Lite selection and browser preset serialization "
            "are not implemented. No browser parity is claimed."
        ),
    },
    "remaining": [
        "Expose the identity-bound Full/Lite selection in browser/WASM UI and "
        "supported preset import/export while preserving Full for legacy data.",
        "Implement the separate bounded persistent Cabinet IR user/factory "
        "library workflow; the generic IR importer is not that library.",
    ],
    "official_sources": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "qualification": (
        "This is a project-authored use of the supported NAM Core "
        "SlimmableModel interface, not copied ToneGrid code or DSP/sound parity. "
        "The performance comparison is one local desktop A2 model run. The "
        "reported memory lower bound is unchanged and process RSS includes "
        "Core/runtime allocations. The pinned source and bundled media retain "
        "their separate licensing and content terms."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Implemented and published as {IMPLEMENTATION_COMMIT}. Native runtime, "
        "preset/document/graph tests and the 147-target MinGW build pass; "
        "benchmark results and browser/Cabinet-library gaps are recorded above."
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


def records(state: dict[str, object]) -> list[dict[str, object]]:
    value = state.get("completed_checkpoints")
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return value


def roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [item for item in records(state) if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid full-source roadmap")
    return matches[0]


def validate_independent_state(state: dict[str, object]) -> None:
    for key in ("current_checkpoint", "latest_audit"):
        value = state.get(key)
        if not isinstance(value, dict) or value.get("name") != CURRENT_CHECKPOINT:
            raise ValueError(f"independent {key} changed; inspect before applying")
    if state.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("independent previous checkpoint changed")
    if not isinstance(state.get("next_research"), list) or len(state["next_research"]) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    inventory = roadmap(state).get("source_inventory")
    if not isinstance(inventory, dict) or inventory.get("revision") != TONEGRID_COMMIT:
        raise ValueError("pinned ToneGrid source revision changed")
    if inventory.get("tree") != TONEGRID_TREE:
        raise ValueError("pinned ToneGrid source tree changed")


def has_matching_record(state: dict[str, object]) -> bool:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate NAM A2 Full/Lite implementation records found")
    if not matches:
        return False
    if matches[0] != RECORD:
        raise ValueError("existing NAM A2 Full/Lite record differs; inspect it")
    current_roadmap = roadmap(state)
    remaining = current_roadmap.get("remaining")
    verification = current_roadmap.get("verification")
    if (
        not isinstance(remaining, list)
        or ROADMAP_NEW_NAM_ITEM not in remaining
        or ROADMAP_OLD_NAM_ITEM in remaining
        or not isinstance(current_roadmap.get("status"), str)
        or not current_roadmap["status"].endswith(ROADMAP_STATUS_SUFFIX)
        or not isinstance(verification, dict)
        or verification.get("nam_a2_full_lite_selection") != RECORD["status"]
    ):
        raise ValueError("NAM quality roadmap update is incomplete or changed")
    return True


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_independent_state(source)
    if has_matching_record(source):
        return copy.deepcopy(source)
    current_roadmap = roadmap(source)
    remaining = current_roadmap.get("remaining")
    verification = current_roadmap.get("verification")
    if not isinstance(remaining, list) or remaining.count(ROADMAP_OLD_NAM_ITEM) != 1:
        raise ValueError("the NAM cross-host roadmap item changed")
    if not isinstance(verification, dict):
        raise ValueError("roadmap verification must remain an object")
    old_status = current_roadmap.get("status")
    if not isinstance(old_status, str) or old_status.endswith(ROADMAP_STATUS_SUFFIX):
        raise ValueError("roadmap status changed; inspect before appending")

    result = copy.deepcopy(source)
    updated_roadmap = roadmap(result)
    updated_roadmap["remaining"] = [
        ROADMAP_NEW_NAM_ITEM if item == ROADMAP_OLD_NAM_ITEM else item
        for item in updated_roadmap["remaining"]
    ]
    updated_roadmap["status"] = old_status + ROADMAP_STATUS_SUFFIX
    updated_roadmap["verification"]["nam_a2_full_lite_selection"] = RECORD["status"]
    result["updated"] = DATE
    records(result).insert(0, copy.deepcopy(RECORD))
    if not has_matching_record(result):
        raise ValueError("the implementation checkpoint failed post-build validation")
    return result


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    if not has_matching_record(state):
        raise ValueError("NAM A2 Full/Lite implementation record has not been applied")
    print(
        "Verified published NAM A2 Full/Lite record; "
        f"completed={len(records(state))}, queue={len(state['next_research'])}, "
        "independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    if action == "verify":
        verify_state()
        return 0
    if has_matching_record(state):
        print("NAM A2 Full/Lite implementation record is already applied; no state changed.")
        return 0
    updated = build_updated_state(state)
    if action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(f"will append one implementation checkpoint ({len(records(state))} -> {len(records(updated))})")
        print("will update only the NAM roadmap item/status/verification; independent cursors and all 19 queued items remain unchanged")
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Appended NAM A2 Full/Lite implementation record for {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
