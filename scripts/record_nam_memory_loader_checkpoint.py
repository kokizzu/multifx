#!/usr/bin/env python3
"""Record the published bounded in-memory NAM A2 loader checkpoint."""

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
NAME = "NAM A2 bounded in-memory document loader"
IMPLEMENTATION_COMMIT = "f076c3faf57ec1985152c580c90c2be4f1ce650f"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
CONTINUATION_DEVICE = "Line 6 Helix Stadium XL"
CAPABILITY_DEVICE = "Fractal FM9 Mark II Turbo"
TONEGRID_PIN_RECORD = "ToneGrid full-source adoption status reconciliation"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
NAM_CORE_REVISION = "c52bc01c510fefeb466b674a6f4441719f690177"
NAM_FORMAT_URL = "https://neural-amp-modeler.readthedocs.io/en/latest/model-file.html"
PROJECT_COMMIT_URL = (
    f"https://github.com/kokizzu/multifx/commit/{IMPLEMENTATION_COMMIT}"
)
NAM_CORE_URL = (
    f"https://github.com/sdatkinson/NeuralAmpModelerCore/tree/{NAM_CORE_REVISION}"
)
TONEGRID_URL = (
    f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}"
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": "Standalone native NAM A2 runtime; no physical device was measured.",
    "feature": (
        "Add bounded, owned in-memory A2 document loading through "
        "NamAmpModel::load_document()."
    ),
    "category": "NAM model loading",
    "documented_controls": (
        "This is an implementation checkpoint, not a new pedal control or a "
        "ToneGrid behavior claim. Existing NAM architecture, sample-rate, and "
        "optional weights_hash qualifications continue to apply."
    ),
    "project_controls": (
        "NamAmpModel::load_document() takes ownership of a serialized document "
        "and uses the same bounded inspection and architecture-aware "
        "weights_hash validation as file loading. The file loader delegates to "
        "the in-memory loader after bounded reading. No preset graph, browser "
        "playback, Windows live route, picker, or active-model membership is "
        "added by this checkpoint."
    ),
    "verification": {
        "runtime": (
            "make -s test-nam-model-runtime passes. With the bundled upstream "
            "NAM Core A2 example and local Guitar-TECHS prerecorded DI, "
            "file-backed and in-memory output is bit-for-bit equal for 4,096 "
            "stereo frames. The in-memory path rejects a document over its "
            "configured size limit and rejects a false weights_hash claim."
        ),
        "preset_wasapi_windows": (
            "The published validation run reports the preset graph runtime, "
            "WASAPI preset processor, portable Windows host tests, and Windows "
            "cross-build passing. These are automated processor/build checks; "
            "they do not establish browser/WASM NAM playback or physical "
            "Windows endpoint behavior."
        ),
        "performance": (
            "Release native A2 runtime on 48 kHz stereo, 128-frame callbacks "
            "(2.6667 ms budget), with 1,000 warm-up and 5,000 measured calls: "
            "whole NAM-call p95 budget use was 6.1963% at 0 dB input "
            "compensation and 6.2177% at +6 dB; both runs had 0/5,000 deadline "
            "misses. These are single-run desktop processor-call results, not "
            "incremental DSP-meter readings or device guarantees."
        ),
        "memory": (
            "Reported model-memory lower bound is 58,188 B. Process RSS rose "
            "3,440,640 B at 0 dB and 3,461,120 B at +6 dB during model load; "
            "these process-wide increases include Core/runtime and allocator "
            "overhead and are not exact model size."
        ),
        "open_host_gates": (
            "Host load was not recorded, so these measurements are preliminary "
            "and do not support a stable-device claim. Browser/WASM playback "
            "and NAM-specific no-gap effect/preset/model switching remain open."
        ),
    },
    "remaining": [
        "Integrate bounded in-memory NAM playback in browser/WASM and verify its output, realtime budget, and memory bounds with automated tests.",
        "Integrate NAM into live preset/effect routes and implement automated no-gap model/effect/preset switching with preparation and reclamation off the audio callback.",
        "Measure controlled-host and target-device CPU, memory, latency, and physical audio behavior; current single-run desktop measurements are not device evidence.",
    ],
    "source_revision": {
        "implementation_commit": IMPLEMENTATION_COMMIT,
        "nam_core_commit": NAM_CORE_REVISION,
        "tonegrid_comparison_pin": TONEGRID_REVISION,
    },
    "official_source": {
        "urls": [PROJECT_COMMIT_URL, NAM_CORE_URL, NAM_FORMAT_URL, TONEGRID_URL]
    },
    "source_urls": [PROJECT_COMMIT_URL, NAM_CORE_URL, NAM_FORMAT_URL, TONEGRID_URL],
    "qualification": (
        "This publishes only bounded in-memory loading for the supported native "
        "NAM A2 runtime. It does not complete the broader NAM browser gate or "
        "NAM-specific no-gap switching. Host load was not recorded, and no "
        "stable-device or physical Windows claim is made. The ToneGrid source "
        "revision is retained as a comparison pin; no ToneGrid code, captures, "
        "IRs, presets, artwork, or lesson content is copied or bundled."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Published in {IMPLEMENTATION_COMMIT} on upstream main. Native runtime "
        "equivalence, size/hash rejection, preset/WASAPI/Windows automated "
        "checks, and the stated preliminary desktop measurements are recorded. "
        "Browser/WASM playback, NAM-specific no-gap switching, controlled-host "
        "timings, and physical-device checks remain open."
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
    fetched = git("rev-parse", "FETCH_HEAD")
    if head != git("rev-parse", "origin/main") or head != fetched:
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
    if not isinstance(records, list) or any(
        not isinstance(item, dict) for item in records
    ):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return records


def _validate_independent_state(state: dict[str, object]) -> None:
    current = state.get("current_checkpoint")
    latest = state.get("latest_audit")
    if not isinstance(current, dict) or current.get("name") != CURRENT_CHECKPOINT:
        raise ValueError("current checkpoint changed; inspect before applying")
    if not isinstance(latest, dict) or latest.get("name") != CURRENT_CHECKPOINT:
        raise ValueError("latest audit no longer matches the independent checkpoint")

    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")

    continuation = state.get("continuation_cursor")
    capability = state.get("capability_audit_cursor")
    if not isinstance(continuation, dict) or continuation.get("next_device") != CONTINUATION_DEVICE:
        raise ValueError("the independent continuation cursor changed; inspect first")
    if not isinstance(capability, dict) or capability.get("next_device") != CAPABILITY_DEVICE:
        raise ValueError("the Fractal capability cursor changed; inspect first")

    tonegrid = [
        item for item in _records(state) if item.get("name") == TONEGRID_PIN_RECORD
    ]
    if len(tonegrid) != 1:
        raise ValueError("expected exactly one pinned ToneGrid source record")
    source_revision = tonegrid[0].get("source_revision")
    if (
        not isinstance(source_revision, dict)
        or source_revision.get("commit") != TONEGRID_REVISION
    ):
        raise ValueError("the ToneGrid source pin changed; inspect before applying")


def has_matching_record(state: dict[str, object]) -> bool:
    matches = [item for item in _records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate in-memory NAM loader records found")
    if not matches:
        return False
    if matches[0] != RECORD:
        raise ValueError("existing in-memory NAM loader record differs; inspect it")
    return True


def _assert_only_record_appended(
    before: dict[str, object], after: dict[str, object]
) -> None:
    if before.keys() != after.keys():
        raise ValueError("the checkpoint update changed top-level research-state keys")
    for key in before:
        if key != "completed_checkpoints" and after[key] != before[key]:
            raise ValueError(f"the checkpoint update unexpectedly changed {key}")
    old_records = _records(before)
    new_records = _records(after)
    if len(new_records) != len(old_records) + 1:
        raise ValueError("the update must add exactly one completed checkpoint")
    if not new_records or new_records[0] != RECORD:
        raise ValueError("the new checkpoint must be the newest completed record")
    if new_records[1:] != old_records:
        raise ValueError("an existing completed checkpoint changed or moved")


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    _validate_independent_state(source)
    if has_matching_record(source):
        return copy.deepcopy(source)

    result = copy.deepcopy(source)
    _records(result).insert(0, copy.deepcopy(RECORD))
    _assert_only_record_appended(source, result)
    return result


def write_atomic_if_unchanged(path: Path, before: str, content: str) -> None:
    if path.read_text(encoding="utf-8") != before:
        raise ValueError("research-state.json changed during apply; no update written")
    temporary_path: Path | None = None
    try:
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
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    _validate_independent_state(state)
    if not has_matching_record(state):
        raise ValueError("published in-memory NAM loader record has not been applied")
    print(
        "Verified published in-memory NAM loader record; "
        f"completed={len(_records(state))}, queue={len(state['next_research'])}, "
        "independent cursors and pinned sources preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()

    require_published_implementation()
    original_text = STATE_PATH.read_text(encoding="utf-8")
    state = json.loads(original_text)
    _validate_independent_state(state)
    if args.action == "verify":
        if not has_matching_record(state):
            raise ValueError("published in-memory NAM loader record has not been applied")
        print(
            "Verified published in-memory NAM loader record; "
            f"completed={len(_records(state))}, queue={len(state['next_research'])}, "
            "independent cursors and pinned sources preserved."
        )
        return 0

    if has_matching_record(state):
        print("In-memory NAM loader record is already applied; no state changed.")
        return 0

    updated = build_updated_state(state)
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            "will add exactly one completed checkpoint "
            f"({len(_records(state))} -> {len(_records(updated))})"
        )
        print(
            "all existing checkpoint records, the 19-item queue, both independent "
            "cursors, ToneGrid source pin, prior sources, and qualifications "
            "remain unchanged in content and order"
        )
        print(
            "browser/WASM playback and NAM-specific no-gap switching remain open"
        )
    else:
        write_atomic_if_unchanged(
            STATE_PATH,
            original_text,
            json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Added the NAM A2 loader checkpoint for {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
