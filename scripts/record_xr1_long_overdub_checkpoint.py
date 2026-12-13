#!/usr/bin/env python3
"""Plan, apply, and verify the XR1 Phrase Looper long-overdub checkpoint."""

from __future__ import annotations

import copy
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CHECKPOINT_DATE = "2026-12-13"
PREVIOUS_NAME = "XRecer XR1 Phrase Looper Doubler Level — project-authored mapping"
CHECKPOINT_NAME = "XRecer XR1 Phrase Looper Double during overdubbing — project-authored mapping"
ACTIVE_NAME = CHECKPOINT_NAME
MANUAL_URL = "https://wiki.xrecer.com/docs/looper/index.html"

STATE_PATH = "research-state.json"
BRAND_PATH = "brand/XRECER.md"
COMPARISON_PATH = "FLAGSHIP_EFFECT_COMPARISON.md"
MATRIX_PATH = "EFFECTS_MATRIX.md"
README_PATH = "README.md"
LATENCY_PATH = "LATENCY_AND_QUALITY.md"
CHECKLIST_PATH = "IMPLEMENTATION_CHECKLIST.md"

BRAND_INSERTION = "### Wow Flutter"
BRAND_SECTION = f"""### Double during overdubbing

The official [XR1 User Manual V1.1.0 Looper page]({MANUAL_URL}), checked
2026-12-13, says that when an overdub runs longer than the original loop,
Doubler repeats the original loop automatically to match; its example records a
four-bar melody over a one-bar loop. It also says Cut can then delete audio
after a selected point. The manual does not specify the exact extension and
stop mechanics, Simple Looper applicability, installed firmware, or DSP.
V1.1.0 is the manual revision, not evidence of installed firmware.

TabletFX adds a project-authored Double-during-overdub command to the existing
Phrase Looper ID 60. It arms extension for the next loop boundary, repeats the
pre-overdub loop under each appended pass, and captures new input into that
region. The loop grows geometrically only after a pass has been captured. Stop
mid-extension retains only captured frames; reaching fixed capacity stops at
the boundary. This does not claim XR1 controls, firmware, DSP, or sound parity.

The implementation reuses its two preallocated buffers: no sample storage,
processing allocation, or fixed audio latency is added. Current maximum stereo
state is 3,072,328 B native / 3,072,248 B browser/WASM, with 3,072,000 B held by
the loop buffers. In a paired Ryzen 9 5950X Release callback run, long-overdub
extension measured 0.042750% p95 of the 2.666667 ms callback budget versus
0.039000% baseline (+0.003750 percentage points), with zero misses. Native,
HeadlessChrome/WASM local-guitar, focused WASAPI processor, and MinGW checks
pass. See [measured details](../LATENCY_AND_QUALITY.md); desktop measurements do
not predict physical-device timing.

"""

COMPARISON_INSERTION = "## Line 6 Helix Stadium XL Dimension W control mapping (2026-11-27)"
COMPARISON_SECTION = f"""**XR1 Doubler during overdubbing — source behavior and project mapping.** The official [XR1 User Manual V1.1.0 Looper page]({MANUAL_URL}), checked 2026-12-13, says that if overdubbing exceeds the original loop, Doubler repeats the original loop automatically to match (its example is a four-bar melody over a one-bar loop). TabletFX maps this to an opt-in command on existing Phrase Looper ID 60: it repeats the pre-overdub loop while capturing each appended pass, extending only after capture completes. Stop mid-extension keeps only captured frames; capacity ends at the next boundary. The manual does not specify those mechanics, Simple Looper applicability, or installed firmware; no XR1 control, UI, DSP, firmware, or sound parity is claimed. The native/browser state grows 8 B, with no new sample storage, callback allocation, or fixed latency; paired callback p95 is 0.042750% versus 0.039000% baseline. See `LATENCY_AND_QUALITY.md` for conditions and remaining limits.

"""

MATRIX_MARKER = "No offline-renderer integration, XR1 file compatibility, manufacturer parity, or physical-device listening is claimed."
MATRIX_MEMORY_OLD = (
    "The current native/browser objects after adding Double/Cut operation state are 3,072,312/3,072,232 B (+24/+16 B); "
    "the two preallocated loop buffers remain 3,072,000 B and the operations add no sample storage."
)
MATRIX_MEMORY_NEW = (
    "The current native/browser objects after the Doubler Level, Double/Cut, and long-overdub controls are "
    "3,072,328/3,072,248 B; the two preallocated loop buffers remain 3,072,000 B. Long-overdub adds 8 B to the "
    "prior Doubler Level build and no sample storage."
)
MATRIX_ADDITION = (
    "The official XR1 V1.1.0 Looper page also says Doubler repeats the original loop automatically when an overdub outlasts it (four bars over a one-bar loop is its example). Existing Phrase Looper ID 60 has a project-authored Double-during-overdub command that repeats the pre-overdub loop while capturing the extended take, growing only after full passes. Stopping mid-extension trims to captured frames; capacity stops at a boundary. This adds no sample storage, process allocation, or fixed latency; paired p95 callback use was 0.042750% extended versus 0.039000% baseline. The exact mechanics, Simple Looper applicability, and installed firmware remain unknown. "
)

README_MARKER = "This is not XR1 Loop File compatibility, its four-minute limit, or preset-linked storage."
README_ADDITION = (
    "During overdubbing, Double can also arm project-authored long-take extension: appended passes repeat the pre-overdub loop, and a mid-extension stop keeps only captured frames. It reuses the fixed buffers and adds no sample storage or fixed latency. "
)

LATENCY_HEADING = "## XR1-inspired Phrase Looper Double during overdubbing — 2026-12-13"
LATENCY_WINDOWS_TEXT_OLD = """unchanged browser effect memory (3,072,248 B). `make -s
test-phrase-looper-wasapi` passes the Windows processor command path, repeated
base samples, and zero callback allocations. `make -s windows-cross-build`
passes the MinGW build; physical Windows endpoint playback remains untested."""
LATENCY_WINDOWS_TEXT_NEW = """unchanged browser effect memory (3,072,248 B). The focused
`make -s test-phrase-looper-wasapi` target passes the Windows processor command
path, repeated base samples, and zero callback allocations. The
`make -s windows-cross-build` MinGW build passes; physical Windows endpoint
playback remains untested."""
LATENCY_WINDOWS_TEXT_INTERMEDIATE = """unchanged browser effect memory (3,072,248 B). The focused
`make -s test-phrase-looper-wasapi` target passes the Windows processor command
path, repeated base samples, and zero callback allocations. `make -s
windows-cross-build` passes the MinGW build; physical Windows endpoint playback
remains untested."""
LATENCY_SECTION = f"""{LATENCY_HEADING}

The official [XR1 User Manual V1.1.0 Looper page]({MANUAL_URL}) says that when
an overdub runs longer than the original loop, Doubler repeats the original
loop automatically to match. Its example records a four-bar melody over a
one-bar loop. The manual also says Cut can remove audio after a selected point,
but it does not publish exact extension/stop mechanics, Simple Looper
applicability, DSP, or installed-firmware applicability. The manual revision is
not proof of installed firmware.

TabletFX implements a project-authored Double-during-overdub action on existing
Phrase Looper ID 60. The action arms extension at the next loop boundary; the
stored pre-overdub loop is repeated while fresh input is captured into appended
regions. The logical loop length grows after each complete pass. Stopping
mid-extension retains only captured frames; reaching the fixed 192,000-frame
capacity stops at the boundary. This is an independent project mapping, not XR1
control, firmware, DSP, UI, or sound parity.

`make -s test-phrase-looper` passes native coverage for repeated-base audio,
extension and Single Play boundaries, undo, immediate partial stop, fully
initialized capacity tail, fixed memory, and zero process allocations. The
HeadlessChrome 151/WASM local prerecorded Guitar-TECHS DI regression captures
65,536 frames, extends to 131,072, confirms undo/redo lengths, and verifies
unchanged browser effect memory (3,072,248 B). The focused
`make -s test-phrase-looper-wasapi` target passes the Windows processor command
path, repeated base samples, and zero callback allocations. The
`make -s windows-cross-build` MinGW build passes; physical Windows endpoint
playback remains untested.

The paired `make -s bench-phrase-looper` measurement used an AMD Ryzen 9 5950X
Linux Release build, 48 kHz stereo, 128-frame callbacks, a 2.666667 ms deadline,
64 warm-up callbacks, and 1,400 measured callbacks per profile. The 24,000-frame
source loop was measured in baseline overdub and armed long-overdub extension;
the latter had 96,000 logical frames while capturing the next extension. The
baseline p50/p95/p99/p99.9/max was
0.033000/0.039000/0.039375/0.040500/0.202163% of budget; extension measured
0.037125/0.042750/0.043125/0.046875/0.231750%. The paired p95 delta was
+0.003750 percentage points. Both had zero deadline misses and fixed state of
3,072,328 B. This is a desktop processor-call measurement, not an XR1 or
target-device DSP guarantee.

The feature adds 8 B of native and WASM state (3,072,328 B / 3,072,248 B at
maximum stereo capacity) over the prior build. The two sample buffers remain
3,072,000 B. It adds no sample storage, callback allocation, or fixed
algorithmic latency. Human listening, physical XR1 behavior, installed
firmware/Simple Looper applicability, physical Windows output, and sustained
Android/Linux/Windows device timing remain manual checks.

"""

CHECKLIST_HEADING = "## XR1 Phrase Looper Double during overdubbing — 2026-12-13"


def replace_once(content: str, old: str, new: str, label: str) -> str:
    if new in content:
        if content.count(new) != 1:
            raise SystemExit(f"updated {label} text occurs more than once")
        return content
    if content.count(old) != 1:
        raise SystemExit(f"expected one original {label} marker; inspect before applying")
    return content.replace(old, new, 1)


def insert_before_once(content: str, marker: str, addition: str, label: str) -> str:
    if addition.strip() in content:
        if content.count(addition.strip()) != 1:
            raise SystemExit(f"{label} section occurs more than once")
        return content
    if content.count(marker) != 1:
        raise SystemExit(f"expected one {label} insertion point")
    return content.replace(marker, addition.rstrip() + "\n\n" + marker, 1)


def append_once(content: str, heading: str, section: str, label: str) -> str:
    if heading in content:
        if content.count(heading) != 1:
            raise SystemExit(f"{label} heading occurs more than once")
        if section.strip() not in content:
            raise SystemExit(f"{label} heading exists without its planned section")
        return content
    return content.rstrip() + "\n\n" + section.strip() + "\n"


def update_brand(content: str) -> str:
    heading = "### Double during overdubbing"
    if heading in content:
        if content.count(heading) != 1 or BRAND_SECTION.strip() not in content:
            raise SystemExit("brand/XRECER.md has an incomplete or duplicate XR1 Double-during-overdub section")
        return content
    return insert_before_once(content, BRAND_INSERTION, BRAND_SECTION,
                              "XR1 long-overdub brand")


def update_comparison(content: str) -> str:
    return insert_before_once(content, COMPARISON_INSERTION, COMPARISON_SECTION,
                              "XR1 long-overdub comparison")


def update_matrix(content: str) -> str:
    if MATRIX_MEMORY_NEW in content:
        if MATRIX_MEMORY_OLD in content:
            raise SystemExit("matrix contains both old and updated Phrase Looper memory figures")
    else:
        content = replace_once(content, MATRIX_MEMORY_OLD, MATRIX_MEMORY_NEW,
                               "Phrase Looper current memory figures")
    return replace_once(content, MATRIX_MARKER, MATRIX_ADDITION + MATRIX_MARKER,
                        "Phrase Looper matrix long-overdub entry")


def update_readme(content: str) -> str:
    return replace_once(content, README_MARKER, README_ADDITION + README_MARKER,
                        "Phrase Looper README long-overdub summary")


def update_latency(content: str) -> str:
    if LATENCY_HEADING not in content:
        return append_once(content, LATENCY_HEADING, LATENCY_SECTION,
                           "XR1 long-overdub latency section")
    if LATENCY_SECTION.strip() in content:
        return content
    if LATENCY_WINDOWS_TEXT_INTERMEDIATE in content:
        return replace_once(content, LATENCY_WINDOWS_TEXT_INTERMEDIATE,
                            LATENCY_WINDOWS_TEXT_NEW,
                            "XR1 long-overdub MinGW validation target wording")
    return replace_once(content, LATENCY_WINDOWS_TEXT_OLD, LATENCY_WINDOWS_TEXT_NEW,
                        "XR1 long-overdub Windows validation target wording")


def update_state(state: dict[str, object], commit: str) -> dict[str, object]:
    result = copy.deepcopy(state)
    current = result.get("current_checkpoint", {})
    latest = result.get("latest_audit", {})
    completed = result.get("completed_checkpoints", [])
    queued = result.get("next_research", [])
    if current.get("name") == CHECKPOINT_NAME and latest.get("name") == CHECKPOINT_NAME:
        verify_state(result, commit)
        return result
    if current.get("name") != PREVIOUS_NAME or latest.get("name") != PREVIOUS_NAME:
        raise SystemExit("current XR1 research item changed; inspect before applying")
    if (not isinstance(completed, list) or len(completed) != 220 or
            completed[-1].get("name") != PREVIOUS_NAME):
        raise SystemExit("research history changed; inspect before applying")
    if not isinstance(queued, list) or len(queued) != 19:
        raise SystemExit("expected to preserve all 19 queued research items")

    old_current = copy.deepcopy(current)
    audit = copy.deepcopy(latest)
    audit.update({
        "name": CHECKPOINT_NAME,
        "date": CHECKPOINT_DATE,
        "device": "XRecer XR1 User Manual V1.1.0 Looper page checked 2026-12-13; installed firmware and Simple Looper applicability unknown.",
        "feature": "Project-authored Double during overdubbing on existing Phrase Looper ID 60; no new picker row or active model-count change.",
        "category": "Loop & performance",
        "picker_index": 60,
        "display_number": 61,
        "documented_controls": (
            "The official XR1 User Manual V1.1.0 Looper page says that if an overdub runs longer than the original loop, Doubler "
            "repeats the original loop automatically to match; its example records a four-bar melody over a one-bar loop. It says "
            "Cut can delete audio after a selected point. Exact extension/stop mechanics, Simple Looper applicability, and installed "
            "firmware are not established."
        ),
        "project_controls": (
            "Existing Phrase Looper ID 60 has a project-authored Double-during-overdub action. It arms extension for the next loop "
            "boundary, repeats the pre-overdub loop under appended captured input, and grows the logical loop after each complete "
            "pass. Stop mid-extension retains only captured frames; capacity stops at its boundary. No XR1 UI, setting, firmware, "
            "DSP, or sound parity is claimed."
        ),
        "status": (
            f"Implementation commit {commit} is published on upstream origin/main. Native, HeadlessChrome/WASM local-guitar, focused "
            "WASAPI processor, MinGW, and paired callback benchmark checks pass. Source-qualified comparison, checklist, and research "
            "records pass; human listening and physical-device checks remain open."
        ),
        "verification": {
            "native": (
                "make -s test-phrase-looper passes long-overdub repeated-base capture, geometric extension, Single Play boundary "
                "stop, undo, mid-extension truncation, full-capacity initialization, fixed memory, and zero process allocations. "
                "Maximum stereo native state is 3,072,328 B."
            ),
            "browser": (
                "make -s web-test-phrase-looper passes HeadlessChrome 151 with local prerecorded Guitar-TECHS DI. The regression "
                "captures 65,536 frames, extends to 131,072, verifies undo/redo frame counts, and checks unchanged 3,072,248 B "
                "browser/WASM effect memory. This is automated browser playback/capture coverage, not a human listening score."
            ),
            "windows": (
                "make -s test-phrase-looper-wasapi passes the Windows processor command route, repeated-base sample checks, and zero "
                "callback allocations. Physical Windows endpoint playback remains untested."
            ),
            "windows_cross_build": "make -s windows-cross-build passes the MinGW build.",
            "performance": (
                "AMD Ryzen 9 5950X Linux Release, 48 kHz stereo, 128 frames, 2.666667 ms deadline; paired run with 64 warm-up and "
                "1,400 measured callbacks per profile. At 24,000 source frames, baseline p50/p95/p99/p99.9/max callback-budget use "
                "was 0.033000/0.039000/0.039375/0.040500/0.202163%; armed long-overdub extension measured "
                "0.037125/0.042750/0.043125/0.046875/0.231750%. The p95 delta was +0.003750 percentage points; both profiles had "
                "zero deadline misses. The extension profile had 96,000 committed frames while recording the following extension."
            ),
            "memory_latency": (
                "The feature adds 8 B of native and browser/WASM state: 3,072,328 B native and 3,072,248 B WASM at maximum stereo "
                "capacity. The two fixed sample buffers remain 3,072,000 B. No sample storage, processing allocation, or fixed "
                "algorithmic latency is added."
            ),
            "documentation": (
                "brand/XRECER.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, README.md, LATENCY_AND_QUALITY.md, "
                "IMPLEMENTATION_CHECKLIST.md, and research-state.json record the exact-model manual behavior, project mapping, "
                "measurements, and remaining manual checks. Independent cursors and all 19 queued research items are preserved."
            ),
        },
        "remaining": [
            "The manual does not specify exact extension/stop mechanics or establish Simple Looper applicability; installed firmware remains unknown.",
            "Human listening, physical XR1 comparison, physical Windows endpoint playback, and sustained Android/Linux/Windows target-device timing remain manual.",
            "Continue the exact-model XR1 V1.1 effect/control audit after this looper workflow.",
        ],
        "qualification": (
            "The XR1 manual documents automatic original-loop repetition during an overdub that outlasts the loop and a four-bars-over-one-bar "
            "example, but not the project's boundary-by-boundary extension, stop/capacity behavior, DSP, or firmware. The project implementation "
            "is limited to Phrase Looper ID 60. No XR1 UI, settings, firmware, DSP, or sound parity is claimed; Simple Looper applicability and "
            "installed firmware remain unknown."
        ),
    })

    official = audit.get("official_sources", [])
    if not isinstance(official, list):
        raise SystemExit("official XR1 sources are not a list")
    revision = (
        "XRecer XR1 User Manual V1.1.0 Looper page; checked 2026-12-13. Documents Doubler repeating the original loop when an overdub "
        "outlasts it (four bars over one bar example) and Cut after doubling; does not establish exact project mechanics, Simple Looper "
        "applicability, or installed firmware."
    )
    source = next((item for item in official if isinstance(item, dict) and item.get("url") == MANUAL_URL), None)
    if source is None:
        official.append({"title": "XRecer XR1 User Manual V1.1.0 — Looper page", "url": MANUAL_URL, "revision": revision})
    else:
        source["revision"] = revision
    audit["official_sources"] = official
    source_urls = audit.get("source_urls", [])
    if not isinstance(source_urls, list):
        raise SystemExit("source_urls is not a list")
    if MANUAL_URL not in source_urls:
        source_urls.append(MANUAL_URL)
    audit["source_urls"] = source_urls
    official_source = audit.get("official_source", {})
    source_url_list = official_source.get("urls", []) if isinstance(official_source, dict) else []
    if not isinstance(source_url_list, list):
        raise SystemExit("official_source.urls is not a list")
    if MANUAL_URL not in source_url_list:
        source_url_list.append(MANUAL_URL)
    audit["official_source"] = {"urls": source_url_list}

    result["previous_checkpoint"] = old_current
    result["current_checkpoint"] = {
        "name": CHECKPOINT_NAME,
        "date": CHECKPOINT_DATE,
        "category": "Loop & performance",
        "picker_index": 60,
        "display_number": 61,
        "status": audit["status"],
    }
    result["latest_audit"] = audit
    result["completed_checkpoints"].append(copy.deepcopy(audit))
    result["previous_checkpoint_commit"] = commit
    result["continuation_cursor"] = {
        "task": "Flagship effects implementation and capability audit",
        "next_device": "XRecer XR1",
        "next_feature": (
            "Continue the exact-model XR1 V1.1 control audit after Double during overdubbing: verify whether Doubler applies to Simple Looper, "
            "then inspect the remaining source-supported control gaps. Do not infer settings, installed firmware, or parity."
        ),
        "qualification": (
            "The XR1 V1.1.0 manual says Doubler repeats the original loop when an overdub outlasts it, with a four-bars-over-one-bar example; "
            "exact project mechanics, Simple Looper applicability, and installed firmware remain unknown. Preserve separate expression-volume, "
            "footswitch-display, capability-audit, general-research, and manual-check queues."
        ),
    }

    active = result.get("active_goal_checkpoints", [])
    if not isinstance(active, list):
        raise SystemExit("active_goal_checkpoints is not a list")
    previous_active = [item for item in active if item.get("name") == PREVIOUS_NAME]
    if len(previous_active) != 1:
        raise SystemExit("expected exactly one active Doubler Level checkpoint")
    active.remove(previous_active[0])
    active.append({
        "name": ACTIVE_NAME,
        "feature": audit["feature"],
        "category": audit["category"],
        "picker_index": audit["picker_index"],
        "display_number": audit["display_number"],
        "status": audit["status"],
        "verification": copy.deepcopy(audit["verification"]),
        "remaining": copy.deepcopy(audit["remaining"]),
        "qualification": audit["qualification"],
        "official_sources": copy.deepcopy(official),
        "source_urls": copy.deepcopy(source_urls),
    })
    result["active_goal_checkpoints"] = active
    result["updated"] = CHECKPOINT_DATE
    verify_state(result, commit)
    return result


def verify_state(state: dict[str, object], commit: str) -> None:
    completed = state.get("completed_checkpoints", [])
    if (state.get("current_checkpoint", {}).get("name") != CHECKPOINT_NAME or
            state.get("latest_audit", {}).get("name") != CHECKPOINT_NAME or
            not isinstance(completed, list) or len(completed) != 221 or
            completed[-1].get("name") != CHECKPOINT_NAME or
            state.get("previous_checkpoint", {}).get("name") != PREVIOUS_NAME or
            state.get("previous_checkpoint_commit") != commit or
            len(state.get("next_research", [])) != 19):
        raise SystemExit("XR1 long-overdub research-state checkpoint failed verification")
    latest = state["latest_audit"]
    if MANUAL_URL not in latest.get("source_urls", []):
        raise SystemExit("XR1 Looper manual source is missing from the ledger")
    matches = [item for item in state.get("active_goal_checkpoints", []) if item.get("name") == ACTIVE_NAME]
    if len(matches) != 1:
        raise SystemExit("active XR1 long-overdub checkpoint is missing or duplicated")


def load_state(root: Path) -> dict[str, object]:
    return json.loads((root / STATE_PATH).read_text(encoding="utf-8"))


def implementation_commit(root: Path = ROOT) -> str:
    required = {
        "apps/phrase_looper_bench.cpp",
        "include/tabletfx/effects/looper.hpp",
        "tests/test_looper.cpp",
        "tests/test_wasapi_live_effect_processor.cpp",
        "web/app.js",
        "web/index.html",
    }
    candidates = subprocess.run(
        ["git", "log", "--format=%H", "--", *sorted(required)], cwd=root,
        text=True, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    ).stdout.splitlines()
    for candidate in candidates:
        if not re.fullmatch(r"[0-9a-f]{40}", candidate):
            continue
        paths = subprocess.run(
            ["git", "show", "--format=", "--name-only", candidate], cwd=root,
            text=True, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        ).stdout.splitlines()
        if required.issubset(set(paths)):
            return candidate
    raise SystemExit("no published commit contains the validated long-overdub implementation paths")


def render_outputs(root: Path, commit: str) -> dict[Path, str]:
    brand = update_brand((root / BRAND_PATH).read_text(encoding="utf-8"))
    comparison = update_comparison((root / COMPARISON_PATH).read_text(encoding="utf-8"))
    matrix = update_matrix((root / MATRIX_PATH).read_text(encoding="utf-8"))
    readme = update_readme((root / README_PATH).read_text(encoding="utf-8"))
    latency = update_latency((root / LATENCY_PATH).read_text(encoding="utf-8"))
    checklist_section = f"""{CHECKLIST_HEADING}

- [x] Recheck the exact-model XR1 V1.1.0 Looper page: if overdubbing outlasts the original loop, Doubler repeats the original loop to match; the manual gives a four-bars-over-one-bar example. Exact extension/stop mechanics, installed firmware, and Simple Looper applicability remain unknown.
- [x] Implement project-authored Double during overdubbing in existing Phrase Looper ID 60; repeat the pre-overdub loop under appended input, extend only after full passes, retain captured frames on partial stop, and stop at fixed capacity. No new picker row or active model-count change.
- [x] `make -s test-phrase-looper` passes native repeated-base, extension, Single Play boundary, undo, partial stop, full-capacity tail, fixed-memory, and zero-allocation coverage.
- [x] `make -s web-test-phrase-looper` passes HeadlessChrome/WASM using local prerecorded Guitar-TECHS DI: 65,536 to 131,072 frames, undo/redo restoration, and unchanged 3,072,248 B effect state.
- [x] `make -s test-phrase-looper-wasapi` and `make -s windows-cross-build` pass the Windows processor command path, sample checks, zero callback allocations, and MinGW build. Physical Windows endpoint playback remains manual.
- [x] Paired 48 kHz stereo/128-frame Ryzen 9 5950X Release benchmark: 0.039000% baseline and 0.042750% extended p95 callback budget (+0.003750 percentage points), zero misses, and 3,072,328 B fixed native state; WASM state 3,072,248 B. No added sample storage or fixed latency.
- [x] Synchronize XR1 brand, flagship comparison, effect matrix, README, latency notes, research ledger, and this checklist; preserve 19 queued research items and independent cursors.
- [x] Publish implementation commit `{commit}` and source-qualified documentation/research checkpoint to verified upstream `main`; verify zero ahead/behind.
- [ ] Human listening, physical XR1 behavior, installed firmware and Simple Looper applicability, physical Windows endpoint playback, and sustained Android/Linux/Windows target-device timing remain open.

"""
    checklist = append_once((root / CHECKLIST_PATH).read_text(encoding="utf-8"), CHECKLIST_HEADING,
                            checklist_section, "XR1 long-overdub checklist")
    state = update_state(json.loads((root / STATE_PATH).read_text(encoding="utf-8")), commit)
    return {
        root / BRAND_PATH: brand,
        root / COMPARISON_PATH: comparison,
        root / MATRIX_PATH: matrix,
        root / README_PATH: readme,
        root / LATENCY_PATH: latency,
        root / CHECKLIST_PATH: checklist,
        root / STATE_PATH: json.dumps(state, ensure_ascii=False, indent=2) + "\n",
    }


def write_atomically(path: Path, content: str) -> None:
    temporary_path: str | None = None
    try:
        descriptor, temporary_path = tempfile.mkstemp(
            prefix=f".{path.name}.xr1-long-overdub.", suffix=".tmp", dir=path.parent
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            output.write(content)
            output.flush()
            os.fsync(output.fileno())
        os.chmod(temporary_path, path.stat().st_mode)
        if path.name == STATE_PATH:
            json.loads(Path(temporary_path).read_text(encoding="utf-8"))
        os.replace(temporary_path, path)
    finally:
        if temporary_path and os.path.exists(temporary_path):
            os.unlink(temporary_path)


def main() -> None:
    modes = {"plan", "apply", "verify"}
    if len(sys.argv) != 2 or sys.argv[1] not in modes:
        raise SystemExit("usage: make plan-xr1-long-overdub-checkpoint | apply-xr1-long-overdub-checkpoint | verify-xr1-long-overdub-checkpoint")
    mode = sys.argv[1]
    commit = implementation_commit()
    outputs = render_outputs(ROOT, commit)
    changed = [path for path, content in outputs.items() if path.read_text(encoding="utf-8") != content]
    if mode == "plan":
        print(f"Implementation commit: {commit}")
        print(f"Research checkpoint: {PREVIOUS_NAME} -> {CHECKPOINT_NAME}")
        print("Research history: 220 -> 221; all 19 queued items and independent cursors are preserved")
        if changed:
            print("Files to update:")
            for path in changed:
                print(f"  {path.relative_to(ROOT)}")
        else:
            print("Documentation and research ledger are already synchronized.")
        return
    if mode == "verify":
        verify_state(json.loads((ROOT / STATE_PATH).read_text(encoding="utf-8")), commit)
        if changed:
            raise SystemExit("checkpoint files differ from the reviewed plan: " + ", ".join(path.name for path in changed))
        print("XR1 Phrase Looper long-overdub documentation and research ledger verified.")
        return
    for path, content in outputs.items():
        if path.read_text(encoding="utf-8") != content:
            write_atomically(path, content)
    verify_state(json.loads((ROOT / STATE_PATH).read_text(encoding="utf-8")), commit)
    print("Applied and verified XR1 Phrase Looper long-overdub documentation and research checkpoint.")


if __name__ == "__main__":
    main()
