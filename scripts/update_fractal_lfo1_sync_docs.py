#!/usr/bin/env python3
"""Plan or apply the documentation updates for project LFO1 routing."""

from __future__ import annotations

import argparse
import difflib
import os
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CHORUS = "## Previous verified checkpoint — Fractal FM9-family Diatonic Harmony"
BRAND_ANCHOR = "### Chamber and large-space Reverb types (2026-12-08)"

LFO1_SECTION = """## Fractal FM9-family Chorus and Flanger LFO1 Sync — project shared phase source (2026-12-12)

The November 2026 Fractal Audio Blocks Guide describes Chorus Rate fully
counterclockwise as `LFO1 SYNC` (printed p. 25) and documents the same source
for Flanger Rate (printed p. 48). This is a shared oscillator/controller source,
not a tempo division. The FM9 Owner's Manual v3.x (2022-08-17), printed p. 87,
explains that ordinary Tempo sync does not align an LFO's phase to the Tempo
LED, MIDI song position, or other tempo-synced LFOs. It describes synchronizing
multiple LFOs by assigning the controller to Tempo and setting their Rate to
`LFO1 SYNC`. The November guide cover names FM9, while the current FM9 Downloads
page describes the linked guide as covering Axe-Fx III/FM3 and lists firmware
v12.0 for FM9 Original/Turbo, not Mark II Turbo separately. Exact applicability
to the Mark II Turbo candidate and installed firmware remain unknown. Sources:
[November 2026 Blocks Guide, Chorus p. 25 and Flanger p. 48](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf),
[FM9 Owner's Manual v3.x, p. 87](https://www.fractalaudio.com/downloads/manuals/FM9/FM9-Owners-Manual.pdf),
[FM9 Downloads](https://www.fractalaudio.com/fm9-downloads/).

TabletFX adds one project-authored phase/rate controller to the existing
`RealtimeEffectChain`; its project rate range is 0.05–8 Hz and its default is
0.8 Hz. The default-off route is available on existing Chorus ID 16 and Manual
Through-Zero Flanger ID 81. Chorus Tempo/quarter-note sync remains independent.
On ID 81 the route affects Auto and Off LFO motion; Manual mode remains static.
Both effects retain their own waveform, stereo phase/offset, depth, and audio
path. The shared clock advances across blocks and bypassed stages and resets
with the chain. Separate chains do not share phase. This project route does not
follow Fractal's controller, tempo LED, MIDI song position, or external clock,
and it does not add a preset-wide effect assignment or phase-recall feature.
It adds no picker row or active-model-count change.

The project regression routes a common phase/rate block through the native
chain, both C++ effects, the browser/WASM chain, and the Windows WASAPI host.
On the existing local Guitar-TECHS DI, HeadlessChrome 151 Play measured RMS
output differences of 0.033199 (Chorus) and 0.028211 (Manual TZF) between 0.8
and 3 Hz shared-rate captures. The comparisons show routing changes audio; they
are not aligned quality or Fractal-parity measurements. The Windows processor
test confirms that route-off is bit-identical at global rates 0.05 and 8 Hz,
while route-on responds to the shared rate, with zero callback allocations.
Native allocation, memory, desktop callback CPU, browser state, and existing
through-zero path-delay limits are recorded in `LATENCY_AND_QUALITY.md`. No
Fractal settings, controller behavior, DSP percentage, algorithm, or sound
parity is claimed.

"""

LATENCY_SECTION = """\n## Fractal FM9-family Chorus / Through-Zero Flanger shared LFO1 routing (2026-12-12)

`make -s bench-lfo1-sync` measures two existing processors (Chorus ID 16 and
Manual Through-Zero Flanger ID 81) on an AMD Ryzen 9 5950X Linux Release build,
48 kHz stereo, 128-frame callbacks, with 3,000 warm-up and 20,000 measured
calls per profile. It reports wall and CPU time as shares of a 2.6667 ms
callback; this is a native host processor-chain measurement, not a Fractal DSP
meter or target-device estimate. Three interleaved runs were made while the
host had other CPU activity; the table gives the median of each run's
percentiles and the observed p95 range:

| Profile | p50 | p95 (range) | p99 | p99.9 | max | CPU p95 | Wall/CPU deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct local rates | 0.3964% | 0.6135% (0.5884–1.1569%) | 0.8603% | 3.9383% | 26.4918% | 0.5625% | 0 / 0 |
| Chain, local rates | 0.5344% | 1.0823% (0.8779–1.1730%) | 1.3875% | 5.7515% | 37.7084% | 0.9375% | 0 / 0 |
| Chain, both routed to LFO1 | 0.3750% | 0.6060% (0.5891–0.9657%) | 0.8434% | 2.2497% | 9.6381% | 0.5625% | 0 / 0 |

The three-run p95 ordering varies by scheduler load, so these results do not
establish a stable incremental CPU cost. All profiles had zero deadline misses
and zero processing allocations. The routed run used a single 0.8 Hz controller
with 16 B native controller state and a 152 B chain object. At 48 kHz stereo,
the two native effect objects and their existing delay storage total 50,624 B
(Chorus 34,864 B; Manual TZF 15,760 B); the browser reports 34,836 B for Chorus
and 15,720 B for Manual TZF under its per-effect accounting. WASM whole-chain
memory includes the controller but is reported at chain scope. The shared route
adds no delay ring or fixed latency. Manual TZF retains its existing path delay
of up to 384 frames at the default 8 ms maximum or 960 frames at 20 ms/48 kHz.
The Windows callback regression reports zero allocations and confirms rate
response, but physical Windows playback and Android/Linux/Windows device timing
remain untested. These figures do not predict pedal DSP use or sound parity.

"""


def transform(path: str, text: str) -> str:
    if path == "brand/FRACTAL.md":
        if LFO1_SECTION.strip() in text:
            return text
        if text.count(BRAND_ANCHOR) != 1:
            raise ValueError(f"expected one insertion point in {path}")
        return text.replace(BRAND_ANCHOR, LFO1_SECTION + BRAND_ANCHOR, 1)

    if path == "FLAGSHIP_EFFECT_COMPARISON.md":
        if LFO1_SECTION.strip() in text:
            return text
        replacements = (
            (
                "that controller source is not a tempo division and remains unimplemented here.",
                "that controller source is distinct from a tempo division. It was not yet exposed by the project at this 2026-11-26 checkpoint; the later project route is recorded below.",
            ),
            (
                "Free mode maps to Fractal's documented `NONE` role, but the project adds no other divisions, phase reset/lock, or `LFO1 SYNC`.",
                "Free mode maps to Fractal's documented `NONE` role. That 2026-11-26 implementation added no other divisions or phase reset/recall; the later internal project LFO1 route is recorded below and does not follow Fractal or MIDI clock.",
            ),
            (
                "The separate `LFO1 SYNC` source, phase lock, and other divisions are not implemented.",
                "This 2026-11-26 record predates the separate project shared-phase LFO1 route below; Fractal/MIDI phase lock and additional tempo divisions remain unavailable.",
            ),
        )
        for old, new in replacements:
            suffix = new[len(old):].strip() if new.startswith(old) else ""
            repeated = old + " " + suffix + " " + suffix if suffix else ""
            single = old + " " + suffix if suffix else ""
            while repeated and repeated in text:
                text = text.replace(repeated, single, 1)
            if new in text or (suffix and suffix in text):
                continue
            if text.count(old) != 1:
                raise ValueError(f"expected one replacement in {path}: {old[:70]!r}")
            text = text.replace(old, new, 1)
        if text.count(CHORUS) != 1:
            raise ValueError(f"expected one comparison insertion point in {path}")
        return text.replace(CHORUS, LFO1_SECTION + CHORUS, 1)

    if path == "EFFECTS_MATRIX.md":
        replacements = (
            (
                "Project-authored wet Phase Reverse is None/Left/Right/Both (None default); Right is ignored for mono.",
                "Project-authored wet Phase Reverse is None/Left/Right/Both (None default); Right is ignored for mono. The project also offers an Off-by-default shared LFO1 phase/rate route on Chorus ID 16 and Through-Zero Flanger ID 81 (project rate 0.05–8 Hz, 0.8 Hz default); it remains separate from Chorus Tempo sync.",
            ),
            (
                "The project exposes the same Off/Low/Medium/High Auto Depth profile map as generic Flanger ID 17, default Off, only while this ID 81 effect is in Auto mode.",
                "The project exposes the same Off/Low/Medium/High Auto Depth profile map as generic Flanger ID 17, default Off, only while this ID 81 effect is in Auto mode. Its optional shared project LFO1 route follows the chain phase/rate in Auto and Off; Manual mode remains static, and each effect keeps its own waveform/phase offsets.",
            ),
            (
                "no other division, phase alignment, or LFO1 controller route is implemented.",
                "this 2026-11-26 snapshot predates the separately documented project shared-phase route for Chorus ID 16 and Manual Through-Zero Flanger ID 81. The route does not follow Fractal/MIDI clock or add phase recall.",
            ),
        )
        for old, new in replacements:
            suffix = new[len(old):].strip() if new.startswith(old) else ""
            repeated = old + " " + suffix + " " + suffix if suffix else ""
            single = old + " " + suffix if suffix else ""
            while repeated and repeated in text:
                text = text.replace(repeated, single, 1)
            if new in text or (suffix and suffix in text):
                continue
            if text.count(old) != 1:
                raise ValueError(f"expected one matrix replacement in {path}: {old[:70]!r}")
            text = text.replace(old, new, 1)
        if LFO1_SECTION.strip() in text:
            return text
        anchor = "## Remaining evidence"
        if text.count(anchor) != 1:
            raise ValueError(f"expected one Matrix insertion point in {path}")
        return text.replace(anchor, LFO1_SECTION + anchor, 1)

    if path == "LATENCY_AND_QUALITY.md":
        if LATENCY_SECTION.strip() in text:
            return text.rstrip() + "\n"
        old = "Its separate `LFO1 SYNC` control is not implemented."
        new = (
            "At this 2026-11-26 checkpoint the separate `LFO1 SYNC` control was "
            "not implemented; the project shared-phase route is measured below."
        )
        if text.count(old) == 1:
            text = text.replace(old, new, 1)
        elif new not in text:
            raise ValueError(f"expected one dated Chorus note in {path}")
        return text.rstrip() + "\n\n" + LATENCY_SECTION.strip() + "\n"

    if path == "RESEARCH.md":
        old = (
            "Free mode corresponds to Fractal's documented `NONE` role, but only "
            "this quarter-note choice is implemented. `LFO1 SYNC`, tempo phase "
            "alignment, other divisions, Fractal ranges/settings/DSP, and sound "
            "parity are not claimed."
        )
        new = (
            "Free mode corresponds to Fractal's documented `NONE` role. As of "
            "this 2026-11-26 checkpoint, only the quarter-note choice was "
            "implemented. The later project shared-phase route is recorded in "
            "the 2026-12-12 capability checkpoint; Fractal/MIDI clock following, "
            "phase recall, other divisions, Fractal ranges/settings/DSP, and "
            "sound parity are not claimed."
        )
        if text.count(old) == 1:
            text = text.replace(old, new, 1)
        elif new not in text:
            raise ValueError(f"expected one historical implementation note in {path}")
        return text

    if path == "IMPLEMENTATION_CHECKLIST.md":
        section = """\

## Fractal FM9-family Chorus and Manual TZF shared LFO1 routing (2026-12-12)

- [x] 2026-12-12 10:50 (0:15) Verified the November 2026 Fractal Blocks Guide (Chorus p. 25 / Flanger p. 48), FM9 v3.x manual p. 87, and current downloads/firmware scope. Implemented the project chain phase/rate source (0.05–8 Hz, 0.8 Hz default), opt-in on existing Chorus ID 16 and Manual TZF ID 81, with Tempo independence and static TZF Manual mode. `make -s test` passes 171/171 CTests, 13 fixture checks, and six descriptor checks; browser local Guitar-TECHS Play passes 17 captures (0.033199/0.028211 RMS deltas); `make -s test-windows-host` passes 2/2, MinGW builds, and the 3-run benchmark reports zero misses/allocations and no added fixed latency. CPU/memory limits and source uncertainty are in `LATENCY_AND_QUALITY.md`.
- [ ] Publish the reviewed implementation and documentation commit on verified upstream `main`, record `research-state.json` against that commit, publish the ledger update, and verify the remote at zero ahead/behind.
- [ ] Manual listening, physical Fractal comparison, exact FM9 Mark II Turbo/installed firmware applicability, physical Windows playback, and sustained Android/Linux/Windows device timing remain open. Do not claim vendor DSP, settings, or sound parity.

"""
        heading = "## Fractal FM9-family Chorus and Manual TZF shared LFO1 routing (2026-12-12)"
        if heading in text:
            return text[:text.index(heading)].rstrip() + "\n\n" + section.strip() + "\n"
        return text.rstrip() + "\n\n" + section.strip() + "\n"

    raise ValueError(f"unexpected documentation path: {path}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply"))
    mode = parser.parse_args().mode
    updates: dict[str, tuple[str, str]] = {}
    for relative in (
        "brand/FRACTAL.md",
        "FLAGSHIP_EFFECT_COMPARISON.md",
        "EFFECTS_MATRIX.md",
        "LATENCY_AND_QUALITY.md",
        "RESEARCH.md",
        "IMPLEMENTATION_CHECKLIST.md",
    ):
        path = ROOT / relative
        old = path.read_text(encoding="utf-8")
        new = transform(relative, old)
        updates[relative] = (old, new)

    if mode == "plan":
        for relative, (old, new) in updates.items():
            if old == new:
                print(f"No change: {relative}")
                continue
            print(f"--- {relative}")
            print("".join(difflib.unified_diff(
                old.splitlines(keepends=True),
                new.splitlines(keepends=True),
                fromfile=f"a/{relative}",
                tofile=f"b/{relative}",
            )), end="")
        return 0

    for relative, (old, new) in updates.items():
        if old == new:
            print(f"Already current: {relative}")
            continue
        path = ROOT / relative
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=f".{path.name}.", suffix=".tmp", delete=False,
        ) as temporary:
            temporary.write(new)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, path)
        print(f"Updated: {relative}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
