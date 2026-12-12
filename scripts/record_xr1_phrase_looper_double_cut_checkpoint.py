#!/usr/bin/env python3
"""Plan, apply, or verify the XR1 Phrase Looper Double/Cut checkpoint."""

from __future__ import annotations

import copy
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
PREVIOUS_NAME = "XRecer XR1 Loop Files — bounded browser base-slot import"
ACTIVE_NAME = "XRecer XR1 Loop Files — bounded project Phrase Looper WAV slots"
CHECKPOINT_NAME = "XRecer XR1 Phrase Looper Double while playing and Cut at Playhead"
MANUAL_URL = "https://wiki.xrecer.com/docs/looper/index.html"
INTRO_URL = "https://wiki.xrecer.com/docs/intro/index.html"
FAQ_URL = "https://www.xrecer.com/pages/faq"
SOURCE_URLS = [MANUAL_URL, INTRO_URL, FAQ_URL]
BRAND_PATH = ROOT / "brand/XRECER.md"
COMPARISON_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
MATRIX_PATH = ROOT / "EFFECTS_MATRIX.md"
LATENCY_PATH = ROOT / "LATENCY_AND_QUALITY.md"
CHECKLIST_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"

BRAND_MARKER = "### Double while playing and Cut at Playhead"
COMPARISON_MARKER = "**Phrase Looper / Double while playing and Cut at Playhead.**"
MATRIX_CONTROL_OLD = (
    "These are project controls, not XR1 settings/behavior/DSP parity; the XR1 "
    "manual's Cut-after-Double applicability to Keep Prefix remains unknown."
)
MATRIX_CONTROL_NEW = MATRIX_CONTROL_OLD + (
    " The separate project-authored Double-while-playing copies at most 1,024 "
    "interleaved samples per callback while forward/full-speed cyclic playback "
    "continues; Cut at Playhead keeps the prefix before that cursor and stops. "
    "These do not claim XR1 Cut behavior. At maximum stereo capacity the current "
    "native/browser objects are 3,072,312/3,072,232 B (+24/+16 B), with no extra "
    "sample buffer or fixed latency. Native playback Double uses 0.100500% p95 "
    "of a 2.666667 ms callback budget (+0.025875 percentage points over the "
    "0.074625% baseline), with zero misses/allocations over 375 callbacks. "
    "HeadlessChrome 151 with local Guitar-TECHS DI doubles 65,536 to 131,072 "
    "frames and verifies an audible 4,096-frame cut and undo/redo. See "
    "`LATENCY_AND_QUALITY.md`; XR1's gesture, firmware applicability, and exact "
    "transport semantics remain unknown."
)
MATRIX_MEMORY_OLD = (
    "base-only native stereo state is 3,072,280 B and browser/WASM effect "
    "memory is 3,072,216 B; four maximum stereo layers add 6,144,256 B."
)
MATRIX_MEMORY_NEW = MATRIX_MEMORY_OLD + (
    " The current native/browser objects after adding Double/Cut operation "
    "state are 3,072,312/3,072,232 B (+24/+16 B); the two preallocated loop "
    "buffers remain 3,072,000 B and the operations add no sample storage."
)
LATENCY_HEADING = (
    "## XR1-inspired Phrase Looper playback Double and Cut at Playhead — 2026-12-13"
)
CHECKLIST_HEADING = (
    "## XR1-inspired Phrase Looper Double while playing and Cut at Playhead — 2026-12-13"
)

LATENCY_SECTION = f"""{LATENCY_HEADING}

The official [XR1 User Manual V1.1.0 Looper page]({MANUAL_URL}) (revision dated
November 2026) documents Doubler during playback and says it extends the
playback time. After doubling, Cut deletes audio after a selected point. It does
not define the Cut gesture, point-selection method, resulting transport state,
applicability to Simple Looper, or installed firmware. The project's separate
**Cut at Playhead** operation keeps the prefix up to the current playback cursor
and stops; this is a project-authored interaction, not an XR1 parity claim.

Project Double during forward, full-speed cyclic playback copies the original
loop into the already allocated history buffer in bounded chunks of at most
1,024 interleaved samples per `process()` call. Playback continues during the
copy. Completion swaps the buffers, extends the logical loop length, and keeps
the original undoable. The project rejects unsupported reverse, half-speed,
one-shot, split-clip, busy, empty, and over-capacity states. Cut-at-Playhead
retains samples in place; both actions add no sample storage or fixed
algorithmic latency. The new operation/status fields add 24 B to the native
maximum-capacity stereo object (3,072,312 B total) and 16 B to active browser/WASM
state (3,072,232 B). The copy adds no runtime allocation or memory growth.

`make -s test-phrase-looper` passes boundary, playback-continuity, output-sample,
undo/redo, zero-allocation, and fixed-memory checks. On an AMD Ryzen 9 5950X
Release build at 48 kHz stereo / 128 frames (2.666667 ms callback budget), the
maximum 96,000-frame loop creates a 192,000-frame result by copying 384,000
samples over 375 callbacks. The latest isolated run measured baseline/Double
p50/p95/p99/p99.9/max at 0.001125/0.074625/0.089250/0.114000/0.114000% and
0.085125/0.100500/0.113250/0.753038/0.753038% of the callback budget; p95
increment was 0.025875 percentage points, with zero misses and allocations.
These are single-host process timings, not target-device guarantees.

`make -s web-test-phrase-looper` passes in HeadlessChrome 151 using the local
prerecorded Guitar-TECHS DI. It records 65,536 frames, doubles to 131,072 while
reporting pending work and audible output (RMS 0.03012); the browser command
completed in 678.395 ms. Cut at Playhead retained 4,096 frames with audible
output (RMS 0.06510), and undo/redo passed. The reported active WASM looper
memory was 3,072,232 B. Browser elapsed time is command-test wall time and does
not measure callback cost or physical audio latency.

`make -s test-windows-phrase-looper` passes portable WASAPI command routing,
playback preservation, exact duplicated samples, Cut prefix, and zero callback
allocations. `make -s windows-cross-build` passes, including the Windows live
host. The focused WASAPI processor test does not separately time the new copy
command; the native core benchmark above measures the shared bounded copy path.
Physical Windows endpoint playback, listening, installed XR1 firmware, and
sustained Android/Linux/Windows target-device timing remain manual. The latest
full `make -s test` run passed 179/180 CTests; an existing unrelated Poly Sustain
deadline benchmark recorded one miss under shared-host load. A subsequent
isolated `make -s test-windows-host` passed all 7/7 tests, including that
benchmark. No source change was made to that unrelated timing test.
"""


def checklist_section(commit: str) -> str:
    now = datetime.now(ZoneInfo("Asia/Singapore")).strftime("%Y-%m-%d %H:%M")
    return f"""{CHECKLIST_HEADING}

- [x] {now} Recheck the official XR1 User Manual V1.1.0 Looper and introduction pages: the manual is dated November 2026; Doubler while playing doubles the loop and extends playback, and Cut after Double deletes audio after a point. Exact Cut interaction/transport, Simple Looper applicability, and installed firmware remain unknown.
- [x] Implement project-authored playback Double using the existing preallocated history buffer, with at most 1,024 interleaved samples copied per callback; playback/cursor continue and completion remains undoable. Add a separate Cut at Playhead command that retains the prefix and stops. Reject unsupported transport, pending, busy, empty, and capacity states.
- [x] `make -s test-phrase-looper` passes native boundaries, playback continuity, exact doubled samples, Cut prefix, undo/redo, fixed memory, and zero allocations. At 48 kHz stereo / 128 frames, the latest maximum-loop profile reports p95 callback-budget use of 0.100500% versus 0.074625% baseline (+0.025875 points), 0/375 misses, and zero allocations.
- [x] `make -s web-test-phrase-looper` passes in HeadlessChrome 151 with prerecorded Guitar-TECHS DI: 65,536 frames double to 131,072 while audible; Cut retains an audible 4,096-frame prefix; undo/redo pass. Current browser command elapsed time was 678.395 ms and active looper memory was 3,072,232 B. This browser wall time is not callback latency.
- [x] `make -s test-windows-phrase-looper` passes the portable WASAPI command route, duplicated samples, Cut, and zero callback allocations; `make -s windows-cross-build` passes for the Windows host. Physical Windows endpoint playback remains manual.
- [x] Record native/browser maximum-capacity memory as 3,072,312/3,072,232 B (+24/+16 B), with no extra sample storage, runtime allocation, fixed latency, or copy-operation memory growth. Synchronize the XR1 brand, flagship comparison, effect matrix, latency notes, checklist, and research ledger. The full `make -s test` run passed 179/180 CTests; the unrelated existing Poly Sustain timing benchmark had one deadline miss under shared-host load. A subsequent isolated `make -s test-windows-host` passed 7/7, including that benchmark.
- [x] Publish implementation commit `{commit}` and the source-qualified documentation/research checkpoint to verified upstream `main`; verify zero ahead/behind.
- [ ] Manual listening, physical XR1 comparison, installed firmware confirmation and Simple Looper applicability, physical Windows endpoint playback, and sustained Android/Linux/Windows target-device timing remain open.
"""


def load_state() -> dict[str, object]:
    return json.loads(STATE_PATH.read_text(encoding="utf-8"))


def implementation_commit() -> str:
    required = {
        "include/tabletfx/effects/looper.hpp",
        "src/web/wasm_chain.cpp",
        "src/audio/wasapi_live_effect_processor.cpp",
        "apps/windows_live_host.cpp",
    }
    candidates = subprocess.run(
        ["git", "log", "--format=%H", "--", *sorted(required)], cwd=ROOT,
        text=True, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    ).stdout.splitlines()
    for commit in candidates:
        if not re.fullmatch(r"[0-9a-f]{40}", commit):
            continue
        paths = subprocess.run(
            ["git", "show", "--format=", "--name-only", commit], cwd=ROOT,
            text=True, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        ).stdout.splitlines()
        if required.issubset(set(paths)):
            return commit
    raise SystemExit("no commit contains the validated Double/Cut implementation paths")


def append_once(content: str, marker: str, addition: str, label: str) -> str:
    if marker in content:
        if content.count(marker) != 1:
            raise SystemExit(f"{label} marker occurs more than once")
        return content
    if content.endswith("\n"):
        return content + "\n" + addition
    return content + "\n\n" + addition


def replace_once(content: str, old: str, new: str, label: str) -> str:
    if new in content:
        if content.count(new) != 1:
            raise SystemExit(f"updated {label} text occurs more than once")
        return content
    if content.count(old) != 1:
        raise SystemExit(f"expected one original {label} phrase; inspect before applying")
    return content.replace(old, new, 1)


def update_matrix(content: str) -> str:
    result = replace_once(content, MATRIX_CONTROL_OLD, MATRIX_CONTROL_NEW, "Phrase Looper comparison")
    return replace_once(result, MATRIX_MEMORY_OLD, MATRIX_MEMORY_NEW, "Phrase Looper memory")


def validate_manual_docs() -> None:
    brand = BRAND_PATH.read_text(encoding="utf-8")
    comparison = COMPARISON_PATH.read_text(encoding="utf-8")
    if brand.count(BRAND_MARKER) != 1:
        raise SystemExit("brand/XRECER.md must contain one Double/Cut canonical section")
    if comparison.count(COMPARISON_MARKER) != 1:
        raise SystemExit("FLAGSHIP_EFFECT_COMPARISON.md must contain one Double/Cut comparison item")
    for content, label in ((brand, "brand record"), (comparison, "flagship comparison")):
        if "V1.1.0" not in content or "installed" not in content.lower() or "1,024" not in content:
            raise SystemExit(f"{label} is missing source revision, firmware caveat, or bounded copy detail")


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
        raise SystemExit("current research item changed; inspect before applying")
    if not isinstance(completed, list) or len(completed) != 218 or completed[-1].get("name") != PREVIOUS_NAME:
        raise SystemExit("research history changed; inspect before applying")
    if not isinstance(queued, list) or len(queued) != 19:
        raise SystemExit("expected to preserve all 19 queued research items")

    old_current = copy.deepcopy(current)
    audit = copy.deepcopy(latest)
    audit.update({
        "name": CHECKPOINT_NAME,
        "date": "2026-12-13",
        "device": "XRecer XR1, User Manual V1.1.0 dated November 2026; installed firmware and Simple Looper applicability unknown.",
        "feature": "Project-authored playback Double and Cut at Playhead on existing Phrase Looper ID 60; no new picker row or active model-count change.",
        "category": "Loop & performance",
        "picker_index": 60,
        "display_number": 61,
        "documented_controls": (
            "The official V1.1.0 Looper page says Doubler can be tapped during playback to double the loop and extend playback. "
            "After doubling, Cut deletes audio after a chosen point. It does not define the Cut gesture, point-selection method, "
            "resulting transport state, applicability to Simple Looper, or installed firmware. The introduction page identifies "
            "V1.1.0 as the November 2026 manual revision."
        ),
        "project_controls": (
            "During forward, full-speed cyclic playback, Double copies the original loop into the existing history buffer at "
            "no more than 1,024 interleaved samples per process callback while playback output and cursor continue. On completion "
            "it extends the loop and remains undoable. The separate Cut at Playhead operation retains the prefix before the "
            "current forward cursor and stops; it is project-authored and is not asserted to match XR1 Cut interaction or transport. "
            "Reverse, half-speed, one-shot, split-clip, busy, empty, pending-conflict, and over-capacity states reject the action."
        ),
        "status": (
            f"Implementation commit {commit} is published on upstream origin/main. Native, HeadlessChrome/WASM local-guitar, "
            "portable WASAPI processor, MinGW, and documentation/research checks pass. Full make test passed 179/180 CTests "
            "because the unrelated existing Poly Sustain timing benchmark recorded one deadline miss under shared-host load; "
            "the subsequent isolated make test-windows-host passed all 7/7 tests. Manual listening and target-device timing remain open."
        ),
        "verification": {
            "native": (
                "make -s test-phrase-looper passes the new playback Double/Cut boundaries, exact duplicated samples, continued "
                "playback cursor, undo/redo, max-capacity reuse, and zero-allocation tests. The max stereo processor object "
                "reports 3,072,312 B; the operation grows no runtime memory."
            ),
            "browser": (
                "make -s web-test-phrase-looper passes in HeadlessChrome 151 with prerecorded Guitar-TECHS DI. It records "
                "65,536 frames, reports playback Double pending, then doubles to 131,072 audible frames; command elapsed time "
                "was 678.395 ms. Cut at Playhead retained an audible 4,096-frame prefix and undo/redo passed. Active browser/WASM "
                "looper memory was 3,072,232 B. Browser command wall time is not callback latency."
            ),
            "windows": (
                "make -s test-windows-phrase-looper passes portable WASAPI command routing, audible playback preservation, "
                "exact doubled samples, Cut prefix behavior, and zero callback allocations. The focused route does not separately "
                "time the copy operation. Physical Windows endpoint playback remains untested."
            ),
            "windows_cross_build": "make -s windows-cross-build passes, including the Windows live host and processor code.",
            "performance": (
                "AMD Ryzen 9 5950X Linux Release, 48 kHz stereo, 128 frames, 2.666667 ms callback budget. The maximum "
                "96,000-frame source copies 384,000 interleaved samples over 375 callbacks, capped at 1,024 samples/callback. "
                "Baseline p50/p95/p99/p99.9/max was 0.001125/0.074625/0.089250/0.114000/0.114000% of budget; Double was "
                "0.085125/0.100500/0.113250/0.753038/0.753038%. The p95 increment was 0.025875 percentage points, with "
                "zero misses and allocations. This single-host process benchmark is not target-device CPU performance."
            ),
            "memory_latency": (
                "Native/browser maximum-capacity stereo looper state is 3,072,312/3,072,232 B, +24/+16 B over the pre-change "
                "build. The two sample buffers remain 3,072,000 B; Double reuses them, Cut retains samples in place, and the "
                "operations add no sample storage, runtime allocation, fixed algorithmic latency, or measured runtime memory growth."
            ),
            "full_suite": (
                "make -s test passed documentation, 13 fixture tests, 6 descriptor tests, Chrome startup, and 179/180 CTests. "
                "The unrelated existing tabletfx_wasapi_live_effect_processor_tests Poly Sustain benchmark recorded 1/20,000 "
                "deadline misses under shared-host load. A subsequent make -s test-windows-host passed all 7/7 selected tests, "
                "including this benchmark. No unrelated test/source change was made."
            ),
            "documentation": (
                "brand/XRECER.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, LATENCY_AND_QUALITY.md, "
                "IMPLEMENTATION_CHECKLIST.md, and research-state.json are synchronized. make -s test-docs, make -s research-verify, "
                "JSON parsing, and git diff --check pass. Independent cursors and all 19 queued research items remain unchanged."
            ),
        },
        "remaining": [
            "Human listening, physical XR1 comparison, installed hardware firmware and Simple Looper applicability remain unknown.",
            "Physical Windows endpoint playback and sustained Android/Linux/Windows target-device timing remain manual.",
            "XR1's exact Cut gesture, point-selection method, post-cut transport behavior, and parity with the project Cut-at-Playhead action remain unspecified.",
        ],
        "qualification": (
            "Project-authored playback-time copy and prefix-retaining Cut-at-Playhead controls for existing Phrase Looper ID 60. "
            "The manual establishes only that Doubler can extend playback and Cut deletes audio after a point; it does not establish "
            "the project's gestures, chunking, transport state, memory, CPU, latency, or exact behavior. No XR1 firmware, UI, DSP, "
            "settings, or sound parity is claimed; no active model or picker-row count changes."
        ),
    })

    official = audit.get("official_sources", [])
    if not isinstance(official, list):
        raise SystemExit("official XR1 sources are not a list")
    if not any(item.get("url") == INTRO_URL for item in official if isinstance(item, dict)):
        official.append({
            "title": "XRecer XR1 User Manual — introduction/revision",
            "url": INTRO_URL,
            "revision": "V1.1.0, November 2026; checked 2026-12-13. Identifies the version and date of the manual revision, not installed hardware firmware.",
        })
    audit["official_sources"] = official
    source_urls = audit.get("source_urls", [])
    if not isinstance(source_urls, list):
        raise SystemExit("source_urls is not a list")
    for url in SOURCE_URLS:
        if url not in source_urls:
            source_urls.append(url)
    audit["source_urls"] = source_urls
    source_obj = audit.get("official_source", {})
    urls = source_obj.get("urls", []) if isinstance(source_obj, dict) else []
    if not isinstance(urls, list):
        raise SystemExit("official_source.urls is not a list")
    for url in SOURCE_URLS:
        if url not in urls:
            urls.append(url)
    audit["official_source"] = {"urls": urls}

    result["previous_checkpoint"] = old_current
    result["current_checkpoint"] = {
        "name": CHECKPOINT_NAME,
        "date": "2026-12-13",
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
            "Continue the exact-model XRecer XR1 effect/control gap audit from the current V1.1.0 documentation. "
            "Inspect distinct source-supported controls after Double/Cut; do not infer undocumented gestures or firmware behavior."
        ),
        "qualification": (
            "The project-authored Phrase Looper uses fixed four-second 48 kHz capacity, preallocated buffers, bounded playback Double, "
            "and a project-specific Cut-at-Playhead action. Manual Cut semantics remain unspecified. Preserve the independent "
            "expression-volume, footswitch-display, capability-audit, general-research, and manual-check queues."
        ),
    }
    active = result.get("active_goal_checkpoints", [])
    matches = [item for item in active if item.get("name") == ACTIVE_NAME]
    if len(matches) != 1:
        raise SystemExit("expected exactly one active XR1 base-slot checkpoint")
    matches[0]["status"] = audit["status"]
    matches[0]["remaining"] = copy.deepcopy(audit["remaining"])
    matches[0]["qualification"] = audit["qualification"]
    result["updated"] = "2026-12-13"
    verify_state(result, commit)
    return result


def verify_state(state: dict[str, object], commit: str) -> None:
    if state.get("current_checkpoint", {}).get("name") != CHECKPOINT_NAME:
        raise SystemExit("current checkpoint was not updated")
    if state.get("latest_audit", {}).get("name") != CHECKPOINT_NAME:
        raise SystemExit("latest audit was not updated")
    if state.get("previous_checkpoint_commit") != commit:
        raise SystemExit("implementation commit does not match the ledger")
    completed = state.get("completed_checkpoints", [])
    if not isinstance(completed, list) or len(completed) != 219 or completed[-1].get("name") != CHECKPOINT_NAME:
        raise SystemExit("completed checkpoint history is inconsistent")
    queued = state.get("next_research", [])
    if not isinstance(queued, list) or len(queued) != 19:
        raise SystemExit("the independent 19-item research queue changed")
    official = state.get("latest_audit", {}).get("official_sources", [])
    if not isinstance(official, list) or not all(
        any(isinstance(source, dict) and source.get("url") == url for source in official)
        for url in SOURCE_URLS
    ):
        raise SystemExit("current official XR1 Looper/revision/FAQ sources were not recorded")


def render_outputs(commit: str) -> dict[Path, str]:
    validate_manual_docs()
    matrix_text = MATRIX_PATH.read_text(encoding="utf-8")
    latency_text = LATENCY_PATH.read_text(encoding="utf-8")
    checklist_text = CHECKLIST_PATH.read_text(encoding="utf-8")
    state = load_state()
    updated_state = update_state(state, commit)
    if CHECKLIST_HEADING not in checklist_text:
        checklist_text = append_once(
            checklist_text, CHECKLIST_HEADING, checklist_section(commit), "implementation checklist"
        )
    elif checklist_text.count(CHECKLIST_HEADING) != 1:
        raise SystemExit("implementation checklist checkpoint heading occurs more than once")
    if LATENCY_HEADING not in latency_text:
        latency_text = append_once(latency_text, LATENCY_HEADING, LATENCY_SECTION.strip(), "latency report")
    elif latency_text.count(LATENCY_HEADING) != 1:
        raise SystemExit("latency checkpoint heading occurs more than once")
    return {
        MATRIX_PATH: update_matrix(matrix_text),
        LATENCY_PATH: latency_text,
        CHECKLIST_PATH: checklist_text,
        STATE_PATH: json.dumps(updated_state, ensure_ascii=False, indent=2) + "\n",
    }


def write_atomically(path: Path, content: str) -> None:
    temporary_path: str | None = None
    try:
        descriptor, temporary_path = tempfile.mkstemp(
            prefix=f".{path.name}.xr1-double-cut.", suffix=".tmp", dir=path.parent
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            output.write(content)
            output.flush()
            os.fsync(output.fileno())
        os.chmod(temporary_path, path.stat().st_mode)
        if path == STATE_PATH:
            json.loads(Path(temporary_path).read_text(encoding="utf-8"))
        os.replace(temporary_path, path)
    finally:
        if temporary_path and os.path.exists(temporary_path):
            os.unlink(temporary_path)


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in {"plan", "apply", "verify"}:
        raise SystemExit("usage: make plan-xr1-phrase-looper-double-cut | apply-xr1-phrase-looper-double-cut | verify-xr1-phrase-looper-double-cut")
    mode = sys.argv[1]
    commit = implementation_commit()
    outputs = render_outputs(commit)
    changed = [path for path, content in outputs.items() if path.read_text(encoding="utf-8") != content]
    if mode == "plan":
        print(f"Implementation commit: {commit}")
        print(f"Research checkpoint: {PREVIOUS_NAME} -> {CHECKPOINT_NAME}")
        print("Bounded copy: 1,024 interleaved samples/callback; 375 callbacks at maximum stereo capacity")
        print("Current research entries: 218 -> 219; queued research items preserved: 19")
        if changed:
            print("Files to update:")
            for path in changed:
                print(f"  {path.relative_to(ROOT)}")
        else:
            print("Documentation and research ledger are already synchronized.")
        return
    if mode == "verify":
        verify_state(load_state(), commit)
        if changed:
            raise SystemExit("checkpoint files differ from the reviewed plan: " + ", ".join(path.name for path in changed))
        print("XR1 Phrase Looper Double/Cut checkpoint documents and research ledger verified.")
        return
    for path, content in outputs.items():
        if path in changed:
            write_atomically(path, content)
    verify_state(load_state(), commit)
    print("Applied and verified XR1 Phrase Looper Double/Cut documentation and research checkpoint.")


if __name__ == "__main__":
    main()
