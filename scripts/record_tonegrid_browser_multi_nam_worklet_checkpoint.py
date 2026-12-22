#!/usr/bin/env python3
"""Record the production browser two-slot NAM AudioWorklet checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import subprocess

import record_tonegrid_browser_multi_nam_checkpoint as previous


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-22"
NAME = "ToneGrid source adoption — two-slot browser NAM AudioWorklet path"
IMPLEMENTATION_COMMIT = "817f6cea7a6f682778b8bf18f020b4e2b5c6ed60"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
ROADMAP_NAME = previous.ROADMAP_NAME
CURRENT_CHECKPOINT = previous.CURRENT_CHECKPOINT

WORKLET_STATUS = (
    f"The slot-indexed production browser NAM AudioWorklet route is published in "
    f"{IMPLEMENTATION_COMMIT}. `make -s web-test-nam-model-worklet-current` "
    "passes HeadlessChrome 151 on local prerecorded 48 kHz stereo Guitar-TECHS "
    "DI. It loads A2 Full and Lite variants into separate slots while stopped, "
    "verifies independent compensation and Tone Tilt, rejects a third slot, "
    "then tests each slot's 256-frame enable/bypass transition while the same "
    "Worklet continues processing. All four transition windows have zero silent "
    "audible blocks; captured samples are finite and the guitar output is audible. "
    "The pair reports 58,780 B per-slot and 117,560 B combined model-memory "
    "lower bounds. `make -s web-test-nam-chain-current` also passes its separate "
    "main-thread C API regression. The Worklet test's p50/p95/p99/max are "
    "37.5% of the 2.667 ms block budget under a 1 ms timer fallback; these "
    "quantized values are not precise sub-millisecond deadline evidence. Both "
    "slots use the same locally supported A2 capture, not distinct models."
)

PROJECT_CONTROLS_APPENDIX = (
    " The production browser AudioWorklet now keeps two independent NAM slot "
    "states and routes stopped-playback load, enable/bypass, input compensation, "
    "and Tone Tilt messages by slot while preserving existing slot-zero preset "
    "behavior. The Worklet calls the chain's existing NAM processing function "
    "once per block; the chain processes loaded models serially in the shared "
    "Float32 buffer. No additional chain-sized buffer or per-effect PCM "
    "conversion was added. Slot loads happen on the Worklet message/control "
    "path while playback is stopped, outside `process()`. The bypassed models "
    "continue inference to keep recurrent state warm and therefore retain normal "
    "model CPU use. Visible second-slot controls and saved-preset/library state "
    "remain single-slot."
)
STATUS_APPENDIX = " " + WORKLET_STATUS
DOCUMENTATION_APPENDIX = (
    " The production Worklet two-slot regression uses local A2.nam in Lite and "
    "Full variants, verifies independent slot settings, rejects a third slot, "
    "and measures 168 two-slot callbacks at 37.5% p95 and maximum of the "
    "2.667 ms budget. The AudioWorklet uses a 1 ms timer fallback, so these "
    "short callback timings are quantized and are not precise deadline evidence. "
    "The pair's 117,560 B is the sum of two 58,780 B model lower bounds. This "
    "does not test two distinct model captures or a physical/low-power device."
)
ROADMAP_REMAINING_APPENDIX = (
    " The production AudioWorklet now routes two slots, but visible controls "
    "and saved-preset integration remain single-slot."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source snapshot {TONEGRID_REVISION}; HeadlessChrome 151 "
        "and local prerecorded 48 kHz stereo Guitar-TECHS DI."
    ),
    "feature": (
        "Route the bounded two-slot browser NAM C API through the production "
        "AudioWorklet control path."
    ),
    "category": "browser NAM processing and gapless effect transitions",
    "documented_controls": (
        "This checkpoint adds internal slot-indexed Worklet messages, not a "
        "visible second-slot UI or saved-preset schema. Existing messages "
        "without a slot index continue to target slot zero."
    ),
    "project_controls": (
        "The production AudioWorklet maintains two independent loaded/enabled "
        "states, model qualities, compensation targets, Tone Tilt values, and "
        "post-processing configurations. It calls the existing chain NAM "
        "processor once per audio block; the chain processes loaded slots in "
        "order in one shared interleaved Float32 buffer after pedal stages and "
        "before output DSP. Model validation, loading, prewarm, and replacement "
        "are handled only while playback is stopped on the Worklet message path, "
        "outside `process()`. No new audio buffer or PCM conversion is added. "
        "Loaded bypassed recurrent models still run inference and use normal "
        "model CPU."
    ),
    "verification": {
        "production_audio_worklet": WORKLET_STATUS,
        "memory_and_callback": (
            "Two local A2 slots report 58,780 B per slot and 117,560 B summed "
            "model-memory lower bound. The measured Worklet callback budget "
            "percentages are quantized by the 1 ms timer fallback and do not "
            "establish precise sub-millisecond or target-device deadlines."
        ),
        "audio_boundary": (
            "Both slots process the existing Float32 chain buffer. There is no "
            "ADC/DAC conversion between NAM slots or other effects; host sample "
            "conversion remains at input capture and final output render edges."
        ),
        "continuity": (
            "All four slot enable/bypass transition windows contain zero silent "
            "audible blocks; output stays finite and audible and the same "
            "AudioWorklet node remains active."
        ),
    },
    "remaining": [
        "Add visible per-slot controls and supported saved-preset/library state; the current browser UI and schema still apply one NAM stage.",
        "Test two distinct supported local NAM model captures; the repository currently has only A2.nam accepted by the production runtime.",
        "Measure precise callback deadlines, memory, and no-gap behavior on lower-power target devices and physical browser audio routes.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
            "https://neural-amp-modeler.readthedocs.io/en/latest/model-file.html",
        ]
    },
    "source_urls": [
        f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
        "https://neural-amp-modeler.readthedocs.io/en/latest/model-file.html",
    ],
    "qualification": (
        "This is an independently authored project runtime integration, not "
        "ToneGrid source, UI, sound, or graph-order parity. No ToneGrid code or "
        "content assets were copied. The tested pair uses the same A2 capture "
        "with Full/Lite variants. Browser preset/library state remains one-slot; "
        "timer-quantized callback results are not physical or precise deadline "
        "evidence."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "related_implementation_commit": previous.IMPLEMENTATION_COMMIT,
    "status": WORKLET_STATUS,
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
    return previous.records(state)


def roadmap(state: dict[str, object]) -> dict[str, object]:
    return previous.roadmap(state)


def validate_independent_state(state: dict[str, object]) -> None:
    previous.validate_independent_state(state)


def append_once(target: dict[str, object], key: str, appendix: str) -> None:
    value = target.get(key)
    if not isinstance(value, str):
        raise ValueError(f"ToneGrid roadmap {key} must remain a string")
    if appendix not in value:
        if appendix.strip() in value:
            raise ValueError(f"partial browser NAM Worklet update in roadmap {key}")
        target[key] = value.rstrip() + appendix


def update_remaining(target: dict[str, object]) -> None:
    remaining = target.get("remaining")
    if not isinstance(remaining, list) or any(not isinstance(item, str) for item in remaining):
        raise ValueError("ToneGrid roadmap remaining must remain a string list")
    matches = [
        item for item in remaining
        if item.startswith(previous.NAM_REMAINING_PREFIX)
    ]
    if len(matches) != 1:
        raise ValueError("expected exactly one cross-host NAM/library remaining item")
    current = matches[0]
    if current.endswith(ROADMAP_REMAINING_APPENDIX):
        return
    old_suffix = previous.ROADMAP_REMAINING_APPENDIX
    if current.endswith(old_suffix):
        current = current[: -len(old_suffix)].rstrip()
    elif "the AudioWorklet/UI/preset path still uses slot zero" not in current:
        raise ValueError("ToneGrid NAM remaining item changed unexpectedly")
    replacement = current.rstrip() + ROADMAP_REMAINING_APPENDIX
    if remaining[remaining.index(matches[0])] != replacement:
        remaining[remaining.index(matches[0])] = replacement


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate browser NAM Worklet records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing browser NAM Worklet record differs")
    return matches[0]


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_independent_state(source)
    result = copy.deepcopy(source)
    target = roadmap(result)
    if matching_record(result) is not None:
        verification = target.get("verification")
        if (
            not isinstance(verification, dict)
            or verification.get("browser_nam_two_slot_worklet") != WORKLET_STATUS
            or PROJECT_CONTROLS_APPENDIX not in str(target.get("project_controls", ""))
            or STATUS_APPENDIX not in str(target.get("status", ""))
            or DOCUMENTATION_APPENDIX not in str(verification.get("documentation", ""))
        ):
            raise ValueError("published browser NAM Worklet roadmap update is incomplete")
        update_remaining(target)
        if result != source:
            raise ValueError("published browser NAM Worklet checkpoint is not idempotent")
        return result

    append_once(target, "project_controls", PROJECT_CONTROLS_APPENDIX)
    append_once(target, "status", STATUS_APPENDIX)
    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    existing = verification.get("browser_nam_two_slot_worklet")
    if existing is not None and existing != WORKLET_STATUS:
        raise ValueError("existing browser NAM Worklet verification differs")
    verification["browser_nam_two_slot_worklet"] = WORKLET_STATUS
    append_once(verification, "documentation", DOCUMENTATION_APPENDIX)
    update_remaining(target)
    records(result).insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if build_updated_state(state) != state:
        raise ValueError("published browser NAM Worklet checkpoint is not recorded")
    print(
        "Verified published two-slot browser NAM AudioWorklet checkpoint; "
        f"completed={len(records(state))}, queue={len(state['next_research'])}, "
        "independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if args.action == "verify":
        verify_state()
        return 0
    if updated == state:
        print("Browser NAM Worklet checkpoint already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            f"will prepend one checkpoint ({len(records(state))} -> "
            f"{len(records(updated))}) and record slot-indexed Worklet evidence"
        )
        print(
            "will preserve the independent Fractal/current-audit cursors, all "
            "19 queued models, prior checkpoints, and cross-host limitations"
        )
    elif args.action == "apply":
        previous.capacity.nam_assets.preset_library.preset_v2.v3.v2.write_atomic(
            STATE_PATH,
            json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Recorded browser NAM Worklet implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
