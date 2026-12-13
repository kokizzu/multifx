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

The fixed Stereo Filter state is 39,256 B at 48 kHz stereo, 288 B above the previously recorded 38,968 B because the existing fixed biquad arrays now hold up to 12 sections. Selecting additional stages adds 0 B per stage; the cascade uses no delay ring, fixed latency, or process-time allocation. On a Ryzen 9 5950X Release build with 48 kHz stereo/128-frame callbacks, 20,000 measured calls per profile used 0.1613% p95 of the 2.666667 ms callback budget at one stage and 0.3829% at twelve stages; both recorded zero deadline misses. These are isolated project processor-call measurements, not Fractal DSP percentages or device guarantees. The browser local Guitar-TECHS DI Play/capture test confirms the one- and twelve-stage settings reach WASM and produce distinct bounded output. Human listening, exact Mark II Turbo applicability, installed firmware, physical output, and sustained target-device timing remain open.

Sources: [November 2026 Blocks Guide, printed p. 45 / PDF p. 46](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=46); [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/); [FM9 Mark II Turbo product page](https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit).
"""

FLAGSHIP_SECTION = f"""{FLAGSHIP_HEADING}

The November 2026 Blocks Guide's All-Pass page (printed p. 45 / PDF p. 46) documents Order as 1–12 stages and says All-Pass replaces Gain with Feedback. It gives no all-pass equation, topology, default, DSP percentage, or latency. The guide cover names FM9, while the FM9 Downloads page describes the linked guide as Axe-Fx III/FM3 material and lists v12.0 for Original/Turbo without naming Mark II Turbo separately. Exact candidate applicability and installed firmware remain unknown.

The existing Stereo Filter stays at picker ID 96 in Filters & wah. TabletFX adds a separate project-authored All-Pass Cascade control with one to twelve second-order digital biquad sections and a one-stage default; the existing delay-based All-Pass is unchanged. Only stage count is mapped here. Fractal's Feedback control, internal topology, numeric settings, DSP, and sound parity are not implemented or claimed. The cascade adds no picker entry, delay ring, or per-stage memory; fixed state is 39,256 B at 48 kHz stereo (+288 B from the earlier fixed array capacity), with zero fixed latency and process allocations. The 12-stage profile uses 0.3829% p95 of a 2.667 ms callback on the measured Ryzen 9 5950X desktop; exact measurements and limitations are in `LATENCY_AND_QUALITY.md`.

Automated verification passes on native, browser/WASM with local prerecorded guitar DI, portable Windows processor/CLI tests, and the MinGW Windows host cross-build. Human listening, physical Windows endpoint playback, exact Mark II Turbo/firmware applicability, and sustained device timing remain open.

Sources: [November 2026 Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=46) · [FM9 Downloads](https://www.fractalaudio.com/fm9-downloads/) · [FM9 Mark II Turbo product page](https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit).
"""

LATENCY_SECTION = f"""{LATENCY_HEADING}

The November 2026 Fractal Blocks Guide, printed p. 45 / PDF p. 46, documents All-Pass Order as 1–12 stages. It says All-Pass replaces Gain with Feedback, but gives no implementation equation, numeric Feedback range/default, DSP meter value, or latency. The guide cover names FM9; the current FM9 Downloads page describes the linked guide as covering Axe-Fx III/FM3 and lists v12.0 for Original/Turbo, not Mark II Turbo separately. Exact model and installed-firmware applicability remain unknown.

The existing project-authored Stereo Filter at picker ID 96 now has a separate All-Pass Cascade type, leaving the original delay-based All-Pass unchanged. Each selected stage is a second-order digital biquad all-pass. Stage count defaults to one and is bounded to 1–12. This maps only the documented stage count; project equations, frequency/Q controls, and sound do not claim Fractal parity. The 12-stage maximum increases fixed native Stereo Filter state from 38,968 B to 39,256 B (+288 B for the enlarged fixed coefficient/state arrays); one versus twelve selected stages use the same 39,256 B. No new ring, variable per-stage allocation, process allocation, or fixed path latency is introduced.

The benchmark measured one `StereoFilter::process()` call on AMD Ryzen 9 5950X, GCC Release, 48 kHz stereo, 128 frames (2.666667 ms callback budget), 3,000 warm-up calls and 20,000 measured calls per profile. Percentages are measured processor-call time divided by the callback budget, not a vendor DSP meter.

| Profile | Native state | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
|---|---:|---:|---:|---:|---:|---:|---:|
| All-Pass Cascade, 1 stage | 39,256 B | 0.1568% | 0.1613% | 0.2798% | 0.4890% | 1.7265% | 0/20,000 |
| All-Pass Cascade, 12 stages | 39,256 B | 0.3788% | 0.3829% | 0.7155% | 0.9690% | 1.3695% | 0/20,000 |

The 12-stage profile's p95 was 10.21 µs, 0.3829% of one callback budget, versus 4.30 µs / 0.1613% at one stage. Both profiles stayed below the measured callback deadline in this run. Host timing varies and does not establish Android/Linux/Windows device performance, whole-chain load, or Fractal DSP usage. Focused native tests verify magnitude response, stage-dependent phase, bounds, fixed memory, and zero processing allocations. HeadlessChrome 151 Play/capture from the existing local Guitar-TECHS stereo DI verifies UI-to-WASM stage routing and distinct bounded output. Portable WASAPI tests verify the `--effect stereo-filter --stereo-filter-allpass-stages 1..12` path, shared-core output, fixed memory, and zero callback allocations; MinGW cross-build verifies Windows compilation. Physical Windows playback and human listening remain manual.
"""

CHECKLIST_SECTION = f"""{CHECKLIST_HEADING}

- [x] Verify the November 2026 Blocks Guide's All-Pass Order 1–12 stage range (printed p. 45 / PDF p. 46), the stated Gain-to-Feedback control role, and source-scope/firmware uncertainty. Do not infer exact FM9 Mark II Turbo applicability or installed firmware.
- [x] Add a project-authored 1–12 second-order biquad All-Pass Cascade to the existing Stereo Filter row at picker ID 96, default one stage. Preserve the legacy delay-based All-Pass and all existing picker membership. Map stage count only; do not claim Fractal Feedback, DSP, topology, or sound parity.
- [x] Verify native signal behavior/bounds/memory/allocation, browser/WASM local Guitar-TECHS DI Play/capture, portable Windows CLI and callback processing, and MinGW Windows compilation. Measure 1-stage p95 at 0.1613% and 12-stage p95 at 0.3829% of a 2.667 ms callback; both have 0/20,000 misses. Fixed native state is 39,256 B; the extra 288 B is fixed capacity, selected stage count adds no state, fixed latency is zero, and processing allocates nothing.
- [x] Published implementation/docs `5fb64656c93601832c949e6155cec8df025b2925` on verified `main`; this checkpoint records the research state and next LFO task, with a fresh fetch at zero ahead/behind.
- [ ] Human listening, exact Mark II Turbo applicability/installed firmware, physical Windows endpoint playback, and sustained Android/Linux/Windows target-device timing remain manual.
"""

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
        (ROW_TEST_OLD, ROW_TEST_NEW),
    ):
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


def desired_text(relative: Path, original: str) -> str:
    if relative == Path("EFFECTS_MATRIX.md"):
        return replace_row(original)
    marker, section = APPEND_SECTIONS[relative]
    if marker in original:
        if section not in original:
            raise ValueError(f"{relative} already contains {marker!r} with different content")
        return original
    return original.rstrip() + "\n\n" + section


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
