#!/usr/bin/env python3
"""Record the published ToneGrid-inspired stereo-correlation meter checkpoint."""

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
DATE = "2026-12-22"
NAME = "ToneGrid source adoption — output stereo correlation meter"
IMPLEMENTATION_COMMIT = "f9361b2f51fa40b4c42e6025461dcd9950a85de0"
SOURCE_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
SOURCE_BASE = (
    "https://github.com/gbenselum/tonegrid-source/blob/" + SOURCE_REVISION
)
SOURCES = [
    SOURCE_BASE + "/Source/OutputDspParameters.h",
    SOURCE_BASE + "/Source/Effects/StereoSpread/StereoSpreadProcessor.cpp",
    SOURCE_BASE + "/Source/Effects/StereoSpread/StereoSpreadDeck.h",
    SOURCE_BASE + "/LICENSING.md",
]

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "ToneGrid public source snapshot " + SOURCE_REVISION + "; no device, "
        "firmware, sound, or algorithm parity is claimed."
    ),
    "feature": (
        "Expose a project-authored, block-smoothed left/right correlation "
        "diagnostic for the final stereo output bus in the existing browser, "
        "native graph, WASAPI, and Linux JACK meter paths."
    ),
    "category": "source adoption audit",
    "documented_behavior": (
        "ToneGrid Stereo Spread derives normalized L/R correlation from block "
        "cross-power and channel powers, smooths those block means with a "
        "300 ms one-pole, clamps the result to -1…+1, and reports +1 while idle "
        "or below its near-silence floor. The output value is a diagnostic, not "
        "a mono-compatibility guarantee."
    ),
    "project_behavior": (
        "Multifx calculates the estimate in the existing final Float32 output "
        "meter pass, then exposes it read-only to native, WASAPI, Linux JACK, "
        "and the browser. Mono, idle, and near-silence report +1. Browser uses "
        "one extra float in each of 512 stats-ring blocks (2,048 B total), plus "
        "fixed scalar state; there is no new effect stage, audio buffer, "
        "processing allocation, fixed latency, or inter-effect/device PCM "
        "conversion."
    ),
    "verification": {
        "native_and_hosts": (
            "make -s test-stereo-correlation-meter test-preset-graph-runtime "
            "test-wasapi-preset-graph-processor test-linux-jack-preset-graph "
            "test-android-audio-boundary windows-cross-build pass. Tests cover "
            "dual mono, anti-phase, uncorrelated channels, silence, mono, "
            "non-finite samples, reset, variable block sizes, smoothing, and "
            "disabled tracking. Host callback checks report zero allocations "
            "and no measured deadline misses."
        ),
        "browser_wasm": (
            "make -s web-test-global-input-stage passes in HeadlessChrome 151 "
            "with local prerecorded stereo Guitar-TECHS DI; the visible final "
            "output meter reports an in-range correlation and dual-mono bypass "
            "reports +1. Focused Rhythm Tap, Studio Pan Delay, and Treble Booster "
            "browser checks also pass. Two complete web-smoke-browser runs did "
            "not complete: one hit an audio-capture timeout and another found an "
            "order-sensitive Rhythm Tap endpoint comparison; the focused Rhythm "
            "Tap test passed independently."
        ),
        "memory_and_cpu": (
            "The stats ring adds 2,048 B; no audio workspace or extra callback "
            "allocation is added. The diagnostic is folded into an existing "
            "output sample scan, not an effect, and its incremental callback CPU "
            "was not isolated, so no per-effect DSP percentage is claimed. The "
            "1 ms HeadlessChrome timer cannot provide a precise callback budget."
        ),
        "publication": (
            "Implementation/docs commit f9361b2 is published and verified on "
            "origin/main. The shared Float32 path and prepared 256-frame "
            "effect/preset transitions remain unchanged; endpoint PCM decoding "
            "and encoding still occur at the input and output boundaries."
        ),
    },
    "remaining": [
        "Resolve the full HeadlessChrome suite's order-sensitive capture/comparison failures; individual meter and Rhythm Tap tests pass.",
        "Extend browser pedal skins with bounded faceplate, control, and LED geometry, preserving the last valid skin after invalid metadata.",
        "Continue the pinned-main audit for graph editing/persistence and recorded-session tone-graph restore; keep unsupported branches and assets excluded.",
        "Android APK/device integration and physical Windows/Linux audio timing/listening remain unavailable or manual."
    ],
    "official_source": {"urls": SOURCES},
    "source_urls": SOURCES,
    "source_revision": {"commit": SOURCE_REVISION, "tree": SOURCE_TREE},
    "qualification": (
        "This is a project-authored final-output diagnostic inspired by pinned "
        "ToneGrid behavior. ToneGrid source is AGPL-3.0-only; no source code or "
        "assets were copied. The metric does not prove mono compatibility, "
        "ToneGrid DSP/sound parity, target-device CPU, or hardware behavior."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "Implementation is published on origin/main. Focused native, browser, "
        "host, documentation, and research checks pass; full-browser-suite "
        "failures and physical device checks remain open."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def ensure_source_state(state: dict[str, object]) -> None:
    current = state.get("current_checkpoint")
    latest = state.get("latest_audit")
    if not isinstance(current, dict) or not isinstance(latest, dict):
        raise ValueError("current_checkpoint and latest_audit must be objects")
    if current.get("name") != latest.get("name"):
        raise ValueError("current checkpoint and latest audit are inconsistent")
    if not isinstance(state.get("continuation_cursor"), dict):
        raise ValueError("continuation_cursor must remain an object")
    if not isinstance(state.get("capability_audit_cursor"), dict):
        raise ValueError("capability_audit_cursor must remain an object")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    records = state.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [row for row in records if isinstance(row, dict) and row.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate stereo-correlation records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing stereo-correlation record differs; inspect before replacing")
    return matches[0]


def build_updated_text(source_text: str) -> str:
    source = json.loads(source_text)
    ensure_source_state(source)
    if matching_record(source) is not None:
        return source_text
    updated = copy.deepcopy(source)
    updated["updated"] = DATE
    updated["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    return json.dumps(updated, ensure_ascii=False, indent=2) + "\n"


def require_published_implementation() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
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
    ensure_source_state(state)
    if matching_record(state) is None:
        raise ValueError("stereo-correlation history record has not been applied")
    print(
        "Verified published ToneGrid correlation history; "
        f"completed={len(state['completed_checkpoints'])}, "
        f"queue={len(state['next_research'])}, "
        f"current={state['current_checkpoint']['name']} remains consistent."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    ensure_source_state(state)
    existing = matching_record(state)
    if action == "verify":
        verify_state()
        return 0
    if existing is not None:
        print("ToneGrid correlation record already exists; no state changed.")
        return 0
    updated = json.loads(build_updated_text(json.dumps(state)))
    if action == "plan":
        print(f"implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            "will append one pinned ToneGrid correlation record "
            f"({len(state['completed_checkpoints'])} -> {len(updated['completed_checkpoints'])})"
        )
        print("will preserve current checkpoint, both cursors, and all 19 queued items")
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Appended ToneGrid correlation record for {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
