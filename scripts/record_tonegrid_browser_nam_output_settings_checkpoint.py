#!/usr/bin/env python3
"""Record the published browser NAM normalization and Amp EQ checkpoint."""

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
DATE = "2026-12-18"
NAME = "ToneGrid source adoption — browser NAM normalization and Amp EQ live updates"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
IMPLEMENTATION_COMMIT = "8466fba22253f36f91e14711042d26e5a7ba96b9"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_TREE_URL = (
    f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}"
)
TONEGRID_EQ_PARAMETERS_URL = (
    "https://github.com/gbenselum/tonegrid-source/blob/"
    f"{TONEGRID_REVISION}/Source/Effects/AmpEq/AmpEqParameters.h"
)
TONEGRID_EQ_PROCESSOR_URL = (
    "https://github.com/gbenselum/tonegrid-source/blob/"
    f"{TONEGRID_REVISION}/Source/Effects/AmpEq/AmpEqProcessor.h"
)
NAM_FORMAT_URL = "https://neural-amp-modeler.readthedocs.io/en/latest/model-file.html"

OLD_BROWSER_SUPPORT = (
    "Browser/WASM supports explicit local NAM file loading/playback, a bounded "
    "browser-local attachment sidecar, and one final NAM stage in native v2/v3 "
    "presets when its exact-hash model is already loaded. Playback-time model "
    "replacement, arbitrary graph editing, controller assignment, and Android "
    "app/device integration remain open."
)
NEW_BROWSER_SUPPORT = (
    "Browser/WASM supports explicit local NAM file loading/playback, a bounded "
    "browser-local attachment sidecar, and one final NAM stage in imported native "
    "v2–v7 presets when its exact-hash model is already loaded. Validated base and "
    "scene settings carry per-model input compensation, Tone Tilt, static metadata "
    "normalization, and eight-filter Amp EQ. Live normalization/EQ updates prepare "
    "an inactive fixed-state bank off callback and crossfade over 25 ms. Model "
    "replacement during playback, arbitrary full-graph editing, controller "
    "assignment, and Android app/device integration remain open."
)
OLD_BROWSER_PARITY = (
    "This is not full preset UI, WASAPI, browser/WASM, or 13-stage integration."
)
NEW_BROWSER_PARITY = (
    "This is not full preset UI, full browser/WASM graph editing, WASAPI NAM "
    "playback, or 13-stage/cross-host integration."
)
OLD_NAM_UNSUPPORTED = (
    "Non-neutral NAM compensation, normalization, and Amp EQ, other asset kinds, "
    "and controller assignments remain unsupported."
)
NEW_NAM_UNSUPPORTED = (
    "Other NAM asset kinds and controller assignments remain unsupported; full "
    "graph and cross-host preset/library parity remain open."
)

STATUS = (
    f"Browser NAM normalization and Amp EQ live updates are published in "
    f"{IMPLEMENTATION_COMMIT}. Strict browser native-v2–v7 preset/scene import "
    "applies bounded settings to the exact-hash selected local A2 file. The "
    "inactive 648 B bank is prepared off callback; only the live 25 ms transition "
    "runs both banks. There are no added audio buffers, callback allocations, or "
    "fixed sample latency. Native Release callbacks at 48 kHz/128 frames report "
    "0.1140% p95 budget use for the isolated normalization/eight-filter EQ stage, "
    "6.8961% for settled full NAM, and 7.0993% during settings fades, with "
    "0/5,000 misses per measured case. These are single desktop runs under "
    "unrecorded host load; browser callback CPU and physical-device timing remain "
    "unmeasured."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid source snapshot {TONEGRID_REVISION}; local NAM A2 file and "
        "Guitar-TECHS prerecorded stereo DI were used for browser playback."
    ),
    "feature": (
        "Apply model-attached metadata normalization and eight-filter Amp EQ to "
        "the browser's already-loaded exact-hash local NAM model, including "
        "validated native preset base and scene settings."
    ),
    "category": "browser NAM model-attached output processing",
    "documented_controls": (
        "The pinned ToneGrid source documents Amp EQ parameters and processor "
        "placement. NAM metadata normalization is static gain, not compression "
        "or limiting; this record does not infer tracking or sound parity."
    ),
    "project_controls": (
        "The browser accepts bounded normalization and eight-filter Amp EQ values "
        "only with the selected local NAM A2 model's exact SHA-256 identity. Both "
        "features are disabled by default. Changes prepare the inactive "
        "PostProcessor bank on the control thread and use a 1,200-frame/25 ms "
        "crossfade at 48 kHz. The two fixed banks occupy 1,296 B per model, "
        "648 B above the former single-bank runtime. Stable processing uses one "
        "bank. No model reload, extra chain-sized buffer, callback allocation, "
        "fixed algorithmic latency, or per-effect PCM conversion is added."
    ),
    "verification": {
        "native_runtime": (
            "make -s test-nam-post-processor test-nam-model-runtime passes the "
            "focused processing/runtime regressions, including bounds, neutral "
            "defaults, 25 ms transition length, no silent blocks, continuous "
            "samples, no callback allocations, fixed memory, and rejected "
            "overlapping live updates."
        ),
        "browser_worklet": (
            "make -s web-test-nam-model-worklet-current passes HeadlessChrome 151 "
            "with the local NAM A2 and 48 kHz stereo Guitar-TECHS DI. The "
            "production Worklet applies validated preset base/scene values and "
            "live changes without silent transition blocks, non-finite output, "
            "Worklet restart, or chain/WASM memory growth. A millisecond timer "
            "fallback cannot establish callback CPU or hard real-time safety."
        ),
        "preset_and_library": (
            "make -s web-test-preset-share web-test-preset-library passes the "
            "supported local schemas and library checks. Native browser preset "
            "import accepts schema v2–v7; broader share/library and cross-host "
            "graph parity are not implied."
        ),
        "windows_and_route": (
            "make -s test-wasapi-nam-model-route passes, and "
            "make -s windows-cross-build compiles all 143 targets. This verifies "
            "the shared runtime's Windows build, not physical Windows playback "
            "or Windows saved-preset UI support for these browser settings."
        ),
        "performance_and_memory": (
            "AMD Ryzen 9 5950X Release, 48 kHz / 128-frame callbacks (2.6667 ms "
            "budget), local NAM Core A2 and Guitar-TECHS stereo DI. Isolated "
            "normalization plus eight-filter EQ: p50/p95/p99/p99.9/max "
            "0.0998/0.1140/0.1166/0.3870/0.5974% of budget, 0/5,000 misses. "
            "Full NAM settled: p50 5.3008%, p95 6.8961%, max 20.9957%, 0/5,000 "
            "misses. During settings crossfade: p50/p95/p99/p99.9/max "
            "5.9803/7.0993/8.9860/12.8925/17.5115%, 0/5,000 misses. One desktop "
            "run under unrecorded host load; control-thread bank preparation is "
            "excluded from callback timings. Browser CPU remains unmeasured."
        ),
        "audio_boundary": (
            "The browser continues on its existing Float32 AudioWorklet stream. "
            "Native hosts decode endpoint input once and encode final output once; "
            "there is no per-effect ADC/DAC or PCM conversion. Effect and preset "
            "switching retain their existing fades."
        ),
        "documentation": (
            "README.md, PROJECT_REQUIREMENTS.md, LATENCY_AND_QUALITY.md, and "
            "IMPLEMENTATION_CHECKLIST.md describe the supported browser subset, "
            "neutral defaults, transition, memory, benchmark limits, and remaining "
            "host parity. make -s test-docs passes (326 requirements / 354 rows); "
            "make -s test-tonegrid-source-crosswalk-checkpoint passes 3/3; "
            "make -s research-verify, JSON validation, and git diff --check pass."
        ),
    },
    "remaining": [
        "Browser AudioWorklet callback CPU/deadline behavior and physical endpoint performance remain unmeasured; the browser's 1 ms timer is too coarse.",
        "Complete browser and cross-host graph editing, preset/library parity, safe playback-time NAM replacement, controller assignments, and additional asset kinds.",
        "Windows cross-compilation is not physical Windows playback or saved-preset editor support for these browser settings; Android has no integrated NAM application graph.",
    ],
    "official_sources": {"urls": [
        TONEGRID_TREE_URL,
        TONEGRID_EQ_PARAMETERS_URL,
        TONEGRID_EQ_PROCESSOR_URL,
        NAM_FORMAT_URL,
    ]},
    "source_urls": [
        TONEGRID_TREE_URL,
        TONEGRID_EQ_PARAMETERS_URL,
        TONEGRID_EQ_PROCESSOR_URL,
        NAM_FORMAT_URL,
    ],
    "qualification": (
        "Project-authored bounded controls and live post-processing do not claim "
        "ToneGrid code, algorithm, DSP, GUI, or sound parity. The pinned "
        "application is AGPL-3.0-only and third-party captures, IRs, lessons, "
        "logos, presets, and other content retain separate terms; no ToneGrid "
        "source or assets are copied or bundled. Static normalization is not a "
        "limiter. Desktop benchmark results are not target-device guarantees."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": STATUS,
}

ROADMAP_STATUS = (
    f"Refreshed 2026-12-18 after browser NAM output-settings commit "
    f"{IMPLEMENTATION_COMMIT}. The strict browser native-v2–v7 importer now "
    "carries bounded per-model input compensation, Tone Tilt, static metadata "
    "normalization, and Amp EQ values for an exact-hash local NAM file; live "
    "normalization/EQ changes use off-callback preparation and a measured 25 ms "
    "fade. This remains a supported subset, not full ToneGrid application or DSP "
    "parity. Complete graph editing, safe model replacement, cross-host preset "
    "library support, Android integration, and device verification remain open. "
    "The pinned source, AGPL/third-party content boundary, independent cursors, "
    "and all 19 queued research items are preserved."
)


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_implementation() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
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


def records(state: dict[str, object]) -> list[dict[str, object]]:
    value = state.get("completed_checkpoints")
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return value


def roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [item for item in records(state) if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid full-source roadmap")
    return matches[0]


def validate_independent_state(state: dict[str, object]) -> None:
    for key in ("current_checkpoint", "latest_audit"):
        value = state.get(key)
        if not isinstance(value, dict) or value.get("name") != CURRENT_CHECKPOINT:
            raise ValueError(f"{key} changed; preserve its independent cursor")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    source_inventory = roadmap(state).get("source_inventory")
    if not isinstance(source_inventory, dict) or source_inventory.get("revision") != TONEGRID_REVISION:
        raise ValueError("the pinned ToneGrid source revision changed")


def has_matching_record(state: dict[str, object]) -> bool:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate browser NAM output-settings records found")
    if not matches:
        return False
    if matches[0] != RECORD:
        raise ValueError("existing browser NAM output-settings record differs")

    current_roadmap = roadmap(state)
    project_controls = current_roadmap.get("project_controls")
    verification = current_roadmap.get("verification")
    if not isinstance(project_controls, str) or not isinstance(verification, dict):
        raise ValueError("the ToneGrid roadmap summary changed")
    if any(old in project_controls for old in (
        OLD_BROWSER_SUPPORT, OLD_BROWSER_PARITY, OLD_NAM_UNSUPPORTED,
    )):
        raise ValueError("stale browser NAM capability wording remains")
    for expected in (NEW_BROWSER_SUPPORT, NEW_BROWSER_PARITY, NEW_NAM_UNSUPPORTED):
        if project_controls.count(expected) != 1:
            raise ValueError("updated browser NAM capability wording is incomplete")
    if verification.get("browser_nam_output_settings") != STATUS:
        raise ValueError("the browser NAM output-settings verification is missing")
    if current_roadmap.get("status") != ROADMAP_STATUS:
        raise ValueError("the ToneGrid roadmap status was not refreshed")
    history = current_roadmap.get("status_history")
    if not isinstance(history, list) or not history:
        raise ValueError("the prior ToneGrid roadmap status was not retained")
    return True


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_independent_state(source)
    if has_matching_record(source):
        return copy.deepcopy(source)

    current_roadmap = roadmap(source)
    project_controls = current_roadmap.get("project_controls")
    verification = current_roadmap.get("verification")
    status = current_roadmap.get("status")
    status_history = current_roadmap.get("status_history")
    if not isinstance(project_controls, str) or not isinstance(verification, dict):
        raise ValueError("the ToneGrid roadmap summary changed")
    if not isinstance(status, str) or not isinstance(status_history, list):
        raise ValueError("ToneGrid roadmap status/history is malformed")
    for old in (OLD_BROWSER_SUPPORT, OLD_BROWSER_PARITY, OLD_NAM_UNSUPPORTED):
        if project_controls.count(old) != 1:
            raise ValueError("expected exactly one audited stale NAM summary fragment")

    result = copy.deepcopy(source)
    updated_roadmap = roadmap(result)
    controls = updated_roadmap["project_controls"]
    controls = controls.replace(OLD_BROWSER_SUPPORT, NEW_BROWSER_SUPPORT)
    controls = controls.replace(OLD_BROWSER_PARITY, NEW_BROWSER_PARITY)
    controls = controls.replace(OLD_NAM_UNSUPPORTED, NEW_NAM_UNSUPPORTED)
    updated_roadmap["project_controls"] = controls
    updated_roadmap["status_history"].append(status)
    updated_roadmap["status"] = ROADMAP_STATUS
    updated_roadmap["verification"]["browser_nam_output_settings"] = STATUS
    result["updated"] = DATE
    records(result).insert(0, copy.deepcopy(RECORD))
    return result


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        newline="\n",
        dir=path.parent,
        prefix=f".{path.name}-",
        suffix=".tmp",
        delete=False,
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    if not has_matching_record(state):
        raise ValueError("published browser NAM output-settings checkpoint is absent")
    print(
        "Verified published browser NAM output settings; "
        f"completed={len(records(state))}, queue={len(state['next_research'])}, "
        "pinned source and independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    if action == "verify":
        verify_state()
        return 0
    if has_matching_record(state):
        print("Browser NAM output-settings checkpoint is already applied; no state changed.")
        return 0
    updated = build_updated_state(state)
    if action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            "will append one browser NAM output-settings checkpoint "
            f"({len(records(state))} -> {len(records(updated))})"
        )
        print(
            "will update three stale browser NAM summary statements while "
            "retaining the ToneGrid pin, source qualifications, independent "
            "cursors, and all 19 queued research items"
        )
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded browser NAM output settings for {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
