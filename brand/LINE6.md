# Line 6

### Helix Stadium reverb controls and tail scope (REV-17, 2026-12-08)

The current [Stadium Effects manual](https://manuals.line6.com/en/helix-stadium/live/the-blocks)
defines common effect controls including Mix, Decay, Predelay, Low Cut,
High Cut, Bypass, and Trails, but explicitly does not provide a per-model
parameter matrix. It directs users to inspect the selected model's controls.
No Stadium reverb-specific numeric ranges or per-model availability for these
controls were established. The manual's Trails description covers block
bypass and snapshot changes; preset-change reverb spillover is not established
by the sources checked. Damping is not listed as a common control.

The [Stadium model catalogue](https://line6.com/helix-stadium-models/) lists 25
reverb models. The online manual identifies Stadium XL as sharing Stadium's
Amp/Cab/Effect blocks. Manual revision labels identify v1.4 / Rev. E, while
hardware release notes list v1.4.2 dated 2026-10-27; exact manual applicability
to that release and the installed firmware remain unknown. Older Helix/HX
control tables are not transferred to Stadium models.

## HX Effects

### Polyphonic and high-DSP block limit

The HX Effects Owner's Manual Rev D applies to firmware 3.80. It groups
Feedbacker, Poly Sustain, Poly Detune, Poly Pitch, Poly Wham, Poly Capo, and
12 String under a **one-per-path** limit. This is a path limit, not a one-per-
preset limit. The manual separately documents a single looper block. These
hardware limits describe HX Effects and must not be transferred to Helix
Stadium XL.

Source: [HX Effects 3.80 Owner's Manual, Rev D](https://line6.com/data/6/0a00051afdbe673ccc8bdcf2d/application/pdf/HX%20Effects%203.80%20Owner%27s%20Manual%20-%20English%20.pdf),
pp. 39–40.

## Helix Stadium XL

### Mutant Filter hardware vs Native scope (v1.5 source refresh, 2026-12-24)

The current [Helix Stadium model catalogue](https://line6.com/helix-stadium-models/)
still lists Mutant Filter in Mono and Stereo variants, based on the Musitronics
Mu-Tron III, first appearing in firmware 1.0. The [Stadium Owner's Manual
v1.5](https://manuals.line6.com/en/helix-stadium/v1.5) identifies firmware
version 1.5; its [Effects page](https://manuals.line6.com/en/helix-stadium/v1.5/effect-blocks)
has category-level descriptions and common controls, but no Mutant Filter
parameter table. Its common Sidechain entry is for Dynamics models except
Feedbacker and does not name Mutant Filter.

The separate [Helix Stadium Native v1.5 Effects manual](https://manuals.line6.com/helix-stadium-native/v1.5/effect-blocks)
explicitly gives Mutant Filter, Mystery Filter, and Autofilter a Sidechain
On/Off control for DAW audio, aux, or bus routing. This is plugin-specific
evidence and does not establish a hardware control. The [Stadium 1.5 release
notes](https://kb.line6.com/helix-stadium-1-5-release-notes), released
2026-12-15, name Reel Distorted and Brit Viceroy as new effects and do not
mention a Mutant Filter change. The current sources still provide no exact
hardware control table, numeric ranges/defaults, DSP cost, or latency; installed
firmware on any device is unknown. Mu-Tron III controls and Native Sidechain
behavior must not be copied into the Stadium hardware specification. The
existing project-authored Mutant Filter role remains separate from vendor
settings or sound parity.

### Global TAP modulation reset — Chorus coverage (2026-12-15)

The live Helix Stadium Effects manual selector reads `v1.4 Rev D / v1.3 Rev B / v1.2`. Its common Speed/Rate entry says one TAP press resets modulation in LFO-based effects and gives tremolos and rotary speakers as examples. The manual also lists Chorus in the Modulation category, but does not explicitly name Chorus as a TAP target or specify its reset phase. It publishes no phase angle or numeric setting, and installed firmware is unknown. [Effects manual, Common Effect Parameters](https://manuals.line6.com/en/helix-stadium/live/effect-blocks)

TabletFX now routes its global TAP action to the existing Chorus at Modulation picker ID 16. The project hook starts its local LFO at 0° and preserves delay/filter history, controls, and active smoothing ramps. This local oscillator reset is separate from Chorus's shared LFO1 synchronization. It does not measure tempo or change the rate, and it adds no Chorus DSP state or per-sample work. The Windows host carries the request in a lock-free atomic control flag. These are project choices, not evidence of Stadium phase, DSP, or sound parity.

### Windows live-host phase-reset routes (2026-12-15)

The Windows WASAPI single-effect host maps M to a callback-boundary, phase-only reset for Chorus, Flanger, Manual Through-Zero Flanger, Step Tremolo, Stereo Harmonic Tremolo, Tone Master Tube Bias Tremolo, Barber Pole Phaser, and XR1 Wow Flutter. This reuses existing effect processors and IDs; it adds no picker row, effect buffer, effect state, or fixed latency. Supported routes perform one lock-free request-flag load per callback and exchange the flag only when a reset is pending; there is no callback allocation or per-sample reset work. Flanger retains its delay history, and Step Tremolo retains its current gain and uses its existing transition ramp when the reset selects a different step. Rotary is a documented TAP example but has no Windows WASAPI route in this project, so it is not included. This host command is separate from tap-tempo and does not prove that Stadium offers the same per-model behavior or phase. The manual selector revision and installed firmware remain as recorded above.

### Shimmer and octave-down pitch evidence (REV-10, 2026-12-08)

The current Helix Stadium catalogue lists Mono and Stereo **Shimmer** models,
but the live Effects manual provides no Shimmer-specific direction, interval,
or control table. Its shared Reverb controls are documented only where a
particular model supports them. The Stadium sources therefore do not establish
that Stadium Shimmer offers octave-down operation.

The separate legacy Helix/HX 3.15 release notes document a **Shimmer Pitch**
effect with Pitch 1 and Pitch 2 choices including Octave Down, plus Intensity,
Feedback, Pitch Blend, Decay, Predelay, Size, Damping, Diffusion, Motion,
Low/High Cut, Level, and Trails where supported. This is family-level 3.15
documentation and is not a Stadium XL control specification or proof of the
same implementation on current firmware. Stadium firmware installed on a
particular unit remains unknown. No manufacturer DSP or algorithm latency
figure was found for Shimmer.

Sources: [Helix Stadium model catalogue](https://line6.com/helix-stadium-models/)
and [Stadium Effects manual](https://manuals.line6.com/en/helix-stadium/live/effect-blocks),
checked 2026-12-08; [Helix 3.15 release notes](https://kb.line6.com/helix-3-15-release-notes),
legacy family evidence only.

### Dynamic Ambience and early/late reflections (2026-12-08)

The official Helix Stadium model catalogue lists **Dynamic Ambience** as a
Mono/Stereo Line 6 Original with initial appearance 1.0. The current online
Stadium Effects manual describes the Reverb category and common block-level
controls, including Decay, Predelay, Mix, Level, and Trails, but gives no
Dynamic Ambience-specific parameter table or early/late-reflection control.
No Stadium-specific DSP or latency figure was found.

Legacy Helix-family software documentation describes a Dynamic Ambience
**Shape** control that blends Early and Late reflections and a Room Size
selection, but that documentation does not establish the same controls or
behavior for Helix Stadium XL. Keep those family-level controls unverified for
Stadium; do not copy them into its specification.

Sources: [Helix Stadium model catalogue](https://line6.com/helix-stadium-models/) — checked 2026-12-08; [Helix Stadium Effects manual](https://manuals.line6.com/en/helix-stadium/rev-d-v1.3/effect-blocks) — checked 2026-12-08; [Helix-family Dynamic Ambience documentation](https://line6.com/software/index.html?hardware=Helix&locale=en_US&name=All&submit_form=set) — legacy-family evidence only.

### Chamber Reverb availability and source limits (2026-12-08)

The official Helix Stadium model catalogue lists **Chamber** under Reverb as
a Legacy Line 6 Original, first appearing in 1.0. The online Effects manual
includes Chamber among its Reverb ambience families and provides shared
block-level Reverb parameter guidance, but the checked manual does not give a
Chamber-specific algorithm/control table, numeric bounds/defaults, DSP cost,
or latency. The category-level text and model list do not establish which
shared controls apply to every Chamber instance.

The older Line 6 M5/M9/M13 FX Parameters manual, Rev. B, has a Chamber row
with Decay, Pre-Delay, Tone, and Mix. Its shared M9/M13 Reverb documentation
gives a 20–200 ms Pre-Delay range. These are legacy-family facts only; they do
not prove Stadium uses identical parameters, limits, DSP, or behavior. The
online manual's revision labels are inconsistent in the checked pages and
installed Stadium firmware is unknown.

TabletFX's Chamber Reverb at Reverb picker ID 156 is project-authored role
coverage, not a Line 6 model implementation or sound match. Its four-line
network, early taps, settings, CPU, memory, and latency are project choices.

Sources: [Stadium model catalogue](https://line6.com/helix-stadium-models/) — checked 2026-12-08; [live Effects manual](https://manuals.line6.com/en/helix-stadium/live/effect-blocks) — checked 2026-12-08; [M5/M9/M13 FX Parameters, Rev. B](https://line6.com/data/6/0a060b316ac34f0593fabe278/application/pdf/M13/M9/M5%20FX%20Parameters%20-%20English%20%28%20Rev%20B%20%29.pdf) — printed pp. 5-1–5-2.

### Spring reverb models (2026-12-08)

The current Helix Stadium model catalogue lists `Hot Springs` as a Mono/Stereo
Line 6 Original (first appearance 1.0), plus the legacy `’63 Spring` and
`Spring` entries. The current online Effects manual gives shared Reverb
parameter guidance, but no spring-model-specific control table or numeric
bounds/defaults. The model list confirms names/category/origin only. The
manual's live revision labels are inconsistent (`v1.4 Rev D` selector and a
`Rev. E / firmware v1.4.1` footer); the hardware page lists v1.4.2 dated
2026-10-27. Installed firmware remains unknown.

TabletFX's generic spring-style processor now offers project-authored spring
count, tank-routing, and scattering controls. Those roles were inspired by
the cross-model source audit; no Line 6 parameter, algorithm, DSP, latency, or
sound parity is claimed.

Sources: [Helix Stadium model catalogue](https://line6.com/helix-stadium-models/) — checked 2026-12-08; [Effects manual](https://manuals.line6.com/en/helix-stadium/live/effect-blocks) — live documentation; [hardware v1.4 release notes](https://kb.line6.com/helix-stadium-1-4-release-notes).

### Tesselator — Delay

The current Stadium model catalogue lists Tesselator as a Mono/Stereo Line 6
Original first appearing in firmware 1.0. The catalogue does not establish
which firmware is installed on any particular unit.

The current online Stadium manual has inconsistent revision labels: its
selector names `v1.4 Rev D`, the cover says firmware v1.4, and the footer says
`Rev. E - Firmware v1.4.1`. The checked effect-block page provides category-
level descriptions but no Tesselator-specific controls or parameter table.
Line 6's hardware release notes identify v1.4.2 as released 2026-10-27 and do
not list a Tesselator-specific change. Keep these labels as a discrepancy; do
not infer that they identify the same firmware revision.

The older Helix 3.15 release notes describe a Tesselator family implementation
on Helix/HX products. It captures audio played before activation, starts
bypassed, and belongs to Delay; the notes say multiple instances can be used
subject to available path/DSP resources. This family-level material predates
Stadium and is not proof of Stadium XL's exact current controls or behavior.

| Control | Documented behavior in Helix 3.15 notes | Published numeric information |
| --- | --- | --- |
| First / Last | Start and end values for the evolving sequence; milliseconds or note values | No numeric limits/defaults given |
| Steps | Number of steps in the sequence | 1–50 |
| Direction | Forward, Reverse, or alternating forward/reverse | No default stated |
| Boomerang | Off repeats the final step; On alternates through the sequence in both directions | No numeric range or default stated |
| Operation | Normal mixes dry and effect, Mute All silences the full path, Dry Kill removes dry audio | Normal is the documented default |
| Ramp / Speed / Pitch | Speed ramps playback rate; Pitch ramps semitone shift | Speed 0–200%; Pitch −12…+12 semitones; Speed is the Ramp default |
| HP Filter / LP Filter | Morphs high-pass and low-pass targets toward the final step | No numeric limits/defaults given |
| FX Level / Level | Effect output and block output levels | No numeric limits/defaults given |

The legacy notes describe playback-speed changes as changing pitch; that
behavior is not a pitch-preserving shifter. They do not establish Stadium
latency, DSP cost, buffering, tails, or sound parity.

TabletFX has a separate **Tesselator Delay · project-authored** row at picker
ID 140 / display 141 under Delay, disabled by default. Its controls, ranges,
defaults, capture buffer, and processing are project choices; no Line 6 DSP,
setting, latency, or sound parity is claimed. The comparison and checklist
record the current evidence and remaining device/listening checks.

The existing effect is also available through the Windows WASAPI host as
`--effect tesselator-delay`. On startup it passes the live signal while
continuously pre-rolling the existing preallocated stereo history; hold Space
to play the captured sequence, and release to return to live input. The host
checks Space on a 5 ms control-loop cadence. Its startup options expose the
existing project controls for capture interval, step count/direction,
boomerang, speed or varispeed pitch ramp, filters, levels, operation, and
transition. Project defaults start in bypass with First/Last at 250 ms, one
forward step, boomerang off, normal-speed ramp, filters wide open, Normal
operation, and a 5 ms crossfade. The trigger and parameter choices do not
establish current Stadium control parity. The route reuses the existing DSP;
physical Windows playback and human listening remain unverified.

Sources:

- [Helix 3.15 Release Notes](https://kb.line6.com/helix-3-15-release-notes) — legacy family-level Tesselator behavior and controls.
- [Helix Stadium Model Catalogue](https://line6.com/helix-stadium-models/) — Mono/Stereo, model origin, and first appearance.
- [Current Helix Stadium Effects Manual](https://manuals.line6.com/en/helix-stadium/live/effect-blocks) — current category-level documentation; no Tesselator-specific table.
- [Helix Stadium 1.4 Release Notes](https://kb.line6.com/helix-stadium-1-4-release-notes) — hardware v1.4.2 date and listed changes.
### Dynamics Sidechain (2026-12-12)

The live [Helix Stadium Effects manual](https://manuals.line6.com/en/helix-stadium/live/effect-blocks)
selector shows v1.4 Rev D / v1.3 Rev B / v1.2. Its shared Dynamics parameter
table offers Sidechain for all Dynamics models except Feedbacker. Off (the
default) uses the block input; examples of alternate input levels include
Instrument, Mic, Return, USB, and S/PDIF. The manual does not give the complete
source list or numeric ranges. The [Inputs and Outputs manual](https://manuals.line6.com/en/helix-stadium/live/input-output-and-mix-blocks)
documents separate Instrument 1/2 inputs on Stadium XL, Mic and S/PDIF inputs,
and FX Returns. The current hardware [v1.4 release notes](https://kb.line6.com/helix-stadium-1-4-release-notes)
list v1.4.2 dated 2026-10-27 without a Sidechain-specific note; installed
firmware remains unknown.

TabletFX extends the project-authored Studio Compressor at Dynamics ID 6 with
an optional **External synchronized stereo input** source, while preserving
Block Input as the default and the existing Pre-effect Dry Chain source. This
project mapping consumes one synchronized stereo stream: Left is mono program
audio, right is the detector, and the left program is duplicated to stereo
output. It does not select Stadium's Instrument/Mic/Return/USB/S/PDIF hardware
buses, synchronize independent devices, route other Dynamics effects, or claim
Line 6 controls/DSP/sound parity. In the Windows WASAPI host it requires stereo
capture; mono capture is rejected. In browser/WASM it uses the right channel of
the stereo local input buffer. Manual listening and hardware comparison remain
open.

The existing project-authored generic Pedal Compressor at Dynamics ID 5 also
has an optional synchronized stereo **External Right** detector route, with
Block Input still the default. Left supplies mono program audio and Right the
mono detector; the processed program is duplicated to stereo. This is a
project routing convention informed only by Line 6's category-level Dynamics
Sidechain description. It does not identify the effect with a Stadium model or
claim model-specific Line 6 controls, hardware-bus selection, DSP, or sound
parity. Effect state, callback cost, allocation, and fixed-latency results are
in `LATENCY_AND_QUALITY.md`; physical listening and Windows playback remain
open.

The same project-authored synchronized detector mapping is now available on
Fast Hard Gate at Dynamics ID 128. Block Input remains the default. In this
route the synchronized stereo input's Left channel carries mono program audio,
its Right channel supplies the mono detector, and the program is duplicated to
stereo output. The browser control and Windows host option expose only these two
project routes; the external route requires stereo capture. It does not select
the Stadium XL's separate hardware inputs or establish Line 6's full source
list, gate-specific threshold semantics, routing, or DSP. The gate-specific
latency, memory, and callback measurements are recorded in
`LATENCY_AND_QUALITY.md`.

### Noise Gate and the shared Dynamics Sidechain control (2026-12-12)

The current [Helix Stadium model catalogue](https://line6.com/helix-stadium-models/)
lists **Noise Gate Mono** and **Noise Gate Stereo** as Line 6 Original models,
first appearing in firmware 1.0. The current [Effects manual](https://manuals.line6.com/en/helix-stadium/live/effect-blocks)
documents a shared **Sidechain** setting for Dynamics models except
Feedbacker. It defaults to **Off**, which uses the block input, and gives
Instrument, Mic, Return, USB, and S/PDIF as examples of input sources. The
public manual does not provide a Noise Gate-specific parameter table or the
complete selector choices, routing, filtering, or model-specific behavior.
Its selector offers documentation labelled v1.4 Rev D, v1.3 Rev B, and v1.2;
hardware v1.4.2 release notes are dated 2026-10-27 and contain no specific
Noise Gate sidechain change. Installed device firmware is unknown.

TabletFX retains its existing linked peak Noise Gate at Dynamics picker ID 4,
disabled by default, and adds an optional project-authored synchronized stereo
detector route. **Block Input** remains the default. The project route treats
Left as mono program audio and Right as the mono detector, then duplicates the
processed program to stereo output; it requires synchronized stereo input and
is not Stadium's hardware input selector. Browser/WASM and the Windows live
host expose only Block Input and this stereo route. The focused local prerecorded
guitar browser test, native CTest, Windows processor test, and MinGW build
verify this implementation. Project controls and routing are not Line 6
settings, DSP, or sound parity. Human listening and physical-device checks
remain open; measured project memory, CPU, allocations, and latency are in
`LATENCY_AND_QUALITY.md`.

### Gate/Expander external detector route (2026-12-12)

The current [Helix Stadium Effects manual](https://manuals.line6.com/en/helix-stadium/live/effect-blocks)
selector identifies v1.4 Rev D and describes Sidechain as a common Dynamics
control for every model except Feedbacker. Off is the default block-input
source; Instrument, Mic, Return, USB, and S/PDIF are examples. The manual does
not publish the complete source list or model-specific ranges. This is
category-level evidence only; it does not establish controls or routing for
TabletFX's Gate/Expander, which remains a project-authored Fractal-informed
processor rather than a Line 6 model.

TabletFX now exposes a separate, optional **External Right** source for its
existing Gate/Expander at Dynamics ID 158 / display 159. With one synchronized
stereo input, Left is mono program audio and Right is the mono detector; the
processed Left program is duplicated to stereo output. **Block Input** remains
the default and retains the existing block-channel detector selection. The
external source reuses the effect's project detector type/filter/envelope/gain
path, with separate filter state. Browser/WASM and the Windows live host use
preallocated detector scratch; Windows rejects mono capture for this route.
This does not select the Stadium's Instrument/Mic/Return/USB/S/PDIF hardware
buses, synchronize separate devices, or claim Line 6 controls, routing, DSP, or
sound parity. Automated checks and project CPU/memory/latency results are
recorded in `LATENCY_AND_QUALITY.md`; human listening and physical-device
checks remain open.

### Optical-style Compressor detector route (2026-12-12)

The same category-level Sidechain documentation supports checking the existing
project-authored optical-style compressor at Dynamics ID 23. It now offers an
optional synchronized stereo **External Right** source that replaces only its
linked RMS detector; **Block Input** remains the default. The project route
checks frame/layout compatibility before changing audio or detector state,
keeps the external key out of the program output, sanitizes non-finite or
extreme key samples, and preserves the existing stereo-linked gain path. It
does not establish a Stadium optical compressor model or claim Line 6 controls,
routing, DSP, settings, or sound parity. Browser/WASM and Windows require the
project's synchronized stereo convention; mono Windows capture is rejected.
The browser and WASAPI paths reuse preallocated detector scratch. Native,
browser, portable-Windows, memory, CPU, and latency evidence is in
`LATENCY_AND_QUALITY.md`; human listening and physical-device checks remain
open.

### FET-style Compressor detector route (2026-12-12)

The same category-level Sidechain evidence was used to audit the existing
project-authored FET-style Compressor at Dynamics ID 24. Its optional
synchronized stereo **External Right** source replaces only the linked fast
peak detector; **Block Input** remains the default. Left carries mono program
audio and Right the mono detector, with processed program duplicated to stereo.
Invalid layouts are rejected before audio or state changes, and
non-finite/extreme key samples are sanitized. The current Stadium model list
does not identify this generic project effect as a Line 6 model. The shared
manual describes the category-level control, not this project's channel
convention, parameters, routing, DSP, or sound. Browser/WASM and Windows reuse
preallocated detector scratch; Windows rejects mono capture. Results and
remaining manual checks are in `LATENCY_AND_QUALITY.md`.

The [Stadium model catalogue](https://line6.com/helix-stadium-models/) lists
Auto Swell as a Mono/Stereo Dynamics model first appearing in firmware 1.0.
The shared Effects manual says Sidechain is offered for Dynamics models except
Feedbacker. Its explanation specifically names compressor/limiter/gate
thresholds, however, and gives no Autoswell-specific parameter table or
detector description. The project audit added an optional External Right key to
the existing project-authored Auto Swell at Dynamics ID 32 as a useful local
implementation of that broad category-level concept; whether the Stadium
Autoswell model uses its Sidechain field this way remains undocumented. Block
Input remains the default. One synchronized stereo stream carries mono program
on Left and the swell detector on Right; the program is duplicated to stereo
output. This is not evidence of Stadium model controls, hardware input wiring,
DSP, or sound behavior. Project state is 1,104 B native / 1,100 B active WASM;
the route reuses existing detector scratch without added effect state, process
allocation, or fixed latency. HeadlessChrome local-DI capture, Windows
processor tests, and measured CPU results are in `EFFECTS_MATRIX.md` and
`LATENCY_AND_QUALITY.md`; physical playback and listening remain open.

Sources rechecked 2026-12-13: the [Stadium Effects manual](https://manuals.line6.com/en/helix-stadium/live/effect-blocks), live selector v1.4 Rev D / v1.3 Rev B / v1.2; the [Stadium model list](https://line6.com/helix-stadium-models/), listing Mono/Stereo Autoswell from firmware 1.0; and [hardware v1.4 release notes](https://kb.line6.com/helix-stadium-1-4-release-notes), listing v1.4.2 dated 2026-10-27. The checked release notes have no Sidechain-specific entry; installed firmware is unknown.

## Helix Stadium — common Trails behavior

Rechecked 2026-12-21 against the official Helix Stadium Owner's Manual v1.5, Effects > Common Effect Parameters: **Trails Off** instantly mutes delay repeats or reverb decays when the block is bypassed; **Trails On** lets them fade naturally after bypass or when a different snapshot is selected. This common-parameter table gives no default and does not enumerate which individual effect models expose the parameter. Thus Simple Delay's model-specific Trails availability remains unverified; its presence in the model list is not proof that it has this control. Installed hardware firmware is unknown. [Helix Stadium Effects manual, v1.5](https://manuals.line6.com/en/helix-stadium/v1.5/effect-blocks)

Line 6’s current Stadium model list includes **Simple Delay**, with initial appearance **1.0**. That establishes its model availability, not its Trails applicability. [Helix Stadium model list](https://line6.com/helix-stadium-models/)

The Helix Stadium v1.5 release notes were published **2026-12-15**. They contain no Trails reference and do not resolve model-specific availability or defaults; this is a statement about the published notes, not a claim that no undocumented change occurred. Installed hardware firmware remains unknown. [Helix Stadium v1.5 release notes](https://kb.line6.com/helix-stadium-1-5-release-notes)

TabletFX already has project-authored bypass spillover on selected delay and reverb blocks, with several switches defaulting off. Its coverage is selective; this does not demonstrate a universal shared Trails setting or model parity with Stadium.

## Helix Stadium XL — effect coverage checkpoint (2026-12-02)

### Scope and current documentation

Line 6's current model catalogue lists effects for Stadium hardware and the full
Stadium Native plug-in; it notes that the Looper models work only on hardware.
Stadium XL and Stadium share effect blocks. This is a focused check of
documented model roles and existing TabletFX coverage, not a fresh audit of
every catalogue model. The online Effects manual is category-level for most
models and does not provide a complete per-model parameter inventory.

### Stadium v1.5 distortion additions — source audit (2026-12-24)

The Helix Stadium v1.5 release notes say the update was released on
2026-12-15 and the notes were published on 2026-12-18. The notes recommend
the release for Stadium XL, Stadium Floor, and Stadium Native. The live Blocks
manual is versioned v1.5 and says Stadium XL and Stadium use identical effect
blocks. This does not identify firmware installed on any device.

The release notes add two Distortion models. **Reel Distorted** is described
as Line 6 original tape-machine saturation/distortion, based on the drive
circuit of the Ben Adrian Cartographer Retro Reel Modulation. Its documented
controls are Saturation, Tape Speed, Texture, Low Cut, High Cut, and Level:
Saturation moves from warming toward distortion; Tape Speed changes the
emulation's filtering; Texture adjusts simulated NAB tape EQ and is inaudible
at zero Saturation; higher Low Cut settings increase the lo-fi effect; and
higher High Cut settings reproduce old-tape high-frequency rolloff. These
descriptions establish control roles, not numeric bounds, defaults, filter
topology, internal processing order, DSP cost, latency, or implementation
sound parity. Reel Distorted is distinct from TabletFX Tape Echo, which
colors delay repeats rather than applying a standalone drive stage.

**Brit Viceroy** is based on the Marshall Guv'nor distortion pedal. Its
documented roles are Gain, Diodes, Bass, Mid, Treble, Volume, and Level.
Diodes selects a clipping-diode type; the note describes original symmetric
hard clipping with red LEDs and a common modification using one silicon diode.
Volume controls post-distortion output and a low-pass effect that is strongest
around the middle of its range; Level adjusts block output without changing
tone. The source does not give numeric bounds/defaults, exact diode choices,
filter response, DSP cost, latency, or circuit/sound parity. This audit does
not infer Brit Viceroy coverage from unrelated existing distortion effects.

TabletFX now has a distinct **Reel Distorted · project-authored** Drive & fuzz
entry at stable picker ID 164 / display 165, disabled by default. It uses
Saturation 0.24, Tape Speed 0.55, Texture 0.40, Low Cut 0 Hz, High Cut 0%, and
Level 0 dB. Its 0–100% saturation/speed/texture controls, 0–300 Hz Low Cut,
0–100% High Cut amount, and −24…+12 dB Level are project choices, not Stadium
ranges. The implementation uses a rational soft clipper and fixed one-pole
filters with 5 ms ramps; it is not the Reel Distorted or Cartographer circuit
or DSP and makes no sound-parity claim. Native state is 152 B and active WASM
state is 144 B; fixed latency and processing allocations are zero. Focused
native, local Guitar-TECHS browser/WASM Play and scheduled on/off checks,
portable Windows host tests, MinGW build, and callback-budget benchmark pass.
The measured CPU share and transition metrics are in
`LATENCY_AND_QUALITY.md`. Physical listening and device timing remain manual.
TabletFX also adds a distinct **Brit Viceroy · project-authored drive** row at
stable picker ID 165 / display 166, disabled by default. Its project defaults
are Gain 45%, symmetric clipping, flat Bass/Mid/Treble, Volume 75%, and Level
0 dB. The project ranges are Gain 0–100%, each EQ band −12…+12 dB, Volume
0–100%, and Level −24…+12 dB. The project clipper uses symmetric thresholds
or project-authored asymmetric positive/negative thresholds. Three fixed
one-pole bands split at 180 Hz and 2.2 kHz. Volume applies output level and a
project low-pass response strongest at its midpoint; Level is a later
tone-neutral output trim. Controls ramp over 5 ms. These are project choices,
not published Stadium or Guv'nor ranges, exact diode options, circuit/DSP
topology, latency, or sound parity. Adding this picker row does not assert a
new active hardware-model membership. Human listening and device timing remain
manual.
Sources: [Helix Stadium v1.5 release notes](https://line6.jp/news/1300/),
[Helix Stadium v1.5 Blocks manual](https://manuals.line6.com/en/helix-stadium/v1.5/the-blocks),
and [Helix Stadium v1.5 Effects manual](https://manuals.line6.com/en/helix-stadium/v1.5/effect-blocks).

The live manual selector reads `v1.4 Rev D`; its cover identifies firmware
v1.4, while its footer identifies `Rev. E - Firmware v1.4.1`. Line 6's hardware
release page lists firmware v1.4.2, released 2026-10-27, with preset recall and
Showcase bug fixes; the separate Native v1.4.1 note is a plug-in fix. These
labels do not establish the firmware installed on any device.

### Stadium v1.4 additions with published control roles

The v1.4 release notes provide model-specific control descriptions for the
following six effects. The listed roles are represented in TabletFX by
project-authored processors; this is not Line 6 parameter, algorithm, DSP, or
sound parity. Line 6 does not publish numeric ranges or defaults for these
controls in the checked release notes, except Dimension W Mix (0–100%).

| Stadium model and category | Documented control roles | TabletFX coverage and remaining qualification |
| --- | --- | --- |
| Mercator Dist — Distortion | Drive, Drive 2, Bass, Mid, Treble, Bright 1/2, Level | Three-Stage Distortion in Drive & fuzz exposes these roles. Its clipping, EQ, values, and DSP are project choices. |
| Rock Box Dist — Distortion | Drive, Tone, Level | Separate project-authored Rock Box Dist entry exposes these roles; no circuit or sound match is claimed. |
| Rock Box Boost — Distortion | Boost, Level | Separate project-authored Rock Box Boost entry exposes these roles; no circuit or sound match is claimed. |
| PortaBox 424 — Distortion | Gain 1, Gain 2, Bass, Treble, Level | Porta Preamp in Amp / preamp exposes these roles. This is a category mismatch with Stadium's Distortion listing; the separate two-stage distortion entry is also project-authored and is not the JHS/Tascam circuit. |
| Essex Vibe — Modulation | Rate, Depth, Trem, Stages (1 or 2), stereo-only Spread, Level | Project-authored Essex Vibe in Modulation covers the roles; its all-pass/tremolo network and numeric controls are local choices. |
| Dimension W — Modulation | Version C/D, individual or paired Mode, Mix, Level | The project-authored Dimension W control analogue is exposed in the Modulation picker at stable ID 47. Its defaults and paired-mode profiles are project choices; they do not prove simultaneous circuits or Dimension W DSP/sound parity. |

The catalogue also identifies 3 Note Generator and 4 OSC Generator as sources
that make sound without an instrument input and are off by default on Stadium.
TabletFX has a separate project-authored four-oscillator Synth source; Line 6
does not publish that model's parameter table, oscillator behavior, ranges,
DSP cost, or latency. Do not treat it as a guitar tracker or MIDI input.

### Stadium synth, reverb, and looper source recheck — 2026-12-13

The live [Effects manual](https://manuals.line6.com/en/helix-stadium/live/effect-blocks)
selector offers v1.4 Rev D, v1.3 Rev B, and v1.2. It says that documenting the
individual parameters for all effect models would take numerous pages, gives
common parameter roles, and directs users to inspect parameter descriptions in
Home > Edit. Those shared roles do not identify a control's presence or numeric
settings on a specific model. The release-notes page separately lists Stadium
hardware v1.4.2 (2026-10-27), hardware v1.4.1 (2026-10-20), and Native v1.4.1
(2026-10-29); none establishes firmware installed on a particular unit.

The [model catalogue](https://line6.com/helix-stadium-models/) lists `3 OSC
Synth` as Stereo, a Line 6 Original first appearing in v1.0. It separately lists
`3 Note Generator` and `4 OSC Generator` as Mono/Stereo models and explicitly
marks only those two generators as producing sound without an instrument input
and defaulting off. The August 17, 2026 [Line 6 drone tutorial](https://blog.line6.com/2026/08/17/perfect-practice-with-helix-stadium-part-2-creating-drones-and-harmony-beds/)
demonstrates Input None, oscillator shape, per-voice note/octave/level, and
snapshot assignments for `3 Note Generator`; it is an example workflow, not a
full parameter table for that generator or `3 OSC Synth`.

The [v1.4 release notes](https://kb.line6.com/helix-stadium-1-4-release-notes)
name `3 OSC Synth`'s `FltPreset` parameter in a bug note: it could become locked
to value 4. This establishes a parameter name and an observed failure value
only. The source does not define its meaning, choices, valid range, default,
input-note tracking, polyphony, DSP cost, or latency. Do not infer these from
the model name, the two generators, or other Helix synths. No additional
Stadium synth processor or picker entry is justified by the checked evidence.

For Reverb, the live Effects manual gives shared roles such as Speed/Rate,
Decay, Predelay, Mix, Level, cuts, and Trails; it does not supply per-model
control tables, numeric settings, full algorithm descriptions, DSP use, or
latency for the named Stadium reverbs. Existing TabletFX mappings remain
project-authored control-role coverage, not Stadium settings or parity.

The live [Looper manual](https://manuals.line6.com/en/helix-stadium/live/looper-block)
documents Deluxe, 1 Switch, and Shuffling Loopers in mono/stereo and one Looper
block per preset. At full speed Deluxe and 1 Switch allow 120 seconds mono or
60 seconds stereo; Shuffling allows 60 seconds mono or 30 seconds stereo.
Deluxe and 1 Switch double those durations at half speed; Shuffling has no
half-speed mode. Loops are cleared at power-off and persist across presets only
when the next preset uses the same Looper type, mono/stereo mode, and path. The
manual lists Playback, Overdub, Low Cut, and High Cut for Deluxe/1 Switch, and
the additional Shuffling sequence/slice controls; many numeric bounds and
defaults remain unspecified. The model catalogue says Looper models function
only on Helix Stadium Family devices, so Native alone cannot verify their
physical behavior. Existing project comparison and checklist entries retain
these control names, capacity limits, and project-specific choices.

This source recheck found no new Stadium processor parameters to implement.
Exact `3 OSC Synth` controls and behavior, device firmware, Stadium hardware
playback, and human listening remain unverified.

### Stadium Shuffling Looper — Windows live-host route (2026-12-15)

The existing project-authored Shuffling Looper at Loop & performance ID 65 is
now available through the Windows WASAPI live host. This adds no picker row or
active-model membership. It is disabled by default. The host maps R to Record,
E to Finish recording + Play, P to Play, Z to Randomize, S to Stop, and C to
Clear. These explicit project controls do not reproduce Stadium's
single-switch press/double-press/hold gestures.

The route exposes the project's existing slice, sequence, probability,
smoothing, drift, playback, cutoff, interval, quantization, and tempo options.
Its defaults and bounds are project-authored. The selected four-second stereo
loop is allocated before callbacks, callback commands use one lock-free command
slot, the supported sample-rate ceiling is 96 kHz, and processing callbacks
allocate nothing. At 48 kHz stereo the effect state is 1,537,488 B and its
algorithmic latency is zero frames. Three Linux-hosted WASAPI-processor runs
measured active p95 at 0.0776%, 0.1823%, and 0.0814% of a 2.667 ms callback
budget; the median was 0.0814%, with a 0.0551% median increment over the
peak-limiter baseline. The higher run is retained as a load-sensitive outlier.
These desktop processor timings do not predict a physical Windows endpoint or
Stadium DSP cost.

The focused regression uses the existing prerecorded Guitar-TECHS DI fixture
and covers parser limits, sample-rate rejection, recording, sliced playback,
randomize, stop, replay, clear, memory, and callback allocations. The focused
test, the WASAPI host group, and MinGW host/test builds pass. Physical Windows
endpoint playback, human listening, installed Stadium firmware, and device
timing remain manual; no Line 6 controls, DSP, or sound parity is claimed.

### Seven-band Parametric EQ — source rechecked 2026-12-10

The [Stadium model catalogue](https://line6.com/helix-stadium-models/)
identifies Parametric as a Mono/Stereo Line 6 Original, first appearing in v1.0,
for Stadium hardware and the full Stadium Native plug-in. The current live
[Stadium manual](https://manuals.line6.com/en/helix-stadium/live/presets)
selector displays v1.4 Rev D / v1.3 Rev B / v1.2. Its hardware preset-import
instructions say Simple EQ, Low/High Cut, Low/High Shelf, and legacy 5-band
Parametric models are replaced by the new 7-band Parametric, with settings
preserved; Line 6 attributes possible filtering differences to improved peak Q
and more precise low/high-cut slopes.

The [Stadium Native FAQ](https://kb.line6.com/helix-stadium-native-faq)
explicitly lists seven bands, per-band bypass, and adjustable filter slopes for
Native. This is explicit Native control evidence, not a complete hardware
parameter table. The checked live hardware Effects manual
([v1.4 Rev D selector](https://manuals.line6.com/en/helix-stadium/live/effect-blocks))
says model-specific parameters are too numerous to document and directs users
to inspect Home > Edit. Exact hardware parameter names, ranges, defaults,
per-band bypass/slope applicability, DSP cost, and latency remain unpublished in
the checked sources. The current documentation revision does not establish the
firmware installed on any device.

TabletFX's existing seven-band Parametric EQ at Equalizer picker ID 114 is
project-authored role coverage. Its settings and performance measurements are
recorded in the implementation checklist and comparison matrix; they are not
Line 6 settings, DSP, or sound parity. This source recheck changes no DSP,
picker entry, or active model count.

Other named roles already have project coverage recorded in the implementation
checklist/comparison, including Ratchet, Poly Sustain, Euclidean Delay,
Heliosphere, Crisscross Delay, Dynamic Bloom and Nonlinear Reverb, Hard Gate,
Poly Detune, Pitch Ring Mod, and the Shuffling Looper. These are functional
role matches only. The Stadium catalogue's high-DSP Poly group includes
Feedbacker, Poly Sustain, Poly Detune, Poly Pitch, Poly Wham, Poly Capo, and
12 String; Line 6 limits this group to two blocks per preset and one per path.
This Stadium limit is separate from the HX Effects 3.80 limit recorded above.

### Verified gap: Feedbacker controls and response

The current Stadium catalogue lists Feedbacker as a Mono Dynamics model, but
the checked Stadium manual has no Feedbacker-specific table. The official
Helix software model reference describes family-level controls: Fdbk Gain and
types including octave/harmony, descending, and random modes; Attack, Release,
Dry Kill, Dry Level, Reference, Silence/Onset/Offset thresholds, Retrigger, and
Trails. This Helix software reference does not establish current Stadium
controls, ranges, defaults, or firmware applicability.

TabletFX's Dynamics Feedback Generator is a partial, project-authored role
match: it offers eight fixed single-oscillator intervals and a monophonic
tracker, but not the documented family random/descending modes, reference and
threshold controls, Dry Kill Always, Retrigger, or Trails. Its 1,024-sample
analysis frame is 21.33 ms at 48 kHz; this frame duration is not a measured
end-to-end latency, and it exceeds the project's provisional 20 ms first-note
response target. Improve or explicitly retain that tradeoff before treating
Feedbacker as a low-latency priority. No chord-tracking quality or Stadium
parity is established.

The project-authored Feedback Generator above is distinct from the separate
Feedbacker-inspired stage at Dynamics ID 148. Windows WASAPI now selects the
existing latter stage with `--effect stadium-feedbacker`; its safe default is
transparent bypass, and `--feedbacker-enabled on` explicitly activates it.
Project-only CLI controls expose the supported fixed/descending/Random Onset
types, gain, attack/release, dry-kill, dry level, and threshold values. Random
Trigger is not exposed by this host because it has no retrigger event input;
the stage also has no chord or Lowest/Loudest reference analysis. It adds no
fixed dry-path delay or callback allocation. On the Linux Release test host at
48 kHz stereo/128 frames, its host callback used 0.1204% of the 2.667 ms
deadline at p95 and 0.2929% maximum across 1,024 calls, with zero deadline
misses. The route object is 5,760 B, including 200 B for the native effect.
These project measurements do not establish Stadium DSP cost, settings, or
sound parity. Physical Windows playback, listening, and target-device timing
remain manual.

### Sources

- [Helix Stadium Model Catalogue](https://line6.com/helix-stadium-models/) — current model names, categories, first-appearance versions, mono/stereo labels, and generator/looper notes.
- [Helix Stadium Blocks manual](https://manuals.line6.com/en/helix-stadium/live/the-blocks) — confirms that Amp, Cab, and Effect blocks are identical between Stadium XL and Stadium.
- [Helix Stadium Effects manual](https://manuals.line6.com/en/helix-stadium/live/effect-blocks) — current category descriptions, common controls, Trails behavior, and visible revision labels.
- [Helix Stadium 1.4 release notes](https://kb.line6.com/helix-stadium-1-4-release-notes) — six added effects and their model-specific control descriptions; later hardware/Native fixes.
- [Helix Stadium Dynamic DSP](https://manuals.line6.com/en/helix-stadium/live/dynamic-dsp) — Stadium Poly/high-DSP model limit and resource guidance.
- [Line 6 software model reference](https://line6.com/software/index.html) — Helix-family Feedbacker control descriptions; not proof of Stadium-specific controls.
