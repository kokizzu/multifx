#!/usr/bin/env python3
"""Create a Poly Sustain-only review patch without touching the real index."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


ROOT = Path(os.environ.get(
    "POLY_SUSTAIN_REPO_ROOT", Path(__file__).resolve().parents[1],
)).resolve()
CHECKPOINT_NAME = "Line 6 Helix Stadium XL — Poly Sustain-inspired hold validation"
COMMIT_MESSAGE = "feat: verify project-authored Poly Sustain hold"
PATHS = (
    "apps/poly_sustain_bench.cpp",
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "include/tabletfx/effects/poly_sustain.hpp",
    "make/effects.mk",
    "make/publish.mk",
    "research-state.json",
    "scripts/poly_sustain_isolated.py",
    "scripts/run_cmake.py",
    "scripts/test_poly_sustain_isolated.py",
    "tests/test_poly_sustain.cpp",
)
WHOLE_PATHS = {
    "apps/poly_sustain_bench.cpp",
    "scripts/poly_sustain_isolated.py",
    "scripts/test_poly_sustain_isolated.py",
    "tests/test_poly_sustain.cpp",
}
SELECTORS = {
    "CMakeLists.txt": (
        "+add_executable(tabletfx_poly_sustain_bench apps/poly_sustain_bench.cpp)",
        "+target_link_libraries(tabletfx_poly_sustain_bench PRIVATE tabletfx_core)",
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {
            "span": {
                "start": "+## Line 6 Helix Stadium Poly Sustain — project-authored chord hold (2026-12-02)",
                "end": "+Sources establish the effect family and control roles, not the current Stadium implementation details or the project's sound quality. Human listening, physical-device behavior, installed firmware, latency/tracking quality and target-device performance remain open.",
                "end_after_start": True,
            }
        },
        "+| Sustain / freeze | [x] The existing project Poly Sustain uses a bounded loop at Delay ID 91. Focused native lifecycle/allocation/partition tests, local guitar-DI browser Play, Windows MinGW cross-build, and phase benchmarks pass. State is 552,816 B native / 548,132 B WASM after a 57,344 B scratch-buffer reduction; dry-path added latency is zero. Wet shifter latency and callback percentiles are recorded in `LATENCY_AND_QUALITY.md`. No Line 6 DSP or sound parity is claimed. | [?] The selected post-guide model records do not establish sustained-chord behavior or controls. | — No sustain/freeze entry in this selected audit. | — No sustain/freeze entry in this selected audit. | [?] The selected AXOM sources do not establish a named sustain/freeze model. | [?] The selected XR1 sources do not establish a named sustain/freeze model. |",
    ),
    "EFFECTS_MATRIX.md": (
        {
            "replace": {
                "before": "-**Current Line 6 Poly Sustain checkpoint (2026-11-23):** The Stadium model catalogue calls Poly Sustain a mono, polyphonic, DSP-intensive Delay model introduced in Stadium 1.0. Stadium's current dynamic manual limits Poly/high-DSP models to two per preset and one per primary path. Older Helix 3.0/3.10 notes provide control roles, not Stadium ranges/defaults: Interval, Attack, Decay, Mod Freq/Depth, FX Level, RandDpth/RandSpeed, Level, Auto EQ, and Normal/Dry Kill/Mute All. TabletFX adds a project-authored hold at picker index 91 using an 80 ms bounded time-domain capture and its existing polyphonic shifter. Project controls and values are independent; modulation/random controls, Auto EQ, and Line 6 spectral/DSP/sound parity are absent. Native tests, the 94-row picker, 71-stage browser/native comparison, and local prerecorded guitar Play smoke pass. Listening and device checks remain open. Sources: [Stadium model catalogue](https://line6.com/helix-stadium-models/), [current Stadium manual](https://manuals.line6.com/en/helix-stadium/live), [older Helix 3.0 notes](https://line6.com/support/page/kb/effects-controllers/helix/helix-30-release-notes-r934/).",
                "current": "+**Current Line 6 Stadium Poly Sustain checkpoint (2026-12-02):** The model catalogue classifies Poly Sustain as a mono, polyphonic, DSP-intensive Delay first available in Stadium firmware 1.0. The 2026-08-17 blog names Attack and Decay and shows 222 ms / 2 s as examples, not ranges/defaults. The checked live manual publishes no Poly Sustain table, trigger method, input-note polyphony, or latency guarantee; installed firmware is unknown. Older Helix 3.0/3.10 parameter names are not treated as Stadium controls. TabletFX's project-authored hold is Delay picker ID 91 in the current 144-entry picker, with an 80 ms capture and existing polyphonic shifter; its ±12-semitone interval, Attack 0–2,000 ms, Decay 0–10,000 ms, levels, and Normal / Dry Kill / Mute All are project choices. Native lifecycle/allocation/partition tests, local-DI browser/WASM capture/hold/release/reset, Windows MinGW cross-build, and phase benchmark pass. State is 552,816 B native / 548,132 B WASM after a 57,344 B scratch-memory reduction. Dry path adds 0 fixed frames; the wet shifter reports 256 frames / 5.333 ms, while impulse first-nonzero / peak are 196 / 512 frames and do not establish whole-effect wet onset. No Line 6 DSP/settings/sound parity is claimed; human listening and device checks remain open. Sources: [Stadium model catalogue](https://line6.com/helix-stadium-models/), [Attack/Decay demonstration](https://blog.line6.com/2026/08/17/perfect-practice-with-helix-stadium-part-2-creating-drones-and-harmony-beds/), [current Stadium manual](https://manuals.line6.com/en/helix-stadium/live/effect-blocks), [v1.4 release notes](https://kb.line6.com/helix-stadium-1-4-release-notes), [older Helix 3.0 notes](https://line6.com/support/page/kb/effects-controllers/helix/helix-30-release-notes-r934/).",
                "selected": "+**Current Line 6 Stadium Poly Sustain checkpoint (2026-12-02):** The model catalogue classifies Poly Sustain as a mono, polyphonic, DSP-intensive Delay first available in Stadium firmware 1.0. The 2026-08-17 blog names Attack and Decay and shows 222 ms / 2 s as examples, not ranges/defaults. The checked live manual publishes no Poly Sustain table, trigger method, input-note polyphony, or latency guarantee; installed firmware is unknown. Older Helix 3.0/3.10 parameter names are not treated as Stadium controls. TabletFX's project-authored hold is Delay picker ID 91 in the current 144-entry picker, with an 80 ms capture and existing polyphonic shifter; its ±12-semitone interval, Attack 0–2,000 ms, Decay 0–10,000 ms, levels, and Normal / Dry Kill / Mute All are project choices. Native lifecycle/allocation/partition tests, local-DI browser/WASM capture/hold/release/reset, Windows MinGW cross-build, and phase benchmark pass. State is 552,816 B native / 548,132 B WASM after a 57,344 B scratch-memory reduction. Dry path adds 0 fixed frames; the wet shifter reports 256 frames / 5.333 ms, while impulse first-nonzero / peak are 196 / 512 frames and do not establish whole-effect wet onset. No Line 6 DSP/settings/sound parity is claimed; human listening and device checks remain open. Sources: [Stadium model catalogue](https://line6.com/helix-stadium-models/), [Attack/Decay demonstration](https://blog.line6.com/2026/08/17/perfect-practice-with-helix-stadium-part-2-creating-drones-and-harmony-beds/), [current Stadium manual](https://manuals.line6.com/en/helix-stadium/live/effect-blocks), [v1.4 release notes](https://kb.line6.com/helix-stadium-1-4-release-notes), [older Helix 3.0 notes](https://line6.com/support/page/kb/effects-controllers/helix/helix-30-release-notes-r934/)."
            }
        },
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {
            "replace": {
                "before": "-- [~] **Line 6 Helix Stadium XL — Delay / Poly Sustain.** A project-authored hold now occupies Delay picker index 91 and passes native and prerecorded-browser playback checks. It reuses an 80 ms time-domain loop and the project pitch shifter; project interval, attack, decay, level, and operation controls are not Line 6 values or DSP parity. Stadium-specific numeric ranges/defaults, Mod Freq/Depth, RandDpth/RandSpeed, Auto EQ, and spectral processing remain open. Poly Detune has a separate project-authored Modulation row at index 109; exact Line 6 controls and behavior remain undocumented.",
                "current": "+- [~] **Line 6 Helix Stadium XL — Delay / Poly Sustain.** The default-disabled project-authored hold at Delay picker ID 91 passes native and local-DI browser/WASM lifecycle checks for capture, silent-input hold, bypass decay, reset, bounded output, zero callback allocations, and bit-exact large-buffer partitioning. A scratch-chunk cap change reduced native/WASM effect memory from 610,160 / 605,476 B to 552,816 / 548,132 B. The dry branch adds 0 fixed frames; the wet shifter reports 256 frames / 5.333 ms, while an impulse probe's first nonzero and peak occur at 196 and 512 frames, respectively, so whole-effect wet onset is not a single fixed number. Desktop callback percentiles for capture, hold, and release at default and maximum project bounds are recorded in `LATENCY_AND_QUALITY.md`; all profiles completed without deadline misses. Project controls and the 80 ms time-domain loop are not Stadium settings or spectral DSP parity. Stadium-specific ranges/defaults, Mod Freq/Depth, RandDpth/RandSpeed, Auto EQ, human listening and target-device behavior remain open. Poly Detune remains a separate project-authored Modulation row at ID 109; exact Line 6 controls remain undocumented.",
                "selected": "+- [~] **Line 6 Helix Stadium XL — Delay / Poly Sustain.** The default-disabled project-authored hold at Delay picker ID 91 passes native and local-DI browser/WASM lifecycle checks for capture, silent-input hold, bypass decay, reset, bounded output, zero callback allocations, and bit-exact large-buffer partitioning. A scratch-chunk cap change reduced native/WASM effect memory from 610,160 / 605,476 B to 552,816 / 548,132 B. The dry branch adds 0 fixed frames; the wet shifter reports 256 frames / 5.333 ms, while an impulse probe's first nonzero and peak occur at 196 and 512 frames, respectively, so whole-effect wet onset is not a single fixed number. Desktop callback percentiles for capture, hold, and release at default and maximum project bounds are recorded in `LATENCY_AND_QUALITY.md`; all profiles completed without deadline misses. Project controls and the 80 ms time-domain loop are not Stadium settings or spectral DSP parity. Stadium-specific ranges/defaults, Mod Freq/Depth, RandDpth/RandSpeed, Auto EQ, human listening and target-device behavior remain open. Poly Detune remains a separate project-authored Modulation row at ID 109; exact Line 6 controls remain undocumented."
            }
        },
    ),
    "LATENCY_AND_QUALITY.md": (
        {
            "span": {
                "start": "+## Line 6 Helix Stadium Poly Sustain-inspired hold — project-authored (2026-12-02)",
                "end": "+Each event/profile reports 552,816 B native state. An earlier run recorded a 62.56% maximum-bound silent-hold callback while p99.9 was 19.73%; this run's maximum was 22.73%. Host timing maxima vary and the cause is unverified; neither run missed a deadline. The previously reported 18.03% maximum came from steady active-hold timing, not capture. These desktop timings do not predict Android, Linux, or Windows target-device behavior. Windows MinGW shared-core/offline-renderer/benchmark cross-build passed; native Windows UI/audio-device runtime and physical Stadium listening remain untested.",
                "end_after_start": True,
            }
        },
    ),
    "include/tabletfx/effects/poly_sustain.hpp": (
        "+    // Small fixed scratch chunk; larger host buffers are processed in pieces.",
        "-    static constexpr std::size_t kMaximumFrames = 8192U;",
        "+    static constexpr std::size_t kMaximumFrames = 1024U;",
    ),
    "make/effects.mk": (
        {
            "span": {
                "start": "+.PHONY: web-test-poly-sustain web-smoke-poly-sustain bench-poly-sustain",
                "line_count": 10,
            }
        },
    ),
    "make/publish.mk": (
        {
            "span": {
                "start": "+.PHONY: isolated-poly-sustain-plan isolated-poly-sustain-publish test-poly-sustain-isolated-publisher",
                "end": "+\t$(PYTHON) scripts/test_poly_sustain_isolated.py",
                "end_after_start": True,
            }
        },
    ),
    "scripts/run_cmake.py": (
        "+    elif action == \"bench-poly-sustain\":",
        "+        bench_poly_sustain(cmake)",
        {
            "span": {
                "start": "+def bench_poly_sustain(cmake: str) -> None:",
                "end": "+    run([str(executable)])",
                "end_after_start": True,
            }
        },
    ),
}


def select_exact_line_operations(
    diff: str, operations: tuple[str | dict[str, object], ...]
) -> str:
    """Select this checkpoint's exact added/deleted lines and bounded spans.

    This intentionally implements only the selector forms used by
    ``SELECTORS`` below: exact diff lines, marker or line-count spans, and one
    adjacent-line replacement. It does not import the shared selector module.
    """
    if not operations:
        raise ValueError("line selector has no operations")
    header: list[str] = []
    hunks: list[tuple[str, list[str]]] = []
    current_header: str | None = None
    current_body: list[str] = []
    for line in diff.splitlines(keepends=True):
        if line.startswith("@@"):
            if current_header is not None:
                hunks.append((current_header, current_body))
            current_header, current_body = line, []
        elif current_header is None:
            header.append(line)
        else:
            current_body.append(line)
    if current_header is not None:
        hunks.append((current_header, current_body))
    if not hunks:
        raise ValueError("diff contains no change hunks")

    selected: set[tuple[int, int]] = set()
    replacements: dict[tuple[int, int], str] = {}

    def matches(operation: str) -> list[tuple[int, int]]:
        return [
            (hunk_index, line_index)
            for hunk_index, (_, body) in enumerate(hunks)
            for line_index, line in enumerate(body)
            if line.rstrip("\n") == operation
        ]

    def mark(coordinates: list[tuple[int, int]]) -> None:
        for hunk_index, line_index in coordinates:
            line = hunks[hunk_index][1][line_index]
            if not line.startswith(("+", "-")) or line.startswith(("+++", "---")):
                raise ValueError("selector includes a non-change diff line")
            if (hunk_index, line_index) in selected:
                raise ValueError("selector operations overlap")
            selected.add((hunk_index, line_index))

    for operation in operations:
        if isinstance(operation, str):
            found = matches(operation)
            if len(found) != 1:
                raise ValueError(
                    f"exact operation must occur once; operation={operation!r}, found={len(found)}"
                )
            mark(found)
            continue
        if not isinstance(operation, dict) or len(operation) != 1:
            raise ValueError("unsupported exact selector operation")
        if "replace" in operation:
            replacement = operation["replace"]
            if not isinstance(replacement, dict):
                raise ValueError("replacement selector must be an object")
            current = replacement.get("current")
            selected_line = replacement.get("selected")
            before = replacement.get("before")
            if not isinstance(current, str) or not current.startswith("+"):
                raise ValueError("replacement current line must be an added line")
            if not isinstance(selected_line, str) or not selected_line.startswith("+"):
                raise ValueError("replacement selected line must be an added line")
            current_matches = matches(current)
            if len(current_matches) != 1:
                raise ValueError(f"replacement current line must occur once; found={len(current_matches)}")
            coords = list(current_matches)
            if before is not None:
                if not isinstance(before, str) or not before.startswith("-"):
                    raise ValueError("replacement before line must be a deleted line")
                before_matches = matches(before)
                if len(before_matches) != 1:
                    raise ValueError(f"replacement before line must occur once; found={len(before_matches)}")
                if before_matches[0][0] != current_matches[0][0] or abs(before_matches[0][1] - current_matches[0][1]) != 1:
                    raise ValueError("replacement lines must be adjacent in one hunk")
                coords.extend(before_matches)
            mark(coords)
            replacements[current_matches[0]] = selected_line
            continue
        if "span" in operation:
            span = operation["span"]
            if not isinstance(span, dict):
                raise ValueError("span selector must be an object")
            start = span.get("start")
            if not isinstance(start, str) or not start.startswith(("+", "-")):
                raise ValueError("span requires an exact added/deleted start line")
            start_matches = matches(start)
            if len(start_matches) != 1:
                raise ValueError(f"span start marker must occur once; found={len(start_matches)}")
            start_hunk, start_index = start_matches[0]
            if "line_count" in span:
                count = span["line_count"]
                if not isinstance(count, int) or count < 1:
                    raise ValueError("span line_count must be positive")
                end_index = start_index + count - 1
            else:
                end = span.get("end")
                if not isinstance(end, str) or not end.startswith(("+", "-")):
                    raise ValueError("span requires an exact added/deleted end line")
                end_matches = matches(end)
                after = bool(span.get("end_after_start", False))
                if after:
                    following = [coord for coord in end_matches if coord[0] == start_hunk and coord[1] > start_index]
                    if not following:
                        raise ValueError("span end marker missing after start")
                    end_hunk, end_index = following[0]
                else:
                    if len(end_matches) != 1:
                        raise ValueError(f"span end marker must occur once; found={len(end_matches)}")
                    end_hunk, end_index = end_matches[0]
                if end_hunk != start_hunk or end_index < start_index:
                    raise ValueError("span markers must be ordered in one hunk")
            body = hunks[start_hunk][1]
            if end_index >= len(body):
                raise ValueError("span extends beyond its hunk")
            mark([(start_hunk, index) for index in range(start_index, end_index + 1)])
            continue
        raise ValueError("unsupported exact selector operation")

    selected_hunks: list[str] = []
    selected_line_delta = 0
    hunk_pattern = re.compile(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@(.*)$")

    def format_range(start: int, count: int) -> str:
        return str(start) if count == 1 else f"{start},{count}"

    for hunk_index, (hunk_header, body) in enumerate(hunks):
        match = hunk_pattern.match(hunk_header.rstrip("\n"))
        if match is None:
            raise ValueError("cannot parse unified diff hunk header")
        old_cursor, new_cursor, suffix = int(match.group(1)), int(match.group(2)), match.group(3)
        groups: list[tuple[int, int, list[str], int, int]] = []
        group_lines: list[str] = []
        group_old_start = 0
        group_delta_before = 0
        group_first_sign = ""
        group_deleted = 0
        group_added = 0

        def flush_group() -> None:
            nonlocal group_lines, group_deleted, group_added, group_first_sign
            if group_lines:
                if group_first_sign == "+":
                    group_new_start = group_old_start + group_delta_before + 1
                else:
                    group_new_start = group_old_start + group_delta_before - (0 if group_added else 1)
                groups.append((group_old_start, group_new_start, group_lines, group_deleted, group_added))
            group_lines = []
            group_deleted = group_added = 0
            group_first_sign = ""

        for line_index, line in enumerate(body):
            if line.startswith("\\"):
                if group_lines:
                    group_lines.append(line)
                continue
            is_added = line.startswith("+") and not line.startswith("+++")
            is_deleted = line.startswith("-") and not line.startswith("---")
            if is_added or is_deleted:
                coordinate = (hunk_index, line_index)
                if coordinate in selected:
                    if not group_lines:
                        group_old_start = old_cursor
                        group_delta_before = selected_line_delta
                        group_first_sign = "+" if is_added else "-"
                    chosen_line = replacements.get(coordinate, line)
                    if line.endswith("\n") and not chosen_line.endswith("\n"):
                        chosen_line += "\n"
                    group_lines.append(chosen_line)
                    if is_added:
                        group_added += 1
                        selected_line_delta += 1
                    else:
                        group_deleted += 1
                        selected_line_delta -= 1
                else:
                    flush_group()
                if is_added:
                    new_cursor += 1
                else:
                    old_cursor += 1
                continue
            flush_group()
            if line.startswith(" "):
                old_cursor += 1
                new_cursor += 1
        flush_group()
        for old_start, new_start, lines, deleted, added in groups:
            selected_hunks.append(
                f"@@ -{format_range(old_start, deleted)} +{format_range(new_start, added)} @@{suffix}\n"
                + "".join(lines)
            )
    if not selected_hunks:
        raise ValueError("no exact selector operations matched")
    return "".join(header + selected_hunks)


def git(*args: str, env: dict[str, str] | None = None, input_text: str | None = None) -> str:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, env=env, input=input_text,
        text=True, capture_output=True, check=False,
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"git {' '.join(args)} failed")
    return result.stdout


def merge_research_state(base_text: str, local_text: str) -> str:
    """Edit only the updated scalar and Poly row, preserving every other byte."""
    base = json.loads(base_text)
    local = json.loads(local_text)
    if not isinstance(base, dict) or not isinstance(local, dict):
        raise ValueError("research state root must be an object")
    base_rows = base.get("active_goal_checkpoints")
    local_rows = local.get("active_goal_checkpoints")
    if not isinstance(base_rows, list) or not isinstance(local_rows, list):
        raise ValueError("research state lacks active_goal_checkpoints arrays")
    matches = [row for row in local_rows if isinstance(row, dict) and row.get("name") == CHECKPOINT_NAME]
    if len(matches) != 1:
        raise ValueError(f"expected one local Poly Sustain row, found {len(matches)}")
    updated_value = local.get("updated")
    if not isinstance(updated_value, str):
        raise ValueError("local research state lacks an updated date")

    decoder = json.JSONDecoder()

    def skip_space(text: str, offset: int) -> int:
        while offset < len(text) and text[offset].isspace():
            offset += 1
        return offset

    def root_properties(text: str) -> dict[str, tuple[object, int, int]]:
        offset = skip_space(text, 0)
        if offset >= len(text) or text[offset] != "{":
            raise ValueError("research state text must begin with an object")
        offset += 1
        properties: dict[str, tuple[object, int, int]] = {}
        while True:
            offset = skip_space(text, offset)
            if offset < len(text) and text[offset] == "}":
                return properties
            key, key_end = decoder.raw_decode(text, offset)
            if not isinstance(key, str):
                raise ValueError("research state object key is not a string")
            offset = skip_space(text, key_end)
            if offset >= len(text) or text[offset] != ":":
                raise ValueError("research state object property is missing a colon")
            value_start = skip_space(text, offset + 1)
            value, value_end = decoder.raw_decode(text, value_start)
            if key in properties:
                raise ValueError(f"research state has duplicate root key {key!r}")
            properties[key] = (value, value_start, value_end)
            offset = skip_space(text, value_end)
            if offset < len(text) and text[offset] == ",":
                offset += 1
                continue
            if offset < len(text) and text[offset] == "}":
                return properties
            raise ValueError("research state root object is malformed")

    def array_items(text: str, start: int, end: int) -> list[tuple[object, int, int]]:
        if text[start] != "[" or text[end - 1] != "]":
            raise ValueError("active_goal_checkpoints must be a JSON array")
        items: list[tuple[object, int, int]] = []
        offset = skip_space(text, start + 1)
        while offset < end - 1:
            value, value_end = decoder.raw_decode(text, offset)
            items.append((value, offset, value_end))
            offset = skip_space(text, value_end)
            if offset < end - 1 and text[offset] == ",":
                offset = skip_space(text, offset + 1)
                continue
            if offset == end - 1 and text[offset] == "]":
                return items
            raise ValueError("active_goal_checkpoints array is malformed")
        if offset == end - 1 and text[offset] == "]":
            return items
        raise ValueError("active_goal_checkpoints array is malformed")

    def line_indent(text: str, position: int, fallback: str = "    ") -> str:
        line_start = text.rfind("\n", 0, position) + 1
        prefix = text[line_start:position]
        return prefix if prefix and not prefix.strip() else fallback

    def render_row(row: dict[str, object], indent: str) -> str:
        lines = json.dumps(row, ensure_ascii=False, indent=2).splitlines()
        return "\n".join([lines[0], *(indent + line for line in lines[1:])])

    properties = root_properties(base_text)
    if "updated" not in properties or "active_goal_checkpoints" not in properties:
        raise ValueError("base research state lacks the required root fields")
    updated_base, updated_start, updated_end = properties["updated"]
    if not isinstance(updated_base, str):
        raise ValueError("base research state updated field must be a string")
    _, array_start, array_end = properties["active_goal_checkpoints"]
    entries = array_items(base_text, array_start, array_end)
    found = [entry for entry in entries if isinstance(entry[0], dict) and entry[0].get("name") == CHECKPOINT_NAME]
    if len(found) > 1:
        raise ValueError("base research state has duplicate Poly Sustain rows")

    row = matches[0]
    edits: list[tuple[int, int, str]] = [
        (updated_start, updated_end, json.dumps(updated_value, ensure_ascii=False))
    ]
    if found:
        _, row_start, row_end = found[0]
        indent = line_indent(base_text, row_start)
        edits.append((row_start, row_end, render_row(row, indent)))
    else:
        if entries:
            insert_at = entries[-1][2]
            indent = line_indent(base_text, entries[-1][1])
            addition = ",\n" + indent + render_row(row, indent)
        else:
            insert_at = array_start + 1
            property_line_start = base_text.rfind("\n", 0, array_start) + 1
            property_indent = base_text[property_line_start:array_start]
            property_indent = property_indent[:len(property_indent) - len(property_indent.lstrip())]
            indent = property_indent + "  "
            addition = "\n" + indent + render_row(row, indent)
        edits.append((insert_at, insert_at, addition))

    rendered = base_text
    for start, end, replacement in sorted(edits, key=lambda edit: edit[0], reverse=True):
        rendered = rendered[:start] + replacement + rendered[end:]

    merged = json.loads(rendered)
    expected = dict(base)
    expected["updated"] = updated_value
    rows = list(base_rows)
    if found:
        row_index = next(i for i, item in enumerate(rows) if isinstance(item, dict) and item.get("name") == CHECKPOINT_NAME)
        rows[row_index] = row
    else:
        rows.append(row)
    expected["active_goal_checkpoints"] = rows
    if merged != expected:
        raise ValueError("byte-preserving Poly merge changed unrelated JSON values")
    return rendered


def _real_index_path() -> Path:
    env = os.environ.copy()
    env.pop("GIT_INDEX_FILE", None)
    value = git("rev-parse", "--git-path", "index", env=env).strip()
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _review_plan_path(base_commit: str, patch_hash: str) -> Path:
    metadata_dir = Path(git("rev-parse", "--git-path", "poly-sustain-review-plans").strip())
    if not metadata_dir.is_absolute():
        metadata_dir = ROOT / metadata_dir
    return metadata_dir / f"multifx-poly-sustain-{base_commit[:12]}-{patch_hash[:16]}.json"


def _origin_is_allowed(remote: str) -> bool:
    if "POLY_SUSTAIN_SYNTHETIC_TEST" not in os.environ:
        return "github.com/kokizzu/multifx" in remote.lower().removesuffix(".git")
    if os.environ.get("POLY_SUSTAIN_SYNTHETIC_TEST") != "1":
        return False
    temp_root = Path(os.environ.get(
        "POLY_SUSTAIN_SYNTHETIC_ROOT", tempfile.gettempdir(),
    )).resolve()
    remote_path = Path(remote.removeprefix("file://")).resolve()
    return ROOT.is_relative_to(temp_root) and remote_path.is_relative_to(temp_root)


def _verify_repository(env: dict[str, str]) -> tuple[str, str, str]:
    branch = git("branch", "--show-current", env=env).strip()
    remote = git("remote", "get-url", "origin", env=env).strip()
    if branch != "main":
        raise RuntimeError(f"refusing non-primary branch: {branch or 'detached HEAD'}")
    if not _origin_is_allowed(remote):
        raise RuntimeError(f"origin does not identify kokizzu/multifx: {remote}")
    symref = git("ls-remote", "--symref", "origin", "HEAD", env=env)
    if "ref: refs/heads/main\tHEAD" not in symref:
        raise RuntimeError("upstream default branch is not verified as main")
    head = git("rev-parse", "HEAD", env=env).strip()
    remote_head = git("ls-remote", "origin", "refs/heads/main", env=env).split()
    if not remote_head or head != remote_head[0]:
        raise RuntimeError("local main does not match current origin/main")
    upstream = git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}", env=env).strip()
    if upstream != "origin/main":
        raise RuntimeError(f"unexpected tracked upstream: {upstream or 'none'}")
    return head, branch, remote


def _stage_selected(env: dict[str, str], base_commit: str) -> tuple[str, ...]:
    tracked = set(git("ls-files", *PATHS, env=env).splitlines())
    staged_paths: set[str] = set()
    for path in PATHS:
        if path == "research-state.json":
            base_text = git("show", f"{base_commit}:research-state.json", env=env)
            local_text = (ROOT / path).read_text(encoding="utf-8")
            merged = merge_research_state(base_text, local_text)
            blob = git("hash-object", "-w", "--stdin", env=env, input_text=merged).strip()
            git("update-index", "--add", "--cacheinfo", f"100644,{blob},{path}", env=env)
            staged_paths.add(path)
            continue

        is_tracked = path in tracked
        if not is_tracked or path in WHOLE_PATHS:
            git("add", "--", path, env=env)
            staged_paths.add(path)
            continue

        diff = git("diff", "--no-ext-diff", "--unified=0", "--", path, env=env)
        if not diff:
            raise RuntimeError(f"allowlisted tracked path has no worktree diff: {path}")
        operations = SELECTORS.get(path)
        if operations is None:
            raise RuntimeError(f"no exact selector registered for changed path: {path}")
        selected = select_exact_line_operations(diff, operations)
        if not selected:
            raise RuntimeError(f"exact selector selected no change for {path}")
        result = subprocess.run(
            ["git", "apply", "--cached", "--unidiff-zero", "-"],
            cwd=ROOT, env=env, input=selected, text=True,
            capture_output=True, check=False,
        )
        if result.returncode:
            raise RuntimeError(f"cannot apply selected Poly hunk in {path}: {result.stderr.strip()}")
        staged_paths.add(path)

    actual = set(git("diff", "--cached", "--name-only", env=env).splitlines())
    if actual != staged_paths:
        raise RuntimeError(f"temporary index paths differ: expected={sorted(staged_paths)}, actual={sorted(actual)}")
    return tuple(sorted(actual))


def _current_plan() -> tuple[dict[str, object], Path, str]:
    if os.environ.get("GIT_INDEX_FILE"):
        raise RuntimeError("refusing nested temporary-index operation")
    real_index = _real_index_path()
    original_index_hash = _sha256_bytes(real_index.read_bytes())
    base_commit = git("rev-parse", "HEAD").strip()
    remote = git("remote", "get-url", "origin").strip()
    branch = git("branch", "--show-current").strip()
    if branch != "main" or not _origin_is_allowed(remote):
        raise RuntimeError("repository identity or primary branch did not match kokizzu/multifx main")

    with tempfile.TemporaryDirectory(prefix="multifx-poly-sustain-index-") as temp_dir:
        temp_index = Path(temp_dir) / "index"
        env = os.environ.copy()
        env["GIT_INDEX_FILE"] = str(temp_index)
        git("read-tree", base_commit, env=env)
        base_commit, branch, remote = _verify_repository(env)
        paths = _stage_selected(env, base_commit)
        git("diff", "--cached", "--check", env=env)
        patch = git("diff", "--cached", "--binary", env=env)
        patch_hash = _sha256_bytes(patch.encode("utf-8"))
        if _sha256_bytes(real_index.read_bytes()) != original_index_hash:
            raise RuntimeError("real index changed while preparing the Poly Sustain plan")

        plan_record: dict[str, object] = {
            "base_commit": base_commit,
            "branch": branch,
            "checkpoint": CHECKPOINT_NAME,
            "paths": list(paths),
            "patch_sha256": patch_hash,
            "remote": remote,
            "real_index_sha256": original_index_hash,
        }
        plan_path = _review_plan_path(base_commit, patch_hash)
        serialized = json.dumps(plan_record, indent=2, sort_keys=True) + "\n"
        if plan_path.exists() and plan_path.read_text(encoding="utf-8") != serialized:
            raise RuntimeError(f"refusing to overwrite a different reviewed plan: {plan_path}")
    return plan_record, plan_path, patch


def plan() -> int:
    plan_record, plan_path, patch = _current_plan()
    serialized = json.dumps(plan_record, indent=2, sort_keys=True) + "\n"
    plan_path.parent.mkdir(parents=True, exist_ok=True)
    plan_path.write_text(serialized, encoding="utf-8")

    print("Repository:", plan_record["remote"])
    print("Primary branch:", plan_record["branch"])
    print("Base commit:", plan_record["base_commit"])
    print("Selected Poly-only paths:")
    for path in plan_record["paths"]:
        print("  " + str(path))
    print("Selected patch SHA-256:", plan_record["patch_sha256"])
    print("Real index SHA-256 (before):", plan_record["real_index_sha256"])
    print("Real index SHA-256 (after): ", plan_record["real_index_sha256"])
    print("Review plan:", plan_path)
    print("Exact selected patch follows:")
    print(patch, end="" if patch.endswith("\n") else "\n")
    return 0


def publish() -> int:
    """Commit and push only an unchanged, reviewed Poly temporary-index patch."""
    if os.environ.get("GIT_INDEX_FILE"):
        raise RuntimeError("refusing nested temporary-index operation")
    expected_review, plan_file, serialized = _current_plan()
    if not plan_file.is_file():
        raise RuntimeError("no deterministic reviewed plan exists; run make isolated-poly-sustain-plan first")
    stored_plan = json.loads(plan_file.read_text(encoding="utf-8"))
    if stored_plan != expected_review:
        changed_keys = sorted(
            key for key in set(stored_plan) | set(expected_review)
            if stored_plan.get(key) != expected_review.get(key)
        )
        raise RuntimeError(
            "deterministic review plan differs from current selection fields: "
            + ", ".join(changed_keys)
        )
    review = json.loads(plan_file.read_text(encoding="utf-8"))
    if not isinstance(review, dict):
        raise ValueError("review plan must be a JSON object")
    if review != expected_review:
        raise RuntimeError("reviewed plan contents differ from the current selection")
    real_index = _real_index_path()
    original_index_hash = _sha256_bytes(real_index.read_bytes())
    if original_index_hash != review.get("real_index_sha256"):
        raise RuntimeError("real index changed since the reviewed plan")

    base_commit, branch, remote = _verify_repository(os.environ.copy())
    if (
        base_commit != review.get("base_commit")
        or branch != review.get("branch")
        or remote != review.get("remote")
        or review.get("checkpoint") != CHECKPOINT_NAME
    ):
        raise RuntimeError("reviewed repository identity or base commit changed")

    with tempfile.TemporaryDirectory(prefix="multifx-poly-sustain-publish-") as temp_dir:
        temp_index = Path(temp_dir) / "index"
        env = os.environ.copy()
        env["GIT_INDEX_FILE"] = str(temp_index)
        git("read-tree", base_commit, env=env)
        verified_base, verified_branch, verified_remote = _verify_repository(env)
        if (verified_base, verified_branch, verified_remote) != (base_commit, branch, remote):
            raise RuntimeError("repository changed while building the reviewed patch")
        paths = _stage_selected(env, base_commit)
        git("diff", "--cached", "--check", env=env)
        staged_paths = tuple(sorted(git("diff", "--cached", "--name-only", env=env).splitlines()))
        if staged_paths != tuple(review.get("paths", ())):
            raise RuntimeError("selected path set differs from the reviewed plan")
        if paths != staged_paths:
            raise RuntimeError("temporary index contains a path outside the reviewed selection")
        patch = git("diff", "--cached", "--binary", env=env)
        patch_hash = _sha256_bytes(patch.encode("utf-8"))
        if patch_hash != review.get("patch_sha256"):
            raise RuntimeError("selected patch hash differs from the reviewed plan")
        if _sha256_bytes(real_index.read_bytes()) != original_index_hash:
            raise RuntimeError("real index changed before isolated commit")

        git("commit", "-m", COMMIT_MESSAGE, env=env)
        commit = git("rev-parse", "HEAD").strip()
        parent = git("rev-parse", f"{commit}^", env=env).strip()
        if parent != base_commit:
            raise RuntimeError("isolated commit is not a direct child of the reviewed base")
        commit_paths = tuple(sorted(
            path for path in git("show", "--format=", "--name-only", commit).splitlines() if path
        ))
        if commit_paths != staged_paths:
            raise RuntimeError("created commit contains paths outside the reviewed selection")
        committed_patch = git("show", "--format=", "--binary", commit)
        if _sha256_bytes(committed_patch.encode("utf-8")) != patch_hash:
            raise RuntimeError("created commit patch differs from the reviewed plan")
        if _sha256_bytes(real_index.read_bytes()) != original_index_hash:
            raise RuntimeError("real index changed during isolated commit")

        symref = git("ls-remote", "--symref", "origin", "HEAD").splitlines()
        if "ref: refs/heads/main\tHEAD" not in symref:
            raise RuntimeError("upstream default branch changed before push")
        remote_main = git("ls-remote", "origin", "refs/heads/main").split()
        if not remote_main or remote_main[0] != base_commit:
            raise RuntimeError("origin/main advanced after review; refusing to push")
        git("push", "origin", "main")
        pushed = git("ls-remote", "origin", "refs/heads/main").split()
        if not pushed or pushed[0] != commit:
            raise RuntimeError("remote main does not contain the isolated commit")
        if _sha256_bytes(real_index.read_bytes()) != original_index_hash:
            raise RuntimeError("real index changed during isolated push")

    print("Published commit:", commit)
    print("Commit message:", COMMIT_MESSAGE)
    print("Remote primary branch:", "origin/main")
    print("Verified remote SHA:", pushed[0])
    print("Selected paths:")
    for path in staged_paths:
        print("  " + path)
    print("Real index SHA-256 (before/after):", original_index_hash)
    return 0


def main() -> int:
    try:
        if len(sys.argv) == 2 and sys.argv[1] == "plan":
            return plan()
        if len(sys.argv) == 2 and sys.argv[1] == "publish":
            return publish()
        raise SystemExit("usage: poly_sustain_isolated.py plan | publish")
    except Exception as error:
        raise SystemExit(f"Poly Sustain isolated plan failed: {error}") from error


if __name__ == "__main__":
    raise SystemExit(main())
