#!/usr/bin/env python3
"""Plan or record the published Rhythm Tap Global Mix checkpoint."""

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
EXPECTED_CURRENT = "Fractal FM9-family Rhythm Tap Delay — effect-input gain"
CHECKPOINT_NAME = "Fractal FM9-family Rhythm Tap Delay — Global Mix"
SOURCE_URLS = [
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=6",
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
        "Project-authored effect-local Global Mix on existing Rhythm Tap Delay "
        "picker ID 75; no picker or active-model count change."
    ),
    "category": "Delay",
    "picker_index": 75,
    "display_number": 76,
    "official_sources": [
        {
            "title": "Fractal Audio Systems Blocks Guide",
            "url": SOURCE_URLS[0],
            "revision": (
                "November 2026; printed p. 4. Checked 2026-12-11. Defines "
                "Global Mix as an opt-in ±50% offset through global Effects Mix."
            ),
        },
        {
            "title": "Fractal Audio Systems Blocks Guide",
            "url": SOURCE_URLS[1],
            "revision": (
                "November 2026; printed p. 104. Checked 2026-12-11. Lists "
                "Global Mix on the Rhythm Tap Mix page; does not state its mix law."
            ),
        },
        {
            "title": "FM9 Downloads",
            "url": SOURCE_URLS[2],
            "revision": (
                "Checked 2026-12-11; v12.0 is listed for FM9 Original and Turbo, "
                "without a separate Mark II Turbo entry."
            ),
        },
    ],
    "documented_controls": (
        "The November 2026 Blocks Guide's common Mix/Level definitions (printed "
        "p. 4) describe Global Mix as an opt-in ±50% offset applied using the "
        "global Effects Mix parameter. The Rhythm Tap Mix page (printed p. 104) "
        "lists Global Mix. Neither passage defines the Rhythm Tap-specific "
        "combination equation or guarantees concurrent availability with other "
        "blocks. The FM9 Downloads page lists v12.0 for Original/Turbo but not "
        "Mark II Turbo separately; device firmware is unknown."
    ),
    "project_controls": (
        "Existing Delay picker ID 75 has a project-authored Global Mix switch "
        "defaulting Off and an offset defaulting to 0 percentage points, bounded "
        "to ±50 pp. When enabled, effective Mix is "
        "clamp(base Mix + offset pp / 100, 0, 1). This remains effect-local; "
        "there is no shared preset/global Effects Mix assignment, and no Fractal "
        "mix-law, setting, DSP, or sound parity is claimed. Browser/WASM payload "
        "length is 36; Global Mix enable and offset are indices 34 and 35. The "
        "effective value is calculated when parameters change, adding no state, "
        "per-sample operation, buffer, ring storage, fixed latency, or callback "
        "allocation."
    ),
    "status": "",
    "verification": {
        "native": (
            "make -s test-rhythm-tap-delay passes defaults, disabled-offset "
            "identity, additive-equivalence, endpoint clamps, coexistence with "
            "Input Gain, bounds/non-finite handling, and no process allocation. "
            "Offline CLI assertions verify the equivalent Mix output and reject "
            "offsets outside ±50 pp."
        ),
        "browser": (
            "make -s web-test-rhythm-tap-delay passes HeadlessChrome 151 Play "
            "with the existing local prerecorded Guitar-TECHS stereo DI at "
            "48 kHz / 48,000 frames. Enabled +25 pp at base Mix 25% matches "
            "static Mix 50%; +50 pp and −50 pp match the 100% and 0% endpoints "
            "with maximum sample error 0. The latest capture reports peak "
            "0.1428316, 90,368 active samples, and 1,049,128 B active WASM state."
        ),
        "windows": (
            "make -s test-windows-host passes the WASAPI parser and callback "
            "regressions for defaults, range, invalid values, wrong-effect "
            "rejection, finite configured output, and zero callback allocations. "
            "make -s windows-cross-build passes the MinGW live-host build. "
            "Physical Windows endpoint playback was not run."
        ),
        "full_suite": (
            "make -s test passes 168/168 CTests, 13 audio-fixture safety tests, "
            "6 effect-descriptor tests, and 1 Chrome startup-race test. "
            "make -s test-docs verifies 330 source requirements and 352 tracked rows."
        ),
        "performance": (
            "The fresh three-run Ryzen 9 5950X Linux Release benchmark uses "
            "48 kHz stereo, 128-frame callbacks (2.6667 ms budget), and 20,000 "
            "measured calls/profile. Global Mix Off/On p95 shares are "
            "0.635/0.501%, 0.368/0.471%, and 0.302/0.296%; changes vary in sign, "
            "so no stable marginal CPU cost is established. Every profile had "
            "zero deadline misses and process allocations. Native state remains "
            "1,049,240 B; active WASM effect state remains 1,049,128 B."
        ),
        "documentation": (
            "Canonical brand/FRACTAL.md, flagship comparison, Effects Matrix, "
            "audio compatibility, README, implementation checklist, and latency "
            "report are synchronized. The previous browser fixture-length "
            "self-test failure was corrected in commit 85102e6674640c2c5d17a54df64e2da4116a957a; "
            "the full suite passes now."
        ),
    },
    "remaining": [
        "Human listening and physical comparison against a Fractal processor remain manual.",
        "Exact FM9 Mark II Turbo applicability and installed firmware are unknown.",
        "Physical Windows output and sustained Android/Linux/Windows device timing remain manual.",
        "Balance, Bypass Mode, and spillover remain incomplete on the project Rhythm Tap stage.",
        "The guide does not publish the Rhythm Tap-specific Global Mix equation; this project offset is not Fractal parity.",
    ],
    "official_source": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "qualification": (
        "The project-only control adds a local clamped percentage-point offset "
        "to Rhythm Tap's stored Mix and does not expose Fractal's shared "
        "preset/global Effects Mix assignment. The November 2026 guide documents "
        "the control and common scope, not the algorithm-specific equation or "
        "the project's bounds/defaults/DSP. No settings, DSP, or sound parity "
        "is claimed."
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
        f"Implementation commit {head} is verified at origin/main ({head}); "
        "focused/full tests, local-guitar browser, Windows build, and paired "
        "performance checks pass. The prior broad browser self-test fixture-length "
        "failure was corrected in commit 85102e6674640c2c5d17a54df64e2da4116a957a."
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
    cursor = result.get("capability_audit_cursor")
    if isinstance(cursor, dict):
        cursor["next_feature"] = (
            "Next source-audited candidate: project-authored Balance for existing "
            "Rhythm Tap Delay ID 75. The November 2026 Blocks Guide common control "
            "definition says Balance attenuates the opposite channel and affects "
            "wet and dry output; it gives no Rhythm Tap range, law, or mono behavior. "
            "Use a centered identity default and clearly project-authored limits; "
            "then resume the six-model comparison queue and retain the independent "
            "expression-volume, footswitch-display, and general-research cursors."
        )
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
    print("Updated current/latest/previous state, capability cursor, and histories.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
