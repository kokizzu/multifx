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

TabletFX maps the documented stage count to a separate project-authored **All-Pass Cascade** choice inside the existing Filters & wah Stereo Filter at picker ID 96; it adds no effect row. The cascade uses 1–12 repeated second-order digital biquad all-pass sections, with a one-stage default. The existing delay-based All-Pass remains available and unchanged. This update maps Order only: the guide's All-Pass Feedback control is not claimed or implemented by the new cascade. The recurrence, frequency/Q mapping, numeric controls, and sound are project-authored, not Fractal DSP/settings/sound parity.

The guide also says LFO is available for All-Pass but does not specify the modulation target, waveform, rate, sweep law, numeric range, default, or DSP cost. TabletFX now enables an optional LFO on this project cascade. It defaults Off and reuses the existing project LFO controls: free rate 0.05–20 Hz (0.5 Hz default), six project waveforms (Sine default), and the project's duty/step-quantization controls. The selected cutoff moves logarithmically from Frequency (1,000 Hz default) to Modulation Frequency (4,000 Hz default); coefficients refresh on the existing 16-frame schedule. The endpoint scale, LFO waveform mapping, bounds, defaults, and sweep law are project choices, not Fractal settings or parity.

The fixed Stereo Filter state is 39,256 B at 48 kHz stereo, 288 B above the previously recorded 38,968 B because the existing fixed biquad arrays now hold up to 12 sections. Selecting additional stages or enabling LFO adds 0 B of state; the cascade uses no delay ring, fixed latency, or process-time allocation. On a Ryzen 9 5950X Release build with 48 kHz stereo/128-frame callbacks, 20,000 measured calls per profile used 0.1613% p95 at one static stage, 0.3829% at twelve static stages, 0.3206% at one stage with LFO, and 0.8190% at twelve stages with LFO, relative to the 2.666667 ms callback budget; all four runs had zero deadline misses. These are isolated project processor-call measurements, not Fractal DSP percentages or device guarantees. Native, HeadlessChrome local Guitar-TECHS DI Play/capture, portable Windows parser/callback tests, and the MinGW cross-build verify the feature paths. Human listening, exact Mark II Turbo applicability, installed firmware, physical output, and sustained target-device timing remain open.

Sources: [November 2026 Blocks Guide, printed p. 45 / PDF p. 46](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=46); [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/); [FM9 Mark II Turbo product page](https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit).
"""

FLAGSHIP_SECTION = f"""{FLAGSHIP_HEADING}

The November 2026 Blocks Guide's All-Pass page (printed p. 45 / PDF p. 46) documents Order as 1–12 stages and says All-Pass replaces Gain with Feedback. It gives no all-pass equation, topology, default, DSP percentage, or latency. The guide cover names FM9, while the FM9 Downloads page describes the linked guide as Axe-Fx III/FM3 material and lists v12.0 for Original/Turbo without naming Mark II Turbo separately. Exact candidate applicability and installed firmware remain unknown.

The existing Stereo Filter stays at picker ID 96 in Filters & wah. TabletFX adds a separate project-authored All-Pass Cascade control with one to twelve second-order digital biquad sections and a one-stage default; the existing delay-based All-Pass is unchanged. Only stage count is mapped here. The guide's LFO-available statement is now represented by an optional project LFO on the cascade, default Off, sweeping logarithmically between the project Frequency and Modulation Frequency cutoffs. The guide does not specify LFO target, rate, waveform, depth, sweep law, bounds, or default, so those controls reuse project choices and do not claim Fractal parity. Fractal's Feedback control, internal topology, numeric settings, DSP, and sound parity are not implemented or claimed. The cascade adds no picker entry, delay ring, per-stage memory, or LFO state; fixed state is 39,256 B at 48 kHz stereo, with zero fixed latency and process allocations. In the isolated Ryzen 9 5950X benchmark, p95 uses 0.1613% / 0.3829% of a 2.667 ms callback at one/twelve static stages and 0.3206% / 0.8190% with LFO; all profiles report 0/20,000 deadline misses. Exact measurements and limitations are in `LATENCY_AND_QUALITY.md`.

Automated verification passes on native LFO behavior and zero-allocation tests, browser/WASM with local prerecorded Guitar-TECHS DI Play/capture, portable Windows option parsing and callback output parity, and the MinGW Windows host cross-build. The LFO path retains the same fixed 39,256 B state and adds no delay or fixed latency. Human listening, physical Windows endpoint playback, exact Mark II Turbo/firmware applicability, and sustained device timing remain open.

Sources: [November 2026 Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=46) · [FM9 Downloads](https://www.fractalaudio.com/fm9-downloads/) · [FM9 Mark II Turbo product page](https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit).
"""

LATENCY_SECTION = f"""{LATENCY_HEADING}

The November 2026 Fractal Blocks Guide, printed p. 45 / PDF p. 46, documents All-Pass Order as 1–12 stages. It says All-Pass replaces Gain with Feedback, but gives no implementation equation, numeric Feedback range/default, DSP meter value, or latency. The guide cover names FM9; the current FM9 Downloads page describes the linked guide as covering Axe-Fx III/FM3 and lists v12.0 for Original/Turbo, not Mark II Turbo separately. Exact model and installed-firmware applicability remain unknown.

The existing project-authored Stereo Filter at picker ID 96 now has a separate All-Pass Cascade type, leaving the original delay-based All-Pass unchanged. Each selected stage is a second-order digital biquad all-pass. Stage count defaults to one and is bounded to 1–12. This maps only the documented stage count; project equations, frequency/Q controls, and sound do not claim Fractal parity. The 12-stage maximum increases fixed native Stereo Filter state from 38,968 B to 39,256 B (+288 B for the enlarged fixed coefficient/state arrays); one versus twelve selected stages use the same 39,256 B. The documented LFO availability is implemented as an optional project-authored cutoff sweep, Off by default. It uses the shared project LFO controls and logarithmically sweeps from Frequency to Modulation Frequency, refreshing coefficients every 16 frames. The guide gives none of these LFO mappings or values. Enabling it adds 0 B state, no ring, no process allocation, and no fixed path latency.

The benchmark measured one `StereoFilter::process()` call on AMD Ryzen 9 5950X, GCC Release, 48 kHz stereo, 128 frames (2.666667 ms callback budget), 3,000 warm-up calls and 20,000 measured calls per profile. Percentages are measured processor-call time divided by the callback budget, not a vendor DSP meter.

| Profile | Native state | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
|---|---:|---:|---:|---:|---:|---:|---:|
| All-Pass Cascade, 1 stage | 39,256 B | 0.1568% | 0.1613% | 0.2798% | 0.4890% | 1.7265% | 0/20,000 |
| All-Pass Cascade, 12 stages | 39,256 B | 0.3788% | 0.3829% | 0.7155% | 0.9690% | 1.3695% | 0/20,000 |
| All-Pass Cascade + LFO, 1 stage | 39,256 B | 0.1830% | 0.3206% | 0.3420% | 0.6229% | 1.0452% | 0/20,000 |
| All-Pass Cascade + LFO, 12 stages | 39,256 B | 0.4365% | 0.8190% | 0.8723% | 1.1580% | 1.5008% | 0/20,000 |

The 12-stage static profile's p95 was 19.77 µs / 0.7414%; with LFO it was 21.84 µs / 0.8190%. The one-stage static/LFO profiles used 8.14 µs / 0.3053% and 8.55 µs / 0.3206%. All four profiles stayed below the measured callback deadline in this run. Host timing varies and does not establish Android/Linux/Windows device performance, whole-chain load, or Fractal DSP usage. Focused native tests verify magnitude response, stage-dependent phase, LFO movement, bounds, fixed memory, and zero processing allocations. HeadlessChrome 151 Play/capture from the existing local Guitar-TECHS stereo DI verifies UI-to-WASM stage/LFO routing and distinct bounded output. Portable WASAPI tests verify the `--effect stereo-filter` route, bounded All-Pass stage/LFO parser options, shared-core output parity, fixed memory, and zero callback allocations; MinGW cross-build verifies Windows compilation. Physical Windows playback and human listening remain manual.
"""

CHECKLIST_SECTION = f"""{CHECKLIST_HEADING}

- [x] Verify the November 2026 Blocks Guide's All-Pass Order 1–12 stage range (printed p. 45 / PDF p. 46), the stated Gain-to-Feedback control role, and source-scope/firmware uncertainty. Do not infer exact FM9 Mark II Turbo applicability or installed firmware.
- [x] Add a project-authored 1–12 second-order biquad All-Pass Cascade to the existing Stereo Filter row at picker ID 96, default one stage. Preserve the legacy delay-based All-Pass and all existing picker membership. Map stage count only; do not claim Fractal Feedback, DSP, topology, or sound parity.
- [x] Verify native signal behavior/bounds/memory/allocation, browser/WASM local Guitar-TECHS DI Play/capture, portable Windows CLI and callback processing, and MinGW Windows compilation. Measure 1-stage p95 at 0.1613% and 12-stage p95 at 0.3829% of a 2.667 ms callback; both have 0/20,000 misses. Fixed native state is 39,256 B; the extra 288 B is fixed capacity, selected stage count adds no state, fixed latency is zero, and processing allocates nothing.
- [x] Published implementation/docs `5fb64656c93601832c949e6155cec8df025b2925` on verified `main`; this checkpoint records the research state and next LFO task, with a fresh fetch at zero ahead/behind.
- [x] Enable the guide-listed LFO on the project All-Pass Cascade, default Off, using existing project LFO controls and logarithmic Frequency-to-Modulation-Frequency sweep. Native/browser/WASM/Windows tests prove modulation and shared-core parity; state stays 39,256 B, added latency/state/allocations are zero. LFO 1/12-stage p95: 0.3206% / 0.8190% of one callback, 0/20,000 misses.
- [ ] Publish the validated LFO update, research ledger, and continuation cursor on `main`, then verify zero ahead/behind.
- [ ] Human listening, exact Mark II Turbo applicability/installed firmware, physical Windows endpoint playback, and sustained Android/Linux/Windows target-device timing remain manual.
"""
CHECKLIST_PUBLISH_PENDING = (
    "- [ ] Publish the validated LFO update, research ledger, and continuation cursor "
    "on `main`, then verify zero ahead/behind."
)

ROW_INSERTION = (
    "All response curves, mappings, other bounds/defaults, scales, filter equations, and DSP remain project-authored; no Fractal DSP/settings/sound parity is claimed."
)
ROW_INSERTION_NEW = (
    "The separate project-authored All-Pass Cascade maps only the guide's 1–12-stage Order: it uses repeated second-order digital biquads, defaults to one stage, and leaves the legacy delay-based All-Pass unchanged. The Fractal Feedback control and internal topology are not implemented or claimed. All response curves, mappings, other bounds/defaults, scales, filter equations, and DSP remain project-authored; no Fractal DSP/settings/sound parity is claimed."
)
ROW_MEMORY_OLD = "reported native state is 38,968 B at 48 kHz stereo."
ROW_MEMORY_NEW = (
    "reported native state is 39,256 B at 48 kHz stereo (+288 B fixed capacity versus the previously recorded filter). The All-Pass stage count adds no variable memory, delay ring, fixed latency, or process allocation."
)
ROW_TEST_OLD = (
    "FM9-family evidence only; exact Mark II Turbo firmware applicability, device behavior, and human listening remain unknown."
)
ROW_TEST_NEW = (
    "The new one/twelve-stage cascade also passes native bounds/magnitude/phase/allocation tests, local-Guitar-TECHS browser/WASM Play capture, Windows parser/callback tests, and MinGW cross-build. Its measured p95 is 0.1613% / 0.3829% of a 2.667 ms callback at one/twelve stages, with 0/20,000 misses. FM9-family evidence only; exact Mark II Turbo firmware applicability, device behavior, and human listening remain unknown."
)
ROW_TEST_LFO = (
    "The new one/twelve-stage cascade also passes native bounds/magnitude/phase/allocation tests, local-Guitar-TECHS browser/WASM Play capture, Windows parser/callback tests, and MinGW cross-build. Static 1/12-stage p95 is 0.1613% / 0.3829%; with LFO it is 0.3206% / 0.8190% of a 2.667 ms callback, all four at 0/20,000 misses. LFO adds no state, latency, or allocations. FM9-family evidence only; exact Mark II Turbo firmware applicability, device behavior, and human listening remain unknown."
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
    row_test_already_current = ROW_TEST_LFO in row
    for old, new in (
        (ROW_INSERTION, ROW_INSERTION_NEW),
        (ROW_MEMORY_OLD, ROW_MEMORY_NEW),
        (ROW_TEST_OLD, ROW_TEST_NEW),
        (ROW_TEST_NEW, ROW_TEST_LFO),
    ):
        if row_test_already_current and old in (ROW_TEST_OLD, ROW_TEST_NEW):
            continue
        if new in row:
            continue
        if old in row:
            row = row.replace(old, new, 1)
        else:
            raise ValueError(f"Stereo Filter matrix row lacks expected text: {old[:64]!r}")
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
        published_line = next((line.rstrip("\r\n") for line in
                               existing_section.splitlines(keepends=True)
                               if line.startswith("- [x] Published validated All-Pass LFO "
                                                  "implementation/docs ")), None)
        if published_line is not None:
            section = section.replace(CHECKLIST_PUBLISH_PENDING,
                                      published_line, 1)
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
