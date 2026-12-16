#!/usr/bin/env python3
"""Append the verified ToneGrid NAM Windows-host route to research state."""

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
NAME = "ToneGrid source adoption — Windows NAM live host route"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_SOURCE = f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}"
OLD_CONTROLS = (
    "The NAM path is not yet wired into the production picker, full preset flow, "
    "browser/WASM, or Windows live host."
)
NEW_CONTROLS = (
    "The Windows host has a user-supplied launch-time NAM route with startup "
    "float passthrough and 256-frame startup/on-off transitions; NAM is not yet "
    "a persisted production picker slot or full preset flow. Browser/WASM and "
    "Android/Linux live routes remain open."
)
OLD_ROUTE_REMAINING = (
    "Integrate the published native A2 NAM runtime and output processor into "
    "selectable production graphs, browser/WASM, and Windows live-host routes; "
    "complete prepared preset switching and old-state/tail policy; add model "
    "provenance and calibration; and measure CPU, memory, latency, and allocations "
    "per host. Native standalone playback, metadata Amp EQ/normalization, and a "
    "focused prepared 256-frame graph-handoff regression are published."
)
NEW_ROUTE_REMAINING = (
    "Integrate the native A2 NAM runtime and output processor into the saved "
    "13-slot production graph and browser/WASM; the Windows launch-time host "
    "route is available but does not provide a saved model slot. Complete prepared "
    "preset switching and old-state/tail policy; add model provenance and "
    "calibration; and measure CPU, memory, latency, and allocations per host. "
    "Native standalone playback, metadata Amp EQ/normalization, the prepared "
    "256-frame graph-handoff regression, and the Windows launch-time route are "
    "published."
)
OLD_OUTPUT_ROUTE_REMAINING = (
    "Implement input calibration/compensation and a general session recorder; "
    "native metadata-attached Amp EQ and static Amp Normalization are published, "
    "with browser/WASM and Windows live-host model-route integration still open."
)
NEW_OUTPUT_ROUTE_REMAINING = (
    "Implement input calibration/compensation and a general session recorder; "
    "native metadata-attached Amp EQ and static Amp Normalization are published, "
    "with browser/WASM model-route integration still open. The Windows "
    "launch-time route is recorded separately."
)
DOCS_SUFFIX = (
    " The Windows launch-time NAM route, float32 startup passthrough, 256-frame "
    "startup/on-off transitions, measured callback budget, and memory limits are "
    "documented; browser/WASM routing and persisted NAM preset slots remain open."
)


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            f"ToneGrid source snapshot {TONEGRID_REVISION}; user-supplied local "
            "NAM model in the route test; no ToneGrid capture or model is bundled."
        ),
        "feature": (
            "Expose the native A2 NAM runtime through a user-supplied Windows "
            "WASAPI launch-time route with continuous startup and effect toggles."
        ),
        "category": "NAM live host route",
        "documented_controls": (
            "The pinned ToneGrid crosswalk motivates user-supplied NAM model "
            "routing but does not establish this Windows CLI, transition law, "
            "host latency, or model choices as ToneGrid behavior."
        ),
        "project_controls": (
            "Select `--effect nam-amp --nam-model PATH`. The model is loaded and "
            "prewarmed off callback, and a model/host rate mismatch is rejected. "
            "Float32 dry passthrough continues while the WASAPI endpoint is open "
            "and the model prepares; startup and lock-free B-key on/off changes "
            "use 256-frame wet-difference fades. Bypass advances the recurrent "
            "model to keep its state warm, so model CPU continues while bypassed. "
            "No saved NAM slot or complete preset graph is provided."
        ),
        "verification": {
            "native": (
                "`make -s test-wasapi-nam-model-route` passes with local "
                "Guitar-TECHS stereo DI and the repository-local A2 example. It "
                "covers CLI parsing, 48 kHz/model mismatch rejection, pre-ready "
                "float passthrough, startup/on/off sample-boundary continuity, "
                "finite audible callbacks, and zero callback allocations. "
                "`make -s test-nam-model-runtime` and "
                "`make -s test-windows-switch-continuity` also pass."
            ),
            "windows": (
                "`make -s windows-cross-build` compiles the WASAPI NAM processor, "
                "Windows host hotkey, and route benchmark with MinGW. Physical "
                "Windows endpoint playback remains untested."
            ),
            "performance_and_memory": (
                "AMD Ryzen 9 5950X, CMake Release, 48 kHz stereo, 128 frames "
                "(2.666667 ms budget), 1,000 warm-up and 5,000 measured callbacks "
                "on local prerecorded Guitar-TECHS DI. Portable processor callback "
                "p50/p95/p99/p99.9/max use is 5.176650/6.433313/9.044850/"
                "31.963988/53.761463% for NAM and 0/5,000 misses; peak-limiter "
                "baseline is 0.033000/0.041250/0.052875/0.246750/0.965662% and "
                "0/5,000 misses. NAM preparation is 18.417569 ms. Reported model "
                "memory lower bound is 58,180 B; known route lower bound is "
                "387,148 B; process-wide RSS rises 3,031,040 B during preparation. "
                "Core activation/history and allocator overhead are not exposed. "
                "Zero algorithmic latency samples and no callback allocations; "
                "physical endpoint timing is not measured."
            ),
            "audio_boundary_and_continuity": (
                "WASAPI decodes endpoint PCM once at capture and encodes float "
                "output once at final render. The host, NAM stage, and other "
                "effects use float32; internal channel-layout mapping is float-only. "
                "Startup remains float passthrough until preparation completes, "
                "then fades over 256 frames. The B-key effect toggle uses the same "
                "256-frame transition; full preset switching remains open."
            ),
            "documentation": (
                "README.md, IMPLEMENTATION_CHECKLIST.md, and LATENCY_AND_QUALITY.md "
                "record startup, toggle, boundary conversion, CPU, memory, and "
                "latency limits. `make -s test-docs`, `make -s research-verify`, "
                "`jq empty research-state.json`, and `git diff --check` pass."
            ),
        },
        "remaining": [
            "Route NAM models through browser/WASM and persisted 13-slot preset graphs, with callback-safe prepared model swaps and old-state/tail policy.",
            "Repeat performance on a quieter host and manually verify physical Windows endpoint playback and target-device timing.",
        ],
        "official_source": {"urls": [TONEGRID_SOURCE]},
        "source_urls": [TONEGRID_SOURCE],
        "qualification": (
            "The Windows launch-time route is an independently integrated "
            "project path, not ToneGrid application parity or a saved NAM slot. "
            "Benchmark timings measure the portable callback on Linux, not actual "
            "WASAPI scheduling or Windows device latency. The NAM memory figure "
            "is a lower bound. No ToneGrid captures, presets, or other assets are "
            "copied or bundled."
        ),
        "implementation_commit": commit,
        "status": (
            f"Implementation and validation commit {commit} is published on "
            "upstream main. Focused native runtime/route tests, Windows continuity, "
            "MinGW cross-build, docs, research, JSON, and diff checks pass; "
            "browser/WASM routing, saved presets, physical playback, and quiet-host "
            "timing remain open."
        ),
    }


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_implementation(commit: str) -> None:
    checkpoint(commit)
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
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
        "src/audio/wasapi_live_effect_processor.cpp",
        "tests/test_wasapi_nam_model_route.cpp",
        "apps/windows_live_host.cpp",
    }
    if not required.issubset(changed):
        raise ValueError("published implementation commit is missing required route paths")
    if any(path.startswith(".github/workflows/") for path in changed):
        raise ValueError("implementation commit unexpectedly changes a GitHub workflow")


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
    record = checkpoint(commit)
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate Windows NAM route checkpoints found")
    if not matches:
        return False
    if matches[0] != record:
        raise ValueError("existing Windows NAM route record differs; inspect it")
    board = roadmap(state)
    remaining = board.get("remaining")
    verification = board.get("verification")
    project_controls = board.get("project_controls")
    docs = verification.get("documentation") if isinstance(verification, dict) else None
    if (
        not isinstance(remaining, list)
        or remaining.count(NEW_ROUTE_REMAINING) != 1
        or OLD_ROUTE_REMAINING in remaining
        or remaining.count(NEW_OUTPUT_ROUTE_REMAINING) != 1
        or OLD_OUTPUT_ROUTE_REMAINING in remaining
        or not isinstance(project_controls, str)
        or project_controls.count(NEW_CONTROLS) != 1
        or OLD_CONTROLS in project_controls
        or not isinstance(verification, dict)
        or verification.get("windows_nam_live_route") != record["status"]
        or not isinstance(docs, str)
        or docs.count(DOCS_SUFFIX) != 1
    ):
        raise ValueError("ToneGrid Windows NAM roadmap update is incomplete or changed")
    return True


def build_updated_state(source: dict[str, object], commit: str) -> dict[str, object]:
    validate_independent_state(source)
    if has_record(source, commit):
        return copy.deepcopy(source)

    board = roadmap(source)
    project_controls = board.get("project_controls")
    verification = board.get("verification")
    remaining = board.get("remaining")
    docs = verification.get("documentation") if isinstance(verification, dict) else None
    if (
        not isinstance(project_controls, str)
        or project_controls.count(OLD_CONTROLS) != 1
        or NEW_CONTROLS in project_controls
        or not isinstance(verification, dict)
        or "windows_nam_live_route" in verification
        or not isinstance(docs, str)
        or docs.count(DOCS_SUFFIX.strip()) != 0
        or not isinstance(remaining, list)
        or remaining.count(OLD_ROUTE_REMAINING) != 1
        or remaining.count(OLD_OUTPUT_ROUTE_REMAINING) != 1
    ):
        raise ValueError("the ToneGrid roadmap changed; inspect before applying")

    result = copy.deepcopy(source)
    updated_board = roadmap(result)
    updated_board["project_controls"] = updated_board["project_controls"].replace(
        OLD_CONTROLS, NEW_CONTROLS, 1
    )
    updated_verification = updated_board["verification"]
    updated_verification["windows_nam_live_route"] = checkpoint(commit)["status"]
    updated_verification["documentation"] += DOCS_SUFFIX
    updated_board["remaining"] = [
        NEW_ROUTE_REMAINING if item == OLD_ROUTE_REMAINING
        else NEW_OUTPUT_ROUTE_REMAINING if item == OLD_OUTPUT_ROUTE_REMAINING
        else item
        for item in updated_board["remaining"]
    ]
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
        raise ValueError("published Windows NAM route checkpoint has not been applied")
    print(
        "Verified published ToneGrid Windows NAM route checkpoint; "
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
        print("ToneGrid Windows NAM route checkpoint is already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {args.implementation_commit}")
        print(f"will append one research record ({len(records(state))} -> {len(records(updated))})")
        print("will update only the matching ToneGrid roadmap route and verification fields")
        print("the 19-item queue and independent research cursors will be preserved")
        return 0
    write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
    print("Applied the guarded Windows NAM route checkpoint; run verify before commit.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"ToneGrid Windows NAM route checkpoint failed: {error}")
        raise SystemExit(1)
