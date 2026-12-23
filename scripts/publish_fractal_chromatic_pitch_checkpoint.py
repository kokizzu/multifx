#!/usr/bin/env python3
"""Prepare or publish the Fractal Chromatic Pitch checkpoint in isolation."""

from __future__ import annotations

import hashlib
import importlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
CHECKPOINT = "fractal-chromatic-pitch"
PLAN_ROOT = Path(tempfile.gettempdir())
FEATURE_PATHS = (
    "CMakeLists.txt",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "apps/fractal_chromatic_pitch_bench.cpp",
    "include/tabletfx/effects/fractal_chromatic_pitch.hpp",
    "research-state.json",
    "src/effects/fractal_custom_shifter.cpp",
    "src/effects/fractal_chromatic_pitch.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_fractal_custom_shifter.cpp",
    "tests/test_fractal_chromatic_pitch.cpp",
    "web/app.js",
)


def build_review_record(
    *, base_commit: str, branch: str, remote: str,
    paths: list[str], patch_sha256: str,
) -> dict[str, Any]:
    return {
        "base_commit": base_commit,
        "branch": branch,
        "checkpoint": CHECKPOINT,
        "paths": sorted(paths),
        "patch_sha256": patch_sha256,
        "remote": remote,
    }


def verify_reviewed_plan(reviewed: dict[str, Any], current: dict[str, Any]) -> None:
    if reviewed != current:
        raise SystemExit(
            "Fractal Chromatic Pitch differs from the reviewed base/hash/path plan; refusing publication"
        )


def verify_real_index_unchanged(before: str, after: str) -> None:
    if before != after:
        raise SystemExit("real staging index changed during isolated Fractal publication")


def verify_worktree_unchanged(
    before: dict[str, str], after: dict[str, str],
) -> None:
    if before != after:
        raise SystemExit("Fractal checkpoint worktree files changed during isolated publication")


def dispatch_publish(publisher, reviewed: dict[str, Any], current: dict[str, Any]) -> None:
    verify_reviewed_plan(reviewed, current)
    publisher.publish(CHECKPOINT)


def _load_publisher():
    sys.path.insert(0, str(ROOT / "scripts"))
    return importlib.import_module("publish_checkpoint")


def _real_index_path() -> Path:
    environment = os.environ.copy()
    environment.pop("GIT_INDEX_FILE", None)
    result = subprocess.run(
        ["git", "rev-parse", "--git-path", "index"],
        cwd=ROOT, env=environment, check=True,
        capture_output=True, text=True,
    )
    path = Path(result.stdout.strip())
    return path if path.is_absolute() else ROOT / path


def _sha256(path: Path) -> str:
    if not path.is_file():
        return "missing"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _index_sha256(path: Path) -> str:
    return _sha256(path)


def _worktree_hashes(paths: list[str]) -> dict[str, str]:
    return {path: _sha256(ROOT / path) for path in paths}


def _merge_pitch_research_state(base_text: str, local_text: str, base_commit: str) -> str:
    """Carry only the Chromatic Pitch checkpoint and its capability cursor."""
    base = json.loads(base_text)
    local = json.loads(local_text)
    name = "Fractal FM9 Mark II Turbo — Chromatic Pitch"

    def exactly_one(rows: Any, label: str) -> dict[str, Any]:
        if not isinstance(rows, list):
            raise SystemExit(f"{label} must be an array")
        matches = [row for row in rows if isinstance(row, dict) and row.get("name") == name]
        if len(matches) != 1:
            raise SystemExit(f"expected one {label} entry named {name!r}; found {len(matches)}")
        return matches[0]

    local_active = dict(exactly_one(
        local.get("active_goal_checkpoints"), "local active_goal_checkpoints"
    ))
    base_active = exactly_one(base.get("active_goal_checkpoints"), "base active_goal_checkpoints")
    local_completed = exactly_one(local.get("completed_checkpoints"), "local completed_checkpoints")
    base_completed = exactly_one(base.get("completed_checkpoints"), "base completed_checkpoints")
    base_current = base.get("current_checkpoint")
    if not isinstance(base_current, dict):
        raise SystemExit("base current_checkpoint is missing")
    if not isinstance(local.get("capability_audit_cursor"), dict):
        raise SystemExit("local capability_audit_cursor is missing")

    local_active["date"] = local.get("updated", "2026-12-06")
    local_active["project_controls"] = (
        "Project-authored Pitch picker ID 112 implements two fixed-shift voices in "
        "Dual and four in Quad/Quad Chromatic Delay, with per-voice Shift ±24 "
        "semitones, Detune ±50 cents, Delay 0–2,000 ms, Level −60…+12 dB, Pan "
        "−100…+100%, and project-limited Dual feedback 0–0.9. The existing project "
        "STFT polyphonic pitch shifter reports 5.333 ms wet latency at 48 kHz and "
        "uses a 2,048-sample analysis window; dry remains immediate. Setup "
        "prepares all four shifters and four maximum 2-second delay rings before "
        "WebAudio reports ready; mode and delay edits reuse the storage. Per-voice "
        "delay follows shifting; Dual cross-feeds the delayed output before the "
        "other shifter; plain Quad has no feedback; Quad Chromatic Delay has local "
        "post-shifter feedback. Parameters, ranges, defaults, and processing are "
        "project choices and do not claim Fractal DSP/settings/sound parity."
    )
    local_active["status"] = (
        "The Dual/Quad/Quad Chromatic Delay project-authored checkpoint is "
        "automated-complete. The full make test passed documentation checks, "
        "fixture/manifest tests, and all 161 CTests, including the custom-scale "
        "pitch wrapper's setup-reserved memory assertion. Release-active native pitch/routing assertions, "
        "local prerecorded guitar-DI browser/WASM Play, Windows MinGW "
        "shared-core/live-host build, and callback benchmarks pass. Native "
        "state is 2,789,096 B in all modes. The latest repeated desktop callback "
        "maximum is 99.70% of the 2.667 ms budget; an earlier run recorded "
        "scheduler-sensitive maxima above budget. Exact FM9 Mark II Turbo applicability, "
        "hardware behavior, human listening, and target-device performance "
        "remain open; other documented Pitch Tracking/Detector/Formant controls "
        "remain separate audit gaps."
    )
    verification = dict(local_active.get("verification", {}))
    verification["native"] = (
        "make test-fractal-chromatic-pitch passed in Release with -UNDEBUG on "
        "the test target. Assertions verify ±12-semitone 220 Hz input tracking "
        "near 440/110 Hz, the STFT impulse window, post-shifter Dual/Quad delay "
        "offsets, Dual cross-feed, plain-Quad feedback absence, Quad-Delay local "
        "repeats, full-range preallocated delay and mode changes, fixed state, finite "
        "output, reset, callback partitioning, and zero process/reset allocations. "
        "The full make test passed documentation, fixture/manifest, and 161/161 CTests."
    )
    verification["browser"] = (
        "make web-test-fractal-chromatic-pitch passed with HeadlessChrome 151, "
        "the existing local Guitar-TECHS stereo DI, and 48 kHz WebAudio. The "
        "categorized Pitch ID 112 test completed three Play captures; effect "
        "memory was 2,771,484 B in all modes after startup preparation. Guitar "
        "difference RMS was 0.0561570, shifted-parameter difference RMS "
        "0.0413853, and Quad-delay difference RMS 0.0411981. The browser/native "
        "chain comparison passed."
    )
    verification["windows"] = (
        "make windows-cross-build passed the MinGW shared-core/live-host/offline-renderer "
        "compile after the STFT correction. Native Windows UI and audio-device "
        "runtime remain untested."
    )
    verification["benchmark"] = (
        "make bench-fractal-chromatic-pitch, AMD Ryzen 9 5950X Linux Release, "
        "48 kHz stereo/128-frame callbacks, 2,666.67 us deadline, 20,000 "
        "callbacks per profile. Latest-repeat p50/p95/p99/p99.9/max percent "
        "of deadline: Dual with 0.9 cross-feedback 12.83/17.58/20.83/25.28/43.60%; "
        "plain Quad 25.89/35.09/41.97/51.05/99.70%; Quad Chromatic Delay with "
        "four 60 ms lines and 0.65 feedback 25.94/34.66/41.70/48.06/68.95%. "
        "The first run had isolated Quad maxima of 119.68% and 194.89%; there "
        "is no separate miss counter. Native state is 2,789,096 B in every mode. "
        "STFT wet latency reports 256 frames/5.333 ms; "
        "the analysis window is 2,048 samples/42.667 ms. This is an isolated "
        "desktop processor measurement, not a target-device guarantee."
    )
    local_active["verification"] = verification

    merged = dict(base)
    merged["updated"] = local["updated"]
    merged["previous_checkpoint_commit"] = base_commit
    merged["capability_audit_cursor"] = local["capability_audit_cursor"]
    merged_active = list(base["active_goal_checkpoints"])
    merged_active[merged_active.index(base_active)] = local_active
    merged["active_goal_checkpoints"] = merged_active

    # Keep the compact completion and previous-checkpoint summaries aligned
    # with the detailed, verified active-goal entry.
    status = local_active.get("status")
    if not isinstance(status, str):
        raise SystemExit("local Chromatic Pitch status is missing")
    merged_completed = list(base["completed_checkpoints"])
    completed_index = merged_completed.index(base_completed)
    merged_completed[completed_index] = dict(base_completed, status=status)
    merged["completed_checkpoints"] = merged_completed
    merged["previous_checkpoint"] = base_current
    merged["current_checkpoint"] = {
        "name": name,
        "date": local["updated"],
        "category": "Pitch",
        "picker_index": 112,
        "display_number": 113,
        "status": status,
    }
    merged["latest_audit"] = local_active

    continuation = dict(base.get("continuation_cursor", {}))
    continuation["next_device"] = "Fractal FM9 Mark II Turbo — Detector Source/Formant Correction"
    continuation["next_feature"] = (
        "Audit whether the documented Chromatic Pitch Tracking, Detector Source, "
        "and Formant Correction/Shift controls have exact-model evidence and a "
        "safe project mapping; retain unknowns when applicability or behavior "
        "cannot be verified."
    )
    continuation["qualification"] = (
        str(continuation.get("qualification", ""))
        + " The project-authored Dual/Quad Chromatic Pitch checkpoint is now "
        "automated-complete with STFT pitch processing; target-device listening, "
        "firmware applicability, and the separate tracking/detector/formant "
        "roles remain unresolved. Preserve the independent general-research, "
        "expression-volume, and footswitch-display queues."
    )
    merged["continuation_cursor"] = continuation
    return json.dumps(merged, ensure_ascii=False, indent=2) + "\n"


def _install_scoped_publisher(publisher) -> None:
    original_stage = publisher.stage_checkpoint_paths
    original_verify = publisher.verify_partial_staging

    def stage(checkpoint: str, paths: list[str]) -> None:
        if checkpoint != CHECKPOINT or "research-state.json" not in paths:
            original_stage(checkpoint, paths)
            return
        isolated_rows = {
            "FLAGSHIP_EFFECT_COMPARISON.md": (
                "- **Fractal FM9-family Chromatic Pitch:",
                "- **Fractal FM9-family Chromatic Pitch:", 1, 1,
            ),
            "IMPLEMENTATION_CHECKLIST.md": (
                "- [x] **Fractal FM9-family Dual/Quad/Quad Chromatic Delay pitch:",
                "- [x] **Fractal FM9-family Dual/Quad/Quad Chromatic Delay pitch:", 1, 1,
            ),
            "src/effects/fractal_custom_shifter.cpp": (
                "        // Allocate a requested delay while applying this control-thread update.",
                "        // Apply requested delays to storage prepared during effect setup.", 1, 1,
            ),
            "tests/test_fractal_custom_shifter.cpp": (
                "    constexpr std::size_t kExpectedTwoSecondRings =",
                "    constexpr std::size_t kExpectedTwoSecondRings =",
                2, 3,
            ),
        }
        excluded = {"research-state.json", *isolated_rows}
        original_stage(checkpoint, [path for path in paths if path not in excluded])
        base_commit = publisher.git("rev-parse", "HEAD").strip()
        for path, (old_prefix, new_prefix, old_count, new_count) in isolated_rows.items():
            base_text = publisher.git("show", f"{base_commit}:{path}")
            local_text = (ROOT / path).read_text(encoding="utf-8")
            merged_text = _replace_unique_lines(
                base_text, local_text, old_prefix, new_prefix, path,
                old_count=old_count, new_count=new_count,
            )
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", newline="", prefix="multifx-fractal-pitch-row-",
            ) as temporary:
                temporary.write(merged_text)
                temporary.flush()
                blob = publisher.git("hash-object", "-w", temporary.name).strip()
            publisher.git(
                "update-index", "--add", "--cacheinfo", f"100644,{blob},{path}"
            )
        base_text = publisher.git("show", f"{base_commit}:research-state.json")
        local_text = (ROOT / "research-state.json").read_text(encoding="utf-8")
        merged_text = _merge_pitch_research_state(base_text, local_text, base_commit)
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="", prefix="multifx-fractal-pitch-state-",
        ) as temporary:
            temporary.write(merged_text)
            temporary.flush()
            blob = publisher.git("hash-object", "-w", temporary.name).strip()
        publisher.git(
            "update-index", "--add", "--cacheinfo", f"100644,{blob},research-state.json"
        )

    def verify(checkpoint: str, staged_paths: set[str]) -> None:
        if checkpoint != CHECKPOINT or "research-state.json" not in staged_paths:
            original_verify(checkpoint, staged_paths)
            return
        isolated_rows = {
            "FLAGSHIP_EFFECT_COMPARISON.md": (
                "- **Fractal FM9-family Chromatic Pitch:",
                "- **Fractal FM9-family Chromatic Pitch:", 1, 1,
            ),
            "IMPLEMENTATION_CHECKLIST.md": (
                "- [x] **Fractal FM9-family Dual/Quad/Quad Chromatic Delay pitch:",
                "- [x] **Fractal FM9-family Dual/Quad/Quad Chromatic Delay pitch:", 1, 1,
            ),
            "src/effects/fractal_custom_shifter.cpp": (
                "        // Allocate a requested delay while applying this control-thread update.",
                "        // Apply requested delays to storage prepared during effect setup.", 1, 1,
            ),
            "tests/test_fractal_custom_shifter.cpp": (
                "    constexpr std::size_t kExpectedTwoSecondRings =",
                "    constexpr std::size_t kExpectedTwoSecondRings =",
                2, 3,
            ),
        }
        original_verify(checkpoint, set(staged_paths) - {"research-state.json", *isolated_rows})
        base_commit = publisher.git("rev-parse", "HEAD").strip()
        for path, (old_prefix, new_prefix, old_count, new_count) in isolated_rows.items():
            base_text = publisher.git("show", f"{base_commit}:{path}")
            local_text = (ROOT / path).read_text(encoding="utf-8")
            expected_row = _replace_unique_lines(
                base_text, local_text, old_prefix, new_prefix, path,
                old_count=old_count, new_count=new_count,
            )
            if publisher.git("show", f":{path}") != expected_row:
                raise SystemExit(f"staged {path} contains changes outside the Fractal Chromatic Pitch row")
        base_commit = publisher.git("rev-parse", "HEAD").strip()
        base_text = publisher.git("show", f"{base_commit}:research-state.json")
        local_text = (ROOT / "research-state.json").read_text(encoding="utf-8")
        expected = _merge_pitch_research_state(base_text, local_text, base_commit)
        staged = publisher.git("show", ":research-state.json")
        if staged != expected:
            raise SystemExit("staged research-state.json does not match the scoped Chromatic Pitch merge")

    publisher.stage_checkpoint_paths = stage
    publisher.verify_partial_staging = verify


def _replacement_operations(publisher, path: str, old_prefix: str, new_prefix: str) -> tuple[str, str]:
    base_lines = publisher.git("show", f"HEAD:{path}").splitlines()
    local_lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
    old_matches = [line for line in base_lines if line.startswith(old_prefix)]
    new_matches = [line for line in local_lines if line.startswith(new_prefix)]
    if len(old_matches) != 1 or len(new_matches) != 1:
        raise SystemExit(
            f"expected unique old/new {path} lines; found {len(old_matches)}/{len(new_matches)}"
        )
    return "-" + old_matches[0], "+" + new_matches[0]


def _replace_unique_lines(
    base_text: str, local_text: str, old_prefix: str, new_prefix: str,
    path: str, *, old_count: int = 1, new_count: int = 1,
) -> str:
    """Replace one base block in place without importing surrounding local moves."""
    base_lines = base_text.splitlines()
    local_lines = local_text.splitlines()
    local_indexes = [index for index, line in enumerate(local_lines) if line.startswith(new_prefix)]
    base_indexes = [index for index, line in enumerate(base_lines) if line.startswith(old_prefix)]
    if len(base_indexes) != 1 or len(local_indexes) != 1:
        raise SystemExit(
            f"expected unique base/local {path} block for {old_prefix!r}/{new_prefix!r}; "
            f"found {len(base_indexes)}/{len(local_indexes)}"
        )
    base_start = base_indexes[0]
    local_start = local_indexes[0]
    if base_start + old_count > len(base_lines) or local_start + new_count > len(local_lines):
        raise SystemExit(f"selected {path} block extends beyond the file")
    base_lines[base_start:base_start + old_count] = local_lines[local_start:local_start + new_count]
    return "\n".join(base_lines) + "\n"


def _plan_path(record: dict[str, Any]) -> Path:
    return PLAN_ROOT / (
        f"multifx-isolated-{CHECKPOINT}-{record['base_commit'][:12]}-"
        f"{record['patch_sha256'][:16]}.json"
    )


def _read_reviewed_plan(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise SystemExit(f"no reviewed Fractal checkpoint plan exists: {path}")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise SystemExit(f"invalid saved Fractal checkpoint plan: {error}") from error
    if not isinstance(value, dict):
        raise SystemExit("invalid saved Fractal checkpoint plan: expected an object")
    return value


def _run(mode: str) -> None:
    if mode not in ("plan", "publish"):
        raise SystemExit("usage: publish_fractal_chromatic_pitch_checkpoint.py plan|publish")
    if os.environ.get("GIT_INDEX_FILE"):
        raise SystemExit("refusing nested temporary-index operation")

    publisher = _load_publisher()
    _, message = publisher.CHECKPOINTS[CHECKPOINT]
    publisher.CHECKPOINTS[CHECKPOINT] = (FEATURE_PATHS, message)
    # The original feature's selectors predate the current routing correction.
    # Narrow these selectors to the updated checklist entry and latency section.
    line_selectors = dict(publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[CHECKPOINT])
    line_selectors.pop("web/app.js", None)
    line_selectors["IMPLEMENTATION_CHECKLIST.md"] = _replacement_operations(
        publisher,
        "IMPLEMENTATION_CHECKLIST.md",
        "- [x] **Fractal FM9-family Dual/Quad/Quad Chromatic Delay pitch:",
        "- [x] **Fractal FM9-family Dual/Quad/Quad Chromatic Delay pitch:",
    )
    line_selectors["CMakeLists.txt"] = (
        "+    # Keep assert-based regression checks active in Release test builds.",
        "+    target_compile_options(tabletfx_fractal_chromatic_pitch_tests PRIVATE",
        "+        $<$<CXX_COMPILER_ID:GNU,Clang,AppleClang>:-UNDEBUG>",
        "+        $<$<CXX_COMPILER_ID:MSVC>:/UNDEBUG>)",
    )
    line_selectors["LATENCY_AND_QUALITY.md"] = (
        {"span": {
            "start_prefix": "+## Fractal Chromatic Pitch STFT correction (2026-12-06)",
            "end": "+whole-chain cost.",
            "end_after_start": True,
        }},
    )
    line_selectors["RESEARCH.md"] = _replacement_operations(
        publisher,
        "RESEARCH.md",
        "The project-authored Fractal Chromatic Pitch processor",
        "The project-authored Fractal Chromatic Pitch processor",
    )
    publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[CHECKPOINT] = line_selectors
    hunk_selectors = dict(publisher.PARTIAL_CHECKPOINT_HUNKS[CHECKPOINT])
    hunk_selectors["web/app.js"] = (
        "chromaticMemoryPrepared",
        "effectMemory[effectIndex] > 2_500_000 && effectMemory[effectIndex] < 3_000_000",
    )
    hunk_selectors["LATENCY_AND_QUALITY.md"] = (
        "Fractal Chromatic Pitch STFT correction",
    )
    publisher.PARTIAL_CHECKPOINT_HUNKS[CHECKPOINT] = hunk_selectors
    _install_scoped_publisher(publisher)
    paths = sorted(FEATURE_PATHS)
    real_index = _real_index_path()
    real_index_before = _index_sha256(real_index)
    worktree_before = _worktree_hashes(paths)

    with tempfile.TemporaryDirectory(prefix="multifx-fractal-pitch-index-") as directory:
        index_path = Path(directory) / "index"
        os.environ["GIT_INDEX_FILE"] = str(index_path)
        try:
            publisher.git("read-tree", "HEAD")
            selected, deferred, branch, remote = publisher.inspect(CHECKPOINT)
            if branch != "main":
                raise SystemExit(f"refusing non-primary branch: {branch}")
            if sorted(selected) != paths:
                raise SystemExit(
                    "changed paths differ from the Fractal allowlist: "
                    f"expected={paths}, selected={sorted(selected)}"
                )

            tracked = set(publisher.git("ls-files").splitlines())
            for path in paths:
                if path not in tracked:
                    publisher.git("add", "--intent-to-add", "--", path)
            publisher.stage_checkpoint_paths(CHECKPOINT, paths)
            staged_paths = set(publisher.git("diff", "--cached", "--name-only").splitlines())
            if staged_paths != set(paths):
                raise SystemExit(
                    "isolated Fractal paths differ from the allowlist: "
                    f"expected={paths}, actual={sorted(staged_paths)}"
                )
            publisher.verify_partial_staging(CHECKPOINT, staged_paths)
            publisher.git("diff", "--cached", "--check")
            patch = publisher.git("diff", "--cached", "--binary")
            base_commit = publisher.git("rev-parse", "HEAD").strip()
            patch_digest = hashlib.sha256(patch.encode("utf-8")).hexdigest()
            current = build_review_record(
                base_commit=base_commit, branch=branch, remote=remote,
                paths=paths, patch_sha256=patch_digest,
            )
            verify_real_index_unchanged(real_index_before, _index_sha256(real_index))
            verify_worktree_unchanged(worktree_before, _worktree_hashes(paths))

            plan_path = _plan_path(current)
            if mode == "plan":
                serialized = json.dumps(current, indent=2, sort_keys=True) + "\n"
                if plan_path.exists() and plan_path.read_text(encoding="utf-8") != serialized:
                    raise SystemExit("refusing to overwrite a different saved Fractal plan")
                if not plan_path.exists():
                    plan_path.write_text(serialized, encoding="utf-8")
                print(f"Repository: {remote}")
                print(f"Branch: {branch}")
                print(f"Base commit: {base_commit}")
                print(f"Patch SHA-256: {patch_digest}")
                print("Exact selected paths:")
                for path in paths:
                    print(f"  {path}")
                print("Isolated staged summary:")
                print(publisher.git("diff", "--cached", "--stat").rstrip())
                print("Isolated staged patch:")
                print(publisher.git("diff", "--cached", "--"), end="")
                if deferred:
                    print(f"Preserved outside-checkpoint paths: {len(deferred)} (not staged)")
                print("Review plan saved at:", plan_path)
            else:
                reviewed = _read_reviewed_plan(plan_path)
                verify_reviewed_plan(reviewed, current)
                verify_real_index_unchanged(real_index_before, _index_sha256(real_index))
                verify_worktree_unchanged(worktree_before, _worktree_hashes(paths))
                dispatch_publish(publisher, reviewed, current)
                verify_real_index_unchanged(real_index_before, _index_sha256(real_index))
                verify_worktree_unchanged(worktree_before, _worktree_hashes(paths))
        finally:
            os.environ.pop("GIT_INDEX_FILE", None)


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("usage: publish_fractal_chromatic_pitch_checkpoint.py plan|publish")
    _run(sys.argv[1])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
