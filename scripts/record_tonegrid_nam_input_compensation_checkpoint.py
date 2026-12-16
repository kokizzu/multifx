#!/usr/bin/env python3
"""Record the published NAM input-compensation checkpoint in research state."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-16"
NAME = "ToneGrid source adoption — NAM per-model input compensation"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_URL = (
    "https://github.com/gbenselum/tonegrid-source/blob/"
    f"{TONEGRID_REVISION}/Source/NamInputCompensation.h"
)
OLD_REMAINING = (
    "Implement input calibration/compensation and a general session recorder; "
    "native metadata-attached Amp EQ and static Amp Normalization are published, "
    "with browser/WASM model-route integration still open. The Windows "
    "launch-time route is recorded separately."
)
NEW_REMAINING = (
    "Per-interface electrical input calibration, persistent per-model NAM "
    "compensation settings, and a general session recorder remain open; native "
    "metadata-attached Amp EQ and static Amp Normalization are published. The "
    "Windows launch-time compensation control is published, while browser/WASM "
    "model-route integration remains open."
)
ROADMAP_STATUS_SUFFIX = (
    " Per-model NAM input compensation is implemented in the native runtime and "
    "Windows launch-time route; persistent settings, device/interface calibration, "
    "and browser/WASM routing remain open."
)


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    status = (
        f"Implementation/docs commit {commit} is published and verified on "
        "upstream main. Focused native runtime and WASAPI route tests, docs, "
        "research, JSON, and whitespace checks pass. The native compensation "
        "trim adds no buffer or fixed latency, leaves dry bypass exact, and "
        "performs no callback allocation. Persistent per-model settings, "
        "electrical interface calibration, browser/WASM routing, and quiet-host "
        "performance remain open."
    )
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            f"ToneGrid source snapshot {TONEGRID_REVISION}; repository-local "
            "NAM A2 example and prerecorded Guitar-TECHS DI are used for tests; "
            "no ToneGrid capture or model is bundled."
        ),
        "feature": (
            "Add independent per-model NAM input compensation before inference "
            "with a neutral default and a bounded Windows launch-time control."
        ),
        "category": "NAM input calibration and compensation",
        "documented_controls": (
            "ToneGrid's pinned NamInputCompensation.h defines the source-side "
            "per-model compensation semantics. This record distinguishes that "
            "digital listening trim from electrical interface calibration, "
            "global input trim, and post-model loudness normalization."
        ),
        "project_controls": (
            "Multifx defaults to 0 dB and accepts finite −24…+24 dB compensation "
            "before NAM inference. The gain is folded into the existing mono "
            "input-scratch copy; unity keeps the copy-only path. Windows exposes "
            "the value as `--nam-input-compensation-db` on its launch-time NAM "
            "route. The value is not yet persisted with a preset/model profile "
            "and is not available through browser/WASM or other live hosts."
        ),
        "verification": {
            "native": (
                "`make -s test-nam-model-runtime` passes on the repository-local "
                "A2 model and prerecorded Guitar-TECHS stereo DI. Tests cover "
                "the −24/+24 dB bounds, rejection of out-of-range and non-finite "
                "values, audible response change at +6 dB, finite duplicated "
                "stereo output, exact dry bypass, unchanged scratch allocation, "
                "and zero process allocations."
            ),
            "windows_route": (
                "`make -s test-wasapi-nam-model-route` passes. It verifies the "
                "neutral 0 dB parser default, +6 dB parsing, range and duplicate "
                "rejection, wrong-effect rejection, and the configured callback "
                "route. `make -s windows-cross-build` passed the incremental "
                "17/17 MinGW targets before publication; this is compilation, "
                "not physical Windows endpoint testing."
            ),
            "performance_and_memory": (
                "On AMD Ryzen 9 5950X Release at 48 kHz stereo/128 frames "
                "(2.666667 ms budget), separate local-A2/Guitar-TECHS runtime "
                "runs at 0 and +6 dB each had 0/5,000 misses. The 0 dB run "
                "reported p50/p95/p99/p99.9/max 5.6661/17.9116/24.1034/38.2076/"
                "41.2275%; +6 dB reported 13.2004/25.9350/36.0190/38.4787/"
                "39.3686%. Separate noisy runs and possible SlimmableContainer "
                "submodel changes do not isolate the multiplier's incremental "
                "CPU cost. Known model-wrapper lower bound is 58,188 B, scratch "
                "is 1,024 B, and fixed latency is zero. The follow-up portable "
                "Windows-route profile reported p50/p95/p99/p99.9/max "
                "5.8869/9.7735/12.1132/16.2661/52.7058%, 0/5,000 misses, and "
                "387,164 B known route lower bound. Host load was high and rising; "
                "these are preliminary whole-route desktop measurements, not "
                "target-device or physical WASAPI performance."
            ),
            "audio_boundary": (
                "WASAPI still decodes endpoint PCM once into float32 and encodes "
                "once at final render; NAM and all intermediate effects remain "
                "float32. Compensation adds neither an endpoint conversion nor "
                "an audio buffer. Dry bypass remains sample-exact."
            ),
            "documentation": (
                "README.md, IMPLEMENTATION_CHECKLIST.md, and "
                "LATENCY_AND_QUALITY.md describe bounds, controls, memory, "
                "measurements, and unresolved persistence/calibration/browser "
                "work. `make -s test-docs` passes (326 requirements / 354 rows); "
                "the focused runtime and route tests pass; JSON, research, and "
                "whitespace checks pass after ledger application."
            ),
        },
        "remaining": [
            "Persist model-specific compensation in versioned preset/profile metadata and add a browser/WASM control when NAM browser routing is integrated.",
            "Implement electrical input calibration per device/interface without conflating it with digital Input Trim or NAM compensation.",
            "Repeat paired runtime and route benchmarks under controlled low host load; test physical Windows and supported target devices manually.",
        ],
        "official_source": {"urls": [TONEGRID_URL]},
        "source_urls": [TONEGRID_URL],
        "qualification": (
            "This is independently authored project behavior, not copied "
            "ToneGrid code, ToneGrid parity, or electrical dBu calibration. "
            "Global Input Trim, per-interface reference calibration, per-model "
            "pre-inference compensation, and post-model static normalization/EQ "
            "are distinct stages. Benchmark CPU percentages are whole-route "
            "measurements under noisy host conditions; they do not isolate the "
            "compensation multiplier. No ToneGrid captures, presets, or other "
            "assets are copied or bundled."
        ),
        "implementation_commit": commit,
        "status": status,
    }


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_implementation(commit: str) -> None:
    checkpoint(commit)
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "origin/main") or head != git("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", commit, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    changed = set(git("show", "--format=", "--name-only", commit).splitlines())
    required = {
        "src/nam/model_runtime.cpp",
        "tests/test_nam_model_runtime.cpp",
        "tests/test_wasapi_nam_model_route.cpp",
        "src/audio/wasapi_live_host_options.cpp",
    }
    if not required.issubset(changed):
        raise ValueError("published implementation commit lacks compensation paths")
    if any(path.startswith(".github/workflows/") for path in changed):
        raise ValueError("implementation commit unexpectedly changes a workflow")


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
            raise ValueError(f"{key} changed; inspect before applying")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")


def has_record(state: dict[str, object], commit: str) -> bool:
    expected = checkpoint(commit)
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate NAM input-compensation checkpoints found")
    if not matches:
        return False
    if matches[0] != expected:
        raise ValueError("existing NAM input-compensation record differs; inspect it")
    board = roadmap(state)
    verification = board.get("verification")
    remaining = board.get("remaining")
    status = board.get("status")
    if (
        not isinstance(verification, dict)
        or verification.get("nam_input_compensation") != expected["status"]
        or not isinstance(remaining, list)
        or remaining.count(NEW_REMAINING) != 1
        or OLD_REMAINING in remaining
        or not isinstance(status, str)
        or status.count(ROADMAP_STATUS_SUFFIX) != 1
    ):
        raise ValueError("ToneGrid roadmap update is incomplete or changed")
    return True


def build_updated_state(source: dict[str, object], commit: str) -> dict[str, object]:
    validate_independent_state(source)
    if has_record(source, commit):
        return copy.deepcopy(source)
    board = roadmap(source)
    verification = board.get("verification")
    remaining = board.get("remaining")
    status = board.get("status")
    if (
        not isinstance(verification, dict)
        or "nam_input_compensation" in verification
        or not isinstance(remaining, list)
        or remaining.count(OLD_REMAINING) != 1
        or NEW_REMAINING in remaining
        or not isinstance(status, str)
        or ROADMAP_STATUS_SUFFIX in status
    ):
        raise ValueError("ToneGrid roadmap changed; inspect before applying")
    result = copy.deepcopy(source)
    updated_board = roadmap(result)
    updated_board["verification"]["nam_input_compensation"] = checkpoint(commit)["status"]
    updated_board["remaining"] = [
        NEW_REMAINING if item == OLD_REMAINING else item
        for item in updated_board["remaining"]
    ]
    updated_board["status"] += ROADMAP_STATUS_SUFFIX
    result["updated"] = DATE
    records(result).insert(0, checkpoint(commit))
    return result


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def verify_state(commit: str) -> None:
    require_published_implementation(commit)
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    if not has_record(state, commit):
        raise ValueError("published NAM input-compensation checkpoint is not applied")
    print(
        "Verified published NAM input-compensation checkpoint; "
        f"completed={len(records(state))}, queue={len(state['next_research'])}, "
        "independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    parser.add_argument("implementation_commit")
    args = parser.parse_args()
    require_published_implementation(args.implementation_commit)
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    if args.action == "verify":
        verify_state(args.implementation_commit)
        return 0
    updated = build_updated_state(state, args.implementation_commit)
    if updated == state:
        print("NAM input-compensation checkpoint is already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {args.implementation_commit}")
        print(f"will append one record ({len(records(state))} -> {len(records(updated))})")
        print("will update only the NAM compensation roadmap verification and remaining item")
        print("will preserve the Fractal checkpoint, both cursors, and the 19-item queue")
        return 0
    write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
    print("Applied guarded NAM input-compensation ledger; run verify before commit.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"NAM input-compensation checkpoint failed: {error}")
        raise SystemExit(1)
