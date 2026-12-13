#!/usr/bin/env python3
"""Update the source-qualified Prime-inspired Phrase Looper 2x checkpoint."""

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
DATE = "2026-12-14"
NAME = "HeadRush Prime Looper 2× Playback Speed — Phrase Looper ID 60"
GUIDE_URL = "https://cdn.inmusicbrands.com/Software/SGEE/HeadRush%20Prime%20-%20User%20Guide%20-%20v4.1.0.pdf"
FIRMWARE_URL = "https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf"
DOWNLOADS_URL = "https://www.headrushfx.com/downloads.html"

BRAND_SECTION = f'''### Prime Looper 2× Speed — project-authored addition (2026-12-14)

HeadRush's [current downloads page]({DOWNLOADS_URL}) lists the Prime v5.2 User
Guide and firmware updater (checked 2026-12-14). The official v5.2 guide PDF is
listed but its feature pages were not readable in this source pass. The
inspectable official [Prime User Guide v4.1.0]({GUIDE_URL}), §4.14 (printed
p. 47 / PDF p. 46), documents the 1/2 Speed and 2X Speed controls. The
cumulative [v5.2.0 firmware notes]({FIRMWARE_URL}), released October 2026,
retain the v4.0.0 Quantize Changes entry: with Looper Global Tempo Sync enabled,
Speed Change applies at the next measure downbeat. The current guide and notes
do not establish that the compared device runs v5.2 or that all behavior is
unchanged; installed firmware remains unknown.

TabletFX adds project-authored 2× playback speed to the existing Phrase Looper
(picker ID 60), with Normal as the default and Half Time, Normal, and 2× modes
mutually exclusive. Half Time keeps the existing project interpretation of
capturing every other input frame and playing at half speed. The new 2× mode
records every input frame normally, then advances two stored frames per output
frame; it is playback-only and does not preserve pitch. With both existing
Speed Tempo Sync and Quantize Changes enabled, active requests between any of
the three modes queue to the next local 4/4 measure; stopped changes apply
immediately. The local scheduler uses project BPM (40–300, 120 default) and
has no shared song-position or MIDI-clock input. It does not claim Prime timing,
settings, DSP, or sound parity.

Native and browser speed changes reuse the existing fixed loop buffers. Native
maximum-loop state is 3,072,336 B and active WASM state is 3,072,248 B in both
Normal and 2× modes. The change adds no sample storage, fixed algorithmic
latency, or process-time allocation. On Ryzen 9 5950X Release at 48 kHz stereo
with 128-frame callbacks, 30,000-call p95 use is 0.108375% at 1× and 0.105000%
at 2× (0/30,000 deadline misses in either profile); these are desktop
processor timings, not HeadRush DSP or target-device measurements.
'''

FLAGSHIP_ROW = (
    f"| **HeadRush Prime** — User Guide v4.1.0 §4.14; cumulative firmware notes v5.2.0 (October 2026); current Downloads page checked {DATE} | "
    "The inspectable v4.1.0 guide documents 1/2 Speed and 2X Speed; the current Downloads page lists a v5.2 guide and firmware, but its guide PDF feature pages were not readable in this pass. The current FAQ lists up to 50 layers, 5 minutes per layer, and 20 minutes total, with one loop at a time; Peel removes the last layer and Insert overwrites a section. Cumulative notes identify Quantize Changes as a v4.0.0 feature that applies Speed Change at the next measure downbeat when Looper Global Tempo Sync is enabled. | "
    "TabletFX Phrase Looper ID 60 now has Normal (default), Half Time, and playback-only 2× Speed modes. Half Time captures every other input frame and plays at half speed; 2× captures at normal rate and reads two source frames per output frame. Modes are mutually exclusive. Existing Speed Tempo Sync and Quantize Changes remain Off by default; with both on, changes queue to the project's local 4/4 bar, without shared song-position/MIDI clock. Its 4-second base loop and up to four staged local WAV layers do not match Prime's documented capacity or workflow. Installed firmware, current v5.2 guide details, listening, and device timing remain unknown; no Prime settings, timing, DSP, or sound parity is claimed. "
    f"[FAQ](https://support.headrushfx.com/en/support/solutions/articles/69000834532-headrush-prime-frequently-asked-questions) · [v4.1.0 User Guide]({GUIDE_URL}) · [v5.2.0 release notes]({FIRMWARE_URL}) · [current Downloads]({DOWNLOADS_URL}) |"
)

LATENCY_SECTION = f'''## Phrase Looper Prime-inspired 2× Speed — {DATE}

The exact-model Prime User Guide v4.1.0 §4.14 (printed p. 47 / PDF p. 46)
documents separate 1/2 Speed and 2X Speed looper controls. HeadRush's current
Downloads page lists the Prime v5.2 guide and firmware (checked {DATE}), but the
v5.2 guide PDF feature pages could not be read in this source pass. Cumulative
v5.2.0 notes retain Quantize Changes as a v4.0.0 feature: when Looper Global
Tempo Sync is enabled, Speed Change takes effect at the next measure downbeat.
Neither source confirms the compared unit's installed firmware or proves
unchanged behavior in v5.2.

Project-authored Phrase Looper ID 60 adds mutually exclusive Half Time, Normal,
and 2× playback modes; Normal is the default. Half Time captures every other
input frame and plays at half speed. 2× records every input frame at normal
rate, then advances two stored frames per output frame; the resulting time
compression also raises pitch. With the existing Speed Tempo Sync and Quantize
Changes options enabled, requests between any modes wait for the next local 4/4
measure; both options remain Off by default. This local scheduler has no shared
song-position/MIDI clock and is not a Prime timing, settings, DSP, or sound
match. The mode adds no sample storage, fixed latency, or `process()` allocation.

`make -s bench-phrase-looper` on an AMD Ryzen 9 5950X Linux Release build
measured the same maximum four-second stereo loop at 48 kHz, 128 frames per
callback, and a 2.666667 ms budget. Each profile measured 30,000 callbacks after
256 warm-up callbacks. At 1×, p50/p95/p99/p99.9/max use was
0.063375/0.108375/0.134250/0.430875/2.486700% of budget; at 2× it was
0.064875/0.105000/0.130875/0.411750/14.219625%. Both had 0/30,000 deadline
misses. The 2× maximum includes a host-timing outlier; its p95 was effectively
the same as 1×, so the small difference is not evidence of a speedup. Fixed
memory stayed 3,072,336 B native and 3,072,248 B WASM; toggling modes adds no
buffer or per-mode memory. No project-stage latency was added; no HeadRush DSP
percentage or target-device timing is inferred.

`make -s web-test-phrase-looper` passed HeadlessChrome 151 with the existing
prerecorded Guitar-TECHS stereo DI through browser/WASM Play and capture. It
verified the category/control default, a pending quantized 2× request and its
application, output, and unchanged 3,072,248 B looper memory. The focused
Windows processor test passed 5,000 callbacks with zero deadline misses and
allocations, and `make -s windows-cross-build` linked all 115 MinGW targets,
including the live host. Physical listening, a Windows audio endpoint, installed
firmware, and sustained Android/Linux/Windows timing remain manual or unknown.
'''

CHECKLIST_SECTION = f'''## HeadRush Prime Looper 2× Playback Speed — {DATE}

- [x] Verify the official HeadRush Downloads page lists Prime v5.2 guide/firmware, inspect the current v5.2.0 notes, and retain the exact-model v4.1.0 manual evidence and current-guide/installed-firmware limits.
- [x] Add project-authored playback-only 2× speed to existing Phrase Looper ID 60. Keep Normal as the default; keep Half Time capture/playback distinct; preserve the independent record grid, local beat scheduler, and instrument membership.
- [x] `make -s test-phrase-looper` passes native default, forward/reverse, one-shot, full-rate capture, mutually exclusive speed modes, quantized switching, fixed-memory, and zero-allocation coverage.
- [x] `make -s web-test-phrase-looper` passes HeadlessChrome 151 browser/WASM Play using the existing local prerecorded Guitar-TECHS stereo DI; it verifies quantized 2× switching, output, and unchanged active looper memory.
- [x] `make -s test-phrase-looper-wasapi` passes focused Windows startup-option/command and processor checks (5,000 callbacks, zero deadline misses/allocations); `make -s windows-cross-build` links all 115 MinGW targets.
- [x] `make -s bench-phrase-looper` on Ryzen 9 5950X Release, 48 kHz stereo/128 frames, measures 30,000 callbacks per mode: p95 is 0.108375% (1×) / 0.105000% (2×) of the 2.667 ms budget, with 0/30,000 misses. State is 3,072,336 B native / 3,072,248 B WASM and unchanged by speed selection; no buffer, fixed latency, or process allocation is added. The 2× max has a host-timing outlier (14.219625% of budget), so no speedup is claimed.
- [x] Synchronize brand/comparison/matrix/help/latency/checklist/research-state files and run their validators before publishing.
- [ ] Human listening, physical Prime comparison, installed firmware confirmation, physical Windows endpoint playback, and sustained Android/Linux/Windows target-device timing remain manual or unknown.
'''

CHECKPOINT = {
    "name": NAME,
    "date": DATE,
    "device": "HeadRush Prime. Official Downloads page checked 2026-12-14 lists v5.2 User Guide/firmware; inspectable guide is v4.1.0; installed firmware is unknown.",
    "feature": "Project-authored playback-only 2× speed on existing Phrase Looper ID 60, alongside mutually exclusive Half Time and Normal modes. No picker or active inventory change.",
    "category": "Loop & performance",
    "picker_index": 60,
    "display_number": 61,
    "documented_controls": "The exact-model Prime User Guide v4.1.0 §4.14 (printed p. 47 / PDF p. 46) documents 1/2 Speed and 2X Speed. The current Downloads page lists a v5.2 guide, whose feature pages were not readable in this source pass. Cumulative v5.2.0 notes (October 2026) retain the v4.0.0 Quantize Changes history: when Looper Global Tempo Sync is enabled, Speed Change applies at the next measure downbeat. The current guide details and compared unit's installed firmware remain unknown.",
    "project_controls": "Normal is the default. Half Time preserves the project's prior interpretation: capture every other input frame and playback at half speed. 2× captures at normal rate and advances two stored frames per output frame; it is playback-only and not pitch-preserving. The three modes are mutually exclusive. With project-authored Speed Tempo Sync and Quantize Changes both enabled, active mode changes queue to a local 4/4 measure using 40–300 BPM (120 default); stopped changes are immediate. No shared song-position/MIDI clock or Prime behavior/settings/DSP/sound parity is claimed.",
    "verification": {
        "native": "make -s test-phrase-looper passes native default, forward/reverse, one-shot, full-rate capture, mutually exclusive speed modes, quantized switching, fixed-memory, and zero-allocation coverage.",
        "browser_wasm": "make -s web-test-phrase-looper passes HeadlessChrome 151 with the existing local prerecorded Guitar-TECHS stereo DI through browser/WASM Play/capture. The test verifies the categorized control default, pending quantized 2× request and application, output, and unchanged 3,072,248 B active looper memory.",
        "windows": "make -s test-phrase-looper-wasapi passes the Windows startup-option/command parser and processor route (5,000 callbacks, 0 misses and 0 allocations). make -s windows-cross-build links all 115 MinGW targets, including the Windows live host and Phrase Looper benchmark. Physical Windows endpoint playback is not tested.",
        "performance": "AMD Ryzen 9 5950X Linux Release; same maximum 4-second stereo loop; 48 kHz, 128 frames (2.666667 ms deadline), 256 warm-up and 30,000 measured callbacks/mode. 1× p50/p95/p99/p99.9/max = 0.063375/0.108375/0.134250/0.430875/2.486700%; 2× = 0.064875/0.105000/0.130875/0.411750/14.219625%; each 0/30,000 deadline misses. The 2× max is a host-timing outlier; p95 differences are noise-sized. Native/WASM memory is 3,072,336/3,072,248 B and unchanged across modes, with no added buffer, fixed latency, or process allocation. These desktop timings do not predict device performance or HeadRush DSP use.",
        "documentation": "Official source revisions, current v5.2 PDF readability/firmware limits, project-mode distinctions, measurements, UI scope and remaining manual checks are recorded in brand/HEADRUSH.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, web/index.html, LATENCY_AND_QUALITY.md, IMPLEMENTATION_CHECKLIST.md, and research-state.json."
    },
    "remaining": [
        "The current official v5.2 guide is listed, but its feature pages were not readable in this source pass; exact v5.2 looper details and installed firmware remain unknown.",
        "Human listening and comparison with a physical Prime remain manual.",
        "Physical Windows endpoint playback and sustained Android/Linux/Windows target-device timing remain untested.",
        "Project-authored control timing, settings, DSP, and sound are not claimed to match Prime."
    ],
    "official_sources": [
        {"title": "HeadRush Downloads — current Prime guide and firmware listing", "url": DOWNLOADS_URL, "revision": "Checked 2026-12-14; lists Prime User Guide v5.2 and firmware v5.2. Installed device firmware is unknown."},
        {"title": "HeadRush Prime User Guide v4.1.0", "url": GUIDE_URL, "revision": "Exact-model guide §4.14, printed p. 47 / PDF p. 46, checked 2026-12-14; documents 1/2 Speed and 2X Speed. This does not establish installed firmware or v5.2 continuity."},
        {"title": "HeadRush Prime Firmware Update Instructions v5.2.0", "url": FIRMWARE_URL, "revision": "Cumulative firmware notes released October 2026; historical v4.0.0 entry says Quantize Changes applies Speed Change at the next measure downbeat with Looper Global Tempo Sync on. Absence of a new entry does not prove unchanged behavior."}
    ],
    "official_source": {"urls": [DOWNLOADS_URL, GUIDE_URL, FIRMWARE_URL]},
    "source_urls": [DOWNLOADS_URL, GUIDE_URL, FIRMWARE_URL],
    "qualification": "Documented Prime controls justify only a project-authored 2× looper playback mode and the previously recorded quantization behavior class. Preserve current v5.2 guide/installed-firmware uncertainty. No Prime settings, firmware continuity, timing, DSP, or sound parity is claimed."
}

MATRIX_FRAGMENTS = (
    ("queues the existing full/half-speed toggle to the next local 4/4 bar at 40–300 BPM (120 default)",
     "queues Half Time, Normal, or playback-only 2× Speed transitions to the next local 4/4 bar at 40–300 BPM (120 default)"),
    ("The project has no shared song-position/MIDI-clock input and no 2× speed control; this is not Prime behavior.",
     "2× mode records at normal rate and advances two stored frames per output frame; Half Time captures every other input frame and plays at half speed. Normal is the default and modes are mutually exclusive. The project has no shared song-position/MIDI-clock input and claims no Prime timing, settings, DSP, or sound parity."),
    ("current native/browser objects after the Doubler Level, Double/Cut, and long-overdub controls are 3,072,328/3,072,248 B",
     "current native/browser objects after the Doubler Level, Double/Cut, long-overdub, and 2× speed controls are 3,072,336/3,072,248 B"),
)
MATRIX_ADDENDUM = (
    " The focused 2026-12-14 browser/WASM Play test with local Guitar-TECHS DI verifies the 2× control, a quantized mode change and unchanged 3,072,248 B active looper memory. The matched 5950X Release 30,000-callback 1×/2× playback profiles use 0.108375%/0.105000% p95 of the 2.667 ms budget, have zero misses, and retain 3,072,336 B native state. The 2× max (14.219625%) is a host-timing outlier; no speedup or target-device timing claim is made."
)


def read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def replace_once(text: str, old: str, new: str, label: str) -> str:
    if new in text:
        return text
    count = text.count(old)
    if count != 1:
        raise ValueError(f"{label}: expected one old string, found {count}")
    return text.replace(old, new, 1)


def update_brand(text: str) -> str:
    marker = "### BBD Delay and Windows host route (2026-12-12)"
    if BRAND_SECTION.strip() in text:
        return text
    if text.count(marker) != 1:
        raise ValueError("brand/HEADRUSH.md: expected one insertion marker")
    return text.replace(marker, BRAND_SECTION + "\n\n" + marker, 1)


def update_flagship(text: str) -> str:
    lines = text.splitlines(keepends=True)
    old_prefix = "| **HeadRush Prime** — User Guide v4.1.0 §§4.14–4.14.1;"
    matches = [i for i, line in enumerate(lines) if line.startswith(old_prefix)]
    if len(matches) != 1:
        if not matches and FLAGSHIP_ROW in text:
            return text
        raise ValueError(f"FLAGSHIP_EFFECT_COMPARISON.md: expected one Prime row, found {len(matches)}")
    lines[matches[0]] = FLAGSHIP_ROW + "\n"
    return "".join(lines)


def update_matrix(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if line.startswith("| `phrase-looper` |")]
    if len(matches) != 1:
        raise ValueError(f"EFFECTS_MATRIX.md: expected one Phrase Looper row, found {len(matches)}")
    row = lines[matches[0]]
    for old, new in MATRIX_FRAGMENTS:
        row = replace_once(row, old, new, "EFFECTS_MATRIX.md Phrase Looper row")
    if MATRIX_ADDENDUM not in row:
        if not row.rstrip("\n").endswith("|"):
            raise ValueError("EFFECTS_MATRIX.md Phrase Looper row has no trailing table delimiter")
        row = row.rstrip("\n")[:-1] + MATRIX_ADDENDUM + " |\n"
    lines[matches[0]] = row
    return "".join(lines)


def update_web(text: str) -> str:
    text = replace_once(text, "Reverse and half-speed affect playback only.",
                        "Reverse and 2× Speed affect playback only; Half Time captures at half rate and plays at half speed.",
                        "web/index.html looper help")
    text = replace_once(text, "schedules active Half Time changes to its local 4/4 Beat tempo.",
                        "schedules active Half Time or 2× playback-speed changes to its local 4/4 Beat tempo.",
                        "web/index.html speed help")
    text = replace_once(text,
                        "schedules active Half Time or 2× playback-speed changes to its local 4/4 Beat tempo.",
                        "schedules active Half Time or 2× playback-speed changes to its local 4/4 Beat tempo. 2× Speed is playback-only; it records at normal rate and does not preserve pitch.",
                        "web/index.html playback-only help")
    return text


def update_append(relative: str, section: str, before: str | None = None) -> str:
    text = read(relative)
    if section.strip() in text:
        return text
    if before is not None:
        if text.count(before) != 1:
            raise ValueError(f"{relative}: expected one section insertion anchor")
        return text.replace(before, section + "\n" + before, 1)
    return text.rstrip() + "\n\n" + section.strip() + "\n"


def add_checkpoint(state: dict) -> dict:
    found = [item for item in state["completed_checkpoints"] if item.get("name") == NAME]
    if found:
        if len(found) != 1:
            raise ValueError("research-state.json has duplicate Prime 2× records")
        return state
    if state["current_checkpoint"].get("name") != "Fractal FM9-family All-Pass LFO — Stereo Filter ID 96":
        raise ValueError("research-state current checkpoint changed; reconcile it before applying")
    state["previous_checkpoint"] = copy.deepcopy(state["current_checkpoint"])
    state["previous_checkpoint_commit"] = state["latest_audit"].get("implementation_commit", state.get("previous_checkpoint_commit"))
    entry = copy.deepcopy(CHECKPOINT)
    entry["status"] = (
        "Validated in the local working tree; native, browser/WASM, Windows, benchmark, and documentation checks pass. "
        "The verified implementation commit will be recorded after publication."
    )
    state["completed_checkpoints"].append(entry)
    state["current_checkpoint"] = {
        "name": NAME, "date": DATE, "category": "Loop & performance",
        "picker_index": 60, "display_number": 61, "status": entry["status"]
    }
    state["latest_audit"] = copy.deepcopy(entry)
    state["continuation_cursor"]["next_device"] = "Remaining source-supported flagship effects queue"
    state["continuation_cursor"]["next_feature"] = (
        "After publishing and recording the verified Prime 2× playback-speed checkpoint, continue the next independently useful "
        "source-supported flagship control with categorized placement, safe defaults, prerecorded-guitar native/browser-WASM/Windows "
        "coverage, and CPU/memory/latency/allocation measurements. Preserve the 19-item research queue and exact model/firmware limits."
    )
    state["continuation_cursor"]["qualification"] = (
        "Prime 2× playback speed is project-authored; v4.1.0 manual evidence and v5.2/current-firmware uncertainty are explicit. "
        "The local implementation is validated; its commit identity is recorded only after upstream verification. Preserve separate "
        "expression-volume, footswitch-display, capability-audit, XR1, and 19-item general-research queues."
    )
    state["updated"] = DATE
    return state


def pending_updates() -> dict[Path, str]:
    documents = {
        "brand/HEADRUSH.md": update_brand(read("brand/HEADRUSH.md")),
        "FLAGSHIP_EFFECT_COMPARISON.md": update_flagship(read("FLAGSHIP_EFFECT_COMPARISON.md")),
        "EFFECTS_MATRIX.md": update_matrix(read("EFFECTS_MATRIX.md")),
        "web/index.html": update_web(read("web/index.html")),
        "LATENCY_AND_QUALITY.md": update_append(
            "LATENCY_AND_QUALITY.md", LATENCY_SECTION,
            "## Fender Tone Master Pro Spring Reverb Wet Tone — 2026-12-12"),
        "IMPLEMENTATION_CHECKLIST.md": update_append("IMPLEMENTATION_CHECKLIST.md", CHECKLIST_SECTION),
    }
    state_path = ROOT / "research-state.json"
    state = add_checkpoint(json.loads(state_path.read_text(encoding="utf-8")))
    documents[state_path.name] = json.dumps(state, indent=2, ensure_ascii=False) + "\n"
    return {(path if isinstance(path, Path) else ROOT / path): content for path, content in documents.items()}


def atomic_write(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                     dir=path.parent, prefix=f".{path.name}-",
                                     suffix=".tmp", delete=False) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def plan() -> None:
    changes = [(path, text) for path, text in pending_updates().items()
               if path.read_text(encoding="utf-8") != text]
    if not changes:
        print("Prime 2× speed docs and research state are already current.")
        return
    for path, text in changes:
        before = path.read_text(encoding="utf-8").splitlines()
        print(f"{path.relative_to(ROOT)}: {len(text.splitlines()) - len(before):+d} net lines")
    print("Planned operations:")
    print("- Add a source/firmware-qualified 2× section after the existing Prime Looper entry.")
    print("- Replace only the HeadRush Prime looper comparison row; update only the Phrase Looper matrix row and the two looper help sentences.")
    print("- Insert the measured latency record before the next existing section and append the implementation checklist section.")
    print("- Append one research checkpoint, move current/latest to that record, keep the existing All-Pass entry as previous, and preserve the 19 queued items.")
    print("Plan only; no files changed. Exact replacement text and guards are defined in this script.")


def apply() -> None:
    changes = [(path, text) for path, text in pending_updates().items()
               if path.read_text(encoding="utf-8") != text]
    for path, text in changes:
        atomic_write(path, text)
    print(f"Applied Prime 2× docs/research update to {len(changes)} files.")


def verify() -> None:
    checks = {
        "brand/HEADRUSH.md": ("### Prime Looper 2× Speed", "installed firmware remains unknown"),
        "FLAGSHIP_EFFECT_COMPARISON.md": ("playback-only 2× Speed modes", "current Downloads page checked 2026-12-14"),
        "EFFECTS_MATRIX.md": ("queues Half Time, Normal, or playback-only 2× Speed", "0.105000% p95"),
        "web/index.html": ("2× Speed is playback-only", "Half Time captures at half rate"),
        "LATENCY_AND_QUALITY.md": ("## Phrase Looper Prime-inspired 2× Speed", "14.219625%"),
        "IMPLEMENTATION_CHECKLIST.md": ("## HeadRush Prime Looper 2× Playback Speed", "0/30,000 misses"),
    }
    for relative, markers in checks.items():
        text = read(relative)
        for marker in markers:
            if marker not in text:
                raise ValueError(f"{relative}: missing verified text {marker!r}")
    state = json.loads(read("research-state.json"))
    if state["current_checkpoint"].get("name") != NAME or state["latest_audit"].get("name") != NAME:
        raise ValueError("research-state does not identify the Prime 2× checkpoint as current")
    if sum(item.get("name") == NAME for item in state["completed_checkpoints"]) != 1:
        raise ValueError("research-state must contain exactly one Prime 2× completed checkpoint")
    if len(state["next_research"]) != 19:
        raise ValueError("research-state must preserve all 19 queued research items")
    print("Prime 2× docs/checkpoint verified; all 19 queued items remain.")


def record_published(commit: str) -> None:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("record-published needs a full 40-character commit SHA")
    subprocess.run(["git", "cat-file", "-e", f"{commit}^{{commit}}"], cwd=ROOT, check=True)
    path = ROOT / "research-state.json"
    state = json.loads(path.read_text(encoding="utf-8"))
    if state["current_checkpoint"].get("name") != NAME:
        raise ValueError("the current checkpoint is not Prime 2× Speed")
    matches = [item for item in state["completed_checkpoints"] if item.get("name") == NAME]
    if len(matches) != 1:
        raise ValueError("expected one Prime 2× checkpoint before recording publication")
    published_status = (
        f"Implementation/docs commit {commit} is published and verified on origin/main. "
        "Focused native, browser/WASM local-guitar, Windows processor, MinGW, benchmark, documentation, research, and whitespace checks pass; manual and exact firmware/source qualifications remain recorded."
    )
    for target in (matches[0], state["latest_audit"]):
        target["implementation_commit"] = commit
        target["status"] = published_status
    state["current_checkpoint"]["status"] = published_status
    state["continuation_cursor"]["qualification"] = (
        f"Prime 2× implementation/docs commit {commit} is verified on origin/main. Continue the independent source-supported flagship queue; "
        "preserve exact model/firmware limits and the separate expression-volume, footswitch-display, capability-audit, XR1, and 19-item general-research queues."
    )
    atomic_write(path, json.dumps(state, indent=2, ensure_ascii=False) + "\n")
    print(f"Recorded verified Prime 2× implementation commit {commit}.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply", "verify", "record-published"))
    parser.add_argument("commit", nargs="?")
    args = parser.parse_args()
    if args.mode == "plan":
        plan()
    elif args.mode == "apply":
        apply()
    elif args.mode == "verify":
        verify()
    else:
        if args.commit is None:
            raise SystemExit("record-published requires an implementation commit SHA")
        record_published(args.commit)


if __name__ == "__main__":
    main()
