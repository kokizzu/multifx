#!/usr/bin/env python3
"""Record published native NAM output DSP in research-state.json."""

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
DATE = "2026-12-16"
NAME = "ToneGrid source adoption — native NAM Amp EQ and Amp Normalization"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
IMPLEMENTATION_COMMIT = "1089243a9c0cf2a6e01b4ddfbb432b2b0f5b5805"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}"
OLD_ROADMAP_OUTPUT_DSP = (
    "Implement input calibration/compensation, metadata-attached Amp EQ and "
    "Amp Normalization, and a general session recorder."
)
OLD_ROADMAP_NAM_INTEGRATION = (
    "Integrate the published native A2 NAM runtime into production graphs and "
    "browser/WASM and Windows host routes; add prepared no-gap model swaps, "
    "input calibration, model provenance, and per-host CPU/memory/latency tests. "
    "Native standalone playback, off-callback load/prewarm, optional "
    "architecture-aware weights_hash verification, and the 48 kHz default are "
    "published."
)
ROADMAP_OUTPUT_DSP_REMAINING = (
    "Implement input calibration/compensation and a general session recorder; "
    "native metadata-attached Amp EQ and static Amp Normalization are published, "
    "with browser/WASM and Windows live-host model-route integration still open."
)
ROADMAP_NAM_REMAINING = (
    "Integrate the published native A2 NAM runtime and output processor into "
    "selectable production graphs, browser/WASM, and Windows live-host routes; "
    "complete prepared preset switching and old-state/tail policy; add model "
    "provenance and calibration; and measure CPU, memory, latency, and allocations "
    "per host. Native standalone playback, metadata Amp EQ/normalization, and a "
    "focused prepared 256-frame graph-handoff regression are published."
)
ROADMAP_PROJECT_CONTROLS = (
    "Multifx keeps the existing 162-row categorized picker. Its separate "
    "pre-pedal Off/Transpose/Octaver stage uses EcoV1 and does not claim ToneGrid "
    "tracking or sound parity. The bounded user-supplied NAM inspector records "
    "exact-file SHA-256; the native runtime accepts bounded A2-shaped WaveNet and "
    "SlimmableContainer models, verifies an optional architecture-aware "
    "weights_hash claim, defaults absent sample_rate to 48 kHz, and requires a "
    "model/host rate match. Construction, reset, and prewarm occur off callback. "
    "Its float32 model output now supports disabled-by-default static metadata "
    "normalization (−18 LUFS target, ±12 dB automatic correction, optional "
    "±24 dB trim) and model-attached Amp EQ; the EQ coefficients are prepared "
    "off callback, its wet path ramps over 25 ms, and the fixed post-processor "
    "state is 512 B with zero fixed latency. Native tests cover no-allocation "
    "processing, exact dry bypass, and a prepared 256-frame graph handoff without "
    "a silent block. The NAM path is not yet wired into the production picker, "
    "full preset flow, browser/WASM, or Windows live host. WASAPI decodes endpoint "
    "PCM once to float32 and encodes once at final render; effects remain float32."
)
ROADMAP_STATUS = (
    "The pre-pedal PitchEngine, bounded NAM metadata inspector, and native NAM "
    "A2 runtime are published. Native model-attached Amp EQ and static metadata "
    f"normalization are published in {IMPLEMENTATION_COMMIT}. ToneGrid adoption "
    "continues with application graph and host integration, full presets, "
    "rate adaptation, calibration, recording, and any in-scope application "
    "workflows."
)
ROADMAP_DOCUMENTATION = (
    "README.md, IMPLEMENTATION_CHECKLIST.md, and LATENCY_AND_QUALITY.md record "
    "the pinned ToneGrid feature map, independently implemented native NAM "
    "output DSP, exact source parameter ranges, benchmark qualifications, the "
    "float32 boundary, and open host/preset work. make -s test-docs passes with "
    "326 source requirements / 354 tracked rows; after this record, make -s "
    "research-verify should report 275 completed checkpoints / 19 queued."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid source snapshot {TONEGRID_REVISION}; native runtime uses "
        "NeuralAmpModelerCore v0.6.2. No ToneGrid device firmware or sound parity "
        "is claimed."
    ),
    "feature": (
        "Add independently authored model-attached Amp EQ and static "
        "metadata-driven Amp Normalization to the native NAM A2 runtime."
    ),
    "category": "NAM output DSP",
    "documented_controls": (
        "The pinned ToneGrid Amp EQ control map specifies 150/425/1,800 Hz "
        "Bass/Mid/Treble at ±12 dB; Low Cut 20–500 Hz; High Cut 2,000–20,000 Hz; "
        "Low Mid 80–2,000 Hz at ±12 dB and Q 0.3–4; Presence 400–12,000 Hz at "
        "±12 dB and Q 0.3–4; and Depth 40–250 Hz at ±6 dB. ToneGrid static "
        "normalization targets −18 LUFS, clamps automatic correction to ±12 dB, "
        "allows a separate ±24 dB trim, and smooths over 25 ms. These are source "
        "control semantics, not permission to copy the AGPL application code."
    ),
    "project_controls": (
        "ModelRuntimeOptions carries the disabled-by-default EQ and normalization "
        "settings. The runtime validates bounds and prepares up to eight fixed "
        "biquads off callback. The mono stage runs on float32 NAM output before "
        "stereo duplication, has 512 B of fixed state and zero fixed sample "
        "latency, and allocates nothing during processing. EQ wet mix and static "
        "gain use 25 ms ramps. Bypassed NAM and filter state continue to advance, "
        "but output samples remain bit-exact dry. The stage performs no PCM/ADC/DAC "
        "conversion and is not yet exposed in browser/WASM or a Windows live host."
    ),
    "verification": {
        "native": (
            "make -s test-nam-post-processor and make -s test-nam-model-runtime "
            "pass on the pinned Core A2 example and locally available prerecorded "
            "48 kHz stereo Guitar-TECHS DI. Coverage includes neutral bit-exact "
            "output, normalization formula/clamps/trim, all documented parameter "
            "bounds and endpoints, finite full-EQ output, filter behavior, "
            "metadata validation, exact dry bypass, finite stereo output, and "
            "zero processing allocations. The runtime test switches between "
            "prepared old/new NAM graph stages over 256 frames with no silent "
            "block or callback allocation and retains the old graph through its "
            "last use."
        ),
        "windows": (
            "make -s windows-cross-build passes and compiles the shared post "
            "processor and benchmark with MinGW. This is a cross-build only; the "
            "processor is not connected to a Windows live route, and no physical "
            "Windows execution occurred."
        ),
        "performance_and_memory": (
            "AMD Ryzen 9 5950X Release, local Guitar-TECHS stereo DI, 48 kHz, "
            "128-frame callbacks (2.6667 ms), 1,000 warm-up and 5,000 measured "
            "callbacks per profile. Post-stage p50/p95/p99/p99.9/max callback "
            "budget use: metadata normalization 0.0030/0.0034/0.0034/0.0068/"
            "0.0075%; eight-filter Amp EQ 0.0773/0.0780/0.0889/0.2677/0.5760%; "
            "combined 0.0791/0.0799/0.0882/0.2951/0.5749%. Each post-only profile "
            "has 0/5,000 deadline misses and 512 B state. The combined NAM plus "
            "output-processing stage uses 5.1159/5.6206/6.2338/8.9511/9.2695% of "
            "the budget at those percentiles, with 0/5,000 misses. Prepared "
            "two-model overlap uses 116,360 B model processor state, 3,072 B "
            "workspace and 120 B switcher storage; overlap p95 is 11.3662%, with "
            "0/512 misses. Second-model process RSS increment is 1,859,584 B after "
            "excluding the already loaded audio fixture; RSS includes Core/runtime "
            "overhead. Host load averages were 8.87/9.33/8.57 before and "
            "8.67/9.24/8.56 after, so timing is preliminary and needs a quieter "
            "repeat."
        ),
        "audio_boundary_and_continuity": (
            "The post-processor reads/writes the existing float32 model buffer and "
            "adds no ADC/DAC or PCM conversion. The prepared native NAM graph "
            "handoff fades over 256 frames, produces no silent block, performs no "
            "callback allocation, and retains the retired graph through final use. "
            "This is a native regression only, not full app preset loading or a "
            "browser/WASM/Windows model-switch claim."
        ),
        "documentation": (
            "make -s test-docs passes with 326 source requirements / 354 tracked "
            "rows; make -s research-verify reports 275 completed checkpoints / "
            "19 queued after this record. JSON parsing and git diff --check pass."
        ),
    },
    "remaining": [
        "Integrate NAM playback, Amp EQ, and Amp Normalization into selectable production, browser/WASM, and Windows live-host routes with per-host automated tests and resource measurements.",
        "Complete user-visible full preset load/save and graph switching, including old-tail policy and callback-safe retirement.",
        "Implement device-rate adaptation, input calibration/model compensation, model provenance, and the general-session recorder where in scope; continue separate VST3/TONE3000 license/security review and decide JAM/LEARN scope.",
        "Repeat desktop timing in a controlled quiet-host window and finish manual listening, target-device performance, and physical audio checks."
    ],
    "official_source": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
            f"{TONEGRID_BASE}/Source/Effects/AmpEq/AmpEqParameters.h",
            f"{TONEGRID_BASE}/Source/Effects/AmpEq/AmpEqProcessor.h",
            f"{TONEGRID_BASE}/Source/AmpNormalizationProcessor.h",
            f"{TONEGRID_BASE}/Source/OutputDspNodes.h",
        ]
    },
    "source_urls": [
        f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
        f"{TONEGRID_BASE}/Source/Effects/AmpEq/AmpEqParameters.h",
        f"{TONEGRID_BASE}/Source/Effects/AmpEq/AmpEqProcessor.h",
        f"{TONEGRID_BASE}/Source/AmpNormalizationProcessor.h",
        f"{TONEGRID_BASE}/Source/OutputDspNodes.h",
    ],
    "qualification": (
        "This is independently authored native NAM output processing inspired "
        "by the pinned ToneGrid control map, not ToneGrid code, DSP, sound, "
        "device, capture, or application parity. No ToneGrid code or separately "
        "licensed assets are copied or bundled. The benchmark is a single "
        "elevated-load desktop run, not a device DSP meter or sustained real-time "
        "guarantee. MinGW compilation does not establish Windows runtime behavior."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Native implementation and local validation are published as "
        f"{IMPLEMENTATION_COMMIT} on upstream main. Focused native tests, MinGW "
        "cross-build, desktop DSP/memory measurements, documentation, JSON, and "
        "whitespace checks pass. Browser/WASM and Windows live-host routes, "
        "full presets, and physical device checks remain open."
    ),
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


def _records(state: dict[str, object]) -> list[dict[str, object]]:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return records


def _roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [item for item in _records(state) if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid full-source roadmap record")
    return matches[0]


def _validate_independent_state(state: dict[str, object]) -> None:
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


def has_matching_record(state: dict[str, object]) -> bool:
    matches = [item for item in _records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate ToneGrid NAM output DSP records found")
    if not matches:
        return False
    if matches[0] != RECORD:
        raise ValueError("existing ToneGrid NAM output DSP record differs; inspect it")
    roadmap = _roadmap(state)
    verification = roadmap.get("verification")
    remaining = roadmap.get("remaining")
    if (
        not isinstance(remaining, list)
        or ROADMAP_OUTPUT_DSP_REMAINING not in remaining
        or OLD_ROADMAP_OUTPUT_DSP in remaining
        or not (
            remaining.count(ROADMAP_NAM_REMAINING) == 1
            and OLD_ROADMAP_NAM_INTEGRATION not in remaining
            or remaining.count(OLD_ROADMAP_NAM_INTEGRATION) == 1
            and ROADMAP_NAM_REMAINING not in remaining
        )
        or roadmap.get("project_controls") != ROADMAP_PROJECT_CONTROLS
        or roadmap.get("status") != ROADMAP_STATUS
        or not isinstance(verification, dict)
        or verification.get("nam_output_dsp") != RECORD["status"]
        or verification.get("documentation") != ROADMAP_DOCUMENTATION
    ):
        raise ValueError("ToneGrid NAM output DSP roadmap update is incomplete or changed")
    return True


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    _validate_independent_state(source)
    record_present = has_matching_record(source)

    roadmap = _roadmap(source)
    remaining = roadmap.get("remaining")
    if record_present:
        if remaining.count(OLD_ROADMAP_NAM_INTEGRATION) != 1:
            return copy.deepcopy(source)
        result = copy.deepcopy(source)
        updated_roadmap = _roadmap(result)
        updated_roadmap["remaining"] = [
            ROADMAP_NAM_REMAINING if item == OLD_ROADMAP_NAM_INTEGRATION else item
            for item in updated_roadmap["remaining"]
        ]
        result["updated"] = DATE
        return result

    if (
        not isinstance(remaining, list)
        or remaining.count(OLD_ROADMAP_OUTPUT_DSP) != 1
        or remaining.count(OLD_ROADMAP_NAM_INTEGRATION) != 1
    ):
        raise ValueError("the ToneGrid NAM/output-DSP roadmap items changed")
    verification = roadmap.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")

    result = copy.deepcopy(source)
    updated_roadmap = _roadmap(result)
    updated_roadmap["remaining"] = [
        ROADMAP_OUTPUT_DSP_REMAINING if item == OLD_ROADMAP_OUTPUT_DSP else
        ROADMAP_NAM_REMAINING if item == OLD_ROADMAP_NAM_INTEGRATION else item
        for item in updated_roadmap["remaining"]
    ]
    updated_roadmap["project_controls"] = ROADMAP_PROJECT_CONTROLS
    updated_roadmap["status"] = ROADMAP_STATUS
    updated_verification = updated_roadmap["verification"]
    updated_verification["nam_output_dsp"] = RECORD["status"]
    updated_verification["documentation"] = ROADMAP_DOCUMENTATION
    result["updated"] = DATE
    _records(result).insert(0, copy.deepcopy(RECORD))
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
    _validate_independent_state(state)
    roadmap = _roadmap(state)
    remaining = roadmap.get("remaining")
    if (
        not has_matching_record(state)
        or not isinstance(remaining, list)
        or ROADMAP_NAM_REMAINING not in remaining
        or OLD_ROADMAP_NAM_INTEGRATION in remaining
    ):
        raise ValueError("published ToneGrid NAM output DSP record has not been applied")
    print(
        "Verified published ToneGrid NAM output DSP record; "
        f"completed={len(_records(state))}, queue={len(state['next_research'])}, "
        "independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()

    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    _validate_independent_state(state)
    if args.action == "verify":
        verify_state()
        return 0
    updated = build_updated_state(state)
    if updated == state:
        print("ToneGrid NAM output DSP record and roadmap are already applied; no state changed.")
        return 0
    if args.action == "plan":
        if has_matching_record(state):
            print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
            print("will update the NAM integration roadmap wording only; no record will be appended")
        else:
            print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
            print(
                "will append one NAM output-DSP checkpoint "
                f"({len(_records(state))} -> {len(_records(updated))})"
            )
        if has_matching_record(state):
            print(
                "will replace only the stale NAM integration wording; all "
                "records, other roadmap items, cursors, and queued research "
                "remain unchanged"
            )
        else:
            print(
                "will replace only the roadmap NAM-integration and "
                "Amp-EQ/normalization items, update their controls/status/verification, "
                "and preserve other history, cursors, and queued research"
            )
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded ToneGrid NAM output-DSP commit {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
