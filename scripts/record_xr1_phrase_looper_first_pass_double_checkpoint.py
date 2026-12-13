#!/usr/bin/env python3
"""Plan, apply, or verify the XR1 first-pass Phrase Looper Double checkpoint."""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = "research-state.json"
PREVIOUS_NAME = "XRecer XR1 Phrase Looper Double during overdubbing — project-authored mapping"
CHECKPOINT_NAME = "XRecer XR1 Phrase Looper Double during first-pass recording — project-authored mapping"
IMPLEMENTATION_COMMIT = "a18b47829a748073ecd0821271ade57ed87ad7cb"

MANUAL_URL = "https://wiki.xrecer.com/docs/looper/index.html"
FAQ_URL = "https://www.xrecer.com/pages/faq"
INTRO_URL = "https://wiki.xrecer.com/docs/intro/index.html"
SOURCE_URLS = [MANUAL_URL, FAQ_URL, INTRO_URL]
FINAL_STATUS = (
    f"Implementation commit {IMPLEMENTATION_COMMIT} is published on upstream origin/main. Native, HeadlessChrome/WASM local "
    "Guitar-TECHS DI, portable WASAPI processor, MinGW, and callback-budget checks pass. Source-qualified documentation and "
    "research content pass the documentation and ledger validators. Physical listening and device checks remain open."
)
DOCUMENTATION_VERIFICATION = (
    "brand/XRECER.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, README.md, LATENCY_AND_QUALITY.md, "
    "IMPLEMENTATION_CHECKLIST.md, and research-state.json record the V1.1.0 first-pass Double behavior, project mapping, "
    "performance, memory, and unresolved firmware/Simple Looper applicability. `make -s test-docs` verifies 330 source "
    "requirements / 353 tracked rows; `make -s research-verify` verifies 222 completed / 19 queued; valid JSON, the dedicated "
    "checkpoint verifier, and `git diff --check` pass."
)

BRAND_PATH = "brand/XRECER.md"
COMPARISON_PATH = "FLAGSHIP_EFFECT_COMPARISON.md"
MATRIX_PATH = "EFFECTS_MATRIX.md"
README_PATH = "README.md"
LATENCY_PATH = "LATENCY_AND_QUALITY.md"
CHECKLIST_PATH = "IMPLEMENTATION_CHECKLIST.md"

BRAND_HEADING = "### XR1 Phrase Looper Double during first-pass recording"
BRAND_MARKER = (
    "TabletFX's project-authored Single Play transport is separately tested; it does\n"
    "not claim XR1 UI, DSP, or sound parity."
)
BRAND_SECTION = f"""{BRAND_HEADING}

The official [XR1 User Manual V1.1.0 Looper page]({MANUAL_URL}) documents
Double during first-pass recording: finish and save the take, start playback,
and begin an overdub. The same page says Quantize aligns recording start and
end to a selected beat. The [official FAQ]({FAQ_URL}) says a preset contains one
looper block, either Looper or Simple Looper, but does not establish whether
this Double behavior applies to Simple Looper. V1.1.0 is the manual revision,
not evidence of installed firmware.

TabletFX maps this to the existing Phrase Looper ID 60 without adding a picker
row. With project Quantize off, Double stops the first-pass take immediately;
when it is on, recording ends at the next configured boundary. The project
copies the undo snapshot into its fixed history buffer in chunks of at most
16,384 interleaved float samples (65,536 B) per audio callback, then begins the
overdub. At the 191,999-frame maximum stereo take, staging uses 24 callbacks,
or up to 64 ms at 48 kHz with 128-frame callbacks. Live input remains unchanged
during staging; this adds no fixed audio latency, but the overdub starts after
the snapshot work completes. These are project choices, not XR1 timing or DSP
parity. Installed firmware and Simple Looper applicability remain unknown.

The implementation adds no sample storage. Maximum stereo state is 3,072,336 B
native (+8 B from the previous published checkpoint) and 3,072,248 B in
browser/WASM (unchanged); both fixed loop buffers remain 3,072,000 B. See
[LATENCY_AND_QUALITY.md](../LATENCY_AND_QUALITY.md) for automated checks and
the callback-budget measurement."""

COMPARISON_HEADING = "- [ ] Do not infer remaining XR1 algorithms or controls"
COMPARISON_SECTION = f"""- [x] **Phrase Looper / Double during first-pass recording.** The official [XR1 User Manual V1.1.0 Looper page]({MANUAL_URL}) says Double during the first pass finishes and saves the take, starts playback, and begins an overdub; Quantize aligns recording start/end to a selected beat. The FAQ says each preset has one Looper or Simple Looper block but does not establish Simple Looper control coverage; installed firmware is unknown. Existing Phrase Looper ID 60 now has a project-authored mapping with no new picker row: stop at the selected beat when project Quantize is enabled, copy the undo snapshot in chunks of at most 16,384 float samples / 65,536 B per callback, then overdub. At maximum near-capacity stereo, staging takes 24 callbacks / up to 64 ms at 48 kHz with 128-frame callbacks; live input remains unchanged and fixed audio latency stays at zero. This control delay is project implementation behavior, not XR1 parity. Native, local Guitar-TECHS DI browser/WASM, portable WASAPI, and MinGW checks pass; on a Ryzen 9 5950X Release host, staged callback use was 0.758663/1.688325/1.719788/1.719788/1.719788% p50/p95/p99/p99.9/max in the latest run, with zero misses. Fixed state is 3,072,336 B native (+8 B) / 3,072,248 B browser/WASM (unchanged), with no sample storage or process allocation. [Manual revision](https://wiki.xrecer.com/docs/intro/index.html) · [official FAQ]({FAQ_URL}) · [measurements](LATENCY_AND_QUALITY.md)
"""

MATRIX_MARKER = (
    "No offline-renderer integration, XR1 file compatibility, manufacturer parity, "
    "or physical-device listening is claimed."
)
MATRIX_ADDITION = (
    "The official XR1 V1.1.0 Looper page also documents Double during first-pass "
    "recording: it finishes/saves the take, starts playback, and begins overdubbing. "
    "The existing project Phrase Looper ID 60 now has a project-authored control "
    "that waits for the configured beat boundary when project Quantize is enabled, "
    "then copies its undo snapshot at up to 16,384 interleaved samples / 65,536 B "
    "per callback before overdubbing. Near maximum stereo capacity this takes 24 "
    "callbacks (up to 64 ms at 48 kHz/128 frames); input is unchanged while staging, "
    "with zero fixed audio latency. The latest Ryzen 9 5950X Release measurement "
    "used 0.758663/1.688325/1.719788/1.719788/1.719788% p50/p95/p99/p99.9/max "
    "callback budget and had zero deadline misses. Maximum stereo state is "
    "3,072,336 B native (+8 B) / 3,072,248 B browser/WASM (unchanged); no sample "
    "storage or process allocation is added. Simple Looper applicability and "
    "installed firmware remain unknown. "
)

README_MARKER = "This is not XR1 Loop File compatibility, its four-minute limit, or preset-linked storage."
README_ADDITION = (
    "The XR1 V1.1.0 manual also documents Double during first-pass recording. "
    "TabletFX's project-authored Phrase Looper control saves the take, stages its "
    "undo snapshot in bounded callbacks, then begins overdubbing; at maximum "
    "stereo capacity staging takes up to 64 ms on 48 kHz/128-frame callbacks, "
    "without adding fixed audio latency or sample storage. "
)

LATENCY_HEADING = "## XR1 Phrase Looper Double during first-pass recording — 2026-12-13"
LATENCY_SECTION = f"""{LATENCY_HEADING}

The official [XR1 User Manual V1.1.0 Looper page]({MANUAL_URL}) says that Double
during the first pass finishes and saves the recording, starts playback, and
begins an overdub. It also says Quantize aligns record start and end to the
selected beat. The [official FAQ]({FAQ_URL}) says a preset contains one looper
block, either Looper or Simple Looper, but does not specify whether this control
is available on Simple Looper. The manual revision is dated November 2026; the
installed hardware firmware remains unknown.

TabletFX adds a project-authored Double command to existing Phrase Looper ID 60;
it adds no effect row or active-model count. With project Quantize disabled, the
take ends at the command. When enabled, it continues to the next configured
boundary. To preserve one-step undo without a full-loop copy in a single audio
callback, the looper copies the first-pass snapshot to its fixed history buffer
in chunks of at most 16,384 interleaved float samples (65,536 B) per
`process()` callback, then starts overdubbing. A maximum-capacity recording
automatically ends before the command can be accepted, so the largest
recordable source is 191,999 frames. At stereo, the snapshot has 383,998
samples and takes 24 callbacks. At 48 kHz with 128-frame callbacks, this is up
to 64 ms of control staging. During staging the looper leaves incoming audio
unchanged; the delay is before overdubbing starts and does not add fixed audio
latency. If project Quantize is enabled, waiting for its selected stop boundary
comes before snapshot staging and is additional to this duration.

`make -s test-phrase-looper` passes native first-pass transition, undo,
near-capacity two-channel preservation, exact staging-callback count,
allocation-free processing, fixed-memory, quantized-boundary, and Stop-cancel
coverage. `make -s web-test-phrase-looper` passes HeadlessChrome 151 with local
prerecorded Guitar-TECHS DI through the categorized Loop & performance route;
it exercises first-pass Double, bounded pending-state completion, and the
subsequent overdub transport alongside the existing Play/capture regressions.
`make -s test-phrase-looper-wasapi` passes the portable Windows processor route,
including sample output and zero callback allocations. `make -s
windows-cross-build` passes the MinGW build. Physical Windows endpoint playback
remains untested.

On an AMD Ryzen 9 5950X Linux Release build, the paired callback benchmark used
48 kHz stereo, 128-frame callbacks, and a 2.666667 ms deadline. It paired
24 stopped baseline callbacks with the 24 callbacks required for the maximum
near-capacity snapshot. In the latest run, baseline p50/p95/p99/p99.9/max use
was 0.001125/0.024750/0.029625/0.029625/0.029625% of the deadline; staged use
was 0.758663/1.688325/1.719788/1.719788/1.719788%. The p95 increase was
1.663575 percentage points, with zero misses in both sets. A prior 24-callback
repeat measured staged p95/max at 2.694825/2.714325%, also with zero misses;
these small paired runs show host timing variation and are not device or
whole-chain CPU guarantees. Native tests observe zero process allocations.

At maximum stereo capacity, the current state is 3,072,336 B native and
3,072,248 B browser/WASM; compared with the previous published checkpoint this
adds 8 B native and 0 B in WASM. The two fixed loop buffers remain 3,072,000 B.
No sample storage or fixed algorithmic latency is added. The copy work is
bounded, but target-device callback headroom, physical Windows playback, human
listening, exact Simple Looper applicability, and installed firmware remain
unverified. No XR1 UI, behavior beyond the cited manual statement, DSP, setting,
firmware, or sound parity is claimed."""

CHECKLIST_HEADING = "## XR1 Phrase Looper Double during first-pass recording — 2026-12-13"
CHECKLIST_VERIFIED_ROW = "- [x] `make -s test-docs` passes 330 source requirements / 353 tracked rows; `make -s research-verify` verifies 222 completed / 19 queued; the dedicated checkpoint verifier, JSON parsing, and `git diff --check` pass."
CHECKLIST_PENDING_ROW = CHECKLIST_VERIFIED_ROW.replace("- [x]", "- [ ]", 1)
CHECKLIST_INITIAL_PENDING_ROW = "- [ ] Run and pass the documentation and research verification targets before publishing this source-backed record."
CHECKLIST_SECTION = f"""{CHECKLIST_HEADING}

- [x] Recheck the official XR1 V1.1.0 Looper page: first-pass Double finishes/saves the take, starts playback, and begins overdubbing; Quantize aligns recording start/end to a selected beat. The FAQ allows one Looper or Simple Looper block per preset but does not establish control applicability. Installed firmware remains unknown.
- [x] Add project-authored Double during first-pass recording to existing Phrase Looper ID 60, with no new picker row or active-model count. Project Quantize waits until the configured stop boundary; otherwise recording stops on the command. Stage the undo snapshot in at most 16,384 interleaved samples / 65,536 B per callback, then begin overdubbing.
- [x] `make -s test-phrase-looper` passes native first-pass, undo, near-capacity stereo, exact 24-callback stage, zero-allocation, fixed-memory, quantized-boundary, and Stop-cancel tests.
- [x] `make -s web-test-phrase-looper` passes HeadlessChrome 151 with local Guitar-TECHS DI, exercising the categorized picker and first-pass Double transition. `make -s test-phrase-looper-wasapi` passes the portable Windows processor sample/allocation checks; `make -s windows-cross-build` passes MinGW.
- [x] Measure near-capacity 48 kHz stereo/128-frame callback cost on Ryzen 9 5950X Release: latest staged p50/p95/p99/p99.9/max is 0.758663/1.688325/1.719788/1.719788/1.719788% of 2.666667 ms; zero deadline misses. Staging is at most 24 callbacks / 64 ms; state is 3,072,336 B native (+8 B) / 3,072,248 B WASM (unchanged), with no new sample storage or fixed latency.
- [x] `make -s test-docs` passes 330 source requirements / 353 tracked rows; `make -s research-verify` verifies 222 completed / 19 queued; the dedicated checkpoint verifier, JSON parsing, and `git diff --check` pass.
- [ ] Manual listening, physical XR1 and Windows endpoint comparison, exact Simple Looper applicability, installed firmware, and sustained Android/Linux/Windows target-device timing remain open.
"""


def update_checklist(content: str) -> str:
    if CHECKLIST_HEADING not in content:
        return append_once(content, CHECKLIST_HEADING, CHECKLIST_SECTION)
    start = content.index(CHECKLIST_HEADING)
    existing = content[start:].strip()
    pending_versions = {
        CHECKLIST_SECTION.replace(CHECKLIST_VERIFIED_ROW, CHECKLIST_PENDING_ROW).strip(),
        CHECKLIST_SECTION.replace(CHECKLIST_VERIFIED_ROW, CHECKLIST_INITIAL_PENDING_ROW).strip(),
    }
    verified = CHECKLIST_SECTION.strip()
    if existing == verified:
        return content
    if existing not in pending_versions:
        raise SystemExit("existing first-pass Double checklist section differs from the reviewed pending version")
    prefix = content[:start].rstrip()
    return prefix + "\n\n" + verified + "\n"


def insert_once(content: str, marker: str, addition: str, heading: str,
                *, before: bool = False) -> str:
    if heading in content:
        if addition.strip() not in content:
            raise SystemExit(f"{heading} exists but differs from the reviewed checkpoint")
        return content
    if content.count(marker) != 1:
        raise SystemExit(f"expected one insertion marker for {heading}")
    replacement = addition + marker if before else marker + addition
    return content.replace(marker, replacement, 1)


def append_once(content: str, heading: str, section: str) -> str:
    if heading in content:
        if section.strip() not in content:
            raise SystemExit(f"{heading} exists but differs from the reviewed checkpoint")
        return content
    return content.rstrip() + "\n\n" + section.strip() + "\n"


def update_state(state: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(state)
    current = result.get("current_checkpoint", {})
    latest = result.get("latest_audit", {})
    completed = result.get("completed_checkpoints", [])
    queued = result.get("next_research", [])
    if current.get("name") == CHECKPOINT_NAME and latest.get("name") == CHECKPOINT_NAME:
        latest["status"] = FINAL_STATUS
        latest.setdefault("verification", {})["documentation"] = DOCUMENTATION_VERIFICATION
        result["current_checkpoint"]["status"] = FINAL_STATUS
        completed = result.get("completed_checkpoints", [])
        if not isinstance(completed, list) or not completed or completed[-1].get("name") != CHECKPOINT_NAME:
            raise SystemExit("completed research checkpoint changed; inspect before applying")
        completed[-1] = copy.deepcopy(latest)
        active = result.get("active_goal_checkpoints", [])
        matches = [item for item in active if item.get("name") == CHECKPOINT_NAME]
        if len(matches) != 1:
            raise SystemExit("active first-pass Double checkpoint is missing or duplicated")
        matches[0]["status"] = FINAL_STATUS
        matches[0].setdefault("verification", {})["documentation"] = DOCUMENTATION_VERIFICATION
        verify_state(result)
        return result
    if current.get("name") != PREVIOUS_NAME or latest.get("name") != PREVIOUS_NAME:
        raise SystemExit("current XR1 research item changed; inspect before applying")
    if (not isinstance(completed, list) or len(completed) != 221 or
            completed[-1].get("name") != PREVIOUS_NAME):
        raise SystemExit("research history changed; inspect before applying")
    if not isinstance(queued, list) or len(queued) != 19:
        raise SystemExit("expected to preserve all 19 queued research items")

    old_current = copy.deepcopy(current)
    audit = copy.deepcopy(latest)
    audit.update({
        "name": CHECKPOINT_NAME,
        "date": "2026-12-13",
        "device": "XRecer XR1 User Manual V1.1.0 dated November 2026; Simple Looper applicability and installed firmware unknown.",
        "feature": "Project-authored first-pass Double on existing Phrase Looper ID 60; no new picker row or active model-count change.",
        "category": "Loop & performance",
        "picker_index": 60,
        "display_number": 61,
        "documented_controls": (
            "The official XR1 User Manual V1.1.0 Looper page says Double during first-pass recording finishes and saves the take, "
            "starts playback, and begins an overdub. It says Quantize aligns record start and end to the selected beat. The official "
            "FAQ says a preset has one looper block, either Looper or Simple Looper, but does not specify whether this Double "
            "control is available on Simple Looper. The manual revision is not installed-firmware evidence."
        ),
        "project_controls": (
            "Phrase Looper ID 60 implements a project-authored first-pass Double. With project Quantize disabled, recording ends "
            "at the command; with it enabled, recording stops at the next configured boundary. The project copies the undo snapshot "
            "to its existing history buffer in chunks of at most 16,384 interleaved float samples (65,536 B) per process callback, "
            "then begins overdubbing. A 191,999-frame maximum stereo take requires 24 callbacks (up to 64 ms at 48 kHz/128-frame "
            "callbacks). Incoming audio remains unchanged during staging. This adds no fixed audio latency but delays the start of "
            "overdubbing. It is not XR1 timing, DSP, UI, or sound parity."
        ),
        "status": FINAL_STATUS,
        "verification": {
            "native": (
                "make -s test-phrase-looper passes first-pass Double save/overdub, undo, near-capacity stereo preservation, exact "
                "24-callback snapshot staging, zero process allocations, unchanged fixed memory, quantized stop boundary, and "
                "Stop cancellation retaining the recorded take. Maximum native state is 3,072,336 B."
            ),
            "browser": (
                "make -s web-test-phrase-looper passes HeadlessChrome 151 with the local prerecorded Guitar-TECHS DI in the "
                "categorized Loop & performance Phrase Looper ID 60. The regression exercises first-pass Double, observed pending "
                "snapshot staging, transition to overdubbing, and the subsequent looper transport/Play capture checks. Browser "
                "effect state remains 3,072,248 B. This is automated functional playback coverage, not human listening."
            ),
            "windows": (
                "make -s test-phrase-looper-wasapi passes the portable Windows processor route for first-pass Double, captured and "
                "overdub sample values, fixed memory, and zero callback allocations. Physical Windows endpoint playback remains untested."
            ),
            "windows_cross_build": "make -s windows-cross-build passes the MinGW build.",
            "performance": (
                "AMD Ryzen 9 5950X Linux Release, 48 kHz stereo, 128 frames, 2.666667 ms deadline; paired 24-callback baseline "
                "and maximum near-capacity snapshot. Latest baseline p50/p95/p99/p99.9/max budget use was "
                "0.001125/0.024750/0.029625/0.029625/0.029625%; staged use was "
                "0.758663/1.688325/1.719788/1.719788/1.719788%; p95 delta +1.663575 percentage points. Both had zero misses. "
                "A preceding 24-callback repeat measured staged p95/max at 2.694825/2.714325%, also without misses; the short "
                "paired profile shows host timing variation and is not a whole-chain/device guarantee."
            ),
            "memory_latency": (
                "Current maximum-capacity state is 3,072,336 B native and 3,072,248 B browser/WASM. Relative to the previous "
                "published checkpoint, this change adds 8 B native and 0 B WASM; the two fixed loop buffers remain 3,072,000 B. "
                "No sample storage or fixed algorithmic latency is added. Native tests confirm zero allocations in process()."
            ),
            "documentation": DOCUMENTATION_VERIFICATION,
        },
        "remaining": [
            "The manual does not establish whether first-pass Double is available on Simple Looper; installed firmware remains unknown.",
            "Human listening, physical XR1 comparison, physical Windows endpoint playback, and sustained Android/Linux/Windows target-device timing remain manual.",
        ],
        "qualification": (
            "The XR1 User Manual V1.1.0 documents first-pass Double as finish/save, playback start, and overdub start, but not "
            "TabletFX's bounded undo snapshot, control delay, callback cost, or target-device behavior. Quantize behavior is described "
            "only as aligning start/end to a selected beat. The project mapping is limited to existing Phrase Looper ID 60; Simple "
            "Looper applicability and installed firmware remain unknown. No XR1 UI, timing beyond the quoted sequence, settings, "
            "firmware, DSP, or sound parity is claimed."
        ),
    })

    official = audit.get("official_sources", [])
    if not isinstance(official, list):
        raise SystemExit("official XR1 sources are not a list")
    source_revisions = {
        MANUAL_URL: (
            "Official XR1 User Manual V1.1.0 Looper page; checked 2026-12-13. Documents first-pass Double finish/save, playback "
            "start, and overdub start; Quantize aligns recording start/end. Does not establish Simple Looper applicability or installed firmware."
        ),
        FAQ_URL: (
            "Official XRecer XR1 FAQ; checked 2026-12-13. States one looper block per preset, either Looper or Simple Looper, and "
            "Quantize aligns record start/end. Does not specify Double control applicability to Simple Looper or installed firmware."
        ),
        INTRO_URL: (
            "Official XR1 User Manual introduction; V1.1.0 dated November 2026, checked 2026-12-13. Manual revision date, not installed hardware firmware."
        ),
    }
    source_titles = {
        MANUAL_URL: "XRecer XR1 User Manual V1.1.0 — Looper page",
        FAQ_URL: "XRecer XR1 official FAQ",
        INTRO_URL: "XRecer XR1 User Manual — introduction/revision",
    }
    for url, revision in source_revisions.items():
        match = next((item for item in official if isinstance(item, dict) and item.get("url") == url), None)
        if match is None:
            official.append({"title": source_titles[url], "url": url, "revision": revision})
        else:
            match["title"] = source_titles[url]
            match["revision"] = revision
    audit["official_sources"] = official
    source_urls = audit.get("source_urls", [])
    if not isinstance(source_urls, list):
        raise SystemExit("source_urls is not a list")
    for url in SOURCE_URLS:
        if url not in source_urls:
            source_urls.append(url)
    audit["source_urls"] = source_urls
    official_source = audit.get("official_source", {})
    urls = official_source.get("urls", []) if isinstance(official_source, dict) else []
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
    result["previous_checkpoint_commit"] = IMPLEMENTATION_COMMIT
    result["continuation_cursor"] = {
        "task": "Flagship effects implementation and capability audit",
        "next_device": "XRecer XR1",
        "next_feature": (
            "Continue the exact-model XR1 V1.1 effect/control audit after first-pass Double. Check for an official Simple Looper "
            "control-specific source, then investigate remaining named XR1 effects/controls without inferring from category totals. "
            "Keep exact model, manual revision, firmware, and unknowns explicit."
        ),
        "qualification": (
            "The V1.1.0 Looper page documents first-pass Double as finish/save, playback start, and overdub start. The FAQ says each "
            "preset has one Looper or Simple Looper block but does not establish whether this control applies to Simple Looper; "
            "installed firmware remains unknown. Preserve separate expression-volume, footswitch-display, capability-audit, "
            "general-research, and manual-check queues."
        ),
    }
    active = result.get("active_goal_checkpoints", [])
    if not isinstance(active, list):
        raise SystemExit("active_goal_checkpoints is not a list")
    if any(item.get("name") == CHECKPOINT_NAME for item in active):
        raise SystemExit("duplicate active first-pass Double checkpoint")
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
        "official_sources": copy.deepcopy(official),
        "source_urls": copy.deepcopy(source_urls),
    })
    result["active_goal_checkpoints"] = active
    result["updated"] = "2026-12-13"
    verify_state(result)
    return result


def verify_state(state: dict[str, object]) -> None:
    completed = state.get("completed_checkpoints", [])
    if (state.get("current_checkpoint", {}).get("name") != CHECKPOINT_NAME or
            state.get("latest_audit", {}).get("name") != CHECKPOINT_NAME or
            not isinstance(completed, list) or len(completed) != 222 or
            completed[-1].get("name") != CHECKPOINT_NAME or
            state.get("previous_checkpoint", {}).get("name") != PREVIOUS_NAME or
            state.get("previous_checkpoint_commit") != IMPLEMENTATION_COMMIT or
            len(state.get("next_research", [])) != 19):
        raise SystemExit("first-pass Double research-state checkpoint failed verification")
    latest = state["latest_audit"]
    if not all(url in latest.get("source_urls", []) for url in SOURCE_URLS):
        raise SystemExit("first-pass Double primary sources are missing from the ledger")
    active = [item for item in state.get("active_goal_checkpoints", [])
              if item.get("name") == CHECKPOINT_NAME]
    if len(active) != 1:
        raise SystemExit("active first-pass Double checkpoint is missing or duplicated")


def implementation_commit_exists() -> None:
    subprocess.run(
        ["git", "cat-file", "-e", f"{IMPLEMENTATION_COMMIT}^{{commit}}"],
        cwd=ROOT, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )


def load_state() -> dict[str, object]:
    return json.loads((ROOT / STATE_PATH).read_text(encoding="utf-8"))


def render_outputs() -> dict[Path, str]:
    outputs: dict[Path, str] = {}
    brand_path = ROOT / BRAND_PATH
    brand = brand_path.read_text(encoding="utf-8")
    outputs[brand_path] = insert_once(brand, BRAND_MARKER, "\n\n" + BRAND_SECTION,
                                      BRAND_HEADING)

    comparison_path = ROOT / COMPARISON_PATH
    comparison = comparison_path.read_text(encoding="utf-8")
    outputs[comparison_path] = insert_once(
        comparison, COMPARISON_HEADING, COMPARISON_SECTION,
        "**Phrase Looper / Double during first-pass recording.**", before=True)

    matrix_path = ROOT / MATRIX_PATH
    matrix = matrix_path.read_text(encoding="utf-8")
    outputs[matrix_path] = insert_once(
        matrix, MATRIX_MARKER, MATRIX_ADDITION,
        "The official XR1 V1.1.0 Looper page also documents Double during first-pass recording",
        before=True)

    readme_path = ROOT / README_PATH
    readme = readme_path.read_text(encoding="utf-8")
    outputs[readme_path] = insert_once(
        readme, README_MARKER, README_ADDITION, "The XR1 V1.1.0 manual also documents Double")

    latency_path = ROOT / LATENCY_PATH
    outputs[latency_path] = append_once(
        latency_path.read_text(encoding="utf-8"), LATENCY_HEADING, LATENCY_SECTION)

    checklist_path = ROOT / CHECKLIST_PATH
    outputs[checklist_path] = update_checklist(checklist_path.read_text(encoding="utf-8"))

    state_path = ROOT / STATE_PATH
    outputs[state_path] = json.dumps(
        update_state(load_state()), ensure_ascii=False, indent=2) + "\n"
    return outputs


def write_atomically(path: Path, content: str) -> None:
    temporary_path: str | None = None
    try:
        descriptor, temporary_path = tempfile.mkstemp(
            prefix=f".{path.name}.xr1-first-pass-double.", suffix=".tmp", dir=path.parent)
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
        raise SystemExit("usage: make plan-xr1-first-pass-double-checkpoint | apply-xr1-first-pass-double-checkpoint | verify-xr1-first-pass-double-checkpoint")
    implementation_commit_exists()
    mode = sys.argv[1]
    outputs = render_outputs()
    changed = [path for path, content in outputs.items()
               if path.read_text(encoding="utf-8") != content]
    state = update_state(load_state())
    if mode == "plan":
        print(f"Implementation commit: {IMPLEMENTATION_COMMIT}")
        print(f"Research checkpoint: {PREVIOUS_NAME} -> {CHECKPOINT_NAME}")
        print("Research history: 221 -> 222; active records: 100 -> 101; all 19 queued items preserved")
        if changed:
            print("Files to update:")
            for path in changed:
                print(f"  {path.relative_to(ROOT)}")
        else:
            print("Documentation and research ledger are already synchronized.")
        return
    if mode == "verify":
        verify_state(load_state())
        if changed:
            raise SystemExit("checkpoint differs from the reviewed content: " + ", ".join(path.name for path in changed))
        print("XR1 first-pass Double documentation and research ledger verified.")
        return
    for path, content in outputs.items():
        if path.read_text(encoding="utf-8") != content:
            write_atomically(path, content)
    verify_state(load_state())
    print("Applied and verified XR1 first-pass Double documentation and research checkpoint.")


if __name__ == "__main__":
    main()
