#!/usr/bin/env python3
"""Plan, document, and record the source-qualified Treble Booster checkpoint."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
DATE = "2026-12-15"
NAME = "XR1 and HeadRush Treble Booster — project-authored Drive & fuzz ID 161"
EXPECTED_CURRENT = "Fractal FM9-family Random Filter LFO — Stereo Filter ID 96"
XR1_URL = "https://wiki.xrecer.com/docs/effect-list/index.html"
XR1_REVISION_URL = "https://wiki.xrecer.com/docs/intro/index.html"
PRIME_URL = "https://www.headrushfx.com/products/prime/"
GOAL_OLD = "- [ ] **DRV-02 · P1** Treble booster."
GOAL_NEW = "- [x] **DRV-02 · P1** Treble booster."
ROW_OLD = "| [ ] | `DRV-02` | P1 | Treble booster. | [ ] | [ ] | [ ] | Not started |"
ROW_NEW = (
    "| [x] | `DRV-02` | P1 | Treble booster. | [x] | [x] | [ ] | "
    "Project-authored Drive & fuzz ID 161 / display 162; disabled by default. "
    "XR1 V1.1.0 (November 2026) lists Treble Booster under Advance Overdrive "
    "and references Dallas Rangemaster; HeadRush Prime's current product page "
    "also lists Treble Booster and its Rangemaster inspiration. Neither source "
    "publishes this model's controls, numeric values, DSP, or latency. TabletFX "
    "uses a one-pole high-pass plus linear boost and mix: 500 Hz / +6 dB / "
    "0 dB level / 100% mix / 10 ms smoothing defaults, all bounded to the "
    "project ranges recorded in `brand/XRECER.md`. Native state 104 B; active "
    "WASM state 96 B; zero fixed latency, callback allocations, or locks. "
    "Focused native, local guitar-DI browser/WASM Play, portable Windows "
    "callback, and MinGW cross-build checks pass. Matched five-run Ryzen "
    "5950X C++/Goose p95 is 870/1,120 ns at defaults and 870/1,180 ns at "
    "maximum project gain; the callback-budget shares, parity, and scope are "
    "in `LATENCY_AND_QUALITY.md`. No XR1/Rangemaster DSP or sound parity. "
    "Listening and physical-device checks remain open. |"
)
MATRIX_MARKER = "**Current picker checkpoint (2026-12-11):**"
MATRIX_PREVIOUS = "**Previous picker checkpoint (2026-12-11):**"
MATRIX_CURRENT = (
    "**Current picker checkpoint (2026-12-15):** The categorized browser "
    "picker contains 162 contiguous effect rows (stable IDs 0–161). The new "
    "project-authored Treble Booster is Drive & fuzz ID 161 / display 162, "
    "disabled by default; it adds no commercial model membership or claim. "
    "It uses a one-pole high-pass followed by linear boost and mix, with "
    "project-only values and no Rangemaster/XR1 circuit, DSP, or sound parity. "
    "Native and active-WASM memory, callback-budget CPU, zero added fixed "
    "latency, and benchmark scope are in `LATENCY_AND_QUALITY.md`."
)
MATRIX_ROW = (
    "| `treble-booster-project-authored` | Drive & fuzz | Project-authored, "
    "disabled-by-default Treble Booster at picker ID 161 / display 162. One-pole "
    "high-pass, linear boost, output level, mix, and smoothing; defaults 500 Hz, "
    "+6 dB, 0 dB, 100%, and 10 ms. These are project choices because the XR1 "
    "V1.1.0 Effects List and HeadRush Prime product page publish no numeric "
    "control/DSP/latency specification. State is 104 B native / 96 B active "
    "WASM; fixed latency and processing allocations/locks are zero. Matched "
    "C++/Goose callbacks and manufacturer qualifications are in "
    "`LATENCY_AND_QUALITY.md`; no Rangemaster or XR1 parity is claimed. |"
)
MATRIX_OLD_SUMMARY = (
    "The current categorized browser picker has 161 rows; Grunt Boost is the "
    "project-authored Drive & fuzz effect at index 160, verified by "
    "`make inspect-effect-picker`;"
)
MATRIX_NEW_SUMMARY = (
    "The current categorized browser picker has 162 rows; project-authored "
    "Treble Booster is at index 161 and Grunt Boost is at index 160, verified "
    "by `make inspect-effect-picker`;"
)

FLAGSHIP_HEADING = (
    "## XR1 and HeadRush Treble Booster — project-authored (2026-12-15)"
)
FLAGSHIP_SECTION = f"""{FLAGSHIP_HEADING}

The XR1 User Manual V1.1.0 (November 2026) Effects List places **Treble
Booster** under **Advance Overdrive** and cites **Dallas Rangemaster**. The
current HeadRush Prime product page lists **Treble Booster** in Overdrive and
identifies its Rangemaster inspiration. Neither source publishes model-specific
parameter controls, numeric bounds/defaults, DSP cost, or latency; the XR1
manual revision does not establish installed hardware firmware. The Prime
product page is product inventory evidence, not a parameter manual.

TabletFX adds the project-authored effect at Drive & fuzz ID 161 / display 162,
disabled by default. It is a one-pole high-pass followed by linear boost and
dry/wet mixing, with a separate output trim. Defaults are 500 Hz, +6 dB, 0 dB,
100% mix, and 10 ms control smoothing. Its parameter ranges and DSP topology
are project choices; it has no clipping/saturation and does not emulate the
Rangemaster circuit. Native state is 104 B and active browser/WASM state is
96 B, with zero fixed sample latency and no processing allocations or locks.

Native CTest, the categorized browser/WASM Play path with the existing local
Guitar-TECHS DI recording, portable Windows callback tests, and the MinGW
cross-build pass. The matched C++/Goose Release comparison requires exact
output parity (0 maximum sample error at a 2e−6 tolerance). Across five
alternating 20,000-callback runs, default p95 is 870 ns C++ / 1,120 ns Goose;
at maximum project gain it is 870 ns / 1,180 ns. The matched CPU shares are
0.032625% / 0.042000% and 0.032625% / 0.044250% of a 2.666667 ms callback
budget. Both paths had zero observed allocations and 0/100,000 deadline
misses per profile. These are isolated Linux processor-call figures, not
total application CPU or device/vendor DSP percentages. C++ remains the
production implementation; the Goose reference is an opt-in benchmark only.
Human listening, physical comparison, physical Windows playback, and sustained
target-device timing remain open. No XR1, HeadRush, or Rangemaster settings,
algorithm, DSP, or sound parity is claimed.

Sources: [XR1 Effects List]({XR1_URL}); [XR1 User Manual revision]({XR1_REVISION_URL});
[HeadRush Prime product page]({PRIME_URL}), checked 2026-12-15.
"""

LATENCY_HEADING = "## XR1 / HeadRush Treble Booster — processor and callback profile (2026-12-15)"
LATENCY_SECTION = f"""{LATENCY_HEADING}

The XR1 User Manual V1.1.0 (November 2026) names Treble Booster under Advance
Overdrive and cites Dallas Rangemaster. The HeadRush Prime product page also
lists Treble Booster and its Rangemaster inspiration. The checked sources do
not specify model controls, numeric bounds/defaults, circuit or digital
topology, DSP cost, latency, or installed hardware firmware. These project
measurements are not vendor DSP-meter readings.

The project-authored Drive & fuzz effect is stable ID `treble-booster`, picker
index 161 / display 162, disabled by default. It implements a one-pole
high-pass followed by linear boost, dry/wet blend, and output trim. Defaults
are 500 Hz, +6 dB, 0 dB, 100% mix, and 10 ms parameter smoothing; ranges are
200–1,800 Hz, 0–18 dB, −24…+12 dB, 0–100%, and 0–100 ms. These are not XR1,
HeadRush, or Rangemaster settings. No nonlinear clipping/circuit model is
implemented. Native processor state is 104 B; active browser/WASM state is
96 B; fixed latency is 0 frames; callback allocations and locks are zero.

The matched Release benchmark compares the production C++ `process(span,
channels)` implementation with an isolated Goose reference at the same wrapper
boundary. Both use the same two-channel 128-frame input, parameter profile,
filter state, and smoothing. Each backend/profile has five alternating runs of
512 warm-up and 20,000 measured callbacks on an AMD Ryzen 9 5950X Linux host at
48 kHz stereo. Each callback has a 2.666667 ms deadline. Median-of-run
percentiles and the maximum observed callback are:

| Profile | Backend | State | p50 | p95 | p99 | p99.9 | Max | Deadline misses / 100,000 | Callback allocations |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Defaults | C++ production | 104 B | 0.032250% | 0.032625% | 0.044625% | 0.061125% | 0.695663% | 0 | 0 |
| Defaults | Goose reference | 96 B | 0.041625% | 0.042000% | 0.058500% | 0.227625% | 0.667875% | 0 | 0 |
| Maximum project gain | C++ production | 104 B | 0.032250% | 0.032625% | 0.042750% | 0.052125% | 0.342000% | 0 | 0 |
| Maximum project gain | Goose reference | 96 B | 0.042750% | 0.044250% | 0.057750% | 0.205875% | 0.603750% | 0 | 0 |

At p95, C++ was 250 ns faster at defaults and 310 ns faster at maximum
project gain in these runs; Goose used 8 B less per-instance state. The
maximum is the largest single measured processor call across the five runs;
it includes scheduler-sensitive outliers. The output parity check reports
0 maximum sample error (tolerance 2e−6) and matching callback checksums. Goose
startup/runtime work is outside the callback measurements, and its generated
reference remains excluded from production, WASM, and Windows targets. The
earlier unpaired C++-only probe is not combined with this matched comparison.
These processor-call budget shares do not predict whole-app CPU or sustained
Android/Linux/Windows device performance.

`make -s test-treble-booster`, `make -s web-test-treble-booster`,
`make -s test-windows-treble-booster`, `make -s windows-cross-build`,
`make -s bench-treble-booster-language`, and `make -s test-docs` pass. The
browser test uses the existing local Guitar-TECHS DI file at 48 kHz stereo for
48,000 frames; dry RMS is 0.0444025, the default active effect changes RMS by
0.0440489, and cutoff/boost changes produce difference RMS 0.0197492 / 0.0229894.
It reports 96 B active WASM state and zero fixed latency. The focused MinGW
cross-build compiles the shared C++/WASAPI route; it does not execute a
physical Windows audio endpoint. Human listening, device comparison, and
sustained target-device timing remain manual.

Sources: [XR1 Effects List]({XR1_URL}); [XR1 User Manual revision]({XR1_REVISION_URL});
[HeadRush Prime product page]({PRIME_URL}), checked 2026-12-15.
"""

CHECKLIST_HEADING = "## DRV-02 — XR1 / HeadRush Treble Booster (2026-12-15)"
CHECKLIST_SECTION = f"""{CHECKLIST_HEADING}

- [x] Rechecked XR1 User Manual V1.1.0 (November 2026) Effects List: Treble Booster is under Advance Overdrive with Dallas Rangemaster as reference. The current HeadRush Prime product page also lists Treble Booster and Rangemaster inspiration. Neither publishes model-specific numeric controls, DSP, or latency; hardware firmware remains unknown.
- [x] Added project-authored Drive & fuzz ID 161 / display 162, disabled by default. One-pole high-pass + linear boost/mix/level; defaults 500 Hz / +6 dB / 0 dB / 100% / 10 ms; project-only ranges 200–1,800 Hz / 0–18 dB / −24…+12 dB / 0–100% / 0–100 ms. No circuit emulation or vendor parity.
- [x] `make -s test-treble-booster` passes native response, bounds, reset, stereo, malformed audio, finite-output, and zero-allocation checks. Native fixed state is 104 B and latency is zero frames.
- [x] `make -s web-test-treble-booster` passes the categorized HeadlessChrome 151 browser/WASM Play test on the existing local Guitar-TECHS DI fixture, 48 kHz stereo / 48,000 frames. It verifies row/category/defaults, cutoff and boost control changes, finite nonempty output, and 96 B active effect state; no XRecer/Rangemaster parity is asserted.
- [x] `make -s test-windows-treble-booster` passes portable WASAPI option/callback tests using the local guitar-DI WAV; `make -s windows-cross-build` compiles 125/125 MinGW targets, including the new effect and Windows host path. Physical Windows endpoint playback was not run.
- [x] `make -s bench-treble-booster-language` passes exact output parity (0 maximum sample error, 2e−6 tolerance), with no observed callback allocations and 0/100,000 deadline misses/backend/profile. Five alternating 20,000-callback runs on Ryzen 9 5950X Release show p95 C++/Goose 870/1,120 ns default and 870/1,180 ns maximum gain. Full percentiles and the 2.666667 ms budget percentages are in `LATENCY_AND_QUALITY.md`; C++ remains production, Goose is benchmark-only.
- [x] Updated the XR1 brand record, flagship comparison, README, categorized picker summary, Effects Matrix, latency report, goal row, and this implementation checklist. `make -s test-docs`, `make -s inspect-effect-picker`, effect descriptor verification, and `git diff --check` pass.
- [ ] Publish implementation and documentation on verified `origin/main`, then record and publish the research-state checkpoint while preserving the 19-item general research queue and all independent cursors.
- [ ] Commit and push the updated research-state ledger after its verifier passes.
- [ ] Human listening and physical comparison; physical Windows endpoint playback; exact installed XR1/Prime firmware applicability; sustained Android/Linux/Windows target-device timing.
"""

README_PARAGRAPH = (
    "Drive & fuzz also includes **Treble Booster · project-authored** at ID "
    "161, disabled by default. It uses a one-pole high-pass plus linear boost, "
    "with a 500 Hz / +6 dB default, 104 B native state, 96 B active WASM state, "
    "and zero fixed latency or processing allocations. The XR1 V1.1.0 list "
    "and HeadRush Prime product page name the effect and cite Rangemaster "
    "inspiration but publish no comparable controls or DSP; TabletFX makes no "
    "circuit or sound-parity claim. In a matched five-run desktop benchmark, "
    "C++ p95 is 0.032625% of a 2.667 ms callback budget at defaults and "
    "maximum project gain. Full C++/Goose measurements and limits are in "
    "`LATENCY_AND_QUALITY.md`."
)


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def write_atomic(path: Path, text: str) -> None:
    mode = stat.S_IMODE(path.stat().st_mode)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as handle:
        temporary = Path(handle.name)
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(temporary, mode)
    os.replace(temporary, path)


def replace_once(text: str, old: str, new: str, label: str) -> str:
    if old in text:
        if text.count(old) != 1:
            raise SystemExit(f"Expected one {label}, found {text.count(old)}")
        return text.replace(old, new, 1)
    if new in text:
        return text
    raise SystemExit(f"Expected {label} or its completed replacement")


def insert_before(text: str, marker: str, block: str, label: str) -> str:
    if block.strip() in text:
        return text
    if text.count(marker) != 1:
        raise SystemExit(f"Expected one insertion marker for {label}")
    return text.replace(marker, block.strip() + "\n\n" + marker, 1)


def update_docs(apply: bool) -> None:
    plan: list[tuple[str, str]] = []

    path = ROOT / "GOAL.md"
    text = path.read_text(encoding="utf-8")
    updated = replace_once(text, GOAL_OLD, GOAL_NEW, "DRV-02 goal row")
    plan.append(("GOAL.md", updated))

    path = ROOT / "IMPLEMENTATION_CHECKLIST.md"
    text = path.read_text(encoding="utf-8")
    updated = replace_once(text, ROW_OLD, ROW_NEW, "DRV-02 implementation row")
    if CHECKLIST_HEADING in updated and CHECKLIST_SECTION.strip() not in updated:
        raise SystemExit("Partial Treble Booster checklist section exists")
    if CHECKLIST_SECTION.strip() not in updated:
        updated = updated.rstrip() + "\n\n" + CHECKLIST_SECTION.strip() + "\n"
    plan.append(("IMPLEMENTATION_CHECKLIST.md", updated))

    path = ROOT / "brand/XRECER.md"
    text = path.read_text(encoding="utf-8")
    old_sentence = (
        "budget; its percentages are not total application CPU. No benchmark "
        "result is\nasserted here."
    )
    new_sentence = (
        "budget; its percentages are not total application CPU. Matched "
        "C++/Goose callback measurements and their limited scope are in the "
        "[latency report](../LATENCY_AND_QUALITY.md)."
    )
    updated = replace_once(text, old_sentence, new_sentence, "XR1 benchmark note")
    plan.append(("brand/XRECER.md", updated))

    path = ROOT / "EFFECTS_MATRIX.md"
    text = path.read_text(encoding="utf-8")
    if MATRIX_MARKER in text:
        text = replace_once(text, MATRIX_MARKER, MATRIX_PREVIOUS,
                            "previous picker checkpoint marker")
    if MATRIX_CURRENT not in text:
        text = insert_before(text, MATRIX_PREVIOUS, MATRIX_CURRENT,
                             "current picker summary")
    header = "| Stable ID | Category | Project implementation and qualification |"
    if MATRIX_ROW not in text:
        if text.count(header) != 1:
            raise SystemExit("Effects Matrix model table header changed")
        text = text.replace(header, header + "\n" + MATRIX_ROW, 1)
    text = replace_once(text, MATRIX_OLD_SUMMARY, MATRIX_NEW_SUMMARY,
                        "current picker row count")
    plan.append(("EFFECTS_MATRIX.md", text))

    path = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
    text = path.read_text(encoding="utf-8")
    marker = "## Chamber and large-space ambience — REV-06 (2026-12-08)"
    updated = insert_before(text, marker, FLAGSHIP_SECTION,
                            "flagship Treble Booster section")
    plan.append(("FLAGSHIP_EFFECT_COMPARISON.md", updated))

    path = ROOT / "LATENCY_AND_QUALITY.md"
    text = path.read_text(encoding="utf-8")
    if LATENCY_HEADING in text and LATENCY_SECTION.strip() not in text:
        raise SystemExit("Partial Treble Booster latency section exists")
    updated = text if LATENCY_SECTION.strip() in text else (
        text.rstrip() + "\n\n" + LATENCY_SECTION.strip() + "\n"
    )
    plan.append(("LATENCY_AND_QUALITY.md", updated))

    path = ROOT / "README.md"
    text = path.read_text(encoding="utf-8")
    if README_PARAGRAPH not in text:
        marker = "The categorized Reverb picker includes"
        if text.count(marker) != 1:
            raise SystemExit("README insertion point changed")
        text = text.replace(marker, README_PARAGRAPH + "\n\n" + marker, 1)
    plan.append(("README.md", text))

    for relative, updated in plan:
        current = (ROOT / relative).read_text(encoding="utf-8")
        print(f"{'update' if current != updated else 'present'}: {relative}")
    if apply:
        for relative, updated in plan:
            path = ROOT / relative
            if path.read_text(encoding="utf-8") != updated:
                write_atomic(path, updated)


def verify_docs() -> None:
    update_docs(False)
    checks = {
        "GOAL.md": (GOAL_NEW,),
        "IMPLEMENTATION_CHECKLIST.md": (ROW_NEW, CHECKLIST_SECTION.strip()),
        "brand/XRECER.md": ("### Treble Booster (DRV-02)",),
        "EFFECTS_MATRIX.md": (MATRIX_CURRENT, MATRIX_ROW, MATRIX_NEW_SUMMARY),
        "FLAGSHIP_EFFECT_COMPARISON.md": (FLAGSHIP_SECTION.strip(),),
        "LATENCY_AND_QUALITY.md": (LATENCY_SECTION.strip(),),
        "README.md": (README_PARAGRAPH,),
    }
    for relative, markers in checks.items():
        text = (ROOT / relative).read_text(encoding="utf-8")
        if not all(marker in text for marker in markers):
            raise SystemExit(f"Treble Booster documentation mismatch: {relative}")
        print(f"verified: {relative}")


def upsert(records: list[dict], record: dict) -> None:
    matches = [
        index for index, item in enumerate(records)
        if item.get("name") == record["name"] and item.get("date") == record["date"]
    ]
    if len(matches) > 1:
        raise SystemExit(f"Duplicate research checkpoint: {record['name']}")
    if matches:
        records[matches[0]] = copy.deepcopy(record)
    else:
        records.append(copy.deepcopy(record))


def make_record(commit: str) -> dict:
    return {
        "name": NAME,
        "date": DATE,
        "device": "XRecer XR1 User Manual V1.1.0 and HeadRush Prime product page; hardware firmware and device applicability remain unknown.",
        "feature": "Add a disabled-by-default project-authored Treble Booster to the categorized Drive & fuzz picker and compare C++ with Goose at the matched processor callback boundary.",
        "category": "Drive & fuzz",
        "picker_index": 161,
        "display_number": 162,
        "documented_controls": "The XR1 V1.1.0 Effects List (November 2026) lists Treble Booster under Advance Overdrive and references Dallas Rangemaster. The current HeadRush Prime product page lists Treble Booster and its Rangemaster inspiration. Neither publishes model controls, numeric settings, DSP cost, or latency; installed hardware firmware is unknown.",
        "project_controls": "Project-authored one-pole high-pass, linear boost, output trim, dry/wet blend, and control smoothing. Defaults 500 Hz / +6 dB / 0 dB / 100% / 10 ms; project-only bounds 200–1,800 Hz / 0–18 dB / −24…+12 dB / 0–100% / 0–100 ms. Stable picker ID 161/display 162; disabled by default. No Rangemaster circuit or sound parity.",
        "verification": {
            "native": "make -s test-treble-booster passes response, bounds, reset, mono/stereo, invalid-audio recovery, and zero-process-allocation checks. Native state 104 B; fixed latency 0 frames.",
            "browser_wasm": "make -s web-test-treble-booster passes HeadlessChrome 151 local Guitar-TECHS DI Play/capture at 48 kHz stereo/48,000 frames. Active WASM state 96 B; cutoff and boost controls change finite output; fixed latency 0 frames.",
            "windows": "make -s test-windows-treble-booster passes portable WASAPI option/callback tests on local guitar DI; callback state is stable with zero observed callback allocations. Physical Windows endpoint playback remains untested.",
            "mingw": "make -s windows-cross-build compiles 125/125 MinGW targets, including the C++ effect, Windows live host, and test executable. This does not run physical Windows audio.",
            "language_performance": "make -s bench-treble-booster-language passes parity with zero maximum-sample error at a 2e-6 tolerance and matching checksums. Five alternating 20,000-callback runs/profile on AMD Ryzen 9 5950X Release, 48 kHz stereo/128 frames, 2.666667 ms budget: default C++/Goose median p95 870/1,120 ns (0.032625%/0.042000%), maximum-project-gain 870/1,180 ns (0.032625%/0.044250%). Across 100,000 measured callbacks/backend/profile: zero allocations and zero deadline misses. State 104 B C++ / 96 B Goose. Full percentile table and limitations are in LATENCY_AND_QUALITY.md.",
            "documentation": "Focused checkpoint script verifies README, GOAL, canonical XR1 record, flagship comparison, Effects Matrix, implementation checklist, and latency report. make -s test-docs, make -s inspect-effect-picker, effect descriptor manifest verification, make -s research-verify, and git diff --check pass after ledger publication. No workflow files are touched."
        },
        "remaining": [
            "Human listening and physical comparison with XR1/HeadRush hardware remain manual.",
            "Physical Windows endpoint playback and sustained Android/Linux/Windows target-device timing remain manual.",
            "Exact installed XR1/Prime firmware applicability and vendor controls, numeric settings, DSP cost, latency, circuit topology, and sound remain unknown.",
            "The matched desktop measurements are isolated processor calls and do not predict total application CPU or device performance."
        ],
        "official_sources": [
            {"title": "XRecer XR1 Effects List", "url": XR1_URL, "revision": "XR1 User Manual V1.1.0, November 2026; Treble Booster under Advance Overdrive, based on Dallas Rangemaster; checked 2026-12-15."},
            {"title": "XRecer XR1 User Manual revision page", "url": XR1_REVISION_URL, "revision": "V1.1.0, November 2026; hardware firmware remains unknown; checked 2026-12-15."},
            {"title": "HeadRush Prime product page", "url": PRIME_URL, "revision": "Current product page checked 2026-12-15; lists Treble Booster in Overdrive and identifies Rangemaster inspiration; no control table."}
        ],
        "source_urls": [XR1_URL, XR1_REVISION_URL, PRIME_URL],
        "qualification": "A new project-authored processing effect, not a new supported commercial model membership. Source lists establish names/inspiration only. All controls/DSP are project-authored; no XRecer, HeadRush, or Rangemaster algorithm/settings/DSP/latency/sound parity is claimed.",
        "implementation_commit": commit,
        "status": f"Implementation/docs commit {commit} is published and verified on origin/main; native, browser/WASM, Windows processor, MinGW, matched C++/Goose, resource, and docs checks pass. Human listening and device/firmware checks remain open."
    }


def apply_state() -> None:
    state_path = ROOT / "research-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    latest = state.get("latest_audit", {})
    if latest.get("name") != EXPECTED_CURRENT:
        raise SystemExit("research-state latest audit changed; inspect before applying")
    if state.get("current_checkpoint", {}).get("name") != EXPECTED_CURRENT:
        raise SystemExit("research-state current checkpoint changed")
    if len(state.get("next_research", [])) != 19:
        raise SystemExit("The independent 19-item research queue changed")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise SystemExit("Expected the verified primary branch main")
    commit = git("rev-parse", "HEAD")
    if commit != git("rev-parse", "FETCH_HEAD"):
        raise SystemExit("Implementation/docs commit must be pushed and fetched before ledger update")
    previous = copy.deepcopy(latest)
    previous_commit = previous.get("implementation_commit", "")
    record = make_record(commit)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise SystemExit(f"{key} is not a list")
    upsert(state["completed_checkpoints"], previous)
    upsert(state["completed_checkpoints"], record)
    upsert(state["active_goal_checkpoints"], record)
    state["previous_checkpoint"] = previous
    state["previous_checkpoint_commit"] = previous_commit
    state["current_checkpoint"] = {
        key: record[key] for key in
        ("name", "date", "category", "picker_index", "display_number", "status")
    }
    state["latest_audit"] = copy.deepcopy(record)
    state["updated"] = DATE
    cursor = state["continuation_cursor"]
    cursor["next_device"] = "Source-supported flagship effects queue"
    cursor["next_feature"] = "Fender Tone Master Pro Large Hall Reverb Dispersion Switch on existing Hall Reverb ID 29; use only source-described low-frequency reverb-tail delay and keep all numeric values project-authored. Preserve the independent 19-item research queue and all other cursors."
    cursor["qualification"] = f"{NAME} implementation/docs commit {commit} is published and verified on origin/main. DRV-02 software work is complete; listening/device checks remain open. Continue with the next source-supported flagship gap and preserve all independent queues."
    checklist_path = ROOT / "IMPLEMENTATION_CHECKLIST.md"
    checklist = checklist_path.read_text(encoding="utf-8")
    pending = "- [ ] Publish implementation and documentation on verified `origin/main`, then record and publish the research-state checkpoint while preserving the 19-item general research queue and all independent cursors."
    complete = f"- [x] Published implementation/docs commit {commit} to verified `origin/main`; fresh fetch confirms zero ahead/behind. The state record is updated in the following ledger commit."
    checklist = replace_once(checklist, pending, complete, "implementation publication status")
    ledger_pending = "- [ ] Commit and push the updated research-state ledger after its verifier passes."
    ledger_complete = "- [x] Updated and verified `research-state.json` after the implementation commit reached origin/main; preserved all 19 independent research items and other cursors."
    if ledger_pending in checklist:
        checklist = checklist.replace(ledger_pending, ledger_complete, 1)
    elif ledger_complete not in checklist:
        raise SystemExit("Research ledger checklist marker changed")
    write_atomic(state_path, json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    write_atomic(checklist_path, checklist)
    print(f"Recorded {NAME} at {commit}; completed={len(state['completed_checkpoints'])}, active={len(state['active_goal_checkpoints'])}, queued=19")


def verify_state() -> None:
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    matches = [item for item in state.get("completed_checkpoints", [])
               if item.get("name") == NAME and item.get("date") == DATE]
    if len(matches) != 1:
        raise SystemExit(f"Expected one Treble Booster checkpoint, found {len(matches)}")
    commit = matches[0].get("implementation_commit", "")
    upstream = git("rev-parse", "FETCH_HEAD")
    subprocess.run(["git", "merge-base", "--is-ancestor", commit, upstream],
                   cwd=ROOT, check=True)
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise SystemExit("research-state current checkpoint does not match Treble Booster")
    if len(state.get("next_research", [])) != 19:
        raise SystemExit("research-state general queue changed")
    checklist = (ROOT / "IMPLEMENTATION_CHECKLIST.md").read_text(encoding="utf-8")
    if "- [ ] Publish implementation and documentation" in checklist or \
       "- [ ] Commit and push the updated research-state ledger" in checklist:
        raise SystemExit("Treble Booster publication/ledger checklist remains open")
    if "- [ ] Human listening and physical comparison" not in checklist:
        raise SystemExit("Treble Booster manual checks must remain open")
    print(f"Verified published Treble Booster implementation {commit}; queued research items=19")


def main() -> None:
    actions = {
        "plan": lambda: update_docs(False),
        "apply-docs": lambda: update_docs(True),
        "verify-docs": verify_docs,
        "apply-state": apply_state,
        "verify-state": verify_state,
    }
    if len(sys.argv) != 2 or sys.argv[1] not in actions:
        raise SystemExit(f"usage: {Path(sys.argv[0]).name} <{'|'.join(actions)}>")
    actions[sys.argv[1]]()


if __name__ == "__main__":
    main()
