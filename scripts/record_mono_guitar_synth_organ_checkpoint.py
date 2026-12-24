#!/usr/bin/env python3
"""Record the functional, published Mono Guitar Synth organ checkpoint."""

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
DATE = "2026-12-25"
NAME = "Mono Guitar Synth additive-organ functional implementation"
IMPLEMENTATION_COMMIT = "02c78e398fa2b93cae16279ed6028652b62b306d"
PREVIOUS_CHECKPOINT = "Zoom B1on unmatched-role project scope"
NEXT_FEATURE = (
    "Measure matched Saw and additive-organ Mono Guitar Synth processing in a "
    "controlled quiet-host 48 kHz stereo/128-frame run; record CPU percentiles, "
    "misses, allocations, and state before closing SYN-05. Then continue separate "
    "Defret/Bomber role decisions and remaining source-backed work. Keep real-bass "
    "response, physical playback, and human listening as manual checks."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "project-authored synth waveform and cross-platform continuity",
    "source_revision": {
        "implementation": f"kokizzu/multifx commit {IMPLEMENTATION_COMMIT}",
        "related_manufacturer_source": (
            "Zoom B1on/B1Xon Effect Types and Parameters, ©2014, printed p. 18; "
            "Z-Organ control names do not publish its DSP or sample structure."
        ),
    },
    "feature": (
        "Publish the opt-in project-authored additive-organ waveform as value 5 "
        "on existing Mono Guitar Synth ID 52. Six sine partials at 1x/2x/3x/4x/6x/8x "
        "use fixed weights 0.52/0.20/0.12/0.08/0.05/0.03, and each partial at or "
        "above Nyquist is omitted. Saw and effect-off defaults remain."
    ),
    "verification": {
        "native": (
            "Focused Mono Guitar Synth, preset-document, and preset-graph CTests "
            "pass; the full native CTest run is 265/265. Harmonic ratios, peak "
            "headroom, high-rate alias omission, finite output, gapless configure "
            "transition, and zero process allocations are covered."
        ),
        "browser": (
            "HeadlessChrome 151 passes local prerecorded Guitar-TECHS stereo-DI "
            "Play with scene/preset v2 additive-organ state; browser preset share "
            "and production diagnostics preserve v2 and reject organ in v1."
        ),
        "hosts": (
            "Offline CLI organ render passes; Windows host parser/callback suite "
            "passes 9/9; MinGW Windows core/offline/live-host build completes "
            "174/174 targets."
        ),
        "compatibility": (
            "Native preset schema v11 stage v2 and browser scene schema v21 add "
            "organ while preserving prior v1/v20 choices and the Saw/effect-off defaults."
        ),
        "memory_latency": (
            "A shared read-only 512-float table is 2,048 B; the waveform adds no "
            "per-instance table/buffer, callback allocation, or fixed audio-path "
            "latency. Exact effect object/state bytes and callback CPU are pending."
        ),
        "performance": (
            "The matched Saw/additive-organ benchmark was deliberately deferred: "
            "the 2026-12-25 06:42 host sample showed load average 16.48 and 57.45% "
            "aggregate CPU idle. No DSP percentage is claimed."
        ),
        "docs": (
            "make -s test-docs verifies 325 source requirements / 354 tracked "
            "rows; make -s research-verify passes at the pre-checkpoint count "
            "455/19; JSON and git diff --check pass. The requested "
            "make -s brand-sort-test target is absent from this checkout."
        ),
        "publication": f"Functional implementation is published in {IMPLEMENTATION_COMMIT} on main.",
    },
    "remaining": [
        "Run a controlled matched Saw/additive-organ processor profile and record CPU percentiles, deadline misses, allocations, and exact object/state bytes before marking SYN-05 complete.",
        "Physical output, target-device timing, and human listening remain unverified; this does not claim Zoom Z-Organ controls, DSP, sound, or polyphonic tracking.",
        "The separate Defret and Bomber project-authored role candidates remain open.",
    ],
    "qualification": (
        "Functional and cross-platform publication is complete, but SYN-05 remains "
        "open until controlled processor-cost evidence is recorded. The tracker is "
        "monophonic; the source does not establish an organ sample engine."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": "Functional waveform is published and automated checks pass; controlled CPU/state measurement is pending.",
}

ACTIVE_RECORD = {
    "name": NAME,
    "date": DATE,
    "category": "project-authored synth waveform and cross-platform continuity",
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": "SYN-05 functional behavior is published; controlled CPU/state profiling remains open.",
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Mono Guitar Synth additive-organ functional implementation",
    "status": "Published and functionally verified; controlled CPU/state measurement remains before SYN-05 closure.",
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout


def published_base() -> tuple[dict[str, object], str]:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, head],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )
    base_text = git_text("show", f"{IMPLEMENTATION_COMMIT}:research-state.json")
    return json.loads(base_text), base_text


def validate_base(state: dict[str, object]) -> None:
    if state.get("repository") != "https://github.com/kokizzu/multifx":
        raise ValueError("research state belongs to a different repository")
    if state.get("primary_branch") != "main":
        raise ValueError("research state no longer records main as the primary branch")
    current = state.get("current_checkpoint")
    if not isinstance(current, dict) or current.get("name") != PREVIOUS_CHECKPOINT:
        raise ValueError("the expected prior checkpoint is no longer current")
    if len(state.get("completed_checkpoints", [])) != 455:
        raise ValueError("completed checkpoint count changed; inspect before applying")
    if len(state.get("active_goal_checkpoints", [])) != 215:
        raise ValueError("active checkpoint count changed; inspect before applying")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")
    if not isinstance(state.get("continuation_cursor"), dict):
        raise ValueError("continuation_cursor must remain an object")
    if not isinstance(state.get("capability_audit_cursor"), dict):
        raise ValueError("capability_audit_cursor must remain an object")


def updated_state(base: dict[str, object]) -> dict[str, object]:
    validate_base(base)
    updated = copy.deepcopy(base)
    previous = copy.deepcopy(updated["current_checkpoint"])
    previous_audit = updated["latest_audit"]
    if not isinstance(previous, dict) or not isinstance(previous_audit, dict):
        raise ValueError("previous checkpoint/latest audit must remain objects")
    previous_commit = previous_audit.get("implementation_commit")
    if not isinstance(previous_commit, str):
        raise ValueError("previous audit has no implementation commit")

    updated["previous_checkpoint"] = previous
    updated["previous_checkpoint_commit"] = previous_commit
    updated["current_checkpoint"] = copy.deepcopy(CURRENT)
    updated["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(updated["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    updated["continuation_cursor"] = cursor
    updated["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    updated["active_goal_checkpoints"].insert(0, copy.deepcopy(ACTIVE_RECORD))
    updated["updated"] = DATE
    if len(updated["next_research"]) != 19:
        raise ValueError("checkpoint must preserve the 19-item independent queue")
    return updated


def render_state_text(base_text: str, updated: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", ACTIVE_RECORD)
    for key in (
        "previous_checkpoint_commit", "latest_audit", "previous_checkpoint",
        "current_checkpoint", "continuation_cursor", "updated",
    ):
        text = replace_top_level_value(text, key, updated[key])
    if json.loads(text) != updated:
        raise ValueError("format-preserving ledger update differs from planned JSON")
    return text


def write_atomic(text: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=STATE_PATH.parent,
            prefix=".research-state-mono-synth-organ-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary.write(text)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, STATE_PATH)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def run_tests(base: dict[str, object], base_text: str) -> None:
    updated = updated_state(base)
    if len(updated["completed_checkpoints"]) != 456:
        raise ValueError("checkpoint test: completed count did not increment once")
    if len(updated["active_goal_checkpoints"]) != 216:
        raise ValueError("checkpoint test: active count did not increment once")
    if updated["next_research"] != base["next_research"]:
        raise ValueError("checkpoint test: independent research queue changed")
    if updated["capability_audit_cursor"] != base["capability_audit_cursor"]:
        raise ValueError("checkpoint test: independent capability cursor changed")
    expected_cursor = copy.deepcopy(base["continuation_cursor"])
    expected_cursor["next_feature"] = NEXT_FEATURE
    if updated["continuation_cursor"] != expected_cursor:
        raise ValueError("checkpoint test: continuation cursor changed outside next_feature")
    if any(item.get("name") == NAME for item in base["completed_checkpoints"]):
        raise ValueError("checkpoint test: baseline unexpectedly contains this item")
    if json.loads(render_state_text(base_text, updated)) != updated:
        raise ValueError("checkpoint test: rendered ledger differs from planned state")
    print("Verified functional organ checkpoint, queue/cursor preservation, and JSON round-trip (7 checks).")


def main(action: str) -> None:
    base, base_text = published_base()
    expected = updated_state(base)
    current_text = STATE_PATH.read_text(encoding="utf-8")
    current = json.loads(current_text)
    if action == "plan":
        print(
            "SYN-05 functional checkpoint: completed 455 -> 456; active 215 -> 216; "
            "queued research remains 19; CPU/state profile remains the next feature."
        )
        return
    if action == "test":
        run_tests(base, base_text)
        return
    if action == "apply":
        if current != base and current != expected:
            raise ValueError("research-state.json has unrelated changes; inspect before applying")
        rendered = render_state_text(base_text, expected)
        if current_text != rendered:
            write_atomic(rendered)
        print("Recorded functional SYN-05 checkpoint: completed=456, active=216, queued=19.")
        return
    if action == "verify":
        if current != expected:
            raise ValueError("functional SYN-05 checkpoint or continuation cursor is missing/inconsistent")
        print("Verified functional SYN-05 checkpoint: completed=456, active=216, queued=19.")
        return
    raise ValueError("usage: plan | test | apply | verify")


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("usage: record_mono_guitar_synth_organ_checkpoint.py plan|test|apply|verify")
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
