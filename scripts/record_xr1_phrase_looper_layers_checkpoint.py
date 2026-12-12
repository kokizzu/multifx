#!/usr/bin/env python3
"""Plan, apply, or verify the XR1-inspired Phrase Looper layer ledger update."""

from __future__ import annotations

import copy
import json
import os
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
BASE_NAME = "XRecer XR1 Loop Files — bounded project Phrase Looper WAV slots"
CHECKPOINT_NAME = "XRecer XR1 Loop Files — Phrase Looper saved-file layering"
IMPLEMENTATION_COMMIT = "314ba1828d5653bcfbb8c74d4af103ab18815770"
SOURCE_URLS = [
    "https://wiki.xrecer.com/docs/looper/index.html",
    "https://wiki.xrecer.com/docs/fx-chain/index.html",
    "https://www.xrecer.com/pages/faq",
]


def load_state() -> dict[str, object]:
    return json.loads(STATE_PATH.read_text(encoding="utf-8"))


def update_state(state: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(state)
    current = result.get("current_checkpoint", {})
    latest = result.get("latest_audit", {})
    completed = result.get("completed_checkpoints", [])
    queued = result.get("next_research", [])
    active = result.get("active_goal_checkpoints", [])
    if current.get("name") == CHECKPOINT_NAME and latest.get("name") == CHECKPOINT_NAME:
        verify_state(result)
        return result
    if current.get("name") != BASE_NAME or latest.get("name") != BASE_NAME:
        raise SystemExit("current research item changed; inspect before applying")
    if not isinstance(completed, list) or completed[-1].get("name") != BASE_NAME:
        raise SystemExit("last completed item changed; inspect before applying")
    if not isinstance(queued, list) or len(queued) != 19:
        raise SystemExit("expected to preserve all 19 queued research items")
    if not isinstance(active, list):
        raise SystemExit("active goal checkpoint list is invalid")

    old_current = copy.deepcopy(current)
    audit = copy.deepcopy(latest)
    audit.update(
        {
            "name": CHECKPOINT_NAME,
            "date": "2026-12-13",
            "device": "XRecer XR1; installed firmware and actual Loop File encoding/channel layout unknown.",
            "feature": "Up to four project-authored saved WAV layers for existing Phrase Looper ID 60; no additional picker row or active-model-count change.",
            "category": "Loop & performance",
            "picker_index": 60,
            "display_number": 61,
            "project_controls": (
                "Eight project-authored IEEE float32 WAV slots remain mono/stereo, 8–192 kHz, "
                "1–192,000 frames, with exact processor-rate/channel matching and no resampling. "
                "The stopped Phrase Looper can stage up to four distinct saved-file layers alongside "
                "one optional recorded/base loop. Layers restart at frame zero on ordinary Play, "
                "wrap independently, and use 1/sqrt(N) layer normalization. Native/Windows files "
                "are prepared before playback; browser transfers at most 1,024 samples per AudioWorklet "
                "callback. This does not claim XR1 file compatibility, preset linkage, or its four-minute capacity."
            ),
            "status": (
                f"Implementation/docs commit {IMPLEMENTATION_COMMIT} is verified on upstream origin/main "
                "at zero ahead/behind. Native, HeadlessChrome/WASM local-guitar, portable Windows processor, "
                "MinGW, documentation, and diff checks pass. Browser base Load Slot still uses the earlier "
                "whole-file transfer path; physical-device glitch-free staging remains unverified."
            ),
            "verification": {
                "native": (
                    "make -s test-phrase-looper passes slot and core tests, including maximum stereo capacity, "
                    "layer bounds, exact rate/channel checks, incremental transfer, host-vector adoption, "
                    "invalid-sample sanitization, additive base mixing, independent wrap, four-layer acceptance, "
                    "fifth-layer rejection, removal, and zero callback allocations. Latest 10,000-callback "
                    "max-size test at 48 kHz stereo/128 frames reports base/active/added memory "
                    "3,072,288/9,216,544/6,144,256 B; p95 callback-budget use 0.001125%/0.082125%, "
                    "with zero deadline misses."
                ),
                "browser": (
                    "make -s web-test-phrase-looper passes in HeadlessChrome 151 using prerecorded Guitar-TECHS DI; "
                    "maximum-size layers play alone and together, two-layer RMS ratio is near sqrt(2), four layers "
                    "are accepted, a fifth is rejected, and removal releases sample buffers. Each maximum stereo "
                    "WAV is 1,536,044 B; transfer copies at most 1,024 samples/4 KiB per callback over 375 callbacks. "
                    "First/second stage took 992.7/997.3 ms end-to-end. Worklet timer falls back to 1 ms; measured "
                    "chunk maximum was 1 ms and one-time allocation 0/2 ms, which does not prove glitch-free playback."
                ),
                "windows": (
                    "make -s test-windows-phrase-looper passes 5,000 portable WASAPI processor callbacks with four "
                    "maximum-size layers, zero deadline misses, and zero callback allocations. Base/active/added "
                    "memory is 3,072,288/9,216,544/6,144,256 B; p95 callback-budget use 0.0199%/0.1016%, "
                    "layered maximum 0.9687%. Physical Windows endpoint playback remains untested."
                ),
                "windows_cross_build": "make -s windows-cross-build succeeds, including the updated Windows live host.",
                "performance": (
                    "On AMD Ryzen 9 5950X Release at 48 kHz stereo/128 frames (2.666667 ms budget), the native "
                    "10,000-callback test measured 0.082125% p95 with four full-size layers versus 0.001125% base, "
                    "zero misses, and zero allocations. A separate 5,000-callback portable Windows processor run "
                    "measured 0.1016% p95 and 0.9687% maximum with four layers, zero misses, and zero allocations. "
                    "Browser transfer is chunk-bounded but timer precision is only 1 ms. These are desktop/test-host "
                    "results, not Android/Linux/Windows target-device guarantees."
                ),
                "memory_latency": (
                    "Four maximum stereo layers add 6,144,000 sample bytes plus 256 B metadata in the 64-bit native "
                    "build; the portable WASAPI memory delta is 6,144,256 B. Browser measurements show 144 B fixed "
                    "array metadata for two maximum-size layers. A layer's transferred 1,536,044-byte WAV and "
                    "1,536,000-byte destination coexist during staging. Steady-state processing adds no allocations "
                    "or fixed latency."
                ),
                "documentation": (
                    "README.md, brand/XRECER.md, EFFECTS_MATRIX.md, FLAGSHIP_EFFECT_COMPARISON.md, "
                    "IMPLEMENTATION_CHECKLIST.md, and LATENCY_AND_QUALITY.md are synchronized. make -s test-docs "
                    "passes 330 source requirements/353 tracked rows; make -s research-verify, jq empty research-state.json, "
                    "and git diff --check pass after this ledger update."
                ),
            },
            "remaining": [
                "The browser base Load Slot route still performs its earlier whole-file copy; bound and test its scheduling separately.",
                "Physical-device listening for glitches during maximum-size browser staging, physical Windows endpoint playback, and sustained Android/Linux/Windows timing remain manual.",
                "XR1 Loop File encoding, channel layout, preset linkage, four-minute project support, and installed firmware remain unspecified; no XR1 file/DSP/latency/sound parity is claimed.",
            ],
            "qualification": (
                "Project-authored local WAV persistence and up to four simultaneous saved-file accompaniment layers for "
                "Phrase Looper ID 60. The browser timer is 1 ms-quantized; full-size base-slot transfer remains unbounded. "
                "Do not transfer project format, limits, resource measurements, or behavior to XR1. Manual revision is "
                "not installed-firmware evidence. No new active model or picker row was added."
            ),
        }
    )
    current = {
        "name": CHECKPOINT_NAME,
        "date": "2026-12-13",
        "category": "Loop & performance",
        "picker_index": 60,
        "display_number": 61,
        "status": audit["status"],
    }
    result["previous_checkpoint"] = old_current
    result["current_checkpoint"] = current
    result["latest_audit"] = audit
    result["completed_checkpoints"].append(copy.deepcopy(audit))
    result["previous_checkpoint_commit"] = IMPLEMENTATION_COMMIT
    result["continuation_cursor"] = {
        "task": "Flagship effects implementation and capability audit",
        "next_device": "XRecer XR1",
        "next_feature": (
            "Bound and test the browser Phrase Looper base Load Slot whole-file transfer path, then continue the next "
            "distinct exact-model XR1 capability/effect gap. Measure callback timing, temporary memory, and allocations; "
            "keep XR1 file format, channel behavior, installed firmware, and four-minute capacity unknown unless documented."
        ),
        "qualification": (
            "The published project WAV slot implementation supports one optional base loop plus up to four saved-file "
            "layers. Browser layer transfer uses 1,024-sample chunks, but its worklet timer is 1 ms-quantized and the "
            "base-slot load remains a whole-file copy. Preserve the independent expression-volume, footswitch-display, "
            "capability, general-research, and manual-check queues."
        ),
    }
    active_matches = [
        item for item in result["active_goal_checkpoints"]
        if item.get("name") == BASE_NAME
    ]
    if len(active_matches) != 1:
        raise SystemExit("expected exactly one matching active goal checkpoint")
    active_matches[0]["status"] = audit["status"]
    active_matches[0]["remaining"] = copy.deepcopy(audit["remaining"])
    result["updated"] = "2026-12-13"
    if [source.get("url") for source in audit.get("official_sources", [])] != SOURCE_URLS:
        raise SystemExit("official XR1 source list changed; review before updating")
    return result


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint", {}).get("name") != CHECKPOINT_NAME:
        raise SystemExit("current checkpoint was not updated")
    if state.get("latest_audit", {}).get("name") != CHECKPOINT_NAME:
        raise SystemExit("latest audit was not updated")
    if state.get("previous_checkpoint_commit") != IMPLEMENTATION_COMMIT:
        raise SystemExit("implementation commit does not match the ledger")
    completed = state.get("completed_checkpoints", [])
    if len(completed) != 217 or completed[-1].get("name") != CHECKPOINT_NAME:
        raise SystemExit("completed checkpoint history is inconsistent")
    if len(state.get("next_research", [])) != 19:
        raise SystemExit("the independent 19-item research queue changed")
    if [source.get("url") for source in state["latest_audit"].get("official_sources", [])] != SOURCE_URLS:
        raise SystemExit("official XR1 sources were not preserved")


def write_atomically(state: dict[str, object]) -> None:
    temporary_path: str | None = None
    try:
        descriptor, temporary_path = tempfile.mkstemp(
            prefix=".research-state.xr1-layers.", suffix=".tmp", dir=ROOT
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            json.dump(state, output, ensure_ascii=False, indent=2)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
        json.loads(Path(temporary_path).read_text(encoding="utf-8"))
        os.replace(temporary_path, STATE_PATH)
    finally:
        if temporary_path and os.path.exists(temporary_path):
            os.unlink(temporary_path)


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in {"plan", "apply", "verify"}:
        raise SystemExit("usage: make plan-xr1-phrase-looper-layers-ledger | apply-xr1-phrase-looper-layers-ledger | verify-xr1-phrase-looper-layers-ledger")
    mode = sys.argv[1]
    state = load_state()
    if mode == "plan":
        updated = update_state(state)
        print(f"Current: {state['current_checkpoint']['name']}")
        print(f"Planned: {updated['current_checkpoint']['name']}")
        print(f"Implementation commit: {IMPLEMENTATION_COMMIT}")
        print(f"Completed checkpoints: {len(state['completed_checkpoints'])} -> {len(updated['completed_checkpoints'])}")
        print(f"Queued research items preserved: {len(state['next_research'])}")
        print("Files to update: research-state.json only")
        return
    if mode == "verify":
        verify_state(state)
        print("XR1 Phrase Looper layer ledger verified; all 19 queued research items remain.")
        return
    updated = update_state(state)
    write_atomically(updated)
    verify_state(load_state())
    print("Updated and verified research-state.json for the published XR1 Phrase Looper layer checkpoint.")


if __name__ == "__main__":
    main()
