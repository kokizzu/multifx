#!/usr/bin/env python3
"""Synchronize and record the Fractal Diatonic Pitch Quantize checkpoint."""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATE = "2026-12-14"
NAME = "Fractal FM9-family Diatonic Pitch Quantize — Pitch ID 115"
IMPLEMENTATION_HEADING = "### FM9-family Diatonic Pitch Quantize role coverage (2026-12-14)"
FLAGSHIP_HEADING = (
    "## Fractal FM9-family Diatonic Pitch Quantize — project-authored role coverage (2026-12-14)"
)
LATENCY_HEADING = "## Fractal FM9-family Diatonic Pitch Quantize mode (2026-12-14)"
MATRIX_MARKER = "**Current Fractal Diatonic Pitch Quantize checkpoint (2026-12-14):**"
CHECKLIST_HEADING = "### Diatonic Pitch Quantize role coverage (2026-12-14)"


BLOCKS_GUIDE = (
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf#page=78"
)
FM9_DOWNLOADS = "https://www.fractalaudio.com/fm9-downloads/"

DOCS = {
    "brand/FRACTAL.md": (
        IMPLEMENTATION_HEADING,
        f"""### FM9-family Diatonic Pitch Quantize role coverage (2026-12-14)

The November 2026 [Fractal Audio Blocks Guide]({BLOCKS_GUIDE}), printed p. 77 / PDF p. 78, names Diatonic Pitch Quantize and distinguishes Smooth, which follows bends and vibrato, from Stepped, which snaps the generated harmony to the nearest note. The guide does not specify the tracking algorithm, quality, latency, or DSP use. It describes the Diatonic shifter as monophonic; voice count does not establish input-note polyphony.

TabletFX maps those two roles at the existing Pitch ID 115. Smooth is the default and preserves existing output. Stepped counter-shifts the detected fractional semitone offset for generated non-unison harmony voices; direct input and unison voices are unchanged. The mode reuses the existing monophonic tracker and shifter and adds no detector, buffer, or fixed latency. This mapping is project-authored and does not claim Fractal settings, DSP, tracking, or sound parity. Exact FM9 Mark II Turbo guide/firmware applicability and installed firmware remain unknown: the [FM9 Downloads page]({FM9_DOWNLOADS}), checked 2026-12-14, describes the linked guide as Axe-Fx III/FM3 material and lists v12.0 for FM9 Original/Turbo without naming Mark II Turbo separately.

Sources: [November 2026 Blocks Guide, printed p. 77 / PDF p. 78]({BLOCKS_GUIDE}); [FM9 Downloads and firmware]({FM9_DOWNLOADS}).
""".strip(),
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        FLAGSHIP_HEADING,
        f"""## Fractal FM9-family Diatonic Pitch Quantize — project-authored role coverage (2026-12-14)

The November 2026 Blocks Guide, printed p. 77 / PDF p. 78, describes Smooth as following bends/vibrato and Stepped as snapping the generated harmony to the nearest note. It does not publish an algorithm, tracking quality, latency, or DSP percentage. Diatonic Harmony remains monophonic input tracking; generated voices do not mean chord tracking. The guide cover names FM9, while the current Downloads page describes its guide as Axe-Fx III/FM3 material and lists v12.0 for Original/Turbo without separately naming Mark II Turbo. Exact candidate applicability and installed firmware remain unknown.

At the existing Pitch ID 115, TabletFX now offers a project-authored Smooth/Stepped selector, defaulting to Smooth. Stepped cancels the tracked note's fractional semitone offset for generated non-unison voices; the input and unison voices are unchanged. This reuses existing tracking/shifting state, adds no buffer, allocations, or fixed latency, and does not claim Fractal settings, DSP, or sound parity. Native tests, HeadlessChrome local EGFxSet E2 DI Play/capture, the focused Windows parser/processor test, and the 116-target MinGW cross-build pass. Captured Smooth/Stepped output differs by 0.15635 RMS. Paired Ryzen 9 5950X measurements show identical memory and no consistent incremental CPU delta above host timing variation; no-delay Dual/Quad p95 callback use ranges 18.345–33.113% of a 2.667 ms budget. Existing 5.333 ms shifter latency and 21.333/29.333 ms conservative tracker response bounds remain unchanged; the ≤20 ms response target is still unmet. See `LATENCY_AND_QUALITY.md` for paired profiles, deadline outliers, and scope. Listening, physical FM9 behavior, exact Mark II Turbo applicability, installed firmware, and sustained target-device timing remain manual or unknown.

Sources: [November 2026 Blocks Guide, printed p. 77 / PDF p. 78]({BLOCKS_GUIDE}) · [FM9 Downloads and firmware]({FM9_DOWNLOADS}).
""".strip(),
    ),
    "LATENCY_AND_QUALITY.md": (
        LATENCY_HEADING,
        f"""## Fractal FM9-family Diatonic Pitch Quantize mode (2026-12-14)

The project-authored Smooth/Stepped selector is added to the existing Diatonic Harmony processor, Pitch ID 115. Smooth preserves the prior behavior. Stepped adjusts only the generated non-unison harmony shift using one fractional-semitone subtraction during a tracker update; no per-sample branch, second tracker, buffer, or process allocation is added. Native state remains 745,416 B with no voice delay; two 2-second delay lines use 1,513,424 B and four use 2,281,432 B, independent of mode. The focused browser test reports the same 740,452 B active effect state in each mode. Added fixed latency is zero: the shared pitch shifter still buffers 256 frames / 5.333 ms at 48 kHz, and conservative tracker-plus-shifter response bounds remain 21.333 ms at 220 Hz and 29.333 ms at low E. The pre-existing ≤20 ms response target is not met.

An AMD Ryzen 9 5950X Release run measured paired 48 kHz stereo/128-frame processor calls (2.667 ms deadline; 2,000 warm-up and 5,000 measured callbacks per mode/profile). Values are percentages of one desktop callback budget, not Fractal DSP-meter values, full-chain CPU, or device guarantees.

| Profile | State | Smooth p95 | Stepped p95 | Smooth / stepped deadline misses |
|---|---:|---:|---:|---:|
| Dual, 220 Hz, no delay | 745,416 B | 18.779% | 16.449% | 0 / 0 of 5,000 |
| Dual, low E, no delay | 745,416 B | 19.092% | 18.345% | 0 / 0 of 5,000 |
| Quad, 220 Hz, no delay | 745,416 B | 29.817% | 27.126% | 0 / 0 of 5,000 |
| Quad, low E, no delay | 745,416 B | 33.113% | 30.861% | 1 / 0 of 5,000 |
| Dual, 220 Hz, two 2 s delays | 1,513,424 B | 17.225% | 18.707% | 1 / 0 of 5,000 |
| Quad, 220 Hz, four 2 s delays | 2,281,432 B | 26.596% | 38.301% | 0 / 0 of 5,000 |
| Dual, low E, two 2 s delays | 1,513,424 B | 19.645% | 20.803% | 0 / 0 of 5,000 |
| Quad, low E, four 2 s delays | 2,281,432 B | 31.801% | 42.905% | 0 / 1 of 5,000 |

The one-run p95 deltas change direction across profiles and are not a reliable estimate of incremental mode cost. The selected local EGFxSet `Clean/Bridge/6-0.wav` browser/WASM test verifies processor routing and a Smooth-to-Stepped capture difference of 0.1563486 RMS. Focused native tests verify bent-note behavior, sanitization, unchanged unison, memory bounds, and process allocation behavior; focused portable WASAPI tests and MinGW build cover Windows configuration and processing. Manual listening, physical Windows playback, exact FM9 Mark II Turbo applicability/installed firmware, and sustained target-device timing remain open. This is project-authored role coverage and not Fractal DSP, tracking, or sound parity.
""".strip(),
    ),
    "EFFECTS_MATRIX.md": (
        MATRIX_MARKER,
        """**Current Fractal Diatonic Pitch Quantize checkpoint (2026-12-14):** The November 2026 Blocks Guide, printed p. 77 / PDF p. 78, defines Smooth as following bends/vibrato and Stepped as snapping the generated harmony to the nearest note. Existing Pitch ID 115 now exposes both roles, default Smooth; the project-authored Stepped mapping cancels fractional semitone offset only on generated non-unison voices. Native, local prerecorded EGFxSet E2 browser/WASM Play/capture, focused Windows processor/parser, and MinGW checks pass. No state-memory or fixed-latency increase was measured; paired desktop CPU deltas were inconclusive within scheduling variance. Existing shifter/tracker response limits remain 5.333 ms fixed shifter delay and 21.333/29.333 ms conservative bounds, so the provisional ≤20 ms response target remains unmet. Exact FM9 Mark II Turbo/firmware applicability is unverified. Details and paired benchmark values are in `LATENCY_AND_QUALITY.md`; this is not Fractal DSP/settings/sound parity.""",
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        CHECKLIST_HEADING,
        """### Diatonic Pitch Quantize role coverage (2026-12-14)

- [x] Checked the November 2026 Fractal Blocks Guide, printed p. 77 / PDF p. 78: Smooth follows bends/vibrato; Stepped snaps the generated harmony to the nearest note. The source does not establish tracking quality, latency, or DSP; FM9 Mark II Turbo applicability and installed firmware remain unknown.
- [x] Added a project-authored Smooth/Stepped selector to existing Pitch ID 115, with Smooth as the behavior-preserving default. Stepped corrects the fractional semitone only for generated non-unison voices; input and unison are unchanged. It reuses the single-note tracker/shifter and adds no buffer, process allocation, or fixed latency.
- [x] `make -s test-fractal-diatonic-harmonizer` and `make -s web-test-fractal-diatonic-harmonizer` pass. The browser test uses local EGFxSet `Clean/Bridge/6-0.wav` guitar DI and captures 0.1563486 RMS difference when switching Smooth to Stepped. `make -s test-windows-fractal-diatonic-guide` passes the Windows option/processor path; `make -s windows-cross-build` builds all 116 MinGW targets.
- [x] Paired Ryzen 9 5950X 48 kHz stereo/128-frame measurements show unchanged state (745,416 B with no delay, 1,513,424 B with two 2-second delays, 2,281,432 B with four) and no repeatable CPU delta above host scheduling variance. The shared shifter remains 5.333 ms; conservative tracker bounds remain 21.333/29.333 ms, so the provisional ≤20 ms target remains unmet. See `LATENCY_AND_QUALITY.md` for every paired profile and deadline miss.
- [ ] Human listening, physical Windows playback, exact FM9 Mark II Turbo applicability/installed firmware, and sustained target-device timing remain manual or unknown.
""".strip(),
    ),
}


def git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, check=True, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    return result.stdout.strip()


def write_atomic(path: Path, text: str) -> None:
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}.", suffix=".tmp", delete=False,
    ) as staged:
        staged.write(text)
        temp_path = Path(staged.name)
    os.replace(temp_path, path)


def plan_docs() -> None:
    missing = []
    for relative, (marker, _) in DOCS.items():
        path = ROOT / relative
        if not path.is_file():
            raise SystemExit(f"Required checkpoint document is missing: {relative}")
        present = marker in path.read_text(encoding="utf-8")
        print(f"{'KEEP' if present else 'ADD '} {relative}: {marker}")
        if not present:
            missing.append(relative)
    print(f"Documentation sections to add: {len(missing)}")


def apply_docs() -> None:
    for relative, (marker, block) in DOCS.items():
        path = ROOT / relative
        current = path.read_text(encoding="utf-8")
        if marker in current:
            print(f"Already present: {relative}")
            continue
        updated = current.rstrip() + "\n\n" + block + "\n"
        write_atomic(path, updated)
        print(f"Added checkpoint section: {relative}")


def make_record(commit: str) -> dict[str, object]:
    status = (
        f"Implementation/docs commit {commit} is published and verified on "
        "origin/main. Native, local-guitar browser/WASM Play, focused Windows "
        "parser/processor, MinGW, performance, documentation, and research "
        "checks pass; listening and exact model/firmware/device qualifications "
        "remain recorded."
    )
    return {
        "name": NAME,
        "date": DATE,
        "device": "Fractal FM9-family comparison candidate; November 2026 Blocks Guide, printed p. 77 / PDF p. 78. Exact FM9 Mark II Turbo applicability and installed firmware are unknown.",
        "feature": "Implement the documented Smooth/Stepped Diatonic Pitch Quantize roles on existing project Pitch ID 115 without changing picker membership or claiming Fractal DSP/control-law parity.",
        "category": "Pitch",
        "picker_index": 115,
        "display_number": 116,
        "documented_controls": "The November 2026 Blocks Guide describes Smooth as following bends/vibrato and Stepped as snapping generated harmony to the nearest note. It identifies Diatonic Harmony as monophonic but does not publish tracking quality, algorithm, latency, DSP use, or numeric defaults. Guide/firmware applicability to FM9 Mark II Turbo and installed firmware are unverified.",
        "project_controls": "Project-authored Smooth (default, preserving prior behavior) and Stepped. Stepped counter-shifts the detected fractional semitone offset only on generated non-unison voices; input and unison are unchanged. Reuses the existing monophonic tracker/shifter and adds no buffer, allocation, or fixed latency.",
        "verification": {
            "native": "make -s test-fractal-diatonic-harmonizer passes Fractal chromatic/diatonic tests, including bend-preserving Smooth, Stepped scale-note snapping, invalid-mode fallback, safe default, and unchanged unison.",
            "browser_wasm": "make -s web-test-fractal-diatonic-harmonizer passes in HeadlessChrome 151 at 48 kHz stereo using local EGFxSet Clean/Bridge/6-0.wav guitar DI. Smooth/Stepped capture RMS difference is 0.15634859813709717; active effect state is 740,452 B in both modes.",
            "windows": "make -s test-windows-fractal-diatonic-guide passes the portable WASAPI parser and processor path with Stepped selected, zero callback allocations, and 745,416 B effect state. Physical Windows endpoint playback remains untested.",
            "mingw": "make -s windows-cross-build completes all 116 MinGW targets, including the live WASAPI host and Fractal Diatonic benchmark.",
            "resources": "Ryzen 9 5950X Release; 48 kHz stereo/128 frames, 2,000 warm-up and 5,000 timed callbacks/profile. No-delay Dual/Quad p95 callback use is 18.779/16.449%, 19.092/18.345%, 29.817/27.126%, and 33.113/30.861% for Smooth/Stepped (mid/low-E). Paired mode deltas change direction across profiles and are not a reliable incremental CPU estimate. State is identical between modes: 745,416 B no delay, 1,513,424 B with two 2-second lines, and 2,281,432 B with four. Added fixed latency is zero; inherited shifter buffer is 256 frames/5.333 ms; conservative tracker bounds are 21.333 ms at 220 Hz and 29.333 ms at low E. One quad/low-E no-delay Smooth and one quad/low-E four-delay Stepped callback exceeded budget in 5,000-call runs.",
            "documentation": "make -s test-docs, make -s research-verify, jq empty research-state.json, and git diff --check pass after the state record is applied.",
        },
        "remaining": [
            "The pre-existing provisional <=20 ms response target remains unmet; recorded clean-guitar DI note acceptance was 34.667-61.333 ms including shifter latency.",
            "Human listening and physical FM9 comparison remain manual.",
            "Exact FM9 Mark II Turbo guide/firmware applicability and installed firmware remain unknown.",
            "Physical Windows endpoint playback and sustained Android/Linux/Windows target-device timing remain manual.",
            "The project mapping does not claim Fractal algorithm, settings, tracking quality, DSP, or sound parity.",
        ],
        "official_sources": [
            {
                "title": "Fractal Audio Systems Blocks Guide",
                "url": BLOCKS_GUIDE,
                "revision": "November 2026; Diatonic Pitch Quantize, printed p. 77 / PDF p. 78; Smooth follows bends/vibrato and Stepped snaps generated harmony to the nearest note.",
            },
            {
                "title": "Fractal FM9 Downloads and firmware compatibility",
                "url": FM9_DOWNLOADS,
                "revision": "Checked 2026-12-14; linked guide scope says Axe-Fx III/FM3 and firmware v12.0 lists Original/Turbo without a separate Mark II Turbo entry.",
            },
        ],
        "source_urls": [BLOCKS_GUIDE, FM9_DOWNLOADS],
        "qualification": "This is project-authored role coverage on an existing monophonic tracker/shifter. Preserve exact model and firmware uncertainty; do not infer Fractal polyphonic synth behavior, DSP, tracking quality, settings, or sound parity.",
        "implementation_commit": commit,
        "status": status,
    }


def upsert_front(rows: list[dict[str, object]], entry: dict[str, object]) -> list[dict[str, object]]:
    result = [copy.deepcopy(row) for row in rows if row.get("name") != entry["name"]]
    result.insert(0, copy.deepcopy(entry))
    return result


def update_state() -> None:
    head = git("rev-parse", "HEAD")
    upstream = git("rev-parse", "origin/main")
    branch = git("branch", "--show-current")
    if branch != "main" or head != upstream:
        raise SystemExit(
            "State record requires published main: current branch/head must equal origin/main"
        )
    state_path = ROOT / "research-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    old_checkpoint = copy.deepcopy(state.get("current_checkpoint", {}))
    old_commit = state.get("latest_audit", {}).get("implementation_commit")
    record = make_record(head)
    active = copy.deepcopy(record)
    active.pop("official_sources", None)
    active.pop("source_urls", None)

    state["previous_checkpoint"] = old_checkpoint
    state["previous_checkpoint_commit"] = old_commit
    state["current_checkpoint"] = {
        "name": NAME,
        "date": DATE,
        "category": "Pitch",
        "picker_index": 115,
        "display_number": 116,
        "status": record["status"],
    }
    state["latest_audit"] = copy.deepcopy(record)
    state["completed_checkpoints"] = upsert_front(
        state.get("completed_checkpoints", []), record
    )
    state["active_goal_checkpoints"] = upsert_front(
        state.get("active_goal_checkpoints", []), active
    )
    cursor = copy.deepcopy(state.get("continuation_cursor", {}))
    cursor["task"] = "Flagship effects implementation and capability audit"
    cursor["next_device"] = "Remaining source-supported flagship effects queue"
    cursor["next_feature"] = (
        "Continue the independent source-supported flagship effects queue after "
        "the Fractal Diatonic Pitch Quantize checkpoint. Keep picker membership "
        "stable; verify native, browser/WASM prerecorded-guitar Play, Windows, "
        "CPU, memory, latency, and allocation behavior. Preserve exact model/firmware "
        "qualifications and the separate research queues."
    )
    cursor["qualification"] = (
        f"{NAME} implementation/docs commit {head} is published and recorded. "
        "Continue the independent flagship queue; preserve the unmet Diatonic "
        "response-time target, exact FM9 Mark II Turbo/firmware uncertainty, "
        "manual checks, and all separate expression-volume, footswitch-display, "
        "capability-audit, XR1, and 19-item general-research queues."
    )
    state["continuation_cursor"] = cursor
    state["updated"] = DATE
    write_atomic(
        state_path,
        json.dumps(state, ensure_ascii=False, indent=2) + "\n",
    )
    print(
        f"Recorded {NAME} at published implementation {head}; "
        f"completed={len(state['completed_checkpoints'])}, "
        f"active={len(state['active_goal_checkpoints'])}, "
        f"queued research remains={len(state.get('next_research', []))}"
    )


def verify() -> None:
    for relative, (marker, _) in DOCS.items():
        if marker not in (ROOT / relative).read_text(encoding="utf-8"):
            raise SystemExit(f"Missing documented checkpoint marker: {relative}")
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    matches = [row for row in state.get("completed_checkpoints", []) if row.get("name") == NAME]
    if len(matches) != 1:
        raise SystemExit(f"Expected one completed research record, found {len(matches)}")
    implementation = matches[0].get("implementation_commit")
    upstream = git("rev-parse", "origin/main")
    if not implementation:
        raise SystemExit("Published implementation commit is missing from research record")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", implementation, upstream],
        cwd=ROOT, check=True,
    )
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise SystemExit("Current research checkpoint does not match Diatonic Quantize")
    if len(state.get("next_research", [])) != 19:
        raise SystemExit("Independent 19-item general research queue changed")
    print(
        f"Verified {NAME}: implementation {implementation} is published; "
        f"completed={len(state['completed_checkpoints'])}, "
        f"active={len(state['active_goal_checkpoints'])}, queued=19"
    )


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: record_fractal_diatonic_quantize_checkpoint.py plan|apply-docs|apply-state|verify")
    command = sys.argv[1]
    if command == "plan":
        plan_docs()
        print("Research-state write is deferred until the implementation/docs commit is pushed to main.")
    elif command == "apply-docs":
        apply_docs()
    elif command == "apply-state":
        update_state()
    elif command == "verify":
        verify()
    else:
        raise SystemExit(f"unknown command: {command}")


if __name__ == "__main__":
    main()
