#!/usr/bin/env python3
"""Plan or record the published Rhythm Tap Input Gain checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
EXPECTED_CURRENT = (
    "Melofty AXOM MAX Delay High/Low Cut release-note follow-up — "
    "generic Standard Delay ID 21"
)
CHECKPOINT_NAME = "Fractal FM9-family Rhythm Tap Delay — effect-input gain"
SOURCE_URLS = [
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=104",
    "https://www.fractalaudio.com/fm9-downloads/",
]
CHECKPOINT = {
    "name": CHECKPOINT_NAME,
    "date": "2026-12-11",
    "device": (
        "Fractal FM9 family; exact Mark II Turbo applicability and installed "
        "firmware remain unknown."
    ),
    "feature": (
        "Project-authored effect-input gain on existing Rhythm Tap Delay "
        "picker ID 75; no inventory or picker-count change."
    ),
    "category": "Delay",
    "picker_index": 75,
    "display_number": 76,
    "official_sources": [
        {
            "title": "Fractal Audio Systems Blocks Guide",
            "url": SOURCE_URLS[0],
            "revision": (
                "November 2026; printed pp. 4 and 104. Checked 2026-12-11. "
                "Input Gain feeds the effect processor and does not affect dry audio."
            ),
        },
        {
            "title": "FM9 Downloads",
            "url": SOURCE_URLS[1],
            "revision": (
                "Checked 2026-12-11; firmware v12.0 is listed for FM9 Original "
                "and Turbo, without a separate Mark II Turbo entry."
            ),
        },
    ],
    "documented_controls": (
        "The November 2026 Blocks Guide lists Input Gain on the Rhythm Tap Mix "
        "page (printed p. 104). The common definition (printed p. 4) says it "
        "changes the signal fed to the effect processor and has no effect on "
        "dry signal. The Guide publishes no Rhythm Tap Input Gain range or "
        "default. FM9 Downloads lists v12.0 for Original/Turbo but does not "
        "separately name Mark II Turbo; installed firmware and exact revision "
        "applicability remain unknown."
    ),
    "project_controls": (
        "Existing Delay picker ID 75 now has project-authored Input Gain "
        "−24…+12 dB, default 0 dB. It scales samples written into delay storage "
        "only; immediate dry output and feedback return are unchanged. The "
        "cached linear gain is calculated on parameter updates and unity skips "
        "the multiply. Browser/WASM payload count is 34, with gain at index 33. "
        "The existing ring, fixed latency and process allocations are unchanged; "
        "state increases by 8 B. No Fractal controls, numeric settings, DSP, or "
        "sound parity is claimed."
    ),
    "status": (
        "Implementation commit a99d7582b7f0db787fe901fd9dc4185c3c3c8300 is "
        "verified on origin/main; docs and the ledger are recorded in the next "
        "published commit."
    ),
    "verification": {
        "native": (
            "make -s test passes 168/168 CTests, 13 fixture-safety checks, and "
            "6 effect-descriptor checks. Focused native tests verify 0 dB default, "
            "2× delayed output at +6.0206 dB, exact dry-only output equality, "
            "bounds, non-finite-value safety, and zero allocations at non-unity gain. "
            "Offline CLI tests verify gain routing and reject values outside bounds."
        ),
        "browser": (
            "make -s web-test-rhythm-tap-delay passes HeadlessChrome 151 with "
            "local prerecorded Guitar-TECHS DI at 48 kHz stereo / 48,000 frames. "
            "The +6.0206 dB wet RMS ratio is 1.9952623; default peak is 0.1428316, "
            "the 40 ms repeat peak is 0.1013918, and the 1,500 ms repeat peak is 0. "
            "Active WASM effect state is 1,049,128 B."
        ),
        "windows": (
            "Full CTest includes the Windows WASAPI parser/callback test, which "
            "passes range, routing, audible echo, finite-output, and no-callback-"
            "allocation assertions. make -s windows-cross-build passes the MinGW "
            "host build. Physical Windows playback was not run."
        ),
        "performance": (
            "make -s bench-rhythm-tap-input-gain runs three paired 20,000-call "
            "profiles at 48 kHz stereo / 128 frames on a Ryzen 9 5950X Release "
            "build. All profiles have zero deadline misses and process allocations. "
            "p95 unity/+6.0206 dB pairs are 0.510/0.464%, 0.317/0.410%, and "
            "0.448/0.316% of the 2.6667 ms callback budget; variation in sign means "
            "no stable marginal delta is established. Native state is 1,049,240 B; "
            "active WASM state is 1,049,128 B; no ring, buffer, or fixed latency is added."
        ),
        "documentation": (
            "Canonical Fractal record, comparison, effects matrix, implementation "
            "checklist, audio compatibility note, README, latency report, and "
            "research-state are synchronized. Documentation/research validation "
            "is recorded in the published ledger commit."
        ),
    },
    "remaining": [
        "Human listening and comparison against a physical Fractal processor remain manual.",
        "Balance, Bypass Mode, Global Mix, and spillover are not implemented; no Fractal parity is claimed.",
        "Exact FM9 Mark II Turbo applicability and installed firmware are unknown.",
        "Physical Windows output and sustained Android/Linux/Windows device timing remain manual.",
        "The broad make -s web-test self-test reported missing browser fixture/state markers; its cause remains to be diagnosed. The focused Rhythm Tap browser test passes.",
    ],
    "official_source": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "qualification": (
        "This adds a project-authored effect-input gain control to existing "
        "Rhythm Tap Delay ID 75 and adds no picker row. The official guide "
        "documents the input-gain role and dry-path behavior, not the project "
        "bounds, default, DSP, routing implementation, or sound."
    ),
}


def git_value(*arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def updated_state(state: dict, head: str) -> dict:
    current = state.get("current_checkpoint")
    if isinstance(current, dict) and current.get("name") == CHECKPOINT_NAME:
        return copy.deepcopy(state)
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")

    result = copy.deepcopy(state)
    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["status"] = (
        f"Implementation commit a99d7582b7f0db787fe901fd9dc4185c3c3c8300 is "
        f"verified at origin/main ({head}); focused/full tests, local-guitar "
        "browser, Windows build, and paired performance checks pass. The broad "
        "browser self-test still has a fixture/state-marker failure."
    )
    previous = copy.deepcopy(current)
    result["completed_checkpoints"].append(copy.deepcopy(checkpoint))
    result["active_goal_checkpoints"].append(copy.deepcopy(checkpoint))
    result["updated"] = CHECKPOINT["date"]
    result["previous_checkpoint_commit"] = head
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = copy.deepcopy(checkpoint)
    return result


def apply_checkpoint(state: dict, head: str) -> None:
    result = updated_state(state, head)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=ROOT,
        prefix=".research-state-", suffix=".tmp", delete=False,
    ) as temporary:
        json.dump(result, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, STATE_PATH)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    head = git_value("rev-parse", "HEAD")
    current = state.get("current_checkpoint", {})
    already_current = current.get("name") == CHECKPOINT_NAME
    result = updated_state(state, head)
    print(f"Checkpoint: {CHECKPOINT_NAME} (Delay picker ID 75)")
    print(f"Feature commit: {head}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    print(f"Active-goal checkpoints: {len(result['active_goal_checkpoints'])}")
    print(f"Previous checkpoint: {EXPECTED_CURRENT}")
    if already_current:
        print("Already current; research-state.json unchanged")
        return 0
    if mode == "plan":
        print("Plan only; research-state.json unchanged")
        return 0
    upstream = git_value("rev-parse", "origin/main")
    if head != upstream:
        raise ValueError("HEAD must equal freshly fetched origin/main before applying")
    apply_checkpoint(state, head)
    print("Updated current/latest/previous state and checkpoint histories; queues preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
