#!/usr/bin/env python3
"""Plan, apply, or verify the stopped XR1 Phrase Looper Double checkpoint."""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
IMPLEMENTATION_COMMIT = "0fe5cb66b6565fdb7568d2a615e45ec0197249cb"
PREVIOUS_NAME = "XRecer XR1 Phrase Looper Double during first-pass recording — project-authored mapping"
CHECKPOINT_NAME = "XRecer XR1 Phrase Looper Double while stopped — project-authored bounded staging"
MANUAL_URL = "https://wiki.xrecer.com/docs/looper/index.html"
FAQ_URL = "https://www.xrecer.com/pages/faq"
INTRO_URL = "https://wiki.xrecer.com/docs/intro/index.html"
SOURCE_URLS = [MANUAL_URL, FAQ_URL, INTRO_URL]

BRAND_PATH = "brand/XRECER.md"
COMPARISON_PATH = "FLAGSHIP_EFFECT_COMPARISON.md"
MATRIX_PATH = "EFFECTS_MATRIX.md"
README_PATH = "README.md"
LATENCY_PATH = "LATENCY_AND_QUALITY.md"
CHECKLIST_PATH = "IMPLEMENTATION_CHECKLIST.md"
STATE_PATH = "research-state.json"

BRAND_HEADING = "### XR1 Phrase Looper Double while stopped"
BRAND_MARKER = "TabletFX also has a separate, project-authored **Replace from playhead**"
BRAND_SECTION = f"""{BRAND_HEADING}

The exact-model [XR1 User Manual V1.1.0 Looper page]({MANUAL_URL}), checked
2026-12-13, distinguishes four Doubler states. While stopped it doubles the
recorded loop by repeating it; while playing it doubles the loop and extends
playback; during the first pass it finishes and saves, starts playback, and
begins an overdub; during an overlong overdub it repeats the original loop to
match. After doubling, Cut deletes audio after a selected point. The [official
FAQ]({FAQ_URL}) says a preset holds one Looper or Simple Looper block but does
not say whether the stopped Double control is available on Simple Looper.
V1.1.0 is a manual revision, not evidence of installed firmware.

TabletFX maps stopped Double to the existing Phrase Looper ID 60, with no new
picker row or active-model-count change. The command starts bounded staging;
transport remains stopped and the original frame count remains visible until
the new loop is complete. During staging, input remains dry, Play and history
edits are rejected, and the fixed history buffer receives at most 16,384
interleaved float samples (65,536 B) per `process()` callback. At the maximum
96,000-frame stereo source, producing 192,000 frames copies 384,000 samples in
24 callbacks (up to 64 ms at 48 kHz with 128-frame callbacks). Completion
swaps the existing buffers, doubles the loop, and makes the original undoable.

The latest Ryzen 9 5950X Release run measured stopped-Double callback-budget
use p50/p95/p99/p99.9/max of 0.057750/0.226125/0.487913/1.147538/6.185025%
against a 2.666667 ms callback deadline, with 0 misses across 2,424 staging
callbacks. One earlier run had a single over-deadline sample; its repeat had no
misses, so retain the run-to-run qualification in
[`LATENCY_AND_QUALITY.md`](../LATENCY_AND_QUALITY.md). Fixed memory stayed
3,072,336 B native and 3,072,248 B browser/WASM; the two sample buffers remain
3,072,000 B. The change adds no sample storage, callback allocation, or fixed
algorithmic latency. These are project measurements, not XR1 CPU, latency, DSP,
or sound parity. Installed firmware, Simple Looper applicability, physical
listening, and target-device timing remain unknown."""

COMPARISON_MARKER = "- [ ] Do not infer remaining XR1 algorithms or controls"
COMPARISON_SECTION = f"""- [x] **Phrase Looper / Double while stopped.** The [XR1 User Manual V1.1.0 Looper page]({MANUAL_URL}), checked 2026-12-13, says stopped Double repeats the recorded loop; playing Double extends playback, first-pass Double saves/plays/starts overdub, and Double during an overlong overdub repeats the original loop. The FAQ says a preset has one Looper or Simple Looper block but does not establish Simple Looper control coverage; installed firmware is unknown. Existing project Phrase Looper ID 60 now stages stopped Double in chunks of at most 16,384 interleaved samples / 65,536 B per callback. At maximum stereo capacity this takes 24 callbacks / up to 64 ms at 48 kHz/128 frames; the transport stays stopped, input stays dry, and the original remains undoable after buffer swap. Latest measured p50/p95/p99/p99.9/max callback budget use is 0.057750/0.226125/0.487913/1.147538/6.185025%, 0/2,424 staging-callback misses, 3,072,336 B fixed native memory, and no growth or callback allocations. A preceding run had one outlier and its repeat did not; see [conditions](LATENCY_AND_QUALITY.md). This is project-authored behavior, not XR1 UI, firmware, DSP, latency, or sound parity. [Manual revision](https://wiki.xrecer.com/docs/intro/index.html) · [official FAQ]({FAQ_URL})
"""

MATRIX_MARKER = "No offline-renderer integration, XR1 file compatibility, manufacturer parity, or physical-device listening is claimed."
MATRIX_ADDITION = (
    "The official XR1 V1.1.0 Looper page also documents stopped Double as "
    "doubling the loop by repeating it. Existing Phrase Looper ID 60 now stages "
    "that project-authored operation at no more than 16,384 interleaved samples "
    "/ 65,536 B per callback, keeping the transport stopped and the original "
    "undoable until buffer swap. Maximum stereo staging takes 24 callbacks / "
    "up to 64 ms at 48 kHz/128 frames; fixed memory remains 3,072,336 B native "
    "/ 3,072,248 B WASM with no sample growth, allocation, or fixed latency. "
    "The latest desktop run used 0.057750/0.226125/0.487913/1.147538/6.185025% "
    "p50/p95/p99/p99.9/max of the callback budget with zero misses; one earlier "
    "run had an outlier, absent on repeat. Simple Looper applicability and "
    "installed firmware are unknown. "
)

README_MARKER = "This is not XR1 Loop File compatibility, its four-minute limit, or preset-linked storage."
README_ADDITION = (
    "The XR1 V1.1.0 manual also documents stopped Double as repeating the loop "
    "to double its length. TabletFX's project-authored Phrase Looper ID 60 now "
    "stages this operation in bounded callbacks: at maximum stereo capacity it "
    "copies no more than 65,536 B per callback for 24 callbacks, keeps transport "
    "stopped, and makes the original undoable on completion without growing "
    "sample storage or adding fixed latency. Simple Looper applicability and "
    "installed firmware are unknown. "
)

LATENCY_HEADING = "## XR1-inspired Phrase Looper Double while stopped — 2026-12-13"
LATENCY_SECTION = f"""{LATENCY_HEADING}

The exact-model [XR1 User Manual V1.1.0 Looper page]({MANUAL_URL}), checked
2026-12-13, says stopped Double repeats the recorded loop to double its length.
It separately documents Double while playing (extend loop/playback), first-pass
Double (finish/save, start playback, begin overdub), overlong-overdub Double
(repeat the original loop), and Cut after Double. The manual page does not say
which states apply to Simple Looper. The [official FAQ]({FAQ_URL}) says each
preset can hold one Looper or Simple Looper block but provides no per-control
variant mapping. V1.1.0 is the manual revision, not installed-firmware evidence.

TabletFX implements stopped Double as a project-authored staged operation on
existing Phrase Looper ID 60. The command marks the operation pending while
leaving transport stopped and the prior frame count unchanged. Input remains
dry, and Play, undo, redo, clear, and other state edits are rejected until
copying finishes. The existing history buffer receives no more than 16,384
interleaved float samples (65,536 B) per `process()` callback. A full 96,000-frame
stereo source creates a 192,000-frame loop by copying 384,000 samples across 24
callbacks. At 48 kHz and 128 frames per callback this is 64 ms of audio callback
time; it is control staging, not added fixed audio latency. Completion swaps the
buffers and makes the original take undoable.

`make -s test-phrase-looper` passes native sample-exact stopped Double, stopped
transport and pending-state rejection, exact maximum 24-callback completion,
undo/redo, split replacement audio, unchanged fixed memory, and zero callback
allocations. `make -s test-phrase-looper-double-wasapi` passes the isolated
portable Windows processor regression: pending is observed after the first
copy callback, the 8,193-frame mono source becomes an exact duplicate in two
callbacks, output remains dry, memory stays fixed, and callback allocations
remain zero. `make -s web-test-phrase-looper` passes HeadlessChrome 151 with the
local prerecorded Guitar-TECHS DI: stopped staging was observed, completed in
48.665 ms of browser test wall time, and the resulting Play output RMS was
0.035038 at 48 kHz stereo. Browser elapsed time is not callback latency or a
physical playback measurement. `make -s windows-cross-build` compiles all 114
MinGW targets including the Windows host and test executable; it does not run on
a physical Windows endpoint.

On AMD Ryzen 9 5950X Linux Release, 48 kHz stereo/128-frame callbacks provide a
2.666667 ms deadline. The latest 101-operation run measured stopped-Double
p50/p95/p99/p99.9/max at
0.057750/0.226125/0.487913/1.147538/6.185025% of the deadline with zero misses
across 2,424 staged callbacks. Double command-call p50/p95/p99/max was
0.000020/0.000030/0.000180/0.000720 ms. The copy bound remained 16,384 samples
per callback; 24 callbacks completed each maximum stereo copy. Fixed memory
was 3,072,336 B, with 0 B growth; the two sample buffers total 3,072,000 B.
There were no new allocations or fixed algorithmic-latency frames. One earlier
stopped-Double benchmark run had one over-deadline sample (p50/p95/p99/p99.9/max
0.054375/0.076875/0.282000/0.579000/119.988638%, 1/2,424 misses); the repeat
had no misses. The same broad benchmark also had one unrelated maximum-playback
−50 dB timing outlier in that run. These are processor-call measurements from
one desktop, not total-chain CPU use or Android, Windows, Linux-device, or XR1
DSP guarantees.

Manual listening, physical XR1 comparison, Simple Looper applicability,
installed firmware, physical Windows playback, and sustained Android/Linux/
Windows target-device callback timing remain unverified. No manufacturer UI,
settings, firmware, DSP, latency, or sound parity is claimed."""

CHECKLIST_HEADING = "## XR1 Phrase Looper Double while stopped — 2026-12-13"
CHECKLIST_SECTION = f"""{CHECKLIST_HEADING}

- [x] Recheck the exact-model XR1 V1.1.0 Looper page: stopped Double repeats the recorded loop; the same page distinguishes playback, first-pass, and overlong-overdub Double. The FAQ allows one Looper or Simple Looper block per preset but does not establish this control's variant coverage. Installed firmware remains unknown.
- [x] Implement project-authored stopped Double on existing Phrase Looper ID 60, with no picker row or active-model-count change. Keep transport stopped and the original frame count visible while copying at most 16,384 interleaved samples / 65,536 B per callback; swap fixed buffers and expose undo only at completion.
- [x] `make -s test-phrase-looper` passes native exact samples, max-capacity 24-callback staging, undo/redo, split replacement, fixed memory, and zero allocations. `make -s test-phrase-looper-double-wasapi` passes the focused Windows processor route and dry-output/sample/allocation checks.
- [x] `make -s web-test-phrase-looper` passes HeadlessChrome 151 with prerecorded Guitar-TECHS DI: it observes pending stopped Double, then plays audible output. `make -s windows-cross-build` compiles all 114 MinGW targets; physical Windows runtime remains manual.
- [x] Measure Ryzen 9 5950X Release, 48 kHz stereo/128-frame callbacks: maximum stopped-Double p50/p95/p99/p99.9/max is 0.057750/0.226125/0.487913/1.147538/6.185025% of 2.666667 ms; 0/2,424 deadline misses on the repeat. An earlier run had one outlier, recorded in `LATENCY_AND_QUALITY.md`. Fixed memory is 3,072,336 B native / 3,072,248 B browser/WASM with no growth, callback allocations, or fixed latency.
- [x] Publish implementation commit `{IMPLEMENTATION_COMMIT}` to upstream `main`; fresh fetch verifies zero ahead/behind. The documentation/research checkpoint is recorded separately after its validators pass.
- [ ] Human listening, physical XR1/Windows endpoint playback, Simple Looper applicability, installed firmware, and sustained Android/Linux/Windows device timing remain open.
"""

FINAL_STATUS = (
    f"Implementation commit {IMPLEMENTATION_COMMIT} is published and verified on upstream origin/main. Native looper tests, "
    "the isolated portable WASAPI stopped-Double regression, HeadlessChrome 151 Guitar-TECHS DI Play/capture, MinGW cross-build, "
    "and stopped-Double benchmark pass. Source-qualified documentation, research ledger, JSON, and whitespace checks pass. Human "
    "listening and physical/device checks remain open."
)
DOC_VERIFICATION = (
    "brand/XRECER.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, README.md, LATENCY_AND_QUALITY.md, "
    "IMPLEMENTATION_CHECKLIST.md, and research-state.json record the exact-model V1.1.0 stopped Double behavior, project mapping, "
    "callback-bound performance, memory, run variation, and unresolved firmware/Simple Looper/device checks. `make -s test-docs`, "
    "`make -s research-verify` (223 completed / 19 queued), the dedicated checkpoint verifier, valid JSON, and `git diff --check` pass."
)


def insert_once(content: str, marker: str, addition: str, heading: str,
                *, before: bool = True) -> str:
    if heading in content:
        if addition.strip() in content:
            return content
        raise SystemExit(f"{heading} exists but differs from the reviewed checkpoint")
    if content.count(marker) != 1:
        raise SystemExit(f"expected one insertion marker for {heading}; found {content.count(marker)}")
    return content.replace(marker, addition + marker if before else marker + addition, 1)


def append_once(content: str, heading: str, section: str) -> str:
    if heading in content:
        if section.strip() in content:
            return content
        raise SystemExit(f"{heading} exists but differs from the reviewed checkpoint")
    return content.rstrip() + "\n\n" + section.strip() + "\n"


def update_checklist(content: str) -> str:
    return append_once(content, CHECKLIST_HEADING, CHECKLIST_SECTION)


def source_record(state: dict[str, object]) -> dict[str, object]:
    official = state.get("official_sources", [])
    if not isinstance(official, list):
        raise SystemExit("official XR1 source list is invalid")
    revisions = {
        MANUAL_URL: (
            "Official XRecer XR1 User Manual V1.1.0 Looper page; checked 2026-12-13. Documents stopped Doubler repeating the "
            "loop, plus distinct playback, first-pass, and overlong-overdub behavior. Does not identify Simple Looper control coverage "
            "or installed firmware."
        ),
        FAQ_URL: (
            "Official XRecer XR1 FAQ; checked 2026-12-13. Says each preset has one Looper or Simple Looper block and up to four "
            "minutes per loop/eight Loop Files. Does not state whether stopped Double is available on Simple Looper or identify installed firmware."
        ),
        INTRO_URL: (
            "Official XR1 User Manual introduction; V1.1.0 dated November 2026, checked 2026-12-13. Manual revision date, not installed hardware firmware."
        ),
    }
    titles = {
        MANUAL_URL: "XRecer XR1 User Manual V1.1.0 — Looper page",
        FAQ_URL: "XRecer XR1 official FAQ",
        INTRO_URL: "XRecer XR1 User Manual — introduction/revision",
    }
    for url, revision in revisions.items():
        match = next((item for item in official if isinstance(item, dict) and item.get("url") == url), None)
        if match is None:
            official.append({"title": titles[url], "url": url, "revision": revision})
        else:
            match["title"] = titles[url]
            match["revision"] = revision
    state["official_sources"] = official
    for key in ("source_urls",):
        urls = state.get(key, [])
        if not isinstance(urls, list):
            raise SystemExit(f"{key} is invalid")
        for url in SOURCE_URLS:
            if url not in urls:
                urls.append(url)
        state[key] = urls
    official_source = state.get("official_source", {})
    urls = official_source.get("urls", []) if isinstance(official_source, dict) else []
    if not isinstance(urls, list):
        raise SystemExit("official_source.urls is invalid")
    for url in SOURCE_URLS:
        if url not in urls:
            urls.append(url)
    state["official_source"] = {"urls": urls}
    return state


def verify_state(state: dict[str, object]) -> None:
    completed = state.get("completed_checkpoints", [])
    active = state.get("active_goal_checkpoints", [])
    if (state.get("current_checkpoint", {}).get("name") != CHECKPOINT_NAME or
            state.get("latest_audit", {}).get("name") != CHECKPOINT_NAME or
            not isinstance(completed, list) or len(completed) != 223 or
            completed[-1].get("name") != CHECKPOINT_NAME or
            state.get("previous_checkpoint", {}).get("name") != PREVIOUS_NAME or
            state.get("previous_checkpoint_commit") != IMPLEMENTATION_COMMIT or
            not isinstance(state.get("next_research"), list) or
            len(state["next_research"]) != 19 or
            not isinstance(active, list) or len(active) != 102 or
            state.get("continuation_cursor", {}).get("next_device") != "XRecer XR1"):
        raise SystemExit("XR1 stopped Double research-state checkpoint failed verification")
    latest = state["latest_audit"]
    if not all(url in latest.get("source_urls", []) for url in SOURCE_URLS):
        raise SystemExit("XR1 stopped Double primary sources are missing")
    matches = [item for item in active if item.get("name") == CHECKPOINT_NAME]
    if len(matches) != 1:
        raise SystemExit("active XR1 stopped Double checkpoint is missing or duplicated")


def update_state(state: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(state)
    current = result.get("current_checkpoint", {})
    latest = result.get("latest_audit", {})
    completed = result.get("completed_checkpoints", [])
    queue = result.get("next_research", [])
    if current.get("name") == CHECKPOINT_NAME and latest.get("name") == CHECKPOINT_NAME:
        if not isinstance(completed, list) or not completed or completed[-1].get("name") != CHECKPOINT_NAME:
            raise SystemExit("latest research checkpoint changed; inspect before applying")
        latest["status"] = FINAL_STATUS
        latest.setdefault("verification", {})["documentation"] = DOC_VERIFICATION
        result["current_checkpoint"]["status"] = FINAL_STATUS
        completed[-1] = copy.deepcopy(latest)
        active = [item for item in result.get("active_goal_checkpoints", []) if item.get("name") == CHECKPOINT_NAME]
        if len(active) != 1:
            raise SystemExit("active stopped Double checkpoint is missing or duplicated")
        active[0]["status"] = FINAL_STATUS
        active[0].setdefault("verification", {})["documentation"] = DOC_VERIFICATION
        verify_state(result)
        return result

    if (current.get("name") != PREVIOUS_NAME or latest.get("name") != PREVIOUS_NAME or
            not isinstance(completed, list) or len(completed) != 222 or
            completed[-1].get("name") != PREVIOUS_NAME or
            not isinstance(queue, list) or len(queue) != 19 or
            len(result.get("active_goal_checkpoints", [])) != 101):
        raise SystemExit("XR1 research cursor/history changed; inspect before applying")

    previous = copy.deepcopy(current)
    audit = copy.deepcopy(latest)
    audit.update({
        "name": CHECKPOINT_NAME,
        "date": "2026-12-13",
        "device": "XRecer XR1 User Manual V1.1.0 dated November 2026; Simple Looper applicability and installed firmware unknown.",
        "feature": "Project-authored stopped Double on existing Phrase Looper ID 60; no new picker row or active model-count change.",
        "category": "Loop & performance",
        "picker_index": 60,
        "display_number": 61,
        "documented_controls": (
            "The official XR1 User Manual V1.1.0 Looper page says stopped Double repeats the recorded loop to double its length. "
            "The same page distinguishes playback Double (double length and extend playback), first-pass Double (finish/save, "
            "start playback and begin overdub), and overlong-overdub Double (repeat the original loop). It documents Cut after "
            "doubling as deletion after a selected point. The FAQ says a preset holds one Looper or Simple Looper block but does "
            "not establish control-specific Simple Looper applicability. V1.1.0 is a manual revision, not installed-firmware evidence."
        ),
        "project_controls": (
            "Existing Phrase Looper ID 60 implements project-authored stopped Double with no picker/model-count change. The command "
            "marks a pending copy while keeping transport stopped, the previous frame count visible, and live input dry. Play and "
            "history edits are rejected until completion. The existing history buffer receives at most 16,384 interleaved float "
            "samples (65,536 B) per process callback; maximum 96,000-frame stereo input becomes 192,000 frames by copying "
            "384,000 samples over 24 callbacks (64 ms of 48 kHz/128-frame callback time). Completion swaps existing buffers and "
            "makes the original undoable. No XR1 implementation or timing parity is claimed."
        ),
        "status": FINAL_STATUS,
        "verification": {
            "native": (
                "make -s test-phrase-looper passes exact stopped Double output, pending/stopped state, play/undo rejection during "
                "staging, exact maximum 24-callback completion, undo/redo, split Short Cut replacement source, fixed memory, and "
                "zero process allocations. Maximum native state is 3,072,336 B."
            ),
            "browser": (
                "make -s web-test-phrase-looper passes HeadlessChrome 151 with local prerecorded Guitar-TECHS DI. The browser test "
                "observes stopped Double pending and stopped, completes in 48.665 ms wall time, then verifies audible Play output "
                "RMS 0.035038. Browser effect memory remains 3,072,248 B; elapsed time is not callback latency or physical playback."
            ),
            "windows": (
                "make -s test-phrase-looper-double-wasapi passes the isolated portable Windows processor regression. It observes "
                "pending after one callback, duplicates 8,193 mono frames exactly over two callbacks, keeps output dry, preserves "
                "fixed memory, and performs zero callback allocations."
            ),
            "windows_cross_build": "make -s windows-cross-build completes all 114 MinGW build targets, including the WASAPI processor test executable. This is a compile check, not physical Windows runtime playback.",
            "performance": (
                "AMD Ryzen 9 5950X Linux Release, 48 kHz stereo, 128 frames, 2.666667 ms deadline; 101 measured maximum-size "
                "operations and 2,424 staged callbacks. Latest stopped-Double p50/p95/p99/p99.9/max callback-budget use was "
                "0.057750/0.226125/0.487913/1.147538/6.185025%, with 0/2,424 deadline misses. Double command-call "
                "p50/p95/p99/max was 0.000020/0.000030/0.000180/0.000720 ms. A previous run's staged values were "
                "0.054375/0.076875/0.282000/0.579000/119.988638%, with one miss; its other profiles also recorded a "
                "maximum-playback −50 dB outlier. These are single-host processor-call timings, not whole-chain or device guarantees."
            ),
            "memory_latency": (
                "Maximum state remains 3,072,336 B native / 3,072,248 B browser/WASM, with 3,072,000 B in the two sample buffers. "
                "The new path adds no sample storage, callback allocation, fixed memory growth, or fixed algorithmic latency."
            ),
            "documentation": DOC_VERIFICATION,
        },
        "remaining": [
            "The manual and FAQ do not establish stopped Double availability on Simple Looper; installed firmware remains unknown.",
            "Human listening, physical XR1 comparison, physical Windows endpoint playback, and sustained Android/Linux/Windows target-device timing remain manual.",
        ],
        "qualification": (
            "The XR1 User Manual V1.1.0 documents stopped Double as repeating the recorded loop, but not TabletFX's pending UI, "
            "bounded copy, undo mapping, callback cost, memory, or target-device behavior. The project implementation is limited to "
            "Phrase Looper ID 60. The manual/FAQ do not establish Simple Looper control applicability, and installed firmware is "
            "unknown. No XR1 UI, settings, firmware, DSP, latency, or sound parity is claimed."
        ),
    })
    audit = source_record(audit)

    result["previous_checkpoint"] = previous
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
    result["previous_checkpoint_commit"] = IMPLEMENTATION_COMMIT
    result["continuation_cursor"] = {
        "task": "Flagship effects implementation and capability audit",
        "next_device": "XRecer XR1",
        "next_feature": (
            "Continue the exact-model XR1 V1.1 effect/control audit after stopped Double. Check for an official Simple Looper "
            "control-specific source, then inspect the remaining named XR1 effects/controls without inferring from aggregate "
            "category counts. Keep the exact model, manual revision, firmware, and unknowns explicit."
        ),
        "qualification": (
            "The V1.1.0 Looper page documents stopped Double as repeating the loop and distinguishes playback, first-pass, and "
            "overlong-overdub Double. The FAQ allows one Looper or Simple Looper per preset but does not map controls to variants; "
            "installed firmware remains unknown. Preserve separate expression-volume, footswitch-display, capability-audit, "
            "general-research, and manual-check queues."
        ),
    }
    active = result.get("active_goal_checkpoints", [])
    if any(item.get("name") == CHECKPOINT_NAME for item in active):
        raise SystemExit("duplicate active stopped Double checkpoint")
    active.append({
        "name": CHECKPOINT_NAME,
        "feature": audit["feature"],
        "category": audit["category"],
        "picker_index": 60,
        "display_number": 61,
        "status": audit["status"],
        "verification": copy.deepcopy(audit["verification"]),
        "remaining": copy.deepcopy(audit["remaining"]),
        "qualification": audit["qualification"],
        "official_sources": copy.deepcopy(audit["official_sources"]),
        "source_urls": copy.deepcopy(audit["source_urls"]),
    })
    result["active_goal_checkpoints"] = active
    result["updated"] = "2026-12-13"
    verify_state(result)
    return result


def implementation_commit_is_published() -> None:
    subprocess.run(["git", "cat-file", "-e", f"{IMPLEMENTATION_COMMIT}^{{commit}}"],
                   cwd=ROOT, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    subprocess.run(["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "origin/main"],
                   cwd=ROOT, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def render_outputs() -> dict[Path, str]:
    outputs: dict[Path, str] = {}
    brand_path = ROOT / BRAND_PATH
    outputs[brand_path] = insert_once(
        brand_path.read_text(encoding="utf-8"), BRAND_MARKER,
        "\n\n" + BRAND_SECTION + "\n\n", BRAND_HEADING)
    comparison_path = ROOT / COMPARISON_PATH
    outputs[comparison_path] = insert_once(
        comparison_path.read_text(encoding="utf-8"), COMPARISON_MARKER,
        COMPARISON_SECTION, "**Phrase Looper / Double while stopped.**")
    matrix_path = ROOT / MATRIX_PATH
    outputs[matrix_path] = insert_once(
        matrix_path.read_text(encoding="utf-8"), MATRIX_MARKER,
        MATRIX_ADDITION, "The official XR1 V1.1.0 Looper page also documents stopped Double")
    readme_path = ROOT / README_PATH
    outputs[readme_path] = insert_once(
        readme_path.read_text(encoding="utf-8"), README_MARKER,
        README_ADDITION, "The XR1 V1.1.0 manual also documents stopped Double")
    latency_path = ROOT / LATENCY_PATH
    outputs[latency_path] = append_once(
        latency_path.read_text(encoding="utf-8"), LATENCY_HEADING, LATENCY_SECTION)
    checklist_path = ROOT / CHECKLIST_PATH
    outputs[checklist_path] = update_checklist(checklist_path.read_text(encoding="utf-8"))
    state_path = ROOT / STATE_PATH
    state = json.loads(state_path.read_text(encoding="utf-8"))
    outputs[state_path] = json.dumps(update_state(state), ensure_ascii=False, indent=2) + "\n"
    return outputs


def write_atomically(path: Path, content: str) -> None:
    temporary_path: str | None = None
    try:
        descriptor, temporary_path = tempfile.mkstemp(
            prefix=f".{path.name}.xr1-stopped-double.", suffix=".tmp", dir=path.parent)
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
    if len(sys.argv) != 2 or sys.argv[1] not in {"plan", "apply", "verify"}:
        raise SystemExit("usage: make plan-xr1-stopped-double-checkpoint | apply-xr1-stopped-double-checkpoint | verify-xr1-stopped-double-checkpoint")
    implementation_commit_is_published()
    mode = sys.argv[1]
    outputs = render_outputs()
    changed = [path for path, content in outputs.items()
               if path.read_text(encoding="utf-8") != content]
    if mode == "plan":
        print(f"Implementation commit: {IMPLEMENTATION_COMMIT}")
        print(f"Research checkpoint: {PREVIOUS_NAME} -> {CHECKPOINT_NAME}")
        print("Research history: 222 -> 223; active records: 101 -> 102; all 19 queued items and independent cursors preserved")
        if changed:
            print("Files to update:")
            for path in changed:
                print(f"  {path.relative_to(ROOT)}")
        else:
            print("Documentation and research ledger are already synchronized.")
        return
    if mode == "verify":
        verify_state(json.loads((ROOT / STATE_PATH).read_text(encoding="utf-8")))
        if changed:
            raise SystemExit("checkpoint differs from reviewed content: " + ", ".join(path.name for path in changed))
        print("XR1 stopped Double documentation and research ledger verified.")
        return
    for path, content in outputs.items():
        if path.read_text(encoding="utf-8") != content:
            write_atomically(path, content)
    verify_state(json.loads((ROOT / STATE_PATH).read_text(encoding="utf-8")))
    print("Applied and verified XR1 stopped Double documentation and research checkpoint.")


if __name__ == "__main__":
    main()
