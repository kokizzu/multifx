#!/usr/bin/env python3
"""Prepare and record the validated Prime-inspired looper timing checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATE = "2026-12-12"
NAME = "HeadRush Prime Looper Quantize Changes — project-authored local bar scheduler"
EXPECTED_CURRENT = "Fractal FM9-family Chorus and Flanger LFO1 Sync — project shared phase source"

DOWNLOADS_URL = "https://www.headrushfx.com/downloads.html"
GUIDE_URL = "https://cdn.inmusicbrands.com/Software/SGEE/HeadRush%20Prime%20-%20User%20Guide%20-%20v4.1.0.pdf"
FIRMWARE_URL = "https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf"

BRAND_SECTION = '''
### Prime Looper Quantize Changes — project-authored mapping (2026-12-12)

HeadRush's [current downloads page](DOWNLOADS_URL) lists the Prime v5.2 User
Guide and firmware updater (checked 2026-12-12). The current v5.2 guide PDF was
not readable in this source pass. The inspectable official [Prime User Guide
v4.1.0](GUIDE_URL), §§4.14–4.14.1, documents 1/2 Speed and 2X Speed,
Global Tempo Sync and Global Tempo, including MIDI tempo receive when enabled
in Global Settings. The cumulative [v5.2.0 firmware notes](FIRMWARE_URL),
released October 2026, retain the feature history and identify Quantize Changes
as introduced in v4.0.0: with Looper Global Tempo Sync enabled, Speed Change
applies on the next measure downbeat. The listed current version does not show
the compared unit's installed firmware.

TabletFX adds two independent project-authored options to the existing Phrase
Looper (picker ID 60): **Speed Tempo Sync** and **Quantize Changes**, both Off
by default. When both are enabled during active playback or overdubbing, a
request to toggle the existing full/half-speed mode is queued for the next
4/4 bar boundary on a local sample-frame clock. Its phase begins at the
looper's first processed frame; BPM uses the existing 40–300 BPM range and
120 BPM default. Record-start/stop grid quantization remains independent.
Changes while stopped are immediate; turning either option off or stopping
flushes a queued request. This implements only full ↔ half speed; there is no
2× Speed setting. The application has no shared song-position or MIDI-clock
input, and this mapping does not claim Prime timing, control, DSP, or sound
parity. The project adds 16 B of fixed state, no sample storage, no callback
allocation, and no fixed audio latency.
'''.replace("DOWNLOADS_URL", DOWNLOADS_URL).replace("GUIDE_URL", GUIDE_URL).replace("FIRMWARE_URL", FIRMWARE_URL)

LATENCY_SECTION = '''

## Phrase Looper Prime-inspired Quantize Changes — 2026-12-12

The project-authored **Speed Tempo Sync** and **Quantize Changes** controls
default Off and schedule only the existing full/half-speed toggle. With both
enabled, a request during playback or overdubbing waits for the next local 4/4
measure boundary, using the current BPM on a sample-frame phase that begins at
the looper's first processed frame. Stopped changes are immediate; disabling
either option or stopping applies the queued value. This is separate from the
record-start/stop quantization grid. The project has no shared song-position or
MIDI-clock input and does not implement the Prime's 2× Speed mode.

On an AMD Ryzen 9 5950X Linux Release build, `make -s bench-phrase-looper`
measured a 48 kHz stereo, 128-frame callback (2.666667 ms budget). In the
single pending-state diagnostic, baseline and queued-playback p95 were both
0.000830 ms (0.031125% of the callback budget); the measured boundary callback
was 0.000890 ms (0.033375%). The run used 256 callbacks in each comparison
profile, so it is a short host diagnostic rather than a stable device-load
estimate. The effect state is 3,072,280 B, +16 B versus the preceding state;
the browser reports 3,072,216 B, also +16 B. It adds no sample buffer, callback
allocation, or fixed audio latency. The broader 30,000-callback playback
profile reports p95 0.001300 ms (0.048750% of budget), with zero deadline
misses; these isolated desktop processor calls do not predict Android or
Windows-device performance or any HeadRush DSP use.
The focused Windows processor test ran 5,000 callbacks on the Linux test host
at 48 kHz stereo / 128 frames and measured active/off/incremental p95 values of
0.061500% / 0.051000% / 0.010500% of the callback budget, with zero misses and
allocations; this is not a physical WASAPI endpoint measurement.
'''

CHECKLIST_SECTION = '''

## HeadRush Prime Looper Quantize Changes — 2026-12-12

- [x] Verify the current HeadRush Downloads page lists Prime v5.2 guide/firmware; inspect Prime User Guide v4.1.0 §§4.14–4.14.1 and cumulative v5.2.0 release notes. The notes place next-measure Speed Change quantization in v4.0.0; installed hardware firmware remains unknown and the current v5.2 model guide was not readable in this pass.
- [x] Add project-authored Speed Tempo Sync and Quantize Changes controls to existing Phrase Looper ID 60, both Off by default and independent of record-grid quantization. Active changes queue to the next local 4/4 bar; stopped changes remain immediate. The project covers only full/half speed, has no shared song-position/MIDI clock, and claims no Prime parity.
- [x] `make -s test-loop-quantizer` and `make -s test-phrase-looper` pass boundary, fractional-tempo, saturation, opt-in defaults, immediate mode, cancellation/flush, and zero-allocation coverage.
- [x] `make -s web-test-phrase-looper` passes HeadlessChrome 151 Play with the existing local prerecorded Guitar-TECHS DI; the speed change was observed pending and the queued label cleared automatically to Half Time after 320.72 ms at 300 BPM. The run separately captured 32,768 Half Time frames from a 65,536-frame source (0.5 ratio). `make -s test-windows-phrase-looper` passes the WASAPI parser/callback tests, and `make -s windows-cross-build` links all 110 MinGW targets including the live host and tests.
- [x] `make -s bench-phrase-looper` reports 0.031125% baseline and pending p95 callback budget share, a 0.033375% boundary callback, 3,072,280 B native / 3,072,216 B active WASM looper state (+16 B each), zero process allocations, and no new fixed latency or sample storage. These are single-host diagnostics, not a device or HeadRush DSP estimate.
- [x] Synchronize `brand/HEADRUSH.md`, `FLAGSHIP_EFFECT_COMPARISON.md`, `EFFECTS_MATRIX.md`, `LATENCY_AND_QUALITY.md`, and this checklist; run documentation/research validators and inspect the reviewed diff.
- [ ] Publish the validated implementation checkpoint to verified upstream `main`, record the verified commit in `research-state.json`, and confirm zero ahead/behind.
- [ ] Human listening, physical Prime comparison, installed firmware, physical Windows playback, and sustained Android/Linux/Windows target-device timing remain manual or unknown.
'''

OLD_PRIME_ROW_PREFIX = "| **HeadRush Prime** — current official FAQ and User Guide |"
NEW_PRIME_ROW = (
    "| **HeadRush Prime** — User Guide v4.1.0 §§4.14–4.14.1; cumulative firmware notes v5.2.0 (October 2026); current Downloads page checked 2026-12-12 | "
    "Current FAQ lists up to 50 layers, 5 minutes per layer, and 20 minutes total, with one loop at a time; Peel removes the last layer and Insert overwrites a section. The guide documents 1/2 Speed and 2X Speed, Global Tempo Sync/Global Tempo, and MIDI tempo receive when enabled. Cumulative notes identify Quantize Changes as a v4.0.0 addition: with Looper Global Tempo Sync on, Speed Change applies at the next measure downbeat. | "
    "Exact v5.2 user-guide model table and installed firmware were not verified. TabletFX maps only full↔half speed to an Off-by-default project-local 4/4 scheduler at 40–300 BPM, with no shared song-position/MIDI clock or 2× mode; it remains distinct from record-start/stop quantization. The project supports one short layer and no save/file workflow, unlike Prime; no controls, capacity, DSP, or sound parity are claimed. "
    "[FAQ](https://support.headrushfx.com/en/support/solutions/articles/69000834532-headrush-prime-frequently-asked-questions) · "
    f"[v4.1.0 User Guide]({GUIDE_URL}) · [v5.2.0 release notes]({FIRMWARE_URL}) · [current Downloads]({DOWNLOADS_URL}) |"
)

MATRIX_OLD = (
    "Quantization is exposed to the browser/WASM route: Off by default, with project-authored quarter/eighth/sixteenth and eighth-/sixteenth-triplet grids at 40–300 BPM (120 default)."
)
MATRIX_NEW = (
    MATRIX_OLD +
    " This record-start/stop grid is separate from project-authored Speed Tempo Sync and Quantize Changes (both Off by default): while playing or overdubbing, enabling both queues the existing full/half-speed toggle to the next local 4/4 bar at 40–300 BPM (120 default), with phase from the looper's first processed frame. Stopped changes are immediate; disabling either option or stopping applies a pending change. The project has no shared song-position/MIDI-clock input and no 2× speed control; this is not Prime behavior."
)
MATRIX_BROWSER_OLD = (
    "The latest browser run recorded 66,560 full-speed frames, 33,280 Half Time frames (0.5 ratio), then a 26,624-frame loop; Single Play completed its current pass in 236.735 ms of a 554.667 ms full-pass duration, with playback RMS 0.042176 and post-wrap RMS 0. One-shot playback stopped at wrap. Replacement captured 4,096 frames; undo restored 26,624 frames and redo restored 4,096; replacement output RMS was 0.067419. WASM effect memory remained 3,072,152 B. Browser-clock capture counts and RMS vary by run."
)
MATRIX_BROWSER_STALE = (
    "A prior browser run recorded 66,560 full-speed frames, 33,280 Half Time frames (0.5 ratio), then a 26,624-frame loop; Single Play completed its current pass in 236.735 ms of a 554.667 ms full-pass duration, with playback RMS 0.042176 and post-wrap RMS 0. One-shot playback stopped at wrap. Replacement captured 4,096 frames; undo restored 26,624 frames and redo restored 4,096; replacement output RMS was 0.067419. Browser-clock capture counts and RMS vary by run. The latest focused speed-change smoke (2026-12-12) recorded 65,536 full-speed frames, measured 33,024 Half Time frames (0.50390625 ratio), observed a queued speed change and its application after 235.25 ms at 300 BPM, and reported 3,072,216 B active WASM looper memory."
)
MATRIX_BROWSER_NEW = (
    "A prior browser run recorded 66,560 full-speed frames, 33,280 Half Time frames (0.5 ratio), then a 26,624-frame loop; Single Play completed its current pass in 236.735 ms of a 554.667 ms full-pass duration, with playback RMS 0.042176 and post-wrap RMS 0. One-shot playback stopped at wrap. Replacement captured 4,096 frames; undo restored 26,624 frames and redo restored 4,096; replacement output RMS was 0.067419. Browser-clock capture counts and RMS vary by run. The latest focused speed-change smoke (2026-12-12) reports active Phrase Looper playback from the local Guitar-TECHS DI, a Half Time request observed pending, and the queued UI status automatically changing to Half Time after 320.72 ms at 300 BPM. Active WASM looper memory is 3,072,216 B."
)

CHECKPOINT = {
    "name": NAME,
    "date": DATE,
    "device": "HeadRush Prime. Downloads page checked 2026-12-12 lists User Guide/firmware v5.2; the inspectable Prime guide is v4.1.0 and installed device firmware is unknown.",
    "feature": "Project-authored Speed Tempo Sync and Quantize Changes on existing Phrase Looper ID 60; both Off by default and independent of record-grid quantization. No picker row or model membership change.",
    "category": "Loop & performance",
    "picker_index": 60,
    "display_number": 61,
    "documented_controls": "The official Prime User Guide v4.1.0 §§4.14–4.14.1 documents 1/2 Speed, 2X Speed, Global Tempo Sync/Global Tempo, and MIDI tempo receive when enabled in Global Settings. The current Downloads page checked 2026-12-12 lists v5.2 user guide/firmware, but its exact model-specific looper text was not readable in this audit. Cumulative v5.2.0 firmware instructions (released October 2026) identify Quantize Changes as introduced in firmware v4.0.0 and say Speed Change applies at the next measure downbeat when Looper Global Tempo Sync is enabled. Installed firmware is unknown.",
    "project_controls": "Project-authored Speed Tempo Sync and Quantize Changes are both Off by default and operate independently of the record-start/stop grid. With both enabled during active playback/overdub, the existing full/half-speed setting queues to the next 4/4 boundary on a local sample-frame clock starting at the looper's first processed frame; the existing 40–300 BPM range and 120 BPM default are used. Changes while stopped are immediate; disabling either option or stopping flushes the pending mode. The implementation has no shared song-position/MIDI-clock input and no 2× Speed control. It adds 16 B fixed state, no sample storage, no callback allocation, and no fixed latency. These are project choices, not Prime settings or timing parity.",
    "verification": {
        "native": "`make -s test-loop-quantizer` and `make -s test-phrase-looper` pass local bar boundaries, fractional BPM phase, saturation, default-Off/immediate behavior, separate record quantization, pending cancellation/flush, and zero process allocations.",
        "browser": "`make -s web-test-phrase-looper` builds the shared WASM module and passes HeadlessChrome 151 using the existing prerecorded Guitar-TECHS stereo DI through the browser Play route. It observes the speed request pending, then confirms the status UI automatically changes from queued to Half Time after 320.72 ms at the test's 300 BPM. The run separately captures 32,768 Half Time frames from a 65,536-frame source (0.5 ratio); active WASM looper memory is 3,072,216 B. This verifies control/status routing and playback, not listening quality or Prime parity.",
        "windows": "`make -s test-windows-phrase-looper` passes WASAPI command-line validation and queued speed-change callback coverage; `make -s windows-cross-build` links all 110 MinGW targets, including the live host and tests. These checks ran on Linux and do not verify a physical Windows audio endpoint.",
        "performance": "`make -s bench-phrase-looper` on AMD Ryzen 9 5950X Linux Release, 48 kHz stereo/128-frame callbacks (2.666667 ms), measures the short 256-callback speed-queue diagnostic at 0.000830 ms baseline and pending p95 (0.031125% budget each); the boundary callback is 0.000890 ms (0.033375%). The broader 30,000-callback playback profile is 0.001300 ms p95 (0.048750%). Native looper state is 3,072,280 B and active WASM is 3,072,216 B, each +16 B; no new sample storage, callback allocation, fixed latency, or deadline miss is reported. This is isolated desktop processor timing, not target-device load or HeadRush DSP.",
        "documentation": "The exact source revisions, control mapping, UI behavior, memory and benchmark limits are recorded in `brand/HEADRUSH.md`, `FLAGSHIP_EFFECT_COMPARISON.md`, `EFFECTS_MATRIX.md`, `LATENCY_AND_QUALITY.md`, and `IMPLEMENTATION_CHECKLIST.md`; documentation, research-state, JSON, and whitespace checks run before publication."
    },
    "remaining": [
        "HeadRush Prime's installed firmware, exact current v5.2 looper model table, and any timing differences across firmware remain unknown.",
        "Human listening and comparison with a physical Prime remain manual; the project has no shared song-position/MIDI clock and does not implement 2× speed.",
        "Physical Windows playback and sustained Android/Linux/Windows target-device timing remain untested."
    ],
    "official_sources": [
        {"title": "HeadRush Downloads — Prime current guide and firmware listing", "url": DOWNLOADS_URL, "revision": "Checked 2026-12-12; lists Prime User Guide v5.2 and Firmware v5.2. Installed unit firmware is unknown."},
        {"title": "HeadRush Prime User Guide v4.1.0", "url": GUIDE_URL, "revision": "Exact-model User Guide v4.1.0, §§4.14–4.14.1 (printed pp. 47–49), checked 2026-12-12. Documents 1/2 Speed, 2X Speed, Global Tempo Sync/Global Tempo and MIDI tempo use when enabled; its revision is not evidence of installed firmware or the exact current v5.2 guide."},
        {"title": "HeadRush Prime Firmware Update Instructions v5.2.0", "url": FIRMWARE_URL, "revision": "Cumulative firmware notes; v5.2.0 released October 2026. Historical v4.0.0 section states Quantize Changes applies Speed Change at the next measure downbeat when Looper Global Tempo Sync is enabled."}
    ],
    "official_source": {"urls": [DOWNLOADS_URL, GUIDE_URL, FIRMWARE_URL]},
    "source_urls": [DOWNLOADS_URL, GUIDE_URL, FIRMWARE_URL],
    "qualification": "Project-authored local 4/4 measure scheduling for the existing full/half-speed toggle only. Preserve separation from record-grid quantization; do not infer shared MIDI/song-position clocking, 2× speed, Prime settings, firmware applicability, DSP, timing, or sound parity. Model membership and active count are unchanged."
}


def git_text(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True,
                          capture_output=True, text=True).stdout.strip()


def atomic_write(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                     dir=path.parent, prefix=f".{path.name}-",
                                     suffix=".tmp", delete=False) as temp:
        temp.write(content)
        temporary = Path(temp.name)
    os.replace(temporary, path)


def build_document_changes() -> dict[Path, str]:
    changes: dict[Path, str] = {}

    brand = ROOT / "brand/HEADRUSH.md"
    brand_text = brand.read_text(encoding="utf-8")
    if "### Prime Looper Quantize Changes — project-authored mapping" not in brand_text:
        marker = "## Prime\n"
        if brand_text.count(marker) != 1:
            raise ValueError("expected one ## Prime insertion point in brand/HEADRUSH.md")
        brand_text = brand_text.replace(marker, marker + BRAND_SECTION + "\n", 1)
        changes[brand] = brand_text

    flagship = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
    flagship_text = flagship.read_text(encoding="utf-8")
    matching = [line for line in flagship_text.splitlines(keepends=True)
                if line.startswith(OLD_PRIME_ROW_PREFIX)]
    if len(matching) == 1:
        flagship_text = flagship_text.replace(matching[0], NEW_PRIME_ROW + "\n", 1)
        changes[flagship] = flagship_text
    elif len(matching) != 0:
        raise ValueError("expected one old HeadRush Prime looper row in flagship comparison")
    elif NEW_PRIME_ROW not in flagship_text:
        raise ValueError("HeadRush Prime looper row changed; inspect before replacing")

    matrix = ROOT / "EFFECTS_MATRIX.md"
    matrix_text = matrix.read_text(encoding="utf-8")
    if MATRIX_NEW not in matrix_text and matrix_text.count(MATRIX_OLD) == 1:
        matrix_text = matrix_text.replace(MATRIX_OLD, MATRIX_NEW, 1)
        old_memory = "current native stereo state is 3,072,264 B and browser/WASM effect memory is 3,072,200 B"
        new_memory = "current native stereo state is 3,072,280 B and browser/WASM effect memory is 3,072,216 B"
        if matrix_text.count(old_memory) != 1:
            raise ValueError("expected one current Phrase Looper memory statement")
        matrix_text = matrix_text.replace(old_memory, new_memory, 1)
        old_half = "Replace from playhead reuses the buffers and adds 56 B fixed state; Half Time adds 8 B."
        new_half = "Replace from playhead reuses the buffers and adds 56 B fixed state; Half Time adds 8 B; speed-change scheduling adds 16 B fixed state."
        if matrix_text.count(old_half) != 1:
            raise ValueError("expected one Phrase Looper fixed-state statement")
        matrix_text = matrix_text.replace(old_half, new_half, 1)
        if matrix_text.count(MATRIX_BROWSER_OLD) != 1:
            raise ValueError("expected one historical Phrase Looper browser-result paragraph")
        matrix_text = matrix_text.replace(MATRIX_BROWSER_OLD, MATRIX_BROWSER_NEW, 1)
        changes[matrix] = matrix_text
    elif MATRIX_NEW in matrix_text:
        if matrix_text.count(MATRIX_BROWSER_OLD) == 1:
            matrix_text = matrix_text.replace(MATRIX_BROWSER_OLD, MATRIX_BROWSER_NEW, 1)
            changes[matrix] = matrix_text
        elif matrix_text.count(MATRIX_BROWSER_STALE) == 1:
            matrix_text = matrix_text.replace(MATRIX_BROWSER_STALE, MATRIX_BROWSER_NEW, 1)
            changes[matrix] = matrix_text
        elif MATRIX_BROWSER_NEW not in matrix_text:
            raise ValueError("Phrase Looper browser-result text changed; inspect before replacing")
    else:
        raise ValueError("Phrase Looper record-grid text changed; inspect before replacing")

    latency = ROOT / "LATENCY_AND_QUALITY.md"
    latency_text = latency.read_text(encoding="utf-8")
    if "## Phrase Looper Prime-inspired Quantize Changes — 2026-12-12" not in latency_text:
        changes[latency] = latency_text.rstrip() + LATENCY_SECTION
    elif latency_text.endswith("\n\n"):
        changes[latency] = latency_text.rstrip() + "\n"

    checklist = ROOT / "IMPLEMENTATION_CHECKLIST.md"
    checklist_text = checklist.read_text(encoding="utf-8")
    if "## HeadRush Prime Looper Quantize Changes — 2026-12-12" not in checklist_text:
        changes[checklist] = checklist_text.rstrip() + CHECKLIST_SECTION
    else:
        stale = "the speed change was observed pending and applied after 235.25 ms at the test tempo."
        current = "the speed change was observed pending and the queued label cleared automatically to Half Time after 320.72 ms at 300 BPM. The run separately captured 32,768 Half Time frames from a 65,536-frame source (0.5 ratio)."
        if checklist_text.count(stale) == 1:
            changes[checklist] = checklist_text.replace(stale, current, 1)
        elif current not in checklist_text:
            raise ValueError("Prime looper checklist browser result changed; inspect before replacing")
    if checklist not in changes and checklist_text.endswith("\n\n"):
        changes[checklist] = checklist_text.rstrip() + "\n"

    return changes


def show_plan(changes: dict[Path, str]) -> None:
    if not changes:
        print("All Prime looper documentation edits are already present.")
        return
    for path, new_content in changes.items():
        old_content = path.read_text(encoding="utf-8")
        old_lines = old_content.splitlines()
        new_lines = new_content.splitlines()
        print(f"{path.relative_to(ROOT)}: {len(new_lines) - len(old_lines):+d} net lines")
    print("Planned edits: insert Prime source-backed section, replace Prime looper comparison row, update the existing Phrase Looper matrix row/memory, and append measured latency/checklist records.")


def apply_documents() -> None:
    changes = build_document_changes()
    show_plan(changes)
    for path, content in changes.items():
        atomic_write(path, content)
    print(f"Applied {len(changes)} documentation file update(s).")


def insert_or_replace(records: list, value: dict) -> None:
    for index, record in enumerate(records):
        if isinstance(record, dict) and record.get("name") == value["name"] and record.get("date") == value["date"]:
            records[index] = copy.deepcopy(value)
            return
    records.insert(0, copy.deepcopy(value))


def updated_state(state: dict, head: str) -> dict:
    current = state.get("current_checkpoint")
    if isinstance(current, dict) and current.get("name") == NAME:
        return copy.deepcopy(state)
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    if not isinstance(state.get("next_research"), list):
        raise ValueError("independent next_research must remain a list")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["status"] = (
        f"Implementation/documentation commit {head} is verified on origin/main at zero ahead/behind. "
        "Focused native, local prerecorded-guitar browser/WASM Play, Windows processor, and MinGW checks pass; "
        "source and physical-device limits remain recorded."
    )
    insert_or_replace(result["completed_checkpoints"], checkpoint)
    active = {key: checkpoint[key] for key in (
        "name", "date", "device", "feature", "category", "picker_index", "display_number", "status")}
    insert_or_replace(result["active_goal_checkpoints"], active)
    result["updated"] = DATE
    result["previous_checkpoint_commit"] = head
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {key: checkpoint[key] for key in (
        "name", "date", "category", "picker_index", "display_number", "status")}
    result["latest_audit"] = copy.deepcopy(checkpoint)
    next_feature = (
        "Prime Quantize Changes for the Phrase Looper's full/half-speed toggle is implemented, tested, and published as a project-authored local 4/4 scheduler. Continue the exact-source effects/control audit within the selected flagship models; Prime's current v5.2 looper table and installed hardware firmware remain unknown. Preserve the independent expression-volume, footswitch-display, and general research queues."
    )
    for key in ("continuation_cursor", "capability_audit_cursor"):
        cursor = result.get(key)
        if isinstance(cursor, dict):
            cursor["next_device"] = "HeadRush Prime"
            cursor["next_feature"] = next_feature
    return result


def record_ledger(mode: str) -> None:
    path = ROOT / "research-state.json"
    state = json.loads(path.read_text(encoding="utf-8"))
    head = git_text("rev-parse", "HEAD")
    if mode == "ledger-apply":
        if git_text("branch", "--show-current") != "main":
            raise ValueError("research checkpoint must be recorded on primary main")
        if git_text("rev-parse", "origin/main") != head:
            raise ValueError("HEAD must equal freshly fetched origin/main before ledger apply")
        if git_text("status", "--porcelain", "--", "research-state.json"):
            raise ValueError("research-state.json already has local changes")
    result = updated_state(state, head)
    print(f"Checkpoint: {NAME}")
    print(f"Publication commit: {head}")
    print(f"Completed checkpoint records: {len(result['completed_checkpoints'])}")
    print(f"Active-goal records: {len(result['active_goal_checkpoints'])}")
    print(f"Independent research items preserved: {len(result['next_research'])}")
    if state.get("current_checkpoint", {}).get("name") == NAME:
        print("Already recorded; research-state.json unchanged")
        return
    if mode == "ledger-plan":
        print("Plan only; research-state.json unchanged")
        return
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=ROOT,
                                     prefix=".research-state-", suffix=".tmp", delete=False) as temp:
        json.dump(result, temp, ensure_ascii=False, indent=2)
        temp.write("\n")
        temporary = Path(temp.name)
    os.replace(temporary, path)
    print("Updated the current/latest/previous checkpoint records and continuation cursors.")
    print("Preserved all prior records and the independent research queue.")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("prepare-plan", "prepare-apply", "ledger-plan", "ledger-apply"))
    mode = parser.parse_args().mode
    if mode == "prepare-plan":
        show_plan(build_document_changes())
    elif mode == "prepare-apply":
        apply_documents()
    else:
        record_ledger(mode)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
