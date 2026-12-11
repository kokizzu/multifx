#!/usr/bin/env python3
"""Record the published Prime BBD Delay Windows-host checkpoint."""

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
FEATURE_COMMIT = "faf537e33f3bfe01f7a3878918dea5bd5b2438d0"
EXPECTED_CURRENT = "Windows WASAPI live-host route for project Poly Sustain ID 91"
NAME = "Windows WASAPI live-host route for project HeadRush Prime BBD Delay ID 147"
DATE = "2026-12-12"

PRODUCT = "https://www.headrushfx.com/products/prime/"
DOWNLOADS = "https://www.headrushfx.com/downloads"
V51 = "https://cdn.inmusicbrands.com/Software/SGEE/51/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.1.0.pdf"
V52 = "https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf"

SOURCES = [
    {
        "title": "HeadRush Prime product page",
        "url": PRODUCT,
        "revision": (
            "Checked 2026-12-12; lists BBD Delay and describes it as inspired "
            "by the EHX Deluxe Memory Man. It does not publish controls or "
            "algorithm details."
        ),
    },
    {
        "title": "HeadRush downloads page",
        "url": DOWNLOADS,
        "revision": (
            "Checked 2026-12-12; lists the Prime User Guide v5.2 and current "
            "firmware downloads. The firmware installed on the compared unit "
            "is unknown."
        ),
    },
    {
        "title": "HeadRush Prime firmware update instructions v5.1.0",
        "url": V51,
        "revision": (
            "August 2026; introduces the BBD Delay Classic/Mod Mode control. "
            "No numeric control bounds/defaults are published."
        ),
    },
    {
        "title": "HeadRush Prime firmware update instructions v5.2.0",
        "url": V52,
        "revision": (
            "October 2026 cumulative notes; describes Classic as prior behavior "
            "and Mod as improving engaged/bypassed level consistency, repeat "
            "levels, and Feedback linearity/usable range. No numeric mapping, "
            "circuit, or DSP details are published."
        ),
    },
]
SOURCE_URLS = [source["url"] for source in SOURCES]

CHECKPOINT = {
    "name": NAME,
    "date": DATE,
    "device": "HeadRush Prime comparison candidate; installed firmware is unknown.",
    "feature": (
        "Windows WASAPI selection and startup-only project controls for the "
        "existing standalone Delay effect at picker ID 147 / display 148; no "
        "new effect, picker row, DSP algorithm, or active-model-count change."
    ),
    "picker_index": 147,
    "display_number": 148,
    "category": "Delay",
    "documented_controls": (
        "The current Prime product page lists BBD Delay as inspired by the "
        "EHX Deluxe Memory Man. Official v5.1 notes introduce Classic/Mod; "
        "cumulative v5.2.0 notes describe those modes qualitatively but do not "
        "publish numeric controls, bounds/defaults, Feedback mapping, circuit "
        "topology, or DSP. The downloads page lists the v5.2 guide; the "
        "installed firmware is unknown. No Prime/EHX controls or parity are "
        "inferred."
    ),
    "project_controls": (
        "Select --effect prime-bbd-delay. Startup-only project controls are "
        "--prime-bbd-mode classic|mod, --prime-bbd-delay-ms 1..2000, "
        "--prime-bbd-feedback 0..1, and --prime-bbd-mix 0..1. Defaults remain "
        "Classic, 350 ms, 0.35 Feedback, and 0.25 Mix. The two-second stereo "
        "ring is allocated before callback processing; configure/reset is not "
        "exposed concurrently with processing. These controls and bounds are "
        "project-authored choices."
    ),
    "status": (
        f"Feature commit {FEATURE_COMMIT} is verified on origin/main at zero "
        "ahead/behind. Focused effect/browser tests, Windows parser and "
        "callback regression, MinGW cross-build, local prerecorded-guitar "
        "equivalence, full native tests, and docs checks pass. Physical Windows "
        "endpoint playback and human listening remain manual; no HeadRush/EHX "
        "settings, DSP, circuit, or sound parity is claimed."
    ),
    "verification": {
        "native": (
            "make -s test-prime-bbd-delay and make -s test pass. The full suite "
            "passes 168/168 CTests, 13 audio-fixture safety checks, six effect "
            "descriptor checks, the Chrome startup regression, and docs "
            "validation (330 source requirements / 352 tracked rows)."
        ),
        "windows": (
            "make -s test-windows-host passes defaults/bounds, both modes, "
            "wrong-effect rejection, startup-only configuration, shared-DSP "
            "output, and 48,000 frames of local Guitar-TECHS stereo DI with "
            "zero callback allocations. Fixture wet-difference RMS is "
            "0.01336808 and shared-DSP error RMS is 0. make -s "
            "windows-cross-build compiles the MinGW live host and test. "
            "Physical WASAPI endpoint playback is untested."
        ),
        "browser": (
            "make -s web-test-prime-bbd-delay passes HeadlessChrome 151 using "
            "the local Guitar-TECHS stereo DI, browser/native comparison, "
            "parameter modes, and dry-at-zero-Mix checks. Active effect state "
            "is 768,104 B; browser playback verifies routing and signal change, "
            "not listening quality."
        ),
        "performance": (
            "AMD Ryzen 9 5950X Linux Release at 48 kHz stereo / 128 frames "
            "(2.6667 ms budget), 512 warm-ups and 20,000 callbacks. The route "
            "p50/p95/p99/p99.9/max is "
            "0.0551/0.0566/0.0574/0.3109/0.5516% of budget; alternating "
            "limiter-only baseline p95 is 0.0232% and paired p95 increment is "
            "0.0334%. There are 0/20,000 deadline misses and zero callback "
            "allocations. The processor object is 5,976 B; effect state is "
            "768,152 B native / 768,104 B active WASM. Fixed dry latency is "
            "zero frames. These are Linux host-call figures, not Windows "
            "endpoint timing or Prime DSP use."
        ),
        "documentation": (
            "brand/HEADRUSH.md, EFFECTS_MATRIX.md, "
            "FLAGSHIP_EFFECT_COMPARISON.md, IMPLEMENTATION_CHECKLIST.md, "
            "LATENCY_AND_QUALITY.md, and this research record preserve the "
            "source limits and measurements. make -s test-docs, make -s "
            "research-verify, jq empty research-state.json, and git diff "
            "--check pass after applying this checkpoint."
        ),
    },
    "remaining": [
        "Physical Windows endpoint playback and human listening remain manual.",
        "Installed Prime firmware and exact BBD controls, ranges/defaults, Feedback mapping, circuit, DSP, and sound parity remain unknown.",
        "Sustained Android/Linux/Windows target-device timing remains manual.",
    ],
    "official_sources": SOURCES,
    "official_source": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "qualification": (
        "This routes the existing project-authored Prime BBD Delay in the "
        "Windows live host. It adds no effect or picker row and does not "
        "establish HeadRush/EHX settings, DSP, circuit, or sound parity. Linux "
        "callback measurements are not Windows endpoint or device guarantees."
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
    if len(state.get("completed_checkpoints", [])) != 193:
        raise ValueError("completed checkpoint count changed; inspect before applying")
    if len(state.get("active_goal_checkpoints", [])) != 76:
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
        "No Windows live-host route gap remains in the selected set. Next, "
        "design and implement the source-supported Fractal FM9-family "
        "Multi-Delay four serial two-second Diffusors at existing Delay ID 72; "
        "measure bounded storage and callback CPU before accepting the design. "
        "Then continue Formant Filter expression assignment, Stadium Dynamics "
        "external sidechain, Prime Vocal Harmony, the six-model comparison, "
        "and other eligible source-backed work. Preserve independent research "
        "queues and manual/device checks."
    )
    for cursor_name in ("continuation_cursor", "capability_audit_cursor"):
        cursor = result.get(cursor_name)
        if isinstance(cursor, dict):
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
    print(f"Checkpoint: {NAME}")
    print(f"Published feature commit: {FEATURE_COMMIT}")
    print(f"Publication base HEAD: {head}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    print(f"Active goal checkpoints: {len(result['active_goal_checkpoints'])}")
    print("Next: Fractal Multi-Delay four serial two-second Diffusors")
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
    print("Independent research queues and prior records were preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
