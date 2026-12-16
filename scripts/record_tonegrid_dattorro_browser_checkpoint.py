#!/usr/bin/env python3
"""Record the published Dattorro browser/WASM integration checkpoint."""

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
NAME = "ToneGrid Dattorro browser/WASM controls and continuity checkpoint"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
IMPLEMENTATION_COMMIT = "2234d9e97e285415ede34d540b5a54e8ad123426"
NATIVE_GRAPH_COMMIT = "26481e8ad89bf42056c38b4d05c4e8e1ac9f9a29"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}"

PROJECT_CONTROLS_APPENDIX = (
    " Dattorro Room/Plate/Large is now available in the browser/WASM Reverb picker "
    "and controls. Commit "
    f"{IMPLEMENTATION_COMMIT} appends stable effect ID 162, bringing the picker "
    "to 163 effects, and migrates exact legacy 162-entry scene masks by appending "
    "Dattorro disabled. Its 165,004 B processor is prewarmed before playback. "
    "HeadlessChrome local-DI coverage verifies the 256-frame bypass/re-enable "
    "ramps, no silent blocks, fixed state/chain/WASM memory during switching, and "
    "one shared Float32 chain. Dattorro mode/parameter persistence in browser scenes "
    "and native-v2 import/export remains open."
)
DOCUMENTATION_APPENDIX = (
    " The Dattorro browser/WASM route is published in "
    f"{IMPLEMENTATION_COMMIT}; the native preset-graph and Windows/Linux host "
    f"integration is published in {NATIVE_GRAPH_COMMIT}. The focused local-DI "
    "play/capture, switch-continuity, benchmark, docs, and research checks pass. "
    "This record takes make -s research-verify from 290 completed / 19 queued to "
    "291 completed / 19 queued while preserving both independent cursors."
)
STATUS_APPENDIX = (
    " Dattorro Room/Plate/Large browser controls are published in "
    f"{IMPLEMENTATION_COMMIT}; browser scene and native-v2 parameter persistence "
    "remain open."
)
CHECKPOINT_STATUS = (
    f"Browser/WASM Dattorro Room/Plate/Large picker and controls are published in "
    f"{IMPLEMENTATION_COMMIT} on upstream main. HeadlessChrome 151 Play/capture "
    "with local prerecorded 48 kHz stereo Guitar-TECHS DI verifies the picker, "
    "Room/Plate/Large parameters, prepared startup state, no-silent-block 256-frame "
    "bypass/re-enable ramps, fixed memory during changes, and zero dry-path latency. "
    "Native active p95 is 1.080–1.190% of a 2.667 ms/128-frame callback; bypass "
    "after a 12-second decay is 1.508–3.141%, with zero callback allocations and "
    "deadline misses. Browser CPU timing is coarse. Browser scene/native-v2 mode "
    "and parameter persistence and physical device listening remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "Browser/WASM HeadlessChrome 151, local prerecorded Guitar-TECHS stereo DI; "
        "native timing on AMD Ryzen 9 5950X, 32 logical CPUs. Installed-device and "
        "physical-interface behavior are not asserted."
    ),
    "feature": (
        "Publish the project-authored Dattorro Room/Plate/Large controls in the "
        "categorized browser Reverb picker while retaining the shared prepared chain, "
        "legacy scene-mask compatibility, tail-preserving bypass, and gapless switches."
    ),
    "category": "Reverb / browser WASM integration",
    "source_revision": {
        "tonegrid_commit": TONEGRID_REVISION,
        "tonegrid_tree": "805ded65b61b76758a352598e5baf7a9a2d0cf5f",
    },
    "documented_controls": (
        "The pinned ToneGrid Reverb controls describe Room/Plate/Large/Spring, "
        "Time 0.2–10 s, Pre-delay 0–100 ms, Color 0–100%, and Mix 0–100%; defaults "
        "are Room/1.5 s/12 ms/40%/15% and disabled. Room, Plate, and Large share "
        "the documented Dattorro core; Spring remains separate. These are source "
        "settings, not evidence of implementation parity or installed firmware."
    ),
    "project_controls": (
        "The Reverb picker adds Dattorro at stable effect ID 162/display 163, with "
        "Room/Plate/Large mode, Time 0.2–10 s (default 1.5 s), Pre-delay 0–100 ms "
        "(12 ms), Color 0–100% (40%), and Mix 0–100% (15%). The effect is disabled "
        "by default. The exact prior 162-slot browser-scene masks migrate by adding "
        "the new slot as disabled. Scene schemas v1–v3 keep their prior values; "
        "Dattorro's mode and numeric parameters are not yet serialized."
    ),
    "verification": {
        "automated": (
            "make -s web-test-dattorro-reverb passes the native Dattorro CTest 1/1, "
            "fresh WASM build (1,456,430 B), and HeadlessChrome 151 Play/capture on "
            "the local prerecorded 48 kHz stereo Guitar-TECHS DI (192,000 frames). "
            "The picker exposes 163 contiguous rows; legacy 162-entry v1/v2/v3 masks "
            "migrate with Dattorro disabled; 161/164-entry masks are rejected. "
            "make -s web-test-effect-switch-continuity-cached passes scene/preset "
            "continuity and browser migration checks. make -s test-docs verifies "
            "326 requirements / 354 rows; make -s research-verify passed at "
            "290 completed / 19 queued before this record; jq JSON parsing and "
            "git diff --check pass."
        ),
        "no_gap_and_audio_boundary": (
            "Dattorro state is prepared before playback with the other 31 lazy "
            "optional effects in 8 ms. Live effect bypass/re-enable uses a 256-frame "
            "ramp with four 128-frame blocks checked at each boundary; all remain "
            "audible, maximum adjacent steps are 0.005370781 and 0.002717732 under "
            "the 0.05 limit, and the AudioWorklet is not restarted. Browser scene "
            "and preset handoffs retain their existing 256-frame transitions. The "
            "WASAPI host decodes endpoint PCM once at capture and encodes once at "
            "render; browser AudioWorklet buffers are Float32. The DSP chain remains "
            "float32 between effects, with no per-effect ADC/DAC or PCM-format conversion."
        ),
        "performance_and_memory": (
            "At 48 kHz stereo/128 frames (2.667 ms deadline), native processor state "
            "is 165,296 B. The repeat C++ run's active Room/Plate/Large p95 is "
            "1.137/1.190/1.080% of the callback deadline; after 2 s guitar excitation "
            "and 12 s tail decay, bypass p95 is 2.695/3.141/1.508%. All three modes "
            "have zero callback allocations and deadline misses (20,000 active and "
            "8,000 bypass callbacks per mode). Browser Dattorro state is 165,004 B, "
            "chain memory 102,859,220 B, and WASM memory 120,848,384 B. All 32 lazy "
            "optional effects are prepared in 8 ms before playback. Parameter and "
            "switch operations add 0 B; chain memory grows 16 B during initial dry "
            "playback setup, not during switches. Browser load telemetry reports "
            "1.171875% average and a 37.5% peak outlier from a coarse 1 ms timer; "
            "treat that browser CPU reading as diagnostic, not representative timing."
        ),
        "latency_and_limits": (
            "The dry path has zero fixed algorithmic latency. Default 12 ms wet "
            "predelay produced first wet response at 1,005 frames / 20.938 ms. "
            "Bypassed processing continues to run the Dattorro tank to preserve its "
            "tail; the measured post-decay CPU cost is reported above. Short desktop "
            "processor-call measurements are not whole-app CPU, physical endpoint "
            "latency, or target-device guarantees. Browser scene/native-v2 mode and "
            "parameter persistence, Android Dattorro app/device routing, and manual "
            "listening remain open."
        ),
        "documentation": (
            "README.md, IMPLEMENTATION_CHECKLIST.md, LATENCY_AND_QUALITY.md, and "
            "research-state.json record the 163-slot picker, pinned source limits, "
            "legacy scene migration, no-gap test results, state/WASM memory, desktop "
            "callback budget, and the single-boundary Float32 architecture."
        ),
    },
    "remaining": [
        "Persist Dattorro mode and parameters in browser scenes and strict native-v2 import/export; test round trips and invalid-state rejection without mutation.",
        "Verify Dattorro on physical audio devices and complete manual listening; browser/WASM CPU timing is coarse and Android app/device routing is not implemented.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
            f"{TONEGRID_BASE}/Source/Effects/Reverb/ReverbParameters.h",
            f"{TONEGRID_BASE}/Source/Effects/Reverb/ReverbControls.h",
            f"{TONEGRID_BASE}/Source/Effects/Reverb/DattorroReverbCore.h",
            f"{TONEGRID_BASE}/Source/Effects/Reverb/ReverbProcessor.cpp",
        ]
    },
    "source_urls": [
        f"{TONEGRID_BASE}/Source/Effects/Reverb/ReverbParameters.h",
        f"{TONEGRID_BASE}/Source/Effects/Reverb/ReverbControls.h",
        f"{TONEGRID_BASE}/Source/Effects/Reverb/DattorroReverbCore.h",
        f"{TONEGRID_BASE}/Source/Effects/Reverb/ReverbProcessor.cpp",
    ],
    "qualification": (
        "This is an independently authored C++/WASM implementation guided by "
        "pinned source behavior and the 1997 Dattorro topology paper; no ToneGrid "
        "code or assets are copied. Room/Plate/Large availability is not an audio "
        "parity claim. The source application is AGPL-3.0-only and third-party "
        "capture/media assets retain separate terms."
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
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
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
        raise ValueError("expected exactly one ToneGrid source-adoption roadmap")
    return matches[0]


def validate_independent_state(state: dict[str, object]) -> None:
    for key in ("current_checkpoint", "latest_audit"):
        value = state.get(key)
        if not isinstance(value, dict) or value.get("name") != CURRENT_CHECKPOINT:
            raise ValueError(f"{key} changed; inspect before applying")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate Dattorro browser checkpoints found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing Dattorro browser record differs; inspect it")
    return matches[0]


def append_exact(value: str, addition: str, description: str) -> str:
    if value.endswith(addition):
        return value
    if addition.strip() in value:
        raise ValueError(f"partial {description} note found")
    return value.rstrip() + addition


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_independent_state(source)
    existing = matching_record(source)
    result = copy.deepcopy(source)
    target = roadmap(result)

    controls = target.get("project_controls")
    if not isinstance(controls, str):
        raise ValueError("roadmap project_controls must remain a string")
    target["project_controls"] = append_exact(
        controls, PROJECT_CONTROLS_APPENDIX, "Dattorro browser controls"
    )

    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("roadmap verification must remain an object")
    previous = verification.get("dattorro_browser_wasm")
    if previous is not None and previous != CHECKPOINT_STATUS:
        raise ValueError("existing Dattorro browser verification differs")
    verification["dattorro_browser_wasm"] = CHECKPOINT_STATUS

    documentation = verification.get("documentation")
    if not isinstance(documentation, str):
        raise ValueError("roadmap documentation verification must remain a string")
    verification["documentation"] = append_exact(
        documentation, DOCUMENTATION_APPENDIX, "Dattorro browser documentation"
    )

    status = target.get("status")
    if not isinstance(status, str):
        raise ValueError("roadmap status must remain a string")
    target["status"] = append_exact(status, STATUS_APPENDIX, "Dattorro browser status")

    if existing is None:
        records(result).insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def write_atomic(path: Path, content: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=f".{path.name}-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(content)
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    if build_updated_state(state) != state:
        raise ValueError("published Dattorro browser checkpoint is not recorded")
    print(
        "Verified published Dattorro browser checkpoint; "
        f"completed={len(records(state))}, queue={len(state['next_research'])}, "
        "independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()

    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    if args.action == "verify":
        verify_state()
        return 0
    updated = build_updated_state(state)
    if updated == state:
        print("Dattorro browser research record is already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        record_exists = matching_record(state) is not None
        print(
            ("will validate the existing checkpoint" if record_exists else
             f"will prepend one checkpoint ({len(records(state))} -> "
             f"{len(records(updated))})")
            + " and update only the ToneGrid roadmap"
        )
        print(
            "will preserve prior records, previous/current/latest checkpoints, "
            "both independent cursors, and all 19 queued research items"
        )
    elif args.action == "apply":
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded Dattorro browser checkpoint {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
