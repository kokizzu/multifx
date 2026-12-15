#!/usr/bin/env python3
"""Plan/apply Fender Large Room Size documentation and research records."""

from __future__ import annotations

import argparse
import copy
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
NAME = "Fender Tone Master Pro Large Room Room Size — project-authored Room Reverb mapping"
DATE = "2026-12-15"
EXPECTED_CURRENT = "Line 6 Helix Stadium TAP-to-Chorus project phase reset"
MODEL_GUIDE = (
    "https://www.fmicassets.com/Damroot/Original/10018/"
    "OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=56"
)
GUIDE_H = (
    "https://www.fmicassets.com/Damroot/Original/10146/"
    "OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf"
)
FIRMWARE = (
    "https://support.fender.com/hc/en-us/articles/"
    "46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates"
)

BRAND_SECTION = f"""### Large Room Room Size control role (REV-22, {DATE})

The exact-model [Tone Master Pro Model Guide v1.1.100 / Rev. A]({MODEL_GUIDE}), printed p. 54 / PDF p. 56, says higher Large Room Room Size settings lengthen the internal delays and increase the perceived room size. It does not publish a numeric range, default, transfer curve, delay values, algorithm topology, DSP cost, or latency. The current official [Model Guide H]({GUIDE_H}) could not be inspected in the available reader, so its applicability remains unknown. Fender's [firmware history]({FIRMWARE}), checked {DATE}, lists v1.8.87 dated 2026-11-23; its notes do not mention Large Room Room Size. This does not establish unchanged behavior or the firmware installed on any unit.

TabletFX adds a project-authored Room Size scale to the existing Room Reverb at ID 28 / Reverb display 29: 50–100%, with 100% as the default. It scales the selected Small/Large comb-delay lengths while retaining the existing stereo offsets. At 100% the prior geometry is unchanged. Changing the setting reconfigures the comb geometry immediately, including an active tail, which can briefly change that tail's texture. The preallocated delay capacity remains unchanged; Room Size adds no delay buffer, fixed dry-path latency, or processing-time allocation. Native processor memory_bytes() remains 117,720 B; the active browser/WASM effect reports 117,480 B, 4 B above the previous 117,476 B report. Values, scale, default, and implementation are project choices, not Fender settings, DSP, algorithm, or sound parity. No picker row or active-model membership changes.

The 48 kHz stereo callback-budget measurements and fixture-specific browser output checks are in LATENCY_AND_QUALITY.md and IMPLEMENTATION_CHECKLIST.md. Human listening, physical Tone Master Pro comparison, Guide H applicability, installed firmware, physical Windows output, and sustained target-device timing remain open.

"""

FLAGSHIP_SECTION = f"""## Fender Tone Master Pro Large Room Room Size follow-up (REV-22, {DATE})

The exact-model Model Guide v1.1.100 / Rev. A, printed p. 54 / PDF p. 56, says higher Large Room Room Size settings lengthen the internal delays and make the perceived room larger. It gives no numeric range, default, transfer curve, delay values, DSP, or latency. The newer official Guide H could not be inspected, so current applicability is unknown. Fender's current listed firmware is v1.8.87 (2026-11-23); the release notes do not mention Large Room Room Size, and installed firmware is unknown.

TabletFX maps this qualitative role to a project-authored 50–100% scale on existing Room Reverb ID 28 / display 29, default 100%. The percentage scales the existing Small/Large comb lengths; the established stereo offsets and maximum preallocated storage remain. Changes apply immediately to active tails. It adds no delay capacity, fixed dry-path latency, or process allocation, and does not add a picker row or model membership. Native memory_bytes() is 117,720 B; active WASM state is 117,480 B (+4 B versus the prior checkpoint report). The one-run Room Reverb benchmark showed 50/75/100% p99 callback-budget use of 0.3604/0.3630/0.3574% and p99.9 of 0.5370/0.5374/0.5629%, with zero misses and allocations. This is desktop processor timing, not Fender DSP or a stable marginal-cost estimate. See LATENCY_AND_QUALITY.md. No Fender algorithm, settings, DSP, or sound parity is claimed.

"""

LATENCY_SECTION = f"""## Fender Tone Master Pro Large Room Room Size — processor and callback budget (REV-22, {DATE})

The exact-model [Tone Master Pro Model Guide v1.1.100 / Rev. A]({MODEL_GUIDE}), printed p. 54 / PDF p. 56, says higher Large Room Room Size settings lengthen the internal delays and increase perceived room size. It gives no numeric range/default, transfer curve, delay values, topology, DSP, or latency. Current Guide H applicability and installed firmware remain unknown; the current firmware history lists v1.8.87 (2026-11-23) and has no Room Size-specific note.

TabletFX's project-authored 50–100% scale (100% default) multiplies only the selected Small/Large comb-delay lengths; the existing stereo offsets remain unchanged. At 100%, previous timing is preserved. Reconfiguration changes active-tail geometry immediately. The effect keeps the same preallocated delay capacity at 50/75/100%, adds no fixed dry-path latency, and performs no per-sample Room Size calculation or process-time allocation. At 48 kHz stereo, native RoomReverb::memory_bytes() is 117,720 B for all three settings. HeadlessChrome reports 117,480 B for the active WASM effect, 4 B above the previous 117,476 B report; no delay storage was added.

The single Release run used an AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame callbacks (2.6667 ms deadline), 3,000 warm-up and 20,000 measured callbacks/profile. Each percentage is the full Room Reverb processor call as a percentage of one callback deadline:

| Room Size | p50 | p95 | p99 | p99.9 | Max | Deadline misses | Process allocations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 50% | 0.1751% | 0.1781% | 0.3604% | 0.5370% | 2.9768% | 0/20,000 | 0 |
| 75% | 0.1751% | 0.1774% | 0.3630% | 0.5374% | 1.2402% | 0/20,000 | 0 |
| 100% | 0.1751% | 0.1766% | 0.3574% | 0.5629% | 6.0189% | 0/20,000 | 0 |

These are measurements of the whole Room Reverb on this desktop, not Fender's DSP meter, full-chain load, or target-device performance. This was one run; percentile differences do not isolate a stable incremental Room Size CPU cost. The max values include host scheduling outliers and all profiles remained below the callback deadline. The project scale and implementation do not claim Fender settings or sound parity.

"""

CHECKLIST_SECTION = f"""## Fender Tone Master Pro Large Room Room Size (REV-22, {DATE})

- [x] Verify the exact-model Model Guide v1.1.100 / Rev. A, printed p. 54 / PDF p. 56: higher Room Size settings lengthen the internal delays and make the perceived room larger. No numeric range/default, transfer curve, delay values, topology, DSP, or latency is published. Guide H applicability and installed firmware remain unknown; firmware v1.8.87 (2026-11-23) notes do not mention Room Size.
- [x] Add a project-authored 50–100% Room Size scale to existing Room Reverb ID 28 / display 29, defaulting to 100%. Only selected comb-delay lengths scale; existing stereo offsets and maximum preallocated capacity remain. At 100% the previous geometry is preserved. Active tails take new geometry immediately. No picker or model membership change.
- [x] Native regression verifies 50/75/100% reflection ordering for Small and Large, identical storage, bounds and non-finite fallback, finite allocation-free output, exact default equivalence, and active-tail reconfiguration.
- [x] Browser/WASM Play using local prerecorded Guitar-TECHS guitar DI passes through the Reverb picker. Captured 50/75% outputs differ from 100% by RMS 0.08497537 / 0.06389237; active effect memory is 117,480 B. The offline CLI scale test passes at 50/75/100%.
- [x] Windows parser/callback regression passes bounds, invalid-input handling, finite audio, and zero callback allocations; 50/75% versus 100% RMS differences are 0.035031443 / 0.028226068. The MinGW build passes 127/127 targets, including the live host and tests. Physical endpoint playback remains untested.
- [x] Single-run Ryzen 9 5950X benchmark at 48 kHz stereo / 128 frames (2.6667 ms), 3,000 warm-up and 20,000 callbacks/profile: 50/75/100% p50/p95/p99/p99.9/max budget shares are 0.1751/0.1781/0.3604/0.5370/2.9768%, 0.1751/0.1774/0.3630/0.5374/1.2402%, and 0.1751/0.1766/0.3574/0.5629/6.0189%. Each has 0 misses and allocations; native memory_bytes() is 117,720 B and all settings use identical delay storage. Desktop full-effect measurements are not Fender DSP or target-device estimates.
- [x] make test-docs verifies 326 source requirements / 354 tracked rows; make research-verify passes at the current 263 completed / 19 queued; jq empty research-state.json and git diff --check pass. The new research record is deferred until the feature commit is published.
- [ ] After the implementation/docs commit reaches main, record and verify REV-22 in research-state.json while preserving all 19 queued items and the independent cursors.
- [ ] Publish the implementation/docs commit to verified origin/main and confirm zero ahead/behind.
- [ ] Human listening, physical Tone Master Pro comparison, current Guide H applicability, installed firmware, physical Windows playback, and sustained Android/Linux/Windows device timing remain manual.

"""

ROOM_ROW = (
    "| [ ] | " + chr(96) + "REV-22" + chr(96) + " | P1 | "
    "Fender Large Room Room Size role on existing Room Reverb. | [x] | [x] | [ ] | "
    "Project-authored 50–100% scaling of selected Small/Large comb delays, default "
    "100%; 100% preserves prior geometry and active tails retarget immediately. "
    "No delay capacity, fixed dry-path latency, process allocation, picker row, or "
    "inventory change. Exact v1.1.100 / Rev. A p. 54 qualitatively says higher "
    "settings lengthen internal delays and enlarge the perceived room; "
    "range/default/curve/topology/DSP/latency are unpublished. Current Guide H "
    "applicability and installed firmware remain unknown. Focused native/browser/"
    "WASM/offline CLI/Windows/MinGW checks pass. Benchmark and memory details are "
    "in LATENCY_AND_QUALITY.md. Feature commit pending publication; physical "
    "listening, comparison, playback, firmware, and device timing remain open. "
    "No Fender settings/DSP/sound parity. |"
)

CHECKPOINT = {
    "name": NAME,
    "date": DATE,
    "device": "Fender Tone Master Pro; installed firmware unknown.",
    "feature": (
        "Project-authored 50–100% Room Size scaling of selected Small/Large comb "
        "delays on existing Room Reverb ID 28; no picker or active-model membership change."
    ),
    "category": "Reverb",
    "picker_index": 28,
    "display_number": 29,
    "documented_controls": (
        "The exact-model Tone Master Pro Model Guide v1.1.100 / Rev. A, printed "
        "p. 54 / PDF p. 56, says higher Large Room Room Size settings lengthen "
        "the internal delays and increase the perceived room size. It publishes "
        "no numeric range/default, transfer curve, delay values, topology, DSP, "
        "or latency. The current official Model Guide H could not be inspected, "
        "so applicability is unknown. The official firmware history checked "
        "2026-12-15 lists v1.8.87 dated 2026-11-23; its notes do not mention "
        "Large Room Room Size. Installed firmware is unknown."
    ),
    "project_controls": (
        "Project-authored 50–100% scale with 100% default. It scales only the "
        "selected Small/Large comb-delay lengths and retains the existing stereo "
        "offsets. At 100% the prior geometry is preserved. Configure changes "
        "active-tail geometry immediately. Maximum preallocated delay capacity "
        "is unchanged; no delay buffer, fixed dry-path latency, per-sample Room "
        "Size calculation, or processing-time allocation is added. At 48 kHz "
        "stereo native RoomReverb::memory_bytes() is 117,720 B for all settings; "
        "active WASM memory is 117,480 B, 4 B above the previous 117,476 B report. "
        "The scale/default/implementation are project-authored, not Fender "
        "settings, DSP, algorithm, or sound parity."
    ),
    "status": "Feature commit is verified on origin/main at zero ahead/behind; automated checks pass and manual listening/device checks remain open.",
    "verification": {
        "native": (
            "make -s test-room-reverb passes Small/Large 50/75/100% reflection "
            "ordering, identical storage, bounds/non-finite fallback, finite "
            "allocation-free output, bit-exact implicit/explicit 100% defaults, "
            "and active-tail retuning."
        ),
        "browser_wasm": (
            "make -s web-test-room-reverb-size passes HeadlessChrome local "
            "prerecorded Guitar-TECHS guitar DI Play through categorized Reverb "
            "ID 28. Captured 50/75% outputs differ from 100% by RMS "
            "0.08497537/0.06389237; active effect memory is 117,480 B. This verifies "
            "routing/output change on this fixture, not product parity or listening quality."
        ),
        "offline_cli": (
            "make -s test-room-reverb-cli passes 50/75/100% offline rendering "
            "with the project's local test input."
        ),
        "windows": (
            "make -s test-windows-room-reverb-size passes bounded parser, finite "
            "callback output, and zero callback-allocation checks; 50/75% versus "
            "100% RMS differences are 0.035031443/0.028226068. "
            "make -s windows-cross-build passes 127/127 targets including live host and tests."
        ),
        "performance": (
            "Single Release run on AMD Ryzen 9 5950X, 48 kHz stereo, 128 frames "
            "(2.6667 ms deadline), 3,000 warm-up and 20,000 measured callbacks/profile. "
            "50/75/100% p50/p95/p99/p99.9/max are 0.1751/0.1781/0.3604/0.5370/"
            "2.9768%, 0.1751/0.1774/0.3630/0.5374/1.2402%, and "
            "0.1751/0.1766/0.3574/0.5629/6.0189%; each profile had zero deadline "
            "misses and zero process allocations. Native memory_bytes() is "
            "117,720 B and state is identical across percentages. This is a full "
            "desktop Room Reverb callback benchmark, not Fender DSP or a stable "
            "marginal-cost estimate."
        ),
        "documentation": (
            "brand/FENDER.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, "
            "LATENCY_AND_QUALITY.md, IMPLEMENTATION_CHECKLIST.md, and this research "
            "record document source qualifications, project mapping, measurements, "
            "and remaining manual checks. Documentation and research validator "
            "results are recorded in the implementation checklist."
        ),
    },
    "remaining": [
        "Human listening and physical Tone Master Pro comparison remain manual.",
        "Current Guide H applicability and installed firmware remain unknown.",
        "Physical Windows endpoint playback and sustained Android/Linux/Windows target-device timing remain manual.",
    ],
    "official_sources": [
        {
            "title": "Tone Master Pro Model Guide v1.1.100 / Rev. A",
            "url": MODEL_GUIDE,
            "revision": (
                "Exact-model guide, printed p. 54 / PDF p. 56; checked 2026-12-15. "
                "Higher Large Room Room Size settings lengthen internal delays "
                "and increase perceived room size. Numeric range/default and DSP details are not stated."
            ),
        },
        {
            "title": "Tone Master Pro Model Guide H",
            "url": GUIDE_H,
            "revision": (
                "Current official PDF URL checked 2026-12-15; the available reader "
                "could not expose its contents, so revision and current applicability remain unknown."
            ),
        },
        {
            "title": "Fender Tone Master Pro firmware and Pro Control app updates",
            "url": FIRMWARE,
            "revision": (
                "Official U.S. page checked 2026-12-15; lists v1.8.87 dated "
                "2026-11-23, with no Large Room Room Size note. Installed firmware is unknown."
            ),
        },
    ],
    "official_source": {"urls": [MODEL_GUIDE, GUIDE_H, FIRMWARE]},
    "source_urls": [MODEL_GUIDE, GUIDE_H, FIRMWARE],
    "qualification": (
        "This project-authored control role is not Fender Large Room behavior. "
        "Do not transfer project values, range, delay geometry, DSP, latency, "
        "settings, or sound to the hardware. Guide H applicability and installed "
        "firmware remain unknown. Picker IDs, active-model counts, and independent "
        "research cursors/queues are unchanged."
    ),
}


def write_atomic(path: Path, text: str) -> None:
    mode = path.stat().st_mode
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}.", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(text)
        temp_path = Path(temporary.name)
    os.chmod(temp_path, mode)
    os.replace(temp_path, path)


def sync_section(text: str, heading: str, marker: str, addition: str) -> str:
    count = text.count(heading)
    if count > 1:
        raise ValueError(f"Duplicate section heading: {heading}")
    if count == 0:
        if text.count(marker) != 1:
            raise ValueError(f"Expected one insertion marker: {marker}")
        return text.replace(marker, addition + marker, 1)
    start = text.index(heading)
    next_heading = "\n### " if heading.startswith("### ") else "\n## "
    end = text.find(next_heading, start + len(heading))
    if end < 0:
        end = len(text)
    return text[:start] + addition.rstrip() + "\n" + text[end:]


def edit_file(path: Path, transform, apply: bool) -> None:
    original = path.read_text(encoding="utf-8")
    updated = transform(original)
    if updated == original:
        print(f"Already current: {path.relative_to(ROOT)}")
    elif apply:
        write_atomic(path, updated)
        print(f"Updated: {path.relative_to(ROOT)}")
    else:
        print(f"Would update: {path.relative_to(ROOT)}")


def update_matrix_text(text: str) -> str:
    lines = text.splitlines(keepends=True)
    room_slug = "| " + chr(96) + "room-reverb" + chr(96) + " |"
    matches = [i for i, line in enumerate(lines) if line.startswith(room_slug)]
    if len(matches) != 1:
        raise ValueError("Expected exactly one Room Reverb row in EFFECTS_MATRIX.md")
    i = matches[0]
    parts = lines[i].rstrip("\n").split("|")
    if len(parts) != 6:
        raise ValueError(f"Unexpected Room Reverb matrix shape: {len(parts)}")

    sentence = (
        " Project-authored Room Size is 50–100% (100% default), scaling the "
        "selected Small/Large comb-delay lengths while retaining stereo offsets; "
        "active tails retarget immediately. It adds no delay capacity or "
        "per-sample Room Size work."
    )
    marker = "These are project choices, not Fender settings or parity."
    if sentence.strip() not in parts[2]:
        if parts[2].count(marker) != 1:
            raise ValueError("Room Reverb description marker changed")
        parts[2] = parts[2].replace(marker, marker + sentence, 1)

    memory_pattern = re.compile(
        r"Mono/stereo; zero dry-path algorithmic latency; native state .*?"
        r"Modes add no delay ring/buffer;"
    )
    memory_text = (
        "Mono/stereo; zero dry-path algorithmic latency; Room Size adds no delay "
        "capacity or further fixed dry-path latency. "
        "Native processor memory_bytes() remains 117,720 B; active WASM effect "
        "memory is 117,480 B at 48 kHz stereo (+4 B versus the prior 117,476 B "
        "report). All Room Size settings use identical delay storage. Other modes "
        "add no delay ring/buffer;"
    )
    if "active WASM effect memory is 117,480 B" not in parts[3]:
        parts[3], count = memory_pattern.subn(memory_text, parts[3], count=1)
        if count != 1:
            raise ValueError("Room Reverb matrix memory paragraph no longer matches")

    benchmark_text = (
        "The single-run Room Size 50/75/100% profiles have p99/p99.9 callback-budget "
        "use of 0.3604/0.5370%, 0.3630/0.5374%, and 0.3574/0.5629%, with zero "
        "misses and allocations each; this is not a stable marginal-cost estimate."
    )
    benchmark_marker = "These are desktop processor-call measures, not device estimates."
    if benchmark_text not in parts[4]:
        if parts[4].count(benchmark_marker) != 1:
            raise ValueError("Room Reverb matrix performance marker changed")
        parts[4] = parts[4].replace(benchmark_marker, benchmark_text + " " + benchmark_marker, 1)

    lines[i] = "|".join(parts) + "\n"
    return "".join(lines)


def update_flagship_source_text(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [
        i for i, line in enumerate(lines)
        if line.startswith("| Fender Tone Master Pro — Model Guide v1.1.100 / Rev. A; firmware page checked")
    ]
    if len(matches) != 1:
        raise ValueError("Expected exactly one current Fender source row in flagship comparison")
    i = matches[0]
    line = lines[i]
    source_sentence = (
        "Large Room Room Size is described qualitatively: higher settings lengthen "
        "internal delays and increase perceived room size."
    )
    source_marker = "Large Room also lists Mix, Pre-Delay, Decay, Damping, Diffuse, Room Size, High/Low EQ, and Spillover."
    if source_sentence not in line:
        if line.count(source_marker) != 1:
            raise ValueError("Fender source summary marker changed")
        line = line.replace(source_marker, source_marker + " " + source_sentence, 1)
    limit_sentence = "For Room Size, numeric range/default/curve, DSP, and latency are also unpublished."
    limit_marker = "The readable v1.1.100 guide publishes no numeric Dispersion amount/range/default, split/filter law, placement, DSP, or latency."
    if limit_sentence not in line:
        if line.count(limit_marker) != 1:
            raise ValueError("Fender source-limit marker changed")
        line = line.replace(limit_marker, limit_marker + " " + limit_sentence, 1)
    lines[i] = line
    return "".join(lines)


def update_docs(apply: bool) -> None:
    edit_file(
        ROOT / "brand/FENDER.md",
        lambda text: sync_section(
            text, "### Large Room Room Size control role (REV-22, 2026-12-15)",
            "### Greer Amps Lightspeed overdrive role (DRV-24, 2026-12-09)",
            BRAND_SECTION,
        ),
        apply,
    )
    edit_file(
        ROOT / "FLAGSHIP_EFFECT_COMPARISON.md",
        lambda text: sync_section(
            text, "## Fender Tone Master Pro Large Room Room Size follow-up (REV-22, 2026-12-15)",
            "## Fractal FM9-family Plex Delay time-LFO role coverage (2026-12-11)",
            FLAGSHIP_SECTION,
        ),
        apply,
    )
    edit_file(ROOT / "FLAGSHIP_EFFECT_COMPARISON.md", update_flagship_source_text, apply)
    edit_file(ROOT / "EFFECTS_MATRIX.md", update_matrix_text, apply)

    latency_heading = "## Fender Tone Master Pro Large Room Room Size — processor and callback budget (REV-22, 2026-12-15)"
    def update_latency(text: str) -> str:
        if latency_heading in text:
            return sync_section(text, latency_heading, "unused insertion marker", LATENCY_SECTION)
        return text.rstrip() + "\n\n" + LATENCY_SECTION.rstrip() + "\n"
    edit_file(ROOT / "LATENCY_AND_QUALITY.md", update_latency, apply)

    def update_checklist(text: str) -> str:
        updated = sync_section(
            text, "## Fender Tone Master Pro Large Room Room Size (REV-22, 2026-12-15)",
            "## Fractal FM9-family Plex Delay time-LFO role coverage (2026-12-11)",
            CHECKLIST_SECTION,
        )
        row_prefix = "| [ ] | " + chr(96) + "REV-22" + chr(96) + " | P1 |"
        pit_marker = "| [ ] | " + chr(96) + "PIT-01" + chr(96) + " | P0 |"
        if not any(line.startswith(row_prefix) for line in updated.splitlines()):
            if updated.count(pit_marker) != 1:
                raise ValueError("Expected unique PIT-01 summary row")
            updated = updated.replace(pit_marker, ROOM_ROW + "\n" + pit_marker, 1)
        return updated
    edit_file(ROOT / "IMPLEMENTATION_CHECKLIST.md", update_checklist, apply)


def git_value(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def upsert(records: list, value: dict) -> None:
    for i, record in enumerate(records):
        if (isinstance(record, dict) and record.get("name") == value.get("name")
                and record.get("date") == value.get("date")):
            records[i] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def updated_state(state: dict, feature_commit: str) -> dict:
    current = state.get("current_checkpoint")
    if isinstance(current, dict) and current.get("name") == NAME:
        return copy.deepcopy(state)
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"Expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain an array")
    if len(state["next_research"]) != 19:
        raise ValueError("The independent 19-item general research queue changed")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    if not any(
        isinstance(item, dict) and item.get("name") == previous.get("name")
        and item.get("date") == previous.get("date")
        for item in result["completed_checkpoints"]
    ):
        result["completed_checkpoints"].append(previous)
    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["status"] = (
        f"Feature commit {feature_commit} is verified on origin/main at zero ahead/behind. "
        "Automated implementation/performance checks pass; human and device checks remain open."
    )
    upsert(result["completed_checkpoints"], checkpoint)
    upsert(result["active_goal_checkpoints"], checkpoint)
    result["updated"] = DATE
    result["previous_checkpoint_commit"] = feature_commit
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = checkpoint
    return result


def update_checklist_after_publication(path: Path, feature_commit: str) -> str:
    text = path.read_text(encoding="utf-8")
    row_prefix = "| [ ] | " + chr(96) + "REV-22" + chr(96) + " | P1 |"
    if sum(line.startswith(row_prefix) for line in text.splitlines()) != 1:
        raise ValueError("Expected exactly one REV-22 summary row")
    text = text.replace(
        "Feature commit pending publication;",
        f"Feature commit {feature_commit} is verified on origin/main at zero ahead/behind;",
        1,
    )
    text = text.replace(
        "- [ ] After the implementation/docs commit reaches main, record and verify REV-22 in research-state.json while preserving all 19 queued items and the independent cursors.",
        "- [x] After the implementation/docs commit reached origin/main, recorded and verified REV-22 in research-state.json; the 19-item general queue and independent cursors are preserved.",
        1,
    )
    text = text.replace(
        "- [ ] Publish the implementation/docs commit to verified origin/main and confirm zero ahead/behind.",
        f"- [x] Implementation/docs commit {feature_commit} is verified on fetched origin/main at zero ahead/behind.",
        1,
    )
    return text


def save_state(state: dict) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=ROOT,
        prefix=".research-state-room-size.", suffix=".tmp", delete=False,
    ) as temporary:
        json.dump(state, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temp_path = Path(temporary.name)
    os.chmod(temp_path, STATE_PATH.stat().st_mode)
    os.replace(temp_path, STATE_PATH)


def apply_state(mode: str) -> None:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    branch = git_value("rev-parse", "--abbrev-ref", "HEAD")
    upstream = git_value("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    if branch != "main" or upstream != "origin/main":
        raise ValueError(f"Expected main tracking origin/main; got {branch} -> {upstream}")
    head = git_value("rev-parse", "HEAD")
    origin = git_value("rev-parse", "origin/main")
    if mode == "apply" and head != origin:
        raise ValueError("Fetch and publish the feature first; HEAD must equal origin/main")
    result = updated_state(state, head)
    print(f"Checkpoint: {NAME}")
    print(f"Feature commit: {head}")
    print(
        f"Completed {len(result['completed_checkpoints'])}; active "
        f"{len(result['active_goal_checkpoints'])}; queue {len(result['next_research'])} (preserved)"
    )
    if mode == "plan":
        print("Plan only; research-state.json unchanged")
        return

    checklist_path = ROOT / "IMPLEMENTATION_CHECKLIST.md"
    checklist = update_checklist_after_publication(checklist_path, head)
    save_state(result)
    if checklist != checklist_path.read_text(encoding="utf-8"):
        write_atomic(checklist_path, checklist)
    print("Updated research-state.json and publication checkboxes.")


def verify_state() -> None:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not identify REV-22")
    if state.get("latest_audit", {}).get("name") != NAME:
        raise ValueError("latest_audit does not identify REV-22")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("The independent 19-item queue changed")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not any(
            isinstance(row, dict) and row.get("name") == NAME and row.get("date") == DATE
            for row in state.get(key, [])
        ):
            raise ValueError(f"{key} is missing REV-22")
    print("Verified REV-22 record; independent queue remains at 19 items.")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "mode",
        choices=("docs-plan", "docs-apply", "state-plan", "state-apply", "state-verify"),
    )
    mode = parser.parse_args().mode
    if mode.startswith("docs-"):
        update_docs(apply=mode == "docs-apply")
    elif mode == "state-verify":
        verify_state()
    else:
        apply_state("apply" if mode == "state-apply" else "plan")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
