#!/usr/bin/env python3
"""Plan or record the Fractal-family Chorus Right Delay Width checkpoint."""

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
    "Fractal FM9-family Chorus LFO Phase — project-authored stereo phase separation"
)
CHECKPOINT_NAME = (
    "Fractal FM9-family Chorus Right Delay Width — project-authored right-channel base-delay scaling"
)
FEATURE_URL = (
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf"
)
DOWNLOADS_URL = "https://www.fractalaudio.com/fm9-downloads/"

CHECKPOINT = {
    "name": CHECKPOINT_NAME,
    "date": "2026-12-15",
    "device": (
        "Fractal FM9 Mark II Turbo comparison candidate; exact Blocks Guide "
        "applicability and installed firmware remain unknown."
    ),
    "feature": (
        "Project-authored Chorus Right Delay Width on the existing Modulation "
        "ID 16; no picker row, model membership, or active-inventory change."
    ),
    "category": "Modulation",
    "picker_index": 16,
    "display_number": 17,
    "documented_controls": (
        "The November 2026 Fractal Audio Blocks Guide, printed p. 26, describes "
        "Chorus Width as reducing the right delay from the selected Delay Time "
        "toward 1 ms over 0–100%. It gives no default or interpolation curve. "
        "The family guide and FM9 downloads do not establish exact Mark II Turbo "
        "applicability or installed firmware."
    ),
    "project_controls": (
        "TabletFX adds a project-authored 0–100% Right Delay Width control to "
        "Chorus ID 16, default 0%. The project linearly moves the stereo right "
        "base delay toward 1 ms while retaining existing LFO modulation; mono "
        "ignores it. Zero follows the legacy path exactly. The control reuses "
        "existing delay storage and smoothing, adds no audio buffer or fixed "
        "latency, and does not allocate in processing. Current reported state "
        "is 34,912 B native / 34,884 B browser/WASM at 48 kHz stereo."
    ),
    "verification": {
        "native": (
            "make -s test-fractal-chorus-width passes 1/1. Tests cover 0/50/100%, "
            "bounds, interaction with existing Chorus parameters, voice/LFO "
            "behavior, smooth transitions, finite output, and zero processing "
            "allocations."
        ),
        "browser": (
            "make -s web-test-fractal-chorus-width passes HeadlessChrome 151 with "
            "20 Play captures of local 48 kHz stereo Guitar-TECHS DI. The 50% and "
            "100% Width captures differ from default by RMS 0.0319545 and "
            "0.0315697; active WASM effect memory is 34,884 B. The stale Play "
            "capture counter was corrected from 18 to 20."
        ),
        "windows": (
            "make -s test-windows-fractal-chorus-width passes 1/1 for the "
            "portable WASAPI host/parser/processor route. make -s "
            "windows-cross-build compiles all 136 MinGW targets, including the "
            "Windows live host and Width test binary. Physical Windows endpoint "
            "playback remains untested."
        ),
        "audio_io_boundary": (
            "WASAPI decodes endpoint PCM once into the float capture ring; the "
            "shared effect chain passes float32 spans through every effect; the "
            "render boundary encodes the final block once. Channel mapping is "
            "only at chain entry/exit when layouts differ. There is no software "
            "ADC/DAC or per-effect PCM conversion. Browser AudioWorklet audio is "
            "Float32. Android/Linux live adapters are not implemented and must "
            "preserve these boundaries."
        ),
        "performance": (
            "AMD Ryzen 9 5950X Release, 48 kHz stereo/128 frames (2.6667 ms "
            "budget), 3,000 warm-up and 20,000 measured callbacks per profile. "
            "Width 0/50/100 p50/p95/p99/p99.9/max budget shares are respectively "
            "0.084/0.146/0.153/0.449/2.084%, "
            "0.084/0.107/0.173/0.413/1.896%, and "
            "0.084/0.150/0.168/0.440/0.641%; each has 0/20,000 deadline misses. "
            "The observed p50 span is 0.02 us and is not a stable marginal-cost "
            "estimate. Host load was about 11.65/9.21/10.54 on 32 logical CPUs. "
            "These are desktop processor-call measurements, not device or full-"
            "chain estimates."
        ),
        "documentation": (
            "brand/FRACTAL.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, "
            "LATENCY_AND_QUALITY.md, IMPLEMENTATION_CHECKLIST.md, and the root "
            "progress checklist record source scope, project behavior, tests, "
            "performance, conversion boundaries, and unresolved work."
        ),
    },
    "remaining": [
        "Integrate and test the complete user-facing preset load/switch path; the prepared graph-switch primitive passes, but the app load path is not implemented.",
        "Human listening and physical Fractal comparison remain manual.",
        "Exact FM9 Mark II Turbo applicability and installed firmware remain unknown.",
        "Physical Windows endpoint playback and sustained low-load Android/Linux/Windows device timing remain manual.",
        "Do not claim Fractal control defaults, interpolation curve, DSP, algorithm, or sound parity.",
    ],
    "official_sources": [
        {
            "title": "Fractal Audio Systems Blocks Guide",
            "url": FEATURE_URL,
            "revision": (
                "November 2026 edition, printed p. 26; rechecked 2026-12-15. "
                "Chorus Width reduces the right delay toward 1 ms over 0–100%; "
                "no default or interpolation curve is stated."
            ),
        },
        {
            "title": "FM9 Downloads and firmware compatibility",
            "url": DOWNLOADS_URL,
            "revision": (
                "Checked 2026-12-11. Firmware v12.0 listing names FM9 Original "
                "and FM9 Turbo, not Mark II Turbo separately; installed firmware "
                "is unknown."
            ),
        },
    ],
    "official_source": {"urls": [FEATURE_URL, DOWNLOADS_URL]},
    "source_urls": [FEATURE_URL, DOWNLOADS_URL],
    "qualification": (
        "Project-authored control on existing Modulation Chorus ID 16. The "
        "published guide is family-level; exact FM9 Mark II Turbo applicability "
        "and installed firmware remain unknown. Preserve the single-float-stream "
        "input/output conversion boundary. Inventory membership and picker IDs "
        "do not change."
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
    if head != git("rev-parse", "origin/main"):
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
        f"Implementation/docs commit {head} is verified on origin/main. Native, "
        "browser/WASM local-guitar Play, WASAPI tests, MinGW compilation, and "
        "docs/research checks pass. User-facing preset integration and "
        "hardware/listening checks remain open."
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
    print(f"Implementation commit: {head}")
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
