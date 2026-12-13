#!/usr/bin/env python3
"""Plan, apply, and verify the HeadRush Prime Block Mix checkpoint."""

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
NAME = "HeadRush Prime Advanced Block Edit Block Mix — project-authored linear blend"
EXPECTED_CURRENT = "Fender Tone Master Pro Studio Delay Tap Tempo — browser and Windows UI"
DOWNLOADS = "https://www.headrushfx.com/downloads.html"
NOTES_52 = (
    "https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf"
)
NOTES_51 = (
    "https://cdn.inmusicbrands.com/Software/SGEE/51/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.1.0.pdf"
)

BRAND_SECTION = f'''### Advanced Block Edit Block Mix — project-authored control (2026-12-13)

The official [Prime Downloads page]({DOWNLOADS}) currently lists the v5.2
firmware updater, release notes, and User Guide. The cumulative [v5.2.0
notes]({NOTES_52}), dated October 2026, record that v5.0.0 added Block Mix
to Advanced Block Edit for blending a block's input and output signals. The
v5.1.0 history adds Phase Invert to address phase cancellation when using
Block Mix. The v5.2-specific change list does not revisit Block Mix; the
historical entry does not confirm unchanged behavior on a particular unit.
The notes do not publish numeric bounds, default, blend law, processing
placement, bypass/tail behavior, DSP cost, or latency. The compared Prime's
installed firmware is unknown.

TabletFX adds a project-authored linear wet/dry control to existing enabled
signal-chain stages: 0–100% processed signal, default 100%. At 0%, the effect
still processes so its state advances; bypass continues through the existing
bypass/tail path. The browser groups existing targets by effect category and
does not add picker rows. The final Output Level and Peak Limiter master stages
are excluded. Windows WASAPI exposes a startup-only `--block-mix-percent`
option for its selected effect. The enabled stage's original input uses
caller-owned scratch; the browser reuses its existing audio work/output
buffers. No vendor numeric, transition, algorithm, DSP, or sound parity is
claimed. See the [implementation measurements](../LATENCY_AND_QUALITY.md).
'''

FLAGSHIP_SECTION = f'''\n\n## HeadRush Prime Advanced Block Edit Block Mix — project-authored behavior (2026-12-13)

Prime's cumulative v5.2.0 firmware notes record Block Mix as a v5.0.0 addition
to Advanced Block Edit, described as blending a block's input and output
signals. The v5.1.0 notes add Phase Invert for cancellation cases involving
Block Mix. The v5.2.0-specific changes do not restate this control or explicitly
confirm its retained behavior; the listed v5.2.0 release and the compared
device's installed firmware are separate facts. Neither notes set supplies
numeric bounds/default, blend curve, exact signal position, bypass/tail scope,
DSP, or latency. [Prime Downloads]({DOWNLOADS}) · [cumulative v5.2.0 firmware
notes]({NOTES_52}) · [v5.1.0 notes]({NOTES_51})

TabletFX adds a project-authored linear blend to existing enabled stages,
0–100% processed with 100% default. At 0%, an enabled effect continues
processing while its original stage input is sent downstream; ordinary
bypass/tail handling remains. The browser exposes category-grouped controls
for existing effect rows, excluding final Output Level and Peak Limiter. The
Windows WASAPI CLI supports the selected block at startup. This is editing
control coverage only; it does not add an effect or increase picker inventory
and does not claim HeadRush control, DSP, or sound parity.

Native tests verify endpoints, linear midpoint, insufficient-scratch
preflight, bypass behavior, state advancement at 0%, and detector/guide routes.
HeadlessChrome 151 Play/capture on the local Guitar-TECHS stereo DI verifies
the categorized selector and 0/50/100% blend. Focused WASAPI tests cover
parsing, selected-block routing, fixed memory, and zero callback allocations;
MinGW compiles the Windows host. Performance spread and memory accounting are
recorded in [`LATENCY_AND_QUALITY.md`](LATENCY_AND_QUALITY.md). Listening,
physical Windows playback, Prime firmware, and exact vendor control semantics
remain unresolved.
'''

MATRIX_NOTE = f'''\n\n**HeadRush Prime Advanced Block Edit Block Mix (2026-12-13):** The official
cumulative v5.2.0 notes record Block Mix as a v5.0.0 wet/dry control and the
v5.1.0 notes add Phase Invert for cancellation scenarios; numeric limits,
defaults, curve, bypass behavior, DSP, and latency are unpublished, and
installed firmware is unknown. TabletFX adds a project-authored linear
0–100% per-stage control (100% default) to existing categorized rows, with no
new effect or inventory change. The final Output Level/Peak Limiter stages are
excluded. Browser Play, native, Windows processor, and MinGW checks pass;
isolated 50%-mix incremental p95 readings vary from 0.0566 to 0.3260 µs
(0.0021–0.0122% of a 2.667 ms callback), so the small delta is below stable
measurement resolution. Memory and limits are in `LATENCY_AND_QUALITY.md` and
`FLAGSHIP_EFFECT_COMPARISON.md`; no HeadRush parity is claimed.
'''

LATENCY_SECTION = '''

## HeadRush Prime Advanced Block Edit Block Mix — project-authored blend (2026-12-13)

The project control mixes each enabled stage's saved input with its processed
output. It defaults to 100% processed and uses a linear 0–100% wet range. At
0%, the enabled effect still runs and advances internal state. Bypassed stages
retain existing bypass/tail behavior. No new picker entry or effect algorithm
is added. The browser omits the final Output Level and Peak Limiter master
stages; the Windows WASAPI CLI applies its startup setting to the selected
effect only.

`make -s test-block-mix` passes the native offline DSP suite, including
0/50/100% values, invalid values and stage indices, rejection before audio
mutation when scratch is short, ordinary bypass/tail behavior, processing at
0%, and detector/guide dispatch. The per-callback configuration snapshot is
8 bytes on the fixed eight-stage portable chain; it ensures the preflight and
the eventual blend use the same atomically read settings. No process-time
allocation or locking is introduced.

`make -s web-test-prime-block-mix` passes HeadlessChrome 151 Play/capture on
48,000 frames of local prerecorded stereo Guitar-TECHS DI. The browser checks
all 17 effect-category groups and keeps the target effect at existing Volume
Pedal ID 1. With its processed output attenuated for the test, captured RMS
ratios were 1.000000 at 0% wet, 0.497034 at 50%, and 0.00001583 at 100%. The
browser exposes no mix control on final Output Level and Peak Limiter. The UI
and AudioWorklet each keep 160 bytes of per-stage values, while the WASM chain
keeps another 160-byte table (480 bytes total control state); the reported
94,893,308 B is the whole existing WASM chain memory, not incremental feature
memory. No extra audio buffer or fixed sample latency is added; the browser
uses its existing `work_` and `output_` buffers.

`make -s test-windows-block-mix` passes the focused portable WASAPI processor
test. Five consecutive Ryzen-hosted 48 kHz stereo / 128-frame comparisons
(2.667 ms callback budget) measured the 50%-mix p95 delta from the same
feature-enabled 100%-mix path at 0.05658–0.32604 µs, or 0.00212–0.01223% of
that budget. This range is small enough that host timing noise dominates; it
is not a stable estimate of total feature overhead relative to the prior
build. The comparison reports 1,024 B fixed processor scratch and zero
callback allocations. It does not count deadline misses. `make -s
windows-cross-build` links the MinGW WASAPI host and test executable.

These are isolated processor and browser checks, not physical Windows
playback or device DSP measurements. Human listening, sustained target-device
timing, the compared Prime's installed firmware, and Prime's actual numeric
range/default/blend law/bypass and tail details remain unverified. The official
notes do not publish those values, and no HeadRush settings, DSP, or sound
parity is claimed.
'''

CHECKLIST_SECTION = '''

## HeadRush Prime Advanced Block Edit Block Mix — 2026-12-13

- [x] Recheck official exact-model sources: the current Downloads page lists Prime v5.2 materials; cumulative v5.2.0 notes say v5.0.0 introduced Block Mix for a block's input/output wet/dry blend and reproduce the v5.1.0 Phase Invert change. The v5.2-specific section does not restate Block Mix or explicitly establish unchanged behavior. Numeric bounds/default, curve, signal position, bypass/tails, DSP, latency, and installed firmware remain unknown.
- [x] Implement project-authored linear 0–100% per-stage mix, 100% processed default, in the native real-time chain, browser/WASM categorized UI, and Windows WASAPI selected-effect startup option. Keep enabled effects processing at 0%; preserve normal bypass/tail behavior; reuse existing browser buffers; exclude the final Output Level and Peak Limiter. No picker row or model-count change.
- [x] `make -s test-block-mix` passes native checks for dry/wet endpoints, midpoint, validation, scratch preflight, no mutation on preflight failure, bypass/tail handling, state advancement at 0%, and detector/guide processing.
- [x] `make -s web-test-prime-block-mix` passes HeadlessChrome 151 with prerecorded Guitar-TECHS stereo DI, checks categorized controls and captures 0/50/100% wet ratios 1.000000/0.497034/0.00001583. Added buffers and fixed latency are both zero.
- [x] `make -s test-windows-block-mix` passes five repeated focused processor runs; the latest five 50%-vs-100% p95 deltas span 0.05658–0.32604 µs (0.00212–0.01223% of 2.667 ms). Fixed scratch is 1,024 B and callback allocations are zero. `make -s windows-cross-build` links the Windows live host and test executable; physical Windows runtime is not established.
- [ ] Manually listen and compare with a Prime; verify its installed firmware and actual Block Mix limits/default/curve, placement, bypass/tail behavior, and interaction with Phase Invert. Test the physical Windows audio endpoint and sustained Android/Linux/Windows target-device timing. Do not claim HeadRush parity.
'''


def insert_before_once(text: str, marker: str, addition: str, label: str) -> str:
    if addition.strip() in text:
        return text
    count = text.count(marker)
    if count != 1:
        raise ValueError(f"expected one {label} marker, found {count}")
    return text.replace(marker, addition + marker, 1)


def insert_after_once(text: str, marker: str, addition: str, label: str) -> str:
    if addition.strip() in text:
        return text
    count = text.count(marker)
    if count != 1:
        raise ValueError(f"expected one {label} marker, found {count}")
    return text.replace(marker, marker + addition, 1)


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def checkpoint(implementation_commit: str) -> dict[str, object]:
    return {
        "name": NAME,
        "date": DATE,
        "device": "HeadRush Prime; official v5.2.0 materials are currently listed; compared device firmware is unknown.",
        "feature": (
            "Add a project-authored linear wet/dry mix control to existing enabled "
            "effect-chain stages across native, browser/WASM, and the Windows WASAPI "
            "selected-effect host; do not add a picker row or effect algorithm."
        ),
        "category": "Advanced Block Edit / per-block control",
        "documented_controls": (
            "The cumulative official Prime v5.2.0 notes record Block Mix as a v5.0.0 "
            "Advanced Block Edit addition for blending block input and output, and "
            "reproduce the v5.1.0 Phase Invert cancellation note. The v5.2-specific "
            "section does not restate Block Mix or explicitly establish unchanged "
            "behavior. Numeric bounds/default, blend law, processing placement, "
            "bypass/tail behavior, DSP, latency, and installed firmware are unknown."
        ),
        "project_controls": (
            "Project-authored linear 0–100% processed blend, default 100%. Enabled "
            "effects continue processing at 0%; bypass uses existing bypass/tail "
            "handling. Browser controls are category-grouped for existing stages, "
            "excluding final Output Level and Peak Limiter. Windows WASAPI supports "
            "a startup-only percentage for the selected effect. No new row or vendor parity."
        ),
        "implementation_commit": implementation_commit,
        "verification": {
            "sources": (
                "Checked the official HeadRush Downloads page on 2026-12-13; it lists "
                "Prime v5.2 updater, User Guide, and firmware notes. The cumulative "
                "v5.2.0 notes identify v5.2.0 as latest, dated October 2026, and retain "
                "historical v5.0.0 Block Mix and v5.1.0 Phase Invert entries. The v5.2 "
                "change section does not specify Block Mix retention or behavior."
            ),
            "native": (
                "make -s test-block-mix passes the native offline DSP suite. It verifies "
                "100/50/0% output, default and bounds, no-scratch rejection before audio "
                "mutation, bypass/tail behavior, state advancement at 0%, detector/guide "
                "processing, and zero process allocations. The fixed portable-chain "
                "configuration snapshot is 8 bytes for eight stages."
            ),
            "browser": (
                "make -s web-test-prime-block-mix passes HeadlessChrome 151 Play/capture "
                "on 48,000 local prerecorded stereo Guitar-TECHS DI frames. It verifies "
                "17 categorized picker groups, Volume Pedal ID 1, default and master-stage "
                "exclusions, and 0/50/100% capture RMS ratios 1.000000/0.497034/0.00001583. "
                "UI and worklet state are each 160 B; the WASM block table is 160 B. No "
                "extra audio buffer or fixed sample latency is added."
            ),
            "windows": (
                "make -s test-windows-block-mix passes the parser, selected Clean Boost "
                "stage route, startup bounds, master-limiter rejection, local 48 kHz stereo "
                "processing, and callback allocation checks. Five repeated p95 comparisons "
                "of 50% vs the feature-enabled 100% path ranged from 0.05658 to 0.32604 us "
                "(0.00212–0.01223% of a 2.667 ms deadline); timing noise dominates this "
                "small delta. The processor reserves 1,024 B scratch and allocates zero "
                "times in the callback. The benchmark does not count deadline misses."
            ),
            "windows_cross_build": (
                "make -s windows-cross-build links the MinGW Windows WASAPI host and test "
                "executable; physical Windows endpoint playback remains untested."
            ),
            "memory_latency": (
                "WASM keeps a 160 B per-stage table; browser UI and AudioWorklet each keep "
                "160 B, 480 B total mix-control arrays. The whole-chain WASM memory report "
                "is 94,893,308 B and is not incremental feature storage. The browser uses "
                "existing audio buffers. WASAPI reserves 1,024 B fixed scratch; the native "
                "chain adds one byte of atomic mix metadata per configured stage and an "
                "8-byte stack snapshot for its eight-stage capacity. No fixed sample latency "
                "or callback allocation is added."
            ),
        },
        "remaining": [
            "The official notes do not publish Prime numeric bounds/default, blend curve, exact processing position, bypass/tail coverage, DSP, or latency; the compared device's installed firmware is unknown.",
            "Human listening, physical Prime comparison, physical Windows endpoint playback, and sustained Android/Linux/Windows target-device timing remain manual.",
            "The project linear blend is original role coverage and makes no HeadRush control, algorithm, DSP, or sound-parity claim.",
        ],
        "official_sources": [
            {
                "title": "HeadRush Downloads — Prime v5.2 materials",
                "url": DOWNLOADS,
                "revision": "Checked 2026-12-13; current page lists the Prime v5.2 updater, firmware notes, and User Guide. Listing does not identify the compared unit's installed firmware.",
            },
            {
                "title": "HeadRush Prime Firmware Update Instructions v5.2.0",
                "url": NOTES_52,
                "revision": "Latest firmware version 5.2.0, release date October 2026. Cumulative history: v5.0.0 introduced Advanced Block Edit Block Mix for wet/dry blend of block input/output; historical v5.1.0 entry adds Phase Invert for cancellation scenarios. The v5.2-specific changes do not restate Block Mix."
            },
            {
                "title": "HeadRush Prime Firmware Update Instructions v5.1.0",
                "url": NOTES_51,
                "revision": "August 2026; adds Phase Invert to Advanced Block Edit to address phase cancellations when using Block Mix and in other scenarios. Does not publish Block Mix values or implementation details."
            },
        ],
        "official_source": {"urls": [DOWNLOADS, NOTES_52, NOTES_51]},
        "qualification": (
            "HeadRush release notes establish only the broad input/output wet/dry role and "
            "Phase Invert cancellation use case; they do not establish numeric settings, "
            "curve, placement, bypass/tail scope, DSP, latency, or unchanged v5.2 behavior. "
            "The project's default, bounds, linear law, processing behavior, master-stage "
            "exclusions, and performance numbers are project-authored."
        ),
        "status": (
            f"Implementation commit {implementation_commit} is verified on upstream main. "
            "Native, HeadlessChrome local-guitar Play/capture, focused Windows processor, "
            "and MinGW cross-build checks pass; source, memory, benchmark variation, and "
            "manual limits are recorded."
        ),
    }


def atomic_write(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def docs_changes() -> dict[Path, str]:
    state_path = ROOT / "research-state.json"
    state_text = state_path.read_text(encoding="utf-8")
    state = json.loads(state_text)
    current = state.get("current_checkpoint")
    if isinstance(current, dict) and current.get("name") == NAME:
        latest = state.get("latest_audit")
        if not isinstance(latest, dict) or latest.get("name") != NAME:
            raise ValueError("current checkpoint exists without its complete latest_audit record")
        implementation_commit = str(latest["implementation_commit"])
        state_result = state_text
    else:
        if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
            raise ValueError("research cursor changed; inspect before applying this checkpoint")
        for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"):
            if not isinstance(state.get(key), list):
                raise ValueError(f"research-state {key} must remain a list")
        if len(state["next_research"]) != 19:
            raise ValueError("independent research queue changed; inspect before applying")
        implementation_commit = git_text("rev-parse", "HEAD")
        result = copy.deepcopy(state)
        record = checkpoint(implementation_commit)
        result["completed_checkpoints"].insert(0, copy.deepcopy(record))
        result["active_goal_checkpoints"].insert(0, {
            key: record[key]
            for key in (
                "name", "date", "device", "feature", "category",
                "implementation_commit", "status",
            )
        })
        result["updated"] = DATE
        result["previous_checkpoint_commit"] = implementation_commit
        result["previous_checkpoint"] = copy.deepcopy(current)
        result["current_checkpoint"] = {
            key: record[key]
            for key in ("name", "date", "category", "status")
        }
        result["latest_audit"] = copy.deepcopy(record)
        cursor = result.get("continuation_cursor")
        if isinstance(cursor, dict):
            cursor["next_feature"] = (
                "Select the next independent, source-supported flagship control from the "
                "current implementation checklist and comparison. Keep the Line 6 Stadium "
                "3 OSC Synth controls blocked until an exact parameter source is available; "
                "preserve XR1, Fractal, expression-volume, footswitch-display, capability-audit, "
                "and general-research queues."
            )
            cursor["qualification"] = (
                "Prime-inspired project Block Mix is implemented and automated-tested across "
                "native, browser/WASM, and Windows host paths; official Prime values and "
                "hardware behavior remain unknown. Continue selecting source-supported "
                "independent work and preserve all separate research cursors and the 19-item queue."
            )
        state_result = json.dumps(result, ensure_ascii=False, indent=2) + "\n"

    brand_path = ROOT / "brand/HEADRUSH.md"
    brand = insert_after_once(
        (ROOT / "brand/HEADRUSH.md").read_text(encoding="utf-8"),
        "## Prime\n", "\n" + BRAND_SECTION + "\n", "Prime section header"
    )

    flagship_path = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
    flagship_text = flagship_path.read_text(encoding="utf-8")
    if FLAGSHIP_SECTION.strip() in flagship_text:
        flagship = flagship_text.rstrip() + "\n"
    else:
        flagship = flagship_text.rstrip() + FLAGSHIP_SECTION.rstrip() + "\n"

    matrix_path = ROOT / "EFFECTS_MATRIX.md"
    matrix = insert_after_once(
        (ROOT / "EFFECTS_MATRIX.md").read_text(encoding="utf-8"),
        "# Effects matrix\n", MATRIX_NOTE,
        "effects matrix title",
    )

    latency_path = ROOT / "LATENCY_AND_QUALITY.md"
    latency_text = latency_path.read_text(encoding="utf-8")
    latency = (
        latency_text.rstrip() + "\n"
        if LATENCY_SECTION.strip() in latency_text
        else latency_text.rstrip() + LATENCY_SECTION.rstrip() + "\n"
    )

    checklist_path = ROOT / "IMPLEMENTATION_CHECKLIST.md"
    checklist_text = checklist_path.read_text(encoding="utf-8")
    checklist_marker = "## Fender Tone Master Pro — Modulated Small Hall (2026-11-26)"
    checklist = insert_before_once(
        checklist_text, checklist_marker, CHECKLIST_SECTION + "\n",
        "HeadRush checklist insertion marker",
    )

    if current and current.get("name") == NAME:
        state_result = state_text
    return {
        brand_path: brand,
        flagship_path: flagship,
        matrix_path: matrix,
        latency_path: latency,
        checklist_path: checklist,
        state_path: state_result,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply", "verify"))
    mode = parser.parse_args().mode
    changes = docs_changes()
    if mode == "verify":
        for path, expected in changes.items():
            if path.read_text(encoding="utf-8") != expected:
                raise SystemExit(f"checkpoint verification failed: {path.relative_to(ROOT)} differs")
        print(f"Verified {len(changes)} Prime Block Mix documentation and research files.")
        return 0
    if mode == "plan":
        print(f"Plan only: update {len(changes)} source, comparison, matrix, performance, checklist, and research files.")
        for path in changes:
            print(path.relative_to(ROOT))
        state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
        latest = state.get("latest_audit")
        implementation_commit = (
            latest.get("implementation_commit")
            if isinstance(latest, dict) and latest.get("name") == NAME
            else git_text("rev-parse", "HEAD")
        )
        print(f"Implementation commit: {implementation_commit}; no files changed.")
        return 0
    if git_text("branch", "--show-current") != "main":
        raise SystemExit("checkpoint apply requires the verified primary branch main")
    if git_text("rev-parse", "HEAD") != git_text("rev-parse", "origin/main"):
        raise SystemExit("checkpoint apply requires HEAD to equal freshly fetched origin/main")
    for path, expected in changes.items():
        relative = path.relative_to(ROOT).as_posix()
        status = git_text("status", "--porcelain", "--", relative)
        if status and path.read_text(encoding="utf-8") != expected:
            raise SystemExit(f"refusing to overwrite existing edits in {relative}")
    for path, content in changes.items():
        if path.read_text(encoding="utf-8") != content:
            atomic_write(path, content)
    print("Applied Prime Block Mix documentation and research checkpoint.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
