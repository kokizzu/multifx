#!/usr/bin/env python3
"""Record the published native ToneGrid-sized NAM slot graph checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-18"
NAME = "ToneGrid source adoption — nine NAM slots in the native 13-stage graph"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
IMPLEMENTATION_COMMIT = "a69287fd72c5ec7f8d3585c17f43c4cf964d5ba7"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_BASE = (
    f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}"
)
OLD_GRAPH_REMAINING = (
    "Complete the 13-slot preset graph and supported stage/parameter coverage "
    "across native, browser/WASM, Windows, Linux, and Android. Keep strict "
    "validation/migration, off-callback preparation, bounded tails, "
    "rejection-without-mutation, and measured no-gap transitions; the current "
    "13-stage capacity and partial seven-stage runtime are not full graph support."
)
NEW_GRAPH_REMAINING = (
    "Complete the 13-slot preset graph and supported stage/parameter coverage "
    "across native, browser/WASM, Windows, Linux, and Android. The native graph "
    "now supports up to nine NAM slots plus four pedal positions, with at most "
    "one NAM inference engine enabled per resolved base/scene; full browser/WASM "
    "graph editing and cross-platform stage/parameter parity remain open. Keep "
    "strict validation/migration, off-callback preparation, bounded tails, "
    "rejection-without-mutation, and measured no-gap transitions."
)

PROJECT_CONTROLS_APPENDIX = (
    " The native 13-stage preset graph now accepts up to nine NAM model slots "
    "and four pedal positions. Each resolved base preset or scene may enable at "
    "most one NAM inference engine; disabled slots are no-op stages and do not "
    "load model weights. Slot selection resolves and prewarms the chosen model "
    "on the control thread while the active graph continues, then uses the "
    "existing 256-frame graph crossfade. The outgoing and incoming models both "
    "run during that bounded fade. This provides native model-slot routing, not "
    "full browser/WASM editing, nine simultaneous engines, or ToneGrid sound/DSP "
    "parity. The graph stays float32 between effects: WASAPI decodes capture PCM "
    "once and encodes final render PCM once; the Android PCM bridge converts only "
    "at its input/output boundaries; Linux JACK remains planar/interleaved "
    "float32. Physical ADC/DAC occur at the audio hardware endpoints, never "
    "between effect stages."
)
STATUS_APPENDIX = (
    f" Native 13-stage NAM routing with up to nine slots and one active engine "
    f"per scene is published in {IMPLEMENTATION_COMMIT}. The prepared 256-frame "
    "handoff passes local-DI tests on native, WASAPI, Android Float32, and Linux "
    "JACK paths. Browser graph editing and full host parity remain open."
)
DOCUMENTATION_APPENDIX = (
    " The published native graph supports nine NAM slots plus four pedal "
    "positions, limited to one enabled NAM engine per resolved scene. Its tests "
    "use the repository-local A2 fixture in each slot, so they verify slot "
    "routing and transitions rather than nine distinct model identities. The "
    "Ryzen 9 5950X Linux Release benchmark reports 6.76744% p95 callback-budget "
    "use for one active NAM plus four pedals and 7.62060% for the same stages "
    "with nine slots; both have 0/100,000 steady misses. The 256-frame "
    "two-engine crossfade reports 14.95170% p95 and 0/200 misses. Eight disabled "
    "slots add 64 B reported graph memory; peak overlap is a lower bound that "
    "excludes allocator metadata and NAM Core activation/history buffers. "
    "Browser/WASM full graph support, distinct capture measurements, and target "
    "device performance remain open. The endpoint adapters keep PCM conversion "
    "at input/output boundaries around the shared float32 graph. After this "
    "record, `make -s research-verify` should report 319 completed checkpoints "
    "/ 19 queued."
)

CHECKPOINT_STATUS = (
    f"Implementation/docs commit {IMPLEMENTATION_COMMIT} is published and freshly "
    "verified on upstream main at zero ahead/behind. Local prerecorded "
    "Guitar-TECHS DI tests pass for `make -s test-preset-graph-runtime`, "
    "`make -s test-wasapi-preset-graph-processor`, "
    "`make -s test-android-audio-boundary`, "
    "`make -s test-linux-jack-preset-graph`, and `make -s test-docs`; the "
    "MinGW cross-build also compiles all 121 targets. Scene selection routes "
    "each of the nine slots, rejects ten slots or two active models without "
    "mutating playback, and uses off-callback graph preparation/reclamation plus "
    "a 256-frame fade. Tests check audible finite blocks and zero callback "
    "allocations. Android Float32 uses direct buffers with 0 B conversion "
    "workspace; endpoint PCM16 decode/encode remains in the Android bridge tests. "
    "The same-A2 fixture is used in every NAM slot, and physical device timing "
    "has not been measured."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source snapshot {TONEGRID_REVISION}; this checkpoint "
        "documents independently implemented Multifx graph routing, not a "
        "specific pedal or firmware revision."
    ),
    "feature": (
        "Route up to nine user-supplied NAM model slots through the native "
        "13-stage preset graph while enforcing one active inference engine per "
        "resolved base preset or scene."
    ),
    "category": "native preset graph / NAM model-slot routing",
    "documented_controls": (
        "The pinned ToneGrid source crosswalk documents a 13-position board with "
        "nine NAM capture identities and four pedal roles. That count does not "
        "establish simultaneous input inference, Multifx firmware or sound parity, "
        "or safe simultaneous execution of all nine models."
    ),
    "project_controls": (
        "The versioned native preset graph accepts up to nine `nam-amp` slots "
        "within its 13-stage bound, alongside four pedal-stage positions. A base "
        "preset or resolved scene may enable at most one inference engine. "
        "Disabled NAM stages do not load weights. The selected model graph is "
        "validated, loaded, reset, and prewarmed on the control thread; the "
        "running graph remains active until a 256-frame block-boundary crossfade "
        "completes, then the old graph is reclaimed off callback. Two models run "
        "only during that short transition. Tests use one repository-local A2 "
        "fixture in each model slot and do not establish performance across nine "
        "distinct captures."
    ),
    "verification": {
        "native": CHECKPOINT_STATUS,
        "audio_boundary": (
            "Every effect stage receives float32 samples. WASAPI decodes endpoint "
            "PCM once at capture and encodes once after the final stage; sample-rate "
            "adaptation, when needed, is confined to those host boundaries. The "
            "Android PCM16 bridge tests the single input decode and final output "
            "encode; its Float32 route passes buffers directly with no conversion "
            "workspace. Linux JACK's bridge only interleaves/deinterleaves float32 "
            "planes. ADC/DAC are physical interface conversions before capture "
            "and after final render; there is no software ADC/DAC or per-effect "
            "sample-format conversion."
        ),
        "performance_and_memory": (
            "AMD Ryzen 9 5950X, Linux Release, local prerecorded 48 kHz stereo "
            "Guitar-TECHS DI, A2.nam, 128-frame callbacks (2.66667 ms budget), "
            "5,000 warm-up plus 100,000 measured callbacks per steady profile. "
            "One active NAM plus the same four enabled pedals measures "
            "5.13390/6.76744/8.74676/11.92790/84.55690% p50/p95/p99/p99.9/max "
            "callback budget, with 0/100,000 misses. Nine NAM slots plus those "
            "same four pedals measures 5.26815/7.62060/9.40039/11.89490/66.19870%, "
            "also with 0/100,000 misses. The 200 callbacks in a 256-frame "
            "two-engine crossfade measure 11.35270/14.95170/17.16910/20.34960/"
            "20.34960%, with 0/200 misses. One-slot and nine-slot graph counters "
            "report 64,633 B and 64,697 B, a 64 B disabled-slot delta; peak "
            "active/pending overlap reports 126,092 B. These memory values omit "
            "allocator metadata and NAM Core activation/history buffers. "
            "Control-thread prepare p50/p95/max is 14.4157/17.9301/19.206 ms. "
            "The run is preliminary desktop callback evidence with unrecorded "
            "host-load isolation, not a whole-application or target-device CPU "
            "guarantee."
        ),
        "documentation": (
            "README.md, LATENCY_AND_QUALITY.md, and IMPLEMENTATION_CHECKLIST.md "
            "document the supported graph, 256-frame handoff, endpoint conversion "
            "boundaries, benchmark conditions, and remaining browser/device limits. "
            "`make -s test-docs` verifies 326 source requirements / 354 tracked rows; "
            "`git diff --check` passes."
        ),
    },
    "remaining": [
        "Full browser/WASM 13-stage editing, supported stage/parameter parity, and equivalent cross-platform graph persistence remain open.",
        "The nine-slot regression uses the same A2 fixture in every slot; distinct user captures have not been benchmarked or manually auditioned.",
        "The benchmark's model-memory counter is a lower bound and target-device CPU, peak RSS, and physical interface timing remain unmeasured.",
        "Manual listening and physical Windows, Android, and Linux endpoint checks remain open.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
            f"{SOURCE_BASE}/README.md",
            f"{SOURCE_BASE}/Source/Content/Presets/RigState.h",
            f"{SOURCE_BASE}/Source/Content/Amps/NamLibraryService.h",
            f"{SOURCE_BASE}/LICENSING.md",
        ]
    },
    "source_urls": [
        f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
        f"{SOURCE_BASE}/README.md",
        f"{SOURCE_BASE}/Source/Content/Presets/RigState.h",
        f"{SOURCE_BASE}/Source/Content/Amps/NamLibraryService.h",
        f"{SOURCE_BASE}/LICENSING.md",
    ],
    "qualification": (
        "This is an independently authored graph-routing feature, not a copy of "
        "ToneGrid's AGPL application code, models, presets, IRs, illustrations, "
        "or lessons. The 13 positions are not nine simultaneous NAM engines; a "
        "scene runs at most one. The benchmark uses the same repository-local A2 "
        "example for all slots and is not distinct-capture, human-listening, "
        "physical-device, or target-performance evidence."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": CHECKPOINT_STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_implementation() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    fetched = git("rev-parse", "FETCH_HEAD")
    if head != git("rev-parse", "origin/main") or head != fetched:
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
        raise ValueError("expected exactly one ToneGrid source-adoption roadmap")
    return matches[0]


def validate_independent_state(state: dict[str, object]) -> None:
    for key in ("current_checkpoint", "latest_audit"):
        value = state.get(key)
        if not isinstance(value, dict) or value.get("name") != CURRENT_CHECKPOINT:
            raise ValueError(f"{key} changed; inspect before applying")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate native NAM slot graph records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing native NAM slot graph record differs")
    return matches[0]


def append_once(target: dict[str, object], key: str, appendix: str) -> None:
    value = target.get(key)
    if not isinstance(value, str):
        raise ValueError(f"ToneGrid roadmap {key} must remain a string")
    if appendix not in value:
        if appendix.strip() in value:
            raise ValueError(f"partial native NAM slot graph update in {key}")
        target[key] = value.rstrip() + appendix


def update_graph_remaining(target: dict[str, object]) -> None:
    remaining = target.get("remaining")
    if not isinstance(remaining, list) or any(not isinstance(item, str) for item in remaining):
        raise ValueError("ToneGrid roadmap remaining must remain a list of strings")
    old_count = remaining.count(OLD_GRAPH_REMAINING)
    new_count = remaining.count(NEW_GRAPH_REMAINING)
    if old_count == 1 and new_count == 0:
        target["remaining"] = [
            NEW_GRAPH_REMAINING if item == OLD_GRAPH_REMAINING else item
            for item in remaining
        ]
    elif old_count != 0 or new_count != 1:
        raise ValueError("ToneGrid native graph remaining item changed; inspect before applying")


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_independent_state(source)
    existing = matching_record(source)
    result = copy.deepcopy(source)
    target = roadmap(result)
    update_graph_remaining(target)
    append_once(target, "project_controls", PROJECT_CONTROLS_APPENDIX)
    append_once(target, "status", STATUS_APPENDIX)

    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    previous = verification.get("native_nam_slot_graph")
    if previous is not None and previous != CHECKPOINT_STATUS:
        raise ValueError("existing native NAM slot graph verification differs")
    verification["native_nam_slot_graph"] = CHECKPOINT_STATUS
    append_once(verification, "documentation", DOCUMENTATION_APPENDIX)

    if existing is None:
        records(result).insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def write_atomic(path: Path, content: str) -> None:
    temporary_path: Path | None = None
    file_mode = stat.S_IMODE(path.stat().st_mode)
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=f".{path.name}-",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(content)
        os.chmod(temporary_path, file_mode)
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    if build_updated_state(state) != state:
        raise ValueError("published native NAM slot graph checkpoint is not recorded")
    print(
        "Verified published native NAM slot graph checkpoint; "
        f"completed={len(records(state))}, queue={len(state['next_research'])}, "
        "independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    if args.action == "verify":
        verify_state()
        return 0
    updated = build_updated_state(state)
    if updated == state:
        print("Native NAM slot graph checkpoint is already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            f"will prepend one checkpoint ({len(records(state))} -> "
            f"{len(records(updated))}) and update only the ToneGrid native graph roadmap"
        )
        print(
            "will preserve the current Fractal checkpoint, both research cursors, "
            "all prior records, and all 19 queued independent models"
        )
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded native NAM slot graph implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
