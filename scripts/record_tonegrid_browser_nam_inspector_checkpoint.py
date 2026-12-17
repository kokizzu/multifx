#!/usr/bin/env python3
"""Record the published browser-local NAM metadata-inspector checkpoint."""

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
DATE = "2026-12-17"
NAME = "ToneGrid source adoption — browser-local NAM metadata inspector"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
IMPLEMENTATION_COMMIT = "2a206204f80ba23f35f988ee04bac71919f77afa"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_URL = f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}"
NAM_FORMAT_URL = "https://neural-amp-modeler.readthedocs.io/en/latest/model-file.html"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
PENDING = (
    "Integrate user-supplied NAM into browser/WASM, including bounded in-memory inspection and any playback route only after a measured A2 prototype. Keep parsing, model setup, prewarm, and graph retirement off the render callback; prove no-gap switching, allocations, latency, CPU, memory, and safe model provenance within the browser memory cap."
)
UPDATED_PENDING = (
    "Integrate user-supplied NAM playback into browser/WASM only after a measured A2 prototype; the bounded metadata-only inspector is published in a separate Web Worker. For playback, keep model setup, prewarm, and graph retirement off the AudioWorklet render callback; prove no-gap switching, allocations, latency, CPU, memory, and safe model provenance within the browser memory cap."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source crosswalk pinned at {TONEGRID_REVISION}; NAM "
        "format behavior is separately checked against the NAM model-file documentation."
    ),
    "feature": (
        "Add an explicit, browser-local metadata inspection step for a "
        "user-selected NAM JSON file, isolated from the guitar AudioWorklet."
    ),
    "category": "NAM browser import safety and provenance",
    "documented_controls": (
        "NAM files expose version, architecture, config, weights, optional "
        "sample_rate, descriptive metadata, and an optional weights_hash claim. "
        "Missing sample_rate is treated as an assumed 48 kHz value by the format."
    ),
    "project_controls": (
        "The separate inspector page requires an explicit Inspect click, reads "
        "the local File in a dedicated Web Worker, and uses a separate Emscripten "
        "7.0.0 module. The file limit is 16 MiB; parser limits are 750,000 weights, "
        "1,000,000 JSON values, depth 32, 256 members per object, 128-byte keys, "
        "and 2,048-byte strings. Duplicate keys and malformed input are rejected. "
        "It reports exact-file SHA-256, keeps unknown architectures unknown, and "
        "labels an absent sample rate as assumed. A weights_hash is reported as "
        "a claim; recognized encoding is not recomputed against model weights."
    ),
    "verification": {
        "browser": (
            "make -s web-test-nam-inspector builds 14,116 JS bytes and 190,579 "
            "WASM bytes, then passes HeadlessChrome real file selection and the "
            "explicit Inspect button. Coverage includes pre-read 16 MiB rejection, "
            "exact-file SHA-256, recognized-but-unverified weights_hash wording, "
            "literal metadata rendering, duplicate/malformed JSON rejection, "
            "unknown architecture and assumed 48 kHz labels, and zero external "
            "requests, AudioContext/device calls, storage writes, or chain changes. "
            "A tiny fixture uses 16.0 MiB of the inspector's 32 MiB maximum WASM "
            "linear memory."
        ),
        "native": (
            "make -s test-nam-model-inspector passes 1/1 native parser tests for "
            "required fields, malformed JSON/UTF-8, duplicate keys, metadata, "
            "weight/rate bounds, unknown architectures, assumed sample rate, "
            "optional weights_hash claims, resource limits, and SHA-256 vectors."
        ),
        "shared_browser_runner": (
            "make -s web-test-jam-fretboard passes after extending the browser "
            "runner for ordered local file-input steps."
        ),
        "documentation": (
            "make -s test-docs verifies 326 source requirements / 354 tracked rows; "
            "git diff --check passes."
        ),
        "performance_and_resources": (
            "The page and worker are outside the AudioWorklet, so incremental "
            "DSP callback CPU is 0% and audio-buffer bytes added are 0 B. The "
            "inspector WASM module starts at 16 MiB and is capped at 32 MiB; its "
            "reported linear memory excludes the browser File/ArrayBuffer and "
            "other process memory. Import CPU and total browser-process peak heap "
            "are not profiled. No audio conversion or effect stage is added."
        ),
        "platforms": (
            "Browser verification ran on HeadlessChrome in Linux. The page uses "
            "standard Web Worker/WebAssembly APIs, but Windows and Android browser "
            "runs and physical-device/listening checks remain manual."
        ),
    },
    "remaining": [
        "Implement supported user-supplied NAM playback with actual content-hash verification, explicit architecture/version/sample-rate support, off-callback load/prewarm, provenance, and native/browser/Windows automated resource measurements.",
        "Complete the 13-slot graph, production preset/scene persistence, and tested no-gap graph loading with tail, overlap CPU, and overlap memory coverage.",
    ],
    "official_source": {"urls": [TONEGRID_URL, NAM_FORMAT_URL]},
    "source_urls": [TONEGRID_URL, NAM_FORMAT_URL],
    "qualification": (
        "This is a metadata-only import aid, not NAM inference, playback, "
        "architecture compatibility, or ToneGrid application parity. A full-file "
        "SHA-256 identifies the exact selected bytes; an optional weights_hash "
        "claim is not verified against architecture-aware weight content. No "
        "ToneGrid code, captures, IRs, presets, artwork, or lesson media is copied "
        "or bundled. The implementation commit contains no workflow changes."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Browser metadata-inspector implementation/docs commit {IMPLEMENTATION_COMMIT} "
        "is published and freshly verified on origin/main. Native parser, browser "
        "file-selection, shared-browser-runner, docs, and whitespace checks pass. "
        "Browser NAM execution, supported model compatibility, gapless graph "
        "loading, and platform/device checks remain open."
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
    found = [item for item in records(state) if item.get("name") == ROADMAP_NAME]
    if len(found) != 1:
        raise ValueError("expected exactly one ToneGrid full-source roadmap")
    return found[0]


def has_matching_record(state: dict[str, object]) -> bool:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate browser NAM inspector checkpoint records found")
    if not matches:
        return False
    if matches[0] != RECORD:
        raise ValueError("existing browser NAM inspector record differs; inspect it")
    current_roadmap = roadmap(state)
    remaining = current_roadmap.get("remaining")
    verification = current_roadmap.get("verification")
    if (
        not isinstance(remaining, list)
        or PENDING in remaining
        or remaining.count(UPDATED_PENDING) != 1
        or not isinstance(verification, dict)
        or verification.get("browser_nam_metadata_inspector") != RECORD["status"]
    ):
        raise ValueError("ToneGrid browser NAM roadmap update is incomplete or changed")
    return True


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    for key in ("current_checkpoint", "latest_audit"):
        value = source.get(key)
        if not isinstance(value, dict) or value.get("name") != CURRENT_CHECKPOINT:
            raise ValueError(f"{key} changed; preserve its independent cursor")
    queue = source.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    if has_matching_record(source):
        return copy.deepcopy(source)

    current_roadmap = roadmap(source)
    remaining = current_roadmap.get("remaining")
    verification = current_roadmap.get("verification")
    if not isinstance(remaining, list) or remaining.count(PENDING) != 1:
        raise ValueError("the pending NAM browser inspection entry changed")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")

    result = copy.deepcopy(source)
    updated_roadmap = roadmap(result)
    updated_roadmap["remaining"] = [
        UPDATED_PENDING if item == PENDING else item
        for item in updated_roadmap["remaining"]
    ]
    updated_roadmap["verification"]["browser_nam_metadata_inspector"] = RECORD["status"]
    result["updated"] = DATE
    records(result).insert(0, copy.deepcopy(RECORD))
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
        raise ValueError("published browser NAM inspector checkpoint is not recorded")
    print(
        "Verified published browser NAM inspector record; "
        f"completed={len(records(state))}, queue={len(state['next_research'])}, "
        "independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if action == "verify":
        verify_state()
        return 0
    if has_matching_record(state):
        print("Browser NAM inspector checkpoint is already applied; no state changed.")
        return 0
    updated = build_updated_state(state)
    if action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            "will append one browser NAM inspector checkpoint "
            f"({len(records(state))} -> {len(records(updated))})"
        )
        print("will replace only the roadmap's metadata-inspection wording")
        print("will preserve both independent cursors and all 19 queued research items")
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded browser NAM inspector commit {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
