#!/usr/bin/env python3
"""Record the verified Poly Pitch preset and scene checkpoint."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from record_zoom_b1on_role_crosswalk_checkpoint import (
    insert_record,
    replace_top_level_value,
)

ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-29"
NAME = "Flagship browser Poly Pitch preset and scene recall — UI-14d87"
PREVIOUS = "Flagship browser Plex Matrix Delay preset and scene recall — UI-14d86"
NEXT = (
    "User-added ASD.4OP-inspired FM guitar synth: inspect the exact upstream revision "
    "and GPL-3.0-or-later license; extend the existing monophonic Mono Guitar Synth "
    "with an independently designed configurable four-operator mode, preserving its "
    "current defaults and modes. Do not copy its engine, presets, or UI assets. Then "
    "resume UI-14d88 Save rig review, keep UI-14d open, and preserve the separate "
    "research, expression-volume, footswitch-display, and gated quiet-host/device queues."
)


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True,
                          capture_output=True, text=True).stdout.strip()


def record(commit: str) -> dict[str, object]:
    status = (
        "Schema-v13 Poly Pitch preset and scene support passes native, browser/WASM, "
        "Linux portable share, and Windows MinGW/Wine host/share checks. The normal "
        "selected-block flow was reviewed at 320x780, 800x650, and 1280x800. The change "
        "adds no processor or latency; human listening and physical/target-device checks remain open."
    )
    return {
        "name": NAME,
        "date": DATE,
        "category": "flagship browser preset and scene review",
        "source_revision": {
            "implementation": f"kokizzu/multifx commit {commit}",
            "format": "Native preset schema v13; Poly Pitch effect ID 22, effect v1, ten saved numeric controls.",
            "runtime": "HeadlessChrome 151, local prerecorded stereo Guitar-TECHS DI, 48 kHz, 128-frame callbacks.",
        },
        "feature": (
            "Persist all ten Poly Pitch controls across Static, Pedal Shifter, and Drop Tune "
            "presets and scenes in browser, native graph, and portable sharing. Preserve the "
            "remembered Global Mix checkbox while forcing effective Global Mix off in Drop Tune."
        ),
        "verification": {
            "native": "make -s test-preset-document test-preset-graph-runtime test-preset-share passes 1/1 each; native scene recall is finite, audible, and allocation-free.",
            "browser": "Preset/library/edit/process-order/diagnostic and web-test-rig-poly-pitch suites pass with local stereo Guitar-TECHS DI. All three modes recall, static controls survive Drop Tune, and the same source/Worklet continues with no silent transition blocks. Linux browser/native sharing preserves the schema-v13 Poly Pitch scene.",
            "resources": "Isolated browser/WASM reports 491,620 B. Across 67 callbacks at 48 kHz stereo / 128 frames, HeadlessChrome measured 16.2313% average and 37.5% peak callback budget. This noisy host sample is not a target-device estimate. Existing shifter buffering remains 256 samples / 5.333 ms; this work adds no DSP stage.",
            "windows": "make -s test-windows-nam-library-host builds all 150 MinGW targets and passes the Windows preset-host CLI under Wine, including Poly Pitch Save As and sharing. make -s test-windows-preset-share also passes under Wine. No physical WASAPI endpoint was tested.",
            "visual_review": "Normal selected-block flow reviewed at 320x780, 800x650, and 1280x800 without horizontal overflow. Screenshots were marked -revied and removed; none is tracked.",
            "repository_checks": "make -s web-js-check, test-docs, research-verify, jq empty research-state.json, and git diff --check pass.",
            "publication": f"Implementation commit {commit} is published on main and verified at zero ahead/behind.",
        },
        "remaining": [
            "Human listening, physical processor comparison, installed firmware, and sustained target-device timing remain manual.",
            "The next catalogue-order Save rig preset/scene flows and the UI-14d parent remain open.",
            "Physical Windows WASAPI, Linux JACK/PipeWire, and Android device integration are not established by browser, MinGW, or Wine checks.",
        ],
        "qualification": "This persistence checkpoint adds no pitch algorithm and claims no vendor DSP, control, sound, or target-device parity.",
        "implementation_commit": commit,
        "status": status,
    }


def published_base() -> tuple[dict[str, object], str, str]:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize main before ledger work")
    text = subprocess.run(["git", "show", f"{head}:research-state.json"], cwd=ROOT,
                          check=True, capture_output=True, text=True).stdout
    base = json.loads(text)
    if base.get("current_checkpoint", {}).get("name") != PREVIOUS:
        raise ValueError("previous checkpoint changed; inspect research-state.json")
    if len(base.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    return base, text, head


def updated(base: dict[str, object], commit: str) -> dict[str, object]:
    result = copy.deepcopy(base)
    row = record(commit)
    active = {key: row[key] for key in ("name", "date", "category", "implementation_commit", "status")}
    result["completed_checkpoints"].insert(0, copy.deepcopy(row))
    result["active_goal_checkpoints"].insert(0, copy.deepcopy(active))
    result["previous_checkpoint"] = copy.deepcopy(base["current_checkpoint"])
    result["previous_checkpoint_commit"] = base["latest_audit"]["implementation_commit"]
    result["current_checkpoint"] = {key: row[key] for key in ("name", "date", "category", "status")}
    result["latest_audit"] = copy.deepcopy(row)
    cursor = copy.deepcopy(base["continuation_cursor"])
    cursor["next_feature"] = NEXT
    result["continuation_cursor"] = cursor
    result["updated"] = DATE
    return result


def render(base_text: str, state: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", state["completed_checkpoints"][0])
    text = insert_record(text, "active_goal_checkpoints", state["active_goal_checkpoints"][0])
    for key in ("previous_checkpoint", "previous_checkpoint_commit", "current_checkpoint",
                "latest_audit", "continuation_cursor", "updated"):
        text = replace_top_level_value(text, key, state[key])
    if json.loads(text) != state:
        raise ValueError("format-preserving ledger output differs from expected JSON")
    return text


def main(action: str) -> None:
    base, base_text, commit = published_base()
    expected = updated(base, commit)
    current_text = STATE_PATH.read_text(encoding="utf-8")
    current = json.loads(current_text)
    if action == "plan":
        print(f"Poly Pitch checkpoint: completed {len(base['completed_checkpoints'])} -> {len(expected['completed_checkpoints'])}; active {len(base['active_goal_checkpoints'])} -> {len(expected['active_goal_checkpoints'])}; independent queue remains 19.")
    elif action == "test":
        if expected["next_research"] != base["next_research"] or updated(base, commit) != expected:
            raise ValueError("checkpoint idempotence or independent queue test failed")
        render(base_text, expected)
        print("Verified Poly Pitch ledger, queue preservation, and JSON round trip.")
    elif action == "apply":
        if current != base and current != expected:
            raise ValueError("research-state.json has unrelated changes; refusing to overwrite")
        output = render(base_text, expected)
        if current_text != output:
            temp: Path | None = None
            try:
                with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="\n",
                                                 dir=STATE_PATH.parent,
                                                 prefix=".research-state-poly-pitch-",
                                                 suffix=".tmp", delete=False) as stream:
                    stream.write(output)
                    temp = Path(stream.name)
                os.replace(temp, STATE_PATH)
            finally:
                if temp is not None and temp.exists():
                    temp.unlink()
        print(f"Recorded Poly Pitch checkpoint: completed={len(expected['completed_checkpoints'])}, active={len(expected['active_goal_checkpoints'])}, queued=19.")
    elif action == "verify":
        if current != expected:
            raise ValueError("Poly Pitch checkpoint or cursor is missing/inconsistent")
        print(f"Verified Poly Pitch checkpoint: completed={len(current['completed_checkpoints'])}, active={len(current['active_goal_checkpoints'])}, queued=19.")
    else:
        raise ValueError("usage: plan | test | apply | verify")


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("usage: record_poly_pitch_preset_checkpoint.py plan|test|apply|verify")
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
