#!/usr/bin/env python3
"""Plan or record the published Multi-Delay Diffusor capacity checkpoint."""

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
FEATURE_COMMIT = "c1aae58e1f311660f5c027e3f8b9a434f97646fd"
EXPECTED_CURRENT = "Windows WASAPI live-host route for project HeadRush Prime BBD Delay ID 147"
NAME = "Fractal FM9-family Multi-Delay Diffusor capacity"
DATE = "2026-12-12"
GUIDE = "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=68"
DOWNLOADS = "https://www.fractalaudio.com/fm9-downloads/"
SOURCES = [
    {
        "title": "Fractal Audio Blocks Guide",
        "url": GUIDE,
        "revision": (
            "November 2026 issue; checked 2026-12-12. Printed pp. 67–68 describe "
            "four Diffusors in series and Config Time 1–4 from 1 to 2,000 ms. "
            "The guide does not disclose the full internal algorithm/topology."
        ),
    },
    {
        "title": "FM9 Downloads",
        "url": DOWNLOADS,
        "revision": (
            "Manufacturer download listing checked 2026-12-12; v12.0 is listed "
            "for FM9 Original/Turbo but Mark II Turbo is not named separately. "
            "The compared unit's installed firmware is unknown."
        ),
    },
]
SOURCE_URLS = [source["url"] for source in SOURCES]

CHECKPOINT = {
    "name": NAME,
    "date": DATE,
    "device": (
        "Fractal FM9 family; exact Mark II Turbo applicability and installed "
        "firmware remain unknown."
    ),
    "feature": (
        "Expanded storage for the existing project-authored Multi-Delay "
        "Diffusor at Delay picker ID 72 so all four mono-derived stage lines "
        "support 2,000 ms simultaneously; no picker or active-model count change."
    ),
    "picker_index": 72,
    "display_number": 73,
    "category": "Delay",
    "documented_controls": (
        "The November 2026 Blocks Guide, printed pp. 67–68, documents four "
        "Diffusors in series and Config Time 1–4 from 1 to 2,000 ms. It does "
        "not specify the full internal Diffusor algorithm/topology. FM9 "
        "Downloads lists v12.0 for Original/Turbo, not Mark II Turbo separately; "
        "exact applicability and installed firmware remain unknown."
    ),
    "project_controls": (
        "The existing four-stage project-authored mono-derived all-pass "
        "Diffusor supports four simultaneous 1–2,000 ms stage times. Four rings "
        "use 1,536,016 B at 48 kHz and are capped at 12,288,016 B at 384 kHz; "
        "complete native state is 1,553,200 B and active browser state is "
        "1,553,116 B. Allocation occurs during construction; processing adds "
        "no fixed dry latency or heap allocation. These are project choices, "
        "not Fractal DSP/settings/topology/sound parity."
    ),
    "status": (
        f"Feature commit {FEATURE_COMMIT} is verified on origin/main at zero "
        "ahead/behind. Full native tests, focused and broad local-guitar "
        "browser/WASM tests, Windows host tests, MinGW build, docs, and "
        "benchmarks pass. Human listening, device playback/timing, exact "
        "Mark II Turbo applicability, and installed firmware remain manual "
        "or unknown; no Fractal DSP or sound parity is claimed."
    ),
    "verification": {
        "native": (
            "make -s test passes 168/168 CTests, 13 fixture-safety checks, six "
            "descriptor checks, Chrome startup check, and documentation "
            "validation. The focused Multi-Delay regression checks four "
            "96,000-frame 48 kHz lines, finite output through the eight-second "
            "serial path, and zero process allocations; at 384 kHz it checks "
            "four 768,000-frame lines within the fixed cap."
        ),
        "browser": (
            "make -s web-test-fractal-multitap-capacity passes HeadlessChrome "
            "151 with 48,000 frames of existing local Guitar-TECHS DI through "
            "the normal Play button. Active effect memory is 1,553,116 B, the "
            "control limit is 2,000 ms, peak is 0.1113387, and RMS is 0.0112771. "
            "The broad make -s web-test-fractal-multitap-global-mix rerun also "
            "passes. Earlier recovered-checkout runs failed different capture "
            "assertions; no assertions were weakened."
        ),
        "windows": (
            "make -s test-windows-host passes 1/1, including parser bounds, "
            "wrong-effect rejection, full 48 kHz Diffusor memory, finite "
            "callback output, and zero callback allocations. "
            "make -s windows-cross-build passes all seven MinGW build steps. "
            "Physical Windows endpoint playback is untested."
        ),
        "performance": (
            "AMD Ryzen 9 5950X Linux Release, 48 kHz stereo / 128 frames "
            "(2.6667 ms), 3,000 warm-up / 20,000 measured callbacks. The four "
            "2,000 ms stages measured p50/p95/p99/p99.9/max 0.1122/0.2970/"
            "0.3383/0.5929/1.3399% of one callback budget, with 0/20,000 "
            "deadline misses. A second long-stage run measured p95 0.3180%. "
            "Native state is 1,553,200 B, active browser state 1,553,116 B; "
            "the dry path has zero fixed added latency and processing allocates "
            "nothing. These are isolated Linux processor-call shares, not "
            "total device CPU or Fractal DSP usage."
        ),
        "documentation": (
            "Canonical details are in brand/FRACTAL.md, with synchronized "
            "EFFECTS_MATRIX.md, FLAGSHIP_EFFECT_COMPARISON.md, README.md, "
            "RESEARCH.md, IMPLEMENTATION_CHECKLIST.md, and "
            "LATENCY_AND_QUALITY.md. make -s test-docs verifies 330 source "
            "requirements / 352 tracked rows; make -s research-verify validates "
            "the updated ledger."
        ),
    },
    "remaining": [
        "Human listening and physical Fractal processor comparison remain manual.",
        "Physical Windows endpoint playback and sustained Android/Linux/Windows device timing remain untested.",
        "Exact FM9 Mark II Turbo applicability and the compared unit's installed firmware remain unknown.",
        "Fractal internal Diffusor topology, DSP cost, and sound parity are not claimed.",
    ],
    "official_sources": SOURCES,
    "official_source": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "qualification": (
        "This expands storage and exposes the delay span for the existing "
        "project-authored Diffusor. It does not reproduce Fractal internal "
        "topology, parameters, DSP, settings, or sound. Exact model/firmware "
        "applicability remains unknown, and Linux host callback percentages "
        "are not device or vendor DSP measurements."
    ),
}


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def assert_published_feature() -> str:
    if git_text("branch", "--show-current") != "main":
        raise ValueError("research checkpoint must be applied on primary main")
    head = git_text("rev-parse", "HEAD")
    upstream = git_text("rev-parse", "origin/main")
    if head != upstream:
        raise ValueError("HEAD must equal freshly fetched origin/main before apply")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", FEATURE_COMMIT, "origin/main"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return head


def prepend_or_replace(records: list, value: dict) -> None:
    records[:] = [
        record
        for record in records
        if not (
            isinstance(record, dict)
            and record.get("name") == value["name"]
            and record.get("date") == value["date"]
        )
    ]
    records.insert(0, copy.deepcopy(value))


def updated_state(state: dict) -> dict:
    current = state.get("current_checkpoint")
    if isinstance(current, dict) and current.get("name") == NAME:
        return copy.deepcopy(state)
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    if len(state.get("completed_checkpoints", [])) != 194:
        raise ValueError("completed checkpoint count changed; inspect before applying")
    if len(state.get("active_goal_checkpoints", [])) != 77:
        raise ValueError("active goal checkpoint count changed; inspect before applying")

    result = copy.deepcopy(state)
    checkpoint = copy.deepcopy(CHECKPOINT)
    active_record = {
        key: checkpoint[key]
        for key in (
            "name",
            "date",
            "device",
            "feature",
            "category",
            "picker_index",
            "display_number",
            "status",
        )
    }
    prepend_or_replace(result["completed_checkpoints"], checkpoint)
    prepend_or_replace(result["active_goal_checkpoints"], active_record)
    result["updated"] = DATE
    result["previous_checkpoint_commit"] = FEATURE_COMMIT
    result["previous_checkpoint"] = copy.deepcopy(current)
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in (
            "name",
            "date",
            "category",
            "picker_index",
            "display_number",
            "status",
        )
    }
    result["latest_audit"] = copy.deepcopy(checkpoint)
    next_feature = (
        "Next implement the source-supported Formant Filter expression assignment "
        "at its existing picker entry after checking the current control/host "
        "architecture. Keep the expression-volume audit independent. Then "
        "continue the Stadium Dynamics external detector and Prime Vocal Harmony "
        "second-source investigations, the six-model comparison, and other "
        "eligible source-backed work. Preserve all independent research queues "
        "and manual/device checks."
    )
    for cursor_name in ("continuation_cursor", "capability_audit_cursor"):
        cursor = result.get(cursor_name)
        if isinstance(cursor, dict):
            cursor["next_device"] = "Formant Filter expression assignment"
            cursor["next_feature"] = next_feature
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    head = git_text("rev-parse", "HEAD")
    if mode == "apply":
        head = assert_published_feature()
    result = updated_state(state)
    already_current = state.get("current_checkpoint", {}).get("name") == NAME
    print(f"Checkpoint: {NAME} (Delay picker ID 72)")
    print(f"Published feature commit: {FEATURE_COMMIT}")
    print(f"Publication base HEAD: {head}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    print(f"Active goal checkpoints: {len(result['active_goal_checkpoints'])}")
    print(f"Independent research items preserved: {len(result['next_research'])}")
    print("Next: Formant Filter expression assignment")
    if already_current:
        print("Already current; research-state.json unchanged")
        return 0
    if mode == "plan":
        print("Plan only; research-state.json unchanged")
        return 0

    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        newline="\n",
        dir=ROOT,
        prefix=".research-state-",
        suffix=".tmp",
        delete=False,
    ) as temporary:
        json.dump(result, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, STATE_PATH)
    print("Updated latest/current/previous state, histories, and both task cursors.")
    print("Prior audit records and independent research queues were preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
