#!/usr/bin/env python3
"""Plan or record the published Rhythm Tap Balance checkpoint."""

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
EXPECTED_CURRENT = "Fractal FM9-family Rhythm Tap Delay — Global Mix"
CHECKPOINT_NAME = "Fractal FM9-family Rhythm Tap Delay — Balance"
SOURCE_URLS = [
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=6",
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=8",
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
        "Project-authored stereo Balance on existing Rhythm Tap Delay picker "
        "ID 75; no picker or active-model count change."
    ),
    "category": "Delay",
    "picker_index": 75,
    "display_number": 76,
    "official_sources": [
        {
            "title": "Fractal Audio Systems Blocks Guide",
            "url": SOURCE_URLS[0],
            "revision": (
                "November 2026; printed p. 4. Checked 2026-12-11. Common "
                "Balance description: the opposite channel gets quieter; both "
                "wet and dry are affected. No Rhythm Tap range or curve stated."
            ),
        },
        {
            "title": "Fractal Audio Systems Blocks Guide",
            "url": SOURCE_URLS[1],
            "revision": (
                "November 2026; printed p. 8. Checked 2026-12-11. The separate "
                "Output mixer example shows Balance values from -100 to +100; "
                "this is not assumed to specify Rhythm Tap."
            ),
        },
        {
            "title": "Fractal Audio Systems Blocks Guide",
            "url": SOURCE_URLS[2],
            "revision": (
                "November 2026; printed p. 104. Checked 2026-12-11. Rhythm Tap "
                "Mix page lists Balance, Bypass, Bypass Mode, Input Gain, and "
                "Global Mix; the section says the block supports spillover."
            ),
        },
        {
            "title": "FM9 Downloads",
            "url": SOURCE_URLS[3],
            "revision": (
                "Checked 2026-12-11; firmware v12.0 is listed for FM9 Original "
                "and Turbo without a separate Mark II Turbo entry."
            ),
        },
    ],
    "documented_controls": (
        "The November 2026 Blocks Guide's common Mix/Level definition (printed "
        "p. 4) says Balance attenuates the opposite channel and affects both "
        "wet and dry. The Rhythm Tap Mix page (printed p. 104) lists Balance, "
        "but does not specify its numeric range, response curve, or mono behavior. "
        "The separate Output mixer example (printed p. 8) shows -100 to +100; "
        "that value range is not transferred to Rhythm Tap. The Guide lists "
        "firmware-relevant blocks for the FM9 family; FM9 Downloads lists v12.0 "
        "for Original/Turbo but not Mark II Turbo separately."
    ),
    "project_controls": (
        "Existing Delay picker ID 75 has project-authored Balance defaulting to "
        "0% center with a -100..+100% range. Positive values favor right by "
        "linearly attenuating only the left output; negative values favor left "
        "by attenuating only the right. This is applied after wet/dry mixing; "
        "mono is unchanged. Exact center skips the processing loop. Browser/WASM "
        "payload length is 37; Balance is index 36. No vendor law, numeric range, "
        "setting, DSP, or sound parity is claimed."
    ),
    "status": "",
    "verification": {
        "native": (
            "make -s test-rhythm-tap-delay passes endpoint scaling on both wet "
            "and dry stereo audio, bounds and non-finite fallback, mono identity, "
            "and zero process allocations. Offline CLI rejects out-of-range "
            "values and checks both stereo endpoints."
        ),
        "browser": (
            "make -s web-test-rhythm-tap-delay passes HeadlessChrome 151 Play "
            "with existing local prerecorded Guitar-TECHS stereo DI at 48 kHz / "
            "48,000 frames. Separate dry-only and wet-only captures show zero "
            "muted-left peak and zero preserved-right sample error at +100%. "
            "Active WASM effect memory is 1,049,140 B."
        ),
        "windows": (
            "make -s test-windows-host passes parameter parsing, bounds, and the "
            "stereo WASAPI callback regression for dry and delayed wet audio with "
            "zero allocations. make -s windows-cross-build passed after the "
            "Windows live-host CLI help was updated. Physical endpoint playback "
            "was not run."
        ),
        "full_suite": (
            "make -s test passes 168/168 CTests, 13 audio-fixture safety tests, "
            "6 effect-descriptor tests, and 1 Chrome startup-race test. "
            "make -s test-docs verifies 330 source requirements and 352 tracked "
            "rows; make -s inspect-effect-picker confirms 160 rows and Rhythm "
            "Tap ID 75 remains in Delay."
        ),
        "performance": (
            "Three paired Ryzen 9 5950X Linux Release runs use 48 kHz stereo, "
            "128-frame callbacks (2.667 ms budget), four taps, and 20,000 "
            "measured callbacks/profile. Center/+25% p95 shares are "
            "0.383/0.323%, 0.377/0.297%, and 0.293/0.293%. All profiles have "
            "zero deadline misses and process allocations. Changes do not resolve "
            "a stable marginal CPU increment. Native state is 1,049,256 B (+16 B); "
            "active WASM state is 1,049,140 B (+12 B). Balance adds no buffer, "
            "ring storage, or fixed latency."
        ),
        "documentation": (
            "The Fractal brand record, flagship comparison, Effects Matrix, audio "
            "compatibility, README, implementation checklist, and latency report "
            "are synchronized. make -s test-docs and git diff --check pass."
        ),
    },
    "remaining": [
        "Human listening and comparison against a physical Fractal processor remain manual.",
        "Exact FM9 Mark II Turbo applicability and installed firmware are unknown.",
        "Physical Windows output and sustained Android/Linux/Windows device timing remain manual.",
        "Rhythm Tap Bypass Mode and spillover are not implemented in the project.",
        "The Rhythm Tap page does not specify a numeric Balance range, curve, or mono behavior; Output mixer values are not transferred.",
    ],
    "official_source": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "qualification": (
        "The project uses a locally selected center, ±100% range, linear "
        "opposite-channel attenuation, and mono identity. The official guide "
        "documents the general wet/dry and opposite-channel behavior but not "
        "Rhythm Tap's numeric range, response curve, or mono behavior. A separate "
        "Output mixer example is not used as a Rhythm Tap specification. No "
        "Fractal settings, DSP, or sound parity is claimed."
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
        "focused/full tests, local-guitar browser Play, Windows build, and paired "
        "performance checks pass."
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
            "Next source audit: Bypass Mode and spillover for existing Rhythm Tap "
            "Delay ID 75. The November 2026 Blocks Guide (printed pp. 4 and 104) "
            "lists Bypass Mode and spillover but does not enumerate Rhythm Tap's "
            "allowed modes. The FM9 Owner's Manual version 3.x (August 2022, for "
            "Original/Turbo) says series delay tails use MUTE FX IN and parallel "
            "tails use MUTE IN; preset spillover is a separate global Delay/"
            "Reverb/Both option requiring matching block slots/settings. Verify "
            "current exact-model applicability and implement only block behavior "
            "supported by the existing chain. Then resume the six-model queue and "
            "preserve the independent expression-volume, footswitch-display, and "
            "general-research cursors."
        )
    return result


def write_state(state: dict) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        newline="\n",
        dir=ROOT,
        prefix=".research-state-",
        suffix=".tmp",
        delete=False,
    ) as temporary:
        json.dump(state, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, STATE_PATH)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    head = git_value("rev-parse", "HEAD")
    already_current = (
        isinstance(state.get("current_checkpoint"), dict)
        and state["current_checkpoint"].get("name") == CHECKPOINT_NAME
    )
    result = updated_state(state, head)
    print(f"Checkpoint: {CHECKPOINT_NAME} (Delay picker ID 75)")
    print(f"Feature commit: {head}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    print(f"Active-goal checkpoints: {len(result['active_goal_checkpoints'])}")
    print(f"Queued research items: {len(result['next_research'])}")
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
    write_state(result)
    print("Updated current/latest/previous state, capability cursor, and histories.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
