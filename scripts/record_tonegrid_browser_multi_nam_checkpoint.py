#!/usr/bin/env python3
"""Record the production browser two-slot NAM C API checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import subprocess

import record_tonegrid_browser_nam_capacity_checkpoint as capacity


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-22"
NAME = "ToneGrid source adoption — bounded two-slot browser NAM C API"
IMPLEMENTATION_COMMIT = "33c60223c55be2b4bf599bd8a8de6345f1d51b11"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
ROADMAP_NAME = capacity.ROADMAP_NAME
CURRENT_CHECKPOINT = "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"
NAM_REMAINING_PREFIX = (
    "The native nine-slot library and exact-hash saved-stage assignment are published."
)

PROJECT_CONTROLS_APPENDIX = (
    " The production browser WasmChain C API now exposes two independently "
    "configured, serial NAM slots while retaining the legacy slot-zero API. "
    "Both process the existing interleaved Float32 buffer in place after pedal "
    "effects and before output DSP; this adds no chain-sized audio buffer or "
    "per-effect PCM conversion. A loaded bypassed model still runs inference "
    "to keep recurrent state warm. The production AudioWorklet, visible slot "
    "controls, and saved-preset path remain slot-zero-only."
)
STATUS_APPENDIX = (
    f" The bounded two-slot browser NAM C API is published in {IMPLEMENTATION_COMMIT}. "
    "The local-DI main-thread test uses the same A2 model in both slots; the "
    "production AudioWorklet and UI do not yet exercise two distinct models."
)
DOCUMENTATION_APPENDIX = (
    " The latest local Guitar-TECHS test loads two identical A2 models, sums "
    "their reported 58,780 B per-slot memory lower bounds to 117,560 B, and "
    "measures 1,200 dual-slot calls at 0.840 ms p95 / 31.50% and 1.365 ms max / "
    "51.19% of a 2.667 ms block budget. These are main-thread C API timings, "
    "not AudioWorklet scheduling evidence; separate-model and target-device "
    "measurements remain open."
)
ROADMAP_REMAINING_APPENDIX = (
    " The production browser WasmChain C API now exposes two serial NAM slots, "
    "but the AudioWorklet/UI/preset path still uses slot zero; its two-slot "
    "test duplicates A2 and does not validate a distinct-model pair or target "
    "device."
)

CHECKPOINT_STATUS = (
    f"Production two-slot browser NAM C API is published in {IMPLEMENTATION_COMMIT}. "
    "`make -s web-test-nam-chain-current` passes HeadlessChrome 151 with local "
    "48 kHz stereo Guitar-TECHS DI, 5,000 single-slot calls, and 1,200 dual-slot "
    "calls. It checks the slot-zero compatibility API, independent slot controls, "
    "summed per-model memory, invalid-slot rejection without mutation, finite "
    "audible output, and non-silent 256-frame enable/bypass transitions. Each "
    "identical A2 slot reports a 58,780 B model-memory lower bound (117,560 B "
    "summed). Dual-slot p95 is 0.840 ms / 31.50% and maximum is 1.365 ms / "
    "51.19% of a 2.667 ms budget; this measures the main-thread C API, not an "
    "AudioWorklet deadline. A loaded bypassed slot still advances recurrent "
    "inference and therefore retains normal model CPU cost. `make -s "
    "web-test-nam-model-worklet-current` passes for the existing single-slot "
    "production Worklet path. The clean rerun of `make -s "
    "web-test-effect-switch-continuity-cached` verifies audible 256-frame "
    "effect/scene transitions and no Worklet restart. No pair of distinct local "
    "models or physical endpoint was tested."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source snapshot {TONEGRID_REVISION}; HeadlessChrome 151 "
        "and the local prerecorded 48 kHz stereo Guitar-TECHS DI fixture."
    ),
    "feature": (
        "Expose a bounded two-slot NAM API in the production browser WasmChain "
        "while preserving the existing slot-zero C API."
    ),
    "category": "browser NAM processing and effect transitions",
    "documented_controls": (
        "This checkpoint records an internal browser runtime API. It does not "
        "claim a named ToneGrid two-model UI control, format compatibility, "
        "capture identity, source reuse, or product/DSP parity."
    ),
    "project_controls": (
        "The production WasmChain has two fixed NAM slots. Each slot owns its "
        "model, enabled state, transition, input compensation, Tone Tilt, and "
        "post-processing options. Models process serially in slot order in the "
        "existing interleaved Float32 chain after pedal effects and before output "
        "DSP; there is no new chain-sized audio buffer or per-effect conversion. "
        "The legacy API targets slot zero. Imports are stopped-playback/control "
        "path operations. Loaded bypassed models keep recurrent state warm by "
        "continuing inference, so bypass retains normal model CPU use. The "
        "AudioWorklet, visible browser controls, and saved-preset integration "
        "remain single-slot and a distinct-model pair is not yet tested."
    ),
    "verification": {
        "production_c_api": CHECKPOINT_STATUS,
        "audio_boundary": (
            "NAM mutates the existing Float32 chain buffer in place. It adds no "
            "PCM decode/encode between effects; host PCM conversion stays at the "
            "capture boundary and final render boundary."
        ),
        "continuity": (
            "The production C API test reports no silent audible 256-frame NAM "
            "toggle blocks. The HeadlessChrome full effect/scene continuity rerun "
            "passes with bounded adjacent-sample steps, stable prepared memory, "
            "and no AudioWorklet restart. Existing native/WASAPI/Android/Linux "
            "host-boundary tests remain valid for their unchanged graph paths."
        ),
        "documentation": (
            "`make -s test-docs` passes with 325 source requirements / 354 tracked "
            "rows; `git diff --check` passes."
        ),
    },
    "remaining": [
        "Integrate both model slots into the production browser AudioWorklet, visible controls, and supported saved-preset state; verify two distinct local models and callback deadline use.",
        "Measure lower-power-device CPU, memory, callback scheduling, and transition behavior; current two-slot numbers are main-thread desktop evidence only.",
        "Keep full graph authoring, cross-host preset/library parity, Android integration, and physical-device/listening checks open.",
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
        "This is a project-authored runtime API checkpoint, not ToneGrid source, "
        "UI, or sound parity. No ToneGrid source or content assets were copied. "
        "The pair test loads the same A2 model twice, bypassed slots continue "
        "inference, main-thread timings are not AudioWorklet deadline proof, and "
        "the browser UI/preset path remains single-slot."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": CHECKPOINT_STATUS,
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
    return capacity.records(state)


def roadmap(state: dict[str, object]) -> dict[str, object]:
    return capacity.roadmap(state)


def validate_independent_state(state: dict[str, object]) -> None:
    for key in ("current_checkpoint", "latest_audit"):
        value = state.get(key)
        if not isinstance(value, dict) or value.get("name") != CURRENT_CHECKPOINT:
            raise ValueError(f"{key} changed; preserve its independent cursor")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")


def append_once(target: dict[str, object], key: str, appendix: str) -> None:
    value = target.get(key)
    if not isinstance(value, str):
        raise ValueError(f"ToneGrid roadmap {key} must remain a string")
    if appendix not in value:
        if appendix.strip() in value:
            raise ValueError(f"partial browser multi-NAM update in roadmap {key}")
        target[key] = value.rstrip() + appendix


def update_nam_remaining(target: dict[str, object]) -> None:
    remaining = target.get("remaining")
    if not isinstance(remaining, list) or any(not isinstance(item, str) for item in remaining):
        raise ValueError("ToneGrid roadmap remaining must remain a string list")
    matches = [item for item in remaining if item.startswith(NAM_REMAINING_PREFIX)]
    if len(matches) != 1:
        raise ValueError("expected exactly one cross-host NAM/library remaining item")
    current = matches[0]
    if ROADMAP_REMAINING_APPENDIX not in current:
        if ROADMAP_REMAINING_APPENDIX.strip() in current:
            raise ValueError("partial browser multi-NAM remaining-item update")
        remaining[remaining.index(current)] = current.rstrip() + ROADMAP_REMAINING_APPENDIX


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate browser multi-NAM records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing browser multi-NAM record differs")
    return matches[0]


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_independent_state(source)
    result = copy.deepcopy(source)
    if matching_record(result) is not None:
        target = roadmap(result)
        verification = target.get("verification")
        if (
            not isinstance(verification, dict)
            or verification.get("browser_nam_two_slot_c_api") != CHECKPOINT_STATUS
            or DOCUMENTATION_APPENDIX not in str(verification.get("documentation", ""))
            or PROJECT_CONTROLS_APPENDIX not in str(target.get("project_controls", ""))
            or STATUS_APPENDIX not in str(target.get("status", ""))
        ):
            raise ValueError("published browser multi-NAM roadmap update is incomplete")
        update_nam_remaining(target)
        if result != source:
            raise ValueError("published browser multi-NAM checkpoint is not idempotent")
        return result

    target = roadmap(result)
    append_once(target, "project_controls", PROJECT_CONTROLS_APPENDIX)
    append_once(target, "status", STATUS_APPENDIX)
    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    existing = verification.get("browser_nam_two_slot_c_api")
    if existing is not None and existing != CHECKPOINT_STATUS:
        raise ValueError("existing browser multi-NAM verification differs")
    verification["browser_nam_two_slot_c_api"] = CHECKPOINT_STATUS
    documentation = verification.get("documentation")
    if not isinstance(documentation, str):
        raise ValueError("ToneGrid roadmap documentation must remain a string")
    append_once(verification, "documentation", DOCUMENTATION_APPENDIX)
    update_nam_remaining(target)
    records(result).insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if build_updated_state(state) != state:
        raise ValueError("published browser multi-NAM checkpoint is not recorded")
    print(
        "Verified published two-slot browser NAM C API checkpoint; "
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
        print("Browser multi-NAM checkpoint already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            f"will prepend one checkpoint ({len(records(state))} -> "
            f"{len(records(updated))}) and add one browser multi-NAM verification"
        )
        print(
            "will preserve the active Fractal checkpoint, both independent "
            "cursors, all 19 queued models, earlier source records, and the "
            "rest of the cross-host NAM pending item"
        )
    elif args.action == "apply":
        capacity.nam_assets.preset_library.preset_v2.v3.v2.write_atomic(
            STATE_PATH,
            json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Recorded browser multi-NAM implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
