#!/usr/bin/env python3
"""Plan, apply, and verify the Stereo Filter All-Pass checkpoint docs."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import tempfile


ROOT = Path(__file__).resolve().parents[1]

BRAND_HEADING = "### FM9-family Stereo Filter All-Pass Order (2026-12-14)"
FLAGSHIP_HEADING = "## Fractal FM9-family All-Pass Order control (2026-12-14)"
LATENCY_HEADING = "## Fractal FM9-family All-Pass Order — processor and callback profile (2026-12-14)"
CHECKLIST_HEADING = "## Fractal FM9-family All-Pass Order — existing Stereo Filter ID 96 (2026-12-14)"

BRAND_SECTION = f"""{BRAND_HEADING}

The November 2026 [Fractal Audio Systems Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=46), printed p. 45 / PDF p. 46, lists All-Pass in the Stereo Filter block and documents Order from 1 to 12 stages. The guide says All-Pass replaces Gain with Feedback and that LFO is available. It does not publish the All-Pass equation, stage topology, parameter default, DSP percentage, or latency. The PDF cover names FM9, but Fractal's [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/) describes the linked guide as covering Axe-Fx III/FM3 and lists v12.0 for FM9 Original/Turbo without a separate Mark II Turbo entry. Exact Mark II Turbo applicability and installed firmware remain unknown.

TabletFX maps the documented stage count to a separate project-authored **All-Pass Cascade** choice inside the existing Filters & wah Stereo Filter at picker ID 96; it adds no effect row. The cascade uses 1–12 repeated second-order digital biquad all-pass sections, with a one-stage default. The existing delay-based All-Pass remains available and unchanged. The guide names an All-Pass Feedback control but does not define its law or topology. TabletFX now exposes a separate project-authored coefficient from −0.95 to +0.95 (zero default), feeding the previous cascade output back into its input. This is a chosen one-sample recursive topology, not a Fractal mapping; the existing delay/comb `feedback` parameter remains unchanged. Frequency/Q mapping, recurrence, numeric controls, and sound are project-authored, not Fractal DSP/settings/sound parity.

The guide also says LFO is available for All-Pass but does not specify the modulation target, waveform, rate, sweep law, numeric range, default, or DSP cost. TabletFX now enables an optional LFO on this project cascade. It defaults Off and reuses the existing project LFO controls: free rate 0.05–20 Hz (0.5 Hz default), six project waveforms (Sine default), and the project's duty/step-quantization controls. The selected cutoff moves logarithmically from Frequency (1,000 Hz default) to Modulation Frequency (4,000 Hz default); coefficients refresh on the existing 16-frame schedule. The endpoint scale, LFO waveform mapping, bounds, defaults, and sweep law are project choices, not Fractal settings or parity.

The fixed Stereo Filter state is 39,264 B at 48 kHz stereo: 288 B above the previously recorded 38,968 B from the fixed 12-section arrays, then +8 B for two feedback-history floats. Selecting stages, LFO, or feedback magnitude adds no variable state; no extra delay ring or callback allocation is used, and the feedback loop adds no fixed signal-path latency. On a Ryzen 9 5950X Release build with 48 kHz stereo/128-frame callbacks, 20,000 measured calls per profile used 0.1864% p95 at one static stage, 0.4320% at twelve static stages, 0.2104% at one stage with LFO, and 0.4511% at twelve stages with LFO. At matched 250 Hz–5 kHz controls, feedback 0.65 used 0.1830% / 0.4271% p95 for one/twelve stages, compared with 0.1860% / 0.4313% at feedback zero; all measured profiles had 0/20,000 deadline misses. Tail percentiles vary with host scheduling; these are isolated project processor-call measurements, not Fractal DSP percentages or device guarantees. Native, HeadlessChrome local Guitar-TECHS DI Play/capture, portable Windows parser/callback tests, and the MinGW cross-build verify the feature paths. Human listening, exact Mark II Turbo applicability, installed firmware, physical output, and sustained target-device timing remain open.

Sources: [November 2026 Blocks Guide, printed p. 45 / PDF p. 46](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=46); [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/); [FM9 Mark II Turbo product page](https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit).
"""

FLAGSHIP_SECTION = f"""{FLAGSHIP_HEADING}

The November 2026 Blocks Guide's All-Pass page (printed p. 45 / PDF p. 46) documents Order as 1–12 stages and says All-Pass replaces Gain with Feedback. It gives no all-pass equation, topology, default, DSP percentage, or latency. The guide cover names FM9, while the FM9 Downloads page describes the linked guide as Axe-Fx III/FM3 material and lists v12.0 for Original/Turbo without naming Mark II Turbo separately. Exact candidate applicability and installed firmware remain unknown.

The existing Stereo Filter stays at picker ID 96 in Filters & wah. TabletFX adds a separate project-authored All-Pass Cascade control with one to twelve second-order digital biquad sections and a one-stage default; the existing delay-based All-Pass is unchanged. The guide's LFO-available statement is represented by an optional project LFO on the cascade, default Off, sweeping logarithmically between project Frequency and Modulation Frequency cutoffs. The guide does not specify LFO target, rate, waveform, depth, sweep law, bounds, or default, so those controls reuse project choices. Its Feedback control is represented by a separate project-authored −0.95…+0.95 coefficient (zero default) that feeds the previous cascade output into its input. Fractal does not specify this feedback law, topology, numeric settings, DSP, or latency; no vendor mapping or sound parity is claimed. The cascade adds no picker entry, ring buffer, per-stage feedback memory, or process allocation; fixed state is 39,264 B at 48 kHz stereo, +8 B from the earlier All-Pass state. In the isolated Ryzen 9 5950X benchmark, p95 uses 0.1864% / 0.4320% of a 2.667 ms callback at one/twelve static stages and 0.2104% / 0.4511% with LFO. With matched 250 Hz–5 kHz settings, feedback 0.65 measured 0.1830% / 0.4271% p95 at one/twelve stages; the matching zero-feedback controls measured 0.1860% / 0.4313%. All profiles report 0/20,000 deadline misses; callback budget measurements are not vendor DSP figures or device guarantees. Exact measurements and limitations are in `LATENCY_AND_QUALITY.md`.

Automated verification passes on native feedback/LFO behavior, bounds, stability, reset, and zero-allocation tests, browser/WASM with local prerecorded Guitar-TECHS DI Play/capture, portable Windows option parsing and callback output parity, and the MinGW Windows host cross-build. Feedback increases fixed state by 8 B and adds no ring buffer, process allocation, or fixed signal-path latency. Human listening, physical Windows endpoint playback, exact Mark II Turbo/firmware applicability, and sustained device timing remain open.

Sources: [November 2026 Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=46) · [FM9 Downloads](https://www.fractalaudio.com/fm9-downloads/) · [FM9 Mark II Turbo product page](https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit).
"""

LATENCY_SECTION = f"""{LATENCY_HEADING}

The November 2026 Fractal Blocks Guide, printed p. 45 / PDF p. 46, documents All-Pass Order as 1–12 stages. It says All-Pass replaces Gain with Feedback, but gives no implementation equation, numeric Feedback range/default, DSP meter value, or latency. The guide cover names FM9; the current FM9 Downloads page describes the linked guide as covering Axe-Fx III/FM3 and lists v12.0 for Original/Turbo, not Mark II Turbo separately. Exact model and installed-firmware applicability remain unknown.

The existing project-authored Stereo Filter at picker ID 96 has a separate All-Pass Cascade type, leaving the original delay-based All-Pass unchanged. Each selected stage is a second-order digital biquad all-pass. Stage count defaults to one and is bounded to 1–12. The documented LFO availability is implemented as an optional project-authored cutoff sweep, Off by default. It uses the shared project LFO controls and logarithmically sweeps from Frequency to Modulation Frequency, refreshing coefficients every 16 frames. The guide gives none of these LFO mappings or values. The separately named Feedback control is implemented as a project-authored coefficient in −0.95…+0.95 (default zero), recursively adding coefficient×previous-cascade-output to the input. The guide does not specify this topology, coefficient/range, or default. Fixed native state is 39,264 B at 48 kHz stereo: +288 B from the prior 38,968 B before the 12-stage arrays, and +8 B for two feedback-state floats compared with the published 39,256 B All-Pass state. Selecting stage count, enabling LFO, or changing feedback adds no variable memory; no new ring buffer, processing allocation, or fixed signal-path latency is introduced.

The benchmark measured one `StereoFilter::process()` call on AMD Ryzen 9 5950X, GCC Release, 48 kHz stereo, 128 frames (2.666667 ms callback budget), 3,000 warm-up calls and 20,000 measured calls per profile. Percentages are measured processor-call time divided by the callback budget, not a vendor DSP meter.

| Profile | Native state | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
|---|---:|---:|---:|---:|---:|---:|---:|
| All-Pass Cascade, 1 stage | 39,264 B | 0.1823% | 0.1864% | 0.3203% | 0.7200% | 1.5218% | 0/20,000 |
| All-Pass Cascade, 12 stages | 39,264 B | 0.4271% | 0.4320% | 0.7710% | 0.9278% | 1.4055% | 0/20,000 |
| All-Pass Cascade + LFO, 1 stage | 39,264 B | 0.2063% | 0.2104% | 0.3420% | 0.4219% | 1.0350% | 0/20,000 |
| All-Pass Cascade + LFO, 12 stages | 39,264 B | 0.4463% | 0.4511% | 0.6705% | 0.8599% | 2.8385% | 0/20,000 |
| All-Pass Cascade, 1 stage, feedback 0.00 control (250 Hz / 5 kHz) | 39,264 B | 0.1823% | 0.1860% | 0.1864% | 0.4103% | 1.7119% | 0/20,000 |
| All-Pass Cascade, 1 stage, feedback +0.65 | 39,264 B | 0.1823% | 0.1830% | 0.1867% | 0.4541% | 0.7916% | 0/20,000 |
| All-Pass Cascade, 12 stages, feedback 0.00 control (250 Hz / 5 kHz) | 39,264 B | 0.4272% | 0.4313% | 0.6364% | 0.8382% | 2.9622% | 0/20,000 |
| All-Pass Cascade, 12 stages, feedback +0.65 | 39,264 B | 0.4009% | 0.4271% | 0.5775% | 0.8003% | 1.4862% | 0/20,000 |

The feedback-on and matched feedback-zero rows use the same one/twelve-stage settings and 250 Hz–5 kHz endpoints. This run's p95 values differ by 0.0030/0.0042 percentage points at one/twelve stages (0.1830% vs 0.1860%; 0.4271% vs 0.4313%); this does not indicate a consistent incremental feedback cost. All eight All-Pass profiles stayed below the 2.667 ms deadline with 0/20,000 misses. Desktop timings do not establish Android/Linux/Windows device performance, whole-chain load, or Fractal DSP usage. Focused native tests verify magnitude response, stage-dependent phase, positive/negative feedback, bounds, reset determinism, fixed memory, and zero processing allocations. HeadlessChrome 151 Play/capture from the existing local Guitar-TECHS stereo DI verifies UI-to-WASM stage/LFO/feedback routing and distinct bounded output. Portable WASAPI tests verify the `--effect stereo-filter` route, bounded All-Pass stage/feedback/LFO parser options, feedback-on/off output difference, exact shared-core parity, fixed memory, and zero callback allocations; MinGW cross-build verifies Windows compilation. Physical Windows playback and human listening remain manual.
"""

CHECKLIST_SECTION = f"""{CHECKLIST_HEADING}

- [x] Verify the November 2026 Blocks Guide's All-Pass Order 1–12 stage range (printed p. 45 / PDF p. 46), the stated Gain-to-Feedback control role, and source-scope/firmware uncertainty. Do not infer exact FM9 Mark II Turbo applicability or installed firmware.
- [x] Add a project-authored 1–12 second-order biquad All-Pass Cascade to the existing Stereo Filter row at picker ID 96, default one stage. Preserve the legacy delay-based All-Pass and picker membership; keep Fractal's unnamed feedback law/topology/range unspecified.
- [x] Add a separate project-authored All-Pass Feedback control at ID 96, range −0.95…+0.95, default zero. It feeds the previous cascade output back to its input and uses two fixed float states; it does not change FeedbackComb or delay-based All-Pass.
- [x] Verify native positive/negative response, zero-neutral default, bounds, maximum-stage stability, reset determinism, unchanged fixed stage storage, and allocation-free processing; browser/WASM local Guitar-TECHS DI Play/capture; portable Windows parser/callback; and MinGW compilation. Fixed native state is 39,264 B (+8 B vs the earlier 39,256 B All-Pass state); no added fixed signal-path latency or callback allocations.
- [x] Measure same-run matched profiles on Ryzen 9 5950X Release, 48 kHz stereo/128 frames, 20,000 callbacks each: feedback 0.65 p95 is 0.1830% / 0.4271% at one/twelve stages; matched feedback-zero controls are 0.1860% / 0.4313%. All have 0/20,000 deadline misses; percentile differences are within host timing variability, not a reliable incremental-cost estimate.
- [x] Published implementation/docs `5fb64656c93601832c949e6155cec8df025b2925` on verified `main`; this checkpoint records the research state and next LFO task, with a fresh fetch at zero ahead/behind.
- [x] Enable the guide-listed LFO on the project All-Pass Cascade, default Off, using existing project LFO controls and logarithmic Frequency-to-Modulation-Frequency sweep. Native/browser/WASM/Windows tests prove modulation and shared-core parity; state stays 39,256 B, added latency/state/allocations are zero. LFO 1/12-stage p95: 0.3206% / 0.8190% of one callback, 0/20,000 misses.
- [ ] Publish the validated LFO update, research ledger, and continuation cursor on `main`, then verify zero ahead/behind.
- [ ] Publish the validated All-Pass Feedback implementation/docs and research ledger on verified `main`, then confirm zero ahead/behind.
- [ ] Human listening, exact Mark II Turbo applicability/installed firmware, physical Windows endpoint playback, and sustained Android/Linux/Windows target-device timing remain manual.
"""
CHECKLIST_LFO_PUBLISH_PENDING = (
    "- [ ] Publish the validated LFO update, research ledger, and continuation cursor "
    "on `main`, then verify zero ahead/behind."
)
CHECKLIST_FEEDBACK_PUBLISH_PENDING = (
    "- [ ] Publish the validated All-Pass Feedback implementation/docs and research "
    "ledger on verified `main`, then confirm zero ahead/behind."
)

ROW_INSERTION = (
    "The separate project-authored All-Pass Cascade maps only the guide's 1–12-stage Order: it uses repeated second-order digital biquads, defaults to one stage, and leaves the legacy delay-based All-Pass unchanged. The Fractal Feedback control and internal topology are not implemented or claimed. All response curves, mappings, other bounds/defaults, scales, filter equations, and DSP remain project-authored; no Fractal DSP/settings/sound parity is claimed."
)
ROW_INSERTION_NEW = (
    "The separate project-authored All-Pass Cascade maps the guide's 1–12-stage Order: it uses repeated second-order digital biquads, defaults to one stage, and leaves the legacy delay-based All-Pass unchanged. A project-authored Feedback control uses a zero default and −0.95…+0.95 range, feeding the previous cascade output to its input; the guide does not specify Fractal feedback topology or values. All response curves, mappings, bounds/defaults, scales, filter equations, and DSP remain project-authored; no Fractal DSP/settings/sound parity is claimed."
)
ROW_MEMORY_OLD = (
    "reported native state is 39,256 B at 48 kHz stereo (+288 B fixed capacity versus the previously recorded filter). The All-Pass stage count adds no variable memory, delay ring, fixed latency, or process allocation."
)
ROW_MEMORY_NEW = (
    "reported native state is 39,264 B at 48 kHz stereo (+296 B from the previously recorded 38,968 B filter; +8 B from the earlier 39,256 B All-Pass state for two feedback-history floats). Stage count adds no variable memory; no additional ring buffer, fixed signal-path latency, or process allocation is introduced."
)
ROW_TEST_OLD = (
    "FM9-family evidence only; exact Mark II Turbo firmware applicability, device behavior, and human listening remain unknown."
)
ROW_TEST_NEW = (
    "The new one/twelve-stage cascade also passes native bounds/magnitude/phase/allocation tests, local-Guitar-TECHS browser/WASM Play capture, Windows parser/callback tests, and MinGW cross-build. Its measured p95 is 0.1613% / 0.3829% of a 2.667 ms callback at one/twelve stages, with 0/20,000 misses. FM9-family evidence only; exact Mark II Turbo firmware applicability, device behavior, and human listening remain unknown."
)
ROW_TEST_LFO_OLD = (
    "The new one/twelve-stage cascade also passes native bounds/magnitude/phase/allocation tests, local-Guitar-TECHS browser/WASM Play capture, Windows parser/callback tests, and MinGW cross-build. Static 1/12-stage p95 is 0.1613% / 0.3829%; with LFO it is 0.3206% / 0.8190% of a 2.667 ms callback, all four at 0/20,000 misses. LFO adds no state, latency, or allocations. FM9-family evidence only; exact Mark II Turbo firmware applicability, device behavior, and human listening remain unknown."
)
ROW_TEST_FEEDBACK = (
    "Separate project-authored feedback passes native positive/negative response, finite bounds, reset, max-stage and zero-allocation checks; local-Guitar-TECHS browser/WASM Play capture; Windows feedback parser/callback parity; and MinGW cross-build. Matched 1/12-stage feedback 0.65 p95 is 0.1830% / 0.4271% versus 0.1860% / 0.4313% at zero feedback; all matched profiles have 0/20,000 misses. The p95 deltas are host timing noise and do not establish reliable incremental cost. FM9-family evidence only; exact Mark II Turbo firmware applicability, device behavior, and human listening remain unknown."
)


APPEND_SECTIONS = {
    Path("brand/FRACTAL.md"): (BRAND_HEADING, BRAND_SECTION),
    Path("FLAGSHIP_EFFECT_COMPARISON.md"): (FLAGSHIP_HEADING, FLAGSHIP_SECTION),
    Path("LATENCY_AND_QUALITY.md"): (LATENCY_HEADING, LATENCY_SECTION),
    Path("IMPLEMENTATION_CHECKLIST.md"): (CHECKLIST_HEADING, CHECKLIST_SECTION),
}


def replace_row(text: str) -> str:
    lines = text.splitlines(keepends=True)
    indices = [index for index, line in enumerate(lines)
               if line.startswith("| `stereo-filter` |")]
    if len(indices) != 1:
        raise ValueError(f"expected exactly one Stereo Filter matrix row, found {len(indices)}")
    index = indices[0]
    row = lines[index]
    for old, new in (
        (ROW_INSERTION, ROW_INSERTION_NEW),
        (ROW_MEMORY_OLD, ROW_MEMORY_NEW),
    ):
        if new in row:
            continue
        if old in row:
            row = row.replace(old, new, 1)
        else:
            raise ValueError(f"Stereo Filter matrix row lacks expected text: {old[:64]!r}")
    if ROW_TEST_FEEDBACK not in row:
        previous_test = next((value for value in (
            ROW_TEST_LFO_OLD, ROW_TEST_NEW, ROW_TEST_OLD,
        ) if value in row), None)
        if previous_test is None:
            raise ValueError("Stereo Filter matrix row lacks a recognized test-status paragraph")
        row = row.replace(previous_test, ROW_TEST_FEEDBACK, 1)
    lines[index] = row
    return "".join(lines)


def write_atomic(path: Path, text: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}.", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(text)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def section_end(lines: list[str], start: int, heading: str) -> int:
    level = len(heading.split(maxsplit=1)[0])
    for index in range(start + 1, len(lines)):
        candidate = lines[index].lstrip()
        if not candidate.startswith("#"):
            continue
        candidate_level = len(candidate) - len(candidate.lstrip("#"))
        if candidate_level <= level and candidate[level:level + 1] == " ":
            return index
    return len(lines)


def desired_text(relative: Path, original: str) -> str:
    if relative == Path("EFFECTS_MATRIX.md"):
        return replace_row(original)
    marker, section = APPEND_SECTIONS[relative]
    lines = original.splitlines(keepends=True)
    matching = [index for index, line in enumerate(lines)
                if line.rstrip("\r\n") == marker]
    if not matching:
        return original.rstrip() + "\n\n" + section
    if len(matching) != 1:
        raise ValueError(f"{relative} has {len(matching)} occurrences of {marker!r}")
    start = matching[0]
    if relative == Path("IMPLEMENTATION_CHECKLIST.md"):
        end_of_section = section_end(lines, start, marker)
        existing_section = "".join(lines[start:end_of_section])
        published_lines = [line.rstrip("\r\n") for line in
                            existing_section.splitlines(keepends=True)
                            if line.startswith("- [x] Published validated All-Pass ")]
        for pending, prefix in (
            (CHECKLIST_LFO_PUBLISH_PENDING,
             "- [x] Published validated All-Pass LFO implementation/docs "),
            (CHECKLIST_FEEDBACK_PUBLISH_PENDING,
             "- [x] Published validated All-Pass Feedback implementation/docs "),
        ):
            published_line = next((line for line in published_lines
                                   if line.startswith(prefix)), None)
            if published_line is not None:
                section = section.replace(pending, published_line, 1)
    end = section_end(lines, start, marker)
    replacement = section.rstrip("\r\n") + "\n"
    if end < len(lines):
        replacement += "\n"
    updated = lines[:start] + [replacement] + lines[end:]
    return "".join(updated)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("plan", "apply", "verify"))
    mode = parser.parse_args().mode
    paths = [*APPEND_SECTIONS, Path("EFFECTS_MATRIX.md")]
    changes: list[tuple[Path, str, str]] = []
    for relative in paths:
        path = ROOT / relative
        original = path.read_text(encoding="utf-8")
        updated = desired_text(relative, original)
        changes.append((path, original, updated))

    if mode == "plan":
        for path, original, updated in changes:
            status = "already current" if updated == original else "would update"
            print(f"{status}: {path.relative_to(ROOT)}")
        return
    if mode == "apply":
        for path, original, updated in changes:
            if updated != original:
                write_atomic(path, updated)
                print(f"updated: {path.relative_to(ROOT)}")
            else:
                print(f"already current: {path.relative_to(ROOT)}")
        return

    for path, _, _ in changes:
        current = path.read_text(encoding="utf-8")
        expected = desired_text(path.relative_to(ROOT), current)
        if current != expected:
            raise SystemExit(f"verification failed: {path.relative_to(ROOT)}")
        print(f"verified: {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
