#!/usr/bin/env python3
"""Record the published visible two-slot browser NAM UI checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile

import record_tonegrid_browser_multi_nam_worklet_checkpoint as worklet


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-22"
NAME = "ToneGrid source adoption — visible two-slot browser NAM controls"
IMPLEMENTATION_COMMIT = "7ce2be8704feb80cfcf85f71099ef923c39a3177"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
ROADMAP_NAME = worklet.ROADMAP_NAME

STATUS = (
    f"The visible browser NAM panel is published in {IMPLEMENTATION_COMMIT}. "
    "HeadlessChrome 151 verifies two independent slot cards, separate Full/Lite, "
    "enable/bypass, input compensation and Tone Tilt controls, loaded/enabled "
    "status, and summed model-memory display. The local audio regression uses "
    "A2.nam in both slots; distinct model captures remain unverified. The "
    "worklet timer has 1 ms resolution, so its callback CPU percentage is "
    "unverified. Saved preset/library assignment remains single-slot."
)
PROJECT_APPENDIX = (
    " The published browser panel exposes two independent NAM cards, each with "
    "Full/Lite, enable/bypass, input compensation, Tone Tilt, and per-slot "
    "status. It sums the loaded model-memory lower bounds. Slot zero retains "
    "the existing compatibility route; slot one cannot replace the current "
    "single-slot saved-library attachment target."
)
DOC_APPENDIX = (
    " The visible two-slot browser UI is in " + IMPLEMENTATION_COMMIT + ". "
    "HeadlessChrome 151 verifies the two cards and independent controls. The "
    "production Worklet local-guitar test uses A2.nam Full and Lite variants "
    "in both slots (117,560 B summed model-memory lower bound). Its 1 ms "
    "fallback timer does not support precise callback CPU/deadline claims."
)
OLD_REMAINING_SUFFIX = worklet.ROADMAP_REMAINING_APPENDIX
NEW_REMAINING_SUFFIX = (
    " The published browser panel and AudioWorklet expose two NAM slots, but "
    "saved-preset/library assignment and distinct-model playback remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": f"HeadlessChrome 151; ToneGrid source revision {TONEGRID_REVISION}.",
    "feature": "Expose two independently controlled NAM model slots in the browser UI.",
    "category": "browser NAM controls and local guitar playback",
    "documented_controls": (
        "Each card exposes Full/Lite, enable/bypass, input compensation, Tone "
        "Tilt, and loaded/enabled status; a combined model-memory total is shown."
    ),
    "project_controls": (
        "The UI routes model and per-slot settings through the published "
        "two-slot production AudioWorklet. Existing slot-zero behavior remains "
        "compatible. Saved preset/library state still assigns one NAM asset."
    ),
    "verification": {
        "browser_ui": (
            "make -s web-test-onboarding passes 14 localization checks plus "
            "HeadlessChrome. The NAM worklet test verifies two slots, Full/Lite "
            "controls, independent settings, third-slot rejection, and audible "
            "256-frame transitions with zero silent blocks and no Worklet restart."
        ),
        "memory_and_cpu": (
            "Two identical local A2 captures in Full/Lite variants report "
            "117,560 B combined model-memory lower bound. The 1 ms fallback "
            "timer makes callback CPU and sub-millisecond deadlines unverified."
        ),
        "audio_boundary": (
            "NAM slots share the existing Float32 chain buffer. No per-effect "
            "ADC/DAC or PCM conversion is introduced; endpoint conversion "
            "remains at capture and final render."
        ),
        "continuity": (
            "Each slot enable/bypass transition remains audible over 256 frames; "
            "the test reports zero silent blocks and no Worklet replacement."
        ),
    },
    "remaining": [
        "Add backward-compatible saved two-slot preset/library assignments and test exact-hash restore and scene switching.",
        "Test two distinct supported model captures; only A2.nam is locally supported.",
        "Measure precise browser callback deadlines and physical target-device behavior.",
    ],
    "official_sources": {
        "urls": [f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}"]
    },
    "source_urls": [f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}"],
    "qualification": (
        "This is an independently authored UI/runtime integration. No ToneGrid "
        "source code, artwork, or content was copied. The tested slots use the "
        "same A2 capture; the 1 ms timer cannot establish callback CPU, and "
        "saved preset/library state remains single-slot."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "related_implementation_commit": worklet.IMPLEMENTATION_COMMIT,
    "status": STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_synced_main() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    refs = [git("rev-parse", ref) for ref in ("HEAD", "origin/main", "FETCH_HEAD")]
    if len(set(refs)) != 1:
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )


def records(state: dict[str, object]) -> list[dict[str, object]]:
    return worklet.records(state)


def roadmap(state: dict[str, object]) -> dict[str, object]:
    return worklet.roadmap(state)


def update_remaining(target: dict[str, object]) -> None:
    items = target.get("remaining")
    if not isinstance(items, list) or any(not isinstance(item, str) for item in items):
        raise ValueError("ToneGrid roadmap remaining must be a string list")
    matches = [item for item in items if item.startswith(worklet.previous.NAM_REMAINING_PREFIX)]
    if len(matches) != 1:
        raise ValueError("expected exactly one cross-host NAM/library remaining item")
    current = matches[0]
    if current.endswith(NEW_REMAINING_SUFFIX):
        return
    if not current.endswith(OLD_REMAINING_SUFFIX):
        raise ValueError("ToneGrid NAM remaining item changed unexpectedly")
    items[items.index(current)] = current[:-len(OLD_REMAINING_SUFFIX)].rstrip() + NEW_REMAINING_SUFFIX


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    worklet.validate_independent_state(source)
    result = copy.deepcopy(source)
    matches = [item for item in records(result) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate visible two-slot NAM UI records found")
    target = roadmap(result)
    if matches:
        if matches[0] != RECORD:
            raise ValueError("existing visible two-slot NAM UI record differs")
        verification = target.get("verification")
        if (
            not isinstance(verification, dict)
            or verification.get("browser_nam_two_slot_ui") != STATUS
            or PROJECT_APPENDIX not in str(target.get("project_controls", ""))
            or DOC_APPENDIX not in str(verification.get("documentation", ""))
            or STATUS not in str(target.get("status", ""))
        ):
            raise ValueError("visible two-slot NAM UI roadmap update is incomplete")
        update_remaining(target)
        if result != source:
            raise ValueError("visible two-slot NAM UI checkpoint is not idempotent")
        return result

    target["project_controls"] = str(target["project_controls"]).rstrip() + PROJECT_APPENDIX
    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    if "browser_nam_two_slot_ui" in verification:
        raise ValueError("conflicting browser_nam_two_slot_ui evidence exists")
    verification["browser_nam_two_slot_ui"] = STATUS
    verification["documentation"] = str(verification["documentation"]).rstrip() + DOC_APPENDIX
    target["status"] = str(target["status"]).rstrip() + " " + STATUS
    update_remaining(target)
    records(result).insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent,
        prefix=f".{path.name}.", suffix=".tmp", delete=False,
    ) as stream:
        temporary = Path(stream.name)
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    require_synced_main()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if action == "verify":
        if updated != state:
            raise ValueError("published visible two-slot NAM UI checkpoint is not recorded")
        print(f"Verified visible two-slot NAM UI checkpoint; completed={len(records(state))}; queue={len(state['next_research'])}.")
    elif updated == state:
        print("Visible two-slot NAM UI checkpoint already recorded.")
    elif action == "plan":
        print(f"Implementation commit: {IMPLEMENTATION_COMMIT}")
        print(f"Will prepend one record ({len(records(state))} -> {len(records(updated))}).")
        print("Will preserve both independent cursors and the 19-item source queue.")
        print("Will retain the single-slot saved library and same-A2/1 ms timer limitations.")
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded visible two-slot NAM UI implementation {IMPLEMENTATION_COMMIT}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
