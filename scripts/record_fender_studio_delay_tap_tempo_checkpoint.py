#!/usr/bin/env python3
"""Plan, apply, and verify the Fender Studio Delay tap-tempo checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATE = "2026-12-13"
NAME = "Fender Tone Master Pro Studio Delay Tap Tempo — browser and Windows UI"
EXPECTED_CURRENT = "Line 6 Helix Stadium XL synth, reverb, and looper source recheck"
GUIDE = "https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=52"
GUIDE_H = "https://www.fmicassets.com/Damroot/Original/10146/OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf"
FIRMWARE = "https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates"

FENDER_SECTION = f'''### Studio Delay Tap Tempo UI (2026-12-13)

The exact-model [Tone Master Pro Model Guide v1.1.100 / Rev. A]({GUIDE}),
printed p. 50, lists `Tap Division` as a Studio Delay control and describes
selecting a subdivision of the current tempo. It publishes no tap interval,
BPM range, division list, default, estimator, transition, DSP, or latency.
Fender's current downloads link a newer [Guide-H PDF]({GUIDE_H}), but its
revision and Studio Delay table could not be read; do not infer its contents.

Fender's [firmware history]({FIRMWARE}), checked 2026-12-13, lists v1.8.45
(2026-06-03) as introducing the global `Seamless Tap Tempo Delay` preference;
the release note initially said Pro Control could not change it. Firmware
v1.8.58 (2026-07-15) added that preference to Pro Control. The page currently
lists v1.8.87 (2026-11-23), whose notes do not name another Studio Delay
change. This global preference does not identify eligible delay models or
explain their tap algorithms; installed Tone Master Pro firmware is unknown.

TabletFX adds a project-authored `Tap Tempo` button to the existing Studio Pan
Delay at Delay picker ID 123. It estimates a rolling median of up to four
intervals, accepts 200–3,000 ms (20–300 BPM), clears the estimate on an invalid
interval, and selects the existing tempo-sync mode. The Windows WASAPI live
host accepts T-key taps when `studio-pan-delay` is selected; the callback
consumes a bounded atomic tempo request and adds no mutex, allocation, delay
ring, effect state, or fixed latency. This is project behavior, not Fender's
`Seamless` transition or a claim that every Fender delay supports it. Browser,
Windows host, CPU, and memory checks are recorded in
`IMPLEMENTATION_CHECKLIST.md` and `LATENCY_AND_QUALITY.md`; listening and
physical-device checks remain manual.
'''

FLAGSHIP_OLD = (
    "Tap Division tempo sync is exposed in the browser UI and reuses the existing native sync path."
)
FLAGSHIP_NEW = (
    "Tap Division tempo sync remains available in the browser UI. A project-authored Tap Tempo button now estimates a rolling median of up to four intervals (200–3,000 ms / 20–300 BPM), clears its estimate after invalid spacing, and selects that existing sync path; Windows WASAPI accepts T-key taps when this delay is selected. Fender's separate global Seamless Tap Tempo Delay preference was introduced in v1.8.45 and added to Pro Control in v1.8.58; the current listed firmware is v1.8.87 (2026-11-23). These release notes do not specify Studio Delay tap eligibility or algorithm, and installed firmware is unknown. The project control adds no DSP work, delay storage, or fixed latency and does not claim Fender's seamless behavior."
)

LATENCY_SECTION = '''

## Fender Studio Pan Delay Tap Tempo UI and Windows host — 2026-12-13

This adds input controls to the existing Delay-category Studio Pan Delay at
picker ID 123; it does not add an effect or alter the delay algorithm. The
browser button uses a rolling median of up to four tap intervals, accepts
200–3,000 ms (20–300 BPM), resets its estimate after invalid spacing, and
enables the existing tempo-sync path. The Windows WASAPI host uses the same
fixed-storage tap estimator on the T key and sends BPM to the audio callback
through an atomic request. Tap calculation stays outside the audio callback.

`make -s web-test-studio-pan-delay` passed HeadlessChrome 151 Play/capture on
48,000 frames of local prerecorded stereo Guitar-TECHS DI. Five taps yielded
100 BPM; the captured output differed from the 120 BPM reference (RMS
0.0278815), and invalid spacing reset the estimate. The existing active
browser/WASM effect state is 768,400 B, including its 768,016 B stereo delay
ring; tap controls add no effect state. Native active state is 768,472 B.
Fixed audio-path latency remains zero and native processing allocates nothing.

`make -s test-windows-host` passed 7/7 selected CTest cases, including the new
Studio Pan Delay parser, processor, tap handoff, boundary, and fixture checks.
At 48 kHz stereo/128 frames (2.6667 ms callback budget), the WASAPI test
measured p95/p99/max at 0.1478/0.2441/5.3529% of budget with 0/10,000 missed
deadlines and zero callback allocations. The 48,000-frame guitar fixture
differed from dry at RMS 0.01373241 and matched the shared DSP with zero RMS
error. Effect-owned state was 768,472 B; fixed latency was zero. `make -s
windows-cross-build` linked the MinGW live host and test executable. This is
cross-build evidence, not physical Windows endpoint playback.

`make -s bench-studio-pan-delay` measured the shared native processor on an
AMD Ryzen 9 5950X Release build at 48 kHz stereo/128 frames (2.6667 ms
deadline), 2,000 warm-up, and 20,000 callbacks per profile. Across 19 active,
tempo-sync, filter, modulation, and bypass profiles, p95 callback use ranged
from 0.1313% to 0.2689%; all profiles had 0/20,000 missed deadlines. The
largest individual callback was 26.9988% of budget and still completed before
the deadline. These whole-processor desktop measurements do not isolate tap
UI cost, estimate a Tone Master Pro DSP meter, or predict Android/Windows
target-device load. Physical endpoint testing, human listening, Fender
comparison, current Guide-H parameter continuity, and installed firmware
remain unknown or manual. No Fender settings, DSP, or sound parity is claimed.
'''


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count == 0 and new in text:
        return text
    if count != 1:
        raise ValueError(f"expected one {label} marker, found {count}")
    return text.replace(old, new, 1)


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def checkpoint(head: str) -> dict[str, object]:
    return {
        "name": NAME,
        "date": DATE,
        "device": "Fender Tone Master Pro; installed device firmware is unknown.",
        "feature": (
            "Add project-authored Tap Tempo controls to the existing Studio Pan Delay "
            "at Delay picker ID 123 in browser/WASM and the Windows WASAPI live host; "
            "no new effect row or DSP algorithm."
        ),
        "category": "Delay",
        "picker_index": 123,
        "display_number": 124,
        "documented_controls": (
            "Tone Master Pro Model Guide v1.1.100 / Rev. A, printed p. 50, lists "
            "Studio Delay Tap Division and says it selects a subdivision of current "
            "tempo. It publishes no numeric tap limits, division choices/defaults, "
            "estimator, transition, DSP, or latency. The newer linked Guide-H PDF "
            "could not be read."
        ),
        "project_controls": (
            "Browser Tap Tempo uses up to four intervals, accepts 200–3,000 ms "
            "(20–300 BPM), resets after invalid spacing, and selects existing tempo "
            "sync. Windows WASAPI accepts T-key taps for the selected Studio Pan "
            "Delay and consumes the resulting BPM through an atomic request. These "
            "controls do not claim Fender's Seamless Tap Tempo behavior."
        ),
        "verification": {
            "sources": (
                "Exact-model Model Guide v1.1.100 / Rev. A, printed p. 50 (PDF p. 52), "
                "plus the official firmware history checked 2026-12-13. Fender lists "
                "v1.8.45 as introducing global Seamless Tap Tempo Delay, v1.8.58 as "
                "adding Pro Control access, and v1.8.87 (2026-11-23) as current. The "
                "newer linked Guide-H PDF remains unread; installed hardware firmware "
                "is unknown."
            ),
            "browser": (
                "make -s web-test-studio-pan-delay passed HeadlessChrome 151 Play/capture "
                "on 48,000 local prerecorded stereo Guitar-TECHS DI frames. Taps yielded "
                "100 BPM, changed captured output from the 120 BPM reference by RMS "
                "0.0278815, and invalid spacing reset the estimate. Active WASM effect "
                "state is 768,400 B (including the existing 768,016 B ring); no new "
                "effect state or fixed latency."
            ),
            "windows": (
                "make -s test-windows-host passed 7/7 selected CTest cases. The Studio "
                "Pan Delay test exercises parser/default/bounds, selected-effect routing, "
                "atomic tap-tempo handoff, 48,000-frame guitar processing, shared-DSP "
                "parity, and zero callback allocations."
            ),
            "windows_callback": (
                "At 48 kHz stereo/128 frames (2.6667 ms), p95/p99/max callback use was "
                "0.1478/0.2441/5.3529%; 0/10,000 deadline misses, 0 allocations, "
                "768,472 B effect-owned state, and zero fixed latency. The local guitar "
                "fixture had 0.01373241 RMS wet/dry difference and zero shared-DSP error."
            ),
            "windows_cross_build": (
                "make -s windows-cross-build linked the MinGW WASAPI live host and test "
                "executable. This does not verify physical Windows endpoint playback."
            ),
            "benchmark": (
            "The existing shared Studio Pan Delay DSP benchmark is recorded in "
            "LATENCY_AND_QUALITY.md; 19 profiles used 0.1313–0.2689% p95 callback "
            "budget with zero misses per 20,000 calls. This tap UI adds no per-sample "
            "DSP, delay ring, effect state, or fixed latency."
            ),
        },
        "remaining": [
            "Physical Windows endpoint and Android/Linux device playback, human listening, and sustained target-device timing remain manual.",
            "Fender's current Guide-H Studio Delay table, installed firmware, model eligibility, transition details, and DSP remain unknown.",
            "The project does not claim Fender settings, seamless behavior, DSP, or sound parity.",
        ],
        "official_sources": [
            {
                "title": "Tone Master Pro Model Guide v1.1.100 / Rev. A",
                "url": GUIDE,
                "revision": "Printed p. 50 (PDF p. 52); Studio Delay lists Tap Division. The linked newer Guide-H PDF was not readable.",
            },
            {
                "title": "Tone Master Pro firmware and Pro Control updates",
                "url": FIRMWARE,
                "revision": "Checked 2026-12-13: v1.8.45 introduced global Seamless Tap Tempo Delay; v1.8.58 added Pro Control access; current listed v1.8.87 is dated 2026-11-23. Installed firmware is unknown.",
            },
            {
                "title": "Current Tone Master Pro Model Guide download",
                "url": GUIDE_H,
                "revision": "Guide-H PDF is linked from Fender downloads; revision and Studio Delay table remain unread.",
            },
        ],
        "official_source": {"urls": [GUIDE, GUIDE_H, FIRMWARE]},
        "qualification": (
            "The project button and Windows T-key behavior are original UI controls "
            "for the existing Delay ID 123. They reuse the existing tempo-sync DSP; "
            "Fender's global preference does not establish this model's eligibility "
            "or algorithm. No effect row, audio storage, processing allocation, fixed "
            "latency, or vendor-parity claim is added."
        ),
        "status": (
            f"Implementation commit {head} is on the verified primary branch; browser/WASM, "
            "Windows processor/parser, MinGW, and callback checks pass. The synchronized "
            "documentation and research record preserve source and manual-test limits."
        ),
    }


def docs_changes(head: str) -> dict[Path, str]:
    brand_path = ROOT / "brand/FENDER.md"
    brand = brand_path.read_text(encoding="utf-8")
    brand_marker = "### Step Tremolo project coverage and Windows host (2026-12-11)"
    if FENDER_SECTION.strip() not in brand:
        if brand.count(brand_marker) != 1:
            raise ValueError("could not locate the Fender brand insertion marker")
        brand = brand.replace(brand_marker, FENDER_SECTION + "\n" + brand_marker, 1)

    flagship_path = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
    flagship = replace_once(
        (ROOT / "FLAGSHIP_EFFECT_COMPARISON.md").read_text(encoding="utf-8"),
        FLAGSHIP_OLD, FLAGSHIP_NEW, "Studio Pan Delay tap-tempo comparison marker"
    )

    matrix_path = ROOT / "EFFECTS_MATRIX.md"
    matrix_lines = matrix_path.read_text(encoding="utf-8").splitlines()
    rows = [i for i, line in enumerate(matrix_lines) if line.startswith("| `studio-pan-delay` |")]
    if len(rows) != 1:
        raise ValueError(f"expected one Studio Pan Delay matrix row, found {len(rows)}")
    row = matrix_lines[rows[0]]
    replacement = "Project Tap Tempo uses a rolling median of up to four intervals (200–3,000 ms / 20–300 BPM), resets on invalid spacing, and enables existing sync; Windows WASAPI accepts T-key taps. This adds no DSP, ring storage, effect state, or fixed latency."
    if replacement not in row:
        marker = "A newer official Guide-H PDF is listed but its revision and Studio Delay details could not be read."
        if row.count(marker) != 1:
            raise ValueError("could not locate the Studio Pan Delay matrix source qualification")
        row = row.replace(marker, replacement + " A newer official Guide-H PDF is listed but its revision and Studio Delay details could not be read.", 1)
    verification = (
        "`make -s web-test-studio-pan-delay` passes HeadlessChrome 151 Play/capture on 48,000 local stereo Guitar-TECHS DI frames: tapped 100 BPM, audio-difference RMS 0.0278815 versus 120 BPM, invalid interval reset. `make -s test-windows-host` passes 7/7 CTests; the Studio Delay route reports 0/10,000 deadline misses, 0 allocations, p95/p99/max 0.1478/0.2441/5.3529% of 2.6667 ms, 768,472 B effect state, zero fixed latency, and exact shared-DSP fixture parity. `make -s windows-cross-build` links the WASAPI live host and test executable. Desktop timings are not target-device guarantees."
    )
    if verification not in row:
        marker = "Latest isolated Ryzen 9 5950X modulation/bypass callback percentiles are in `LATENCY_AND_QUALITY.md`; all 7 profiles missed 0/20,000 2.6667 ms deadlines. These desktop measurements do not predict target-device timing."
        if marker not in row:
            raise ValueError("could not locate the Studio Pan Delay matrix verification marker")
        row = row.replace(marker, verification, 1)
    matrix_lines[rows[0]] = row
    matrix = "\n".join(matrix_lines) + "\n"

    checklist_path = ROOT / "IMPLEMENTATION_CHECKLIST.md"
    checklist = checklist_path.read_text(encoding="utf-8")
    checklist_marker = "- [x] **Fender Tone Master Pro — Studio Delay Tap Division tempo-sync UI/WASM (picker ID 123).**"
    if "Studio Delay Tap Tempo browser and Windows WASAPI" not in checklist:
        index = checklist.find(checklist_marker)
        if index < 0:
            raise ValueError("could not locate the existing Studio Delay tempo-sync checklist item")
        end = checklist.find("\n", index)
        addition = (
            "\n- [x] **Studio Delay Tap Tempo browser and Windows WASAPI (existing Delay ID 123).** "
            "HeadlessChrome 151 with local Guitar-TECHS DI verifies rolling-median taps, 100 BPM capture change (RMS 0.0278815), invalid-spacing reset, and existing picker/category membership. Windows tests cover T-key tempo handoff, 20/300 BPM bounds, selected-effect parser, 48,000-frame guitar output, exact shared-DSP parity, and zero callback allocations; 7/7 selected CTests pass. MinGW links the live host/test. Effect state remains 768,472 B native / 768,400 B active WASM, with no new effect state, ring, fixed latency, or process allocation. The current Linux processor benchmark and Windows callback figures are recorded in `LATENCY_AND_QUALITY.md`. Fender's Guide-H table and installed firmware, physical Windows playback, listening, and target-device timing remain unresolved; no Fender parity is claimed."
        )
        checklist = checklist[:end] + addition + checklist[end:]

    latency_path = ROOT / "LATENCY_AND_QUALITY.md"
    latency = latency_path.read_text(encoding="utf-8")
    marker = "## Fender Studio Pan Delay Tap Tempo UI and Windows host — 2026-12-13"
    if marker in latency:
        start = latency.index(marker)
        next_heading = latency.find("\n## ", start + len(marker))
        section_start = latency.rfind("\n\n", 0, start)
        end = next_heading if next_heading >= 0 else len(latency)
        suffix = latency[end:] if next_heading >= 0 else ""
        latency = latency[:section_start] + LATENCY_SECTION + suffix
    else:
        latency += LATENCY_SECTION

    state_path = ROOT / "research-state.json"
    state_text = state_path.read_text(encoding="utf-8")
    state = json.loads(state_text)
    current = state.get("current_checkpoint")
    if isinstance(current, dict) and current.get("name") == NAME:
        state_result = state_text
    else:
        if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
            raise ValueError("research cursor changed; inspect before applying this checkpoint")
        for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"):
            if not isinstance(state.get(key), list):
                raise ValueError(f"research-state {key} must remain a list")
        if len(state["next_research"]) != 19:
            raise ValueError("independent research queue changed; inspect before applying")
        result = copy.deepcopy(state)
        checkpoint_record = checkpoint(head)
        result["completed_checkpoints"].insert(0, copy.deepcopy(checkpoint_record))
        result["active_goal_checkpoints"].insert(0, {
            key: checkpoint_record[key]
            for key in ("name", "date", "device", "feature", "category", "picker_index", "display_number", "status")
        })
        result["updated"] = DATE
        result["previous_checkpoint_commit"] = head
        result["previous_checkpoint"] = copy.deepcopy(current)
        result["current_checkpoint"] = {
            key: checkpoint_record[key]
            for key in ("name", "date", "category", "picker_index", "display_number", "status")
        }
        result["latest_audit"] = copy.deepcopy(checkpoint_record)
        cursor = result.get("continuation_cursor")
        if isinstance(cursor, dict):
            cursor["next_feature"] = (
                "Review HeadRush Prime per-stage Block Mix as project-authored behavior; "
                "verify exact source language and quantify buffer/copy costs before implementation. "
                "Keep the Stadium 3 OSC Synth blocked on exact controls and preserve XR1, Fractal, "
                "expression-volume, footswitch-display, capability-audit, and general-research queues."
            )
            cursor["qualification"] = (
                "Fender Studio Delay Tap Tempo UI/WASM and Windows WASAPI coverage is published; "
                "vendor transition parity, current Guide-H table, installed firmware, and physical "
                "device checks remain open. Continue with the next source-supported independent "
                "control, preserving all separate audit cursors and queued research."
            )
        state_result = json.dumps(result, ensure_ascii=False, indent=2) + "\n"

    return {
        brand_path: brand,
        flagship_path: flagship,
        matrix_path: matrix,
        checklist_path: checklist,
        latency_path: latency,
        state_path: state_result,
    }


def atomic_write(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply", "verify"))
    mode = parser.parse_args().mode
    head = git_text("rev-parse", "HEAD")
    changes = docs_changes(head)
    if mode == "verify":
        for path, expected in changes.items():
            if path.read_text(encoding="utf-8") != expected:
                raise SystemExit(f"checkpoint verification failed: {path.relative_to(ROOT)} differs")
        print(f"Verified {len(changes)} Fender Studio Delay Tap Tempo checkpoint files.")
        return 0
    if mode == "plan":
        print(f"Plan only: update {len(changes)} canonical, comparison, checklist, latency, and research files.")
        for path in changes:
            print(path.relative_to(ROOT))
        print(f"Implementation base: {head}; no files changed.")
        return 0
    if git_text("branch", "--show-current") != "main":
        raise SystemExit("checkpoint apply requires the verified primary branch main")
    if head != git_text("rev-parse", "origin/main"):
        raise SystemExit("checkpoint apply requires HEAD to equal freshly fetched origin/main")
    for path in changes:
        relative = path.relative_to(ROOT).as_posix()
        if path.name == "research-state.json" and path.read_text(encoding="utf-8") == changes[path]:
            continue
        status = git_text("status", "--porcelain", "--", relative)
        if status and path.read_text(encoding="utf-8") != changes[path]:
            raise SystemExit(f"refusing to overwrite existing edits in {relative}")
    for path, content in changes.items():
        if path.read_text(encoding="utf-8") != content:
            atomic_write(path, content)
    print(f"Applied Fender Studio Delay Tap Tempo documentation and research checkpoint ({head}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
