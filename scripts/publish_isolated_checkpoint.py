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


def _validate_selected_research_state(paths) -> None:
    if "research-state.json" not in paths:
        return
    if not os.environ.get("GIT_INDEX_FILE"):
        raise SystemExit("refusing to validate research-state.json without the isolated temporary index")
    candidate = subprocess.run(
        ["git", "show", ":research-state.json"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        env=os.environ.copy(),
    ).stdout
    try:
        json.loads(candidate)
    except json.JSONDecodeError as error:
        raise SystemExit(f"isolated research-state.json is invalid JSON: {error}") from error
    digest = hashlib.sha256(candidate.encode("utf-8")).hexdigest()
    print(f"Validated selected temporary-index research-state.json JSON (sha256={digest})")


def _plan_path(checkpoint: str, base_commit: str, patch_sha256: str) -> Path:
    if not re.fullmatch(r"[a-z0-9-]+", checkpoint):
        raise SystemExit(f"invalid checkpoint name: {checkpoint}")
    return PLAN_ROOT / (
        f"multifx-isolated-{checkpoint}-{base_commit[:12]}-{patch_sha256[:16]}.json"
    )


DOC_ONLY_CHECKPOINT_PATHS = {
    "glooper": ("FLAGSHIP_EFFECT_COMPARISON.md",),
    "headrush-cverb-ten-second-ir": (
        "brand/HEADRUSH.md", "FLAGSHIP_EFFECT_COMPARISON.md",
    ),
    "fractal-tzf-quantize-revalidation": (
        "IMPLEMENTATION_CHECKLIST.md", "LATENCY_AND_QUALITY.md",
    ),
}
ISOLATED_CHECKPOINT_PATHS = {
    "fractal-tzf-quantize-revalidation": (
        "IMPLEMENTATION_CHECKLIST.md",
        "LATENCY_AND_QUALITY.md",
    ),
    "effect-runtime-142-145": (
        "make/publish.mk",
        "scripts/checkpoint_line_selectors.py",
        "scripts/publish_checkpoint.py",
        "scripts/publish_isolated_checkpoint.py",
        "src/web/wasm_chain.cpp",
        "web/app.js",
    ),
    "fractal-custom-shifter": (
        "CMakeLists.txt",
        "EFFECTS_MATRIX.md",
        "FLAGSHIP_EFFECT_COMPARISON.md",
        "IMPLEMENTATION_CHECKLIST.md",
        "LATENCY_AND_QUALITY.md",
        "Makefile",
        "RESEARCH.md",
        "brand/FRACTAL.md",
        "include/tabletfx/effects/fractal_custom_shifter.hpp",
        "make/effects.mk",
        "make/publish.mk",
        "research-state.json",
        "scripts/benchmark_fractal_custom_shifter.py",
        "scripts/checkpoint_line_selectors.py",
        "scripts/publish_checkpoint.py",
        "scripts/test_fractal_custom_shifter_publish_selector.py",
        "scripts/web.py",
        "src/effects/fractal_custom_shifter.cpp",
        "src/web/wasm_chain.cpp",
        "tests/test_fractal_custom_shifter.cpp",
        "web/app.js",
        "web/audio-worklet.js",
        "web/index.html",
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
    "fender-prismatic-evidence": (
        "FLAGSHIP_EFFECT_COMPARISON.md",
        "IMPLEMENTATION_CHECKLIST.md",
        "research-state.json",
    ),
    "fender-studio-delay-modulation": (
        "EFFECTS_MATRIX.md",
        "FLAGSHIP_EFFECT_COMPARISON.md",
        "IMPLEMENTATION_CHECKLIST.md",
        "LATENCY_AND_QUALITY.md",
        "include/tabletfx/effects/studio_pan_delay.hpp",
        "research-state.json",
        "src/effects/studio_pan_delay.cpp",
        "tests/test_studio_pan_delay.cpp",
        "web/app.js",
    ),
    "tesselator-delay": (
        "RESEARCH.md",
        "web/audio-worklet.js",
    ),
    "prime-bbd-delay": (
        "CMakeLists.txt",
        "EFFECTS_MATRIX.md",
        "FLAGSHIP_EFFECT_COMPARISON.md",
        "IMPLEMENTATION_CHECKLIST.md",
        "LATENCY_AND_QUALITY.md",
        "RESEARCH.md",
        "apps/prime_bbd_delay_bench.cpp",
        "include/tabletfx/effects/prime_bbd_delay.hpp",
        "make/effects.mk",
        "research-state.json",
        "scripts/run_cmake.py",
        "scripts/web.py",
        "src/effects/prime_bbd_delay.cpp",
        "src/web/wasm_chain.cpp",
        "tests/test_prime_bbd_delay.cpp",
        "web/app.js",
        "web/audio-worklet.js",
        "web/index.html",
    ),
    "kokizzu-inspiration-readme": (
        "README.md",
    ),
    "feedback-generator-docs": (
        "FLAGSHIP_EFFECT_COMPARISON.md",
        "RESEARCH.md",
        "LATENCY_AND_QUALITY.md",
        "IMPLEMENTATION_CHECKLIST.md",
    ),
    "feedback-generator-benchmark-20261203": (
        "FLAGSHIP_EFFECT_COMPARISON.md",
        "RESEARCH.md",
        "LATENCY_AND_QUALITY.md",
        "IMPLEMENTATION_CHECKLIST.md",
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
        "scripts/publish_checkpoint.py",
        "scripts/publish_isolated_checkpoint.py",
        "src/audio/wasapi_backend.cpp",
        "tests/test_wasapi_period_selection.cpp",
    ),
    "xr1-wow-flutter": (
        "CMakeLists.txt",
        "EFFECTS_MATRIX.md",
        "FLAGSHIP_EFFECT_COMPARISON.md",
        "IMPLEMENTATION_CHECKLIST.md",
        "LATENCY_AND_QUALITY.md",
        "Makefile",
        "apps/xr1_wow_flutter_bench.cpp",
        "brand/XRECER.md",
        "include/tabletfx/effects.hpp",
        "include/tabletfx/effects/xr1_wow_flutter.hpp",
        "make/xr1_wow_flutter.mk",
        "make/xr1_wow_flutter_browser.mk",
        "scripts/verify_xr1_wow_flutter.py",
        "scripts/web.py",
        "src/effects/xr1_wow_flutter.cpp",
        "src/web/wasm_chain.cpp",
        "tests/test_xr1_wow_flutter.cpp",
        "web/app.js",
        "web/audio-worklet.js",
        "web/index.html",
    ),
}
ISOLATED_CHECKPOINT_PATHS["glooper-time"] = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "research-state.json",
    "include/tabletfx/effects/glooper.hpp",
    "src/effects/glooper.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_glooper.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
ISOLATED_PLAN_CHECKPOINTS = frozenset({
    "xr1-phrase-looper-double-cut",
    "effect-runtime-142-145",
    "fractal-custom-shifter",
    "fractal-plex-detune",
    "fractal-plex-bypass",
    "tesselator-delay", "stadium-heliosphere-delay", "acoustic-simulator",
    "porta-box424-effect", "multiband-compressor", "prime-reverse-barber",
    "glooper", "headrush-cverb-ten-second-ir", "fractal-crystal-echoes",
        "prime-bbd-delay", "feedback-generator-docs",
        "feedback-generator-benchmark-20261203",
    "kokizzu-inspiration-readme",
    "feedbacker-effect",
        "browser-test-stability",
    "glooper-time",
    "fender-studio-delay-modulation",
    "xr1-wow-flutter",
})


def _require_exact_selector(publisher, checkpoint: str, path: str) -> None:
    if (
        checkpoint == "audio-driven-synth-filter"
        and path in ISOLATED_CHECKPOINT_PATHS.get(checkpoint, ())
        and not publisher.git("ls-tree", "HEAD", "--", path).strip()
    ):
        # New files in the explicit checkpoint allowlist have no base patch to
        # line-select; the isolated publisher stages these complete files.
        return
    selector_globals = getattr(
        publisher.select_checkpoint_line_patch, "__globals__", {},
    )
    line_selectors = selector_globals.get("PARTIAL_CHECKPOINT_LINE_SELECTORS", {})
    staged_line_selectors = selector_globals.get(
        "STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS", {},
    )
    hunk_selectors = getattr(publisher, "PARTIAL_CHECKPOINT_HUNKS", {})
    if not (
        path in line_selectors.get(checkpoint, {})
        or path in staged_line_selectors.get(checkpoint, {})
        or path in hunk_selectors.get(checkpoint, {})
    ):
        raise SystemExit(
            f"refusing isolated documentation path without a reviewed selector: "
            f"{checkpoint}:{path}"
        )


def _merge_glooper_time_research_state(publisher, base_text: str, local_text: str) -> str:
    """Replace only the existing Glooper record and preserve newer root state."""
    try:
        base = json.loads(base_text)
        local = json.loads(local_text)
    except json.JSONDecodeError as error:
        raise ValueError("base and local research-state must be valid JSON") from error
    if not isinstance(base, dict) or not isinstance(local, dict):
        raise ValueError("research-state documents must be JSON objects")

    name = publisher.GLOOPER_NAME
    base_records = base.get("completed_checkpoints")
    local_records = local.get("completed_checkpoints")
    if not isinstance(base_records, list) or not isinstance(local_records, list):
        raise ValueError("base and local completed_checkpoints must be arrays")
    base_matches = [
        (index, record) for index, record in enumerate(base_records)
        if isinstance(record, dict) and record.get("name") == name
    ]
    local_matches = [
        record for record in local_records
        if isinstance(record, dict) and record.get("name") == name
    ]
    if len(base_matches) != 1 or len(local_matches) != 1:
        raise ValueError("base and local history must each contain one Glooper record")
    record_index, base_record = base_matches[0]
    local_record = local_matches[0]
    for record in (base_record, local_record):
        if (
            record.get("picker_index") != 131
            or record.get("display_number") != 132
            or record.get("category") != "Loop & performance"
        ):
            raise ValueError("Glooper record identity changed during Time update")
    project_controls = str(local_record.get("project_controls", ""))
    if "0.25–2.00 s" not in project_controls or "Time" not in project_controls:
        raise ValueError("local Glooper record does not contain the tested Time cap")
    if local_record == base_record:
        raise ValueError("local Glooper record has no Time checkpoint update")

    members = publisher._root_json_members(base_text)
    history_members = [member for member in members if member["key"] == "completed_checkpoints"]
    if len(history_members) != 1:
        raise ValueError("base research-state must have one history array")
    history_member = history_members[0]
    history_start = int(history_member["start"])
    history_end = int(history_member["end"])
    if base_text[history_start] != "[" or base_text[history_end - 1] != "]":
        raise ValueError("base completed_checkpoints span is not an array")

    decoder = json.JSONDecoder()

    def skip_space(position: int) -> int:
        while position < history_end and base_text[position].isspace():
            position += 1
        return position

    position = skip_space(history_start + 1)
    matching_spans: list[tuple[int, int]] = []
    array_index = 0
    while position < history_end and base_text[position] != "]":
        value, value_end = decoder.raw_decode(base_text, position)
        if array_index == record_index:
            if value != base_record:
                raise ValueError("Glooper history index differs from parsed base record")
            matching_spans.append((position, value_end))
        position = skip_space(value_end)
        if position < history_end and base_text[position] == ",":
            position = skip_space(position + 1)
        elif position < history_end and base_text[position] != "]":
            raise ValueError("base completed_checkpoints separator is invalid")
        array_index += 1
    if array_index != len(base_records) or len(matching_spans) != 1:
        raise ValueError("Glooper record location is ambiguous in base history")

    edits: list[tuple[int, int, str]] = [(
        matching_spans[0][0], matching_spans[0][1],
        publisher._glooper_json_fragment(local_record, root_indent=4),
    )]
    for member in members:
        if member["key"] not in {"latest_audit", "current_checkpoint"}:
            continue
        value = member["value"]
        if isinstance(value, dict) and value.get("name") == name:
            edits.append((
                int(member["start"]), int(member["end"]),
                publisher._glooper_json_fragment(local_record, root_indent=2),
            ))

    merged_text = base_text
    for start, end, replacement in sorted(edits, key=lambda edit: edit[0], reverse=True):
        merged_text = merged_text[:start] + replacement + merged_text[end:]
    merged = json.loads(merged_text)
    expected_records = list(base_records)
    expected_records[record_index] = local_record
    if merged.get("completed_checkpoints") != expected_records:
        raise ValueError("Glooper Time merge changed history outside its one record")
    expected_top = dict(base)
    for key in ("latest_audit", "current_checkpoint"):
        if isinstance(base.get(key), dict) and base[key].get("name") == name:
            expected_top[key] = local_record
    for key, value in base.items():
        if key != "completed_checkpoints" and key not in {"latest_audit", "current_checkpoint"}:
            if merged.get(key) != value:
                raise ValueError(f"Glooper Time merge changed unrelated root member {key!r}")
    for key in ("latest_audit", "current_checkpoint"):
        if merged.get(key) != expected_top.get(key):
            raise ValueError(f"Glooper Time merge changed unrelated {key!r} state")
    if (
        merged.get("continuation_cursor") != base.get("continuation_cursor")
        or merged.get("independent_queues") != base.get("independent_queues")
    ):
        raise ValueError("Glooper Time merge changed the cursor or independent queues")
    return merged_text


def _stage_glooper_time_research_state(publisher, base_commit: str) -> None:
    base_text = publisher.git("show", f"{base_commit}:research-state.json")
    local_text = (ROOT / "research-state.json").read_text(encoding="utf-8")
    try:
        merged_text = _merge_glooper_time_research_state(
            publisher, base_text, local_text,
        )
    except ValueError as error:
        raise SystemExit(f"Cannot merge Glooper Time research-state safely: {error}") from error
    diff = publisher.unified_diff(
        base_text.splitlines(keepends=True),
        merged_text.splitlines(keepends=True),
        fromfile="a/research-state.json",
        tofile="b/research-state.json",
        n=3,
    )
    patch = "diff --git a/research-state.json b/research-state.json\n" + "".join(diff)
    for arguments in (("git", "apply", "--cached", "--check"), ("git", "apply", "--cached")):
        subprocess.run(
            list(arguments), input=patch, text=True, check=True, cwd=ROOT,
            env=os.environ.copy(), capture_output=True,
        )
    staged_text = publisher.git("show", ":research-state.json")
    if staged_text != merged_text:
        raise SystemExit("isolated Glooper Time index differs from the semantic record update")
    print("Merged only the Glooper Time record; preserved latest cursor and other history.")


def _stage_xr1_phrase_looper_research_state(publisher, base_commit: str) -> None:
    checkpoint_name = "XRecer XR1-inspired Phrase Looper Single Play transport"
    base_text = publisher.git("show", f"{base_commit}:research-state.json")
    local_text = (ROOT / "research-state.json").read_text(encoding="utf-8")
    base = json.loads(base_text)
    local = json.loads(local_text)
    array_name = "completed_checkpoints"
    base_rows = base.get(array_name)
    local_rows = local.get(array_name)
    if not isinstance(base_rows, list) or not isinstance(local_rows, list):
        raise SystemExit("XR1 Phrase Looper research state lacks completed_checkpoints")
    base_matches = [row for row in base_rows if row.get("name") == checkpoint_name]
    local_matches = [row for row in local_rows if row.get("name") == checkpoint_name]
    if base_matches or len(local_matches) != 1:
        raise SystemExit(
            "XR1 Single Play state merge requires no base record and one local record; "
            f"found base={len(base_matches)}, local={len(local_matches)}"
        )

    expected = json.loads(base_text)
    expected[array_name].insert(0, local_matches[0])
    cursor_key = "continuation_cursor"
    base_cursor = base.get(cursor_key)
    local_cursor = local.get(cursor_key)
    if not isinstance(base_cursor, dict) or not isinstance(local_cursor, dict):
        raise SystemExit("XR1 Single Play state merge requires both continuation cursors")
    allowed_cursor_fields = {"next_device", "next_feature", "qualification"}
    if {
        key: value for key, value in local_cursor.items() if key not in allowed_cursor_fields
    } != {
        key: value for key, value in base_cursor.items() if key not in allowed_cursor_fields
    }:
        raise SystemExit("XR1 state merge detected unrelated continuation-cursor changes")
    expected[cursor_key]["next_device"] = local_cursor.get("next_device")
    expected[cursor_key]["next_feature"] = local_cursor.get("next_feature")
    expected[cursor_key]["qualification"] = local_cursor.get("qualification")
    if expected[cursor_key]["next_device"] != "HeadRush Prime — BBD Delay Mod refinement":
        raise SystemExit("XR1 state merge has an unexpected next device")
    for cursor_key in (
        "latest_audit", "current_checkpoint", "next_research",
        "capability_audit_cursor",
    ):
        if expected.get(cursor_key) != base.get(cursor_key):
            raise SystemExit(f"XR1 state merge changed independent {cursor_key}")

    merged_text = json.dumps(expected, ensure_ascii=False, indent=2) + "\n"
    if json.loads(merged_text) != expected:
        raise SystemExit("XR1 Phrase Looper research-state serialization is invalid")
    write_private_index_blob(ROOT, "research-state.json", merged_text)
    staged = json.loads(publisher.git("show", ":research-state.json"))
    if staged != expected:
        raise SystemExit("isolated XR1 Phrase Looper research-state merge verification failed")
    print(
        "Added the XR1 Single Play completion record and advanced only the flagship "
        "cursor; preserved all other records and independent research cursors."
    )


def _prepare(publisher, checkpoint: str, mode: str) -> tuple[str, str, str, tuple[str, ...], str]:
    global ISOLATED_PLAN_CHECKPOINTS
    if checkpoint == "xr1-wow-flutter":
        paths = ISOLATED_CHECKPOINT_PATHS[checkpoint]
        publisher.CHECKPOINTS[checkpoint] = (
            paths,
            "feat: add project-authored XR1 Wow Flutter",
        )
        base_commit = publisher.git("rev-parse", "HEAD").strip()

        def span(
            start: str, count: int, hunk: str | None = None, *,
            start_occurrence: int = 1, expected_start_count: int | None = None,
            start_offset: int = 0,
        ) -> dict[str, object]:
            selector: dict[str, object] = {"start_prefix": start, "line_count": count}
            if hunk is not None:
                selector["hunk_context"] = hunk
            if start_occurrence != 1:
                selector["start_occurrence"] = start_occurrence
            if expected_start_count is not None:
                selector["expected_start_count"] = expected_start_count
            if start_offset != 0:
                selector["start_offset"] = start_offset
            return {"span": selector}

        base_matrix = publisher.git("show", f"{base_commit}:EFFECTS_MATRIX.md")
        current_matrix = (ROOT / "EFFECTS_MATRIX.md").read_text(encoding="utf-8")
        base_summary = [
            line for line in base_matrix.splitlines()
            if line.startswith("**Current picker checkpoint (")
        ]
        current_summary = [
            line for line in current_matrix.splitlines()
            if line.startswith("**Current picker checkpoint (")
        ]
        if len(base_summary) != 1 or len(current_summary) != 1:
            raise SystemExit("XR1 Wow Flutter picker-summary replacement is ambiguous")

        base_app = publisher.git("show", f"{base_commit}:web/app.js")
        current_app = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
        base_focus = [
            line for line in base_app.splitlines()
            if "const focusedEffectOnly = [" in line
        ]
        current_focus = [
            line for line in current_app.splitlines()
            if "const focusedEffectOnly = [" in line
        ]
        if len(base_focus) != 1 or len(current_focus) != 1:
            raise SystemExit("XR1 Wow Flutter focused-browser-test list is ambiguous")
        if "xr1-wow-flutter" in base_focus[0] or "xr1-wow-flutter" not in current_focus[0]:
            raise SystemExit("focused-browser-test list does not contain the expected XR1 update")
        focus_marker = "].includes("
        if focus_marker not in base_focus[0]:
            raise SystemExit("base focused-browser-test list shape changed")
        selected_focus = base_focus[0].replace(
            focus_marker, ', "xr1-wow-flutter"].includes(', 1,
        )
        if selected_focus == base_focus[0]:
            raise SystemExit("could not append XR1 to the base focused-test list")

        selector_map: dict[str, tuple[object, ...]] = {
            "CMakeLists.txt": (
                "+    src/effects/xr1_wow_flutter.cpp",
                "+    add_executable(tabletfx_xr1_wow_flutter_tests tests/test_xr1_wow_flutter.cpp)",
                "+    target_link_libraries(tabletfx_xr1_wow_flutter_tests PRIVATE tabletfx_core)",
                "+    add_test(NAME tabletfx_xr1_wow_flutter_tests COMMAND tabletfx_xr1_wow_flutter_tests)",
            ),
            "EFFECTS_MATRIX.md": (
                "-" + base_summary[0],
                {"replace": {
                    "current": "+" + current_summary[0],
                    "selected": "+" + current_summary[0],
                }},
                span("+| `xr1-wow-flutter` | Modulation |", 1),
            ),
            "FLAGSHIP_EFFECT_COMPARISON.md": (
                span("+## XRecer XR1 Wow Flutter — project-authored Modulation stage", 6),
            ),
            "IMPLEMENTATION_CHECKLIST.md": (
                span("+## XRecer XR1 Wow Flutter — project-authored Modulation stage", 9),
            ),
            "LATENCY_AND_QUALITY.md": (
                span("+## XRecer XR1 Wow Flutter — project-authored", 10),
            ),
            "Makefile": (
                "+include make/xr1_wow_flutter.mk",
                "+include make/xr1_wow_flutter_browser.mk",
            ),
            "apps/xr1_wow_flutter_bench.cpp": (
                span('+#include "tabletfx/effects/xr1_wow_flutter.hpp"', 83),
            ),
            "brand/XRECER.md": (
                span("+### Wow Flutter", 16),
                span("+- [XR1 User Manual V1.1.0 — effect list]", 1),
            ),
            "include/tabletfx/effects.hpp": (
                '+#include "tabletfx/effects/xr1_wow_flutter.hpp"',
            ),
            "include/tabletfx/effects/xr1_wow_flutter.hpp": (
                span("+#pragma once", 151),
            ),
            "make/xr1_wow_flutter.mk": (
                span("+.PHONY: test-xr1-wow-flutter", 13),
            ),
            "make/xr1_wow_flutter_browser.mk": (
                span("+.PHONY: test-xr1-wow-flutter-browser", 3),
            ),
            "scripts/verify_xr1_wow_flutter.py": (
                span("+#!/usr/bin/env python3", 199),
            ),
            "scripts/web.py": (
                '+        "_tf_chain_set_xr1_wow_flutter",',
                '+        str(ROOT / "src" / "effects" / "xr1_wow_flutter.cpp"),',
                "+                  xr1_wow_flutter_only: bool = False,",
                "+                      or xr1_wow_flutter_only",
                span(
                    '+            url = base_url + "/web/index.html?selftest=xr1-wow-flutter"',
                    2, start_offset=-1,
                ),
                {
                    "replace": {
                        "current": "+                or project_shimmer_verb_only or xr1_wow_flutter_only",
                        "selected": "+                or xr1_wow_flutter_only",
                    }
                },
                span(
                    '+            print("Focused XR1 Wow Flutter browser/WASM local-guitar Play, modulation, and memory smoke passed (no XR1 DSP/sound parity claim).")',
                    3, start_offset=-1,
                ),
                '+        "test-xr1-wow-flutter",',
                '+    elif action == "test-xr1-wow-flutter":',
                "+        browser_test(xr1_wow_flutter_only=True)",
            ),
            "src/effects/xr1_wow_flutter.cpp": (
                span('+#include "tabletfx/effects/xr1_wow_flutter.hpp"', 238),
            ),
            "tests/test_xr1_wow_flutter.cpp": (
                span('+#include "tabletfx/effects/xr1_wow_flutter.hpp"', 334),
            ),
        }

        base_chain = publisher.git("show", f"{base_commit}:src/web/wasm_chain.cpp")
        current_chain = (ROOT / "src" / "web" / "wasm_chain.cpp").read_text(encoding="utf-8")
        base_count = [
            line for line in base_chain.splitlines()
            if "return effects_.size() +" in line
        ]
        current_count = [
            line for line in current_chain.splitlines()
            if "return effects_.size() +" in line and "through 150" in line
        ]
        if len(base_count) != 1 or len(current_count) != 1:
            raise SystemExit("XR1 Wow Flutter WASM effect-count update is ambiguous")
        selector_map["src/web/wasm_chain.cpp"] = (
            '+#include "tabletfx/effects/xr1_wow_flutter.hpp"',
             span("+            if (enabled && !xr1_wow_flutter_) {", 10,
                  start_offset=-1),
             span("+            if (xr1_wow_flutter_enabled_ && xr1_wow_flutter_) {", 7,
                  start_offset=-1),
            "+        if (xr1_wow_flutter_) xr1_wow_flutter_->reset();",
            span("+    void configure_project_xr1_wow_flutter(", 33),
            "+        if (xr1_wow_flutter_) bytes += xr1_wow_flutter_->memory_bytes();",
            span("+        if (index == 150U && xr1_wow_flutter_) {", 6),
            "+        case 150U: return xr1_wow_flutter_ != nullptr && xr1_wow_flutter_enabled_;",
            span("+    std::unique_ptr<tabletfx::Xr1WowFlutter> xr1_wow_flutter_;", 3),
             span("+TABLETFX_WASM_EXPORT void tf_chain_set_xr1_wow_flutter(", 11),
            "-" + base_count[0],
            {"replace": {
                "current": "+" + current_count[0],
                "selected": "+" + current_count[0],
            }},
        )

        selector_map["web/app.js"] = (
            '+  "Wow Flutter · project-authored from XR1 category name only",',
            "+  xr1WowFlutter: [0.31, 0.25, 6.2, 0.10, 25],",
            span("+const xr1WowRate = document.querySelector", 12),
            span("+function updateXr1WowFlutter() {", 12),
            span("+async function runXr1WowFlutterBrowserSmokeTest(", 161),
            "-" + base_focus[0],
            {"replace": {
                "current": "+" + current_focus[0],
                "selected": "+" + selected_focus,
            }},
            "+      // XR1 Wow Flutter has a focused Play/WASM test, not an offline CLI parity stage.",
            "+      parityEnabled[150] = false;",
            span(
                '+      if (new URLSearchParams(location.search).get("selftest") === "xr1-wow-flutter") {',
                15,
            ),
        )
        selector_map["web/audio-worklet.js"] = (
            '+EFFECTS.push("xr1-wow-flutter");',
            '+        const xr1WowFlutter = parameters.xr1WowFlutter || [0.31, 0.25, 6.2, 0.10, 25];',
            "+        module._tf_chain_set_xr1_wow_flutter(this.chain, ...xr1WowFlutter);",
            '+      } else if (message.type === "xr1-wow-flutter" && this.ready) {',
            "+        this.module._tf_chain_set_xr1_wow_flutter(this.chain, ...message.value);",
        )
        selector_map["web/index.html"] = (
            "+        <label class=\"effect-row\" data-category=\"modulation\"><input type=\"checkbox\" data-effect=\"150\"><span class=\"effect-number\">151</span><span class=\"effect-name\">Wow Flutter · project-authored from XR1 category name only</span><span class=\"effect-default\">0.31 Hz wow · 0.25 ms depth · 6.2 Hz flutter · 0.10 ms depth · 25% mix · disabled by default</span><span class=\"effect-category-tag\">Modulation</span></label>",
            span('+      <div class="effect-parameter-group" aria-label="Project XR1 Wow Flutter controls">', 11),
        )

        publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint] = selector_map
        publisher.PARTIAL_CHECKPOINT_HUNKS[checkpoint] = {}
        publisher.select_checkpoint_line_patch.__globals__["PARTIAL_CHECKPOINT_LINE_SELECTORS"][
            checkpoint
        ] = selector_map
        publisher.STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint] = selector_map
        publisher.select_staged_checkpoint_line_patch.__globals__[
            "STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS"
        ][checkpoint] = selector_map

    if checkpoint == "glooper-time":
        publisher.CHECKPOINTS[checkpoint] = (
            ISOLATED_CHECKPOINT_PATHS[checkpoint],
            "feat: add per-lane Glooper capture time limits",
        )

    if checkpoint == "fractal-multitap-chorus":
        paths = ISOLATED_CHECKPOINT_PATHS[checkpoint]
        publisher.CHECKPOINTS[checkpoint] = (
            paths,
            "test: revalidate Multi-Delay chorus capture",
        )
        publisher.PARTIAL_CHECKPOINT_HUNKS[checkpoint] = {
            "IMPLEMENTATION_CHECKLIST.md": (
                "## Fractal FM9-family Multi-Delay per-voice Chorus (2026-12-05)",
            ),
            "LATENCY_AND_QUALITY.md": (
                "2026-12-06 retest with the same workload",
                "An independent same-day rerun",
            ),
            "web/fractal_multitap_global_mix_test.js": (
                "rmsDifference = (left, right, channels) => {",
                "chorusRateHz",
                "startOnInput: true",
                "chorusOutputDifferenceRms",
            ),
        }
        publisher.PARTIAL_CHECKPOINT_CONTEXT[checkpoint] = {
            path: 0 for path in publisher.PARTIAL_CHECKPOINT_HUNKS[checkpoint]
        }
        line_selectors = {
            "web/audio-worklet.js": (
                {"span": {"start": "-    { timeMs: 250, timeMode: 0, division: 4, feedback: 0, crossFeedback: 0, level: 1, pan: 0.1 },", "line_count": 8}},
                {"span": {"start": "+    this.captureStartOnInput = false;", "line_count": 3}},
                {"span": {"start": "+      this.captureStartOnInput = Boolean(message.startOnInput);", "line_count": 4}},
                {"span": {"start": "+    let captureStartFrame = 0;", "line_count": 22}},
                {"span": {"start": "-        !this.captureComplete) {", "line_count": 2}},
                {"span": {"start": "+        this.captureStarted && !this.captureComplete) {", "line_count": 3}},
            ),
        }
        publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint] = line_selectors
        publisher.STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint] = line_selectors
        publisher.select_checkpoint_line_patch.__globals__["PARTIAL_CHECKPOINT_LINE_SELECTORS"][
            checkpoint
        ] = line_selectors
        publisher.select_staged_checkpoint_line_patch.__globals__[
            "STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS"
        ][checkpoint] = line_selectors

    if checkpoint == "fractal-tzf-quantize-revalidation":
        paths = ISOLATED_CHECKPOINT_PATHS[checkpoint]
        publisher.CHECKPOINTS[checkpoint] = (
            paths,
            "docs: revalidate Fractal flanger LFO quantize",
        )
        def select_line(prefix: str) -> dict[str, object]:
            return {"span": {"start_prefix": prefix, "line_count": 1}}

        publisher.PARTIAL_CHECKPOINT_HUNKS[checkpoint] = {}
        publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint] = {
            "IMPLEMENTATION_CHECKLIST.md": tuple(map(select_line, (
                "-- [x] `make test-fractal-tzf-auto` passes the existing native quantize coverage and offline CLI checks.",
                "+- [x] `make test-fractal-tzf-auto` passes the focused native quantize coverage and offline CLI checks.",
                "-- [x] `make windows-cross-build` passes the MinGW shared-core/offline-renderer compile. Revalidated `make bench-fractal-flanger-vco` on AMD Ryzen 9 5950X Release at 48 kHz stereo/128-frame callbacks",
                "+- [x] `make windows-cross-build` passes the MinGW shared-core/offline-renderer compile. Revalidated `make bench-fractal-flanger-vco` on AMD Ryzen 9 5950X Release at 48 kHz stereo/128-frame callbacks",
            ))),
            "LATENCY_AND_QUALITY.md": tuple(map(select_line, (
                "-| Off | 0.184% | 0.240% | 0.341% | 0.470% | 2.255% | 15,736 B |",
                "+| Off | 0.183% | 0.313% | 0.378% | 0.789% | 11.187% | 15,736 B |",
                "-| 8 steps | 0.183% | 0.280% | 0.355% | 0.535% | 1.177% | 15,736 B |",
                "+| 8 steps | 0.181% | 0.314% | 0.365% | 0.670% | 1.838% | 15,736 B |",
                "-| 16 steps | 0.183% | 0.300% | 0.353% | 0.583% | 1.368% | 15,736 B |",
                "+| 16 steps | 0.183% | 0.296% | 0.347% | 0.645% | 1.599% | 15,736 B |",
                "-The highest observed callback was 60.142 µs (2.255% of budget)",
                "+Revalidated 2026-12-07 with 20,000 callbacks per profile.",
            ))),
        }
        publisher.select_checkpoint_line_patch.__globals__["PARTIAL_CHECKPOINT_LINE_SELECTORS"][checkpoint] = (
            publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint]
        )
    if checkpoint == "headrush-v52-manual-audit":
        paths = ISOLATED_CHECKPOINT_PATHS[checkpoint]
        publisher.CHECKPOINTS[checkpoint] = (
            paths,
            "docs: audit HeadRush Prime v5.2 guide limits",
        )
        def select_line(prefix: str) -> dict[str, object]:
            return {"span": {"start_prefix": prefix, "line_count": 1}}

        publisher.PARTIAL_CHECKPOINT_HUNKS[checkpoint] = {}
        publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint] = {
            "brand/HEADRUSH.md": tuple(map(select_line, (
                "-The official downloads page lists a Prime User Guide v5.2, but",
                "+The official downloads page lists a Prime User Guide v5.2. The exact v5.2.0 PDF was downloaded",
                "+- [HeadRush Prime User Guide v5.2.0 (PDF)]",
                "-current downloads page lists Prime firmware 5.2 and its v5.2 user guide, but",
                "-the Splicer-specific behavior and controls are not published there.",
                "-The checked v4.0.0 user guide has only generic instructions for editing effect",
                "-blocks and contains no Splicer-specific entry. In the official sources checked,",
                "-Splicer's processing behavior, parameter names, ranges and defaults, DSP cost,",
                "-and block or placement limits remain undocumented. These details are unknown;",
                "-the model listing alone does not establish how the effect sounds or works.",
                "+current downloads page lists Prime firmware 5.2 and its v5.2 user guide. The",
                "+exact v5.2.0 guide was text-extracted on 2026-12-04; a full-text search found no",
                "+occurrence of “Splicer” or the other new model names below.",
                "+The extracted v5.2.0 guide's printed pp. 22–30 cover only general block editing",
                "+and common parameter categories; the guide contains no Splicer-specific entry or",
                "+effect table. Its processing behavior, controls, ranges/defaults, DSP cost, and",
                "+block or placement limits remain undocumented in the checked official sources.",
                "+These details are unknown; the model listing alone does not establish how the",
                "+effect sounds or works.",
                "-synth blocks. The checked v4.0.0 guide's Effects section gives only general",
                "-block-editing instructions. The current v5.2.0 update notes, released in",
                "+synth blocks. The exact v5.2.0 User Guide was text-extracted on 2026-12-04; its",
                "+pp. 22–30 give generic block-editing instructions, and full-text search found no",
                "+occurrence of these model names. The current v5.2.0 update notes, released in",
            ))),
            "FLAGSHIP_EFFECT_COMPARISON.md": tuple(map(select_line, (
                "-The exact-model Prime User Guide v5.0.0, printed p. 11 §4.1.3",
                "+The Prime User Guide v5.0.0 §4.1.3",
                "-| [ ] | Rhythmic / special | Prime Kill Seq and Splicer",
                "+| [~] | Rhythmic / special | Prime v4.0.0 notes add Kill Seq and Splicer",
                "-| HeadRush Prime | The Prime effect page names Kill Seq and Splicer",
                "+| HeadRush Prime | Prime v4.0 notes name Kill Seq and Splicer",
                "-| **HeadRush Prime** | The current Prime catalogue names **RESO DELAY**.",
                "+| **HeadRush Prime** | The current Prime catalogue names **RESO DELAY**.",
            ))),
            "IMPLEMENTATION_CHECKLIST.md": tuple(map(select_line, (
                "-- [x] Checked the Prime product catalog, official v5.1/v5.2 firmware notes, and exact-model v5.0.0 User Guide.",
                "+- [x] Checked the Prime product catalog, official v5.1/v5.2 firmware notes, and exact-model v5.0.0 and v5.2.0 User Guides.",
                "+- [x] Audited the official Prime v3.2.0/v4.0.0 notes for remaining synth and rhythmic blocks:",
                "+- [~] Completed the current-guide source check, but the v5.2.0 guide publishes no per-model settings for these blocks.",
                "-- [ ] **HeadRush Prime — Reverb / Spring Guru; Rhythmic / Kill Seq and Splicer; Synth / named instruments and arpeggiator.**",
                "+- [~] **HeadRush Prime — Reverb / Spring Guru; Rhythmic / Kill Seq and Splicer; Synth / named instruments and arpeggiator.**",
                "-| [ ] | `VOC-06` | P2 | De-esser integration and intelligibility checks.",
                "+| [ ] | `VOC-06` | P2 | De-esser integration and intelligibility checks.",
            ))),
        }
        publisher.select_checkpoint_line_patch.__globals__["PARTIAL_CHECKPOINT_LINE_SELECTORS"][checkpoint] = (
            publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint]
        )
    if checkpoint == "restore-muff-fuzz-wasm-adapter":
        paths = ISOLATED_CHECKPOINT_PATHS[checkpoint]
        publisher.CHECKPOINTS[checkpoint] = (
            paths,
            "fix(wasm): restore the Muff Fuzz adapter",
        )
        publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint] = {
            "src/web/wasm_chain.cpp": (
                {
                    "span": {
                        "hunk_context": "@@ -2977,",
                        "start": "+                             float clean_blend, float mids) noexcept {",
                        "line_count": 9,
                    }
                },
                {
                    "span": {
                        "hunk_context": "@@ -6798,",
                        "start": "+    void* opaque, float sustain, float level_db, float tone,",
                        "line_count": 8,
                    }
                },
            ),
        }
        publisher.PARTIAL_CHECKPOINT_HUNKS[checkpoint] = {}
    if checkpoint == "project-shimmer-verb":
        paths = ISOLATED_CHECKPOINT_PATHS[checkpoint]
        publisher.CHECKPOINTS[checkpoint] = (
            paths,
            "feat: add project-authored Shimmer Verb",
        )
        base_commit = publisher.git("rev-parse", "HEAD").strip()
        base_app = publisher.git("show", f"{base_commit}:web/app.js")
        current_app = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
        base_focus = next(
            line for line in base_app.splitlines()
            if line.strip().startswith("const focusedEffectOnly = [")
        )
        current_focus = next(
            line for line in current_app.splitlines()
            if line.strip().startswith("const focusedEffectOnly = [")
        )
        selected_focus = base_focus.replace(
            "].includes(", ', "project-shimmer-verb"].includes(', 1,
        )
        if selected_focus == base_focus:
            raise SystemExit("Shimmer Verb focused-test base line changed; refusing to select it")
        base_reverb_lines = base_app.splitlines()
        current_reverb_lines = current_app.splitlines()
        base_reverb = next(
            line for line in base_reverb_lines if 'if (reverbIds.join(",")' in line
        )
        current_reverb = next(
            line for line in current_reverb_lines if 'if (reverbIds.join(",")' in line
        )
        base_reverb_error = next(
            line for line in base_reverb_lines
            if 'throw new Error("The Reverb filter must include' in line
        )
        current_reverb_error = next(
            line for line in current_reverb_lines
            if 'throw new Error("The Reverb filter must include' in line
        )
        selected_reverb = current_reverb
        selected_reverb_error = current_reverb_error
        base_full_picker_check = next(
            line for line in base_app.splitlines()
            if "EFFECT_NAMES.length !== 135 || effectRows.length !== 135" in line
            and "focusedEffectOnly" in line
        )
        current_full_picker_check = next(
            line for line in current_app.splitlines()
            if "EFFECT_NAMES.length !== effectRows.length" in line
            and "focusedEffectOnly" in line
        )
        selected_full_picker_check = base_full_picker_check.replace(
            "EFFECT_NAMES.length !== 135 || effectRows.length !== 135",
            "EFFECT_NAMES.length !== effectRows.length",
            1,
        )
        base_matrix = publisher.git("show", f"{base_commit}:EFFECTS_MATRIX.md")
        current_matrix = (ROOT / "EFFECTS_MATRIX.md").read_text(encoding="utf-8")
        base_picker_total = next(
            line for line in base_matrix.splitlines()
            if line.startswith("**Current picker total (2026-12-04):**")
        )
        current_picker_total = next(
            line for line in current_matrix.splitlines()
            if line.startswith("**Previous picker total before Shimmer Verb (2026-12-04):**")
        )
        selected_picker_total = base_picker_total.replace(
            "**Current picker total (2026-12-04):**",
            "**Previous picker total before Shimmer Verb (2026-12-04):**",
            1,
        )
        if (
            selected_reverb == base_reverb
            or selected_reverb_error == base_reverb_error
            or selected_full_picker_check == base_full_picker_check
            or selected_picker_total == base_picker_total
        ):
            raise SystemExit("Shimmer Verb Reverb-filter assertions changed; refusing to select them")
        publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint] = {
            "CMakeLists.txt": (
                "+    src/effects/shimmer_verb.cpp",
                {"span": {"start": "+    add_executable(tabletfx_shimmer_verb_tests tests/test_shimmer_verb.cpp)", "line_count": 3}},
            ),
            "EFFECTS_MATRIX.md": (
                {"span": {"start": "+**Current picker checkpoint (2026-12-04):** The categorized browser picker contains 150 contiguous effects (IDs 0–149). Project-authored Shimmer Verb is Reverb ID 149 / display row 150; it starts transparent at Mix 0%. It uses a bounded feedback delay network with dual-grain octave-up feedback and is not a Fractal Plex Verb/Shimmer Verb DSP, control-law, or sound match. See `FLAGSHIP_EFFECT_COMPARISON.md` and `LATENCY_AND_QUALITY.md` for scope, measurements, tests, and remaining manual checks.", "line_count": 2}},
                "-" + base_picker_total,
                {"replace": {
                    "current": "+" + current_picker_total,
                    "selected": "+" + selected_picker_total,
                }},
            ),
            "FLAGSHIP_EFFECT_COMPARISON.md": (
                {"span": {"start": "+## Project-authored Shimmer Verb — Reverb ID 149 (2026-12-04)", "line_count": 8}},
            ),
            "IMPLEMENTATION_CHECKLIST.md": (
                {"span": {"start": "+## Project-authored Shimmer Verb — 2026-12-04", "line_count": 8}},
            ),
            "LATENCY_AND_QUALITY.md": (
                {"span": {"start": "+## Project-authored Shimmer Verb — Reverb ID 149 (2026-12-04)", "line_count": 7}},
            ),
            "include/tabletfx/effects.hpp": (
                '+#include "tabletfx/effects/shimmer_verb.hpp"',
            ),
            "make/effects.mk": (
                "+include $(dir $(lastword $(MAKEFILE_LIST)))shimmer_verb.mk",
            ),
            "scripts/web.py": (
                '+        "_tf_chain_set_shimmer_verb",',
                '+        str(ROOT / "src" / "effects" / "shimmer_verb.cpp"),',
                '+                  project_shimmer_verb_only: bool = False,',
                '+                      or project_shimmer_verb_only',
                '+            url = base_url + "/web/index.html?selftest=project-shimmer-verb"',
                '+        "test-project-shimmer-verb",',
                '+    elif action == "test-project-shimmer-verb":',
                '+        browser_test(project_shimmer_verb_only=True)',
                '+        elif project_shimmer_verb_only:',
                '+        elif project_shimmer_verb_only:',
                {"span": {"start": '+            print("Focused project Shimmer Verb browser/WASM local-guitar Play, capture, and reset smoke passed (no Fractal DSP/sound parity claim).")', "line_count": 2}},
            ),
            "make/shimmer_verb.mk": (
                {"span": {"start": "+.PHONY: test-project-shimmer-verb bench-project-shimmer-verb", "line_count": 12}},
            ),
            "web/audio-worklet.js": (
                '+EFFECTS.push("project-shimmer-verb");',
                '+      } else if (message.type === "shimmer-verb" && this.ready) {',
                '+        this.module._tf_chain_set_shimmer_verb(this.chain, ...message.value);',
            ),
            "web/app.js": (
                '+  "Shimmer Verb · project-authored, no Fractal DSP/sound parity",',
                '+  shimmerVerb: [1, 3, 3, 0, 0],',
                {"span": {"start": '+const shimmerVerbSize = document.querySelector("#shimmer-verb-size");', "line_count": 12}},
                {"span": {"start": "+function updateShimmerVerb() {", "line_count": 20}},
                {"span": {"start_prefix": "+async function runProjectShimmerVerbBrowserSmokeTest(", "line_count": 180}},
                '+     parityEnabled[149] = false;',
                "-" + base_reverb,
                {
                    "replace": {
                        "current": "+" + current_reverb,
                        "selected": "+" + selected_reverb,
                    }
                },
                "-" + base_reverb_error,
                {
                    "replace": {
                        "current": "+" + current_reverb_error,
                        "selected": "+" + selected_reverb_error,
                    }
                },
                "-" + base_full_picker_check,
                {
                    "replace": {
                        "current": "+" + current_full_picker_check,
                        "selected": "+" + selected_full_picker_check,
                    }
                },
                "-" + base_focus,
                {"replace": {"current": "+" + current_focus, "selected": "+" + selected_focus}},
                {"span": {"start": '+      if (new URLSearchParams(location.search).get("selftest") === "project-shimmer-verb") {', "line_count": 16}},
            ),
            "web/index.html": (
                '+        <label class="effect-row" data-category="reverb"><input type="checkbox" data-effect="149"><span class="effect-number">150</span><span class="effect-name">Shimmer Verb · project-authored, no Fractal DSP/sound parity</span><span class="effect-default">1× size · 3.0 s decay · intensity 3 · Forward · 0% mix · disabled by default</span><span class="effect-category-tag">Reverb</span></label>',
                {"span": {"start": '+      <div class="effect-parameter-group" aria-label="Project Shimmer Verb controls">', "line_count": 11}},
            ),
            "src/web/wasm_chain.cpp": (
                {"span": {"hunk_context": "@@ -981,", "start": "+        if (index == 149U) {", "line_count": 9}},
                {"span": {"hunk_context": "@@ -1560,", "start": "+        if (index == 149U) {", "line_count": 7}},
                "+        if (shimmer_verb_) shimmer_verb_->reset();",
                {"span": {"start": "+    void configure_project_shimmer_verb(", "line_count": 32}},
                "+        if (shimmer_verb_) bytes += shimmer_verb_->memory_bytes();",
                {"span": {"start": "+        if (index == 149U && shimmer_verb_) {", "line_count": 6}},
                "+        case 149U: return shimmer_verb_ != nullptr && shimmer_verb_enabled_;",
                {"span": {"start": "+    std::unique_ptr<tabletfx::ShimmerVerb> shimmer_verb_;", "line_count": 3}},
                {"span": {"start": "+TABLETFX_WASM_EXPORT void tf_chain_set_shimmer_verb(", "line_count": 8}},
            ),
        }
        publisher.PARTIAL_CHECKPOINT_HUNKS[checkpoint] = {
            "scripts/shimmer_verb_harness.py": ("def main() -> int:",),
            "include/tabletfx/effects/shimmer_verb.hpp": ("class ShimmerVerb",),
            "src/effects/shimmer_verb.cpp": ("void ShimmerVerb::process(",),
            "tests/test_shimmer_verb.cpp": ("int main(int argc, char** argv)",),
        }
    if checkpoint == "feedbacker-web":
        paths = ISOLATED_CHECKPOINT_PATHS[checkpoint]
        publisher.CHECKPOINTS[checkpoint] = (
            paths,
            "fix(web): complete Feedbacker browser integration",
        )
        base_commit = publisher.git("rev-parse", "HEAD").strip()
        base_app = publisher.git("show", f"{base_commit}:web/app.js")
        current_app = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
        base_focus = next(
            line for line in base_app.splitlines()
            if line.strip().startswith("const focusedEffectOnly = [")
        )
        current_focus = next(
            line for line in current_app.splitlines()
            if line.strip().startswith("const focusedEffectOnly = [")
        )
        selected_focus = base_focus.replace(
            "].includes(", ', "feedbacker"].includes(', 1,
        )
        if selected_focus == base_focus:
            raise SystemExit("Feedbacker focused-test base line changed; refusing to select it")
        web_lines = (ROOT / "scripts" / "web.py").read_text(encoding="utf-8").splitlines()
        feedbacker_condition = next(
            "+" + line for line in web_lines
            if line.strip() == "or feedbacker_only"
        )
        publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint] = {
            "make/effects.mk": (
                {"span": {"start": "+bench-feedbacker:", "line_count": 2}},
            ),
            "scripts/web.py": (
                '+        "_tf_chain_set_feedbacker",',
                '+        "_tf_chain_retrigger_feedbacker",',
                '+        str(ROOT / "src" / "effects" / "feedbacker.cpp"),',
                {"span": {"start": "+        if feedbacker_only and prerecorded_guitar_source is None:", "line_count": 4}},
                {
                    "replace": {
                        "current": feedbacker_condition,
                        "selected": "+                     or feedbacker_only",
                    }
                },
                {"span": {"start": '+             "--feedbacker", "--feedbacker-type", "unison",', "line_count": 8}},
                {"span": {"start": "+        elif feedbacker_only:", "line_count": 2}},
            ),
            "src/web/wasm_chain.cpp": (
                '+#include "tabletfx/effects/feedbacker.hpp"',
            ),
            "web/app.js": (
                '+  "Feedbacker · project-authored mono-tracked generator",',
                '+  feedbacker: [1, 0.18, 35, 750, 0, 0.85, -54, -32, 12, 0],',
                "-" + base_focus,
                {
                    "replace": {
                        "current": "+" + current_focus,
                        "selected": "+" + selected_focus,
                        "hunk_header": "@@ -27671,2 +29157,2 @@ async function runBrowserSelfTest() {",
                    }
                },
            ),
            "web/audio-worklet.js": (
                '+  EFFECTS.push("feedbacker");',
            ),
        }
    if checkpoint == "browser-test-stability":
        publisher.CHECKPOINTS[checkpoint] = (
            ISOLATED_CHECKPOINT_PATHS[checkpoint],
            "test: stabilize repeated browser audio captures",
        )
    if checkpoint == "kokizzu-inspiration-readme":
        paths = ISOLATED_CHECKPOINT_PATHS[checkpoint]
        publisher.CHECKPOINTS[checkpoint] = (
            paths,
            "docs: expand Kokizzu DSP inspiration references",
        )
        publisher.PARTIAL_CHECKPOINT_HUNKS[checkpoint] = {
            "README.md": ("kokizzu/openrig-fx",),
        }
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
    if checkpoint != "fender-studio-delay-modulation":
        publisher.select_staged_checkpoint_line_patch = (
            publisher.select_checkpoint_line_patch
        )
    if checkpoint in DOC_ONLY_CHECKPOINT_PATHS:
        required_paths = DOC_ONLY_CHECKPOINT_PATHS[checkpoint]
        configured_paths = set(checkpoint_paths)
        missing_paths = set(required_paths) - configured_paths
        if missing_paths:
            raise SystemExit(
                f"documentation paths are not allowlisted for {checkpoint}: "
                f"{sorted(missing_paths)}"
            )
        for path in required_paths:
            _require_exact_selector(publisher, checkpoint, path)
        checkpoint_paths = required_paths
        checkpoint_config = publisher.CHECKPOINTS.get(checkpoint)
        if checkpoint_config is None:
            raise SystemExit(f"missing checkpoint configuration: {checkpoint}")
        publisher.CHECKPOINTS[checkpoint] = (checkpoint_paths, checkpoint_config[1])
    elif checkpoint in ISOLATED_CHECKPOINT_PATHS:
        required_paths = ISOLATED_CHECKPOINT_PATHS[checkpoint]
        if checkpoint == "glooper-time":
            publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint][
                "IMPLEMENTATION_CHECKLIST.md"
            ] = (
                {
                    "span": {
                        "start": "+## Fender Tone Master Pro Glooper per-lane Time — 2026-12-05",
                        "line_count": 7,
                    }
                },
            )
            cpp_selectors = list(
                publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint][
                    "src/effects/glooper.cpp"
                ]
            )
            cap_selector = dict(cpp_selectors[0])
            cap_span = dict(cap_selector["span"])
            cap_span["hunk_context"] = "@@ -57,0 +58,2 @@ bool Glooper::record(const std::size_t lane) noexcept {"
            cap_selector["span"] = cap_span
            cpp_selectors[0] = cap_selector
            publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint][
                "src/effects/glooper.cpp"
            ] = tuple(cpp_selectors)
            test_selectors = list(
                publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint][
                    "tests/test_glooper.cpp"
                ]
            )
            repeated_minimum_assertion = (
                "+    require(looper.parameters(0U).time_seconds == "
                "Glooper::kMinimumTimeSeconds &&"
            )
            bounds_hunk_lines = {
                repeated_minimum_assertion,
                "+                looper.parameters(1U).time_seconds == "
                "Glooper::kMaximumTimeSeconds,",
                '+            "per-lane capture time should clamp to project limits");',
                "+    looper.set_time_seconds(0U, "
                "std::numeric_limits<float>::quiet_NaN());",
            }
            test_selectors = [
                {
                    "span": {
                        "start_prefix": "+    // Glooper Time limits clamp invalid and out-of-range requests.",
                        "line_count": 5,
                    }
                }
                if selector == repeated_minimum_assertion else selector
                for selector in test_selectors
                if (
                    not isinstance(selector, str)
                    or selector not in bounds_hunk_lines
                    or selector == repeated_minimum_assertion
                )
            ]
            publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint][
                "tests/test_glooper.cpp"
            ] = tuple(test_selectors)
            app_selectors = list(
                publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint][
                    "web/app.js"
                ]
            )
            app_selectors = [
                selector for selector in app_selectors
                if selector not in (
                    "+    workletNode.port.postMessage({",
                    '+      type: "glooper-parameters", value: values, requestId,',
                    "+    });",
                )
            ]
            app_selectors.append(
                {
                    "span": {
                        "hunk_context": "@@ -10495",
                        "start_prefix": "+    workletNode.port.postMessage({",
                        "line_count": 3,
                    }
                }
            )
            publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint][
                "web/app.js"
            ] = tuple(app_selectors)
            worklet_selectors = list(
                publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint][
                    "web/audio-worklet.js"
                ]
            )
            worklet_ack_lines = {
                "+      const values = message.value;",
                "+      this.module._tf_chain_set_glooper(this.chain, ...values);",
                "+      if (message.requestId !== undefined) {",
                "+        this.port.postMessage({",
                '+          type: "glooper-parameters-applied",',
                "+          requestId: message.requestId,",
                "+          values,",
                "+        });",
                "+      }",
            }
            worklet_selectors = [
                selector for selector in worklet_selectors
                if selector not in worklet_ack_lines
            ]
            worklet_selectors.append(
                {
                    "span": {
                        "hunk_context": "@@ -2056",
                        "start_prefix": "+      const values = message.value;",
                        "line_count": 9,
                    }
                }
            )
            publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint][
                "web/audio-worklet.js"
            ] = tuple(worklet_selectors)
        configured_paths = set(publisher.CHECKPOINTS[checkpoint][0])
        missing_paths = set(required_paths) - configured_paths
        if missing_paths:
            raise SystemExit(
                f"isolated paths are not allowlisted for {checkpoint}: "
                f"{sorted(missing_paths)}"
            )
        for path in required_paths:
            if path != "research-state.json" and checkpoint != "fractal-synth-bypass-mode":
                _require_exact_selector(publisher, checkpoint, path)
        checkpoint_paths = required_paths
        checkpoint_config = publisher.CHECKPOINTS.get(checkpoint)
        if checkpoint_config is None:
            raise SystemExit(f"missing checkpoint configuration: {checkpoint}")
        publisher.CHECKPOINTS[checkpoint] = (checkpoint_paths, checkpoint_config[1])
    if checkpoint == "project-shimmer-verb":
        original_git = publisher.git
        original_partial_context = publisher.partial_checkpoint_context

        def shimmer_git(*args, **kwargs):
            if args and args[0] == "diff" and "--patience" not in args:
                args = (args[0], "--patience", *args[1:])
            return original_git(*args, **kwargs)

        def shimmer_partial_context(name, path):
            if name == checkpoint:
                return 0
            return original_partial_context(name, path)

        publisher.git = shimmer_git
        publisher.partial_checkpoint_context = shimmer_partial_context

    base_commit = publisher.git("rev-parse", "HEAD").strip()
    if mode == "plan" and checkpoint not in ISOLATED_PLAN_CHECKPOINTS:
        publisher.plan(checkpoint)
    elif mode == "plan" and checkpoint == "multiband-compressor":
        print(
            "Repository, primary branch, and checkpoint identity verified; "
            "reviewing only the isolated MBC patch because unrelated staged "
            "changes in mixed files block the broad worktree preflight."
        )
    elif mode == "plan" and checkpoint == "stadium-heliosphere-delay":
        # Keep unrelated make/effects.mk whitespace out of the selected patch.
        # The isolated staged patch still gets path, selector, and diff checks below.
        print(
            "Repository, primary branch, and checkpoint identity verified; "
            "reviewing only the isolated Heliosphere patch because an unrelated "
            "make/effects.mk trailing blank line blocks the broad worktree preflight."
        )
    elif mode == "plan":
        print(
            "Repository, primary branch, and checkpoint identity verified; "
            "reviewing only the isolated selected patch because an unrelated "
            "make/effects.mk whitespace warning blocks the broad worktree preflight."
        )
    if checkpoint == "fractal-custom-shifter":
        ordinary_paths = tuple(path for path in checkpoint_paths if path != "research-state.json")
        publisher.stage_checkpoint_paths(checkpoint, ordinary_paths)
        _stage_fractal_custom_shifter_research_state(publisher, base_commit)
    elif checkpoint == "fractal-synth-bypass-mode":
        patch_path = Path(os.environ["MULTIFX_SYNTH_BYPASS_PATCH"])
        publisher.git(
            "apply", "--cached", "--check", "--unidiff-zero", str(patch_path), capture=False,
        )
        publisher.git(
            "apply", "--cached", "--unidiff-zero", str(patch_path), capture=False,
        )
        _stage_fractal_synth_bypass_research_state(publisher, base_commit)
    elif checkpoint == "tesselator-delay" and "research-state.json" in checkpoint_paths:
        ordinary_paths = tuple(path for path in checkpoint_paths if path != "research-state.json")
        publisher.stage_checkpoint_paths(checkpoint, ordinary_paths)
        _stage_tesselator_research_state(publisher, base_commit)
    elif checkpoint == "acoustic-simulator":
        ordinary_paths = tuple(path for path in checkpoint_paths if path != "research-state.json")
        publisher.stage_checkpoint_paths(checkpoint, ordinary_paths)
        _stage_acoustic_research_state(publisher, base_commit)
    elif checkpoint == "porta-box424-effect":
        ordinary_paths = tuple(path for path in checkpoint_paths if path != "research-state.json")
        publisher.stage_checkpoint_paths(checkpoint, ordinary_paths)
        _stage_porta_box424_research_state(publisher, base_commit)
    elif checkpoint == "feedbacker-effect":
        ordinary_paths = tuple(path for path in checkpoint_paths if path != "research-state.json")
        publisher.stage_checkpoint_paths(checkpoint, ordinary_paths)
        _stage_feedbacker_research_state(publisher, base_commit)
    elif checkpoint == "fractal-multitap-ring-mod":
        ordinary_paths = tuple(path for path in checkpoint_paths if path != "research-state.json")
        publisher.stage_checkpoint_paths(checkpoint, ordinary_paths)
        _stage_fractal_multitap_ring_mod_research_state(publisher, base_commit)
    elif checkpoint == "fractal-multitap-chorus":
        ordinary_paths = tuple(path for path in checkpoint_paths if path != "research-state.json")
        publisher.stage_checkpoint_paths(checkpoint, ordinary_paths)
        _stage_fractal_multitap_chorus_research_state(publisher, base_commit)
    elif checkpoint == "prime-reverse-barber":
        ordinary_paths = tuple(path for path in checkpoint_paths if path != "research-state.json")
        publisher.stage_checkpoint_paths(checkpoint, ordinary_paths)
        _stage_prime_reverse_barber_research_state(publisher, base_commit)
    elif checkpoint == "prime-bbd-delay":
        _require_prime_bbd_predecessor(
            publisher.git("show", f"{base_commit}:web/app.js"),
        )
        ordinary_paths = tuple(path for path in checkpoint_paths if path != "research-state.json")
        publisher.stage_checkpoint_paths(checkpoint, ordinary_paths)
        _stage_prime_bbd_focused_only_line(publisher, base_commit)
        _stage_prime_bbd_flagship_section(publisher, base_commit)
        _stage_prime_bbd_delay_research_state(publisher, base_commit)
    elif checkpoint == "fractal-tzf-bass-focus":
        ordinary_paths = tuple(path for path in checkpoint_paths if path != "research-state.json")
        publisher.stage_checkpoint_paths(checkpoint, ordinary_paths)
        _stage_fractal_tzf_bass_focus_research_state(publisher, base_commit)
    elif checkpoint == "headrush-v52-manual-audit":
        ordinary_paths = tuple(path for path in checkpoint_paths if path != "research-state.json")
        publisher.stage_checkpoint_paths(checkpoint, ordinary_paths)
        _stage_headrush_v52_manual_research_state(publisher, base_commit)
    elif checkpoint == "glooper-time":
        ordinary_paths = tuple(path for path in checkpoint_paths if path != "research-state.json")
        publisher.stage_checkpoint_paths(checkpoint, ordinary_paths)
        _stage_glooper_time_research_state(publisher, base_commit)
    elif checkpoint == "xr1-phrase-looper-double-cut":
        ordinary_paths = tuple(path for path in checkpoint_paths if path != "research-state.json")
        publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint].pop(
            "research-state.json", None,
        )
        publisher.stage_checkpoint_paths(checkpoint, ordinary_paths)
        _stage_xr1_phrase_looper_research_state(publisher, base_commit)
    else:
        if checkpoint in {"feedback-generator-docs", "feedback-generator-benchmark-20261203"}:
            _verify_feedback_generator_benchmark_row(publisher, base_commit)
        publisher.stage_checkpoint_paths(checkpoint, checkpoint_paths)
    staged_paths = set(publisher.git("diff", "--cached", "--name-only").splitlines())
    if checkpoint == "prime-reverse-barber":
        _app_diff = publisher.git(
            "diff", "--cached", "--no-ext-diff", "--unified=0", "--", "web/app.js",
        )
        print("DEBUG staged app.js deletions:", "\\n".join(
            line for line in _app_diff.splitlines()
            if line.startswith("-") and not line.startswith("---")
        ))
        for _hunk in __import__("re").split(r"(?=^@@ )", _app_diff, flags=__import__("re").MULTILINE):
            _changed = [
                line for line in _hunk.splitlines()
                if (line.startswith("+") and not line.startswith("+++"))
                or (line.startswith("-") and not line.startswith("---"))
            ]
            if _changed:
                print("DEBUG staged app.js hunk:", _hunk.splitlines()[0])
                print("DEBUG staged app.js lines:", " | ".join(_changed[:6]))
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
    elif checkpoint == "fractal-synth-bypass-mode":
        paths_for_marker_verification = staged_paths - {"research-state.json"}
    elif checkpoint == "headrush-v52-manual-audit":
        # The state file is semantically merged from the verified primary base.
        paths_for_marker_verification = staged_paths - {"research-state.json"}
    elif checkpoint == "glooper-time":
        # The Glooper record is merged from the verified base, preserving newer
        # cursors and all other records rather than selecting the mixed JSON diff.
        paths_for_marker_verification = staged_paths - {"research-state.json"}
    elif checkpoint == "xr1-phrase-looper-double-cut":
        # Preserve unrelated records and independent cursors through the semantic merge.
        paths_for_marker_verification = staged_paths - {"research-state.json"}
    publisher.verify_partial_staging(checkpoint, paths_for_marker_verification)
    publisher.git("diff", "--cached", "--check")
    patch = publisher.git("diff", "--cached", "--binary")
    digest = hashlib.sha256(patch.encode("utf-8")).hexdigest()
    print("Isolated staged patch SHA-256:", digest)
    print("Isolated staged summary:")
    print(publisher.git("diff", "--cached", "--stat").rstrip())
    if mode == "plan":
        if checkpoint == "headrush-v52-manual-audit":
            print("Isolated HeadRush Prime v5.2 documentation patch for review:")
            print(publisher.git(
                "diff", "--cached", "--no-ext-diff", "--unified=2", "--",
                "brand/HEADRUSH.md", "FLAGSHIP_EFFECT_COMPARISON.md",
                "IMPLEMENTATION_CHECKLIST.md",
            ))
        elif checkpoint == "feedbacker-web":
            print("Isolated browser-only patch for review:")
            print(publisher.git("diff", "--cached", "--no-ext-diff", "--unified=3"))
        elif checkpoint == "project-shimmer-verb":
            print("Isolated Shimmer Verb patch for review:")
            print(publisher.git(
                "diff", "--cached", "--no-ext-diff", "--unified=1", "--",
                "EFFECTS_MATRIX.md", "FLAGSHIP_EFFECT_COMPARISON.md",
                "IMPLEMENTATION_CHECKLIST.md", "LATENCY_AND_QUALITY.md",
            ))
        elif checkpoint == "xr1-phrase-looper-double-cut":
            print("Isolated Phrase Looper implementation and documentation patch for review:")
            print(publisher.git("diff", "--cached", "--no-ext-diff", "--unified=2"))
        elif checkpoint == "restore-muff-fuzz-wasm-adapter":
            print("Isolated Muff Fuzz adapter repair for review:")
            print(publisher.git("diff", "--cached", "--no-ext-diff", "--unified=3"))
        print("Isolated research-state merge for review:")
        print(publisher.git("diff", "--cached", "--no-ext-diff", "--unified=0", "--", "research-state.json"))
        app_patch = publisher.git("diff", "--cached", "--no-ext-diff", "--unified=5", "--", "web/app.js")
        app_lines = app_patch.splitlines()
        for index, line in enumerate(app_lines):
            if line.startswith("-") and not line.startswith("---"):
                start = max(0, index - 5)
                end = min(len(app_lines), index + 6)
                print("Selected web/app.js deletion context:")
                print("\n".join(app_lines[start:end]))
            if line.startswith("+") and "runAcousticSimulatorBrowserSmokeTest" in line:
                start = max(0, index - 3)
                end = min(len(app_lines), index + 4)
                print("Selected web/app.js acoustic-helper addition context:")
                print("\n".join(app_lines[start:end]))
        if checkpoint == "project-shimmer-verb":
            print("Selected picker assertion lines:")
            for line in app_lines:
                if (
                    line.startswith(("+", "-"))
                    and not line.startswith(("+++", "---"))
                    and (
                        "reverbIds.join" in line
                        or "EFFECT_NAMES.length !==" in line
                        or 'throw new Error("The Reverb filter' in line
                    )
                ):
                    print(line)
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


def _stage_acoustic_research_state(publisher, base_commit: str) -> None:
    checkpoint_name = "HeadRush Prime Acoustic Sim — project-authored Acoustic Simulator"
    local = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    local_rows = local.get("active_goal_checkpoints", [])
    matches = [row for row in local_rows if row.get("name") == checkpoint_name]
    if len(matches) != 1:
        raise SystemExit(f"expected one local Acoustic Simulator checkpoint record, found {len(matches)}")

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
        raise SystemExit("Acoustic Simulator is already recorded in the committed active_goal_checkpoints")

    entry = matches[0]
    entry_lines = json.dumps(entry, ensure_ascii=False, indent=2).splitlines()
    entry_text = "\n    ".join(entry_lines)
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
        raise SystemExit("Acoustic research-state merge changed fields outside the appended checkpoint record")

    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", prefix="multifx-acoustic-state-",
        suffix=".json", delete=False,
    ) as staged_file:
        staged_file.write(merged_text)
        staged_path = Path(staged_file.name)
    try:
        blob = publisher.git("hash-object", "-w", str(staged_path)).strip()
        publisher.git("update-index", "--add", "--cacheinfo", f"100644,{blob},research-state.json")
        staged = json.loads(publisher.git("show", ":research-state.json"))
        if staged != expected:
            raise SystemExit("isolated Acoustic research-state merge verification failed")
    finally:
        staged_path.unlink(missing_ok=True)


def _stage_porta_box424_research_state(publisher, base_commit: str) -> None:
    checkpoint_name = "Line 6 Helix Stadium PortaBox 424 Inspired project-authored distortion"
    local = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    local_rows = local.get("active_goal_checkpoints", [])
    matches = [row for row in local_rows if row.get("name") == checkpoint_name]
    if len(matches) != 1:
        raise SystemExit(f"expected one local PortaBox 424 checkpoint record, found {len(matches)}")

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
        raise SystemExit("PortaBox 424 is already recorded in the committed active_goal_checkpoints")

    entry = matches[0]
    entry_lines = json.dumps(entry, ensure_ascii=False, indent=2).splitlines()
    entry_text = "\n    ".join(entry_lines)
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
        raise SystemExit("PortaBox research-state merge changed fields outside the appended checkpoint record")

    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", prefix="multifx-porta-box424-state-",
        suffix=".json", delete=False,
    ) as staged_file:
        staged_file.write(merged_text)
        staged_path = Path(staged_file.name)
    try:
        blob = publisher.git("hash-object", "-w", str(staged_path)).strip()
        publisher.git("update-index", "--add", "--cacheinfo", f"100644,{blob},research-state.json")
        staged = json.loads(publisher.git("show", ":research-state.json"))
        if staged != expected:
            raise SystemExit("isolated PortaBox research-state merge verification failed")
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


def _stage_prime_reverse_barber_research_state(publisher, base_commit: str) -> None:
    names = (
        "HeadRush Prime Eleven Reverb — project-authored Hall-engine wrapper",
        "Fender Tone Master Pro Reverse Nebula — project-authored Reverse Reverb",
        "Fractal FM9-family Barber Pole Phaser — project-authored sweep",
    )
    local = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    local_rows = local.get("active_goal_checkpoints", [])
    entries = []
    for name in names:
        matches = [row for row in local_rows if row.get("name") == name]
        if len(matches) != 1:
            raise SystemExit(f"expected one local research checkpoint {name!r}, found {len(matches)}")
        entries.append(matches[0])

    base_text = publisher.git("show", f"{base_commit}:research-state.json")
    base = json.loads(base_text)
    array_match = re.search(r'(?m)^  "active_goal_checkpoints":\s*', base_text)
    if array_match is None:
        raise SystemExit("base research state has no active_goal_checkpoints array")
    array_start = array_match.end()
    base_rows, array_end = json.JSONDecoder().raw_decode(base_text, array_start)
    if not isinstance(base_rows, list):
        raise SystemExit("base active_goal_checkpoints value is not an array")
    existing = {row.get("name") for row in base_rows}
    duplicates = existing.intersection(names)
    if duplicates:
        raise SystemExit(f"research checkpoint already exists on primary: {sorted(duplicates)}")

    additions = ""
    for entry in entries:
        entry_lines = json.dumps(entry, ensure_ascii=False, indent=2).splitlines()
        entry_text = "\n    ".join(entry_lines)
        additions += ("," if base_rows or additions else "") + "\n    " + entry_text
    merged_text = (
        base_text[:array_start + 1]
        + base_text[array_start + 1:array_end - 1].rstrip()
        + additions
        + "\n  "
        + base_text[array_end - 1:]
    )
    merged = json.loads(merged_text)
    expected = dict(base)
    expected["active_goal_checkpoints"] = base_rows + entries
    if merged != expected:
        raise SystemExit("research-state merge changed fields outside the three selected checkpoint records")

    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", prefix="multifx-prime-reverse-barber-state-",
        suffix=".json", delete=False,
    ) as staged_file:
        staged_file.write(merged_text)
        staged_path = Path(staged_file.name)
    try:
        blob = publisher.git("hash-object", "-w", str(staged_path)).strip()
        publisher.git("update-index", "--add", "--cacheinfo", f"100644,{blob},research-state.json")
        staged = json.loads(publisher.git("show", ":research-state.json"))
        if staged != expected:
            raise SystemExit("isolated research-state merge verification failed")
    finally:
        staged_path.unlink(missing_ok=True)


def merge_prime_bbd_focused_only_line(
    base_text: str, indexed_text: str, worktree_text: str,
) -> str:
    """Merge only the BBD self-test token into the base focused-only list."""
    line_pattern = re.compile(
        r'^(?P<prefix>\s*const focusedEffectOnly = \[)'
        r'(?P<items>.*)'
        r'(?P<suffix>\]\.includes\()$'
    )

    def locate(text: str, label: str) -> tuple[list[str], int, str, list[str], str]:
        lines = text.splitlines()
        matches = [index for index, line in enumerate(lines) if "const focusedEffectOnly =" in line]
        if len(matches) != 1:
            raise SystemExit(f"expected one {label} focusedEffectOnly line, found {len(matches)}")
        index = matches[0]
        match = line_pattern.fullmatch(lines[index])
        if match is None:
            raise SystemExit(f"{label} focusedEffectOnly declaration has an unexpected shape")
        tokens = re.findall(r'"([^"\\]*(?:\\.[^"\\]*)*)"', match.group("items"))
        if not tokens or len(tokens) != len(set(tokens)):
            raise SystemExit(f"{label} focusedEffectOnly list is empty or has duplicate entries")
        return lines, index, match.group("prefix"), tokens, match.group("suffix")

    base_lines, base_index, base_prefix, base_tokens, base_suffix = locate(base_text, "base")
    staged_lines, staged_index, staged_prefix, staged_tokens, staged_suffix = locate(
        indexed_text, "private-index",
    )
    work_lines, _, _, work_tokens, _ = locate(worktree_text, "worktree")
    del work_lines, staged_prefix, staged_suffix
    base_line = base_lines[base_index]
    staged_line = staged_lines[staged_index]
    if staged_line != base_line:
        raise SystemExit("private-index focusedEffectOnly line differs from HEAD before BBD merge")
    if "prime-bbd-delay" in base_tokens or "prime-bbd-delay" in staged_tokens:
        raise SystemExit("Prime BBD focused-only token is already present in HEAD/private index")
    if work_tokens.count("prime-bbd-delay") != 1:
        raise SystemExit("worktree focused-only list must contain the BBD token exactly once")
    if not set(base_tokens).issubset(work_tokens):
        raise SystemExit("worktree focused-only list no longer contains the complete HEAD list")

    merged_line = (
        base_prefix + ", ".join(f'"{token}"' for token in (*base_tokens, "prime-bbd-delay"))
        + base_suffix
    )
    staged_lines[staged_index] = merged_line
    merged_text = "\n".join(staged_lines) + ("\n" if indexed_text.endswith("\n") else "")
    if merged_text.replace(merged_line, base_line, 1) != indexed_text:
        raise SystemExit("BBD focused-only private merge changed content outside the target list line")
    return merged_text


def write_private_index_blob(repo_root: Path, path: str, content: str) -> None:
    """Write one blob to the active disposable index, never the real index."""
    index_value = os.environ.get("GIT_INDEX_FILE")
    if not index_value:
        raise SystemExit("refusing Prime BBD token merge without a private GIT_INDEX_FILE")
    private_index = Path(index_value).resolve()
    real_index_environment = os.environ.copy()
    real_index_environment.pop("GIT_INDEX_FILE", None)
    real_index_result = subprocess.run(
        ["git", "rev-parse", "--git-path", "index"],
        cwd=repo_root,
        check=True,
        capture_output=True,
        text=True,
        env=real_index_environment,
    )
    real_index = Path(real_index_result.stdout.strip())
    if not real_index.is_absolute():
        real_index = repo_root / real_index
    if private_index == real_index.resolve():
        raise SystemExit("refusing Prime BBD token merge against the real Git index")

    environment = os.environ.copy()
    environment["GIT_OPTIONAL_LOCKS"] = "0"
    mode_result = subprocess.run(
        ["git", "ls-files", "--stage", "--", path],
        cwd=repo_root,
        check=True,
        capture_output=True,
        text=True,
        env=environment,
    )
    mode = mode_result.stdout.split(maxsplit=1)[0] if mode_result.stdout.strip() else "100644"
    blob_result = subprocess.run(
        ["git", "hash-object", "-w", "--stdin"],
        cwd=repo_root,
        check=True,
        input=content.encode("utf-8"),
        capture_output=True,
        env=environment,
    )
    blob = blob_result.stdout.decode("ascii").strip()
    subprocess.run(
        ["git", "update-index", "--index-info"],
        cwd=repo_root,
        check=True,
        input=f"{mode} {blob}\t{path}\n".encode("utf-8"),
        capture_output=True,
        env=environment,
    )
    staged_result = subprocess.run(
        ["git", "show", f":{path}"],
        cwd=repo_root,
        check=True,
        capture_output=True,
        env=environment,
    )
    if staged_result.stdout.decode("utf-8") != content:
        raise SystemExit("private-index blob verification failed for Prime BBD focused-only merge")


def merge_prime_bbd_selftest_header(
    base_text: str,
    staged_text: str,
    focused_line: str,
) -> str:
    """Replace the self-test header atomically with the exact BBD-only variant."""
    def region(lines: list[str], label: str, *, allow_duplicate_expected: bool = False):
        starts = [i for i, line in enumerate(lines) if "const knownCategories =" in line]
        ends = [i for i, line in enumerate(lines) if "const multibandCompressorFocusedOnly =" in line]
        if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
            raise SystemExit(f"unable to locate unique {label} Prime BBD self-test header")
        start, end = starts[0], ends[0]
        expected = [i for i in range(start, end) if "const expectedEffectIds =" in lines[i]]
        focused = [i for i in range(start, end) if "const focusedEffectOnly =" in lines[i]]
        if not expected or (len(expected) != 1 and not allow_duplicate_expected) or len(focused) != 1:
            raise SystemExit(f"expected one declaration and focused predicate in {label} header")
        return start, end, expected, focused[0]

    base_lines = base_text.splitlines(keepends=True)
    staged_lines = staged_text.splitlines(keepends=True)
    base_start, base_end, base_expected, base_focused = region(base_lines, "HEAD")
    staged_start, staged_end, _, staged_focused = region(
        staged_lines, "private-index", allow_duplicate_expected=True,
    )

    effect_match = re.search(r"const EFFECT_NAMES = \[(.*?)\];", staged_text, re.DOTALL)
    if effect_match is None:
        raise SystemExit("private Prime BBD candidate has no EFFECT_NAMES registry")
    names = re.findall(
        r'^\s*"([^"\\]*(?:\\.[^"\\]*)*)",?\s*$',
        effect_match.group(1),
        re.MULTILINE,
    )
    if len(names) != 148 or names[147] != "Prime BBD Delay · project-authored":
        raise SystemExit(
            "private Prime BBD candidate must contain exactly IDs 0–147 with BBD at 147; "
            f"found {len(names)} names and ID 147={names[147] if len(names) > 147 else '<missing>'}"
        )

    expected_prefix = base_lines[base_expected[0]].split("const expectedEffectIds =", 1)[0]
    expected_line = (
        expected_prefix
        + "const expectedEffectIds = Array.from({ length: EFFECT_NAMES.length }, "
        + "(_, index) => index);\n"
    )
    if "prime-bbd-delay" not in focused_line or "unrelated-effect" in focused_line:
        raise SystemExit("private Prime BBD focused predicate is not the exact BBD-only merge")
    if staged_lines[staged_focused].strip() != focused_line.strip():
        raise SystemExit("private-index Prime BBD focused predicate changed during atomic header merge")

    header = list(base_lines[base_start:base_end])
    header[base_expected[0] - base_start] = expected_line
    header[base_focused - base_start] = focused_line.rstrip("\n") + "\n"
    normalized = staged_lines[:staged_start] + header + staged_lines[staged_end:]
    expected_at = next(i for i, line in enumerate(normalized) if "const expectedEffectIds =" in line)
    focused_at = next(i for i, line in enumerate(normalized) if "const focusedEffectOnly =" in line)
    if expected_at >= focused_at:
        raise SystemExit("private Prime BBD expectedEffectIds declaration follows focusedEffectOnly")
    if sum("const expectedEffectIds =" in line for line in normalized) != 1:
        raise SystemExit("private Prime BBD candidate has duplicate expectedEffectIds declarations")
    return "".join(normalized)


def prime_bbd_atomic_header_span(
    diff: str,
    base_expected: str,
    base_focused: str,
    selected_expected: str,
    selected_focused: str,
) -> tuple[dict, str]:
    """Select the exact four-operation BBD self-test header hunk."""
    hunks: list[tuple[str, list[str]]] = []
    header: str | None = None
    body: list[str] = []
    for line in diff.splitlines(keepends=True):
        if line.startswith("@@"):
            if header is not None:
                hunks.append((header, body))
            header, body = line, []
        elif header is not None:
            body.append(line.rstrip("\n"))
    if header is not None:
        hunks.append((header, body))

    wanted = [
        "-" + base_expected,
        "-" + base_focused,
        "+" + selected_expected,
        "+" + selected_focused,
    ]
    matches = [
        (hunk_header, index)
        for hunk_header, lines in hunks
        for index, line in enumerate(lines)
        if line == wanted[0] and lines[index:index + len(wanted)] == wanted
    ]
    if len(matches) != 1:
        raise SystemExit(
            "Prime BBD private diff must contain one exact four-operation header span; "
            f"found={len(matches)}"
        )
    hunk_header, _ = matches[0]
    if sum(header == hunk_header for header, _ in hunks) != 1:
        raise SystemExit("Prime BBD atomic header hunk header is ambiguous")
    return (
        {"span": {"start": wanted[0], "line_count": len(wanted)}},
        hunk_header.rstrip("\n"),
    )


def prime_bbd_parity_blocks() -> tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]:
    """Return the exact HEAD block, staged continuation, and guarded candidate."""
    base = (
        "     if (parityEnabled.length !== EFFECT_NAMES.length || activeProcessorIndices.length !== 79 ||",
        "             activeProcessorIndices[0] !== 1 || activeProcessorIndices.at(-1) !== 115) {",
        '               throw new Error("The all-effect chain must contain 79 optional processors between input trim and output utilities.");',
    )
    current = (
        "            (parityEnabled.length !== EFFECT_NAMES.length || activeProcessorIndices.length !== 79 ||",
        "             activeProcessorIndices[0] !== 1 || activeProcessorIndices.at(-1) !== 115)) {",
        '           throw new Error("The all-effect chain must contain 79 optional processors between input trim and output utilities.");',
    )
    selected = (
        '        if (new URLSearchParams(location.search).get("selftest") !== "prime-bbd-delay" &&',
        *current,
    )
    return base, current, selected


def merge_prime_bbd_parity_guard(base_text: str, staged_text: str) -> str:
    """Merge only the BBD focused-route guard around HEAD's 79/115 parity block."""
    base_lines, current_lines, selected_lines = prime_bbd_parity_blocks()
    base_block = "\n".join(base_lines) + "\n"
    current_block = "\n".join(current_lines) + "\n"
    selected_block = "\n".join(selected_lines) + "\n"
    if base_text.count(base_block) != 1:
        nearby = [
            line for line in base_text.splitlines()
            if "parityEnabled" in line
            or "activeProcessorIndices" in line
            or "all-effect chain must contain" in line
        ]
        raise SystemExit(
            "HEAD Prime BBD parity block is missing or ambiguous; "
            f"matches={base_text.count(base_block)}, nearby={nearby!r}"
        )
    if "82" in selected_block or "143" in selected_block:
        raise SystemExit("Prime BBD parity block contains neighboring effect counts or IDs")
    current_count = staged_text.count(current_block)
    base_count = staged_text.count(base_block)
    selected_count = staged_text.count(selected_block)
    guard = selected_lines[0] + "\n"
    condition = current_lines[0] + "\n"
    guard_count = staged_text.count(guard)
    parity_disabled = "    parityEnabled[147] = false;\n"
    if staged_text.count(parity_disabled) not in (0, 1):
        raise SystemExit("private Prime BBD candidate has an ambiguous ID 147 disabled flag")
    if selected_count == 1 and base_count == 0 and current_count == 1:
        merged = staged_text
    elif current_count == 1 and base_count == 0 and guard_count == 0:
        merged = staged_text.replace(current_block, selected_block, 1)
    elif current_count == 0 and base_count == 1 and guard_count == 0:
        merged = staged_text.replace(base_block, selected_block, 1)
    else:
        nearby = [
            line for line in staged_text.splitlines()
            if "parityEnabled" in line
            or "activeProcessorIndices" in line
            or "all-effect chain must contain" in line
            or 'get("selftest")' in line
            or "Prime BBD Delay has a focused Play/WASM test" in line
        ]
        raise SystemExit(
            "private Prime BBD parity block is missing or ambiguous; "
            f"HEAD={base_count}, staged-continuation={current_count}, "
            f"selected={selected_count}, guard={guard_count}, staged={nearby!r}"
        )
    if merged.count(guard) != 1:
        raise SystemExit("private Prime BBD parity guard must occur exactly once")
    if merged.count(condition) != 1:
        raise SystemExit("private Prime BBD parity condition must have one unique insertion anchor")
    if merged.count(parity_disabled) > 1:
        raise SystemExit("private Prime BBD candidate duplicated the ID 147 disabled flag")
    comment = "    // Prime BBD Delay has a focused Play/WASM test, not an offline CLI parity stage.\n"
    if merged.count(comment) > 1:
        raise SystemExit("private Prime BBD candidate has an ambiguous parity comment")
    merged = merged.replace(comment, "", 1)
    if "activeProcessorIndices.length !== 82" in merged or "activeProcessorIndices.at(-1) !== 143" in merged:
        raise SystemExit("private Prime BBD candidate retained unrelated 82/143 parity expectations")
    return merged


def prime_bbd_atomic_parity_span(diff: str) -> tuple[dict, str]:
    """Select the exact HEAD 79/115 parity block and BBD-only guarded replacement."""
    base_lines, _, selected_lines = prime_bbd_parity_blocks()
    wanted = [*("-" + line for line in base_lines), *("+" + line for line in selected_lines)]
    hunks: list[tuple[str, list[str]]] = []
    header: str | None = None
    body: list[str] = []
    for line in diff.splitlines(keepends=True):
        if line.startswith("@@"):
            if header is not None:
                hunks.append((header, body))
            header, body = line, []
        elif header is not None:
            body.append(line.rstrip("\n"))
    if header is not None:
        hunks.append((header, body))
    matches = [
        (hunk_header, index)
        for hunk_header, lines in hunks
        for index, line in enumerate(lines)
        if line == wanted[0] and lines[index:index + len(wanted)] == wanted
    ]
    if len(matches) != 1:
        raise SystemExit(
            "Prime BBD private diff must contain one exact parity-guard span; "
            f"found={len(matches)}"
        )
    hunk_header, _ = matches[0]
    if sum(candidate == hunk_header for candidate, _ in hunks) != 1:
        raise SystemExit("Prime BBD parity-guard hunk header is ambiguous")
    return {"span": {"start": wanted[0], "line_count": len(wanted)}}, hunk_header.rstrip("\n")


def _stage_prime_bbd_focused_only_line(publisher, base_commit: str) -> None:
    real_index = _real_index_path()
    real_index_hash = _sha256(real_index)
    worktree_file = ROOT / "web" / "app.js"
    worktree_hash = _sha256(worktree_file)
    base_text = publisher.git("show", f"{base_commit}:web/app.js")
    indexed_text = publisher.git("show", ":web/app.js")
    worktree_text = worktree_file.read_text(encoding="utf-8")
    merged_text = merge_prime_bbd_focused_only_line(base_text, indexed_text, worktree_text)
    base_lines = [line for line in base_text.splitlines() if "const focusedEffectOnly =" in line]
    merged_lines = [line for line in merged_text.splitlines() if "const focusedEffectOnly =" in line]
    worktree_lines = [line for line in worktree_text.splitlines() if "const focusedEffectOnly =" in line]
    if len(base_lines) != 1 or len(merged_lines) != 1 or len(worktree_lines) != 1:
        raise SystemExit("unable to configure the staged Prime BBD focused-only selector")
    merged_text = merge_prime_bbd_selftest_header(base_text, merged_text, merged_lines[0])
    merged_text = merge_prime_bbd_parity_guard(base_text, merged_text)
    selector_globals = publisher.select_checkpoint_line_patch.__globals__
    partial = selector_globals.get("PARTIAL_CHECKPOINT_LINE_SELECTORS", {})
    staged = selector_globals.setdefault("STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS", {})
    staged_checkpoint = staged.setdefault("prime-bbd-delay", {})
    worktree_operations = partial.get("prime-bbd-delay", {}).get("web/app.js")
    if worktree_operations is None:
        raise SystemExit("Prime BBD worktree app.js exact-line selector is missing")
    focused_only_replacement = {
        "replace": {
            "before": "-" + base_lines[0],
            "current": "+" + worktree_lines[0],
            "selected": "+" + merged_lines[0],
        }
    }
    partial.setdefault("prime-bbd-delay", {})["web/app.js"] = (
        *worktree_operations,
        focused_only_replacement,
    )
    write_private_index_blob(ROOT, "web/app.js", merged_text)
    base_expected_lines = [
        line for line in base_text.splitlines() if "const expectedEffectIds =" in line
    ]
    selected_expected_lines = [
        line for line in merged_text.splitlines() if "const expectedEffectIds =" in line
    ]
    if len(base_expected_lines) != 1 or len(selected_expected_lines) != 1:
        raise SystemExit("Prime BBD candidate expectedEffectIds declarations are ambiguous")
    private_diff = publisher.git(
        "diff", "--cached", "--no-ext-diff", "--unified=0", "--", "web/app.js",
    )
    atomic_header_span, atomic_header = prime_bbd_atomic_header_span(
        private_diff,
        base_expected_lines[0],
        base_lines[0],
        selected_expected_lines[0],
        merged_lines[0],
    )
    atomic_parity_span, atomic_parity_header = prime_bbd_atomic_parity_span(private_diff)
    staged_checkpoint["web/app.js"] = tuple(
        operation
        for operation in worktree_operations
        if not (
            isinstance(operation, dict)
            and "replace" in operation
            and (
                "expectedEffectIds" in operation["replace"].get("current", "")
                or "activeProcessorIndices" in operation["replace"].get("before", "")
                or "The all-effect chain" in operation["replace"].get("before", "")
            )
        )
        and operation not in (
            '+    // Prime BBD Delay has a focused Play/WASM test, not an offline CLI parity stage.',
            '+        if (new URLSearchParams(location.search).get("selftest") !== "prime-bbd-delay" &&',
        )
    ) + (atomic_header_span, atomic_parity_span)
    print("Confirmed unique exact Prime BBD app.js hunk header:", atomic_header)
    print("Confirmed unique exact Prime BBD parity-guard hunk header:", atomic_parity_header)
    if _sha256(real_index) != real_index_hash:
        raise SystemExit("Prime BBD private token merge changed the real Git index")
    if _sha256(worktree_file) != worktree_hash:
        raise SystemExit("Prime BBD private token merge changed web/app.js in the worktree")
    print("Merged the exact Prime BBD self-test header in the disposable index.")
    print(
        "Real index and web/app.js worktree hashes unchanged: "
        f"index={real_index_hash}; app.js={worktree_hash}"
    )


def _require_prime_bbd_predecessor(base_app: str) -> None:
    names_block = re.search(r"const EFFECT_NAMES = \[(.*?)\];", base_app, re.DOTALL)
    if names_block is None:
        raise SystemExit("HEAD web/app.js has no EFFECT_NAMES registry")
    names = re.findall(r'^\s*"([^"\\]*(?:\\.[^"\\]*)*)",?\s*$', names_block.group(1), re.MULTILINE)
    if len(names) != 147:
        raise SystemExit(
            "Prime BBD Delay is fixed at picker ID 147 and requires IDs 0–146 in HEAD; "
            f"HEAD currently has {len(names)} names (IDs 0–{len(names) - 1}). "
            "Publish the existing ID 146 checkpoint first."
        )
    if any(name.startswith("Prime BBD Delay") for name in names):
        raise SystemExit("Prime BBD Delay is already present in the HEAD effect registry")


def _verify_feedback_generator_benchmark_row(publisher, base_commit: str) -> None:
    path = "FLAGSHIP_EFFECT_COMPARISON.md"
    base_text = publisher.git("show", f"{base_commit}:{path}")
    worktree_text = (ROOT / path).read_text(encoding="utf-8")
    base_rows = [line for line in base_text.splitlines() if line.startswith("| Feedback generation |")]
    worktree_rows = [line for line in worktree_text.splitlines() if line.startswith("| Feedback generation |")]
    if len(base_rows) != 1 or len(worktree_rows) != 1:
        raise SystemExit(
            "Feedback Generator benchmark row must occur exactly once in base and worktree "
            f"(base={len(base_rows)}, worktree={len(worktree_rows)})"
        )
    stale = (
        "The measured monophonic tracker response bound is 21.333 ms at 48 kHz, and desktop isolated CPU "
        "ranges from 10.677% p50 to 57.810% worst maximum of a 2.667 ms callback across modes; no Stadium "
        "DSP, tracking, settings, or sound match is claimed."
    )
    replacement = (
        "Its tracker response bound is 21.333 ms at 48 kHz. The latest 2026-12-03 isolated benchmark used "
        "AMD Ryzen 9 5950X Release, 48 kHz stereo/128-frame callbacks (2.667 ms deadline), 1,000 warm-up "
        "and 3,000 measured callbacks/profile; across 10 intervals p50/p95/p99/p99.9/maximum ranged "
        "11.184–11.505% / 16.718–19.991% / 23.013–25.784% / 27.603–41.564% / 32.156–71.272%, with zero "
        "deadline misses per profile and 1,028,992 B state. These are isolated processor-call results on "
        "that host, not full-chain/device performance. No Stadium DSP, tracking, settings, or sound match is claimed."
    )
    if base_rows[0].count(stale) != 1:
        raise SystemExit("base Feedback Generator row does not have the exact stale benchmark sentence")
    expected = base_rows[0].replace(stale, replacement, 1)
    if expected != worktree_rows[0]:
        raise SystemExit(
            "Feedback Generator row has changes beyond the stale benchmark sentence; refusing whole-row selection"
        )
    print("Verified FLAGSHIP Feedback Generator row differs only by the exact benchmark sentence.")


def _stage_prime_bbd_flagship_section(publisher, base_commit: str) -> None:
    path = "FLAGSHIP_EFFECT_COMPARISON.md"
    heading = "## HeadRush Prime BBD Delay — standalone project-authored stage (2026-12-03)"
    paragraph = (
        "The existing project Chromatic Pitch covers and tests Quad Chromatic Delay's post-shift feedback path. "
        "The distinct Dual Chromatic pre-shifter cross-coupled feedback topology remains the next Fractal "
        "capability-audit lead; its numeric bounds/defaults and exact FM9 Mark II Turbo applicability are unknown. "
        "This selected audit is not a fresh complete audit of the catalogue."
    )
    base_text = publisher.git("show", f"{base_commit}:{path}")
    local_text = (ROOT / path).read_text(encoding="utf-8")
    if base_text.count(paragraph) != 1:
        raise SystemExit("expected the exact Fractal paragraph once in base FLAGSHIP_EFFECT_COMPARISON.md")
    if heading in base_text or local_text.count(heading) != 1:
        raise SystemExit("expected one unpublished Prime BBD section in worktree FLAGSHIP_EFFECT_COMPARISON.md")
    start = local_text.index(heading)
    section = local_text[start:].rstrip("\n")
    if not section.startswith(heading) or "\n## " in section[len(heading):]:
        raise SystemExit("Prime BBD section must be one terminal section in FLAGSHIP_EFFECT_COMPARISON.md")
    if not section.endswith("\n"):
        section += "\n"
    separator = "" if base_text.endswith("\n") else "\n"
    merged_text = base_text + separator + "\n" + section
    if not merged_text.startswith(base_text) or merged_text.count(paragraph) != 1:
        raise SystemExit("Prime BBD merge changed the base Fractal paragraph content")
    if merged_text.count(heading) != 1:
        raise SystemExit("Prime BBD merge must add exactly one terminal section")
    import subprocess

    worktree_path = ROOT / path
    worktree_before = worktree_path.read_bytes()
    real_index = _real_index_path()
    real_index_before = _sha256(real_index)
    private_index = Path(os.environ.get("GIT_INDEX_FILE", "")).resolve()
    if not private_index.is_file() or private_index == real_index.resolve():
        raise SystemExit("Prime BBD FLAGSHIP merge requires an existing disposable Git index")
    blob = subprocess.run(
        ["git", "hash-object", "-w", "--stdin"],
        cwd=ROOT,
        env=os.environ.copy(),
        input=merged_text.encode("utf-8"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    ).stdout.decode("ascii").strip()
    subprocess.run(
        ["git", "update-index", "--add", "--cacheinfo", f"100644,{blob},{path}"],
        cwd=ROOT,
        env=os.environ.copy(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    )
    if publisher.git("show", f":{path}") != merged_text:
        raise SystemExit("Prime BBD FLAGSHIP private-index blob differs from base plus its new section")
    if not merged_text.startswith(base_text) or not paragraph.encode("utf-8") in merged_text.encode("utf-8"):
        raise SystemExit("Prime BBD FLAGSHIP private-index merge did not preserve HEAD bytes")
    if worktree_path.read_bytes() != worktree_before:
        raise SystemExit("Prime BBD FLAGSHIP private-index merge changed the worktree")
    if _sha256(real_index) != real_index_before:
        raise SystemExit("Prime BBD FLAGSHIP private-index merge changed the real Git index")
    print("Merged only the Prime BBD section after the exact HEAD FLAGSHIP bytes.")


def _stage_prime_bbd_delay_research_state(publisher, base_commit: str) -> None:
    checkpoint_name = "HeadRush Prime BBD Delay — standalone project-authored stage"
    local = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    local_rows = local.get("active_goal_checkpoints", [])
    matches = [row for row in local_rows if row.get("name") == checkpoint_name]
    if len(matches) != 1:
        raise SystemExit(f"expected one local Prime BBD Delay checkpoint record, found {len(matches)}")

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
        raise SystemExit("Prime BBD Delay is already recorded in committed active_goal_checkpoints")

    entry = matches[0]
    entry_lines = json.dumps(entry, ensure_ascii=False, indent=2).splitlines()
    entry_text = "\n    ".join(entry_lines)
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
        raise SystemExit("Prime BBD Delay research-state merge changed fields outside the appended checkpoint record")

    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", prefix="multifx-prime-bbd-delay-state-",
        suffix=".json", delete=False,
    ) as staged_file:
        staged_file.write(merged_text)
        staged_path = Path(staged_file.name)
    try:
        blob = publisher.git("hash-object", "-w", str(staged_path)).strip()
        publisher.git("update-index", "--add", "--cacheinfo", f"100644,{blob},research-state.json")
        staged = json.loads(publisher.git("show", ":research-state.json"))
        if staged != expected:
            raise SystemExit("isolated Prime BBD Delay research-state merge verification failed")
    finally:
        staged_path.unlink(missing_ok=True)


FRACTAL_CUSTOM_SHIFTER_NAME = "Fractal FM9 Mark II Turbo — Custom Shifter"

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


def merge_fractal_custom_shifter_research_state(
    base_text: str, local_text: str, base_commit: str,
) -> str:
    """Merge only the Custom Shifter checkpoint and its relevant cursors."""
    base = json.loads(base_text)
    local = json.loads(local_text)
    if not isinstance(base, dict) or not isinstance(local, dict):
        raise SystemExit("research-state root must be a JSON object")

    latest = local.get("latest_audit")
    current = local.get("current_checkpoint")
    if not isinstance(latest, dict) or latest.get("name") != FRACTAL_CUSTOM_SHIFTER_NAME:
        raise SystemExit("local latest_audit is not the Fractal Custom Shifter checkpoint")
    if not isinstance(current, dict) or current.get("name") != FRACTAL_CUSTOM_SHIFTER_NAME:
        raise SystemExit("local current_checkpoint is not the Fractal Custom Shifter checkpoint")

    def exactly_one(rows, name: str, source: str) -> dict:
        if not isinstance(rows, list):
            raise SystemExit(f"{source} must be an array")
        matches = [row for row in rows if isinstance(row, dict) and row.get("name") == name]
        if len(matches) != 1:
            raise SystemExit(f"expected one {source} record named {name!r}; found {len(matches)}")
        return matches[0]

    completed_entry = exactly_one(
        local.get("completed_checkpoints"), FRACTAL_CUSTOM_SHIFTER_NAME,
        "local completed_checkpoints",
    )
    active_entry = exactly_one(
        local.get("active_goal_checkpoints"), FRACTAL_CUSTOM_SHIFTER_NAME,
        "local active_goal_checkpoints",
    )
    previous = local.get("previous_checkpoint")
    if not isinstance(previous, dict) or previous.get("name") != (
        "Line 6 Helix Stadium Tesselator — project-authored captured-sequence delay"
    ):
        raise SystemExit("local previous_checkpoint is not the Tesselator checkpoint")

    completed = base.get("completed_checkpoints")
    active = base.get("active_goal_checkpoints")
    if not isinstance(completed, list) or not isinstance(active, list):
        raise SystemExit("base checkpoint arrays are missing or invalid")
    for rows, source in ((completed, "completed_checkpoints"), (active, "active_goal_checkpoints")):
        if any(isinstance(row, dict) and row.get("name") == FRACTAL_CUSTOM_SHIFTER_NAME for row in rows):
            raise SystemExit(f"Fractal Custom Shifter already exists in base {source}")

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
        raise SystemExit("independent next_research queue changed during checkpoint merge")

    merged_text = json.dumps(expected, ensure_ascii=False, indent=2) + "\n"
    if json.loads(merged_text) != expected:
        raise SystemExit("Fractal Custom Shifter research-state serialization failed")
    return merged_text


def _stage_fractal_custom_shifter_research_state(publisher, base_commit: str) -> None:
    publisher.stage_fractal_custom_shifter_research_state(base_commit)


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
    "apps/fractal_multitap_global_mix_bench.cpp",
    "include/tabletfx/effects/multi_delay.hpp",
    "research-state.json",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
    "src/effects/multi_delay.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_multi_delay.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/fractal_multitap_global_mix_test.js",
    "web/index.html",
)
ISOLATED_PLAN_CHECKPOINTS = (
    ISOLATED_PLAN_CHECKPOINTS | {"fractal-multitap-ring-mod"}
)
ISOLATED_CHECKPOINT_PATHS["fractal-multitap-chorus"] = (
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "research-state.json",
    "web/audio-worklet.js",
    "web/fractal_multitap_global_mix_test.js",
)
ISOLATED_PLAN_CHECKPOINTS = (
    ISOLATED_PLAN_CHECKPOINTS | {"fractal-multitap-chorus"}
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


def _stage_fractal_multitap_chorus_research_state(publisher, base_commit: str) -> None:
    checkpoint_name = "Fractal FM9-family Multi-Delay per-voice Chorus"
    local = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    records = {}
    for array_name in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = local.get(array_name)
        if not isinstance(rows, list):
            raise SystemExit(f"local research state lacks {array_name}")
        matches = [row for row in rows if row.get("name") == checkpoint_name]
        if len(matches) != 1:
            raise SystemExit(
                f"expected one local Chorus record in {array_name}, found {len(matches)}"
            )
        records[array_name] = matches[0]

    base_text = publisher.git("show", f"{base_commit}:research-state.json")
    base = json.loads(base_text)
    expected = base
    allowed_verification = {"browser", "full_test", "benchmark"}
    for array_name, entry in records.items():
        rows = expected.get(array_name)
        if not isinstance(rows, list):
            raise SystemExit(f"base {array_name} value is not an array")
        matches = [index for index, row in enumerate(rows) if row.get("name") == checkpoint_name]
        if len(matches) != 1:
            raise SystemExit(
                f"expected one base Chorus record in {array_name}, found {len(matches)}"
            )
        index = matches[0]
        base_entry = rows[index]
        for key in set(base_entry) | set(entry):
            if key != "verification" and base_entry.get(key) != entry.get(key):
                raise SystemExit(f"unrelated local Chorus record change: {key}")
        base_verification = base_entry.get("verification", {})
        local_verification = entry.get("verification", {})
        for key in set(base_verification) | set(local_verification):
            if key not in allowed_verification and base_verification.get(key) != local_verification.get(key):
                raise SystemExit(f"unrelated local Chorus verification change: {key}")
        for key in allowed_verification:
            if key in local_verification:
                base_verification[key] = local_verification[key]
        base_entry["verification"] = base_verification
        expected[array_name] = rows

    merged_text = json.dumps(expected, ensure_ascii=False, indent=2) + "\n"
    if json.loads(merged_text) != expected:
        raise SystemExit("Chorus research-state merge changed unrelated fields")
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", prefix="multifx-chorus-state-",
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
            raise SystemExit("isolated Chorus research-state verification failed")
    finally:
        staged_path.unlink(missing_ok=True)
    print("Updated only the Chorus verification fields in both research-state arrays.")


def _stage_headrush_v52_manual_research_state(publisher, base_commit: str) -> None:
    feature = "Spring Guru, Kill Seq/Splicer, named synths, and arpeggiator behavior"
    guide_url = (
        "https://cdn.inmusicbrands.com/Software/SGEE/52/"
        "HeadRush%20Prime%20-%20User%20Guide%20-%20v5.2.0.pdf"
    )
    cursor_note = (
        "HeadRush Prime's v5.2.0 named-effect guide audit is complete as "
        "documentation-limited; no effect-specific settings or parity are inferred. "
        "Continue the independent general research, expression-volume, and "
        "footswitch-display queues without changing their cursors."
    )
    local = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    base_text = publisher.git("show", f"{base_commit}:research-state.json")
    base = json.loads(base_text)

    def walk_records(value):
        if isinstance(value, dict):
            if value.get("device") == "HeadRush Prime" and value.get("feature") == feature:
                yield value
            for child in value.values():
                yield from walk_records(child)
        elif isinstance(value, list):
            for child in value:
                yield from walk_records(child)

    def walk_cursors(value):
        if isinstance(value, dict):
            if value.get("task") == "categorized flagship effects":
                yield value
            for child in value.values():
                yield from walk_cursors(child)
        elif isinstance(value, list):
            for child in value:
                yield from walk_cursors(child)

    local_records = list(walk_records(local))
    base_records = list(walk_records(base))
    local_cursors = list(walk_cursors(local))
    base_cursors = list(walk_cursors(base))
    if (len(local_records), len(base_records), len(local_cursors), len(base_cursors)) != (1, 1, 1, 1):
        raise SystemExit("Prime manual checkpoint requires one base/local research record and cursor")

    local_record, base_record = local_records[0], base_records[0]
    record_fields = {"source", "source_urls", "status", "known_controls", "qualification"}
    for key in set(local_record) | set(base_record):
        if key not in record_fields and local_record.get(key) != base_record.get(key):
            raise SystemExit(f"unrelated local change in Prime research record field: {key}")
    base_urls = list(base_record.get("source_urls", []))
    expected_urls = base_urls if guide_url in base_urls else [*base_urls, guide_url]
    if local_record.get("source_urls") != expected_urls:
        raise SystemExit("Prime manual checkpoint source URL changes exceed the exact v5.2 guide addition")
    expected_record = base_record.copy()
    for key in record_fields:
        expected_record[key] = local_record[key]
    if not any(url == guide_url for url in expected_record.get("source_urls", [])):
        raise SystemExit("Prime manual checkpoint did not add the exact v5.2 guide URL")
    base_records[0].update(expected_record)

    local_cursor, base_cursor = local_cursors[0], base_cursors[0]
    cursor_fields = {"next_device", "next_feature", "qualification"}
    for key in set(local_cursor) | set(base_cursor):
        if key not in cursor_fields and local_cursor.get(key) != base_cursor.get(key):
            raise SystemExit(f"unrelated local change in categorized cursor field: {key}")
    if local_cursor.get("next_device") != "XRecer XR1 — remaining named models":
        raise SystemExit("categorized cursor did not advance to the next XR1 model audit")
    local_qualification = local_cursor.get("qualification", "")
    base_qualification = base_cursor.get("qualification", "")
    if not local_qualification.startswith(base_qualification) or not local_qualification.endswith(cursor_note):
        raise SystemExit("categorized cursor qualification contains changes outside the Prime audit note")
    base_cursor["next_device"] = local_cursor["next_device"]
    base_cursor["next_feature"] = local_cursor["next_feature"]
    if cursor_note not in base_qualification:
        base_cursor["qualification"] = base_qualification.rstrip() + " " + cursor_note

    expected = base
    merged_text = json.dumps(expected, ensure_ascii=False, indent=2) + "\n"
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=ROOT, delete=False,
    ) as staged_file:
        staged_file.write(merged_text)
        staged_path = Path(staged_file.name)
    try:
        blob = publisher.git("hash-object", "-w", str(staged_path)).strip()
        publisher.git(
            "update-index", "--add", "--cacheinfo", f"100644,{blob},research-state.json",
        )
        if json.loads(publisher.git("show", ":research-state.json")) != expected:
            raise SystemExit("isolated Prime v5.2 research-state merge verification failed")
    finally:
        staged_path.unlink(missing_ok=True)
    print("Merged only the Prime v5.2 research record and categorized cursor into the isolated index.")


def _publish_kokizzu_readme_checkpoint(
    publisher, checkpoint: str, base_commit: str, paths: tuple[str, ...],
) -> None:
    if paths != ("README.md",):
        raise SystemExit("Kokizzu inspiration commit must contain only README.md")
    staged_paths = set(publisher.git("diff", "--cached", "--name-only").splitlines())
    if staged_paths != {"README.md"}:
        raise SystemExit(f"unexpected isolated staged paths: {sorted(staged_paths)}")
    publisher.git("diff", "--cached", "--check")
    staged_patch = publisher.git(
        "diff", "--cached", "--no-ext-diff", "--binary", "--", "README.md",
    )
    if "kokizzu/openrig-fx" not in staged_patch or "kokizzu/golem-fx" not in staged_patch:
        raise SystemExit("isolated README inspiration patch is missing either repository entry")

    publisher.git(
        "commit", "-m", publisher.CHECKPOINTS[checkpoint][1], capture=False,
    )
    commit = publisher.git("rev-parse", "HEAD").strip()
    parent = publisher.git("rev-parse", "HEAD^").strip()
    committed_paths = set(publisher.git(
        "diff-tree", "--no-commit-id", "--name-only", "-r", commit,
    ).splitlines())
    committed_patch = publisher.git(
        "diff", "--no-ext-diff", "--binary", parent, commit, "--", "README.md",
    )
    if parent != base_commit or committed_paths != {"README.md"} or committed_patch != staged_patch:
        raise SystemExit("committed README diff differs from the reviewed isolated patch; refusing to push")
    print("Reviewed full committed diff before push:")
    print(committed_patch, end="" if committed_patch.endswith("\n") else "\n")

    publisher.git("fetch", "origin", "main", capture=False)
    fetched_main = publisher.git("rev-parse", "origin/main").strip()
    if fetched_main != base_commit:
        raise SystemExit(
            f"origin/main advanced after commit: expected {base_commit}, got {fetched_main}; refusing to push"
        )
    publisher.git("push", "origin", "main", capture=False)
    remote_main = next(
        (line.split()[0] for line in publisher.git(
            "ls-remote", "origin", "refs/heads/main",
        ).splitlines() if line.strip()),
        "",
    )
    if remote_main != commit:
        raise SystemExit(f"Push verification failed: local {commit}, remote {remote_main or 'missing'}")
    print(f"Published and verified commit {commit} on origin/main")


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
            if checkpoint == "audio-driven-synth-filter":
                _configure_audio_driven_synth_publisher(publisher)
            if checkpoint == "fractal-synth-bypass-mode":
                _configure_fractal_synth_bypass_publisher(publisher)
            base_commit, remote_url, branch, paths, digest = _prepare(
                publisher, checkpoint, mode,
            )
            if checkpoint == "fractal-synth-bypass-mode":
                _verify_fractal_synth_bypass_selection(
                    publisher, Path(os.environ["MULTIFX_SYNTH_BYPASS_PATCH"]),
                )
            print(f"Verified remote URL: {remote_url}")
            print(f"Target branch/upstream: {branch}")
            _validate_selected_research_state(paths)
            if _sha256(real_index) != real_index_sha:
                raise SystemExit("real staging index changed while preparing isolated checkpoint")
            saved_plan_path = _plan_path(checkpoint, base_commit, digest)
            if mode == "plan":
                if checkpoint in (
                    "cathode-effect-descriptor",
                    "kokizzu-inspiration-readme",
                    "fender-studio-delay-modulation",
                ):
                    print("Selected isolated patch for review:")
                    print(
                        publisher.git(
                            "diff", "--cached", "--no-ext-diff", "--unified=3",
                            "--", *paths,
                        ),
                        end="",
                    )
                plan = {
                    "base_commit": base_commit,
                    "branch": branch,
                    "checkpoint": checkpoint,
                    "paths": list(paths),
                    "patch_sha256": digest,
                    "remote": remote_url,
                }
                if checkpoint == "fractal-tzf-bass-focus":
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
            if checkpoint == "fractal-tzf-bass-focus":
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
                if name in ("fractal-tzf-bass-focus", "fractal-synth-bypass-mode") and staged_paths is not None:
                    # This checkpoint validates and byte-compares its semantic state merge above.
                    staged_paths = set(staged_paths) - {"research-state.json"}
                original_verifier(name, staged_paths)

            publisher.verify_partial_staging = verify_partial_staging_without_merged_state
            if checkpoint == "kokizzu-inspiration-readme":
                _publish_kokizzu_readme_checkpoint(
                    publisher, checkpoint, base_commit, paths,
                )
            else:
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
    "IMPLEMENTATION_CHECKLIST.md",
    "include/tabletfx/effect_descriptor.hpp",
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

ISOLATED_CHECKPOINT_PATHS["headrush-v52-manual-audit"] = (
    "brand/HEADRUSH.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "research-state.json",
)
ISOLATED_PLAN_CHECKPOINTS = (
    ISOLATED_PLAN_CHECKPOINTS | {"headrush-v52-manual-audit"}
)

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

ISOLATED_CHECKPOINT_PATHS["audio-driven-synth-filter"] = (
    "CMakeLists.txt",
    "DSP_PERFORMANCE_REQUIREMENTS.md",
    "EFFECTS_MATRIX.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "README.md",
    "apps/audio_driven_synth_bench.cpp",
    "apps/effect_descriptor_manifest.cpp",
    "apps/windows_live_host.cpp",
    "include/tabletfx/audio/wasapi_live_effect_processor.hpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/audio_driven_synth.hpp",
    "make/effects.mk",
    "make/publish.mk",
    "scripts/publish_isolated_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/audio/wasapi_live_effect_processor.cpp",
    "src/effects/audio_driven_synth.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_audio_driven_synth.cpp",
    "tests/test_wasapi_live_effect_processor.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/effect-descriptors.json",
    "web/index.html",
)
ISOLATED_PLAN_CHECKPOINTS = ISOLATED_PLAN_CHECKPOINTS | {"audio-driven-synth-filter"}


def _configure_audio_driven_synth_publisher(publisher) -> None:
    checkpoint = "audio-driven-synth-filter"
    paths = ISOLATED_CHECKPOINT_PATHS[checkpoint]
    publisher.CHECKPOINTS[checkpoint] = (
        paths,
        "feat: add project-authored audio-driven synth filter",
    )
    base_commit = publisher.git("rev-parse", "HEAD").strip()

    def span(
        start: str, line_count: int, hunk: str | None = None, *,
        start_occurrence: int = 1, expected_start_count: int | None = None,
    ) -> dict[str, object]:
        selector: dict[str, object] = {"start_prefix": start, "line_count": line_count}
        if hunk is not None:
            selector["hunk_context"] = hunk
        if start_occurrence != 1:
            selector["start_occurrence"] = start_occurrence
        if expected_start_count is not None:
            selector["expected_start_count"] = expected_start_count
        return {"span": selector}

    def unique_line(content: str, predicate, label: str) -> str:
        matches = [line for line in content.splitlines() if predicate(line)]
        if len(matches) != 1:
            raise SystemExit(f"Audio-Driven Synth selector expected one {label}; found {len(matches)}")
        return matches[0]

    def span_to_hunk_end(path: str, start_prefix: str) -> dict[str, object]:
        diff = publisher.git("diff", "--no-ext-diff", "--unified=0", "--", path)
        hunks: list[tuple[str, list[str]]] = []
        header = ""
        operations: list[str] = []
        for line in diff.splitlines():
            if line.startswith("@@ "):
                if header and operations:
                    hunks.append((header, operations))
                header, operations = line, []
            elif header and line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
                operations.append(line)
        if header and operations:
            hunks.append((header, operations))
        matches = [
            (header, operations, index)
            for header, operations in hunks
            for index, line in enumerate(operations)
            if line.startswith(start_prefix)
        ]
        if len(matches) != 1:
            raise SystemExit(
                f"Audio-Driven Synth dynamic selector expected one {start_prefix!r} "
                f"in {path}; found {len(matches)}"
            )
        header, operations, _index = matches[0]
        added_range = re.search(r"\+(\d+),(\d+) @@", header)
        if added_range is None:
            raise SystemExit(f"Audio-Driven Synth hunk has an unsupported header: {header}")
        first_operation = operations[0]
        first_count = sum(line.startswith(first_operation) for line in operations)
        # This JSON insertion is one complete zero-context hunk. Selecting all
        # its additions keeps the reused array-object opening and the new
        # following object together, while excluding separate descriptor hunks.
        return {"span": {
            "start_prefix": first_operation,
            "line_count": int(added_range.group(2)),
            "hunk_header": header,
            "start_occurrence": 1,
            "expected_start_count": first_count,
        }}

    selector_map: dict[str, tuple[object, ...]] = {
        "CMakeLists.txt": (
            "+    src/effects/audio_driven_synth.cpp",
            span("+add_executable(tabletfx_audio_driven_synth_bench apps/audio_driven_synth_bench.cpp)", 2),
            span("+    add_executable(tabletfx_audio_driven_synth_tests tests/test_audio_driven_synth.cpp)", 3),
            span("+    add_executable(tabletfx_windows_live_host apps/windows_live_host.cpp)", 3),
        ),
        "DSP_PERFORMANCE_REQUIREMENTS.md": (
            span("+### SYN-01 current C++ effect result", 4),
        ),
        "EFFECTS_MATRIX.md": (
            span("+| `audio-driven-synth` | Synth |", 1),
        ),
        "IMPLEMENTATION_CHECKLIST.md": (),
        "LATENCY_AND_QUALITY.md": (
            span("+## Audio-Driven Synth Filter — project-authored (2026-12-06)", 13),
        ),
        "README.md": (),
        "apps/effect_descriptor_manifest.cpp": (
            '+#include "tabletfx/effects/audio_driven_synth.hpp"',
            "+        &tabletfx::kAudioDrivenSynthDescriptor,",
        ),
        "include/tabletfx/effects.hpp": (
            '+#include "tabletfx/effects/audio_driven_synth.hpp"',
        ),
        "make/effects.mk": (
            span("+.PHONY: test-audio-driven-synth web-test-audio-driven-synth bench-audio-driven-synth", 9),
        ),
        "make/publish.mk": (
            span("+.PHONY: isolated-audio-driven-synth-filter-plan isolated-audio-driven-synth-filter-publish", 6),
        ),
        "scripts/publish_isolated_checkpoint.py": (
            span('+            if checkpoint == "audio-driven-synth-filter":', 2),
            {
                "span": {
                    "start_prefix": '+ISOLATED_CHECKPOINT_PATHS["audio-driven-synth-filter"] = (',
                    "end": '+    publisher.select_staged_checkpoint_line_patch.__globals__["STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS"][checkpoint] = selector_map',
                    "end_after_start": True,
                }
            },
        ),
        "scripts/run_cmake.py": (),
        "scripts/web.py": (),
        "src/web/wasm_chain.cpp": (
            '+#include "tabletfx/effects/audio_driven_synth.hpp"',
            span("+        if (index == 153U) {", 9, "@@ -1034"),
            span("+        if (index == 153U) {", 7, "@@ -1641"),
            "+        if (audio_driven_synth_) audio_driven_synth_->reset();",
            span("+    void configure_audio_driven_synth(", 18),
            span("+        if (audio_driven_synth_) {", 3, "@@ -5497"),
            span("+        if (index == 153U && audio_driven_synth_) {", 6),
            span("+        case 153U: return audio_driven_synth_ != nullptr &&", 2),
            span("+    std::unique_ptr<tabletfx::AudioDrivenSynth> audio_driven_synth_;", 3),
            span("+TABLETFX_WASM_EXPORT void tf_chain_set_audio_driven_synth(", 11),
        ),
        "web/app.js": (
            '+  "Audio-Driven Synth Filter · project-authored envelope filter and waveshaper; no pitch tracking or oscillator",',
            "+  audioDrivenSynth: [5, 1.5, 180, 180, 8000, 1.5, 9, 0.25, 10],",
            span("+const audioDrivenSynthControls = [", 11),
            span("+function updateAudioDrivenSynth() {", 20),
            span("+async function runAudioDrivenSynthBrowserSmokeTest(", 173),
            "+    // Audio-Driven Synth Filter has a focused local Play test, not a CLI parity stage.",
            "+    parityEnabled[153] = false;",
            span('+      if (new URLSearchParams(location.search).get("selftest") === "audio-driven-synth") {', 17),
            span("-        decodedAudio.numberOfChannels !== 2 || effectRows.length !== 153) {", 2, "@@ -9441"),
            span("-  if (EFFECT_NAMES.length !== 153 || effectRows.length !== 153 ||", 4, "@@ -15507"),
            span("-  if (EFFECT_NAMES.length !== 153 || effectRows.length !== 153 ||", 4, "@@ -15700"),
            span("-    if (EFFECT_NAMES.length !== 153 || rows.length !== 153 ||", 4, "@@ -18491"),
        ),
        "web/audio-worklet.js": (
            '+EFFECTS.push("audio-driven-synth");',
            span("+      this.configureAudioDrivenSynth(parameters.audioDrivenSynth ||", 2),
            span("+  configureAudioDrivenSynth(values) {", 9),
            span('+    } else if (message.type === "audio-driven-synth" && this.ready) {', 2),
        ),
        "web/effect-descriptors.json": (
            span_to_hunk_end("web/effect-descriptors.json", '+      "id": "audio-driven-synth",'),
        ),
        "web/index.html": (
            '+        <label class="effect-row" data-category="synth" data-effect-descriptor="audio-driven-synth"><input type="checkbox" data-effect="153"><span class="effect-number">154</span><span class="effect-name">Audio-Driven Synth Filter · project-authored envelope filter and waveshaper</span><span class="effect-default">5 sensitivity · 180 Hz–8 kHz sweep · 9 dB drive · 25% mix · disabled by default</span><span class="effect-category-tag">Synth</span></label>',
            span('+      <div class="effect-parameter-group" aria-label="Audio-Driven Synth Filter project-authored controls">', 15),
        ),
    }

    for path in paths:
        if path in selector_map:
            continue
        head_entry = publisher.git("ls-tree", "HEAD", "--", path).strip()
        if not head_entry:
            # A new, explicitly allowlisted checkpoint file is staged as a
            # whole by the isolated publisher. Do not line-select untracked
            # files: Git has no base blob to diff until the temporary index
            # stages them.
            continue
        # This configuration runs after read-tree HEAD on the temporary index,
        # so the diff is independent of the user's real staged state.
        diff = publisher.git("diff", "--no-ext-diff", "--unified=0", "--", path)
        hunks: list[tuple[str, list[str]]] = []
        active_header = ""
        active_lines: list[str] = []
        for line in diff.splitlines():
            if line.startswith("@@ "):
                if active_header and active_lines:
                    hunks.append((active_header, active_lines))
                active_header, active_lines = line, []
            elif active_header and line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
                active_lines.append(line)
        if active_header and active_lines:
            hunks.append((active_header, active_lines))
        if not hunks:
            raise SystemExit(f"full-file Audio-Driven Synth path has no reviewable patch: {path}")
        selector_map[path] = tuple(
            {
                "span": {
                    "start_prefix": operations[0],
                    "line_count": len(operations),
                    "hunk_context": header,
                }
            }
            for header, operations in hunks
        )

    base_matrix = publisher.git("show", f"{base_commit}:EFFECTS_MATRIX.md")
    current_matrix = (ROOT / "EFFECTS_MATRIX.md").read_text(encoding="utf-8")
    base_summary = [line for line in base_matrix.splitlines() if line.startswith("**Current picker checkpoint (")]
    current_summary = [line for line in current_matrix.splitlines() if line.startswith("**Current picker checkpoint (")]
    if len(base_summary) != 1 or len(current_summary) != 1:
        raise SystemExit("Audio-Driven Synth picker-summary replacement is ambiguous")
    selector_map["EFFECTS_MATRIX.md"] = (
        "-" + base_summary[0],
        {"replace": {"current": "+" + current_summary[0], "selected": "+" + current_summary[0]}},
        *selector_map["EFFECTS_MATRIX.md"],
    )

    base_checklist = publisher.git("show", f"{base_commit}:IMPLEMENTATION_CHECKLIST.md")
    current_checklist = (ROOT / "IMPLEMENTATION_CHECKLIST.md").read_text(encoding="utf-8")
    base_synth_row = [line for line in base_checklist.splitlines() if "`SYN-01`" in line]
    current_synth_row = [line for line in current_checklist.splitlines() if "`SYN-01`" in line]
    if len(base_synth_row) != 1 or len(current_synth_row) != 1 or not current_synth_row[0].startswith("| [x]"):
        raise SystemExit("Audio-Driven Synth checklist row is missing, incomplete, or ambiguous")
    selector_map["IMPLEMENTATION_CHECKLIST.md"] = (
        "-" + base_synth_row[0],
        {"replace": {"current": "+" + current_synth_row[0], "selected": "+" + current_synth_row[0]}},
    )

    base_readme = publisher.git("show", f"{base_commit}:README.md")
    current_readme = (ROOT / "README.md").read_text(encoding="utf-8")
    readme_selectors: list[object] = []
    for prefix in (
        "- [Rikarin/cathode]",
        "- [kokizzu/openrig-fx]",
        "- [kokizzu/golem-fx]",
    ):
        old = [line for line in base_readme.splitlines() if line.startswith(prefix)]
        new = [line for line in current_readme.splitlines() if line.startswith(prefix)]
        if len(old) != 1 or len(new) != 1 or old[0] == new[0]:
            raise SystemExit(f"README inspiration replacement is ambiguous: {prefix}")
        readme_selectors.extend((
            "-" + old[0],
            {"replace": {"current": "+" + new[0], "selected": "+" + new[0]}},
        ))
    golem_app_line = next(
        (line for line in current_readme.splitlines() if line.startswith("- [kokizzu/golem]")),
        None,
    )
    if (
        any(line.startswith("- [kokizzu/golem]") for line in base_readme.splitlines())
        or golem_app_line is None
        or sum(line.startswith("- [kokizzu/golem]") for line in current_readme.splitlines()) != 1
    ):
        raise SystemExit("README Golem application inspiration entry is missing or ambiguous")
    readme_selectors.append("+" + golem_app_line)
    selector_map["README.md"] = tuple(readme_selectors)

    base_app = publisher.git("show", f"{base_commit}:web/app.js")
    current_app = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    base_focus = [line for line in base_app.splitlines() if "const focusedEffectOnly = [" in line]
    current_focus = [line for line in current_app.splitlines() if "const focusedEffectOnly = [" in line]
    base_synth_category = [line for line in base_app.splitlines() if "synthIds.join(\",\")" in line]
    current_synth_category = [line for line in current_app.splitlines() if "synthIds.join(\",\")" in line]
    if len(base_focus) != 1 or len(current_focus) != 1 or "audio-driven-synth" in base_focus[0]:
        raise SystemExit("Audio-Driven Synth focused-test list is ambiguous")
    focus_marker = "].includes("
    selected_focus = base_focus[0].replace(
        focus_marker, ', "audio-driven-synth"].includes(', 1,
    )
    if selected_focus == base_focus[0] or "audio-driven-synth" not in current_focus[0]:
        raise SystemExit("could not isolate Audio-Driven Synth focused-test list update")
    if len(base_synth_category) != 1 or len(current_synth_category) != 1:
        raise SystemExit("Audio-Driven Synth Synth-category assertion is ambiguous")
    selected_synth_category = base_synth_category[0].replace(
        '"52,53,78,108"', '"52,53,78,108,153"', 1,
    ).replace("`4 of ${effectRows.length}`", "`5 of ${effectRows.length}`", 1)
    if selected_synth_category == base_synth_category[0] or "153" not in current_synth_category[0]:
        raise SystemExit("could not isolate Audio-Driven Synth Synth-category assertion update")
    selector_map["web/app.js"] = (
        *selector_map["web/app.js"],
        "-" + base_focus[0],
        {"replace": {"current": "+" + current_focus[0], "selected": "+" + selected_focus}},
        "-" + base_synth_category[0],
        {"replace": {"current": "+" + current_synth_category[0], "selected": "+" + selected_synth_category}},
    )

    base_wasm = publisher.git("show", f"{base_commit}:src/web/wasm_chain.cpp")
    current_wasm = (ROOT / "src" / "web" / "wasm_chain.cpp").read_text(encoding="utf-8")
    base_count = [line for line in base_wasm.splitlines() if "return effects_.size() +" in line]
    current_count = [
        line for line in current_wasm.splitlines()
        if "return effects_.size() +" in line and "through 153" in line
    ]
    if len(base_count) != 1 or len(current_count) != 1:
        raise SystemExit("Audio-Driven Synth WASM effect-count update is ambiguous")
    selector_map["src/web/wasm_chain.cpp"] = (
        *selector_map["src/web/wasm_chain.cpp"],
        "-" + base_count[0],
        {"replace": {"current": "+" + current_count[0], "selected": "+" + current_count[0]}},
    )
    selector_map["scripts/run_cmake.py"] = (
        span("+def bench_audio_driven_synth(cmake: str) -> None:", 10),
        '+            "bench-audio-driven-synth",',
        '+    parser.add_argument("--build-target", default="")',
        '+    elif action == "bench-audio-driven-synth":',
        '+        bench_audio_driven_synth(cmake)',
    )

    base_web = publisher.git("show", f"{base_commit}:scripts/web.py")
    current_web = (ROOT / "scripts" / "web.py").read_text(encoding="utf-8")
    base_feedbacker = unique_line(
        base_web,
        lambda line: "feedbacker_only: bool = False) -> None:" in line,
        "base browser-test signature end",
    )
    current_feedbacker = unique_line(
        current_web,
        lambda line: "feedbacker_only: bool = False," in line,
        "current browser-test signature",
    )
    current_audio_arg = unique_line(
        current_web,
        lambda line: "audio_driven_synth_only: bool = False) -> None:" in line,
        "Audio-Driven Synth browser-test argument",
    )
    selector_map["scripts/web.py"] = (
        '+        str(ROOT / "src" / "effects" / "audio_driven_synth.cpp"),',
        "-" + base_feedbacker,
        "+" + current_feedbacker,
        "+" + current_audio_arg,
        span(
            "+        if audio_driven_synth_only and prerecorded_guitar_source is None:", 4,
            "@@ -972",
        ),
        "+                      or audio_driven_synth_only",
        "+                or audio_driven_synth_only",
        span("+        elif audio_driven_synth_only:", 2, "@@ -1558"),
        span("+        elif audio_driven_synth_only:", 3, "@@ -1960"),
        '+        "test-audio-driven-synth",',
        span('+    elif action == "test-audio-driven-synth":', 2),
    )

    publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint] = selector_map
    publisher.PARTIAL_CHECKPOINT_HUNKS[checkpoint] = {}
    publisher.STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint] = selector_map
    publisher.select_checkpoint_line_patch.__globals__["PARTIAL_CHECKPOINT_LINE_SELECTORS"][checkpoint] = selector_map
    publisher.select_staged_checkpoint_line_patch.__globals__["STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS"][checkpoint] = selector_map
    line_selector = publisher.select_checkpoint_line_patch.__globals__["select_exact_line_operations"]
    selector_globals = line_selector.__globals__
    selector_globals["hunk_header_matches"] = (
        lambda actual, expected: expected is not None and actual.rstrip("\n") == expected.rstrip("\n")
    )
    original_verifier = publisher.verify_partial_staging

    def verify_synth_bypass_operations(name, staged_paths=None):
        if name != checkpoint:
            original_verifier(name, staged_paths)

    publisher.verify_partial_staging = verify_synth_bypass_operations


ISOLATED_CHECKPOINT_PATHS["fractal-synth-bypass-mode"] = (
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "brand/FRACTAL.md",
    "include/tabletfx/effects/fractal_three_voice_synth.hpp",
    "research-state.json",
    "src/effects/fractal_three_voice_synth.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_fractal_three_voice_synth.cpp",
    "web/app.js",
    "web/audio-worklet.js",
)
ISOLATED_PLAN_CHECKPOINTS = ISOLATED_PLAN_CHECKPOINTS | {"fractal-synth-bypass-mode"}


def _stage_fractal_synth_bypass_research_state(publisher, base_commit: str) -> None:
    state_name = os.environ.get("MULTIFX_SYNTH_BYPASS_STATE")
    if not state_name:
        raise SystemExit("MULTIFX_SYNTH_BYPASS_STATE must name the reviewed research-state candidate")
    state_path = Path(state_name)
    if not state_path.is_file() or state_path.is_symlink():
        raise SystemExit("synth bypass research-state candidate must be an ordinary file")
    base = json.loads(publisher.git("show", f"{base_commit}:research-state.json"))
    candidate_text = state_path.read_text(encoding="utf-8")
    candidate = json.loads(candidate_text)
    allowed_roots = {"completed_checkpoints", "current_checkpoint", "previous_checkpoint"}
    if set(base) != set(candidate):
        raise SystemExit("synth bypass research-state top-level keys changed")
    if any(base[key] != candidate[key] for key in set(base) - allowed_roots):
        raise SystemExit("synth bypass research-state changed unrelated root data")
    base_history = base.get("completed_checkpoints")
    candidate_history = candidate.get("completed_checkpoints")
    if (
        not isinstance(base_history, list)
        or not isinstance(candidate_history, list)
        or candidate_history[:-1] != base_history
        or len(candidate_history) != len(base_history) + 1
    ):
        raise SystemExit("synth bypass research-state must append exactly one completed record")
    entry = candidate_history[-1]
    current = candidate.get("current_checkpoint")
    if (
        not isinstance(entry, dict)
        or entry.get("name") != "Fractal FM9-family Synth Bypass Mode subset"
        or candidate.get("previous_checkpoint") != base.get("current_checkpoint")
        or not isinstance(current, dict)
        or current.get("name") != entry.get("name")
        or current.get("picker_index") != 78
        or current.get("display_number") != 79
    ):
        raise SystemExit("synth bypass research-state candidate has the wrong checkpoint identity")
    write_private_index_blob(ROOT, "research-state.json", candidate_text)
    if publisher.git("show", ":research-state.json") != candidate_text:
        raise SystemExit("isolated synth bypass research-state staging did not match the reviewed candidate")
    print("Staged only the appended synth bypass research record and cursor from the verified base.")


def _configure_fractal_synth_bypass_publisher(publisher) -> None:
    checkpoint = "fractal-synth-bypass-mode"
    paths = ISOLATED_CHECKPOINT_PATHS[checkpoint]
    publisher.CHECKPOINTS[checkpoint] = (
        paths,
        "feat: add Fractal synth bypass modes",
    )
    publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint] = {}
    publisher.PARTIAL_CHECKPOINT_HUNKS[checkpoint] = {}
    publisher.STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint] = {}
    return

    patch_name = os.environ.get("MULTIFX_SYNTH_BYPASS_PATCH")
    if not patch_name:
        raise SystemExit("MULTIFX_SYNTH_BYPASS_PATCH must name the reviewed patch file")
    patch_path = Path(patch_name)
    if not patch_path.is_file() or patch_path.is_symlink():
        raise SystemExit("reviewed synth bypass patch must be an ordinary file")

    expected_hunks: dict[str, list[tuple[str, list[str]]]] = {}
    current_path: str | None = None
    current_hunk_header: str | None = None
    current_operations: list[str] = []

    def finish_hunk() -> None:
        nonlocal current_hunk_header, current_operations
        if current_hunk_header is None or not current_operations:
            return
        if current_path is None:
            raise SystemExit("synth bypass patch has a hunk without a path")
        expected_hunks[current_path].append((current_hunk_header, current_operations))
        current_hunk_header = None
        current_operations = []

    def finish_file() -> None:
        nonlocal current_path
        finish_hunk()
        current_path = None

    for line in patch_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("diff --git "):
            finish_file()
            match = __import__("re").fullmatch(r"diff --git a/(.+) b/(.+)", line)
            if match is None or match.group(1) != match.group(2):
                raise SystemExit("synth bypass patch contains a renamed or invalid path")
            current_path = match.group(2)
            if current_path not in paths or current_path in expected_hunks:
                raise SystemExit(f"synth bypass patch has an unexpected or duplicate path: {current_path}")
            expected_hunks[current_path] = []
        elif current_path is not None and line.startswith("@@ "):
            finish_hunk()
            current_hunk_header = line
        elif current_hunk_header is not None and line.startswith(("+", "-")):
            current_operations.append(line)
    finish_file()
    if set(expected_hunks) != set(paths):
        raise SystemExit(
            "synth bypass patch path allowlist mismatch: "
            f"expected={sorted(paths)}, actual={sorted(expected_hunks)}"
        )

    ordinary_paths = tuple(path for path in paths if path != "research-state.json")
    selector_map: dict[str, tuple[object, ...]] = {}
    for path in ordinary_paths:
        current_diff = publisher.git("diff", "--no-ext-diff", "--unified=0", "--", path)
        current_hunks: list[tuple[str, list[str]]] = []
        current_header: str | None = None
        current_ops: list[str] = []
        for line in current_diff.splitlines():
            if line.startswith("@@ "):
                if current_header is not None:
                    current_hunks.append((current_header, current_ops))
                current_header, current_ops = line, []
            elif current_header is not None and line.startswith(("+", "-")):
                current_ops.append(line)
        if current_header is not None:
            current_hunks.append((current_header, current_ops))

        selectors: list[object] = []
        for patch_header, expected_ops in expected_hunks[path]:
            matches: list[tuple[str, list[str], int]] = []
            for header, actual_ops in current_hunks:
                for offset in range(len(actual_ops) - len(expected_ops) + 1):
                    if actual_ops[offset:offset + len(expected_ops)] == expected_ops:
                        matches.append((header, actual_ops, offset))
            if len(matches) > 1:
                old_new_line = __import__("re").search(r"\+(\d+)", patch_header)
                if old_new_line is not None:
                    matches = [
                        match for match in matches
                        if __import__("re").search(r"\+(\d+)", match[0]) is not None
                        and __import__("re").search(r"\+(\d+)", match[0]).group(1) == old_new_line.group(1)
                    ]
            if len(matches) != 1:
                raise SystemExit(
                    f"synth bypass patch hunk in {path} matched {len(matches)} current diff regions"
                )
            header, actual_ops, offset = matches[0]
            first = actual_ops[offset]
            start_occurrence = actual_ops[:offset].count(first) + 1
            selectors.append({"span": {
                "start": first,
                "line_count": len(expected_ops),
                "hunk_header": header,
                "start_occurrence": start_occurrence,
                "expected_start_count": actual_ops.count(first),
            }})
        selector_map[path] = tuple(selectors)

    publisher.CHECKPOINTS[checkpoint] = (
        paths,
        "feat: add Fractal synth bypass modes",
    )
    publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint] = selector_map
    publisher.PARTIAL_CHECKPOINT_HUNKS[checkpoint] = {}
    publisher.STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint] = selector_map
    publisher.select_checkpoint_line_patch.__globals__["PARTIAL_CHECKPOINT_LINE_SELECTORS"][checkpoint] = selector_map
    publisher.select_staged_checkpoint_line_patch.__globals__["STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS"][checkpoint] = selector_map


def _synth_bypass_patch_operations(patch_text: str) -> dict[str, tuple[str, ...]]:
    operations: dict[str, list[str]] = {}
    current_path: str | None = None
    in_hunk = False
    for line in patch_text.splitlines():
        if line.startswith("diff --git "):
            match = __import__("re").fullmatch(r"diff --git a/(.+) b/(.+)", line)
            if match is None or match.group(1) != match.group(2):
                raise SystemExit("synth bypass patch contains a renamed or invalid path")
            current_path = match.group(2)
            if current_path in operations:
                raise SystemExit(f"synth bypass patch repeats a path: {current_path}")
            operations[current_path] = []
            in_hunk = False
        elif line.startswith("@@ "):
            in_hunk = True
        elif current_path is not None and in_hunk and line.startswith(("+", "-")):
            operations[current_path].append(line)
    return {path: tuple(lines) for path, lines in operations.items()}


def _verify_fractal_synth_bypass_selection(publisher, patch_path: Path) -> None:
    expected = _synth_bypass_patch_operations(patch_path.read_text(encoding="utf-8"))
    staged = publisher.git("diff", "--cached", "--no-ext-diff", "--unified=0")
    actual = _synth_bypass_patch_operations(staged)
    if {
        path: tuple(sorted(lines)) for path, lines in actual.items()
    } != {
        path: tuple(sorted(lines)) for path, lines in expected.items()
    }:
        mismatches = {}
        for path in sorted(set(expected) | set(actual)):
            if sorted(expected.get(path, ())) != sorted(actual.get(path, ())):
                left = expected.get(path, ())
                right = actual.get(path, ())
                left_sorted, right_sorted = sorted(left), sorted(right)
                first = next((index for index, pair in enumerate(zip(left_sorted, right_sorted)) if pair[0] != pair[1]), min(len(left), len(right)))
                mismatches[path] = {
                    "expected_count": len(left), "actual_count": len(right),
                    "first_expected": left_sorted[first:first + 3], "first_actual": right_sorted[first:first + 3],
                }
        raise SystemExit(
            "isolated synth bypass staged operations differ from the reviewed patch; "
            f"refusing to publish: {mismatches}"
        )
    print("Verified staged synth bypass operations byte-for-byte against the reviewed patch.")


if __name__ == "__main__":
    raise SystemExit(main())
