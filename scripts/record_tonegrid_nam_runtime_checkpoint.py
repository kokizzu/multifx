#!/usr/bin/env python3
"""Record the published native NAM A2 runtime in research-state.json."""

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
NAME = "ToneGrid source adoption — native NAM A2 runtime"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
IMPLEMENTATION_COMMIT = "3003787115ce7c9dd8806d9226cf2e11204b1c51"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
CORE_COMMIT = "c52bc01c510fefeb466b674a6f4441719f690177"
TONEGRID_URL = (
    f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}"
)
NAM_FORMAT_URL = "https://neural-amp-modeler.readthedocs.io/en/latest/model-file.html"
CORE_URL = (
    "https://github.com/sdatkinson/NeuralAmpModelerCore/tree/"
    f"{CORE_COMMIT}"
)
OLD_ROADMAP_NAM = (
    "Integrate and test supported NAM playback including A2 Fast; verify the "
    "architecture-aware weights_hash; add calibration, off-callback loading "
    "and prewarm, and model provenance. Metadata-only inspection is now published."
)
ROADMAP_NAM_REMAINING = (
    "Integrate the published native A2 NAM runtime into production graphs and "
    "browser/WASM and Windows host routes; add prepared no-gap model swaps, "
    "input calibration, model provenance, and per-host CPU/memory/latency tests. "
    "Native standalone playback, off-callback load/prewarm, optional "
    "architecture-aware weights_hash verification, and the 48 kHz default are "
    "published."
)
ROADMAP_PROJECT_CONTROLS = (
    "Multifx keeps the existing 162-row categorized picker. Its separate "
    "pre-pedal Off/Transpose/Octaver stage uses the existing EcoV1 shifter and "
    "does not claim ToneGrid tracking or sound parity. A bounded inspector "
    "records exact-file SHA-256 for user-supplied NAM files. A separate native "
    "float32 runtime accepts bounded A2-shaped WaveNet and SlimmableContainer "
    "models, verifies an optional architecture-aware weights_hash claim, "
    "assumes the format's 48 kHz default when absent, and requires the model "
    "rate to match the host. Construction, reset, and prewarm occur off the "
    "callback; processing uses preallocated float32 scratch and advances model "
    "state while bypassed. This standalone processor is not yet connected to "
    "the production graph, picker, browser/WASM, or Windows live host. WASAPI "
    "decodes endpoint PCM once to float32, keeps effects float32, and encodes "
    "once at final render; browser audio is Float32. Android/Linux live routes "
    "and device-rate conversion remain open."
)
ROADMAP_STATUS = (
    "The pre-pedal PitchEngine is published in "
    "0f0e06800b04057c20490fb593be50027411c5cf, the bounded NAM inspector in "
    "d0f6209c56622428397921a4ce6d42e2b82a8505, and the native NAM A2 runtime "
    f"in {IMPLEMENTATION_COMMIT}. The wider ToneGrid adoption remains in "
    "progress: host graph integration and no-gap model swaps, full presets, "
    "rate adaptation, calibration, model-attached output processing, recording, "
    "and application workflows remain open."
)
ROADMAP_DOCUMENTATION = (
    "README.md, IMPLEMENTATION_CHECKLIST.md, and LATENCY_AND_QUALITY.md record "
    "native A2 runtime scope, benchmark qualifications, single float32 audio "
    "stream requirements, and remaining host/preset work. make -s test-docs "
    "passes with 326 source requirements / 354 tracked rows; after this record, "
    "make -s research-verify should report 274 completed checkpoints / 19 queued."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"NAM Core v0.6.2 pinned at {CORE_COMMIT}; ToneGrid source comparison "
        f"pinned at {TONEGRID_REVISION}."
    ),
    "feature": (
        "Implement standalone native float32 playback for a bounded, explicit "
        "subset of user-supplied NAM A2 models."
    ),
    "category": "NAM model inference runtime",
    "documented_controls": (
        "The ToneGrid source enables NAM A2 Fast. The NAM model format treats "
        "an absent sample_rate as a 48 kHz default and may include an optional "
        "architecture-aware weights_hash claim. NAM Core v0.6.2 includes the "
        "A2 Fast implementation; other model architectures are not inferred "
        "to be supported by this runtime."
    ),
    "project_controls": (
        "The loader accepts only A2-shaped WaveNet models with supported "
        "3- or 8-channel configuration and bounded SlimmableContainer models "
        "with at most two A2 submodels. It requires mono-in/mono-out Core "
        "models, uses the 48 kHz default only when sample_rate is absent, and "
        "rejects host/model sample-rate mismatches. A present weights_hash is "
        "recomputed and verified; absent or null claims remain unverified. "
        "File reading, inspection, Core construction, reset, and prewarm occur "
        "outside the audio callback. The processor uses 128-frame float32 "
        "scratch, handles larger blocks in chunks, maps stereo input from the "
        "left channel, duplicates the mono output, and advances model state "
        "while bypassed. No ToneGrid capture or user-owned model is bundled. "
        "The runtime is standalone and is not yet connected to a picker, "
        "production preset graph, browser/WASM, or Windows live route."
    ),
    "verification": {
        "native": (
            "make -s test-nam-model-runtime and make -s test-nam-model-inspector "
            "pass. Runtime coverage includes the Core A2 example model, "
            "user-supplied local 48 kHz stereo Guitar-TECHS DI, supported and "
            "rejected architectures/rates/channels, optional weights_hash "
            "verification and false-claim rejection, larger-block chunking, "
            "stereo mapping, finite output, bypass state advancement, and zero "
            "processing allocations."
        ),
        "windows": (
            "make -s windows-cross-build exits successfully and compiles the "
            "NAM Core runtime objects and benchmark with MinGW. This is a "
            "Windows cross-build only; the runtime is not connected to the "
            "Windows live host and no physical Windows execution occurred."
        ),
        "performance_and_memory": (
            "Release AMD Ryzen 9 5950X; local Guitar-TECHS stereo DI; 48 kHz, "
            "128-frame callbacks (2.6667 ms), 1,000 warm-up and 5,000 measured "
            "blocks. Whole runtime call budget use p50/p95/p99/p99.9/max is "
            "5.0818/5.8108/6.9924/8.9298/18.8202%, with 0/5,000 deadline "
            "misses. Model load+prewarm is 16.7647 ms; scratch 1,024 B; "
            "parameter payload lower bound 56,068 B; reported memory lower "
            "bound 57,668 B; process RSS rises 3,358,720 B including Core and "
            "runtime overhead. Host load averages before/after are "
            "3.97/5.34/6.43 and 4.36/5.28/6.36, so this is a preliminary desktop "
            "run, not sustained target-device evidence."
        ),
        "audio_boundary_and_continuity": (
            "The standalone NAM effect processes float32 only and adds no PCM "
            "or ADC/DAC conversion. Existing WASAPI tests confirm one capture "
            "decode, float32 effects, and one final render encode; browser audio "
            "uses Float32. Effect-toggle and effect-mask scene continuity tests "
            "pass independently, but the NAM runtime is not integrated, so no "
            "NAM switch or full-preset continuity claim is made."
        ),
        "documentation": (
            "make -s test-docs passes with 326 source requirements / 354 tracked "
            "rows; make -s research-verify reports 274 completed checkpoints / "
            "19 queued after this record. JSON parsing and git diff --check pass."
        ),
    },
    "remaining": [
        "Integrate the native A2 runtime into production graphs and browser/WASM and Windows live routes, with prepared no-gap model swaps, old-state/tail policy, and per-host automated tests.",
        "Implement metadata-attached Amp EQ and static Amp Normalization; add input calibration/compensation, model provenance, and sample-rate adaptation where needed.",
        "Complete 13-slot presets, session recording, and any in-scope JAM/LEARN, VST3, or TONE3000 work after their scope and license/security checks.",
    ],
    "official_source": {"urls": [TONEGRID_URL, CORE_URL, NAM_FORMAT_URL]},
    "source_urls": [TONEGRID_URL, CORE_URL, NAM_FORMAT_URL],
    "qualification": (
        "This is native playback for a limited supported NAM A2 model subset, "
        "not ToneGrid application parity or a claim that all NAM models work. "
        "The optional architecture-aware hash is checked only when a model "
        "contains a claim; a missing/null hash is not verified. The model-rate "
        "must match the host until rate adaptation is implemented. No ToneGrid "
        "code, capture, IR, preset, artwork, or lesson content is copied or "
        "bundled. Performance values are single-run desktop processor-call "
        "measurements, not incremental device DSP-meter readings."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Implementation and local validation are published as "
        f"{IMPLEMENTATION_COMMIT} on upstream main. Focused native runtime and "
        "inspector tests, MinGW cross-build, documentation, research, JSON, and "
        "whitespace checks pass. Browser/WASM and Windows live-host integration, "
        "prepared model swaps, complete presets, and physical device checks "
        "remain open."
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
        raise ValueError("expected exactly one ToneGrid adoption roadmap record")
    return matches[0]


def _validate_independent_state(state: dict[str, object]) -> None:
    current = state.get("current_checkpoint")
    latest = state.get("latest_audit")
    if not isinstance(current, dict) or current.get("name") != CURRENT_CHECKPOINT:
        raise ValueError("current flagship checkpoint changed; inspect before applying")
    if not isinstance(latest, dict) or latest.get("name") != CURRENT_CHECKPOINT:
        raise ValueError("latest audit no longer matches the independent checkpoint")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")


def has_matching_record(state: dict[str, object]) -> bool:
    matches = [item for item in _records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate ToneGrid native NAM runtime records found")
    if not matches:
        return False
    if matches[0] != RECORD:
        raise ValueError("existing native NAM runtime record differs; inspect it")
    roadmap = _roadmap(state)
    remaining = roadmap.get("remaining")
    verification = roadmap.get("verification")
    if (
        not isinstance(remaining, list)
        or OLD_ROADMAP_NAM in remaining
        or ROADMAP_NAM_REMAINING not in remaining
        or roadmap.get("project_controls") != ROADMAP_PROJECT_CONTROLS
        or roadmap.get("status") != ROADMAP_STATUS
        or not isinstance(verification, dict)
        or verification.get("nam_native_runtime") != RECORD["status"]
        or verification.get("documentation") != ROADMAP_DOCUMENTATION
    ):
        raise ValueError("ToneGrid runtime roadmap update is incomplete or changed")
    return True


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    _validate_independent_state(source)
    if has_matching_record(source):
        return copy.deepcopy(source)

    roadmap = _roadmap(source)
    remaining = roadmap.get("remaining")
    if not isinstance(remaining, list) or remaining.count(OLD_ROADMAP_NAM) != 1:
        raise ValueError("the current ToneGrid NAM roadmap item changed")
    verification = roadmap.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")

    result = copy.deepcopy(source)
    updated_roadmap = _roadmap(result)
    updated_roadmap["remaining"] = [
        ROADMAP_NAM_REMAINING if item == OLD_ROADMAP_NAM else item
        for item in updated_roadmap["remaining"]
    ]
    updated_roadmap["project_controls"] = ROADMAP_PROJECT_CONTROLS
    updated_roadmap["status"] = ROADMAP_STATUS
    updated_roadmap["verification"]["nam_native_runtime"] = RECORD["status"]
    updated_roadmap["verification"]["documentation"] = ROADMAP_DOCUMENTATION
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
    if not has_matching_record(state):
        raise ValueError("published native NAM runtime record has not been applied")
    print(
        "Verified published ToneGrid native NAM runtime record; "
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
    if has_matching_record(state):
        print("ToneGrid native NAM runtime record is already applied; no state changed.")
        return 0
    updated = build_updated_state(state)
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            "will append one NAM runtime checkpoint "
            f"({len(_records(state))} -> {len(_records(updated))})"
        )
        print(
            "will replace only the ToneGrid roadmap NAM item, project controls, "
            "status, and verification; independent cursors and all other queued "
            "research items remain unchanged"
        )
    elif args.action == "apply":
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Appended ToneGrid native NAM runtime record for {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
