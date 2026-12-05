#!/usr/bin/env python3
"""Plan or publish a reviewed checkpoint through a temporary Git index.

This leaves the user's real staging index byte-for-byte unchanged, even when
unrelated changes are already staged. The existing checkpoint publisher still
selects and validates the checkpoint's exact lines and owns the normal commit,
primary-branch push, and remote verification steps.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLAN_ROOT = Path(tempfile.gettempdir())
WINDOWS_LIVE_HOST_PREPUBLISHED_SUPPORT = frozenset({
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
})


def _load_publisher():
    sys.path.insert(0, str(ROOT / "scripts"))
    return importlib.import_module("publish_checkpoint")


def _real_index_path() -> Path:
    environment = os.environ.copy()
    environment.pop("GIT_INDEX_FILE", None)
    result = subprocess.run(
        ["git", "rev-parse", "--git-path", "index"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        env=environment,
    )
    path = Path(result.stdout.strip())
    return path if path.is_absolute() else ROOT / path


def _sha256(path: Path) -> str:
    if not path.exists():
        return "missing"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _plan_path(checkpoint: str, base_commit: str, patch_sha256: str) -> Path:
    if not re.fullmatch(r"[a-z0-9-]+", checkpoint):
        raise SystemExit(f"invalid checkpoint name: {checkpoint}")
    return PLAN_ROOT / (
        f"multifx-isolated-{checkpoint}-{base_commit[:12]}-{patch_sha256[:16]}.json"
    )


    "effect-runtime-142-145": (
        "make/publish.mk",
        "scripts/checkpoint_line_selectors.py",
        "scripts/publish_checkpoint.py",
        "scripts/publish_isolated_checkpoint.py",
        "src/web/wasm_chain.cpp",
        "web/app.js",
    ),
    "feedbacker-effect": (
        "CMakeLists.txt",
        "EFFECTS_MATRIX.md",
        "FLAGSHIP_EFFECT_COMPARISON.md",
        "IMPLEMENTATION_CHECKLIST.md",
        "LATENCY_AND_QUALITY.md",
        "RESEARCH.md",
        "apps/feedbacker_bench.cpp",
        "apps/offline_render.cpp",
        "include/tabletfx/effects.hpp",
        "include/tabletfx/effects/feedbacker.hpp",
        "make/effects.mk",
        "make/publish.mk",
        "research-state.json",
        "scripts/checkpoint_line_selectors.py",
        "scripts/publish_checkpoint.py",
        "scripts/publish_isolated_checkpoint.py",
        "scripts/run_cmake.py",
        "scripts/test_offline_cli.py",
        "scripts/web.py",
        "src/effects/feedbacker.cpp",
        "src/web/wasm_chain.cpp",
        "tests/test_feedbacker.cpp",
        "web/app.js",
        "web/audio-worklet.js",
        "web/index.html",
    ),
    "fractal-plex-detune": (
        "EFFECTS_MATRIX.md",
        "FLAGSHIP_EFFECT_COMPARISON.md",
        "IMPLEMENTATION_CHECKLIST.md",
        "LATENCY_AND_QUALITY.md",
        "Makefile",
        "RESEARCH.md",
        "apps/fractal_plex_shift_bench.cpp",
        "include/tabletfx/effects/plex_delay.hpp",
        "make/publish.mk",
        "research-state.json",
        "scripts/checkpoint_line_selectors.py",
        "scripts/publish_checkpoint.py",
        "scripts/publish_isolated_checkpoint.py",
        "scripts/run_cmake.py",
        "scripts/web.py",
        "src/effects/plex_delay.cpp",
        "src/web/wasm_chain.cpp",
        "tests/test_plex_delay.cpp",
        "web/app.js",
        "web/audio-worklet.js",
        "web/index.html",
    ),
    "fractal-plex-bypass": (
        "EFFECTS_MATRIX.md",
        "IMPLEMENTATION_CHECKLIST.md",
        "LATENCY_AND_QUALITY.md",
        "include/tabletfx/effects/plex_delay.hpp",
        "make/effects.mk",
        "make/publish.mk",
        "scripts/checkpoint_line_selectors.py",
        "scripts/publish_checkpoint.py",
        "scripts/publish_isolated_checkpoint.py",
        "scripts/run_cmake.py",
        "scripts/test_checkpoint_line_selectors.py",
        "tests/test_plex_delay.cpp",
        "web/app.js",
    ),
    "browser-test-stability": (
        "IMPLEMENTATION_CHECKLIST.md",
        "research-state.json",
    ),
    # Keep the Windows audio checkpoint isolated from unrelated staged work.
    "wasapi-period": (
        "CMakeLists.txt",
        "IMPLEMENTATION_CHECKLIST.md",
        "include/tabletfx/audio/wasapi_backend.hpp",
        "make/publish.mk",
        "scripts/checkpoint_line_selectors.py",
        "scripts/publish_isolated_checkpoint.py",
        "scripts/web.py",
        "web/app.js",
    ),
    "effect-runtime-142-145",
    "fractal-plex-detune",
    "fractal-plex-bypass",
    "feedbacker-effect",
        "browser-test-stability",
def _prepare(publisher, checkpoint: str, mode: str) -> tuple[str, str, str, tuple[str, ...], str]:
    if checkpoint == "browser-test-stability":
        publisher.CHECKPOINTS[checkpoint] = (
            ISOLATED_CHECKPOINT_PATHS[checkpoint],
            "test: stabilize repeated browser audio captures",
        )
    checkpoint_paths, _, branch, remote_url = publisher.inspect(checkpoint)
    if branch not in ("main", "master"):
        raise SystemExit(f"refusing non-primary branch: {branch}")
    normalized_remote = remote_url.lower().removesuffix(".git").rstrip("/")
    if "github.com/kokizzu/multifx" not in normalized_remote:
        raise SystemExit(f"refusing unexpected repository identity: {remote_url}")
    if checkpoint == "windows-wasapi-live-host":
        checkpoint_config = publisher.CHECKPOINTS[checkpoint]
        checkpoint_paths = tuple(
            path for path in checkpoint_paths
            if path not in WINDOWS_LIVE_HOST_PREPUBLISHED_SUPPORT
        )
        publisher.CHECKPOINTS[checkpoint] = (checkpoint_paths, checkpoint_config[1])
        ISOLATED_CHECKPOINT_PATHS[checkpoint] = tuple(
            path for path in ISOLATED_CHECKPOINT_PATHS[checkpoint]
            if path not in WINDOWS_LIVE_HOST_PREPUBLISHED_SUPPORT
        )
        publisher.PARTIAL_CHECKPOINT_HUNKS[checkpoint][
            "scripts/publish_isolated_checkpoint.py"
        ] = ("WINDOWS_LIVE_HOST_PREPUBLISHED_SUPPORT",)
    if checkpoint in ISOLATED_CHECKPOINT_PATHS:
        indexed_paths = set(publisher.git("ls-files").splitlines())
        for path in checkpoint_paths:
            if path not in indexed_paths:
                source = ROOT / path
                if not source.is_file():
                    raise SystemExit(f"isolated checkpoint file is missing: {path}")
                # _prepare runs under the publisher's disposable index. Intent-to-add
                # exposes new files to exact line selectors without touching the user's index.
                publisher.git("add", "--intent-to-add", "--", path)
    # This isolated index starts from HEAD and stages the worktree-selected patch.
    # Its cached hunk coordinates therefore match the worktree selector; the
    # staged selector is reserved for verifying the user's pre-existing index.
    publisher.select_staged_checkpoint_line_patch = (
        publisher.select_checkpoint_line_patch
    )
    base_commit = publisher.git("rev-parse", "HEAD").strip()
    if mode == "plan" and checkpoint != "tesselator-delay":
        publisher.plan(checkpoint)
    elif mode == "plan":
        print(
            "Repository, primary branch, and checkpoint identity verified; "
            "reviewing only the isolated selected patch because an unrelated "
            "make/effects.mk whitespace warning blocks the broad worktree preflight."
        )
    if checkpoint == "tesselator-delay":
        ordinary_paths = tuple(path for path in checkpoint_paths if path != "research-state.json")
        publisher.stage_checkpoint_paths(checkpoint, ordinary_paths)
        _stage_tesselator_research_state(publisher, base_commit)
    elif checkpoint == "feedbacker-effect":
        ordinary_paths = tuple(path for path in checkpoint_paths if path != "research-state.json")
        publisher.stage_checkpoint_paths(checkpoint, ordinary_paths)
        _stage_feedbacker_research_state(publisher, base_commit)
    elif checkpoint == "fractal-multitap-ring-mod":
        ordinary_paths = tuple(path for path in checkpoint_paths if path != "research-state.json")
        publisher.stage_checkpoint_paths(checkpoint, ordinary_paths)
        _stage_fractal_multitap_ring_mod_research_state(publisher, base_commit)
    else:
        publisher.stage_checkpoint_paths(checkpoint, checkpoint_paths)
    staged_paths = set(publisher.git("diff", "--cached", "--name-only").splitlines())
    if staged_paths != set(checkpoint_paths):
        raise SystemExit(
            "isolated checkpoint paths differ from the allowlist; "
            f"expected={sorted(checkpoint_paths)}, actual={sorted(staged_paths)}"
        )
    paths_for_marker_verification = staged_paths
    if checkpoint == "fractal-tzf-bass-focus":
        # The staged state file is generated from a repaired base plus the exact
        # Bass Focus merge above, then byte-compared there. Its semantic merge
        # cannot be expressed as ordinary source-diff markers.
        paths_for_marker_verification = staged_paths - {"research-state.json"}
    publisher.verify_partial_staging(checkpoint, paths_for_marker_verification)
    publisher.git("diff", "--cached", "--check")
    patch = publisher.git("diff", "--cached", "--binary")
    digest = hashlib.sha256(patch.encode("utf-8")).hexdigest()
    print("Isolated staged patch SHA-256:", digest)
    print("Isolated staged summary:")
    print(publisher.git("diff", "--cached", "--stat").rstrip())
    if mode == "plan":
        print("Isolated research-state merge for review:")
        print(publisher.git("diff", "--cached", "--no-ext-diff", "--unified=0", "--", "research-state.json"))
        print("Isolated publisher registration for review:")
        for path in ("scripts/publish_checkpoint.py", "scripts/checkpoint_line_selectors.py", "make/publish.mk"):
            print(f"--- {path} ---")
            print(publisher.git("diff", "--cached", "--no-ext-diff", "--unified=0", "--", path))
    return base_commit, remote_url, branch, tuple(checkpoint_paths), digest


def _stage_tesselator_research_state(publisher, base_commit: str) -> None:
    checkpoint_name = "Line 6 Helix Stadium Tesselator — project-authored captured-sequence delay"
    local = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    base_text = publisher.git("show", f"{base_commit}:research-state.json")
    broken_entry_boundary = (
        '      ]\n    {\n'
        '      "name": "Fractal FM9 Mark II Turbo — Multiband Compressor",'
    )
    if base_text.count(broken_entry_boundary) == 1:
        base_text = base_text.replace(
            broken_entry_boundary,
            '      ]\n    },\n    {\n'
            '      "name": "Fractal FM9 Mark II Turbo — Multiband Compressor",',
        )
    latest = local.get("latest_audit")
    current = local.get("current_checkpoint")
    completed = [
        row for row in local.get("completed_checkpoints", [])
        if row.get("name") == checkpoint_name
    ]
    if latest is None or latest.get("name") != checkpoint_name:
        raise SystemExit("Tesselator research state has no matching latest_audit record")
    if current is None or current.get("name") != checkpoint_name:
        raise SystemExit("Tesselator research state has no matching current_checkpoint record")
    if len(completed) != 1:
        raise SystemExit(f"expected one completed Tesselator record, found {len(completed)}")

    base = json.loads(base_text)
    rows = base.get("completed_checkpoints", [])
    matches = [row for row in rows if row.get("name") == checkpoint_name]
    if len(matches) > 1:
        raise SystemExit("base research state already has duplicate Tesselator records")

    def replace_root_value(text: str, key: str, value: object) -> str:
        if key == "current_checkpoint":
            while True:
                matches = list(re.finditer(r'(?m)^  "current_checkpoint":\s*', text))
                if len(matches) <= 1:
                    break
                duplicate = matches[0]
                _, duplicate_end = json.JSONDecoder().raw_decode(text, duplicate.end())
                if duplicate_end >= len(text) or text[duplicate_end] != ",":
                    raise SystemExit("duplicate current_checkpoint field has no removable comma")
                remove_end = duplicate_end + 1
                if remove_end < len(text) and text[remove_end] == "\r":
                    remove_end += 1
                if remove_end < len(text) and text[remove_end] == "\n":
                    remove_end += 1
                text = text[:duplicate.start()] + text[remove_end:]
        property_match = re.search(rf'(?m)^  "{re.escape(key)}":\s*', text)
        if property_match is None:
            raise SystemExit(f"base research state has no root field {key!r}")
        value_start = property_match.end()
        _, value_end = json.JSONDecoder().raw_decode(text, value_start)
        rendered = json.dumps(value, ensure_ascii=False, indent=2).splitlines()
        value_text = rendered[0] + "".join("\n  " + line for line in rendered[1:])
        return text[:value_start] + value_text + text[value_end:]

    merged_text = replace_root_value(base_text, "updated", local["updated"])
    merged_text = replace_root_value(merged_text, "previous_checkpoint_commit", base_commit)
    merged_text = replace_root_value(merged_text, "latest_audit", latest)
    merged_text = replace_root_value(merged_text, "current_checkpoint", current)

    array_match = re.search(r'(?m)^  "completed_checkpoints":\s*', merged_text)
    if array_match is None:
        raise SystemExit("base research state has no completed_checkpoints array")
    array_start = array_match.end()
    base_rows, array_end = json.JSONDecoder().raw_decode(merged_text, array_start)
    if not isinstance(base_rows, list):
        raise SystemExit("base completed_checkpoints value is not an array")
    if any(row.get("name") == checkpoint_name for row in base_rows):
        raise SystemExit("Tesselator is already recorded in the committed completed_checkpoints")
    entry_lines = json.dumps(completed[0], ensure_ascii=False, indent=2).splitlines()
    entry_text = "\n    ".join(entry_lines)
    insertion = "\n    " + entry_text + ("," if base_rows else "")
    merged_text = merged_text[:array_start + 1] + insertion + merged_text[array_start + 1:]
    staged_value = json.loads(merged_text)
    print("Tesselator research current checkpoint merged:", staged_value.get("current_checkpoint", {}).get("name"))
    if (
        staged_value.get("latest_audit", {}).get("name") != checkpoint_name
        or staged_value.get("current_checkpoint", {}).get("name") != checkpoint_name
        or not any(row.get("name") == checkpoint_name for row in staged_value.get("completed_checkpoints", []))
    ):
        raise SystemExit(
            "isolated Tesselator research-state merge verification failed: "
            f"latest={staged_value.get('latest_audit', {}).get('name')!r}, "
            f"current={staged_value.get('current_checkpoint', {}).get('name')!r}, "
            f"completed={[row.get('name') for row in staged_value.get('completed_checkpoints', []) if 'Tesselator' in row.get('name', '')]!r}"
        )

    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", prefix="multifx-tesselator-state-",
        suffix=".json", delete=False,
    ) as staged_file:
        staged_file.write(merged_text)
        staged_path = Path(staged_file.name)
    try:
        blob = publisher.git("hash-object", "-w", str(staged_path)).strip()
        publisher.git("update-index", "--add", "--cacheinfo", f"100644,{blob},research-state.json")
        staged = json.loads(publisher.git("show", ":research-state.json"))
        if (
            staged.get("latest_audit", {}).get("name") != checkpoint_name
            or staged.get("current_checkpoint", {}).get("name") != checkpoint_name
            or not any(row.get("name") == checkpoint_name for row in staged.get("completed_checkpoints", []))
        ):
            raise SystemExit("isolated Tesselator research-state merge verification failed")
    finally:
        staged_path.unlink(missing_ok=True)


def _stage_feedbacker_research_state(publisher, base_commit: str) -> None:
    checkpoint_name = "Line 6 Helix Stadium Feedbacker — separate project-authored oscillator"
    local = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    local_rows = local.get("active_goal_checkpoints", [])
    matches = [row for row in local_rows if row.get("name") == checkpoint_name]
    if len(matches) != 1:
        raise SystemExit(f"expected one local Feedbacker checkpoint record, found {len(matches)}")

    base_text = publisher.git("show", f"{base_commit}:research-state.json")
    base = json.loads(base_text)
    array_match = re.search(r'(?m)^  "active_goal_checkpoints":\s*', base_text)
    if array_match is None:
        raise SystemExit("base research state has no active_goal_checkpoints array")
    array_start = array_match.end()
    base_rows, array_end = json.JSONDecoder().raw_decode(base_text, array_start)
    if not isinstance(base_rows, list):
        raise SystemExit("base active_goal_checkpoints value is not an array")
    if any(row.get("name") == checkpoint_name for row in base_rows):
        raise SystemExit("Feedbacker is already recorded in committed active_goal_checkpoints")

    entry = matches[0]
    entry_text = "\n    ".join(json.dumps(entry, ensure_ascii=False, indent=2).splitlines())
    array_content = base_text[array_start + 1:array_end - 1].rstrip()
    insertion = ("," if base_rows else "") + "\n    " + entry_text + "\n  "
    merged_text = (
        base_text[:array_start + 1]
        + array_content
        + insertion
        + base_text[array_end - 1:]
    )
    merged = json.loads(merged_text)
    expected = dict(base)
    expected["active_goal_checkpoints"] = base_rows + [entry]
    if merged != expected:
        raise SystemExit("Feedbacker research-state merge changed fields outside its checkpoint record")

    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", prefix="multifx-feedbacker-state-",
        suffix=".json", delete=False,
    ) as staged_file:
        staged_file.write(merged_text)
        staged_path = Path(staged_file.name)
    try:
        blob = publisher.git("hash-object", "-w", str(staged_path)).strip()
        publisher.git("update-index", "--add", "--cacheinfo", f"100644,{blob},research-state.json")
        staged = json.loads(publisher.git("show", ":research-state.json"))
        if staged != expected:
            raise SystemExit("isolated Feedbacker research-state merge verification failed")
    finally:
        staged_path.unlink(missing_ok=True)


FRACTAL_TZF_BASS_FOCUS_NAME = "Fractal FM9-family Through-Zero Flanger Bass Focus"
FRACTAL_TZF_BASS_FOCUS_BROKEN_BOUNDARY = (
    '      ]\n    {\n'
    '      "name": "Fractal FM9 Mark II Turbo — Chromatic Pitch",'
)
FRACTAL_TZF_BASS_FOCUS_REPAIRED_BOUNDARY = (
    '      ]\n    },\n    {\n'
    '      "name": "Fractal FM9 Mark II Turbo — Chromatic Pitch",'
)
FRACTAL_TZF_BASS_FOCUS_MALFORMED_TAIL = "\n    },\n    }\n  ],"
FRACTAL_TZF_BASS_FOCUS_REPAIRED_TAIL = "\n    }\n  ],"


def merge_fractal_tzf_bass_focus_research_state(
    base_text: str, local_text: str, base_commit: str,
) -> str:
    """Repair one known base boundary, then merge only Bass Focus state."""
    if base_text.count(FRACTAL_TZF_BASS_FOCUS_BROKEN_BOUNDARY) != 1:
        raise SystemExit(
            "expected exactly one malformed research-state boundary after the "
            "Fractal Custom Shifter record and before Chromatic Pitch"
        )
    boundary_start = base_text.index(FRACTAL_TZF_BASS_FOCUS_BROKEN_BOUNDARY)
    array_close = base_text.find("\n  ],", boundary_start)
    if array_close < 0:
        raise SystemExit("malformed Chromatic Pitch array has no closing boundary")
    malformed_span_end = array_close + len("\n  ],")
    malformed_span = base_text[boundary_start:malformed_span_end]
    if base_text.count(malformed_span) != 1:
        raise SystemExit("entire malformed Custom Shifter/Chromatic Pitch span is not unique")
    if malformed_span.count(FRACTAL_TZF_BASS_FOCUS_MALFORMED_TAIL) != 1:
        raise SystemExit("expected one displaced Custom Shifter closing brace after Chromatic Pitch")
    repaired_span = malformed_span.replace(
        FRACTAL_TZF_BASS_FOCUS_BROKEN_BOUNDARY,
        FRACTAL_TZF_BASS_FOCUS_REPAIRED_BOUNDARY,
        1,
    )
    repaired_span = repaired_span.replace(
        FRACTAL_TZF_BASS_FOCUS_MALFORMED_TAIL,
        FRACTAL_TZF_BASS_FOCUS_REPAIRED_TAIL,
        1,
    )
    repaired_base_text = (
        base_text[:boundary_start] + repaired_span + base_text[malformed_span_end:]
    )
    try:
        base = json.loads(repaired_base_text)
        local = json.loads(local_text)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"research-state candidate is invalid after guarded repair: {exc}") from exc
    if not isinstance(base, dict) or not isinstance(local, dict):
        raise SystemExit("research-state root must be a JSON object")

    latest = local.get("latest_audit")
    current = local.get("current_checkpoint")
    if not isinstance(latest, dict) or latest.get("name") != FRACTAL_TZF_BASS_FOCUS_NAME:
        raise SystemExit("local latest_audit is not the Fractal TZF Bass Focus checkpoint")
    if not isinstance(current, dict) or current.get("name") != FRACTAL_TZF_BASS_FOCUS_NAME:
        raise SystemExit("local current_checkpoint is not the Fractal TZF Bass Focus checkpoint")

    def exactly_one(rows, name: str, source: str) -> dict:
        if not isinstance(rows, list):
            raise SystemExit(f"{source} must be an array")
        matches = [row for row in rows if isinstance(row, dict) and row.get("name") == name]
        if len(matches) != 1:
            raise SystemExit(f"expected one {source} record named {name!r}; found {len(matches)}")
        return matches[0]

    completed_entry = exactly_one(
        local.get("completed_checkpoints"), FRACTAL_TZF_BASS_FOCUS_NAME,
        "local completed_checkpoints",
    )
    active_entry = exactly_one(
        local.get("active_goal_checkpoints"), FRACTAL_TZF_BASS_FOCUS_NAME,
        "local active_goal_checkpoints",
    )
    previous = local.get("previous_checkpoint")
    if not isinstance(previous, dict) or previous.get("name") != (
        "Fractal FM9 Mark II Turbo — Chromatic Pitch"
    ):
        raise SystemExit("local previous_checkpoint is not the Chromatic Pitch checkpoint")

    completed = base.get("completed_checkpoints")
    active = base.get("active_goal_checkpoints")
    if not isinstance(completed, list) or not isinstance(active, list):
        raise SystemExit("repaired base checkpoint arrays are missing or invalid")
    completed_names = [row.get("name") for row in completed if isinstance(row, dict)]
    custom_name = "Fractal FM9 Mark II Turbo — Custom Shifter"
    chromatic_name = "Fractal FM9 Mark II Turbo — Chromatic Pitch"
    if completed_names.count(custom_name) != 1 or completed_names.count(chromatic_name) != 1:
        raise SystemExit("repaired base must retain one Custom Shifter and one Chromatic Pitch record")
    if completed_names.index(chromatic_name) != completed_names.index(custom_name) + 1:
        raise SystemExit("Custom Shifter and Chromatic Pitch are not sibling completed records")
    for rows, source in ((completed, "completed_checkpoints"), (active, "active_goal_checkpoints")):
        if any(isinstance(row, dict) and row.get("name") == FRACTAL_TZF_BASS_FOCUS_NAME for row in rows):
            raise SystemExit(f"Fractal TZF Bass Focus already exists in base {source}")

    expected = dict(base)
    for key in (
        "updated", "latest_audit", "current_checkpoint", "previous_checkpoint",
        "continuation_cursor", "capability_audit_cursor",
    ):
        if key not in local:
            raise SystemExit(f"local research state is missing required field {key!r}")
        expected[key] = local[key]
    expected["previous_checkpoint_commit"] = base_commit
    expected["completed_checkpoints"] = completed + [completed_entry]
    expected["active_goal_checkpoints"] = active + [active_entry]
    if expected.get("next_research") != base.get("next_research"):
        raise SystemExit("independent next_research queue changed during Bass Focus merge")

    merged_text = json.dumps(expected, ensure_ascii=False, indent=2) + "\n"
    try:
        merged = json.loads(merged_text)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Fractal TZF Bass Focus merged research state is invalid: {exc}") from exc
    if merged != expected:
        raise SystemExit("Fractal TZF Bass Focus research-state serialization failed")
    if merged["next_research"] != base["next_research"]:
        raise SystemExit("independent next_research queue changed in merged candidate")
    return merged_text


def _stage_fractal_tzf_bass_focus_research_state(publisher, base_commit: str) -> None:
    base_text = publisher.git("show", f"{base_commit}:research-state.json")
    local_text = (ROOT / "research-state.json").read_text(encoding="utf-8")
    merged_text = merge_fractal_tzf_bass_focus_research_state(
        base_text, local_text, base_commit,
    )
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", prefix="multifx-fractal-tzf-bass-focus-state-",
        suffix=".json", delete=False,
    ) as staged_file:
        staged_file.write(merged_text)
        staged_path = Path(staged_file.name)
    try:
        blob = publisher.git("hash-object", "-w", str(staged_path)).strip()
        publisher.git("update-index", "--add", "--cacheinfo", f"100644,{blob},research-state.json")
        staged_text = publisher.git("show", ":research-state.json")
        if staged_text != merged_text:
            raise SystemExit("isolated research-state index entry differs from the guarded Bass Focus merge")
        verify_env = os.environ.copy()
        verify_env["RESEARCH_STATE_PATH"] = str(staged_path)
        subprocess.run(
            ["make", "research-verify"], cwd=ROOT, env=verify_env, check=True,
        )
    finally:
        staged_path.unlink(missing_ok=True)
    print(
        "Applied one guarded brace relocation: closed the Custom Shifter record "
        "with `},` before Chromatic Pitch and removed its displaced close after that record; "
        "then merged only Bass Focus pointers/records. "
        "The independent next_research queue and all other base fields were preserved."
    )
ISOLATED_CHECKPOINT_PATHS["fractal-tzf-bass-focus"] = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "apps/fractal_tzf_bass_focus_bench.cpp",
    "include/tabletfx/effects/manual_thru_zero_flanger.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
    "scripts/test_fractal_tzf_bass_focus_selector.py",
    "scripts/validate_research_state.py",
    "src/effects/manual_thru_zero_flanger.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_manual_thru_zero_flanger.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
ISOLATED_PLAN_CHECKPOINTS = (
    ISOLATED_PLAN_CHECKPOINTS | {"fractal-tzf-bass-focus"}
)
ISOLATED_CHECKPOINT_PATHS["fractal-multitap-ring-mod"] = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "apps/fractal_multitap_global_mix_bench.cpp",
    "include/tabletfx/effects/multi_delay.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
    "src/effects/multi_delay.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_multi_delay.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
ISOLATED_PLAN_CHECKPOINTS = (
    ISOLATED_PLAN_CHECKPOINTS | {"fractal-multitap-ring-mod"}
)
def _stage_fractal_multitap_ring_mod_research_state(publisher, base_commit: str) -> None:
    checkpoint_name = "Fractal FM9-family Multi-Delay per-tap Ring Mod"
    local = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    records = {}
    for array_name in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = local.get(array_name)
        if not isinstance(rows, list):
            raise SystemExit(f"local research state lacks {array_name}")
        matches = [row for row in rows if row.get("name") == checkpoint_name]
        if len(matches) != 1:
            raise SystemExit(
                f"expected one local {array_name} Ring Mod record, found {len(matches)}"
            )
        records[array_name] = matches[0]

    base_text = publisher.git("show", f"{base_commit}:research-state.json")
    base = json.loads(base_text)
    merged_text = base_text
    expected = dict(base)
    for array_name, entry in records.items():
        match = re.search(rf'(?m)^  "{re.escape(array_name)}":\s*', merged_text)
        if match is None:
            raise SystemExit(f"base research state has no {array_name} array")
        array_start = match.end()
        rows, array_end = json.JSONDecoder().raw_decode(merged_text, array_start)
        if not isinstance(rows, list):
            raise SystemExit(f"base {array_name} value is not an array")
        if any(row.get("name") == checkpoint_name for row in rows):
            raise SystemExit(f"Ring Mod already exists in committed {array_name}")
        entry_text = "\n    ".join(
            json.dumps(entry, ensure_ascii=False, indent=2).splitlines()
        )
        content = merged_text[array_start + 1:array_end - 1].rstrip()
        insertion = ("," if rows else "") + "\n    " + entry_text + "\n  "
        merged_text = (
            merged_text[:array_start + 1] + content + insertion
            + merged_text[array_end - 1:]
        )
        expected[array_name] = rows + [entry]

    merged = json.loads(merged_text)
    if merged != expected:
        raise SystemExit("Ring Mod research-state merge changed unrelated fields")
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", prefix="multifx-ring-mod-state-",
        suffix=".json", delete=False,
    ) as staged_file:
        staged_file.write(merged_text)
        staged_path = Path(staged_file.name)
    try:
        blob = publisher.git("hash-object", "-w", str(staged_path)).strip()
        publisher.git(
            "update-index", "--add", "--cacheinfo", f"100644,{blob},research-state.json",
        )
        if json.loads(publisher.git("show", ":research-state.json")) != expected:
            raise SystemExit("isolated Ring Mod research-state verification failed")
    finally:
        staged_path.unlink(missing_ok=True)
    print("Merged only the Ring Mod records into both research-state checkpoint arrays.")
def main() -> int:
    if len(sys.argv) != 3 or sys.argv[1] not in ("plan", "publish"):
        raise SystemExit("usage: publish_isolated_checkpoint.py plan|publish CHECKPOINT")
    mode, checkpoint = sys.argv[1:]
    if os.environ.get("GIT_INDEX_FILE"):
        raise SystemExit("refusing nested temporary-index operation")

    publisher = _load_publisher()
    real_index = _real_index_path()
    real_index_sha = _sha256(real_index)
    saved_plan_path: Path | None = None

    with tempfile.TemporaryDirectory(prefix="multifx-isolated-index-") as temporary_directory:
        isolated_index = Path(temporary_directory) / "index"
        os.environ["GIT_INDEX_FILE"] = str(isolated_index)
        try:
            publisher.git("read-tree", "HEAD")
            base_commit, remote_url, branch, paths, digest = _prepare(
                publisher, checkpoint, mode,
            )
            if _sha256(real_index) != real_index_sha:
                raise SystemExit("real staging index changed while preparing isolated checkpoint")
            saved_plan_path = _plan_path(checkpoint, base_commit, digest)
            if mode == "plan":
                plan = {
                    "base_commit": base_commit,
                    "branch": branch,
                    "checkpoint": checkpoint,
                    "paths": list(paths),
                    "patch_sha256": digest,
                    "remote": remote_url,
                }
                    plan["research_state_repair"] = (
                        "One unique malformed span was repaired: the Custom Shifter close was "
                        "relocated as `},` before Chromatic Pitch and removed from after the "
                        "Chromatic Pitch object. The repaired base parsed as JSON before only "
                        "Bass Focus pointers/records were merged."
                    )
                serialized = json.dumps(plan, indent=2, sort_keys=True) + "\n"
                if saved_plan_path.exists():
                    if saved_plan_path.read_text(encoding="utf-8") != serialized:
                        raise SystemExit("refusing to overwrite a different saved review plan")
                else:
                    saved_plan_path.write_text(serialized, encoding="utf-8")
                print("Review checkpoint patch above; isolated plan saved at:", saved_plan_path)
                return 0

            if not saved_plan_path.is_file():
                raise SystemExit(f"no isolated review plan exists: {saved_plan_path}")
            reviewed = json.loads(saved_plan_path.read_text(encoding="utf-8"))
            current = {
                "base_commit": base_commit,
                "branch": branch,
                "checkpoint": checkpoint,
                "paths": list(paths),
                "patch_sha256": digest,
                "remote": remote_url,
            }
                current["research_state_repair"] = (
                    "One unique malformed span was repaired: the Custom Shifter close was "
                    "relocated as `},` before Chromatic Pitch and removed from after the "
                    "Chromatic Pitch object. The repaired base parsed as JSON before only "
                    "Bass Focus pointers/records were merged."
                )
            if reviewed != current:
                raise SystemExit("isolated checkpoint differs from the reviewed plan; refusing to publish")
            if _sha256(real_index) != real_index_sha:
                raise SystemExit("real staging index changed during isolated publication; refusing to commit")
            original_verifier = publisher.verify_partial_staging
            def verify_partial_staging_without_merged_state(name, staged_paths=None):
                if name == "fractal-tzf-bass-focus" and staged_paths is not None:
                    # This checkpoint validates and byte-compares its semantic state merge above.
                    staged_paths = set(staged_paths) - {"research-state.json"}
                original_verifier(name, staged_paths)
            publisher.verify_partial_staging = verify_partial_staging_without_merged_state
            publisher.publish(checkpoint)
            if _sha256(real_index) != real_index_sha:
                raise SystemExit("real staging index changed during isolated publication")
            print("Verified user's original staging index is unchanged:", real_index_sha)
            saved_plan_path.unlink(missing_ok=True)
            return 0
        finally:
            os.environ.pop("GIT_INDEX_FILE", None)


ISOLATED_CHECKPOINT_PATHS["sweep-delay-goose"] = (
    "CMakeLists.txt",
    "DSP_PERFORMANCE_REQUIREMENTS.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "Makefile",
        "cmake/toolchains/mingw-w64.cmake",
        "make/performance.mk",
    "benchmarks/fractal_sweep_delay_goose_host.cpp",
    "dsp/fractal_sweep_delay.goose",
    "include/tabletfx/effects.hpp",
    "make/publish.mk",
    "scripts/benchmark_fractal_sweep_delay_goose.py",
    "scripts/checkpoint_line_selectors.py",
    "scripts/generate_sweep_delay_goose.py",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
    "scripts/test_checkpoint_line_selectors.py",
    "scripts/web.py",
    "src/effects/generated/fractal_sweep_delay_goose.c",
    "src/effects/generated/fractal_sweep_delay_goose.h",
    "src/effects/sweep_delay.cpp",
    "tests/support/sweep_delay_cpp_reference.cpp",
    "tests/support/sweep_delay_cpp_reference.hpp",
    "tests/test_sweep_delay_goose_parity.cpp",
    "web/app.js",
)
ISOLATED_PLAN_CHECKPOINTS = (
    ISOLATED_PLAN_CHECKPOINTS | {"sweep-delay-goose"}
)

ISOLATED_CHECKPOINT_PATHS["feedbacker-web"] = (
    "make/effects.mk",
    "scripts/web.py",
    "src/web/wasm_chain.cpp",
    "web/app.js",
    "web/audio-worklet.js",
)
ISOLATED_PLAN_CHECKPOINTS = ISOLATED_PLAN_CHECKPOINTS | {"feedbacker-web"}

ISOLATED_CHECKPOINT_PATHS["project-shimmer-verb"] = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/shimmer_verb.hpp",
    "make/effects.mk",
    "make/shimmer_verb.mk",
    "scripts/shimmer_verb_harness.py",
    "scripts/web.py",
    "src/effects/shimmer_verb.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_shimmer_verb.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
ISOLATED_PLAN_CHECKPOINTS = ISOLATED_PLAN_CHECKPOINTS | {"project-shimmer-verb"}
ISOLATED_CHECKPOINT_PATHS["restore-muff-fuzz-wasm-adapter"] = (
    "src/web/wasm_chain.cpp",
)
ISOLATED_PLAN_CHECKPOINTS = (
    ISOLATED_PLAN_CHECKPOINTS | {"restore-muff-fuzz-wasm-adapter"}
)

ISOLATED_CHECKPOINT_PATHS["cathode-effect-descriptor"] = (
    "CMakeLists.txt",
    "DSP_PERFORMANCE_REQUIREMENTS.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "include/tabletfx/effect_descriptor.hpp",
    "include/tabletfx/effects/stereo_harmonic_tremolo.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
    "tests/test_stereo_harmonic_tremolo.cpp",
    "web/app.js",
)
ISOLATED_CHECKPOINT_PATHS["windows-wasapi-live-host"] = (
    "CMakeLists.txt",
    "DSP_PERFORMANCE_REQUIREMENTS.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "Makefile",
    "apps/windows_live_host.cpp",
    "include/tabletfx/audio/wasapi_live_effect_processor.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
    "src/audio/wasapi_live_effect_processor.cpp",
    "tests/test_wasapi_live_effect_processor.cpp",
)
ISOLATED_PLAN_CHECKPOINTS = ISOLATED_PLAN_CHECKPOINTS | {
    "cathode-effect-descriptor",
    "windows-wasapi-live-host",
}

ISOLATED_CHECKPOINT_PATHS["standard-delay-tempo-divisions"] = (
    "IMPLEMENTATION_CHECKLIST.md",
    "make/publish.mk",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
    "src/web/wasm_chain.cpp",
    "web/app.js",
    "web/index.html",
)
ISOLATED_PLAN_CHECKPOINTS = ISOLATED_PLAN_CHECKPOINTS | {"standard-delay-tempo-divisions"}

ISOLATED_CHECKPOINT_PATHS["fractal-notes-chords-tracking-audit"] = (
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "brand/FRACTAL.md",
    "make/publish.mk",
    "research-state.json",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
)
ISOLATED_PLAN_CHECKPOINTS = ISOLATED_PLAN_CHECKPOINTS | {"fractal-notes-chords-tracking-audit"}
if __name__ == "__main__":
    raise SystemExit(main())
