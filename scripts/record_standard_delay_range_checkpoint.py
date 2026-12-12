#!/usr/bin/env python3
"""Plan/apply the published 16-second Standard Delay research checkpoint."""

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
EXPECTED_CURRENT = "Six-model flagship comparison source reconciliation"
EXPECTED_NEXT_FEATURE = (
    "Implement a project-authored maximum delay of 16,000 ms on existing Standard Delay ID 21, "
    "retaining its 350 ms default and picker membership. Measure ring memory, callback-budget "
    "CPU share, latency, and allocations at the current and extended capacities; verify native, "
    "prerecorded-guitar browser/WASM, and Windows paths."
)
NEXT_FEATURE = (
    "Audit the remaining documented HeadRush Prime C-Verb file-format and multichannel IR "
    "behavior; check existing decoder dependencies and architecture before choosing a minimal, "
    "source-qualified implementation or retaining the gap."
)
CHECKPOINT = {
    "name": "Fractal FM9-family Delay block 16-second ceiling — project-authored Standard Delay ID 21",
    "date": "2026-12-12",
    "device": (
        "Fractal FM9 family; the Blocks Guide does not identify exact FM9 Mark II Turbo "
        "applicability, and installed hardware firmware is unknown."
    ),
    "feature": (
        "Extend existing Standard Delay ID 21 to a project-authored 16,000 ms maximum while "
        "preserving the 350 ms default, Delay category, picker membership, and active model count."
    ),
    "category": "Delay",
    "picker_index": 21,
    "display_number": 22,
    "documented_controls": (
        "The Fractal Audio Blocks Guide cover says November 2026; printed p. 3 lists the general "
        "FM9 Delay block as supporting up to 16 seconds and shows two FM9 Delay instances. The "
        "FM9 Downloads page, checked 2026-12-12, describes the recommended guide as covering "
        "Axe-Fx III/FM3 and lists firmware v12.0 for FM9 Original/Turbo, not Mark II Turbo by "
        "name. This does not establish the maximum for every Delay algorithm or exact Mark II "
        "Turbo/installed-firmware applicability."
    ),
    "project_controls": (
        "Standard Delay ID 21 now has a project-authored 1–16,000 ms range and keeps its 350 ms "
        "default. The change does not add a picker row or change active model count. At 48 kHz "
        "stereo the preallocated float ring is 6,144,008 B, +5,376,000 B from the previous "
        "two-second web/WASAPI capacity; native effect state is 6,144,832 B and browser/WASM "
        "effect memory is 6,144,648 B. Other dedicated Delay algorithms retain their own "
        "capacities. No additional fixed latency or processing allocation is introduced."
    ),
    "status": (
        "Feature implementation commit is verified on upstream origin/main; native, offline CLI, "
        "local-guitar browser/WASM Play/capture, Windows processor, MinGW, documentation, and "
        "full-suite checks pass. Manual listening and target-device checks remain."
    ),
    "verification": {
        "native": (
            "make -s test-standard-delay-range passes exact default and 16,000 ms settings, "
            "48 kHz stereo ring-size delta, exact 16-second echo frame, immediate dry path, and "
            "zero process allocations. The full make -s test suite passes 178/178 CTests, 13 "
            "audio-fixture checks, 6 effect-descriptor checks, Chrome startup, and documentation."
        ),
        "offline_cli": (
            "The existing scripts/test_offline_cli.py suite includes a PCM16 impulse regression "
            "at 8 kHz: --delay-ms 16000 emits no earlier wet sample and returns the impulse at "
            "exactly frame 128000."
        ),
        "browser": (
            "make -s web-test-standard-delay-range passes in HeadlessChrome 151 at 48 kHz stereo "
            "using the existing local prerecorded Guitar-TECHS DI and normal Play/capture path. "
            "The UI reports Delay category, 1–16,000 ms, and 350 ms default. At 16,000 ms the "
            "WASM reports 6,144,648 B effect memory, 94,893,116 B chain memory, and "
            "100,663,296 B allocated memory; active-vs-bypass capture RMS difference is "
            "0.0253057."
        ),
        "windows": (
            "The focused portable WASAPI processor/parser regression passes 350 ms default, "
            "1/16,000 ms bounds, invalid/wrong-effect rejection, exact 16-second stereo ring "
            "memory, immediate dry path, finite output, and zero callback allocations. This is "
            "not physical Windows endpoint playback."
        ),
        "windows_cross_build": (
            "make -s windows-cross-build passes all 115 MinGW targets, including the Windows "
            "WASAPI host and offline renderer."
        ),
        "performance": (
            "AMD Ryzen 9 5950X Linux Release, 48 kHz stereo, 128-frame blocks, 2.666667 ms "
            "deadline, 3,000 warm-up and 20,000 measured callbacks per profile, one run. "
            "Processor-call elapsed time as a percent of one callback budget: two-second "
            "capacity / 350 ms p50/p95/p99/p99.9/max 0.278/0.294/0.647/1.726/10.336%; "
            "16-second capacity / 350 ms default 0.278/0.315/0.460/1.281/14.417%; "
            "16-second capacity / 16,000 ms 0.273/0.294/0.332/0.775/2.646%. Every profile "
            "had zero deadline misses and process allocations. Maxima include host scheduling "
            "variation; this is isolated processor-call timing, not device CPU or Fractal DSP."
        ),
        "memory_latency": (
            "At 48 kHz stereo the float ring is 6,144,008 B (+5,376,000 B from two seconds); "
            "native effect state is 6,144,832 B and active browser/WASM effect memory is "
            "6,144,648 B. The native test confirms an immediate dry path; no extra audio buffer, "
            "fixed algorithmic latency, or process allocation is introduced."
        ),
        "documentation": (
            "brand/FRACTAL.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, "
            "LATENCY_AND_QUALITY.md, IMPLEMENTATION_CHECKLIST.md, and research-state.json "
            "record source limits, project behavior, measured resources, tests, and manual work. "
            "make -s test-docs passes with 330 source requirements and 353 tracked rows."
        ),
    },
    "remaining": [
        "Exact FM9 Mark II Turbo applicability and installed Fractal firmware remain unknown.",
        "Human listening, physical Fractal comparison, physical Windows endpoint playback, and "
        "sustained Android/Linux/Windows target-device timing remain manual.",
        "The measured desktop processor-call timing does not predict full-chain or device CPU "
        "use and is not Fractal DSP or sound parity.",
    ],
    "official_sources": [
        {
            "title": "Fractal Audio Systems Blocks Guide",
            "url": "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf",
            "revision": (
                "November 2026, printed p. 3; general FM9 Delay maximum and block count. Does not "
                "establish every algorithm's range or separate FM9 Mark II Turbo applicability."
            ),
        },
        {
            "title": "FM9 Downloads",
            "url": "https://www.fractalaudio.com/fm9-downloads/",
            "revision": (
                "Checked 2026-12-12; recommended Blocks Guide is described as covering Axe-Fx "
                "III/FM3; firmware v12.0 is listed for FM9 Original/Turbo, not Mark II Turbo by "
                "name. Installed firmware remains unknown."
            ),
        },
    ],
    "official_source": {
        "urls": [
            "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf",
            "https://www.fractalaudio.com/fm9-downloads/",
        ]
    },
    "source_urls": [
        "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf",
        "https://www.fractalaudio.com/fm9-downloads/",
    ],
    "qualification": (
        "This is a project-authored duration extension to the existing Standard Delay only. The "
        "general Blocks Guide claim does not establish each Fractal Delay algorithm or exact FM9 "
        "Mark II Turbo/firmware applicability. No Fractal algorithm, control, settings, DSP, or "
        "sound parity is claimed; manual and device verification remain open."
    ),
}


def insert_or_replace(records: list, value: dict) -> None:
    for index, record in enumerate(records):
        if (
            isinstance(record, dict)
            and record.get("name") == value.get("name")
            and record.get("date") == value.get("date")
        ):
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def published_head() -> str:
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    upstream = subprocess.run(
        ["git", "rev-parse", "origin/main"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    if head != upstream:
        raise ValueError("HEAD must equal fetched origin/main before applying the checkpoint")
    return head


def updated_state(state: dict, feature_head: str) -> dict:
    current = state.get("current_checkpoint")
    if isinstance(current, dict) and current.get("name") == CHECKPOINT["name"]:
        return copy.deepcopy(state)
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    if state.get("continuation_cursor", {}).get("next_feature") != EXPECTED_NEXT_FEATURE:
        raise ValueError("continuation cursor changed; review before advancing it")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not any(
            isinstance(item, dict)
            and item.get("name") == previous.get("name")
            and item.get("date") == previous.get("date")
            for item in result[key]
        ):
            result[key].append(copy.deepcopy(previous))

    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["status"] = checkpoint["status"].replace(
        "Feature implementation commit", f"Feature implementation commit {feature_head}"
    )
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        insert_or_replace(result[key], checkpoint)
    result["updated"] = CHECKPOINT["date"]
    result["previous_checkpoint_commit"] = feature_head
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in (
            "name", "date", "category", "picker_index", "display_number", "status"
        )
    }
    result["latest_audit"] = copy.deepcopy(checkpoint)
    result["continuation_cursor"]["next_device"] = "HeadRush Prime"
    result["continuation_cursor"]["next_feature"] = NEXT_FEATURE
    result["continuation_cursor"]["qualification"] = (
        "Investigate the remaining documented HeadRush Prime C-Verb file-format and "
        "multichannel-IR gap against the exact user guide and current release notes. Check "
        "existing decoders and dependencies before choosing an implementation. Preserve the "
        "independent expression-volume, footswitch-display, general-research, and manual-check "
        "queues; do not infer Prime firmware behavior from the user guide."
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    feature_head = (
        published_head()
        if mode == "apply"
        else subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip()
    )
    already_current = state.get("current_checkpoint", {}).get("name") == CHECKPOINT["name"]
    result = updated_state(state, feature_head)
    print(f"Checkpoint: {CHECKPOINT['name']}")
    print(f"Feature commit: {feature_head}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    print(f"Active-goal checkpoints: {len(result['active_goal_checkpoints'])}")
    print(f"Queued research items: {len(result['next_research'])}")
    if already_current:
        print("Already current; research-state.json unchanged")
        return 0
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
    print("Recorded the published checkpoint and advanced only the flagship-effects cursor.")
    print("Independent research queues and capability audit cursor remain unchanged.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
