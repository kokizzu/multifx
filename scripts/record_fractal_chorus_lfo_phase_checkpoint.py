#!/usr/bin/env python3
"""Plan or record the Fractal-family Chorus LFO Phase checkpoint."""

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
EXPECTED_CURRENT = "Fractal FM9-family Multi-Delay Drive stage — project-authored Echo Drive"
CHECKPOINT_NAME = (
    "Fractal FM9-family Chorus LFO Phase — project-authored stereo phase separation"
)
FEATURE_URL = "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf"
DOWNLOADS_URL = "https://www.fractalaudio.com/fm9-downloads/"

CHECKPOINT = {
    "name": CHECKPOINT_NAME,
    "date": "2026-12-15",
    "device": "Fractal FM9 Mark II Turbo comparison candidate; exact Blocks Guide applicability and installed firmware remain unknown.",
    "feature": "Project-authored stereo Chorus LFO Phase control on existing Modulation ID 16; no picker row, model membership, or instrument-count change.",
    "category": "Modulation",
    "picker_index": 16,
    "display_number": 17,
    "documented_controls": (
        "The November 2026 Fractal Audio Blocks Guide, printed pp. 26 and 111, describes Chorus LFO Phase as the phase difference between left and right voices: 0 degrees is in phase, 180 degrees is opposite, intermediate settings are allowed, and Phase has no effect on Random. This project Chorus has a sine LFO only. The Guide family and current FM9 firmware listings do not establish exact FM9 Mark II Turbo applicability or installed firmware."
    ),
    "project_controls": (
        "TabletFX adds project-authored 0..180 degree LFO phase separation to existing Modulation Chorus ID 16 (display 17), with 180 degrees as the compatibility-preserving default. Mono ignores the setting. Existing parameter smoothing is reused; setup precomputes the phase values, and the callback uses an inexpensive complex rotation only for an active ramp or intermediate phase. It adds 48 B to the reported Chorus state in both native and browser/WASM builds (34,904 B native / 34,872 B WASM at 48 kHz stereo), with no new delay storage, audio buffer, fixed latency, or process allocation."
    ),
    "verification": {
        "native": (
            "make -s test-fractal-chorus-tempo passes the focused Chorus tests and offline CLI tests. Coverage includes defaults, bounds, intermediate phase, smooth retargeting, multi-voice stereo behavior, mono behavior, non-finite CLI rejection, and zero process allocations."
        ),
        "browser": (
            "make -s web-test-fractal-chorus-tempo passes HeadlessChrome 151 at 48 kHz stereo / 48,000 frames using the existing local Guitar-TECHS DI. The 18 Play captures verify UI default/bounds, WASM parameter delivery, and audio change; opposite versus aligned phase RMS difference is 0.04270023387901161. Active effect state is 34,872 B."
        ),
        "windows": (
            "make -s test-windows-host passes 9/9 WASAPI host tests, including Chorus phase option parsing, wrong-effect rejection, callback output, and zero callback allocations. make -s windows-cross-build compiles all 134 MinGW targets, including the shared DSP, offline renderer, live host, and tests. Physical Windows endpoint playback is untested."
        ),
        "audio_io_boundary": (
            "The WASAPI backend reads supported endpoint PCM into the float capture ring once, calls the shared float32 effect chain, then writes the final float block to the render endpoint format once. Every Effect::process receives a float span; there is no per-effect PCM conversion or software ADC/DAC. Browser AudioWorklet samples are Float32. Actual ADC/DAC conversion occurs in the audio interface. Android/Linux live host adapters are not implemented and must preserve these boundaries."
        ),
        "performance": (
            "AMD Ryzen 9 5950X Release, 48 kHz stereo/128 frames (2.6667 ms callback budget), 3,000 warm-up and 20,000 measured calls/profile. At 180 degrees, p50/p95/p99/p99.9/max is 0.087/0.127/0.144/0.375/0.882 percent of budget; at 90 degrees it is 0.089/0.090/0.146/0.390/0.621 percent. The host had load average about 10.7/10.8/10.5 on 32 CPUs, so this one sequential run does not resolve incremental cost; median difference is 0.04 microseconds and p95 reverses direction. Both maxima remained below one callback budget. Native process-allocation regression reports zero allocations. Measurements are project processor-call costs, not Fractal DSP or target-device guarantees."
        ),
        "documentation": (
            "brand/FRACTAL.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, IMPLEMENTATION_CHECKLIST.md, LATENCY_AND_QUALITY.md, and this state record describe source scope, project behavior, CPU/memory, conversion boundaries, and remaining uncertainty."
        ),
    },
    "remaining": [
        "Human listening and physical Fractal comparison remain manual.",
        "Exact FM9 Mark II Turbo applicability and installed firmware remain unknown.",
        "Physical Windows endpoint playback and sustained Android/Linux/Windows target-device timing remain manual.",
        "Do not claim Fractal parameter defaults, algorithm, routing, DSP, latency, or sound parity.",
    ],
    "official_sources": [
        {
            "title": "Fractal Audio Systems Blocks Guide",
            "url": FEATURE_URL,
            "revision": "November 2026 edition, printed pp. 26 and 111; rechecked 2026-12-15. LFO Phase defines 0 degree in-phase and 180 degree opposite behavior, permits intermediate angles, and has no effect on Random.",
        },
        {
            "title": "FM9 Downloads and firmware compatibility",
            "url": DOWNLOADS_URL,
            "revision": "Checked 2026-12-11. Firmware v12.0 listing names FM9 Original and FM9 Turbo, not Mark II Turbo separately; installed firmware is unknown.",
        },
    ],
    "official_source": {"urls": [FEATURE_URL, DOWNLOADS_URL]},
    "source_urls": [FEATURE_URL, DOWNLOADS_URL],
    "qualification": (
        "Project-authored control on existing Modulation Chorus ID 16. The published guide behavior is family-level; exact FM9 Mark II Turbo applicability and installed firmware remain unknown. Preserve the single-float-stream input/output conversion boundary. Inventory membership and picker IDs do not change."
    ),
}


def git(*arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()


def published_head() -> str:
    remote_url = git("remote", "get-url", "origin")
    if remote_url not in {
        "ssh://git@github.com/kokizzu/multifx.git",
        "git@github.com:kokizzu/multifx.git",
        "https://github.com/kokizzu/multifx.git",
    }:
        raise ValueError(f"unexpected origin repository: {remote_url}")
    if git("branch", "--show-current") != "main":
        raise ValueError("checkpoint must be applied on the verified main branch")
    if git("config", "branch.main.remote") != "origin" or \
            git("config", "branch.main.merge") != "refs/heads/main":
        raise ValueError("main must track origin/main")
    head = git("rev-parse", "HEAD")
    upstream = git("rev-parse", "origin/main")
    if head != upstream:
        raise ValueError("HEAD must equal freshly fetched origin/main before applying the checkpoint")
    return head


def insert_or_replace(records: list, value: dict) -> None:
    for index, record in enumerate(records):
        if (isinstance(record, dict) and record.get("name") == value.get("name")
                and record.get("date") == value.get("date")):
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def updated_state(state: dict, head: str) -> dict:
    current = state.get("current_checkpoint")
    if not isinstance(current, dict):
        raise ValueError("current_checkpoint must remain an object")
    if current.get("name") == EXPECTED_CURRENT:
        previous = copy.deepcopy(current)
    elif (current.get("name") == CHECKPOINT_NAME and
          current.get("date") == CHECKPOINT["date"]):
        previous = copy.deepcopy(state.get("previous_checkpoint"))
        if not isinstance(previous, dict):
            raise ValueError("the previous checkpoint is missing")
    else:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")

    result = copy.deepcopy(state)
    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["implementation_commit"] = head
    checkpoint["status"] = (
        f"Implementation/docs commit {head} is verified on origin/main at zero ahead/behind. "
        "Native, offline CLI, browser/WASM local-guitar Play, WASAPI tests, MinGW build, "
        "and docs/research checks pass; manual/device and low-load timing checks remain."
    )
    if not any(
        isinstance(item, dict) and item.get("name") == previous.get("name")
        and item.get("date") == previous.get("date")
        for item in result["completed_checkpoints"]
    ):
        result["completed_checkpoints"].append(copy.deepcopy(previous))
    insert_or_replace(result["completed_checkpoints"], checkpoint)
    insert_or_replace(result["active_goal_checkpoints"], checkpoint)
    result["updated"] = checkpoint["date"]
    result["previous_checkpoint_commit"] = head
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = copy.deepcopy(checkpoint)
    # Keep both independent cursors exactly as recorded; this feature does not advance them.
    if result["continuation_cursor"] != state["continuation_cursor"] or \
            result["capability_audit_cursor"] != state["capability_audit_cursor"]:
        raise ValueError("independent research cursors changed unexpectedly")
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    head = published_head()
    result = updated_state(state, head)
    print(f"Checkpoint: {CHECKPOINT_NAME} (Modulation ID 16 / display 17)")
    print(f"Feature commit: {head}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    print("Independent continuation and capability cursors: preserved")
    if mode == "plan":
        print("Plan only; research-state.json unchanged")
        return 0
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=ROOT,
        prefix=".research-state-", suffix=".tmp", delete=False,
    ) as temporary:
        json.dump(result, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, STATE_PATH)
    print("Updated checkpoint history and latest/current/previous state.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
