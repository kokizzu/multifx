# XRecer

### XR1 shared reverb controls and model-level unknowns (REV-17, 2026-12-08)

The [XR1 User Manual V1.1.0](https://wiki.xrecer.com/docs/intro/index.html),
dated November 2026, lists 14 reverb models and defines generic chain
parameters Mix/Blend, Decay, Pre-Delay, High-Pass/Low-Pass, Tail, and Bypass.
Its Tail definition allows delay/reverb decay after effect-block bypass. The
manual gives no numeric ranges and no per-model matrix showing which reverb
exposes which control; Damping is not in its common-control list. The generic
Tail definition does not establish spillover across presets. Do not apply all
shared labels to every named reverb without inspecting its controls.

## XR1

### Effect model inventory and IR Loader (current page checked 2026-12-13; manual V1.1.0)

The exact-model [User Manual V1.1.0](https://wiki.xrecer.com/docs/intro/index.html)
and its [Effects List](https://wiki.xrecer.com/docs/effect-list/index.html) are
currently accessible. The list names models and reference products, but it
does not give per-model parameter tables, numeric bounds/defaults, DSP, or
latency. It says Mono and Stereo versions share an original; do not treat
variants as unique algorithms or inherit settings from the referenced gear.

| Category in the manual | Listed model names |
|---|---|
| Vocal | Harmoniser; X Air; X Comp; X Console EQ; X De-esser; X Enhancer; X Limiter; X Mic Pre |
| EQ | 5 Band EQ; Simple EQ; XEQ; XEQ Pro |
| Filter | Envelope Filter; Envelope Sweep |
| Delay | Analog Delay Carbon; Analog Delay Carbon-Stereo; Analog Delay; Analog Delay-Stereo; Analog Delay Modern; Analog Delay Modern-Stereo; BBD Delay; BBD Delay-Stereo; Digital Delay; Digital Delay-Stereo; Digital Delay Modern; Digital Delay Modern-Stereo; Digital Delay Vintage; Digital Delay Vintage-Stereo; Drive Delay; Drive Delay-Stereo; Dual Delay; Dual Delay-Stereo; Ducking Delay; Ducking Delay-Stereo; Ping Pong Delay; Reverse Delay; Reverse Delay-Stereo; Tape Delay; Tape Delay-Stereo; Tape Delay Vintage; Tape Delay Vintage-Stereo; Tape Delay Modern; Tape Delay Modern-Stereo; Ambience Delay; Ambience Delay-Stereo |
| Reverb | Hall; Plate Pro; Vintage Verb; Holy Verb; Hall Pro; Room Pro; Spring Pro; Spring Pro-Stereo; Studio Verb; Shimmer Verb; Massive Verb; Hyper Verb; Space Verb; Color Cloud; Concert Hall |
| Pitch | Wham; Octaver; Pitch Shifter; Drop Tuner |
| Modulation | Big Stone; Big Stone-Stereo; Japanese Dual Chorus; Japanese Dual Chorus-Stereo; JUN Chorus; JUN Chorus-Stereo; Auto Filter; Auto Filter-Stereo; Chorus Engine; Chorus Engine-Stereo; Down Bit Chorus; Down Bit Chorus-Stereo; Ez Flanger; Ez Flanger-Stereo; Flanger; Flanger-Stereo; Harmonic Tremolo; Harmonic Tremolo-Stereo; Modern Flanger; Modern Flanger-Stereo; Modern Phaser; Modern Phaser-Stereo; Modern Tremolo; Modern Tremolo-Stereo; Phaser SS; Phaser SS-Stereo; Pitched Vibrato; Pitched Vibrato-Stereo; Rock Phaser; Rock Phaser-Stereo; Rotary; Rotary-Stereo; Tremolo; Tremolo-Stereo; Unison; Unison-Stereo; Vintage Vibrato; Vintage Vibrato-Stereo; Wow Flutter; Wow Flutter-Stereo; CE Chorus; CE Chorus-Stereo; Resonant Chorus; Resonant Chorus-Stereo; BBD Chorus; BBD Chorus-Stereo; Fuzz Chorus; Fuzz Chorus-Stereo; Dimension Chorus; Dimension Chorus-Stereo; Tri Chorus; Tri Chorus-Stereo; Detune Chorus; Detune Chorus-Stereo |
| Dynamics | Comp 7611; Comp 7611-Stereo; Comp 2A; Comp 2A-Stereo; EZ Comp; EZ Comp-Stereo; All Comp; All Comp-Stereo; Compressor Pro; ExFET Comp; ExFET Comp-Stereo; Opt Comp; Opt Comp-Stereo; Noise Gate Pro; Noise Gate; Noise Reduction; Simple Gate |
| Parametric Overdrive | 1891 Drive; Golden Ray; Master OD1; Giant Muff; Blues Builder; Pure Booster; Blonde Drive; Horseman Drive |
| Advance Overdrive | BBreaker Pro; Blues Drive 2; Grey 250; OverDrive 1+; Plex Pro; Screamer 9; Super Drive 1; X - AC Boost; Diode Grunge; Distortion Plus; Fire Box; Fuzz Bender; Master DS1; Metal Tone; Mice Distortion; Race Drive; X - BB Pre; Angry Charles; Evening Glory; Eternal Drive; Face Fuzz; Silver Horse; Jun Ray; KOT Single; OC Drive; Precision Drive; Screamer 8; Screamer 8 Mod; Treble Booster; Riot; X - EP; X - RC |
| Wah | Crying Wah; Baby Wah; UK Wah; Fassel Wah; Auto Wah |
| Volume | Volume; Gain |
| IR Loader | IR Loader |
| FX Loop | FX LOOP 1; FX LOOP 2; FX LOOP 1/2; SEND 1; SEND 2; SEND 1/2; RETURN 1; RETURN 2; RETURN 1/2 |

The live Effects List is a name/reference catalogue, not a model-level control table. It identifies some reference products, but does not publish each model's parameters, numeric bounds/defaults, topology, DSP cost, latency, or firmware applicability. Mono/stereo rows are listed as named; the page says those versions share an original. This refresh supersedes the table checked 2026-12-09 while retaining its model-specific qualifications below. The current table transcribes 182 effect rows (Vocal through Volume, including listed variants), plus one IR Loader and nine FX Loop rows. The FAQ separately states 111 effect-model entries, four IR Loader entries, and nine FX Loop entries. The sources do not define a shared counting method or reconcile those totals; do not treat either aggregate as a unique-algorithm or confirmed installed-model count. Big Stone/Juno/CE and named drive/reverb references identify inspirations only, not circuit, algorithm, setting, DSP, or sound parity.

The [IR Loader page](https://wiki.xrecer.com/docs/ir-loader/index.html) says
imported `.wav` IR length is truncated to 2,048 samples and names Bypass, IR
File, LPF, and HPF. It publishes no channel layout, cutoff ranges/defaults,
filter slopes, or DSP/latency. The [FAQ](https://www.xrecer.com/pages/faq)
specifies third-party 24-bit/48 kHz WAV IRs of 2,048 samples and says Cabinet
and Reverb IR loaders each come in single and dual versions. The Effects List
names `Single IR - Cab`, but does not explain the dual variant's routing or
blend semantics; do not infer that it is stereo or a pair of independent
convolvers. TabletFX's existing Cabinet IR at IR Loader ID 100 is a
project-authored single-mono local WAV loader with project-authored HPF/LPF
controls, 64 frames (1.333 ms at 48 kHz) of processor latency, and no claim of
XR1 DSP or dual-loader parity.

### Global EQ — output-wide setting (checked 2026-12-11)

The current [official Global EQ web manual](https://wiki.xrecer.com/docs/global-eq/index.html)
describes a five-band EQ for adapting sound to a room or monitoring system
without changing presets. The EQ applies to outputs except dry DI; each band
can be assigned to one or more outputs and uses Peak, Hi-Pass, Lo-Pass,
Hi-Shelf, or Lo-Shelf, with Gain, Freq, Q, and a per-band Bypass. There is also
a master Bypass and Reset. The page does not display a manual revision or
firmware applicability. It publishes no numeric bounds/defaults, named output
assignments, full routing, filter slopes, DSP cost, or latency.

This is distinct from TabletFX Equalizer ID 113, which is an in-chain effect.
TabletFX also has a separate project-authored Global Output EQ in browser/WASM
and the Windows WASAPI path. The browser stage affects processed stereo output
and has no dry-DI bus; Windows accepts per-band settings before playback but
has no named-profile selector or GUI. These project paths do not reproduce
XR1 dry-DI bypass or named hardware output routing. No XR1 parameter, DSP,
latency, or sound parity is claimed.

XRecer's December 14, 2026 release note says XR1 firmware 1.1 is available and
recommends updating: every XR1 shipped so far has firmware 1.0. It adds a Width
control to all stereo delays, but does not publish its units, range, default,
signal position, or mono behavior. The exact-model V1.1.0 manual revision is
not proof of installed firmware. The FAQ says updates arrive over Wi-Fi and
the installed version is shown under Settings > System; the installed version
of any particular unit remains unknown. [Firmware 1.1 release note](https://www.xrecer.com/blogs/article/xr1-firmware-1-1-our-first-update).

TabletFX also adds a project-authored **Stereo Wet Width** control to its
existing Standard Delay (Delay ID 21). It scales only the delayed stereo wet
side signal from 0% (mono) to 200% (double side), defaults to 100%, and ramps
changes over 10 ms; mono processing ignores it and the dry path is unchanged.
This generic control is not evidence of the XR1 Width units, range, topology,
or algorithm and makes no XR1 parity claim. Native Delay v1 presets retain
neutral width; v2 stores the explicit setting. Tests, state size, and
callback-budget measurements are in the
[latency report](../LATENCY_AND_QUALITY.md).

### Spring reverb models (2026-12-08)

The official XR1 User Manual V1.1.0 (November 2026) Effects List names
`Spring Pro` and `Spring Pro-Stereo`, both marked **XRecer original**. The
effect list does not give model-specific controls, ranges, defaults, instance
limits, DSP, or latency. V1.1.0 is a manual revision, not proof of installed
hardware firmware.

TabletFX's existing spring-style Reverb is project-authored. This source adds
two exact model names to the catalogue comparison but does not justify
copying controls or claiming an XR1 topology or sound match.

Source: [XR1 User Manual V1.1.0 — Effects List](https://wiki.xrecer.com/docs/effect-list/index.html) — checked 2026-12-08; [manual revision](https://wiki.xrecer.com/docs/intro/index.html).

### Mice Distortion

The official XR1 User Manual V1.1.0 (November 2026) Effects List places **Mice
Distortion** under **Advance Overdrive** and identifies its reference as the
**Pro Co RAT**. The list does not provide Mice-specific controls, ranges,
defaults, circuit details, DSP, or latency. V1.1.0 is the manual revision, not
evidence of the firmware installed on a particular XR1. [Effects List](https://wiki.xrecer.com/docs/effect-list/index.html) · [Manual revision](https://wiki.xrecer.com/docs/intro/index.html)

TabletFX's Mice Distortion at Drive & fuzz ID 151 is a project-authored
functional implementation with locally chosen controls and processing. The
manufacturer source supports the model name/category/reference only; it does
not establish XR1 or RAT circuit, DSP, settings, or sound parity.

The Windows WASAPI host now exposes this existing processor as
`--effect mice-distortion`. Project CLI controls are Distortion 0–1 (0.35),
Filter 0–1 (0.25), Volume −24…+12 dB (0 dB), project-only Mix 0–1 (1.0), and
project-only smoothing 0–100 ms (10 ms). The route creates the same project
processor with the active sample rate; it adds no picker row and makes no XR1 or
RAT control, circuit, DSP, or sound-parity claim. `make -s test-windows-host`
checks bounded parsing, project defaults, callback output against the shared
processor, local Guitar-TECHS DI, and zero callback allocations. At 48 kHz
stereo/128 frames it uses 104 B effect state and a 5,680 B processor object,
with zero added sample latency. Linux Release callback p95/p99/max used
0.0604/0.0893/0.8336% of a 2.667 ms budget over 1,024 callbacks, with no
deadline misses or allocations. The MinGW host/test build passes; physical
Windows endpoint playback and target-device timing remain manual.

### Treble Booster (DRV-02)

The XR1 User Manual V1.1.0 (November 2026) Effects List places **Treble
Booster** under **Advance Overdrive** and labels its reference **Dallas®
Rangemaster**. The list publishes no model-specific controls, numeric values,
DSP cost, latency, or firmware requirement/applicability. This name/reference
does not establish circuit topology, hardware behavior, or installed firmware.
[Effects List](https://wiki.xrecer.com/docs/effect-list/index.html) · [manual
revision](https://wiki.xrecer.com/docs/intro/index.html)

TabletFX's project-authored effect has stable ID `treble-booster` and appears
as picker row 162 in the **Drive & fuzz** category. Its DSP is a one-pole
high-pass filter followed by linear boost and dry/wet mixing; it adds no
saturation and makes no Rangemaster circuit, sound, or settings-parity claim.
It has zero fixed audio latency and 104 bytes of processor state. Project
controls (not XRecer settings) are:
cutoff 500 Hz (200–1,800 Hz), boost +6 dB (0–18 dB), output level 0 dB
(−24…+12 dB), Mix 100% (0–100%), and smoothing 10 ms (0–100 ms). The processor
benchmark measures this isolated callback against its 48 kHz stereo, 128-frame
budget; its percentages are not total application CPU. Matched C++/Goose callback measurements and their limited scope are in the [latency report](../LATENCY_AND_QUALITY.md).

### Looper and Doubler Level

The XR1 User Manual V1.1.0 Looper page documents a **Doubler Level** range of
−50 to 0 dB and attenuation of earlier loop layers as overdubs are added.
It separately lists **Playback Level** at −50 to 0 dB. It gives no default or
explanation of Playback Level during overdub monitoring. V1.1.0 is the manual
revision; it does not establish the firmware installed on any particular unit.
The official Looper page was checked on 2026-12-10 and is currently accessible.

TabletFX's existing Phrase Looper at picker ID 60 now exposes a project-authored
Playback Level slider at −50…0 dB, with a project default of 0 dB for unity
continuity. It scales only the stored loop return during playback and overdub
monitoring; live input remains unity, and overdub storage is independent of the
playback gain. This mapping and overdub behavior are project choices because
the XR1 page does not explain them. The feature adds 8 B of fixed state, no
sample buffer or fixed latency, and no processing allocations. Focused native,
local Guitar-TECHS DI browser/WASM, Windows shared-core, and callback benchmark
checks pass; measured p95 playback was about 0.055% of a 2.667 ms callback
budget on the desktop test host. Details and run-to-run variance are in
[LATENCY_AND_QUALITY.md](../LATENCY_AND_QUALITY.md). This does not claim XR1
defaults, overdub semantics, DSP, latency, or sound parity.

The same existing Phrase Looper now exposes a project-authored **Doubler
Level** control at −50…0 dB, defaulting to 0 dB. On each overdub, it scales the
stored loop mix by `10^(dB/20)` before adding the new input at the existing
Overdub Input setting. Live overdub monitoring is unchanged. This implements
the manual's example (at −5 dB, each new layer lowers earlier layers by 5 dB),
but the manual does not specify the project's exact formula, default,
monitoring behavior, installed firmware, or Simple Looper applicability. It is
not a claim of XR1 UI, firmware, DSP, or sound parity.

The control adds 8 B to the existing maximum-capacity state (3,072,320 B
native / 3,072,240 B browser/WASM); the two loop sample buffers remain
3,072,000 B. It adds no sample storage, processing allocation, or fixed
latency. On the AMD Ryzen 9 5950X Release host, the 48 kHz stereo/128-frame
overdub profile measured 0.080625% p95 and 1.492538% maximum callback-budget
use at 0 dB, and 0.079875% p95 / 1.528163% maximum at −5 dB. The paired p95
difference is within timing noise; the benchmark does not isolate a pre-feature
baseline. Full conditions are in [LATENCY_AND_QUALITY.md](../LATENCY_AND_QUALITY.md).

The accessible XR1 FAQ says the Looper supports overdubbing and has a Quantize
setting that aligns recording start and end to the selected beat. It allows up
to four minutes per loop and saving up to eight Loop Files. A preset can contain
one looper block: either Looper or Simple Looper. The FAQ does not specify
Quantize subdivisions or defaults, nor does it establish that Doubler Level is
available on Simple Looper. Keep those details unknown.

The accessible V1.1.0 Looper page also documents Single Play:
from stopped it plays once; while playing it finishes the current pass and stops;
during first-pass recording it finishes and saves, then plays once; during an
overdub it finishes and saves that overdub, then stops at the end of the current
pass. After Double, Cut deletes audio after the chosen point. Short Cut starts
replacement recording from the current playback position, and a second tap ends
it. The page's applicability to Simple Looper is unknown. The FAQ does not state
which looper block Quantize applies to, its subdivisions/default, or the policy
when tempo changes; installed firmware remains unknown. XR1's replacement-recording
Short Cut is different from the project Phrase Looper's prefix-trim Keep control.
TabletFX's project-authored Single Play transport is separately tested; it does
not claim XR1 UI, DSP, or sound parity.

### XR1 Phrase Looper Double during first-pass recording

The official [XR1 User Manual V1.1.0 Looper page](https://wiki.xrecer.com/docs/looper/index.html) documents
Double during first-pass recording: finish and save the take, start playback,
and begin an overdub. The same page says Quantize aligns recording start and
end to a selected beat. The [official FAQ](https://www.xrecer.com/pages/faq) says a preset contains one
looper block, either Looper or Simple Looper, but does not establish whether
this Double behavior applies to Simple Looper. V1.1.0 is the manual revision,
not evidence of installed firmware.

TabletFX maps this to the existing Phrase Looper ID 60 without adding a picker
row. With project Quantize off, Double stops the first-pass take immediately;
when it is on, recording ends at the next configured boundary. The project
copies the undo snapshot into its fixed history buffer in chunks of at most
16,384 interleaved float samples (65,536 B) per audio callback, then begins the
overdub. At the 191,999-frame maximum stereo take, staging uses 24 callbacks,
or up to 64 ms at 48 kHz with 128-frame callbacks. Live input remains unchanged
during staging; this adds no fixed audio latency, but the overdub starts after
the snapshot work completes. These are project choices, not XR1 timing or DSP
parity. Installed firmware and Simple Looper applicability remain unknown.

The implementation adds no sample storage. Maximum stereo state is 3,072,336 B
native (+8 B from the previous published checkpoint) and 3,072,248 B in
browser/WASM (unchanged); both fixed loop buffers remain 3,072,000 B. See
[LATENCY_AND_QUALITY.md](../LATENCY_AND_QUALITY.md) for automated checks and
the callback-budget measurement.



### XR1 Phrase Looper Double while stopped

The exact-model [XR1 User Manual V1.1.0 Looper page](https://wiki.xrecer.com/docs/looper/index.html), checked
2026-12-13, distinguishes four Doubler states. While stopped it doubles the
recorded loop by repeating it; while playing it doubles the loop and extends
playback; during the first pass it finishes and saves, starts playback, and
begins an overdub; during an overlong overdub it repeats the original loop to
match. After doubling, Cut deletes audio after a selected point. The [official
FAQ](https://www.xrecer.com/pages/faq) says a preset holds one Looper or Simple Looper block but does
not say whether the stopped Double control is available on Simple Looper.
V1.1.0 is a manual revision, not evidence of installed firmware.

TabletFX maps stopped Double to the existing Phrase Looper ID 60, with no new
picker row or active-model-count change. The command starts bounded staging;
transport remains stopped and the original frame count remains visible until
the new loop is complete. During staging, input remains dry, Play and history
edits are rejected, and the fixed history buffer receives at most 16,384
interleaved float samples (65,536 B) per `process()` callback. At the maximum
96,000-frame stereo source, producing 192,000 frames copies 384,000 samples in
24 callbacks (up to 64 ms at 48 kHz with 128-frame callbacks). Completion
swaps the existing buffers, doubles the loop, and makes the original undoable.

The latest Ryzen 9 5950X Release run measured stopped-Double callback-budget
use p50/p95/p99/p99.9/max of 0.057750/0.226125/0.487913/1.147538/6.185025%
against a 2.666667 ms callback deadline, with 0 misses across 2,424 staging
callbacks. One earlier run had a single over-deadline sample; its repeat had no
misses, so retain the run-to-run qualification in
[`LATENCY_AND_QUALITY.md`](../LATENCY_AND_QUALITY.md). Fixed memory stayed
3,072,336 B native and 3,072,248 B browser/WASM; the two sample buffers remain
3,072,000 B. The change adds no sample storage, callback allocation, or fixed
algorithmic latency. These are project measurements, not XR1 CPU, latency, DSP,
or sound parity. Installed firmware, Simple Looper applicability, physical
listening, and target-device timing remain unknown.

TabletFX also has a separate, project-authored **Replace from playhead**
two-tap command: during forward, full-speed cyclic playback the first tap
pauses the old loop and records a new suffix from the current position; the
second tap ends capture, stops transport, and leaves the edited phrase to play
from the beginning. It shares the existing two fixed sample buffers, adds 56 B
of object state, and adds no sample buffer, callback allocation, or fixed
latency. Reverse, half-speed, one-shot, and pending-quantized states are
rejected. This implements a similar gesture only; it does not claim XR1 sound,
internal behavior, UI, or DSP parity. The XR1 manual does not document these
project restrictions.

TabletFX exposes a **Deluxe Looper · project-authored** effect at picker ID 98
under **Loop & performance**. Its `Overdub decay per loop` control uses the
documented −50 to 0 dB range with a project default of 0 dB. The prior-layer
attenuation algorithm is project-authored; no XR1 DSP, topology, settings, or
sound parity is claimed. Native looper tests and the benchmark have passed.
On a Ryzen 9 5950X Release build at 48 kHz stereo with 128-frame
(2.6667 ms) callbacks and 60 s capacity, total measured memory was 46,080,160 B
(46,080,000 B sample storage plus 160 B fixed state). Across 5,000 callbacks
per profile, 0 dB decay measured 0.0191/0.0206/0.0319/0.1898/0.2752% p50/p95/
p99/p99.9/max of the callback deadline, with zero misses; −50 dB measured
0.0191/0.0210/0.0326/0.0409/0.2862%, also with zero misses. These are desktop
`process()` timings, not a tablet guarantee or XR1 DSP/fixed-latency equivalence.
Focused `make web-test-deluxe-looper` verification also passed in Headless
Chrome with WASM and prerecorded guitar DI: it checked the 0 dB default and
−50 dB/pass endpoint, then recorded, overdubbed, played, undid/redid, stopped,
and cleared the loop. This verifies the project UI/processor path only; XR1
hardware comparison, firmware-specific behavior, and algorithm parity remain
open.

### Saved Loop Files and bounded project WAV slots (2026-12-13)

The exact-model [XR1 User Manual V1.1.0 Looper page](https://wiki.xrecer.com/docs/looper/index.html)
describes saving a recording into one of up to eight Loop File slots, then
adding a saved file to a LOOP path. The [Signal Chain page](https://wiki.xrecer.com/docs/fx-chain/index.html)
says several files can be layered on that path. The [official FAQ](https://www.xrecer.com/pages/faq)
says one Looper or Simple Looper block may appear per preset and gives a
four-minute maximum per loop. The manual and FAQ do not specify Loop File
format, channel layout, stereo duration, or the installed firmware on a
particular unit. V1.1.0 is a manual revision, not installed-firmware evidence.

TabletFX provides eight **project-authored local WAV slots** for the existing
Phrase Looper. Files are IEEE float32 WAV, mono or stereo, 8–192 kHz, and
limited to 192,000 frames (four seconds at 48 kHz); rates and channels must
match the active processor, with no resampling. Save and base-loop load require
stopped transport and use the existing two preallocated looper buffers; the
base-loop fixed stereo state is 3,072,280 B. A separate project-authored path
can stage up to four distinct saved-file layers while stopped, mixed alongside
an optional recorded/base loop with 1/√N normalization and independently
wrapping playback positions. Layer sample storage is allocated on demand and
read without callback allocation; playback adds no fixed audio latency.

Native and Windows-host file loading occurs before playback and outside the
audio callback. The Windows CLI accepts `--phrase-looper-load-slot 1..8`, up to
four repeated, distinct `--phrase-looper-layer-slot 1..8` options,
`--phrase-looper-save-slot 1..8`, and `--phrase-looper-slot-directory PATH`;
save occurs after the backend stops. The browser provides Save Slot, Load Slot,
Stage Layer, and Remove Layer controls backed by IndexedDB. Base Load Slot also transfers the original WAV without a second decoded sample-data buffer and copies at most 1,024 samples per AudioWorklet callback. For the maximum 192,000-frame stereo file, the transferred 1,536,044 B WAV and 1,536,000 B WASM scratch total 3,072,044 B of live payload; fixed browser looper memory remains 3,072,216 B. HeadlessChrome 151 completed 375 callbacks in 997.855 ms. The latest millisecond-fallback reading reported 37.5% maximum full-callback budget share (37.5% for both the largest chunk and final commit), with 6 ms summed copy/commit time. These coarse readings do not prove physical device glitch-free playback. The Load Slot status reports chunk count, maximum callback share, and timer resolution. Browser layer staging
transfers the WAV buffer without making a second decoded sample array and copies
at most 1,024 samples (4 KiB) on each AudioWorklet callback. One full-size
stereo layer adds 1,536,000 sample bytes; four add 6,144,000 sample bytes, in
addition to small fixed layer metadata. While a layer stages, the transferred
1,536,044-byte WAV and its destination samples coexist. HeadlessChrome 151
completed a maximum-size transfer in about 993–997 ms over 375 callbacks; the
per-chunk timer fell back to 1 ms resolution (measured maximum 1 ms, or 37.5%
of a 2.667 ms/128-frame callback budget). One-time layer allocation measured
0–2 ms with that same coarse timer. These browser measurements do not prove
glitch-free playback on a physical device; manual listening and target-device
timing remain open. The implementation is a project-authored accompaniment
path, not XR1 file format, four-minute capacity, preset linkage, DSP, UI,
firmware, or sound parity.

### High Pass and Low Pass

The exact-model XR1 User Manual V1.1.0 (dated November 2026) lists High Pass
and Low Pass under Looper parameters. High Pass reduces frequencies below the
selected frequency; Low Pass reduces frequencies above it. The manual does not
publish cutoff ranges, defaults, filter slope/topology, signal placement, or
model-specific firmware applicability. V1.1.0 is a manual revision, not
evidence of installed firmware. [XR1 Looper manual](https://wiki.xrecer.com/docs/looper/index.html) ·
[manual revision](https://wiki.xrecer.com/docs/intro/index.html)

TabletFX maps those roles to project-authored controls on its existing Phrase
Looper at picker ID 60. Both controls use 0–20,000 Hz, with 0 meaning Off and
Off as the default; the active ceiling is the lesser of 20,000 Hz and 0.45 ×
the configured sample rate. The browser sliders step in 100 Hz. The project
uses one-pole high-pass and low-pass filters on the wet loop return during
playback and overdub monitoring. The live input/dry path and samples written
into the loop remain unchanged. These ranges, defaults, filter design, and
placement are project choices, not XR1 settings or DSP parity.

The two filters add 40 B to the prior Phrase Looper state: 3,072,264 B native
stereo total at maximum capacity, including 3,072,000 B for the unchanged two
sample buffers; the active browser/WASM effect reports 3,072,200 B. They add no
sample buffer, fixed latency, or process allocation. `make -s test-phrase-looper`
checks cutoff bounds, sample-rate clamping, response, and allocation-free
processing. `make -s web-test-phrase-looper` passes with the existing prerecorded
Guitar-TECHS DI fixture; its latest capture reports 0.068275 RMS at unity,
0.011852 with High Pass, and 0.038620 with Low Pass. The Windows WASAPI
processor route preallocates storage before audio starts and uses lock-free
Record/Play/Stop commands. Five Linux-host 5,000-callback paired diagnostics
give median p95 use of 0.076125% active versus 0.063000% Off of the 2.666667 ms
callback budget (median +0.013125 percentage points); the observed p95
increment range was +0.010125 to +0.042000 points, with scheduling variation.
All five runs had zero deadline misses and allocations. This processor-path
diagnostic is not physical Windows device timing. [Measured details](../LATENCY_AND_QUALITY.md)

### Half Time

The official XR1 User Manual V1.1.0 Looper page says Half Time plays back and
records at half speed. The MIDI reference assigns CC#49 to toggle Half Time.
The manual does not identify the affected looper variant, capture/resampling
method, numeric controls, default, DSP cost, or latency. Manual revision is
not installed-firmware evidence.

TabletFX Phrase Looper implements an optional, default-off project mode: it
captures every other input frame (retaining a final odd endpoint when needed)
and uses the existing half-speed interpolated playback. Five input frames
produce three stored frames. This is an explicit project interpretation, not
a claim about XR1's internal algorithm. Native, focused browser/WASM, and
Windows cross-build checks pass with the local prerecorded guitar DI. Fixed
effect memory is 3,072,160 B, up 8 B from the prior build; it adds no sample
buffer, callback allocation, or fixed latency. The isolated desktop timing
and its limitations are recorded in [LATENCY_AND_QUALITY.md](../LATENCY_AND_QUALITY.md).

### Double while playing and Cut at Playhead

The official [XR1 User Manual V1.1.0 Looper page](https://wiki.xrecer.com/docs/looper/index.html)
(manual dated November 2026; checked 2026-12-13) says Doubler can be tapped
during playback to double the loop and extend playback. After doubling, Cut
deletes audio after a selected point so the result need not be an exact multiple
of the original loop. The manual does not specify the Cut gesture, how its point
is selected, transport behavior after cutting, the control's applicability to
Simple Looper, or installed-firmware applicability. V1.1.0 is a manual revision,
not installed-firmware evidence.

TabletFX adds project-authored Double-while-playing to the existing Phrase
Looper ID 60. During forward, full-speed cyclic playback, the second copy is
written into the existing preallocated history buffer at no more than 1,024
interleaved samples per audio callback. Playback audio and cursor continue while
the copy is pending; completion extends the loop and leaves it undoable. Empty,
reverse, half-speed, one-shot, split-clip, busy, and over-capacity states reject
the operation. The separate **Cut at Playhead** action retains the samples
before the current forward playback cursor and stops transport; it does not
record a replacement suffix. This interaction is a project choice and does not
claim the XR1's unspecified Cut gesture or transport behavior.

The operation reuses both loop buffers and adds no sample storage, runtime
allocation, or fixed algorithmic latency. At maximum stereo capacity the native
state is 3,072,312 B (+24 B over the previous build), and the active browser/WASM
effect reports 3,072,232 B (+16 B). Native, browser/WASM with prerecorded
Guitar-TECHS DI, portable WASAPI processor, and MinGW cross-build checks pass.
The latest AMD Ryzen 9 5950X Release diagnostic at 48 kHz stereo / 128 frames
(2.666667 ms budget) copied a maximum 96,000-frame loop in 375 callbacks at
1,024 samples per callback. Playback Double used 0.100500% p95 of the callback
budget versus 0.074625% baseline (+0.025875 percentage points); it had zero
deadline misses and zero allocations. HeadlessChrome 151 doubled 65,536 recorded
frames to 131,072 while remaining audible, then verified an audible 4,096-frame
Cut-at-Playhead prefix and undo/redo. These desktop/browser results do not prove
physical device timing or glitch-free operation. See
[measured details](../LATENCY_AND_QUALITY.md).

### Double during overdubbing

The official [XR1 User Manual V1.1.0 Looper page](https://wiki.xrecer.com/docs/looper/index.html), checked
2026-12-13, says that when an overdub runs longer than the original loop,
Doubler repeats the original loop automatically to match; its example records a
four-bar melody over a one-bar loop. It also says Cut can then delete audio
after a selected point. The manual does not specify the exact extension and
stop mechanics, Simple Looper applicability, installed firmware, or DSP.
V1.1.0 is the manual revision, not evidence of installed firmware.

TabletFX adds a project-authored Double-during-overdub command to the existing
Phrase Looper ID 60. It arms extension for the next loop boundary, repeats the
pre-overdub loop under each appended pass, and captures new input into that
region. The loop grows geometrically only after a pass has been captured. Stop
mid-extension retains only captured frames; reaching fixed capacity stops at
the boundary. This does not claim XR1 controls, firmware, DSP, or sound parity.

The implementation reuses its two preallocated buffers: no sample storage,
processing allocation, or fixed audio latency is added. Current maximum stereo
state is 3,072,328 B native / 3,072,248 B browser/WASM, with 3,072,000 B held by
the loop buffers. In a paired Ryzen 9 5950X Release callback run, long-overdub
extension measured 0.042750% p95 of the 2.666667 ms callback budget versus
0.039000% baseline (+0.003750 percentage points), with zero misses. Native,
HeadlessChrome/WASM local-guitar, focused WASAPI processor, and MinGW checks
pass. See [measured details](../LATENCY_AND_QUALITY.md); desktop measurements do
not predict physical-device timing.

### Wow Flutter

The [XR1 User Manual V1.1.0 effect list](https://wiki.xrecer.com/docs/effect-list/index.html),
checked 2026-12-05, lists Wow Flutter in the Modulation category. It does not
publish model-specific control names, bounds, defaults, topology, DSP, or
latency, and the manual revision does not establish installed firmware.

TabletFX has a separate, default-disabled, project-authored Wow Flutter stage at
Modulation picker ID 150 / display 151. Its controls and two-rate, bounded delay
modulation are project choices. The implementation keeps an immediate dry path
with a modulated wet tap centered at 2 ms; it makes no XRecer controls, DSP,
topology, latency, or sound-parity claim. Native, local Guitar-TECHS DI
browser/WASM, and Windows shared-core cross-build checks pass. The Windows
WASAPI live host now routes this existing processor as `--effect xr1-wow-flutter`
with bounded project-authored startup controls; this adds no effect or picker
entry. Memory and isolated callback-budget measurements are in
[LATENCY_AND_QUALITY.md](../LATENCY_AND_QUALITY.md). Listening and hardware
comparison remain open.

Sources:

- [XR1 User Manual V1.1.0 — Looper page](https://wiki.xrecer.com/docs/looper/index.html) — checked 2026-12-05; accessible manual page, not installed-firmware evidence.
- [XR1 FAQ](https://www.xrecer.com/pages/faq) — checked 2026-12-02; looper, Quantize, duration, saved Loop Files, and per-preset looper-block facts.
- [XR1 MIDI reference](https://wiki.xrecer.com/docs/midi/index.html) — checked 2026-12-05; CC#49 toggles Half Time.
- [XR1 User Manual V1.1.0 — effect list](https://wiki.xrecer.com/docs/effect-list/index.html) — checked 2026-12-05; Wow Flutter is named under Modulation, with no model-specific parameter table.
- [XR1 product page](https://www.xrecer.com/products/xr1) — links to the official manual portal.
