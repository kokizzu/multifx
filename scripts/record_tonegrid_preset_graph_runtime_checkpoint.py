#!/usr/bin/env python3
"""Record the published partial preset graph runtime in research-state.json."""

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
NAME = "ToneGrid source adoption — native preset graph runtime subset"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
IMPLEMENTATION_COMMIT = "8a593c7df72547a1e31a94a1bc28c682b498f85c"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}"

PROJECT_CONTROLS_APPENDIX = (
    " A native partial preset runtime maps only version 1 CleanBoost and Standard "
    "Delay stages with supported scene overrides, strict IDs/types/ranges, and "
    "off-callback preparation. The existing switcher crossfades over 256 frames. "
    "Delay draining requires enough budget for the initial enabled serial delay "
    "lead, its repeat window, the caller's quiet window, and the final ramp. Unsupported "
    "stages, assets, controllers, layouts, tempo sync, and quality profiles fail closed. "
    "This is not full preset UI, WASAPI, browser/WASM, or 13-stage integration."
)
DOCUMENTATION_APPENDIX = (
    " The partial native preset runtime and its measured overlap CPU/memory are "
    "recorded in IMPLEMENTATION_CHECKLIST.md and LATENCY_AND_QUALITY.md; production "
    "UI, host integration, NAM slots, and complete 13-stage support remain open."
)
OLD_COMPLETED_COUNT = (
    "after this record, make -s research-verify should report "
    "275 completed checkpoints / 19 queued."
)
NEW_COMPLETED_COUNT = (
    "after this record, make -s research-verify should report "
    "279 completed checkpoints / 19 queued."
)
STATUS_APPENDIX = f" Native preset graph runtime subset is published in {IMPLEMENTATION_COMMIT}."

CHECKPOINT_STATUS = (
    f"The partial native CleanBoost/Standard Delay graph runtime is published in "
    f"{IMPLEMENTATION_COMMIT} on upstream main. Focused preset-runtime, document, "
    "graph-switcher, WASAPI continuity, documentation, JSON, and whitespace checks "
    "pass, and MinGW compiles the shared runtime. The full 217-test suite reaches "
    "215/217 because the unrelated Poly Sustain and Convolution Reverb timing probes "
    "miss 4 and 1 deadlines, respectively, during heavy host load; the standalone "
    "Poly Sustain host test previously passed with zero misses. A 100,000-callback "
    "local-DI graph benchmark reports p95 callback-budget use of 0.2096% steady and "
    "0.4706% during crossfade/tail, no benchmark misses, and 334,004 B peak graph "
    "overlap excluding allocator metadata and the fixture. Production preset UI, "
    "WASAPI/browser integration, all 13 stages, NAM slots, and manual device tests remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source snapshot {TONEGRID_REVISION}; application and "
        "hardware behavior are not asserted as Multifx parity."
    ),
    "feature": (
        "Build a bounded native factory for versioned preset stages and hand off "
        "prepared graphs without silent samples, while preserving delay repeats "
        "within an explicit tail-drain limit."
    ),
    "category": "preset graph runtime",
    "documented_controls": (
        "The pinned ToneGrid README and source crosswalk describe saved presets and "
        "a 13-slot board. Those source requirements do not prescribe Multifx's "
        "effect mapping, graph-switch design, callback budget, or memory use."
    ),
    "project_controls": (
        "The first native factory supports only CleanBoost v1 (gain 0–24 dB, 0 dB "
        "default) and Standard Delay v1 (1–2,000 ms, feedback 0–0.95, mix 0–1; "
        "defaults 350 ms/0.25/0.25). Supported named-scene overrides are resolved "
        "before graph construction. Replacement effects and workspaces are prepared "
        "off callback; the existing 256-frame graph switcher performs the transition. "
        "The delay tail policy accounts for the initial serial lead and a full repeat "
        "window, adds the requested quiet window and final ramp, and rejects shorter "
        "maximums without altering the active graph. The process path stays float32; "
        "the host decodes endpoint PCM once and encodes once after the effect chain."
    ),
    "verification": {
        "automated": (
            "make -s test-preset-graph-runtime, test-preset-document, "
            "test-realtime-graph-switcher, test-windows-switch-continuity, "
            "test-docs, research-verify, jq empty research-state.json, "
            "git diff --check, and make -s windows-cross-build pass. The focused "
            "runtime regression checks scene mapping, no-silent-sample crossfade, "
            "zero callback allocations, delayed first and feedback-repeat echoes, "
            "undersized-tail rejection, and safe failure for unsupported documents. "
            "The full suite reaches 215/217: Poly Sustain misses 4/20,000 and "
            "Convolution Reverb misses 1/20,000 in timing probes under heavy shared-host load."
        ),
        "performance_and_memory": (
            "AMD Ryzen 9 5950X Linux Release, local prerecorded Guitar-TECHS stereo DI, "
            "48 kHz stereo, 128-frame callbacks (2.6667 ms), 5,000 warm-up and 100,000 "
            "steady callbacks. The single run measured one-graph p50/p95/p99/p99.9/max "
            "budget use of 0.1091/0.2096/0.2400/0.5460/4.5185%; the 256-frame "
            "crossfade measured 0.2295/0.4706/0.5528/0.6878/0.6878%; and tail drain "
            "measured 0.2333/0.4710/0.5374/0.8044/4.5849%. There were zero deadline "
            "misses in 100,000 steady callbacks, 196 crossfade callbacks, and 99,804 "
            "tail callbacks. One graph uses 139,854 B; peak overlap is 334,004 B, "
            "excluding allocator metadata and the fixture. Host load averaged "
            "12.02/11.01/13.89 before and 15.20/11.82/14.10 after."
        ),
        "latency_and_limits": (
            "Graph transitions use a 256-frame crossfade and add no format conversion "
            "between effects. Delay tails are bounded: the caller's maximum remains "
            "an explicit cutoff, and high-feedback or long-delay tails may reach it. "
            "This benchmark is a desktop callback profile, not an audio-device DSP "
            "meter, whole-app CPU figure, or target-device guarantee. Only two stage "
            "types are supported; application presets, WASAPI/browser playback, all "
            "13 stages, NAM assets, and physical playback are not integrated."
        ),
        "documentation": (
            "README.md, IMPLEMENTATION_CHECKLIST.md, and LATENCY_AND_QUALITY.md "
            "record the supported subset, fail-closed limits, repeated-tail behavior, "
            "single input/output PCM conversion boundaries, measured CPU/memory, "
            "test results, and remaining application integration."
        ),
    },
    "remaining": [
        "Connect the native runtime to production preset persistence and application hosts; only CleanBoost and Standard Delay are currently mapped.",
        "Integrate the NAM slot and its model provenance, preparation, and tail policy into saved production graphs.",
        "Measure broader production graphs and target-device performance; manual listening and physical-device checks remain open.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
            f"{TONEGRID_BASE}/README.md",
            f"{TONEGRID_BASE}/LICENSING.md",
        ]
    },
    "source_urls": [
        f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
        f"{TONEGRID_BASE}/README.md",
        f"{TONEGRID_BASE}/LICENSING.md",
    ],
    "qualification": (
        "This implementation is independently authored and does not copy ToneGrid's "
        "AGPL-3.0-only application code, models, presets, IRs, artwork, or lesson assets. "
        "It is a partial native preset-runtime foundation, not application coverage or "
        "ToneGrid DSP/sound parity. Unsupported document features fail closed."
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
        raise ValueError("duplicate native preset-runtime checkpoints found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing native preset-runtime record differs; inspect it")
    return matches[0]


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_independent_state(source)
    existing = matching_record(source)
    result = copy.deepcopy(source)
    target = roadmap(result)

    controls = target.get("project_controls")
    if not isinstance(controls, str):
        raise ValueError("roadmap project_controls must remain a string")
    if not controls.endswith(PROJECT_CONTROLS_APPENDIX):
        if PROJECT_CONTROLS_APPENDIX.strip() in controls:
            raise ValueError("partial native preset-runtime controls note found")
        target["project_controls"] = controls.rstrip() + PROJECT_CONTROLS_APPENDIX

    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("roadmap verification must remain an object")
    previous = verification.get("native_preset_graph_runtime")
    if previous is not None and previous != CHECKPOINT_STATUS:
        raise ValueError("existing native preset-runtime verification differs")
    verification["native_preset_graph_runtime"] = CHECKPOINT_STATUS
    documentation = verification.get("documentation")
    if not isinstance(documentation, str):
        raise ValueError("roadmap documentation verification must remain a string")
    old_count = documentation.count(OLD_COMPLETED_COUNT)
    new_count = documentation.count(NEW_COMPLETED_COUNT)
    if old_count == 1 and new_count == 0:
        documentation = documentation.replace(OLD_COMPLETED_COUNT, NEW_COMPLETED_COUNT)
        verification["documentation"] = documentation
    elif old_count != 0 or new_count != 1:
        raise ValueError("roadmap research-verification count changed; inspect before applying")
    if not documentation.endswith(DOCUMENTATION_APPENDIX):
        if DOCUMENTATION_APPENDIX.strip() in documentation:
            raise ValueError("partial native preset-runtime documentation note found")
        verification["documentation"] = documentation.rstrip() + DOCUMENTATION_APPENDIX

    status = target.get("status")
    if not isinstance(status, str):
        raise ValueError("roadmap status must remain a string")
    if not status.endswith(STATUS_APPENDIX):
        if STATUS_APPENDIX.strip() in status:
            raise ValueError("partial native preset-runtime status note found")
        target["status"] = status.rstrip() + STATUS_APPENDIX

    if existing is None:
        records(result).insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def write_atomic(path: Path, content: str) -> None:
    temporary_path: Path | None = None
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
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    if build_updated_state(state) != state:
        raise ValueError("published native preset-runtime checkpoint is not recorded")
    print(
        "Verified published native preset-runtime checkpoint; "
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
        print("Native preset-runtime research record is already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        record_exists = matching_record(state) is not None
        print(
            ("will validate the existing checkpoint" if record_exists else
             f"will prepend one checkpoint ({len(records(state))} -> "
             f"{len(records(updated))})")
            + " and update only the ToneGrid roadmap"
        )
        print(
            "will preserve prior records, independent current/latest checkpoints, "
            "both cursors, and all 19 queued research items"
        )
    elif args.action == "apply":
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded native preset-runtime commit {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
