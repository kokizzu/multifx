# Latency, quality, and DSP-load protocol

## Mono Guitar Synth four-operator voices (2026-12-28)

`make web-test-rig-monosynth SYNTH_VOICE=fm-keys` selects the voice for a
Chrome AudioWorklet run with the same recorded input, Mix 65%, level 55%
and arpeggiator at 100 BPM. Wet windows at 48 kHz stereo / 128 frames
showed these shares of the 2.67 ms callback budget.

| SYNTH_VOICE | Callbacks | Mean | Peak |
|---|---:|---:|---:|
| pwm | 384 | 2.64% | 37.5% |
| fm-bass | 368 | 3.36% | 37.5% |
| fm-bell | 368 | 3.16% | 37.5% |
| fm-keys | 376 | 3.89% | 37.5% |

The four sine lookups and phase routing trade extra arithmetic for timbre.
These short, timer-quantized samples vary (an earlier Keys run averaged
3.19%). Use the live meter for the current device. All four reported
1,022,516 WASM state bytes. Native state stayed at 1,027,288 bytes with
zero process allocations in the voice test. The existing 1,024-sample
pitch analysis spans 21.33 ms at 48 kHz. FM adds no buffer. The 256-frame
parameter blend takes 5.33 ms and introduces no extra signal delay.
These figures exclude hardware round-trip latency and sustained-load certification.

## Pick Burst — project-authored Zoom Bomber role neighbor (2026-12-25)

Pick Burst is a project-authored, disabled-by-default Special effect at stable
ID 167 / picker display 168. Its defaults are −24 dBFS linked-peak threshold,
260 ms decay, 35% power, 3 kHz tone, 20% Mix, and −6 dB Level. A threshold
crossing starts one filtered-noise burst; it rearms only after the linked
stereo detector stays below 35% of threshold for 12 ms. It does not reproduce
the Zoom B1on Bomber's HndGn, Arm, Bomb, or Thndr pattern sounds.

The Linux Release benchmark was measured on an AMD Ryzen 9 5950X at 48 kHz,
stereo, 128 frames per callback (2.667 ms budget), after 3,000 warm-up and over
20,000 measured callbacks per profile. The `bench-pick-burst` job waited 690.06
seconds for an available shared benchmark slot, then measured for 1.02 seconds.
The host load average was 34.07 / 31.45 / 28.30, so the large observed maximum
is scheduler/host-contended diagnostic data, not a target-device estimate.

| Profile | p50 % | p95 % | p99 % | p99.9 % | Max % | State | Allocations / misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Default controls | 0.053 | 0.070 | 0.098 | 0.398 | 14.762 | 80 B | 0 / 0 |
| Maximum controls | 0.061 | 0.064 | 0.065 | 0.284 | 1.256 | 80 B | 0 / 0 |

The high default-profile maximum occurred under the measured host load; its
p95 is 0.070% of the callback budget. The earlier uncoordinated run is not used
as the published benchmark. A separate Windows processor-test run under Wine
reports 2.453 μs mean per 128-frame callback, 0.09199% of budget, 80 B state,
and zero added fixed frames. Wine validates the Windows code path but is not a
physical Windows endpoint or device timing claim.

Native, offline CLI, browser/WASM, persistence, switch, and Wine tests cover
off-by-default behavior, all six control ranges, triggered finite output,
exact zero-Mix and bypass identity, deterministic reset, schema-v12 native
preset migration, browser scene schema v23 and portable/local preset v12,
and switching at frame 16,384 with no silent audible blocks. The local
prerecorded Guitar-TECHS stereo DI browser Play check measures 76 B active WASM
effect state, zero added latency, and zero callback processing allocations.
Its default-on comparison output has peak difference 0.756852 / RMS 0.183098;
zero Mix is identical, and bypass differs only by floating-point roundoff
(peak 7.06e−14). Browser timing is not an isolated DSP CPU measurement.
Physical listening, real Windows playback, and sustained target-device timing
remain manual.

## XRecer XR1 firmware 1.1 stereo-delay Width — project control (2026-12-23)

XRecer's December 14 firmware 1.1 note says Width was added to every stereo
delay, but publishes no units, bounds, default, signal position, or mono
behavior. TabletFX's existing Standard Delay ID 21 now has a project-authored
0–200% wet-only stereo side scale, 100% default, and a 10 ms parameter ramp.
Mono processing and dry samples are unchanged. It adds no ring, audio buffer,
or fixed latency; the native active object grows by 24 B to 848 B, while its
48 kHz stereo ring remains 6,144,008 B. The native effect totals 6,144,856 B.
The browser test reports 6,144,664 B active effect memory, 103,907,340 B chain
memory, and a 120,848,384 B WASM heap; all remain unchanged while widths are
edited and played. These are project resources and not XR1 DSP or memory
figures.

`make -s bench-standard-delay-range` ran three rounds on an AMD Ryzen 9 5950X
Linux Release build at 48 kHz stereo, 128 frames (2.666667 ms per callback),
with 3,000 warm-up and 20,000 measured callbacks per profile. The bench uses
anti-phase stereo input so the side path is active. Values are the full
Standard Delay processor's p95 elapsed time as a percentage of one callback
budget, not the isolated marginal cost of Width:

| Width | Run 1 p95 % | Run 2 p95 % | Run 3 p95 % | Allocations / misses |
| ---: | ---: | ---: | ---: | ---: |
| 0% | 0.214 | 0.125 | 0.128 | 0 / 0 in each 20,000 callbacks |
| 100% default | 0.242 | 0.203 | 0.240 | 0 / 0 in each 20,000 callbacks |
| 200% | 0.203 | 0.208 | 0.201 | 0 / 0 in each 20,000 callbacks |

The measured full-Delay p95 range is 0.125–0.242% of budget. Paired p95
differences versus 100% range from −0.112 to −0.028 percentage points at 0%,
and −0.039 to +0.005 points at 200%; the sign and size vary, so no stable
incremental CPU percentage can be isolated from scheduler and measurement
noise. Browser HeadlessChrome verifies parameter delivery and local stereo
guitar output, but its timing path does not isolate callback DSP CPU. Physical
device timing and listening remain separate manual checks.

## Rotary Speaker project Tone control — 2026-12-23

The project-authored Tone control is 0 dB by default, bounded to −12…+12 dB,
and applies a 2.5 kHz high shelf on the wet rotor signal. Parameter changes
ramp over 10 ms. Fender's Tone Master Pro Model Guide v1.1.100 / Rev. A lists
Tone for Rotary Speaker 122 and 147 but gives no numeric bounds/default, filter
shape, topology, or DSP use. The effect is not a Fender algorithm or sound
match. The newer Guide H is linked by Fender, but its Rotary-specific text was
not verified here; exact firmware and installed-device applicability remain
unknown.

Five sequential Linux Release runs used an AMD Ryzen 9 5950X, 48 kHz stereo,
128-frame callbacks (2.667 ms budget), 3,000 warm-up blocks, and 20,000
measured calls per profile. Each benchmark times only `RotarySpeaker::process()`
on the same deterministic input buffer. Values below are median-of-five run
percentiles; maximum values include host scheduling variation.

| Profile | p50 % | p95 % | p99 % | p99.9 % | Max % | Native state |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Neutral Tone (0 dB) | 0.4680 | 0.5693 | 0.7106 | 1.0347 | 2.1735 | 1,248 B |
| Bright Tone (+12 dB) | 0.5119 | 0.6536 | 0.7560 | 1.3069 | 3.0166 | 1,248 B |

The paired p95 difference between bright and neutral has a +0.0472 percentage
point median and ranges from −0.0053 to +0.1252 points across five runs. This
shows a small CPU cost from the active shelf but does not establish a stable
incremental measurement. The median-of-five p95 remains below 0.66%; the
highest observed p95 among the +12 dB runs is 0.7032%. Core tests verify zero
process allocations; the benchmark does not measure or count deadline misses.
The measured native state includes the effect's fixed
rotor and wet-delay state. The browser reports 1,216 B active WASM effect
state. Browser callback CPU is not isolated by its millisecond timer. No
Windows device or Android target measurement is claimed.

The effect stays inside the shared floating-point chain; endpoint conversion
is handled at the existing input/output boundary, not repeated per effect.
The wet rotor delay is internal effect state and does not insert a new
chain-level callback buffer or fixed dry-path latency. Tone automation uses
the project's existing 10 ms gain ramp. Physical Windows output and human
listening remain manual checks.

## ToneGrid-inspired Clean Boost gain comparisons (2026-12-17)

The browser selector exposes the pinned source's eight unlabeled gain entries
as +1/+2/+3/+4/+6/+8/+10/+12 dB. The first +1 dB entry is the source's
recommendation; Multifx keeps its existing 0 dB neutral default and continuous
0–24 dB manual control. Values map to the existing `gain_db` field in browser
scenes and strict native-v2 presets. This changes no DSP processor, worklet
message shape, effect state, sample buffer, fixed latency, or per-block
callback work. The existing 10 ms gain ramp and effect-switch handling remain
in place. Numeric-vector licensing is not separately classified by the pinned
source license; no source code or preset file is copied, and there is no DSP or
sound-parity claim.

HeadlessChrome 151 on the local prerecorded Guitar-TECHS stereo DI selects all
eight values through the UI and waits for the worklet barrier after each; a
manual +5.5 dB slider edit selects Custom. Scene-v7 and native-v2 paths restore
the existing gain value; the saved +6 dB scene remains audible through its
existing 256-frame transition with no silent blocks or AudioWorklet restart.
Effect/chain/WASM memory remains 36 B / 102,859,676 B / 120,848,384 B across
comparison selection, and callback allocations remain zero. Native processor
state is 48 B. The existing stage's latest Linux p50/p95 is 0.0060/0.0064% of
a 2.667 ms callback (`EFFECTS_MATRIX.md`); the comparison bank adds 0% DSP work
per audio block. Physical-device playback and listening remain manual.

## ToneGrid-inspired Studio Compressor comparison bank (2026-12-17)

Existing Studio Compressor ID 6 has eight editable comparison voices using the
pinned `PedalPresets.h` values for threshold, ratio, attack, release, wet mix,
and makeup. ToneGrid's rows do not define knee values; all voices retain the
project's existing 6 dB knee. `Custom` and the old compressor parameter values
remain the default. Preset selection changes parameters on the existing stage,
adds no picker entry or sample buffer, and adds no algorithmic latency. Mix is
bounded 0–1; the fully-wet branch preserves the legacy DSP path, while partial
and dry settings continue detector tracking. These are project-authored
settings and do not claim ToneGrid DSP or sound parity.

| Voice | Threshold dB | Ratio | Attack ms | Release ms | Mix | Makeup dB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Gentle | -18 | 2:1 | 25 | 150 | 1.00 | 2 |
| Picking | -24 | 3:1 | 15 | 120 | 0.70 | 3 |
| Funk | -28 | 4:1 | 8 | 80 | 0.80 | 4 |
| Country | -30 | 6:1 | 3 | 100 | 1.00 | 5 |
| Sustain | -32 | 5:1 | 10 | 240 | 0.90 | 6 |
| Parallel | -32 | 8:1 | 5 | 160 | 0.40 | 3 |
| Humbuckers | -14 | 3:1 | 20 | 120 | 0.75 | 2 |
| Fast control | -20 | 8:1 | 1 | 70 | 1.00 | 2 |

On an AMD Ryzen 9 5950X Release build, 48 kHz stereo/128-frame callbacks
(2.667 ms), 2,000 warm-up and 20,000 measured processor calls per profile, the
Studio Compressor owns 72 B and makes zero process allocations. All profiles
had 0/20,000 callback-budget misses. The table reports p50/p95/p99/p99.9/max
processor-call cost as a percentage of one callback budget; these are isolated
processor measurements, not whole-chain, browser-timer, Windows-device, or
target-device guarantees.

| Profile | p50 % | p95 % | p99 % | p99.9 % | Max % |
| --- | ---: | ---: | ---: | ---: | ---: |
| Custom default | 0.07612 | 0.12413 | 0.14066 | 0.70013 | 4.03961 |
| Gentle | 0.07612 | 0.07913 | 0.13313 | 0.57079 | 1.42466 |
| Picking | 0.10950 | 0.13350 | 0.18979 | 0.76275 | 1.82629 |
| Funk | 0.10200 | 0.11175 | 0.15675 | 0.75979 | 1.51016 |
| Country | 0.09713 | 0.10575 | 0.14063 | 0.40425 | 0.69000 |
| Sustain | 0.10163 | 0.10991 | 0.14175 | 0.33900 | 1.59345 |
| Parallel | 0.10125 | 0.10988 | 0.11213 | 0.33079 | 3.67995 |
| Humbuckers | 0.06600 | 0.06750 | 0.06900 | 0.27266 | 0.32700 |
| Fast control | 0.08025 | 0.10763 | 0.15150 | 0.32850 | 0.58237 |

`make -s test-tonegrid-studio-compressor`, `make -s test-preset-graph-runtime`,
`make -s test-wasapi-preset-graph-processor`,
`make -s test-android-audio-boundary`, `make -s test-linux-jack-preset-graph`,
and `make -s web-test-effect-switch-continuity-cached` pass on the local
Guitar-TECHS path. Browser schema-v6 scenes and native-v2 presets preserve the
compressor parameters and reject invalid ranges before audio-state mutation.
The browser changes a scene over 256 frames with audible output, no silent
blocks, no AudioWorklet restart, and no effect/chain/WASM memory growth. Native
graph preparation occurs off callback; the 256-frame graph replacement has
audible output and zero callback allocations. `make -s test-windows-preset-host`
passes its MinGW build and Wine CLI smoke, and the Windows processor test passes.
The endpoint path remains one input decode, Float32 effects, and one final
output encode; this change adds no inter-effect ADC/DAC, PCM conversion, or
channel-layout conversion. Physical Windows playback, human listening, and
sustained target-device timing remain manual.

## ToneGrid-inspired Envelope Wah voice bank (2026-12-17)

The existing Envelope Wah ID 8 now exposes eight named, project-authored
voicings plus the unchanged Custom default. The pinned ToneGrid comparison bank
provides the sensitivity/range/decay values shown below. Q, bandpass blend,
bottom frequency, attack, filter coefficients, and the range-to-frequency
mapping are project choices; Reverse funk is the one descending sweep. The
implementation smooths changes in frequency, coefficients, output level,
filter blend, and output mode without resetting the detector or filter history.
This is not ToneGrid DSP or sound parity.

| Voice | Source sensitivity / range / decay | Project Q / blend / bottom Hz / attack ms / direction |
| --- | ---: | ---: |
| Classic funk | 55 / 75 / 160 | 3.8 / 1.25 / 260 / 1.5 / up |
| Soft soul | 48 / 55 / 300 | 2.2 / 0.65 / 320 / 4 / up |
| Fast quack | 65 / 65 / 70 | 4.8 / 1.5 / 350 / 0.8 / up |
| Wide sweep | 65 / 100 / 220 | 3.6 / 1.15 / 180 / 2 / up |
| Dark vowel | 60 / 30 / 280 | 4.2 / 1.3 / 180 / 3 / up |
| Reverse funk | 55 / 80 / 240 | 3.8 / 1.25 / 260 / 1.5 / down |
| Single coils | 75 / 70 / 180 | 3.4 / 1.1 / 280 / 1.5 / up |
| Humbuckers | 35 / 65 / 180 | 3.2 / 1.0 / 240 / 2 / up |

On an AMD Ryzen 9 5950X, GCC 13.3.0 Release, 48 kHz stereo/128-frame
(2.667 ms) callbacks, 2,000 warm-up and 20,000 measured processor calls per
profile, the 640 B effect state has zero process allocations and zero callback
budget misses for Custom and all eight voices. Custom p50/p95/p99/p99.9/max is
0.12713/0.15675/0.16387/0.52050/3.28286% of one callback budget. Across named
voices, p95 ranges from 0.12716% (Humbuckers) to 0.15338% (Classic funk); these
are isolated processor-call costs, not whole-chain, browser, Windows-device, or
target-device CPU guarantees. No fixed algorithmic latency is added.

Native preset-graph tests use the local Guitar-TECHS stereo DI and verify a
256-frame Custom-to-Reverse-Funk scene replacement, finite audible output,
zero callback allocations, and deferred graph reclamation. The portable WASAPI
Float32 adapter test covers a Fast Quack scene enable and a Reverse Funk bypass
scene; MinGW cross-compiles the Windows paths, but physical Windows playback
remains untested. HeadlessChrome Play/capture with the same local DI verifies
schema-v5 save/export/import, schema-v4 migration without fabricated Wah state,
strict rejection of invalid values before mutation, native-v2 preset loading,
and scene/preset switching without restarting the AudioWorklet or growing the
preallocated effect, chain, or WASM memory. Audio remains one endpoint decode,
one shared Float32 chain, and one final endpoint encode; no per-effect ADC/DAC,
PCM conversion, or extra Wah buffer is added. Human listening and physical
device timing remain manual.

The Windows versioned-preset host now exposes supported choice values as well
as numeric parameters. Envelope Wah editing includes its existing numeric
controls, Up/Down direction, Lowpass/Bandpass/Highpass mode, and all nine
project voice choices including Custom; the Dattorro and Graphic EQ choices
also match the native graph runtime. Edits prepare the same replacement graph
off callback and use the existing 256-frame handoff. This control/UI change
adds 0% DSP callback work, 0 B audio-buffer or processor-state memory, and zero
algorithmic latency. The reused Envelope Wah processor benchmark remains
0.12716–0.15338% p95 across named voices (Custom 0.15675%) with 640 B state;
these processor-only figures do not measure the Windows host or device.

## ToneGrid-inspired pre-pedal PitchEngine (2026-12-16)

The independently authored Off/Transpose/Octaver stage sits after input gating
and before the pedal chain. Defaults are Off, 0 semitones, dry 100%, down 50%,
and up 0%; transpose spans −24…+24 semitones. It reuses the project's EcoV1
polyphonic STFT pitch shifter, not ToneGrid source or its pitch algorithm, and
does not claim ToneGrid tracking, sound, or control parity. In Off, input stays
immediate with zero added latency. The 128-sample delay remains warm in the
background so active dry and wet material align. The wet pitch path has 128
samples (2.667 ms at 48 kHz) of algorithmic latency. On enable, 1,024 analysis
samples plus 128 warm-up samples precede a 480-sample/10 ms wet fade; the output
stays dry during preparation and never passes through a silent buffer. Bypass
fades back to immediate dry over 10 ms. Parameter snapshots are lock-free and
the callback performs no allocation.

The native Release benchmark on an AMD Ryzen 9 5950X used 48 kHz, mono,
128-frame blocks (2.6667 ms deadline), 2,048 warm-up and 20,000 measured
callbacks per profile. The percentages are elapsed PitchEngine time as a share
of one callback budget, not whole-chain or target-device measurements:

| Profile | p50 | p95 | p99 | p99.9 | Maximum | Deadline misses | State |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Off | 0.01163% | 0.01200% | 0.01463% | 0.21150% | 0.67766% | 0/20,000 | 315,728 B |
| Transpose +12 | 4.61336% | 5.71890% | 6.63994% | 9.01035% | 19.56390% | 0/20,000 | 315,728 B |
| Octaver, down voice only | 4.85040% | 6.09806% | 6.99581% | 8.69535% | 184.16500% | 1/20,000 | 315,728 B |
| Octaver, up voice 50% | 9.59651% | 10.46730% | 12.10350% | 14.98350% | 37.61500% | 0/20,000 | 315,728 B |
| Repeated Off/Transpose/Octaver changes | 4.57249% | 5.37540% | 6.31969% | 8.56860% | 9.51101% | 0/20,000 | 315,728 B |

The default Octaver skips the up shifter while its level is zero; enabling the
up voice increases measured DSP cost. The prepared native state is 1,072 B
smaller after removing two unused stereo scratch buffers. Maximum values are
single-sample timing outliers; p95/p99 are more representative. The down-only
profile recorded one 184.17% callback-budget outlier and 1/20,000 deadline
misses while the desktop host load was 6.49; other profiles recorded no misses.
Repeat this benchmark during a controlled quiet-host window before treating the
maximum or deadline-miss rate as representative. The 315,728 B native report includes
both prepared shifters and scratch storage even when one voice is unused. The
browser chain reports 504,316 B PitchEngine state; its surrounding chain memory
(102,694,180 B) and WASM memory (120,848,384 B) remain unchanged across pitch
enable/bypass. These figures are from the desktop test environment only.

Automated coverage passes `make -s test-pre-pedal-pitch-engine`,
`make -s test-multi-delay-cli`, `make -s test-windows-pre-pedal-pitch-engine`,
`make -s test-windows-switch-continuity`, `make -s test-realtime-graph-switcher`,
`make -s web-test-pre-pedal-pitch-engine`, and `make -s windows-cross-build`
(132 MinGW targets). Native and portable WASAPI tests verify finite output,
bounded parameters, channel behavior, allocation-free callbacks, state and
mode switching. HeadlessChrome 151 with local 48 kHz stereo Guitar-TECHS DI
measures a 3,072-frame enable/bypass window, including the full warm-up and
crossfade. Enable's largest adjacent step was 0.01485 (limit 0.05821); bypass's
was 0.00620 (limit 0.06012). Both stayed audible, processed output differed
from dry, and the worklet and memory sizes remained stable. Effect toggles and
saved effect-mask scenes each retain their 256-frame no-silent-block test.
These checks do not cover a full production preset/graph load path, which is
still missing, or Android/Linux live hosts. Physical Windows endpoint playback,
human listening, and sustained target-device timing remain manual.

Measured validation wall time for the memory-trimmed checkpoint: focused native,
WASAPI, switch-continuity, offline CLI, and five-profile benchmark checks took
1:52 overall; the full 132-target MinGW build took 1:22; browser/WASM build and
local-guitar Play/switch test took 1:36. `make -s test-docs` and
`make -s research-verify` each completed in under one second. The one CPU
deadline miss remains qualified above and needs a quiet-host repeat.

## ToneGrid-inspired native NAM A2 runtime (2026-12-16)

The first playback backend uses the pinned NeuralAmpModelerCore v0.6.2 and
accepts user-supplied A2-shaped WaveNet or SlimmableContainer files only. It
loads, validates, resets, and prewarms off the audio callback. Core currently
requires a model/host sample-rate match; an absent NAM sample rate is treated
as the format's 48 kHz default. The processor takes the left channel of a
stereo float32 stream and duplicates its mono model output to both channels.
It uses two preallocated 128-float scratch arrays (1,024 B), splits larger
blocks without callback allocation, and advances model state when bypassed.
There is no PCM conversion inside the effect. A focused native regression wraps
two prepared NAM processors in the existing graph switcher and verifies its
256-frame handoff without a silent block or callback allocation. The runtime is
still not connected to the production app graph or picker, browser/WASM, or
Windows live host; the test does not establish full user-visible preset loading
or switching.

The preliminary Release benchmark ran on an AMD Ryzen 9 5950X with the Core's
A2 example model (14,017 weights, no embedded `weights_hash` claim) and the
locally mounted Guitar-TECHS stereo prerecorded DI. It used 48 kHz, 128-frame
callbacks (2.6667 ms budget), 1,000 warm-up calls, and 5,000 measured calls.
The reported percentage is the entire NAM processor-call time divided by that
single callback budget, not incremental CPU over a dry path or a device DSP
meter:

| Metric | Result |
| --- | ---: |
| p50 / p95 / p99 / p99.9 / maximum callback budget | 5.0818% / 5.8108% / 6.9924% / 8.9298% / 18.8202% |
| Deadline misses | 0 / 5,000 |
| Load plus prewarm | 16.7647 ms |
| Wrapper scratch | 1,024 B |
| Model weight payload lower bound | 56,068 B |
| Reported model-memory lower bound | 57,668 B |
| Process RSS change after model load | 3,358,720 B |

Host load averages before and after that run were 3.97/5.34/6.43 and
4.36/5.28/6.36, respectively. The 18.8202% maximum is a scheduler-sensitive
single-block outlier; this single desktop run is preliminary and does not
establish sustained real-time performance on Android, Linux audio hardware, or
Windows. The RSS delta includes Core/runtime overhead and is not attributable
solely to the model. Native parser/hash and runtime tests pass, and
`make -s windows-cross-build` successfully compiles the Core runtime and
benchmark for MinGW; no physical Windows execution was performed.

The control-thread API also accepts a bounded owned serialized document through
`NamAmpModel::load_document()`. Its native regression compares 4,096 prerecorded
Guitar-TECHS frames against file-backed loading and requires bit-identical
output; it also rejects an over-limit document and verifies valid and false
`weights_hash` claims. This API enables worker/offline hosts without filesystem
mounting, but does not itself connect NAM to browser playback or the
AudioWorklet.

A post-loader Release rerun on the same CPU, local A2 example, prerecorded
48 kHz stereo DI, 128-frame/2.6667 ms budget, 1,000 warm-up and 5,000 measured
callbacks reported the following whole NAM-call budget use:

| Input compensation | p50 / p95 / p99 / p99.9 / maximum | Deadline misses | Load + prewarm | Model-load RSS increase |
| --- | ---: | ---: | ---: | ---: |
| 0 dB | 5.6229 / 6.1963 / 7.1053 / 11.8005 / 17.4069% | 0 / 5,000 | 17.0369 ms | 3,440,640 B |
| +6 dB | 5.7140 / 6.2177 / 6.8754 / 8.6650 / 12.0108% | 0 / 5,000 | 23.1717 ms | 3,461,120 B |

Both routes reported a 56,068 B weight-payload lower bound, 1,024 B wrapper
scratch, and 58,188 B reported model-memory lower bound. Core activation/history
storage and allocator overhead are not fully accounted for by that lower bound.
Host load was not recorded for this rerun; single-run timings are preliminary,
not a stable incremental CPU comparison or a target-device guarantee. These
measurements describe the existing native NAM effect, not extra DSP work from
the in-memory loading API.

WASAPI decodes supported endpoint PCM once into float32, converts mismatched
capture rates only at the input boundary to its fixed 48 kHz engine, keeps all
effects in float32, resamples to the render-device rate only at the final
output boundary, and encodes PCM once. Equal-rate 48 kHz capture/render routes
bypass both resampler FIFOs and retain the existing callback block boundaries.
Browser AudioWorklet also uses Float32. Linux JACK now keeps the graph at 48 kHz
and adapts mismatched 8–192 kHz server rates only at the input and final-output
boundaries. Android's tested PCM16 bridge is not yet integrated into an app or
device host. A NAM stage performs no ADC/DAC or PCM conversion.

### Android Oboe preset-graph stub integration (2026-12-21)

The native graph test now compiles the real `AndroidOboeFullDuplex` adapter
against the repository's local Oboe stub and passes
`WasapiPresetGraphProcessor::process_callback` directly to it. On 48 kHz stereo
128-frame Float32 streams, the prepared Clean Boost test graph switched scenes
while the same pair stayed open. Four callback blocks remained finite and
audible, with minimum block energy 0.015779, largest adjacent-sample change
0.000390321, zero callback allocations, 0 B adapter conversion workspace, and
5,989 B reported graph runtime memory. The PCM16-edge test processed 128 aligned
frames with zero allocations and 2,048 B of fixed decode/encode workspace. PCM
conversion remains only at the host input and output; no conversion or extra
effect stage was added. These are small portable contract tests, not Android
device measurements or a complete application graph UI.

The separately timed Android Float32 bridge-plus-preset-graph test on this
Release host reports p95 0.025125% and maximum 0.874125% of a 2.6667 ms callback
budget across 20,000 calls, with zero deadline misses and allocations. The
standalone Oboe-boundary bridge benchmark reports Float32 p95 0.012000% with
0 B workspace, and PCM16-boundary p95 0.093000% with 2,048 B workspace; each
has zero misses/allocations. The Oboe-plus-graph integration case itself is not
separately timed, these figures are single-host runs without recorded load, and
none establishes physical Android CPU, latency, routing, or sustained behavior.

### WASAPI device-rate adaptation (2026-12-16)

The pinned [ToneGrid DeviceRateProcessor source](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/DeviceRateProcessor.cpp)
and [header](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/DeviceRateProcessor.h)
use a 48 kHz engine, accept integer endpoint rates from 8–192 kHz, bypass
conversion at 48 kHz, and keep rate conversion at the stereo graph boundary.
The wrapper also probes its resampler for latency and reports the peak frame.
TabletFX implements an independent bounded 12-tap, 64-phase windowed-sinc
converter; it does not copy ToneGrid code. Capture conversion maps the input
device rate to 48 kHz, and render conversion maps 48 kHz to the output device
rate. Only mismatched sides allocate a converter, its coefficient table, and
scratch; coefficients and ring storage are prepared before the stream starts.
The callback path performs no converter allocation. The equal-rate fast path
decodes directly into the float capture ring, invokes the callback with the
original output block size, and encodes directly from the final float block.

On the AMD Ryzen 9 5950X x86_64 host, GCC Release, the focused portable test
streamed a 44.1→48 kHz stereo converter for 20,000 128-frame blocks. An earlier
run measured **78.480 ms** total (**0.14715%** average one-core real-time CPU),
with p50/p95/p99/p99.9/max callback-budget use of
**0.14325/0.14438/0.23888/0.40916/1.66466%**. The final full-suite run measured
**85.934 ms** total (**0.16113%** of the 53.333 s audio duration), with
**0.13688/0.25238/0.30788/0.70088/10.85843%** at those percentiles of a 2.667 ms
deadline. The maximum remained below the deadline; host-load metadata was not
captured, so both are single desktop runs. The stereo converter used
**7,168 B** for its 512-frame FIFO and coefficient table, plus a **112 B**
object; it made **0** allocations in the measured path. Its input lookahead was
**8 frames at 48 kHz**. The corresponding 48→44.1 kHz converter reports
**7 output frames** of lookahead.

The minimum supported 8 kHz capture case is also covered with 64 stereo packets
of 128 input frames each. Each packet expands sixfold into 48 kHz, so the
preallocated conversion scratch is **810 stereo frames / 6,480 B** (768 output
frames plus 42 frames of filter lookahead); PCM decode scratch is **1,024 B**.
With the 7,168 B converter FIFO/table and 112 B adapter object, the known input
boundary working storage is **14,784 B**, excluding the capture ring and other
backend state. The test drains each packet into the engine-rate ring, verifies
the expected frame ratio and no steady underfeed, and measures **0 callback
allocations**. This 8 kHz regression verifies memory sizing and continuity, not
worst-case 8 kHz CPU timing.

That is about **0.325 ms** combined filter lookahead for the 44.1/44.1 kHz
capture/render example, excluding endpoint buffers, event scheduling, and any
physical round trip. Equal 48 kHz devices add zero resampler lookahead and
preserve the old block boundaries. These are a single desktop timing run and
filter-lookahead estimates, not hardware DSP use or a physical latency test.

Focused automated checks verify bit-exact equal-rate copies, frame counts and
440 Hz continuity for 44.1→48 and 48→44.1 kHz, 30 kHz rejection when reducing
96→48 kHz, supported-rate/channel validation, and zero callback allocations.
The final `make -s test` passed all 216 CTests; the separate `make -s
test-windows-host` and `make -s test-wasapi-nam-model-route` checks passed 9/9
and 1/1. `make -s windows-cross-build` passed the earlier 295-target build and
rebuilt all 37 pending MinGW steps after the final WASAPI edits, including the
backend and Windows host. No physical Windows endpoint was available, so
different-rate capture/render playback, sustained clock-drift behavior, and
electrical round-trip latency remain manual checks.

### Linux JACK fixed-rate graph adaptation (2026-12-21)

The Linux JACK prepared-preset bridge now runs the graph at **48 kHz** for
server rates from **8–192 kHz**, mono or stereo. It reuses the portable
Float32 rate adapter through a platform-neutral header. At mismatched rates,
input is converted once at the JACK graph boundary and the final graph output
is converted once back to the server rate. At equal 48 kHz the adapters are
bypassed with zero adapter memory and zero reported adapter lookahead. Effect
switches retain converter state; the graph contains only shared Float32
processing and never performs per-effect ADC/DAC, PCM, or rate conversion.
JACK/server remains responsible for the physical interface's ADC/DAC and PCM
format.

`make -s test-linux-jack-preset-graph` passes the local Guitar-TECHS DI through
the A2 NAM model at 44.1 kHz, with 2,000 measured 128-frame callbacks after
128 warm-up callbacks. On the Linux x86_64 Ryzen 9 5950X Release host, that
whole-route run measured **7.49583% p95** and **12.16678% maximum** of the
2.902 ms device callback budget, with **0/2,000** deadline misses, callback
allocations, silent callbacks, or converter underflow frames. The reported
route memory was **85,292 B**, including **10,624 B** of rate adapters and a
**4,464 B** Float32 workspace. The adapter's **15 device frames** of filter
lookahead are about **0.340 ms at 44.1 kHz**; endpoint buffers, scheduling,
device latency, and physical round trip are excluded.

The same test runs a generated 440 Hz Float32 input through a simple Clean
Boost graph at 8, 44.1, 48, 96, and 192 kHz for 512 callbacks per rate and
switches effects halfway through. p95 callback-budget use was **0.23769%,
0.30836%, 0.02438%, 0.78008%, and 0.77400%**, respectively. Every case had
zero deadline misses, allocations, and converter underflows; all output blocks
remained audible, and the 48 kHz route used **0 B** of rate-adapter storage.
These are one-host software measurements, not JACK/PipeWire physical-device
DSP guarantees or sound-quality claims. Native WASAPI processor tests, the
MinGW Windows preset-host build, and its Wine CLI smoke pass; physical Windows
endpoint playback remains unverified. Linux device-clock drift compensation,
physical JACK/PipeWire routing, round-trip latency, and listening checks remain
manual.

## ToneGrid-inspired NAM Amp Normalization and Amp EQ (2026-12-16)

The fixed-state post-model processor is attached to `NamAmpModel` and runs on
its mono float32 model output before that result is copied to the stereo host
buffer. It keeps the existing single decode/encode boundary: no effect performs
PCM conversion or ADC/DAC work. Both options are disabled/neutral by default.
Normalization is static metadata correction, not a level detector, compressor,
or limiter: it targets −18 LUFS, clamps automatic correction to ±12 dB, then
adds an optional ±24 dB manual trim. Gain ramps linearly from unity over 25 ms.

The 2026-12-23 audit rechecked the pinned ToneGrid source paths for
[AmpNormalizationProcessor](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/AmpNormalizationProcessor.h),
[output nodes](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/OutputDspNodes.h),
[output parameters](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/OutputDspParameters.h),
[NAM metadata loading](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Content/Amps/NamAmpLibrary.h),
and [level calibration](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/LevelCalibration.h)
at commit `d1c6c58d9d4c36f3e6686228d0570c43df66004e`. In Multifx, explicit
per-stage normalization enable/trim controls the post-model static gain;
`metadata.Tonegrid_Normalization.trim_db` remains read-only inspector evidence
and is not copied into user settings. A valid embedded `input_level_dbu`
contributes a separate pre-model correction only when an exact host input
reference is supplied. `output_level_dbu` is parsed and reported for metadata
status but is not used to set output gain or turn dBFS meter values into dBu.
Missing/unmatched input reference remains neutral, and no calibrated output
mapping or live electrical output measurement is implemented. These paths stay
separate; no DSP behavior change was needed.

The model-attached EQ uses fixed 150 Hz Bass, 425 Hz Mid, and 1.8 kHz Treble
bands (each ±12 dB), optional 20–500 Hz Low Cut and 2–20 kHz High Cut, a
parametric Low Mid (80–2,000 Hz, ±12 dB, Q 0.3–4), Presence (400–12,000 Hz,
±12 dB, Q 0.3–4), and a Depth low shelf (40–250 Hz, ±6 dB). Coefficients are
prepared off the callback; the EQ wet path ramps over 25 ms. The implementation
is independently authored from the pinned ToneGrid source parameter map; no
ToneGrid code or content is copied. Bypass advances NAM and filter state while
the output remains bit-exact dry. Prepared graph replacement crossfades over
256 frames and retains the old graph through its last callback, but the app has
not yet wired full model preset loading or all host routes.

On an AMD Ryzen 9 5950X Release build, with the A2 Core example and local
Guitar-TECHS stereo DI, 48 kHz / 128-frame calls (2.6667 ms deadline), 1,000
warm-up and 5,000 measured callbacks per profile, the measured post-stage costs
were:

| Profile | State | Fixed latency | Callback budget use (p50 / p95 / p99 / p99.9 / max) | Misses |
| --- | ---: | ---: | --- | ---: |
| Metadata normalization | 512 B | 0 samples | 0.0030% / 0.0034% / 0.0034% / 0.0068% / 0.0075% | 0 / 5,000 |
| Eight-filter Amp EQ | 512 B | 0 samples | 0.0773% / 0.0780% / 0.0889% / 0.2677% / 0.5760% | 0 / 5,000 |
| Normalization + Amp EQ | 512 B | 0 samples | 0.0791% / 0.0799% / 0.0882% / 0.2951% / 0.5749% | 0 / 5,000 |

The combined NAM plus post-stage model call used 5.1159% / 5.6206% / 6.2338%
/ 8.9511% / 9.2695% of the callback budget and missed 0 / 5,000 deadlines.
Preparing the replacement model took 15.3439 ms. Two model processors require
116,360 B of reported processor state, with 3,072 B of switch workspaces and
120 B switcher storage. The prepared overlap p95 was 11.3662% of the deadline,
with 0 / 512 misses. Process RSS grew 3,436,544 B after first-model loading and
1,859,584 B after loading the second model; these RSS deltas include Core and
runtime allocations and are not exact model-owned bytes. Host load averages
were 8.87/9.33/8.57 before and 8.67/9.24/8.56 after the run, so timings are
preliminary desktop measurements and need a quieter repeat. `make -s
test-nam-post-processor` and `make -s test-nam-model-runtime` pass, and the
shared implementation plus benchmark cross-compiles with MinGW; browser/WASM
and Windows live-host integration remain open.

## ToneGrid-inspired Tone Tilt and ADT Spread (2026-12-16)

These are independently authored effects inspired by the audited ToneGrid
control roles; no ToneGrid source or assets were copied and no sound/DSP parity
is claimed. Tone Tilt is in the existing Equalizer row with a fixed prewarped
1 kHz pivot, neutral 0 dB default, ±6 dB range, and a 20 ms gain ramp. Its
processing adds no fixed latency or dynamic sample storage. The bypass path
advances its first-order filter state while leaving the dry samples unchanged,
so enabling it does not expose a cold filter. Its native state reports 128 B.

ADT Spread is a mode of the existing Stereo & image Enhancer row, leaving the
picker at 162 rows. Defaults are 15 ms signed offset, 25% wobble, 130 Hz
crossover, wobble/crossover/diffusion enabled, and 100% wet. The effect keeps
the original stereo side signal at zero offset, keeps low frequencies centered
with a fourth-order Linkwitz-Riley split, and applies a project-authored
fractional high-band offset of up to ±24 ms with bounded ±1.2 ms, 0.3 Hz wobble
and optional six-stage all-pass diffusion. Parameter sections ramp over 25 ms;
gain/crossover and offset changes are smoothed. The direct path has zero fixed
algorithmic latency; the default 15 ms delay is the intended side-generation
offset. The enhancer reports 5,336 B of object plus owned delay storage in this
48 kHz stereo build. While bypassed, it advances the crossover, wobble, delay,
and diffuser state but leaves dry input bit-identical. This costs measurable
CPU while off, but avoids replaying pre-bypass audio when re-enabled.

On a Release build of an AMD Ryzen 9 5950X, the native benchmark processed
48 kHz stereo in 128-frame blocks (2.667 ms deadline), with 2,000 warm-up and
5,000 measured blocks. It reports elapsed processor time as a percentage of
one callback budget:

| Processor | p50 | p95 | p99 | p99.9 | Maximum | State bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Tone Tilt, fixed 1 kHz | 0.0390% | 0.0390% | 0.0709% | 0.2775% | 0.7605% | 128 |
| Existing complementary Shelf/Tilt EQ reference | 0.0443% | 0.0450% | 0.0776% | 0.2081% | 0.2839% | 128 |
| Existing Enhancer Stereoizer reference | 0.0510% | 0.0698% | 0.0713% | 0.2202% | 0.3045% | 5,336 |
| ADT Spread, active | 0.3195% | 0.3203% | 0.3851% | 0.5621% | 0.6416% | 5,336 |
| ADT Spread, bypass state warming | 0.3702% | 0.4215% | 0.5152% | 0.6057% | 4.3007% | 5,336 |

In this matched run, active ADT used 0.2505 percentage points more callback
budget than Stereoizer at p95 (6.68 µs of 2.667 ms); bypass state warming used
0.4215% (11.24 µs). Tone Tilt and the complementary EQ reference are from the
separate 5,000-block run shown above. These are single-run desktop
microbenchmarks, not device guarantees; the 4.3007% bypass maximum is a timing
outlier, so p95 is the more useful comparison. Native processing tests and
portable WASAPI tests report zero processing/callback allocations. Native
tests cover fixed pivot and neutrality, stereo preservation, mono-safe lows,
signed/fractional delay, continuous wobble, parameter ramps, reset, long
bypass state warming, bit-identical dry samples, and zero allocations.

HeadlessChrome 151 browser/WASM Play and scene tests used the local 48 kHz
stereo Guitar-TECHS DI. Tone Tilt's +6 dB test recorded 0.02244 RMS output
difference; its 256-frame effect and saved-scene transitions stayed below the
measured sample-step threshold (0.00596 maximum versus 0.02245 allowed), had no
silent transition block, and did not restart the worklet. ADT Spread recorded
0.04999 RMS stereo difference. On a 40 Hz dual-mono capture, its side-to-mid
RMS ratio was 0.00805 (0.8%). The ADT effect and saved-scene transitions also
passed the 256-frame continuity checks without silent blocks or worklet
restart. Chain memory remained 102,693,972 B and WebAssembly memory remained
120,848,384 B across scene changes. A separate browser regression fed 50 ms of
440 Hz dual-mono audio while active, then 100 ms of silence while bypassed
(longer than the 25.2 ms maximum delay), then re-enabled on silence; resumed
peak was 0, with no stale-audio burst or AudioWorklet restart.

`make -s test-shelf-tilt-eq`, `make -s test-enhancer`,
`make -s test-windows-shelf-tilt-eq`, `make -s test-windows-adt-spread`,
`make -s web-test-shelf-tilt-eq`, `make -s web-test-adt-spread`, and
`make -s windows-cross-build` pass. The Windows cross-build compiled all 140
targets, including the live host and both focused tests. These portable
Windows-route tests run on Linux; physical Windows endpoint playback and human
listening remain manual. Full 13-stage preset/graph replacement is incomplete.
The browser native-v2/v3 importer now applies its supported subset, including one
final NAM stage bound to an already-loaded local model by exact SHA-256; the
model is selected and loaded separately while playback is stopped. Local-guitar
HeadlessChrome coverage confirms 256-frame preset/scene transitions, including
replacement with a preset that omits NAM, with no silent blocks, no non-finite
output, no Worklet restart, and unchanged chain and WASM memory. Its latest
coarse 1 ms timing sample is 37.5% p95 / 75% p99 / 150% maximum of the 2.667 ms
block budget; the timer outlier is not a callback-deadline guarantee. Windows
WASAPI and Linux JACK preset-graph adapters exist and have portable callback
tests. Android has a tested PCM16 endpoint bridge and direct Float32 callback
contract, not a complete app/device host. The audio graph keeps one Float32
stream between effects: WASAPI/Android decode endpoint PCM once at capture and
encode once after the final stage; Linux JACK only interleaves or deinterleaves
Float32 planes; browser Worklet inputs and outputs are Float32. Physical ADC/DAC
conversion happens at the hardware interface, not between software effects.
Sample-rate adaptation, when required, remains at the host input/output
boundary.

## Fender Tone Master Pro Diatonic Harmonizer range extension (2026-12-15)

The official Tone Master Pro Model Guide v1.1.100 / Rev. A (printed p. 67 / PDF
p. 69) describes a Diatonic Harmonizer with 22 Pitch options spanning −1 to
+2 octaves, 12 keys, nine scales, and a single-note recommendation. The guide
does not publish the individual pitch options, tracking quality, latency, or
DSP cost. Fender's current listed firmware history was checked through
v1.8.87 (2026-11-23); its latest notes do not mention this effect. The newer
Guide H and installed firmware were not verified.

TabletFX's project-authored monophonic tracker now accepts −7…+14 scale
degrees in the categorized browser/WASM, offline CLI, and Windows WASAPI
routes. The default remains +2. Scale degrees map to −12/+24 semitones only
for seven-note scales; pentatonic and custom scales do not match Fender's
22-choice Pitch list one-to-one. This adds no voice, delay line, or process-time
allocation. At 48 kHz stereo, reported core state is 1,026,976 B versus
1,024,664 B for the earlier ±7 profile (+2,312 B); active browser effect state
is 1,022,216 B versus 1,020,012 B (+2,204 B). Nominal shifter buffering remains
256 samples (5.333 ms); the 1,024-sample detector plus shifter estimates
1,280 samples (26.7 ms) to first-note response before host buffering, above the
project's provisional 20 ms target.

The portable Windows processor test ran on Linux with 48 kHz stereo and
128-frame callbacks (2.6667 ms budget), 10,000 measured calls. It reported
p50/p95/p99/p99.9/max of 14.7042/19.2223/22.4005/28.5990/51.0329% of one
callback budget, 0/10,000 observed deadline misses, zero callback allocations,
and 1,026,976 B effect state. Host load was elevated near the run; these are
whole selected-route timings on this desktop, not incremental harmonizer cost,
physical Windows performance, or a device guarantee. A second focused run
reported p50/p95/p99/p99.9/max of
14.6738/19.6408/24.1454/49.1342/63.3074%, again with 0/10,000 observed misses,
zero allocations, and 1,026,976 B state. The change between runs reinforces
that this loaded-host measurement is preliminary rather than a stable DSP
percentage. The browser Play test on
48 kHz stereo prerecorded Guitar-TECHS DI verified the +14 setting changes
output (RMS difference 0.0237221903; 96,866 changed samples) and custom-scale
playback (RMS difference 0.0238308094; 97,634 changed samples); active effect
state was 1,022,216 B. The MinGW cross-build compiles the Windows host and test
but does not verify physical endpoint playback. The expected first-note delay
and human sound quality still need live-device and listening checks. No Fender
DSP, tracking, settings, or sound parity is claimed.

## Fractal FM9-family Three-Voice Synth Windows WASAPI route (2026-12-14)

The Windows host now exposes the existing project Synth at Pitch ID 78 as
`--effect fractal-three-voice-synth`, using the current project config and
per-voice controls during startup. It adds no new DSP stage, effect state,
callback allocation, or fixed sample-path latency. The route retains the
existing 96 kHz maximum. Physical Windows endpoint playback has not been run.

The focused Linux Release WASAPI processor test processed a local prerecorded
48 kHz stereo Guitar-TECHS DI (48,000 frames), then cycled its 128-frame blocks
through 3,000 warm-up and 20,000 measured callbacks. This configured run used
Bass tracking and the parsed project CLI settings; the test also separately
checks the unchanged Guitar/Sawtooth/50%-Mix default. Across four runs,
active-route p50/p95/p99/p99.9/maximum ranges were
11.4460–12.1998/15.6597–16.4551/17.6724–27.4511/21.7532–41.1971/43.7630–90.5113%
of the 2.6667 ms callback budget. Every run had 0/20,000 wall-deadline misses,
zero callback allocations, and 1,030,632 B reported effect state. A separate
single-run deterministic F♯0 core benchmark measured p95/p99 at 14.7169/17.3806%
with zero allocations and deadline misses. The four measured route runs show host
timing spread and overlapped native checks and MinGW compilation; treat their
percentiles as preliminary until repeated in a controlled low-load window. Neither
measurement establishes incremental WASAPI overhead, target-device performance,
or Fractal DSP usage.
Focused CTest and the MinGW Windows host/test cross-build pass.

## HeadRush Prime Vocal Harmony synchronized root-guide route (2026-12-12)

The project-authored Diatonic Harmonizer at Pitch picker index 115 now accepts
one synchronized stereo stream: left is the vocal program and right is a
monophonic guitar/root-note guide. Learn uses the right channel to select the
scale key; vocal pitch tracking stays on the left. Browser/WASM and the Windows
WASAPI host expose the route. The normal program-input/manual-key mode remains
the default. This is not HeadRush's algorithm or four-voice control surface,
and it does not extract chords from the guitar. Prime's model-specific control
table, tracking behavior, DSP, and latency remain unknown.

At 48 kHz the route adds a fixed 4,096-sample guide history ring (16,384 B);
the native harmonizer state is 745,416 B and active WASM effect memory is
740,452 B. Windows' processor object is 6,688 B and reuses its existing 512 B
detector scratch; browser/WASM reuses the chain's existing 32,768 B scratch
region. Native, WASM, and Windows processing tests report no callback
allocations. The route adds no fixed audio-path delay. The guide-to-key response
bound, including tracking/confirmation and the existing 256-sample shifter
latency, is 1,024 samples (21.333 ms) for the tested C4 guide and 1,664 samples
(34.667 ms) for the tested low C2 guide. These are control-response bounds,
not Prime hardware latency or independent-device synchronization guarantees.

Two focused WASAPI callback test runs each processed 188 blocks and matched the
shared DSP exactly, learned C from the right-channel guide, and reported zero
callback allocations. The first mean/p95 was 782.844/868.434 microseconds
(29.36/32.57% of the 2.667 ms block budget); the repeat was
814.326/1,749.287 microseconds (30.54/65.60%). This spread shows substantial
host scheduling contention; the latter is a useful observed stress sample, not
a stable device estimate. These are processor tests, not physical Windows
endpoint playback.
HeadlessChrome 151 Play on a stereo fixture built from the existing local
Guitar-TECHS DI plus a synchronized C4 guide captured four active runs. The
guided-versus-default-key RMS difference was 0.0216202 in the first recorded
run and 0.0037880 on the repeated run; the latter peak was 0.0902615 and the
guide was 261.625565 Hz. Both runs detected the routing change. Capture timing
affects this comparison, so it is only a route smoke test, not a sound-quality
measurement.

The paired native benchmark ran during heavy host contention. At 48 kHz stereo
with 128-frame callbacks, p50 callback-budget use was 15.854% without the guide
and 18.535% with a midrange guide (+2.681 percentage points); the low-guide
profiles were 17.355% and 24.752% (+7.397 points). p95 ordering varied between
profiles (47.222/27.019% midrange; 25.584/32.577% low), with 2/5,000 misses in
unguided midrange and 1/5,000 in guided low. Scheduling noise makes these runs
unsuitable for a stable incremental CPU estimate. The actual route has been
measured, but target-device CPU headroom remains unknown. A preceding broad
native run before this guide-only CTest was registered passed 168/169 CTests;
its single failure was the existing Tesselator WASAPI timing guard (one missed
callback under the same loaded host). The focused harmonizer and newly
registered guide-host CTests, browser/WASM, and MinGW Windows cross-build
checks pass. Human listening and physical Windows playback remain manual.

## Fractal FM9-family Formant Control software Expression source (2026-12-12)

The November 2026 Fractal Audio Blocks Guide, printed p. 51, says Formant
Control can be assigned to an LFO, expression pedal, or another modifier source.
It places Start, Mid, and End at the minimum, center, and maximum positions.
The Guide publishes no Formant-specific control range/default, scaling law,
DSP cost, or latency. Exact FM9 Mark II Turbo applicability and installed
firmware remain unknown. [Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=52)

The existing project-authored Formant Filter at Filters & wah picker ID 43
keeps Manual as the default and adds a software Expression source. In three-
vowel mode, normalized software position 0.0/heel maps to Control 0% and
1.0/toe maps to Control 100%. The browser slider changes position interactively;
the offline CLI and Windows WASAPI live host accept a static startup position.
The existing 10 ms parameter transition remains. The software input adds no
per-sample expression calculation, audio buffer, fixed latency, or process-time
allocation; the physical expression pedal/MIDI input route is not implemented.
These mappings are project-authored and do not claim Fractal modifier mapping,
settings, algorithm, or DSP parity.

`make -s test-formant-filter` passes the native source-selection, heel/toe,
manual-equivalence, sanitization, state-size, and no-allocation checks. The
offline CLI regression confirms heel and toe output each match the equivalent
manual Control endpoint within 0.000001 maximum sample error. The full
`make -s web-test-formant-control-lfo` passes documentation validation, fixture
and descriptor checks, Chrome startup, all 168 CTests (including the CLI
regression), WASM build, and HeadlessChrome 151 Play with 48,000 frames of
local prerecorded Guitar-TECHS DI. Its six captures cover manual, LFO, bypass,
and expression endpoints; heel-to-toe output-difference RMS is 0.0554548,
output peak is 0.1620754, and active WASM effect memory is 676 B. This is an
output-change check, not a listening-quality or Fractal-parity result.
`make -s test-windows-host` passes 1/1; its 48,000-frame local-guitar callback
matches the shared processor exactly, reports 696 B effect state, and performs
zero callback allocations. `make -s windows-cross-build` passes all 108 MinGW
build steps. Physical Windows endpoint playback and physical controller input
remain untested.

The matched Release benchmark on an AMD Ryzen 9 5950X used 48 kHz stereo,
128-frame callbacks (2.6667 ms budget), 2,000 warm-up and 5,000 measured calls.
It reports isolated processor-call time as a percentage of one callback budget:

| Profile | p50 / p95 / p99 / p99.9 / max (%) | State |
|---|---:|---:|
| Three-vowel Manual Control at 75% | 0.0964 / 0.0968 / 0.1631 / 0.3473 / 0.7650 | 696 B |
| Software Expression at 75% | 0.0964 / 0.0975 / 0.0979 / 0.3266 / 0.4485 | 696 B |

The single-run p95 difference is +0.0007 percentage points; that does not
resolve a stable incremental CPU cost. The measured maximum for both profiles
is below the callback budget. Active browser state is 676 B, 8 B above the
previous published 668 B state. These figures describe this isolated project
processor on one desktop CPU; they are not full-chain/device CPU, a real-time
guarantee, or Fractal DSP usage. Sustained target-device timing, physical
expression-controller input, hardware comparison, and human listening remain
open.

## Fender Tone Master Pro Seamless Tap Tempo — project-authored standard Delay control (2026-12-11)

Fender's firmware history, checked 2026-12-11, lists v1.8.87 (2026-11-23).
It says v1.8.45 (2026-06-03) added a Global Settings preference for seamless
Tap Tempo for Delays; the preference was added to Pro Control in v1.8.58
(2026-07-15). The release page publishes no algorithm, BPM bounds, eligible
delay-model list, default, transition behavior, DSP cost, or latency. The
installed device firmware is unknown, and Fender requires Pro Control and the
device to use matching firmware. The product feature is therefore source
evidence only, not implementation or sound parity.

TabletFX adds a project-authored Tap Tempo button to the existing standard
Delay at picker ID 21. The browser and Windows live host estimate tempo from
the rolling median of up to four tap intervals, project-bounded to 200–3,000 ms
(20–300 BPM). First tap starts measurement; an interval outside that range
clears the estimate. A valid tempo selects the existing Tempo Sync mode. The
existing delay head transitions over 10 ms while preserving echoes already in
flight; the same delay line is reused. The native fixed-storage estimator is
56 B. Existing Delay processor state is 768,832 B natively and active browser/
WASM effect state is 768,648 B. Tap tempo adds no delay ring, fixed audio
latency, callback allocation, or lock. These ranges and transition rules are
project choices, not Fender controls.

`make -s web-test-delay-tap-tempo` passes on HeadlessChrome 151 using the
existing local Guitar-TECHS DI at 48 kHz stereo / 48,000 frames. It checks tap
interval filtering, rolling-median estimate, WASM parameter delivery, tempo
division selection, finite Play output, and browser/native comparison. The
recorded tap sequence estimates 120 BPM; out-of-range taps clear the estimate
and a subsequent valid pair restarts it. Active effect memory is 768,648 B.
`make -s test-windows-host` verifies the native rolling median, 20/300 BPM
boundaries, too-fast/too-slow reset, CLI parsing, an audible delay retarget,
finite output, and zero callback allocations. `make -s windows-cross-build`
compiles the MinGW live host and tests. Physical Windows endpoint playback is
not verified.

Three paired processor-call benchmark runs on an AMD Ryzen 9 5950X Release
build used 48 kHz stereo / 128-frame callbacks (2.666667 ms budget), 3,000
warm-up and 20,000 measured callbacks. Each table entry is the median across
the three runs for p50/p95/p99/p99.9/max as a percentage of one callback
budget; each run had zero deadline misses and zero processing allocations.

| Profile | p50 / p95 / p99 / p99.9 / max (%) |
|---|---:|
| Existing standard Delay, no retarget | 0.108 / 0.215 / 0.243 / 0.568 / 5.011 |
| Tempo reconfigured every callback | 0.163 / 0.291 / 0.319 / 0.756 / 3.959 |

The stress profile includes the `configure_tempo()` call inside the timed
region and deliberately retargets every 2.667 ms (375 times per second), far
more often than human taps. Its median p95 is 0.076 percentage points above
the baseline, but this is a small set of desktop measurements with visible
run-to-run timing variation; it is not a device CPU estimate or Fender DSP
percentage. Sustained Android/Linux/Windows target-device timing and listening
remain manual.

## HeadRush Prime Compressor-category gain-reduction readouts — project-authored (2026-12-11)

Prime firmware v5.1.0 (August 2026) adds a Gain Reduction Meter to all effects
in its Compressor category. Cumulative v5.2.0 release notes (October 2026)
retain the v5.1 entry; the current Downloads page lists the v5.2 guide and
firmware. These sources do not name the compressor algorithms or publish meter
scale, timing, smoothing/hold, makeup reference, CPU, or memory. Installed Prime
firmware is unknown. The project readout is category-level UI inspiration, not
HeadRush algorithm or meter parity.

TabletFX reads its existing five Dynamics processors at IDs 5, 6, 23, 24, and
45. The first four expose current smoothed gain reduction excluding makeup;
the three-band compressor exposes the greatest current reduction across
unmuted bands, excluding their level controls. Disabled processors display
0 dB. This adds no compressor processing state, audio buffer, process-time
allocation, or fixed latency. Browser telemetry uses five float values and one
32-bit timing value in each of 512 ring entries: **12,288 B**. The browser
samples all five getters every 16 audio callbacks, about 23.4 Hz at 48 kHz /
128 frames. The Windows host publishes one lock-free atomic float snapshot for
its selected compressor.

`make -s bench-compressor-gain-reduction` on an AMD Ryzen 9 5950X Release build
processes five compressors at 48 kHz stereo / 128 frames (2.666667 ms deadline)
for 3,000 warm-up and 100,000 measured callbacks across five paired runs. The
five-compressor pipeline with five meter reads used a median **0.964488%** of
the callback budget; without reads it used **0.981955%**. The median paired
difference was **−0.006879 percentage points**, within run-to-run timing
variation, so this host test does not resolve a stable incremental meter cost.
The five existing compressor objects report 2,176 B total state; the accessor
adds 0 B per compressor. The browser playback smoke confirmed all five meters
respond to the local Guitar-TECHS DI, disabled readings return 0 dB, and audio
remains finite. Its sub-millisecond meter timer reported 0%, below its
resolution; the observed full callback peak was 37.5% of the deadline, not a
meter-only attribution. `make -s test-windows-host` checks Windows callback
publication without allocation, and `make -s windows-cross-build` compiles the
Windows live host. Physical Windows playback and sustained target-device CPU
remain unmeasured.

## Fractal FM9-family Multi-Delay wet Ducker — 2026-12-10

The November 2026 Fractal Audio Blocks Guide, printed p. 65, documents
Threshold, Attenuation, and Release Time; 0 dB attenuation defeats ducking and
20 dB is an example, not a default or limit. Its Quad-Tap, Quad-Parallel, and
Quad-Series diagrams include a Ducker (printed pp. 63–64). It gives no numeric
bounds/defaults, detector law, attack behavior, or exact routing position.
Exact FM9 Mark II Turbo applicability and installed firmware remain unknown.

TabletFX adds a project-authored wet-output gain stage to the existing Delay
ID 72. It supports only Quad-Tap, Quad Parallel, and Quad Series. Project
defaults are −30 dBFS threshold, 0 dB attenuation (off), and 250 ms release;
the project ranges are −90…0 dBFS, 0…36 dB, and 1…5,000 ms. Detector and gain
attack use a fixed 5 ms coefficient chosen by this project; there is no UI
Attack control. The detector tracks the absolute sample peak of the
pre-input-gain mono average, and the smoothed gain scales wet output after
delay feedback writes. Dry output and the feedback network are unaffected.
The additions use 40 B of object state, no
new audio buffer, no fixed sample latency, and no `process()` allocation.

`make -s bench-fractal-multitap-global-mix` measured matched off/12 dB profiles
on an AMD Ryzen 9 5950X Release build at 48 kHz stereo, 128-frame callbacks
(2.666667 ms budget), with 3,000 warm-up and 20,000 measured callbacks. Each
entry is p50/p95/p99/p99.9/max as a percentage of one callback deadline; all
six profiles reported 0/20,000 deadline misses.

| Topology | Ducker off p50/p95/p99/p99.9/max (%) | 12 dB active p50/p95/p99/p99.9/max (%) | p95 delta |
|---|---:|---:|---:|
| Quad Parallel | 0.1485 / 0.1507 / 0.2299 / 0.4316 / 26.8883 | 0.1519 / 0.1541 / 0.2370 / 0.4871 / 0.7298 | +0.0034 percentage points |
| Quad Series | 0.1459 / 0.1481 / 0.2419 / 0.4744 / 1.3928 | 0.1549 / 0.1579 / 0.2539 / 0.8374 / 2.6356 | +0.0098 percentage points |
| Quad-Tap | 0.1365 / 0.1384 / 0.1406 / 0.5603 / 2.0884 | 0.1448 / 0.1493 / 0.2659 / 0.8153 / 2.4192 | +0.0109 percentage points |

The active p95 shares in this single host run are 0.1493–0.1579% of the
2.666667 ms callback budget. The parallel off-profile maximum contains a
scheduling outlier, so the maxima do not represent stable per-effect cost.
These isolated processor-call percentages are not whole-chain CPU, target
device performance, or Fractal hardware DSP meters. The matched p95 deltas are
small but should be treated as one-run measurements, not a universal cost.

`make -s test-fractal-multitap-global-mix` covers disabled identity, threshold
behavior, wet-only scope, release recovery, all supported/unsupported
topologies, bounds, reset, feedback-loop isolation, finite output, and zero
processing allocations. `make -s web-test-fractal-multitap-global-mix` runs
HeadlessChrome with existing local prerecorded stereo Guitar-TECHS DI; active
Ducker changes the Play capture on all three supported topologies, while a
dry-only capture remains identical. The Windows shared-core build and host
processor checks are recorded in `IMPLEMENTATION_CHECKLIST.md`.

## Fractal FM9-family Multi-Delay Diffusor output filters, spread, Filter LFO, and input swell — 2026-12-10

The November 2026 Fractal Blocks Guide, printed pp. 67–68, documents separate
L/R Diffusor output-filter Frequency (100–10,000 Hz) and Q, Master Filter
Frequency/Q, and Stereo Spread. It describes zero as mono, 100 as full stereo,
and negative spread as reversing the sides. Printed pp. 67–68 also describe
Threshold/Attack/Release input-envelope swell and say those follower controls
work like the input envelope on other effect types. Printed p. 65 gives a
−100…0 dB Threshold range and illustrates −70 dB / 400 ms Attack / 15 ms
Release; the follower law and numeric Attack/Release bounds are not published.
It does not publish Q bounds, most defaults, filter laws, or LFO ranges. Exact
FM9 Mark II Turbo applicability and installed firmware remain unknown.

TabletFX adds project-authored L/R output BPFs after its existing four-stage
all-pass chain, followed by project mid/side spread. Frequency is 100–10,000 Hz
(1,000 defaults), Q is 0/off–8 (zero defaults), Master Frequency is 0.25–4×,
Master Q is 0–2×, and spread is −100…+100% (zero/mono default). These values,
the RBJ constant-peak law, and the four-stage topology are project choices,
not Fractal parity. The separate project-authored output Filter LFO uses ten
waveforms, a 0–180° right-side phase offset (90° default), free 0.05–10 Hz or
tempo-synced rate, and 0–1-octave depth (zero default). It modulates only
enabled output filters and shares the existing fixed-size LFO phase state.
The new wet-only input swell is Off by default: project Threshold −100…0 dB
(−70 dB default), Attack 1–5,000 ms (400 ms default), and Release 1–5,000 ms
(15 ms default). A one-pole absolute-value follower tracks the post-input-gain
signal and controls only the send into the first all-pass stage. The dry path
and existing feedback tails are unchanged. Its transfer curve, upper
reference, placement, bounds, and defaults are project-authored choices, not
Fractal parity. At 48 kHz stereo, the complete object-inclusive Multi-Delay
state is 541,144 B (+152 B from the Ducker checkpoint and +40 B from the
previous Diffusor output-LFO state). It adds no delay buffer, fixed audio
latency, or process-time allocation.

The focused Ryzen 9 5950X Release benchmark used 48 kHz stereo and 128-frame
callbacks (2.666667 ms budget), 3,000 warm-up and 20,000 measured callbacks.
Values are p50/p95/p99/p99.9/max as percentages of one callback deadline.

| Profile | CPU share (%) | Misses |
|---|---:|---:|
| Diffusor filters off | 0.1200 / 0.1256 / 0.2040 / 0.4376 / 8.7194 | 0/20,000 |
| Both filters active, spread 0 | 0.1493 / 0.1541 / 0.2261 / 0.4538 / 1.7678 | 0/20,000 |
| Both filters active, full spread | 0.1493 / 0.1549 / 0.2344 / 0.4602 / 9.0490 | 0/20,000 |
| Both filters active, full spread, Filter LFO depth 0 | 0.1575 / 0.2273 / 0.2959 / 0.4875 / 9.7791 | 0/20,000 |
| Both filters active, full spread, 10 Hz / 1-octave Filter LFO | 0.2501 / 0.3938 / 0.4984 / 0.9087 / 10.3466 | 0/20,000 |
| Diffusor input swell Off, filters/LFO off | 0.1241 / 0.2149 / 0.2580 / 0.5678 / 1.5897 | 0/20,000 |
| Diffusor input swell On (−70 dB / 400 ms / 15 ms) | 0.2321 / 0.3379 / 0.4654 / 0.8299 / 2.7515 | 0/20,000 |

The static-filter p95 deltas from the off run are +0.0285 and +0.0293
percentage points. For the matched Filter LFO pair, p95/p99/p99.9 increase by
0.1665/0.2025/0.4212 percentage points. This is one sample; callback timing
varies between runs.
For the matched input-swell profiles, p95 rises by 0.1230 percentage points
(0.2149% Off to 0.3379% On); the complete object-inclusive state is the same
541,144 B in both modes.
These are isolated host processor shares, not whole-chain CPU, target-device
estimates, or Fractal hardware DSP. The largest callback values are scheduling
outliers and do not indicate sustained DSP demand.

Native and browser tests verify exact default-off identity, L/R filter
separation, zero-spread mono, negative-spread side swap, bounds, reset, and no
process allocation. The Diffusor output Filter LFO regression covers tempo
sync, Q-off gating, separation from the tap BPF LFO, deterministic reset, and
no processing allocations. The swell native regression covers default-off
identity, threshold, attack and release response, wet-only routing, dry-only identity,
topology restrictions, bounds, reset, and no allocations. The local
prerecorded Guitar-TECHS DI browser Play capture changes by RMS 0.0285067
between swell Off/On; with Mix 0, the dry-only captures are identical. The
output Filter LFO capture changes by RMS 0.0086531 between zero and
one-octave depth. The existing two project Time LFOs also modulate the four
Diffusor stage reads; their mapping is project-authored and does not claim the
guide's exact Diffusor LFO control model. A focused native test confirms that
nonzero depth changes the Diffusor response. The local prerecorded Guitar-TECHS DI browser Play capture
changes by RMS 0.0252316 from filters off to active at zero spread, by RMS
0.00621007 between zero and full spread with the filters active, and by RMS 0.0377440 between project Time LFO depth 0 and 4 ms. Windows checks
cover shared-core compilation and host processor execution, not physical
Windows playback. The current full-suite, MinGW, and WASAPI host-test results
are recorded in `IMPLEMENTATION_CHECKLIST.md`.

## Fractal FM9-family Multi-Delay Input Select — 2026-12-10

The November 2026 Fractal Blocks Guide, printed p. 4, documents LEFT, RIGHT,
and SUM L+R for Multitap Delay, with SUM as the default; its Multitap Mix page
lists Input Select on printed p. 68. FM9 Downloads lists v12.0 for Original
and Turbo but not Mark II Turbo separately. Exact model-revision applicability
and installed firmware remain unknown.

TabletFX adds project-authored Left/Right/Sum L+R selection to existing Delay
ID 72. Sum retains the prior half-sum wet excitation. The selector also drives
the project's wet Ducker and Diffusor swell detectors; stereo dry output is
unchanged, and mono input uses its only channel for every choice. These are
project routing rules, not Fractal settings or DSP parity. At 48 kHz stereo,
complete object-inclusive Multi-Delay state is 541,152 B (+8 B from the
previous 541,144 B state). No delay buffer, fixed audio latency, or process
allocation is added.

The Ryzen 9 5950X Release run used 48 kHz stereo, 128-frame callbacks
(2.666667 ms budget), 3,000 warm-up and 20,000 measured callbacks. Percentiles
are isolated processor-call time as a share of one callback deadline. These
are absolute costs; no matched pre-change run was captured, so they do not
isolate the selector's incremental CPU cost.

| Profile | p50 / p95 / p99 / p99.9 / max (% budget) | Deadline misses |
|---|---:|---:|
| Existing default stereo, Sum selected | 0.1583 / 0.2618 / 0.3540 / 0.7144 / 5.1027 | 0/20,000 |
| Quad-Tap, Sum | 0.1451 / 0.3139 / 0.4613 / 1.0477 / 2.9877 | 0/20,000 |
| Quad-Tap, Left | 0.1455 / 0.2595 / 0.3855 / 0.8172 / 1.9695 | 0/20,000 |
| Quad-Tap, Right | 0.1481 / 0.2479 / 0.2666 / 0.5464 / 0.7493 | 0/20,000 |

The full object-inclusive state is 541,152 B in each profile. CPU percentages
are desktop host timing, not whole-chain CPU, Fractal hardware DSP, or device
performance. The dual-mono local Guitar-TECHS DI browser Play path preserves
its zero Left/Right and Sum/average differences. A separate synthetic stereo
browser/WASM Play capture measures RMS 0.1289908 between Left and Right and
6.93e-8 between Sum and the channel average. Browser/native comparison passes.
Focused native coverage confirms `process()` allocates nothing. MinGW builds
the shared core and the WASAPI host processor test passes; physical Windows
audio and target-device timing remain untested.

## Fractal FM9-family Multi-Delay per-tap Comb subset — 2026-12-10

The November 2026 Fractal Audio Blocks Guide, printed p. 66, documents four
Comb filters for Quad Parallel and Quad Series, with FEEDBACK and FEEDFORWARD
types, per-line Time/Feedback controls, and Master Time/Depth. It gives no
numeric bounds, per-line defaults, recurrence equations, or exact outer-routing
placement. Master Comb Depth defaults to 0%. Exact FM9 Mark II Turbo
applicability and installed firmware remain unknown.

TabletFX adds project-authored Feedback and Feedforward recurrences to existing
Delay ID 72. The controls use project ranges of 0.25–5 ms per-line time,
0.25–4× Master Time, −100…+100% per-line feedback, and 0–100% Master Depth
(0/off default); effective local recurrence gain is capped at ±0.9. The
preallocated history holds at most 20 ms per line: 15,376 B at 48 kHz and
122,896 B at 384 kHz. At 48 kHz stereo, complete object-inclusive
`memory_bytes()` is 540,952 B, +15,520 B versus the preceding Filter-LFO build
(525,432 B). The history allocation is fixed at construction, processing adds
no allocation and no fixed audio latency, and exact zero-depth output matches
the earlier Multi-Delay path. These implementation choices do not claim
Fractal settings, topology, DSP, routing, or sound parity.

The isolated Release benchmark used an AMD Ryzen 9 5950X, 48 kHz stereo,
128-frame callbacks (2.6667 ms budget), 3,000 warm-up and 20,000 measured
callbacks. Each value is CPU time as a percentage of one callback budget.

| Profile | p50 | p95 | p99 | p99.9 | Max | Misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Quad Parallel, depth off | 0.1433% | 0.2333% | 0.2629% | 4.4859% | 5.6465% | 0/20,000 |
| Quad Parallel, Feedback | 0.1887% | 0.3401% | 0.4545% | 1.1760% | 10.0660% | 0/20,000 |
| Quad Parallel, Feedforward | 0.1920% | 0.3859% | 0.5299% | 4.9835% | 18.3455% | 0/20,000 |
| Quad Series, depth off | 0.1459% | 0.2243% | 0.2524% | 0.4766% | 3.7763% | 0/20,000 |
| Quad Series, Feedback | 0.1789% | 0.2936% | 0.3397% | 0.6113% | 3.6609% | 0/20,000 |
| Quad Series, Feedforward | 0.1894% | 0.3131% | 0.3536% | 0.6244% | 4.3719% | 0/20,000 |

The active p95 increments over each topology's depth-off baseline were +0.1068
and +0.1526 percentage points in Parallel, and +0.0693 and +0.0888 points in
Series. The largest observed callback was 18.3455% of budget (Feedforward
Parallel); it still met the deadline. These are isolated processor-call CPU
shares on this desktop, not Fractal's device DSP meter, a full-chain estimate,
or a target-device guarantee.

Focused native tests verify both recurrence modes, polarity, per-tap isolation,
Master Time, depth-zero identity, topology scope, independence from the outer
feedback network, tap-toggle history clearing, decay at stress settings, reset,
callback partitioning, parameter bounds, finite output, and no process-time
allocation. HeadlessChrome 151 plays the existing local prerecorded stereo
Guitar-TECHS DI through the existing Delay picker entry; the test requires an
RMS output change of at least 0.00001 for both Quad Parallel and Quad Series,
and verifies the other topologies with Comb disabled. Human listening,
physical FM9 comparison, firmware confirmation, physical Windows playback,
and sustained Android/Linux/Windows device timing remain manual.

## Fractal FM9-family Chromatic Pitch Formant Correction/Shift — 2026-12-09

The November 2026 Blocks Guide, printed pp. 77–78, lists Formant Correction
On/Off for Chromatic, Diatonic, Arpeggiator, and Custom Shifter. Formant Shift
spans −12…+12 semitones without changing pitch and works with Correction. The
Guide publishes neither a default nor its algorithm, latency, or DSP use. It
names FM9, but the FM9 Downloads page describes the guide as Axe-Fx III/FM3
material and lists v12.0 for FM9 Original/Turbo, not Mark II Turbo separately.
Exact Mark II Turbo applicability and installed firmware remain unknown.

Project Pitch ID 112 uses the existing `PolyPitchShifter` spectral-envelope
path for a project-authored Correction toggle (Off default) and Shift (0
semitone default, ±12). Shift is inactive while Correction is Off; changing it
does not change musical pitch transposition. The implementation shares the
existing shifter and prepared buffers, adds 8 B to reported native/WASM effect
state, and adds no buffer, fixed latency, or process allocation. At 48 kHz the
existing STFT pitch engine still reports 5.333 ms wet latency; dry remains
immediate. These are project settings and processing, not Fractal parity.

The matched Release benchmark ran on AMD Ryzen 9 5950X at 48 kHz stereo with
128-frame callbacks (2.6667 ms deadline), 2,000 warm-up and 20,000 measured
callbacks per profile. The benchmark processes the **entire Pitch ID 112
processor**; the “paired delta” columns isolate Correction's project CPU
increment relative to the same project pitch block with Correction Off. These
percentages are process CPU time as a share of the callback budget, not
Fractal DSP percentages. Wall deadline misses are reported separately.

| Mode | Correction Off / Shift | p50 / p95 / p99 / p99.9 / max (% budget) | Misses |
|---|---|---:|---:|
| Dual | Off / 0 | 12.263 / 16.613 / 20.175 / 24.000 / 29.400 | 0 / 20,000 |
| Dual | Off / +12 (inactive) | 12.338 / 16.950 / 20.100 / 24.825 / 32.850 | 0 / 20,000 |
| Quad | Off / 0 | 25.725 / 37.575 / 42.488 / 48.562 / 53.288 | 0 / 20,000 |
| Quad | Off / +12 (inactive) | 25.950 / 37.988 / 42.713 / 49.275 / 60.863 | 0 / 20,000 |
| Quad Chromatic Delay | Off / 0 | 24.788 / 32.587 / 38.625 / 46.350 / 59.925 | 0 / 20,000 |
| Quad Chromatic Delay | Off / +12 (inactive) | 25.013 / 33.750 / 40.800 / 49.013 / 55.125 | 1 / 20,000 |

| Mode | Correction On / Shift | p50 / p95 / p99 / p99.9 / max (% budget) | Misses | Paired Δ p50 / p95 (percentage points) |
|---|---|---:|---:|---:|
| Dual | On / 0 | 19.163 / 29.925 / 32.888 / 38.513 / 45.938 | 0 / 20,000 | +6.225 / +11.888 |
| Dual | On / +12 | 20.250 / 31.800 / 35.812 / 40.463 / 58.388 | 0 / 20,000 | +6.900 / +13.275 |
| Quad | On / 0 | 38.250 / 53.175 / 63.563 / 72.450 / 102.825 | 3 / 20,000 | +12.263 / +21.938 |
| Quad | On / +12 | 37.312 / 49.763 / 62.850 / 74.288 / 86.663 | 1 / 20,000 | +12.712 / +20.925 |
| Quad Chromatic Delay | On / 0 | 38.062 / 52.650 / 63.863 / 74.963 / 92.700 | 2 / 20,000 | +12.075 / +21.712 |
| Quad Chromatic Delay | On / +12 | 39.150 / 55.088 / 64.838 / 75.638 / 88.913 | 1 / 20,000 | +13.012 / +22.537 |

Correction Off with a stored +12 formant Shift had a paired median process-CPU
delta of 0.000 / 0.000 / −0.037 percentage points and paired p95 delta of
+2.288 / +5.587 / +3.825 points in Dual / Quad / Quad Chromatic Delay. The
median shows no measurable added process-CPU cost from the inactive Shift in
this run; the larger p95 deltas are retained rather than treated as an effect
increment. With Correction On, paired p95 increments were 11.888–13.275 points
in Dual and 20.925–22.537 points in four-voice modes.

The benchmark's \`cpu_*_pct\` values use \`std::clock()\` process CPU time; its
deadline-miss counter is measured separately using wall time. The Correction-On
Quad profiles recorded 3/20,000 misses at neutral Shift and 1/20,000 at +12;
Quad Chromatic Delay recorded 2/20,000 and 1/20,000. The neutral-Shift Quad
maximum process-CPU measurement was 102.825% of one callback budget. These
observations do not establish why the wall-time misses occurred, so they are
not attributed to scheduler effects. The measured Quad Correction-On profiles
are not shown deadline-safe. Code inspection found the added cost in the
existing per-channel/per-voice cepstral spectral-envelope path: each processed
spectrum computes a log envelope, inverse and forward transforms around the
lifter, resamples the envelope, and reapplies it. No low-risk optimization
isolated to Pitch ID 112 was established without changing the shared
\`PolyPitchShifter\`/third-party processing behavior used by other effects.
Correction therefore remains Off by default; device timing and sustained
operation remain open. Native state is 2,789,168 B and active WASM effect state
is 2,771,560 B, both 8 B above the Low/High Cut-only state. The browser smoke
used six local Guitar-TECHS DI Play captures; Correction at neutral Shift
differed from Correction Off by RMS 0.04159796, and +12 Shift differed from
corrected-neutral by 0.00263903. These are signal-change checks, not
tone-quality measurements. No Fractal DSP, algorithm, control-law, settings,
or sound parity is claimed.

## Fractal FM9-family Chromatic Pitch Kill Dry — 2026-12-09

The November 2026 Fractal Audio Blocks Guide, printed p. 4, defines Kill Dry
as removing the block's dry signal while other settings continue to work; the
printed p. 86 Pitch Mix page lists Kill Dry. The Guide gives no numeric
default, implementation cost, or effect-specific behavior. Although the PDF
cover names FM9, the live FM9 Downloads page describes its scope as Axe-Fx
III/FM3 and lists v12.0 for FM9 Original/Turbo, not Mark II Turbo separately.
Exact Mark II Turbo applicability and installed firmware remain unknown.

Project Pitch ID 112 adds Kill Dry Off by default. On removes only the direct
input contribution and preserves the project's existing Mix-scaled pitch
voices. The 5 ms linear ramp applies only when Kill Dry changes; the existing
Mix slider remains immediate. The implementation reuses prepared state and
adds no buffer, fixed latency, process allocation, or state between Kill Dry
Off and On. The 48 kHz pitch engine still has 5.333 ms reported wet
algorithmic latency, with the direct path immediate. These are project choices,
not Fractal settings, defaults, mix law, or sound parity.

HeadlessChrome 151 ran seven Play captures from the existing local Guitar-TECHS
stereo DI. Kill Dry changed capture RMS by 0.03311294; wet RMS remained
0.02279350. The browser reports 2,771,572 B of active effect state, 12 B more
than the preceding Formant Correction/Shift-only build; toggling Kill Dry does
not change the reported memory. The native processor reports 2,789,184 B in
the benchmarked modes (16 B more than the preceding build). These scope sizes
include the effect object and prepared processor state, not runtime heaps or
caller buffers. Captured RMS proves an output change and retained wet signal,
not sound quality.

The matched Release benchmark ran on AMD Ryzen 9 5950X, 48 kHz stereo, 128
frames/callback (2.6667 ms), with 2,000 warm-up and 20,000 measured callbacks
per profile. It compares Kill Dry Off and On at 50% Mix within each existing
whole Pitch ID 112 processor. CPU percentages are process CPU time as a share
of one callback budget (`std::clock()`); wall deadline misses are a separate
measurement. Pair order alternates. The paired median delta stays within
0.037 percentage points of zero. The higher-percentile paired deltas vary by
mode and are not a clean estimate of incremental Kill Dry cost; this adds no
independent DSP stage, and no cause is assigned to the observed variation.

| Mode | Kill Dry Off p50/p95/p99/p99.9/max (% budget) | Misses | Kill Dry On p50/p95/p99/p99.9/max (% budget) | Misses | Paired Δ p50/p95 (percentage points) |
|---|---:|---:|---:|---:|---:|
| Dual | 11.850 / 15.525 / 18.713 / 23.213 / 71.438 | 0/20,000 | 11.888 / 15.450 / 18.788 / 24.038 / 60.562 | 0/20,000 | 0.000 / +1.163 |
| Quad | 24.750 / 34.538 / 40.538 / 56.400 / 90.225 | 2/20,000 | 24.750 / 34.613 / 40.800 / 54.600 / 93.675 | 3/20,000 | 0.000 / +4.312 |
| Quad Chromatic Delay | 27.525 / 40.950 / 48.038 / 66.600 / 112.838 | 5/20,000 | 27.488 / 40.988 / 47.925 / 66.900 / 112.013 | 5/20,000 | −0.037 / +6.337 |

Each profile reported 2,789,184 B native state. Quad and Quad Chromatic Delay
had observed wall deadline misses in both settings; the counts do not show
that Kill Dry caused them. The QCD maximum exceeded one callback budget in
both settings. These desktop results do not establish target-device timing;
human listening, hardware comparison, and sustained-device tests remain open.

## Fractal FM9-family Chromatic Pitch wet Low/High Cut — 2026-12-09

The November 2026 Blocks Guide, printed p. 86, documents Pitch Low Cut and
High Cut on the wet signal only, with a gentle 6 dB slope. It gives no cutoff
ranges/defaults or implementation topology. Project Pitch ID 112 adds
project-authored first-order wet-only filters (both Off by default), applied
after the summed pitch voices and feedback capture and before Mix. At 48 kHz,
native state is 2,789,160 B (64 B above the previous Pitch ID 112 build) and
browser state is 2,771,552 B (68 B above the previous WASM build). No buffer,
fixed latency, or process allocation was added; the pitch engine's 5.333 ms
reported wet latency and immediate dry path are unchanged. Two HeadlessChrome
Play/capture runs with the existing Guitar-TECHS DI measured wet-filter
difference RMS values of 0.024450 and 0.045712 against bypass. This capture
metric varies between runs and is only a signal-change check, not a fidelity
measure.

Matched Release benchmark on the AMD Ryzen 9 5950X used 48 kHz stereo,
128-frame callbacks (2.6667 ms budget), 2,000 warm-up and 20,000 measured
callbacks, four pitch voices where applicable, Low Cut 200 Hz and High Cut
8,000 Hz. Each filtered/bypassed pair processed identical input, with call
order alternated. DSP percentages use process CPU time, which excludes time
when the benchmark thread is preempted; deadline misses are counted separately
from wall time.

| Mode / profile | Native state | CPU p50 / p95 / p99 / p99.9 / max (% of budget) | Wall deadline misses |
|---|---:|---:|---:|---:|
| Dual · bypassed | 2,789,160 B | 12.000 / 14.438 / 16.875 / 21.562 / 66.862 | 0 / 20,000 |
| Dual · Low 200 / High 8,000 Hz | 2,789,160 B | 12.038 / 14.475 / 16.950 / 21.825 / 69.375 | 0 / 20,000 |
| Quad · bypassed | 2,789,160 B | 24.375 / 28.238 / 32.025 / 37.013 / 74.775 | 0 / 20,000 |
| Quad · Low 200 / High 8,000 Hz | 2,789,160 B | 24.413 / 28.238 / 31.988 / 36.825 / 89.513 | 0 / 20,000 |
| Quad Chromatic Delay · bypassed | 2,789,160 B | 24.488 / 29.625 / 36.488 / 45.075 / 47.888 | 0 / 20,000 |
| Quad Chromatic Delay · Low 200 / High 8,000 Hz | 2,789,160 B | 24.525 / 29.738 / 36.562 / 45.150 / 46.200 | 0 / 20,000 |

The paired median incremental CPU cost for both filters was 0.037, 0.038,
and 0.038 percentage points for Dual, Quad, and Quad Chromatic Delay. The p95
of per-pair deltas was 0.975, 1.350, and 1.575 percentage points. A follow-up
run used the same configuration and workload:

| Mode · filtered run 2 | CPU p50 / p95 / p99 / p99.9 / max (% of budget) | Wall deadline misses | Paired delta p50 / p95 (percentage points) |
|---|---:|---:|---:|
| Dual · Low 200 / High 8,000 Hz | 12.075 / 14.963 / 18.188 / 23.250 / 53.475 | 0 / 20,000 | 0.000 / 1.162 |
| Quad · Low 200 / High 8,000 Hz | 24.562 / 29.213 / 33.263 / 37.688 / 42.750 | 0 / 20,000 | 0.037 / 1.575 |
| Quad Chromatic Delay · Low 200 / High 8,000 Hz | 24.450 / 28.613 / 31.575 / 35.888 / 42.000 | 0 / 20,000 | 0.000 / 1.312 |

Across both paired runs the median incremental cost was 0.000–0.038 percentage
points and the p95 per-pair delta was 0.975–1.575 points. All measured wall
calls stayed within the 2.667 ms callback budget. These are project CPU-time
measurements, not Fractal DSP percentages or a target-device guarantee.

## Fractal FM9-family Intelligent/Noise Reducer role — DYN-04 (2026-12-09)

The project-authored Adaptive Mains Hum Reducer is Dynamics picker ID 159 / display row 160, disabled by default. Defaults are 50 Hz, 75% strength, a −36 dBFS learning threshold, and a 250 ms quiet hold. Eight fixed sine/cosine components model the selected 50/60 Hz fundamental and harmonics; adaptation starts only after a quiet interval and freezes while louder input is present. Native state is 464 B; active WASM state is 448 B. It allocates nothing in processing, adds no audio buffer, and has 0 fixed dry latency. Guitar partials close to mains harmonics can be reduced, particularly during quiet-tail learning.

The focused HeadlessChrome 151 test used the existing local Guitar-TECHS DI, injected coherent 50 Hz hum, and exercised the normal browser Play/capture path. At the test's 75% strength, the hum-only region RMS changed from 0.00667646 to 0.00287814 (ratio 0.4311, or 56.9% reduction); the captured guitar region remained non-silent. That mixed-region RMS does not establish guitar-tone preservation. A separate native regression checks a decaying 440 Hz guitar-like tail with a prelearned 50 Hz model and keeps its level within 2%; human listening remains open.

The Linux Release benchmark on AMD Ryzen 9 5950X used 48 kHz stereo, 128-frame callbacks (2.6667 ms budget), 3,000 warm-up calls, and 20,000 measured calls. Isolated processor cost was p50/p95/p99/p99.9/max **0.2070/0.2959/0.5198/0.9912/15.4238%** of one callback budget; there were 0 deadline misses. The maximum remained below a callback deadline and reflects host timing variation. Browser CPU percentage and target-device cost are unavailable from this test; these numbers do not estimate Fractal DSP or full-chain use.

`make -s test` passes documentation and fixture/descriptor checks plus 167/167 CTests. `make -s web-test-adaptive-noise-reducer` passes the local-guitar Play/hum-injection smoke; `make -s test-windows-host` passes the Windows processor/parser test on the Linux host, and `make -s windows-cross-build` compiles the MinGW host/core. None is physical Windows playback. The November 2026 Fractal Blocks Guide (printed p. 6) documents Intelligent/Noise Reducer roles and 50/60 Hz selection but not its algorithm, ranges/defaults, latency, DSP, or instance limit. Exact FM9 Mark II Turbo applicability and installed firmware remain unknown; no Fractal parity is claimed. See `brand/FRACTAL.md` and `RESEARCH.md`.

## XRecer XR1-inspired Global Output EQ — project-authored output setting (2026-12-08)

The browser/WASM chain has a separate five-band Global Output EQ after output gain and Prime Global EQ, before the output limiter. It is not a picker row and uses an independent `XR1GlobalEQ` instance from in-chain Equalizer ID 113. Its bands default to neutral Peak filters at 80/250/750/2,200/6,600 Hz, 0 dB, Q 0.707; master bypass is on. Project control ranges are ±12 dB Gain, 20–20,000 Hz Frequency capped at 0.45 × sample rate, and Q 0.25–10, with Stereo/Left/Right assignment, per-band bypass, master bypass, and reset. XR1 User Manual V1.1.0 documents these control roles but not ranges/defaults, filter topology, or output-bus names. The app has no separate dry-DI bus; no XR1 dry-DI bypass, routing, DSP, or sound parity is claimed.

Native `XR1GlobalEQ` state is 1,680 B; browser/WASM reports 1,664 B for the separate output-stage instance. The focused native CTest verifies filter shapes, bounds, invalid inputs, channel assignment/isolation, bypass/reset, variable blocks, finite recovery, zero fixed latency, and no allocations in `process()`. The HeadlessChrome 151/WASM test used the existing local prerecorded stereo Guitar-TECHS DI through Play and confirmed that the setting remains outside the picker (157 entries, ID 113 unchanged), active output changes (RMS difference 0.0292874), left-only assignment changes the left channel while the right channel differs by no more than 2.23e−14, band/master bypass and reset differ by at most 2.23e−14, and fixed latency added is zero. Browser telemetry reports 1,664 B output-stage state; total WASM chain state in that run was 88,435,116 B, which includes unrelated processors and is not the EQ's memory cost.

Two Release benchmark runs on AMD Ryzen 9 5950X used 48 kHz stereo, 128-frame callbacks (2.6667 ms budget), 5,000 warm-up calls, and 50,000 measured calls per profile. Values are isolated processor-call time as a share of one callback budget; all profiles had zero measured deadline misses in both runs.

| Profile / run | Native state | Fixed latency | Average / p50 / p95 / p99 / p99.9 / max (% of budget) | Deadline misses |
|---|---:|---:|---:|---:|
| Neutral default · 1 | 1,680 B | 0 samples | 0.001 / 0.001 / 0.001 / 0.001 / 0.003 / 7.214 | 0 / 50,000 |
| Neutral default · 2 | 1,680 B | 0 samples | 0.001 / 0.001 / 0.001 / 0.001 / 0.004 / 0.042 | 0 / 50,000 |
| Neutral default · 3 | 1,680 B | 0 samples | 0.001 / 0.001 / 0.001 / 0.001 / 0.001 / 0.862 | 0 / 50,000 |
| Master bypassed · 1 | 1,680 B | 0 samples | 0.001 / 0.001 / 0.001 / 0.001 / 0.002 / 0.392 | 0 / 50,000 |
| Master bypassed · 2 | 1,680 B | 0 samples | 0.001 / 0.001 / 0.001 / 0.001 / 0.001 / 0.253 | 0 / 50,000 |
| Master bypassed · 3 | 1,680 B | 0 samples | 0.001 / 0.001 / 0.001 / 0.001 / 0.002 / 0.522 | 0 / 50,000 |
| Active five-band · 1 | 1,680 B | 0 samples | 0.202 / 0.190 / 0.291 / 0.420 / 1.738 / 99.503 | 0 / 50,000 |
| Active five-band · 2 | 1,680 B | 0 samples | 0.202 / 0.180 / 0.325 / 0.468 / 2.015 / 61.176 | 0 / 50,000 |
| Active five-band · 3 | 1,680 B | 0 samples | 0.116 / 0.109 / 0.137 / 0.208 / 0.411 / 19.995 | 0 / 50,000 |

Across four runs, active p95 used 0.137–0.325% and p99.9 used 0.411–2.015% of the desktop deadline. All profiles had zero measured deadline misses across 150,000 callbacks each. Large isolated maxima (19.995–99.503%) are host scheduling outliers, remained below one deadline, and do not indicate steady processor cost.

The Windows live-effect processor now prepares the same EQ before callback readiness and processes it after the selected effect, before the safety limiter. The console host accepts repeated `--output-eq-band` arguments and an optional `--output-eq-bypass` setting; it rejects out-of-range values before opening the stream. On the Linux test host, five `make test-windows-host` runs measured 64 batches of 128 callbacks at 48 kHz stereo/128 frames (2.6667 ms deadline), alternating active and bypassed processor runs after warm-up. The measured processor object is 2,512 B plus a 1,680 B heap-allocated EQ object; allocator metadata is excluded. Tests verify that processing adds no callback allocations. This is a synthetic processor-path benchmark, not a WASAPI device or Windows CPU measurement.

| Processor path | p50 / p95 batch-average | p95 of callback deadline | Added fixed latency | Deadline misses |
|---|---:|---:|---:|---:|
| Bypassed output EQ | 0.528–1.070 / 0.779–1.357 µs | 0.0292–0.0509% | 0 samples | 0 observed |
| Active five-band output EQ, including the selected processor path | 3.280–8.600 / 6.872–15.657 µs | 0.2577–0.5871% | 0 samples | 0 observed |
| Paired incremental active EQ | 2.754–7.596 / 5.866–14.704 µs | 0.2200–0.5514% | 0 samples | 0 observed |

The browser keeps independently editable Flat / no correction, Guitar amp, and Full-range / FRFR / PA profiles in local storage; each begins neutral and bypassed. Profiles use the same single five-band processor and do not imply vendor-specific calibration. The Windows console host accepts custom per-band parameters before the stream starts but does not save the browser's named profiles or provide a GUI. Physical Windows routing/playback, human listening, browser CPU, and Android/Linux/Windows target-device timing remain open.

## Fender Tone Master Pro Spectral Reverb — project-authored (2026-12-08)

The categorized, disabled-by-default Reverb ID 155 is a project-authored plate network feeding a dual-head pitch-delay stage. It is inspired by Fender's qualitative “pitch-shifted and cavernous” Spectral Reverb description, but does not claim its controls, topology, DSP, or sound. The official firmware history dates the effect to v1.8.45 and currently lists v1.8.87 (2026-11-23); the linked Guide H Spectral Reverb table could not be inspected in this audit, so exact vendor controls/ranges/defaults are unverified. Project defaults are Decay 4 s, Tone 8.5 kHz, Mix 25%, Spectrum 35%, Pitch +12 semitones, and Spillover On.

At 48 kHz stereo, current native object state is 156,768 B; browser/WASM reports 156,392 B once prepared, both active and bypassed. The worklet retains this state after bypass so future switches do not reconstruct it during playback. Before preparation, the optional instance reports 0 B. Native tests verify parameter bounds/fallbacks, sample-rate/channel constraints, exact dry at zero mix, control response, finite processing, spillover, reset, and no process allocations. A prepared but never engaged spillover effect now passes dry audio unchanged and skips tail DSP; after active history exists, bypass passes unity dry alongside the wet tail. The focused HeadlessChrome 151 test played the existing local prerecorded 48 kHz stereo Guitar-TECHS DI for 48,000 frames, verified the Reverb picker/defaults/control bounds, finite changed output, and lazy memory, and measured zero fixed dry latency. Browser callback CPU is not exposed by this smoke test.

Two Linux Release runs on an AMD Ryzen 9 5950X used 3,000 warm-up and 20,000 measured 128-frame stereo callbacks per profile. Percentages are isolated processor time relative to one 2.6667 ms callback; both runs had 0/20,000 deadline misses.

| Run / profile | Native state | Fixed dry latency | p50 / p95 / p99 / p99.9 / max | Misses |
|---|---:|---:|---:|---:|
| 1 · project defaults | 156,624 B | 0 frames | 0.6732 / 1.0703 / 1.3632 / 3.1291 / 8.5255% | 0 / 20,000 |
| 1 · dense pitch / long decay | 156,624 B | 0 frames | 0.6488 / 1.0658 / 1.3497 / 2.5651 / 23.7220% | 0 / 20,000 |
| 2 · project defaults | 156,624 B | 0 frames | 0.7545 / 1.0193 / 1.1674 / 2.4889 / 7.0217% | 0 / 20,000 |
| 2 · dense pitch / long decay | 156,624 B | 0 frames | 0.6173 / 0.8742 / 1.1333 / 1.9647 / 6.8931% | 0 / 20,000 |
| 3 · project defaults | 156,624 B | 0 frames | 0.6484 / 0.7980 / 0.9214 / 1.3395 / 2.3408% | 0 / 20,000 |
| 3 · dense pitch / long decay | 156,624 B | 0 frames | 0.6053 / 0.7519 / 0.8381 / 1.2311 / 22.7522% | 0 / 20,000 |
| 4 · project defaults | 156,768 B | 0 frames | 0.6251 / 0.6356 / 0.8742 / 1.7532 / 2.9315% | 0 / 20,000 |
| 4 · dense pitch / long decay | 156,768 B | 0 frames | 0.6252 / 0.6353 / 0.8029 / 1.8117 / 2.6363% | 0 / 20,000 |
| 4 · prepared but unused spillover bypass | 156,768 B | 0 frames | 0.0008 / 0.0011 / 0.0011 / 0.0011 / 1.1235% | 0 / 20,000 |
| 4 · active spillover-tail bypass | 156,768 B | 0 frames | 0.6233 / 0.6323 / 0.8254 / 1.4464 / 2.5632% | 0 / 20,000 |

These are desktop processor-call measurements, not total app CPU or target Android/Linux/Windows guarantees. Run 4 of `make bench-spectral-reverb` used an AMD Ryzen 9 5950X Release build, 48 kHz stereo/128-frame callbacks, with 3,000 warm-up and 20,000 measured callbacks per profile. Its largest observed callback took 2.9315% of the 2.6667 ms budget, below the deadline; all four profiles observed 0/20,000 misses. The unused prepared bypass profile uses 0.0011% p95; when an active tail must run, bypass uses 0.6323% p95. The full run took 18.4 seconds including a 295-target native rebuild. This is an isolated project processor and does not estimate vendor DSP. The browser prewarm regression prepares 31 known lazy effects before playback; those states account for 12,974,696 B, with WASM memory at 120,848,384 B of 134,217,728 B after preparation. The first Spectral Reverb toggle keeps effect, chain, and WASM memory unchanged. The focused native, browser/WASM, and Windows callback tests pass; `make windows-cross-build` checks compilation, not native Windows audio-device playback. Manual listening, physical Fender comparison, installed firmware, and target-device timing remain open.

## Fender Tone Master Pro Tube Bias Tremolo — native module checkpoint (2026-12-07)

The portable native module and categorized browser/WASM stage are project-authored sine-amplitude tremolo using the shared Tremolo kernel and a project-authored Level gain. The effect is Modulation ID 154 / display 155 and is disabled by default. Defaults are 4 Hz, 55% Intensity, tempo sync off, quarter-note division at 120 BPM, and Level 0 dB. Tempo Sync/BPM and all numeric bounds/defaults are project-added because Fender does not publish them. Native object state is 216 B; active browser/WASM effect state is 180 B and disabled state is 0 B. Fixed latency is 0 frames; `process()` allocates no memory. No Fender DSP or sample parity is claimed.

The focused Headless Chrome 151 browser/WASM Play test used the existing 48 kHz stereo Guitar-TECHS DI for 48,000 frames. Dry/wet RMS were 0.04440/0.04793, with 0.01690 RMS difference. It verified category, defaults, control updates, finite output, a changed guitar capture, and lazy effect memory.

One Linux Release benchmark on AMD Ryzen 9 5950X used 48 kHz stereo, 128-frame callbacks (2.6667 ms budget), 3,000 warm-up and 20,000 measured callbacks per profile. CPU values are percentages of one callback deadline; both profiles had 0/20,000 deadline misses.

| Profile | Native state | Fixed latency | p50 / p95 / p99 / p99.9 / max | Misses |
|---|---:|---:|---:|---:|
| Default, free rate | 216 B | 0 frames | 0.069 / 0.079 / 0.087 / 0.320 / 1.902% | 0 / 20,000 |
| Tempo-synced eighth note | 216 B | 0 frames | 0.070 / 0.080 / 0.088 / 0.396 / 1.641% | 0 / 20,000 |

These are isolated processor-call timings on this desktop CPU, not full-chain or Android/Linux/Windows device guarantees. The focused native and browser/WASM tests, `make windows-cross-build`, and `make bench-tone-master-tube-bias-tremolo` pass. Manual listening, physical-device comparison, and target-device timing remain open.

### Windows WASAPI host route (2026-12-11)

The live host exposes this existing project-authored effect as
`--effect tone-master-tube-bias-tremolo` with bounded project-only speed,
tempo, division, intensity, and level controls. At 48 kHz stereo/128 frames,
the effect state is **216 B** and the WASAPI processor object is **5,712 B**;
the route adds **0** fixed sample latency. A 1,024-callback Linux Release
smoke measured p50/p95/p99/max at **0.0990/0.0994/0.1189/0.5828%** of the
2.667 ms deadline, with **0/1,024** misses and **0** callback allocations.
This measures the full processor callback, including its host wrapper,
bypassed output EQ, and limiter; it excludes Windows endpoint/COM/device
scheduling and is not an isolated effect-only CPU delta or device guarantee.

The host processed 48,000 frames from the existing local Guitar-TECHS stereo
DI with output-vs-dry RMS difference **0.03899978**, shared-DSP comparison RMS
error **0.00000000**, and zero callback allocations. `make -s
test-windows-host`, `make -s windows-cross-build`, and full `make -s test`
(168/168 CTests) pass. Physical Windows endpoint playback and human listening
remain manual; no Fender algorithm, DSP, or sound-parity result is claimed.

## Audio-Driven Synth Filter — project-authored (2026-12-06)

Audio-Driven Synth Filter is a disabled-by-default Synth picker effect. It processes the incoming guitar waveform through an envelope-controlled resonant filter and soft waveshaper; it does not track note pitch or generate an independent oscillator. Controls and defaults are project-authored: Sensitivity 5, Attack 1.5 ms, Release 180 ms, Cutoff 180 Hz–8 kHz, Resonance Q 1.5, Drive 9 dB, Mix 25%, and Smoothing 10 ms. The algorithm adds zero fixed buffering latency, has no pitch-detection delay, and performs no allocation or locking in `process()`. Native state is 1,128 B; active browser/WASM state is 1,120 B.

The Linux Release benchmark ran on an AMD Ryzen 9 5950X at 48 kHz stereo with 128-frame callbacks (2.66667 ms deadline), 3,000 warm-up and 20,000 measured callbacks per profile, repeated across five separate runs. Values are medians of the five per-run percentiles as a share of the callback deadline.

| Profile | Native state | Fixed latency | p50 / p95 / p99 / p99.9 / max | Deadline misses |
|---|---:|---:|---:|---:|
| Defaults | 1,128 B | 0 frames | 0.08775 / 0.08816 / 0.13238 / 0.29479 / 1.07704% | 0 / 20,000 in every run |
| High resonance and drive | 1,128 B | 0 frames | 0.08813 / 0.08850 / 0.13125 / 0.33938 / 1.33466% | 0 / 20,000 in every run |

These are isolated processor-call measurements on that desktop CPU, not a full-chain or target-device DSP guarantee. Focused native signal/bounds/allocation tests, the full native test suite, the local prerecorded-guitar browser/WASM Play path and full browser suite, the WASAPI processor callback test, and the Windows MinGW cross-build pass. No physical Windows audio-device test or human listening was performed. `EFFECTS_MATRIX.md` records the picker row; `DSP_PERFORMANCE_REQUIREMENTS.md` records the language comparison and completion gate.

## Line 6 Helix Stadium 12 String role — project-authored doubler (2026-12-06)

The current [Helix Stadium model list](https://line6.com/helix-stadium-models/) lists 12 String as a Mono Line 6 Original first appearing in firmware 1.0. The live [Effects manual](https://manuals.line6.com/en/helix-stadium/live/effect-blocks) does not provide its model-specific controls, parameter bounds/defaults, tracking behavior, DSP cost, or latency. The [Dynamic DSP page](https://manuals.line6.com/en/helix-stadium/live/dynamic-dsp) groups the effect with poly/high-DSP blocks, allowing up to two per preset and at most one on each primary path. This is the vendor's placement rule, not a TabletFX processor-load percentage. Installed Stadium firmware is unknown.

TabletFX's disabled-by-default Pitch ID 152 implementation is a project-authored short modulated-delay doubler. Defaults are Partner Voice 0%, Delay 12 ms, Modulation Depth 0.50 ms, and Rate 0.40 Hz; project bounds are 0–50%, 6–20 ms, 0–2 ms, and 0.05–2 Hz. It adds one unison-like partner voice, does not emulate individual strings/courses, and does not create octave strings for the lower four courses. No Line 6 control, DSP, tracking, latency, or sound parity is claimed. The dry path is bit-exact when the wet voice is zero and adds 0 fixed samples; wet audio begins at the selected delay with modulation depth bounded to ±2 ms. Parameters ramp over 10 ms. At 48 kHz stereo, native state is 8,608 B and active browser/WASM state is 8,572 B; `process()` performs no allocation.

`make test-twelve-string-doubler` passed focused native tests for default dry identity, delayed wet onset, chord fundamentals, channel isolation, parameter bounds, non-finite sample handling, reset/replay, callback-partition continuity, and zero process allocations. `make web-test-twelve-string-doubler` passed the focused HeadlessChrome 151/WASM Play test with the existing local prerecorded Guitar-TECHS stereo DI: category, defaults, UI controls, and active memory were checked, and the wet capture differed from dry with RMS 0.015494. `make windows-cross-build` compiled the new effect into the MinGW shared core, benchmark, and offline renderer; native Windows audio-device runtime was not run.

The Linux Release benchmark ran on AMD Ryzen 9 5950X at 48 kHz stereo, 128-frame callbacks (2.66667 ms deadline), with 3,000 warm-up and 20,000 measured callbacks per profile. Values below are percentages of the callback budget; each profile had zero deadline misses.

| Profile | Native state | Fixed dry latency | p50 / p95 / p99 / p99.9 / max | Misses |
|---|---:|---:|---:|---:|
| Default, wet voice off | 8,608 B | 0 frames | 0.036375 / 0.040875 / 0.048375 / 0.146250 / 0.803625% | 0 / 20,000 |
| Maximum wet/modulation | 8,608 B | 0 frames | 0.044250 / 0.044625 / 0.073500 / 0.259500 / 0.648375% | 0 / 20,000 |

These are desktop processor-call measurements, not full-chain or Android/Linux/Windows target-device performance. Manual listening, physical Stadium comparison, installed firmware, and target-device timing remain open.

## XRecer XR1 Wow Flutter — project-authored (2026-12-05)

The exact-model [XR1 User Manual V1.1.0 effect list](https://wiki.xrecer.com/docs/effect-list/index.html), checked 2026-12-05, names Wow Flutter under Modulation. It publishes no algorithm controls, ranges, defaults, DSP topology, or per-effect latency. The manual revision is not evidence of installed firmware. TabletFX's disabled-by-default ID 150 implementation is entirely project-authored: default Wow 0.31 Hz / 0.25 ms, Flutter 6.2 Hz / 0.10 ms, Mix 25%; project ranges are 0.1–2 Hz / 0–1 ms, 2–12 Hz / 0–0.5 ms, and 0–100%. Its dry path adds 0 frames; its bounded wet tap is centered at 2 ms and can vary by up to ±1.5 ms. The processor preallocates its bounded ring and `process()` performs no allocations. This does not claim XRecer controls, DSP, topology, latency, or sound parity.

At 48 kHz stereo, native state is 1,736 B (184 B object); the focused browser/WASM test reports 1,704 B active effect state. Its static descriptor records the stable ID, Modulation category, six project-control schemas, mono/stereo support, zero fixed dry-path latency, object-only state, 10 ms default smoothing, and no process allocations or locks. The sample-rate/channel-dependent delay ring is excluded from descriptor `state_bytes` and included by `memory_bytes()`; the current browser sliders are still wired explicitly. This adopts Cathode's descriptor-and-conformance direction without copying its implementation or claiming that the descriptor currently generates this effect's UI.

An isolated Release-style Linux `-O2` benchmark used 512 warm-up and 20,000 measured callbacks at each size on the project's bounded synthetic input. At 64 frames (1.333 ms deadline), p50/p95/p99/p99.9/max callback cost was 0.10425/0.13125/0.14550/0.81450/6.33023% of deadline, with 0/20,000 deadline misses. At 128 frames (2.667 ms), it was 0.11213/0.11775/0.12375/0.52050/2.01795%, also with 0/20,000 misses. These are isolated processor-call results on the current desktop host, not full-chain use or target-device performance; the 64-frame maximum is a host timing outlier and remained below its deadline.

`make test-xr1-wow-flutter` verifies defaults/bounds, exact dry identity at zero Mix, wet response, reset/partition determinism, finite output, stereo, and zero process allocations. `make test-xr1-wow-flutter-browser` passed with local prerecorded Guitar-TECHS stereo DI in Headless Chrome 151 at 48 kHz: picker/category/default checks passed, dry and wet Play captures were finite, wet-vs-dry difference RMS was 0.07005, and active effect memory was 1,704 B. `make web-build` and `make windows-cross-build` passed; the latter compiled the shared core and offline renderer with MinGW, but did not run native Windows audio. Human listening, XR1 hardware comparison, physical-device runtime/timing on Android and Windows, and model firmware remain unverified.

## Project-authored Shimmer Verb — Reverb ID 149 (2026-12-04)

At 48 kHz stereo the native object and bounded delay/pitch state use 164,056 B; browser telemetry reports 164,028 B for the active effect state. The direct dry path has zero algorithmic latency; the wet shimmer onset is 528 frames (11 ms) with Size 1.0. Processing performs no heap allocation. Mix defaults to 0%, so a newly inserted effect is transparent.

On a Ryzen 9 5950X Release build, 128-frame callbacks provide a 2.6667 ms budget. The latest 20,000-callback `default-mix-active` profile measured p50/p95/p99/p99.9/max of 0.358496/0.637530/0.834781/1.422418/2.952413% of budget. Maximum Size/Decay/Shimmer with Reverse measured 0.356246/0.637923/0.789741/1.225527/2.544043%. These are isolated synthetic processor-call measurements, not a full-chain or live-device guarantee.

`make test-project-shimmer-verb` verifies descriptor and parameter bounds, transparent Mix-zero identity, zero dry latency, wet onset, parameter influence, deterministic reset/partitioning, bounded memory, bypass/tail, and no process allocation. `make bench-project-shimmer-verb` reports the 164,056 B native memory and callback-budget percentiles above. `make test` passes 13 fixture checks and 156/156 CTests. Both `make web-browser-test` and `make web-test-project-shimmer-verb` pass: the focused test builds WASM and exercises local prerecorded 48 kHz stereo guitar DI in Headless Chrome at Reverb ID 149; input-only, disabled, Mix-zero, wet, and replay captures are finite, and the wet capture is nonzero. Browser captures are not asserted sample-aligned across separate Play windows. `make windows-cross-build` compiles the shared core and offline renderer with MinGW; the target doesn't exercise native Windows audio devices or UI. No Android device, human listening, or commercial-hardware comparison was tested.

### REV-10 octave-down extension — 2026-12-08

The existing project-authored Shimmer Verb now selects octave-up or octave-
down feedback grains. Octave up remains the default, so the prior sound is
preserved. The extension reuses its existing dual-grain buffers; it adds no
buffer and no process-time allocation. Native state is 164,064 B (+8 B from
the previous 164,056 B); browser telemetry reports 164,044 B active (+16 B
from 164,028 B). Fixed dry latency remains 0 frames, and the default wet onset
remains 528 frames (11 ms at 48 kHz).

`make bench-project-shimmer-verb` on Ryzen 9 5950X Release, 48 kHz stereo,
128-frame callbacks (2.6667 ms budget), 20,000 measured calls per profile:

| Profile | Average | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
|---|---:|---:|---:|---:|---:|---:|---:|
| Default Mix, active | 0.416180% | 0.377245% | 0.622117% | 0.784914% | 1.610367% | 4.810552% | 0/20,000 |
| Maximum Size/Decay/Shimmer, Reverse, octave up | 0.426517% | 0.374658% | 0.628530% | 0.830280% | 1.702520% | 5.475082% | 0/20,000 |
| Same maximum profile, octave down | 0.415870% | 0.372745% | 0.614244% | 0.901923% | 1.720975% | 2.856789% | 0/20,000 |

Percentages are measured C++ processor-call time divided by the desktop
2.667 ms callback budget. They are not incremental CPU deltas versus the old
binary, browser CPU, device timing, or commercial hardware DSP estimates. The
separate wet pitch-shift return has grain-read delay; fixed dry latency remains
zero. Automated native, local-guitar browser/WASM, Windows cross-build, and
full-suite verification are recorded with REV-10 in
`FLAGSHIP_EFFECT_COMPARISON.md`.

## Line 6 Helix Stadium Feedbacker-inspired project stage (2026-12-04)

The separate project-authored Dynamics stage adds no fixed dry-path latency or processing allocations. It owns 200 B in the native build and 168 B in WASM. The monophonic pitch estimate and generated-tone onset are separate from the immediate dry path. On the existing synthetic test signals, a tone begins 14.3958 ms after a 220 Hz input begins (Unison), 14.0625 ms for 220 Hz Mid to Low, 28.8333 ms for low-E High to Low, and 9.1458 ms for 440 Hz Random Onset. These project measurements are not line-input, listening, or target-device latency guarantees.

`make bench-feedbacker` on an AMD Ryzen 9 5950X Release build used 48 kHz stereo, 128-frame callbacks (2.6667 ms budget), 1,000 warm-up and 20,000 measured callbacks per profile. Values are callback processing time as a percentage of that deadline; they do not estimate Line 6's hardware DSP percentage or Android/Windows device cost.

| Profile | p50 | p95 | p99 | p99.9 | Max | Native state | Fixed dry latency | Misses |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Unison, 220 Hz | 0.0563% | 0.0990% | 0.1196% | 0.3986% | 4.6187% | 200 B | 0 samples | 0/20,000 |
| Mid to Low, 220 Hz | 0.0596% | 0.0990% | 0.1504% | 0.4088% | 1.9021% | 200 B | 0 samples | 0/20,000 |
| High to Low, low E | 0.0597% | 0.1054% | 0.1287% | 0.4369% | 1.0549% | 200 B | 0 samples | 0/20,000 |
| Random Onset, 440 Hz | 0.0570% | 0.0915% | 0.1118% | 0.4346% | 1.4029% | 200 B | 0 samples | 0/20,000 |

The native focused test covers type mapping, bounds/sanitization, retrigger, mono/stereo, reset, finite output, and no allocation in `process()`. `make test-offline-cli` checks an octave-up 220 Hz tone and rejects an invalid mode. `make web-test-feedbacker` passed the categorized 149-row picker, confirms the disabled HTML default, replays existing Guitar-TECHS DI through the browser/WASM chain, and reports changed active output (max difference 0.8228754, RMS difference 0.4645827, peak 0.6500028) with 168 B effect state. The browser/native shared-chain comparison also passed. `make windows-cross-build` compiles the new core and offline renderer with MinGW; it does not verify a native Windows app or device.

### Windows WASAPI route (2026-12-11)

The existing Dynamics ID 148 is available as `--effect stadium-feedbacker`.
It is transparently bypassed by default; `--feedbacker-enabled on` explicitly
activates processing. At 48 kHz stereo/128 frames, the effect state is **200 B**
and the WASAPI processor object is **5,760 B**. A Linux Release smoke over
1,024 active callbacks measured p50/p95/p99/max at
**0.0769/0.1204/0.1253/0.2929%** of the 2.667 ms deadline, with **0/1,024**
misses, **0** callback allocations, and **0** added sample latency. The figures
include the host wrapper, bypassed output EQ, and limiter; they exclude Windows
endpoint/COM/device scheduling and do not estimate Line 6's hardware DSP use.

The route processed 48,000 frames from the existing local Guitar-TECHS stereo
DI with output-vs-dry RMS difference **0.22728294**, shared-DSP comparison RMS
error **0.00000000**, and no callback allocations. Random Trigger is not
exposed because the host has no retrigger event input; no chord-tracking,
reference-selection, or Stadium parity is claimed. `make -s test-windows-host`
and `make -s windows-cross-build` pass. Physical Windows endpoint playback and
human listening remain manual.

Line 6's current Stadium Dynamic DSP guidance places Feedbacker in a polyphonic/high-DSP group limited to one per primary path, but gives no numeric cost. The project's callback-budget percentages above are not comparable to that vendor DSP budget. Full model-source qualifications and control gaps are in `FLAGSHIP_EFFECT_COMPARISON.md` and `RESEARCH.md`; algorithm, chord tracking, reference selection, installed firmware, sound, human listening, and target-device timing remain unverified.

## HeadRush Prime BBD Delay — standalone project-authored stage (2026-12-03)

The disabled-by-default Delay stage at picker ID 147 has fixed dry-path latency of 0 frames and a project-authored 1–2,000 ms wet delay range. The earlier transition-free measurement was 768,120 B native / 768,076 B active browser/WASM state at 48 kHz; the 2026-12-07 5 ms control-ramp update accounts for the current 768,152 / 768,104 B values below. `process()` performs no allocations; disable/reset clears state in constant time. The Classic/Mod labels and project controls are not evidence of Prime or EHX algorithm/DSP parity.

**Project-authored transition refinement (2026-12-07):** Mix, mode-derived dry/wet gains, and Feedback now ramp linearly to changed targets over 5 ms (240 frames at 48 kHz). This is a control response, not fixed sample latency or a claim about Prime's implementation. Mix 0 becomes bit-exact finite-sample bypass when the ramp ends; Feedback ramps affect later repeats without changing the first repeat's timing. Native memory is 768,152 B (+32 B from 768,120 B); active WASM memory is 768,104 B (+28 B from 768,076 B). No processing allocation or delay buffer was added.

Three interleaved Release benchmark runs on Ryzen 9 5950X used 48 kHz stereo/128-frame callbacks (2.667 ms), 30,000 callbacks/profile/run. A stress profile retargeted mode, Mix, and Feedback every 256 frames to keep the ramp active; `configure()` was outside the timed `process()` callback. Across the three runs, median p50/p95/p99/p99.9/max was **0.03225/0.054375/0.068625/0.2595/0.877125%** of the callback deadline, with **0/30,000 misses per run**. Steady Mod medians were **0.02775/0.049125/0.06225/0.2801625/0.87825%**; median p95/p99 deltas were +0.00525/+0.006375 percentage points. Scheduling-sensitive tail maxima varied between runs; these desktop figures are not target-device guarantees. Browser/WASM Play retargets Mix during captured local Guitar-TECHS DI playback, verifies the 240-frame ramp from captured frame 1,024 with maximum sample error 2.831e-7, then checks exact dry output after the ramp and the settled Mod direct gain. Windows MinGW cross-build passes; native Windows device playback remains untested.

`make bench-prime-bbd-delay` on an AMD Ryzen 9 5950X 16-Core Processor, Linux Release build used 48 kHz stereo, 128-frame callbacks (2,666.67 µs budget), and 30,000 measured callbacks. Percentages are of the callback deadline; values are p50/p95/p99/p99.9/max. There were zero deadline misses.

| Run | p50 / p95 / p99 / p99.9 / max (µs) | p50 / p95 / p99 / p99.9 / max (% of deadline) | Deadline misses | Native state | Fixed latency | Process allocations |
|---|---|---:|---:|---:|---:|
| Latest rerun after capture synchronization fix (2026-12-06) | 0.730 / 1.450 / 1.870 / 8.280 / 54.421 | 0.027375 / 0.054375 / 0.070125 / 0.3105 / 2.04079 | 0/30,000 | 768,120 B | 0 frames | 0 |
| Earlier rerun (2026-12-03, historical) | 0.740 / 1.451 / 1.730 / 11.291 / 45.792 | 0.02775 / 0.0544125 / 0.064875 / 0.423413 / 1.7172 | 0/30,000 | 768,120 B | 0 frames | 0 |
| Earlier same-day run (historical) | 0.650 / 0.950 / 1.270 / 2.950 / 53.912 | 0.024375 / 0.035625 / 0.047625 / 0.110625 / 2.0217 | 0/30,000 | 768,120 B | 0 frames | 0 |

`make test-prime-bbd-delay`, `make web-test-prime-bbd-delay`, and `make windows-cross-build` passed after the Mod blend refinement. The focused browser test exercised categorized local Guitar-TECHS DI through Play. Capture starts on the first non-silent guitar input and resets the chain there; an all-zero capture now fails explicitly, preventing worklet activation silence from passing as a guitar reference. Acknowledged worklet barriers confirm effect state and capture reset before each source starts and playback stop before the next capture. Mix 0 matches isolated bypass within 1e-7; at 350 ms delay, zero feedback, and Mix 0.25, Mod's direct path matches the project-authored `sqrt(1 - mix²)` gain of 0.9682458 with 1.68e-9 RMS / 1.13e-8 maximum error before the first repeat. Active output changed (maximum delta 0.0348089; RMS 0.0076600), and browser-reported active effect memory was 768,076 B. The Mod coefficients are prepared by `configure()`; the per-sample loop, ring storage, fixed latency, and allocation count are unchanged. The latest benchmark maximum was 54.421 µs (2.04079% of deadline); all 30,000 callbacks met the deadline. The 2026-12-03 runs remain historical. The WASM build reported two pre-existing signedness warnings in `convolution_reverb.cpp`. Windows coverage is a MinGW shared-core/offline-renderer compile, not a native Windows UI/audio-device test. These desktop measurements do not predict Android, Linux, or Windows device performance. Manual listening and physical Prime comparison remain open; the vendor's exact level-matching behavior remains unknown.

### Matched Classic/Mod callback rerun (2026-12-07)

On an AMD Ryzen 9 5950X Linux Release build, 2,048 warm-up callbacks preceded 30,000 measured callbacks per mode. Classic and Mod were interleaved in alternating order with the same repeated in-memory sine block. Only `effect.process()` was timed; buffer preparation was outside the measured interval. The callback budget was 2,666.67 µs at 48 kHz stereo / 128 frames.

| Mode | Mean / p50 / p95 / p99 / p99.9 / max (µs) | Mean / p50 / p95 / p99 / p99.9 / max (% deadline) | Misses | Native state |
|---|---:|---:|---:|---:|---:|
| Classic | 0.859865 / 0.730 / 1.440 / 1.800 / 9.040 / 80.462 | 0.032245 / 0.027375 / 0.054000 / 0.067500 / 0.339000 / 3.017325 | 0/30,000 | 768,120 B |
| Mod | 0.858862 / 0.730 / 1.430 / 1.760 / 8.171 / 58.842 | 0.032207 / 0.027375 / 0.053625 / 0.066000 / 0.306413 / 2.206575 | 0/30,000 | 768,120 B |

Mod minus Classic was −0.001004 µs mean and −0.040 µs p99, equivalent to −0.000038 and −0.001500 percentage points of the deadline. Both modes use the same ring and state; the measured incremental memory is 0 B. This single desktop run is within timing noise and does not demonstrate a CPU advantage or vendor DSP parity. Existing tests establish zero callback allocations and zero fixed dry-path latency; manual listening and device measurements remain open.

### Windows WASAPI live-host route (2026-12-12)

The host selects the existing Prime BBD Delay ID 147 before the shared output
EQ and limiter. Startup options expose project-authored Classic/Mod mode,
1–2,000 ms Delay, 0–1 Feedback, and 0–1 Mix while preserving the effect's
Classic / 350 ms / 0.35 / 0.25 defaults. The effect is constructed and its
two-second stereo ring allocated before the callback starts; live reconfiguration
is not exposed. Effect state is 768,152 B native / 768,104 B active browser/WASM
at 48 kHz, the WASAPI processor object is 5,976 B, and the dry path adds 0
fixed frames.

The matched callback profile used an AMD Ryzen 9 5950X Linux Release build at
48 kHz stereo / 128 frames (2.6667 ms budget), with 512 warm-ups and 20,000
active callbacks. Route p50/p95/p99/p99.9/max is
0.0551/0.0566/0.0574/0.3109/0.5516% of budget. The alternating limiter-only
baseline p95 is 0.0232%; the paired p95 increment is 0.0334%. There were
0/20,000 deadline misses and zero callback allocations. This measures the
project callback on Linux, not Prime DSP use or Windows WASAPI endpoint timing.

The focused host test processes the existing 48,000-frame Guitar-TECHS stereo
DI fixture. Wet-versus-dry RMS is 0.01336808 and shared-DSP error RMS is 0;
fixture playback allocates nothing in the callback. `make -s test-windows-host`,
`make -s windows-cross-build`, `make -s test-prime-bbd-delay`, and
`make -s web-test-prime-bbd-delay` pass. Full-suite and documentation checks
are recorded in the research checkpoint. Physical Windows playback and human
listening remain manual; no HeadRush/EHX settings, DSP, or sound parity is
claimed.

## Fractal FM9-family Barber Pole Phaser — project-authored (2026-12-02)

The default-disabled Modulation effect at picker ID 145 uses a fixed four-branch all-pass state. Native state is 344 B; active browser/WASM state is 340 B. The dry path adds zero fixed frames, and processing performs no allocations. The focused Headless Chrome test played the existing local prerecorded stereo guitar DI at 48 kHz: enabling the effect changed output (RMS 0.015096 / peak 0.064410), Up vs. Down differed (RMS 0.050584 / peak 0.256050), tempo sync changed the sweep (RMS 0.051619 / peak 0.244529), and reset/replay was bit-exact (maximum error 0). These measurements verify the project implementation only.

`make bench-barber-pole-phaser` on an AMD Ryzen 9 5950X Release build used 48 kHz stereo, 128-frame callbacks (2.6667 ms budget), 3,000 warm-up callbacks, and 20,000 measured callbacks per profile. Values are percent of one callback deadline, not full-chain or target-device load.

| Profile | p50 / p95 / p99 / p99.9 / max | Deadline misses | State | Fixed latency | Process allocations |
|---|---|---:|---:|---:|---:|
| Project default | 0.1534 / 0.2089 / 0.2404 / 0.5412 / 2.4057% | 0/20,000 | 344 B | 0 frames | 0 |
| Sweep stress | 0.1253 / 0.1628 / 0.1755 / 0.4095 / 3.0016% | 0/20,000 | 344 B | 0 frames | 0 |

`make test` passed all 150 native CTests and the focused browser/WASM Play test passed. `make windows-cross-build` compiled the MinGW shared core and offline renderer. The larger `make web-test` regression run remains blocked by the existing Through-Zero Flanger legacy 17-value-payload check; its reported differences are recorded in the task result, not attributed to Barber Pole Phaser.

### Windows WASAPI live-host route (2026-12-11)

The Windows host exposes this existing project-authored effect as
`--effect barber-pole-phaser`, with bounded startup options for Rate, tempo
sync/BPM/division, Depth, Feedback, Manual, Filter Q, and sweep direction.
The selected processor uses the existing 344 B native effect state and adds
zero fixed dry-path frames; the WASAPI processor object is 5,808 B. Physical
Windows endpoint playback was not run.

On the Linux Release test host, a 1,024-callback smoke at 48 kHz stereo / 128
frames (2.6667 ms budget) measured p50/p95/p99/max callback time at
**0.1482/0.1515/0.2145/0.4362%** of the budget, with **0/1,024** deadline misses
and **0** callback allocations. The existing 48,000-frame Guitar-TECHS stereo
DI fixture changed output by RMS **0.02053179** and matched the shared DSP
reference exactly (error RMS **0.00000000**), also without callback allocation.
These are local processor measurements and playback-equivalence checks, not
Windows endpoint/device CPU or Fractal DSP measurements.

## Fender Tone Master Pro Reverse Nebula — project-authored Reverse Reverb (2026-12-02)

The default-disabled Reverb effect at picker ID 144 uses an overlapping reverse-grain history and a bounded filtered pitch-feedback path. At 48 kHz stereo, native state is 1,758,296 B and active browser/WASM state is 1,758,232 B. The dry path adds zero fixed frames. Focused native allocation tests passed; `process()` and bypass processing allocate no memory. The browser Play smoke used the existing local prerecorded stereo guitar DI plus 96,000 appended silent frames: enabled-vs-dry RMS 0.008827 / peak 0.053534, Mix 0 maximum error 0, changed-parameter RMS 0.015150 / peak 0.089861, reset/replay maximum error 0, and spillover control reporting passed. Browser/native chain comparison passed. This does not establish Fender's Reverse Nebula DSP, wet onset, or sound.

`make bench-reverse-reverb` on an AMD Ryzen 9 5950X Release build used 48 kHz stereo, 128-frame callbacks (2.6667 ms budget), 3,000 warm-up callbacks, and 20,000 measured callbacks per profile. CPU values are percent of one callback deadline; the maximum is reported separately because host scheduling outliers vary.

| Profile | p50 / p95 / p99 / p99.9 / max | Deadline misses | State | Fixed latency | Process allocations |
|---|---|---:|---:|---:|---:|
| Project default | 0.5498 / 0.8070 / 1.0999 / 5.1662 / 9.4221% | 0/20,000 | 1,758,296 B | 0 frames | 0 |
| Max response/pitch/modulation/feedback stress | 0.9567 / 1.3939 / 1.8615 / 2.4184 / 28.9954% | 0/20,000 | 1,758,296 B | 0 frames | 0 |

Latest rerun 2026-12-08 on the same AMD Ryzen 9 5950X Release, 48 kHz stereo/128-frame setup: project default p50/p95/p99/p99.9/max = 0.5801/0.7459/0.8610/1.1880/9.3355%; stress maximum = 0.9458/1.1247/1.3587/1.6902/2.4796%. Both use 1,758,296 B, add zero fixed latency, allocate nothing in `process()`, and miss 0/20,000 deadlines. These isolated desktop timings are percentages of the 2.6667 ms callback budget, not Fractal DSP or target-device measurements.

The stress maximum is a host timing outlier; its cause is unverified, and no deadline was missed. `make test` passed all 150 native CTests, the focused browser/WASM Play test passed, and `make windows-cross-build` compiled the MinGW shared core and offline renderer. The broader `make web-test` run is blocked by a Through-Zero Flanger legacy 17-value-payload assertion; no failure occurred in either focused new-effect browser test.

Recheck on 2026-12-23: `make -s -f /home/kyz/.local/opt/agent-tools/Makefile heavy TARGET=web-test-fractal-tzf-auto` passed the native suite (260/260 CTests), WebAssembly build, and HeadlessChrome 151 browser/native comparison. The legacy 17-value payload comparison reported RMS 0; the 13-, 15-, 16-, 19-, and 20-value compatibility comparisons also reported RMS 0. The historical assertion failure does not reproduce on the current `main` checkout; the earlier result above is retained as a dated historical observation.

The same native suite verifies the project default: Manual mode; 0.34–8 ms delay range; Manual 5/10 and Dry Delay 0.5; feedback 0%; Phase Reverse Both; Mix 50%; 10 ms control smoothing; and LFO controls at 0.25 Hz, depth 5/10, sine waveform, 50 Hz High Cut, phase 180°, no tempo sync, no quantization, Auto Depth Off, and bypass reset Off. At the default midpoint, both dry and wet taps are 4.17 ms (about 200.16 frames at 48 kHz), so they meet at the through-zero point. Off mode uses an immediate dry path. The reported 384-frame maximum (8 ms at 48 kHz) is the configured path ceiling; the effect does not compensate other graph paths.

`make -s -f /home/kyz/.local/opt/agent-tools/Makefile heavy TARGET=bench-fractal-flanger-vco` remeasured on an AMD Ryzen 9 5950X Release build with 48 kHz stereo, 128-frame callbacks (2.667 ms budget), 3,000 warm-up and 20,000 measured callbacks. Both Auto-mode profiles produced finite output, reported 15,760 B state and 384 configured maximum-latency frames, and remained below one callback deadline:

| Profile (Auto mode) | p50 / p95 / p99 / p99.9 / max (% of 2.667 ms callback) |
| --- | --- |
| 50 Hz High Cut (smoothing bypassed) | 0.190 / 0.332 / 0.359 / 0.586 / 2.168% |
| 2 Hz High Cut | 0.198 / 0.272 / 0.319 / 0.482 / 0.827% |

These are isolated desktop processor-call timings, not full-chain or device guarantees; the benchmark profiles are Auto mode, not the Manual project default.

## Line 6 Helix Stadium Tesselator Delay — project-authored (2026-12-02)

The project effect uses a preallocated stereo history capped at 1 MiB. At 48 kHz, the native object reports 768,200 B total state, including 768,000 B of sample storage; the active browser/WASM effect reports 768,160 B. `process()` performs no heap allocation. The ordinary dry path has zero fixed sample latency, and the pre-trigger ring lets the wet sequence start from captured input immediately when enabled. The browser smoke requested activation at 48,000 interleaved samples and observed it at 48,128; this 128-sample boundary is worklet scheduling quantization, not DSP latency.

`make bench-tesselator-delay` on an AMD Ryzen 9 5950X Release build used 48 kHz stereo, 128-frame callbacks (2.6667 ms budget), and 20,000 measured callbacks at 50 steps. An earlier recorded callback-budget CPU p50/p95/p99/p99.9/max was 0.1463/0.1504/0.1849/0.3525/1.0377%, with 0 deadline misses. The later recorded run was 0.1826/0.1879/0.2745/0.4913/2.0363%, also with 0 deadline misses. A 2026-12-07 rerun measured 0.1631/0.2618/0.3915/1.1145/3.2367%, with 0/20,000 deadline misses. Native state is 768,200 B; active browser effect memory is 768,160 B; the dry path adds 0 fixed-latency frames, and processing allocates no memory. These are isolated desktop processor-call measurements, not full-chain or Android/Linux/Windows device estimates.

`make test-tesselator-delay`, `make web-test-tesselator-delay`, and `make windows-cross-build` passed. The browser test played the existing local prerecorded stereo guitar DI, verified a nonzero captured-sequence difference (RMS 0.0660593; peak 0.1780877), exact Mute All silence (RMS/peak 0), and 768,160 B active effect memory. Browser/native comparison passed. The Windows result covers the MinGW shared core, offline renderer, and benchmarks, not a native Windows UI/audio-device session. Human listening and target-device checks remain open.

## Line 6 Helix Stadium Poly Sustain-inspired hold — project-authored (2026-12-02)

The existing Delay picker ID 91 effect reuses an 80 ms preallocated time-domain capture and the project's polyphonic pitch shifter. Its project controls and sound are not Line 6 settings or DSP parity. Reducing the scratch-chunk cap from 8,192 to 1,024 frames lowered processor-owned memory by 57,344 B: native 610,160 → 552,816 B and active WASM effect 605,476 → 548,132 B. Larger audio spans are still processed in chunks. An instrumented native test observed zero `new`/`new[]` allocations across capture, hold, release, and large-span processing; no mutex or lock is called in the processor callback. These memory figures exclude the app, WASM runtime, and other chain stages.

`make test-poly-sustain` passed CTest 1/1. The test covers synthetic chord capture, hold through silence, bypass decay, reset clearing, finite output bounded to ±16, parameter bounds, zero stereo callback allocations, bit-exact output when 4,097-frame active/release buffers are partitioned into 257-frame calls, and dry-path bypass comparison. The active Normal dry path begins at frame 0 and matches bypass exactly when FX Level is zero; with wet enabled the frame-0 dry impulse remains immediate. The wet `PolyPitchShifter` reports 256 frames / 5.33333 ms. A direct unshifted mono impulse probe measured its first nonzero sample at frame 196 and peak at frame 512 (peak 1.15095), so neither impulse onset nor peak is a single fixed wet delay for this windowed STFT path. The frozen-loop position and the intentional Attack envelope also affect wet onset; Attack is not fixed latency. `make web-smoke-poly-sustain` passed HeadlessChrome at 48 kHz using the existing 48,000-frame stereo Guitar Techs DI plus 96,000 silent frames. Held-silence RMS was 0.00070958; bypass was applied at frame 48,000; release RMS in the first 100 ms was 0.00058963 and in the final 100 ms 0.000000781; reset/replay maximum sample error was 0. Active WASM effect memory is 548,132 B.

On an AMD Ryzen 9 5950X, `make bench-poly-sustain` used 48 kHz stereo, 128-frame callbacks (2.66667 ms deadline), and individual callback timings. Capture-start times 200 first-enabled callbacks after pre-filling more than the 80 ms capture history; setup is outside the timer. Active hold has 2,000 warm-ups and 12,000 measured silent-input callbacks. For release, each trial starts with a captured chord, warms the Attack envelope for `ceil(Attack duration / 128-frame callback)` callbacks (84 at 222 ms; 750 at 2 s), then times the first bypass callback; setup is outside the timer. The separate release-tail profile begins from the same fully held state and measures 4,000 callbacks through decay/passthrough. The default project profile is 0 semitones, Attack 222 ms, Decay 2 s, FX Level 1, Level 0 dB, Normal operation. Maximum bounds use +12 semitones, Attack 2 s, Decay 10 s, FX Level 1, Level +12 dB, Normal operation. All percentiles below are percentages of the per-callback deadline; every event/profile had zero deadline misses. Transition percentiles use 200 callback samples, so p99.9 equals the observed maximum.

| Event | Samples | Default p50 / p95 / p99 / p99.9 / max | Maximum-bounds p50 / p95 / p99 / p99.9 / max |
|---|---:|---:|---:|
| Capture start | 200 | 7.715 / 9.450 / 10.740 / 11.025 / 11.025% | 8.667 / 8.953 / 9.265 / 9.300 / 9.300% |
| Silent hold | 12,000 | 9.768 / 10.654 / 11.912 / 13.994 / 18.872% | 11.851 / 15.004 / 17.781 / 19.711 / 22.729% |
| Release transition | 200 | 10.024 / 12.446 / 12.874 / 13.430 / 13.430% | 11.422 / 14.150 / 16.787 / 21.991 / 21.991% |
| Release tail | 4,000 | 0.022 / 10.003 / 10.540 / 12.902 / 21.088% | 11.007 / 11.470 / 12.418 / 14.921 / 16.034% |

Each event/profile reports 552,816 B native state. An earlier run recorded a 62.56% maximum-bound silent-hold callback while p99.9 was 19.73%; this run's maximum was 22.73%. Host timing maxima vary and the cause is unverified; neither run missed a deadline. The previously reported 18.03% maximum came from steady active-hold timing, not capture. These desktop timings do not predict Android, Linux, or Windows target-device behavior. Windows MinGW shared-core/offline-renderer/benchmark cross-build passed; native Windows UI/audio-device runtime and physical Stadium listening remain untested.

The following fresh run on 2026-12-12 used the same AMD Ryzen 9 5950X Release workload and callback budget. It supersedes the table above for the current build; the earlier table and its host-variation notes are retained as historical measurements. All profiles again had zero callback deadline misses. Current `memory_bytes()` is 552,824 B native (the earlier report was 552,816 B; the 8 B layout difference was not isolated). `make web-test-poly-sustain` reports 548,140 B active WASM effect memory (earlier report: 548,132 B). Neither value includes the rest of the app or WASM runtime.

| Event | Samples | Default p50 / p95 / p99 / p99.9 / max | Maximum-bounds p50 / p95 / p99 / p99.9 / max |
|---|---:|---:|---:|---:|
| Capture start | 200 | 8.408 / 10.109 / 12.292 / 12.463 / 12.463% | 8.258 / 9.225 / 13.096 / 15.353 / 15.353% |
| Silent hold | 12,000 | 9.697 / 11.193 / 12.663 / 17.124 / 22.263% | 11.016 / 13.430 / 16.251 / 25.527 / 38.677% |
| Release transition | 200 | 10.394 / 12.901 / 14.354 / 16.371 / 16.371% | 11.628 / 13.436 / 15.884 / 16.357 / 16.357% |
| Release tail | 4,000 | 0.020 / 9.868 / 12.080 / 17.788 / 18.171% | 11.773 / 12.630 / 14.835 / 23.490 / 28.192% |

The 2026-12-12 Windows live-host route regression also profiles the whole WASAPI processor callback at 48 kHz stereo / 128 frames (2.6667 ms budget), with 512 warm-ups and 20,000 active callbacks. On the same Ryzen 9 5950X Linux test host, p50/p95/p99/p99.9/max uses 9.5706/10.9814/13.9744/17.5343/60.1981% of the callback budget. The alternating peak-limiter-only baseline p95 is 0.0240%; the paired p95 increment is 10.9556%. There are 0/20,000 deadline misses and zero callback allocations. The host processor object is 5,952 B and the existing effect state is 552,824 B. The route adds zero fixed dry-path frames and inherits the effect's reported 256-frame / 5.333 ms wet shifter; impulse onset and peak remain window/loop/envelope-dependent rather than a single fixed wet delay. The local 48,000-frame Guitar-TECHS DI test yields held-output RMS 0.03809628 and shared-DSP error RMS 0. This measures the shared callback on Linux, not a physical Windows WASAPI endpoint or Line 6 DSP percentage.

## HeadRush Prime Acoustic Sim role — project-authored Acoustic Simulator (2026-12-01)

The current [HeadRush Prime product page](https://www.headrushfx.com/products/prime/) lists Acoustic Sim under EQ and its model card says “Inspired by Boss® Acoustic Simulator”; it lists Acoustic Pre separately as HeadRush Original. The page provides no Acoustic Sim control table, ranges, or defaults. The v5.2 guide is listed but could not be inspected in this pass; the readable v5.0 guide does not provide an Acoustic Sim parameter table. The project controls, ranges, defaults, and signal processing are authored for this project and do not claim Prime/BOSS settings, DSP, or sound parity.

The optional Acoustic Simulator is picker ID 141 / display 142 under **Instrument simulation**, disabled by default. Its project-authored role uses body/character profiles, resonance/body shaping, attack/upper-harmonic shaping, Mix, and Level. Native state reports 360 B and active browser/WASM state reports 344 B; these differ by ABI. The effect adds zero fixed latency and `process()` performs no allocations.

`make test-acoustic-simulator`, `make web-test-acoustic-simulator`, `make windows-cross-build`, and `make bench-acoustic-simulator` passed. Headless Chrome exercised the actual Play button with 48,000 frames of the existing local stereo guitar DI at 48 kHz. Enabled-vs-dry output differed by RMS 0.00726142 / peak 0.03335172; the processed output differed from the prerecorded dry fixture by RMS 0.05153051 / peak 0.20113659. Mix at zero matched dry exactly (maximum error 0), disabled bypass maximum error was 9.41e-14, changed parameters altered output (RMS 0.05503531 / peak 0.22838092), and reset repeated exactly (maximum error 0). The effect-specific browser memory report was 344 B; the separate 82,872,112 B report from the fresh browser run is for the entire chain, not this effect.

Run 1 of `make bench-acoustic-simulator` on AMD Ryzen 9 5950X Release, 48 kHz stereo/128-frame callbacks (2.6667 ms budget), recorded about 0.092% p50 callback-budget use and per-profile maxima from 0.410% to 1.060%. Run 2, repeated on 2026-12-01, measured 20,000 callbacks per profile and reported the following p50/max percentages:

| Profile | p50 | Max | Deadline misses |
|---|---:|---:|---:|
| Neutral | 0.073% | 0.644% | 0/20,000 |
| Default | 0.073% | 0.387% | 0/20,000 |
| Full body | 0.073% | 0.939% | 0/20,000 |
| Attack | 0.073% | 0.523% | 0/20,000 |
| Piezo-like | 0.074% | 0.377% | 0/20,000 |
| Maximum profile | 0.074% | 2.103% | 0/20,000 |

Run 2 p50 values span 0.073–0.074%, and its maxima span 0.377–2.103% of the 2.6667 ms callback budget; all profiles had 0/20,000 deadline misses. It reported 360 B native state, zero fixed-added-latency frames, and zero process allocations in every profile.

Fresh Run 3 of `make bench-acoustic-simulator`, on AMD Ryzen 9 5950X Release at 48 kHz stereo with 128-frame callbacks (2.6667 ms budget), measured 20,000 callbacks per profile:

| Profile | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
|---|---:|---:|---:|---:|---:|---:|
| Neutral | 0.092% | 0.133% | 0.142% | 0.308% | 0.827% | 0/20,000 |
| Default | 0.075% | 0.075% | 0.104% | 0.260% | 0.717% | 0/20,000 |
| Full body | 0.075% | 0.075% | 0.076% | 0.275% | 0.881% | 0/20,000 |
| Attack | 0.075% | 0.076% | 0.076% | 0.276% | 2.368% | 0/20,000 |
| Piezo-like | 0.075% | 0.114% | 0.117% | 0.317% | 0.832% | 0/20,000 |
| Maximum profile | 0.075% | 0.076% | 0.112% | 0.315% | 0.529% | 0/20,000 |

Fresh Run 3 p50 values span 0.075–0.092%, and maxima span 0.529–2.368% of the callback budget. All profiles had 0/20,000 deadline misses; the run reported 360 B native state, 344 B active WASM state, zero fixed latency, and zero process allocations. All three runs are host-only desktop measurements; they do not predict device CPU/audio behavior or establish a cause for the different maxima. Human listening and physical HeadRush/BOSS hardware comparison remain open.

## Fender Tone Master Pro Stereo Harmonic Tremolo — project-authored (2026-11-30)

The project-authored stereo two-band tremolo keeps fixed processor state only: 136 B native state, no delay line/lookahead, and zero added sample delay. Its complementary one-pole split has frequency-dependent phase response; this is not fixed algorithmic latency. Native processing performs no heap allocation. These controls and DSP are project choices, not Fender settings or parity.

Release benchmark, AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame blocks, 2.66667 ms callback budget, 20,000 callbacks/profile:

| Profile | p50 | p95 | p99 | p99.9 | Max | Native state |
|---|---:|---:|---:|---:|---:|---:|
| Default parameters | 0.05% | 0.05% | 0.09% | 0.24% | 1.23% | 136 B |
| Worst LFO/stereo settings | 0.05% | 0.07% | 0.09% | 0.31% | 2.05% | 136 B |

### Windows WASAPI host route (2026-12-11)

The live host exposes the existing project-authored effect as `--effect stereo-harmonic-tremolo`. The route adds no DSP delay line or fixed sample latency. The existing effect state is **136 B**; the containing WASAPI processor object is **5,656 B**. At 48 kHz stereo/128 frames on the local Linux Release host, a 1,024-callback smoke measurement with project settings Rate 4.25 Hz, Depth 0.8, Crossover 650 Hz, Stereo Width 0.9, Mix 0.75, and Smoothing 2 ms reported p50/p95/p99/max of **0.0690/0.0694/0.0814/0.8734%** of the 2.667 ms callback budget, with **0/1,024** deadline misses and **0** callback allocations. This times the full project processor callback, including its host wrapper, bypassed output EQ, and limiter; it excludes Windows WASAPI endpoint, COM, and device scheduling and is not an isolated effect-only delta or a Windows/device guarantee.

The host callback also processed 48,000 frames from the existing local Guitar-TECHS stereo DI: output-vs-dry RMS difference was **0.01818910**, shared-effect comparison RMS error was **0.00000000**, and callback allocations remained zero. `make -s test-windows-host`, `make -s windows-cross-build`, and the full 168/168 CTest suite pass. Physical Windows endpoint playback and listening remain manual; these are project measurements and make no Fender DSP or sound-parity claim.

## Line 6 Helix Stadium Ratchet — project-authored (2026-11-30)

At 48 kHz stereo, the default 125 ms capture uses 48,088 B native state; the project maximum of 2.0 s / 96,000 frames uses 768,088 B. These totals include the effect object and capture storage. The maximum-setting test checks the exact configured byte bound and confirms shorter/re-expanded configurations reuse the allocation. `process()` performs no heap allocation. The ordinary dry input path has zero fixed sample latency; the repeated snippet cannot begin until capture completes (125 ms default, up to 2 s). This capture wait is separate from fixed input-path latency.

`make bench-ratchet` on AMD Ryzen 9 5950X Release, 48 kHz stereo/128-frame callbacks (2.6667 ms budget), 20,000 calls: p50/p95/p99/p99.9/max = 0.0401/0.0401/0.0405/0.1894/1.8705% of the callback budget. The benchmark times the default capture configuration and separately reports the maximum capture memory. This isolated desktop measurement is not a target-device performance estimate. Focused HeadlessChrome local-DI Play/reset/operation/bypass checks and Windows MinGW cross-build pass. Manual listening and physical-unit/target-device checks remain open; Ratchet is excluded from CLI parity because the offline renderer has no Ratchet reference implementation.

These isolated processor-call timings are desktop measurements, not full-chain or Windows/Android/Linux device predictions. The maximum figures are scheduling-sensitive outliers. The native benchmark reports the 136 B C++ object footprint; the browser chain reports 112 B for active effect memory using its separate accounting. The focused browser/WASM smoke captures 48,000 local guitar-DI frames (peak 0.1800281, dry RMS difference 0.0392785) and reports active effect memory. Its prerecorded fixture is dual-mono, so left/right difference is 0; the native regression test exercises stereo band movement with distinct channel content. The generic browser/native comparison excludes SHT because the offline CLI has no SHT stage. The browser reset/replay assertion initially exposed asynchronous source-start timing. The smoke now resets the chain on the first non-silent input sample and waits for that reset acknowledgement before scheduling playback; three consecutive post-fix runs produced exact replay (`resetReplayMaxError: 0`). `make test-stereo-harmonic-tremolo`, `make web-test-stereo-harmonic-tremolo`, and `make windows-cross-build` pass. See `make bench-stereo-harmonic-tremolo` for the repeatable local benchmark.

## Fractal FM9-family Ladder Filter / Touch-Ladder — project-authored (2026-11-30)

The project-authored effect is a fixed-state four-stage ladder-style filter with no delay line, lookahead, or heap-owned buffer. Native processor state is 200 B and active browser/WASM effect state is 196 B; processing performs no allocation and adds zero sample delay. The browser reported 81,908,244 B for the whole processor chain inside a fixed 100,663,296 B WASM heap; neither number is the Ladder Filter's incremental effect memory. Its IIR phase response is frequency-dependent, which is normal filter behavior rather than fixed signal-path latency. The browser smoke checks active-effect memory reporting while playing the local prerecorded Guitar-TECHS DI.

Release benchmark, AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame blocks, 2.66667 ms callback budget, 20,000 callbacks/profile:

| Profile | p50 | p95 | p99 | p99.9 | Max | Native state |
|---|---:|---:|---:|---:|---:|---:|
| Default parameters | 0.1174% | 0.1478% | 0.1819% | 0.4253% | 2.7361% | 200 B |
| Worst LFO settings | 0.1808% | 0.2592% | 0.2667% | 0.5576% | 4.1667% | 200 B |
| Touch envelope settings | 0.1748% | 0.1767% | 0.2445% | 0.4403% | 0.9799% | 200 B |

These are isolated processor-call measurements on one desktop CPU, not whole-chain cost or a Windows/Android/Linux target-device prediction. The maximum values include scheduling-sensitive outliers; the percentile tail is the more useful estimate of steady callback demand. See `make bench-fractal-ladder-filter` for the repeatable local benchmark.

## Line 6 Helix Stadium PortaBox 424 control-role coverage (2026-11-30)

The existing project-authored Porta Preamp at Drive & fuzz ID 73 / display 74 is used for the five documented PortaBox control roles. It is a two-stage soft-clipping preamp with project-authored shelves, ranges, and defaults; this is not Line 6/JHS circuit, DSP, or sound parity. The processor stores 128 B at 48 kHz stereo, adds no fixed latency, and performs no allocation in `process()`.

The isolated Release benchmark used an AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame callbacks (2.6667 ms deadline), 3,000 warm-up and 20,000 measured callbacks per profile. Values are the share of one callback deadline; both profiles had 0/20,000 deadline misses:

| Profile | p50 | p95 | p99 | p99.9 | Max | Misses |
|---|---:|---:|---:|---:|---:|---:|
| Default controls | 0.1358% | 0.1984% | 0.2505% | 0.3904% | 0.7373% | 0/20,000 |
| Both gain stages at +24 dB | 0.2494% | 0.3259% | 0.4605% | 0.6687% | 3.8165% | 0/20,000 |

The browser suite's whole-chain 10-second stereo C-Verb case uses 81,028,252 B of reported chain storage and 120,848,384 B of WebAssembly linear memory under the 128 MiB ceiling. The ordinary browser/native guitar-chain comparison reported 83,494,040 B across the processor inventory. These figures describe the whole effect engine, not Porta Preamp's 128 B object. They also reveal that current all-effects chain memory remains large; this feature did not increase its buffer allocation. Desktop timing does not predict Android, Linux-device, Windows, or live-guitar performance.

## Line 6 Helix Stadium XL — PortaBox 424 Inspired (2026-12-01)

The project-authored two-stage distortion at Drive & fuzz ID 142/display 143 stores 144 B natively and reports 136 B active browser/WASM effect storage. It has no fixed latency or process-time allocations. The focused native allocation test is separate from the timing benchmark, which only subtracts a matched copy-only baseline. The fresh browser run reports 82,872,112 B for the entire chain; this is not PortaBox's 136 B effect storage.

Ryzen 9 5950X Release, 48 kHz stereo, 128-frame callbacks (2.66667 ms budget), 20,000 callbacks/profile measured as 400 batches of 50. Values are percentages of one callback budget. All 20,000 callbacks in each profile were certified under budget because each raw 50-callback batch completed in less than one callback budget; the benchmark does not time individual callbacks.

| Profile | p50 | p95 | p99 | p99.9 | Max | Certified misses |
|---|---:|---:|---:|---:|---:|---:|
| Clean | 0.08845% | 0.13782% | 0.14077% | 0.14655% | 0.14655% | 0/20,000 |
| Default | 0.08846% | 0.11683% | 0.13700% | 0.16736% | 0.16736% | 0/20,000 |
| High-gain tone | 0.05489% | 0.06089% | 0.08858% | 0.10951% | 0.10951% | 0/20,000 |
| Maximum bounds | 0.04657% | 0.05816% | 0.06766% | 0.09552% | 0.09552% | 0/20,000 |

These are isolated processor-call estimates on one desktop CPU, not full-chain cost or Android/Linux/Windows target-device predictions. Human listening and physical comparison remain open. The focused browser check uses local prerecorded guitar audio; no vendor DSP, circuit, or sound parity is claimed.

Fresh `make bench-porta-box424` run on 2026-12-01, AMD Ryzen 9 5950X Release, 48 kHz stereo, 128-frame callbacks (2.66667 ms budget), 20,000 callbacks/profile in 400 batches of 50:

| Profile | p50 | p95 | p99 | p99.9 | Max | Certified misses |
|---|---:|---:|---:|---:|---:|---:|
| Clean | 0.09802% | 0.10557% | 0.11373% | 0.13007% | 0.13007% | 0/20,000 |
| Default | 0.10057% | 0.10457% | 0.10549% | 0.11522% | 0.11522% | 0/20,000 |
| High-gain tone | 0.06264% | 0.06617% | 0.06732% | 0.07376% | 0.07376% | 0/20,000 |
| Maximum bounds | 0.05324% | 0.05702% | 0.08563% | 0.09008% | 0.09008% | 0/20,000 |

For this fresh run, each raw batch completed below one callback budget; the zero certified-miss count is a conservative batch bound, not individual callback timing. These host-only measurements do not predict target-device performance. The focused native test verifies no process allocations; the benchmark itself does not.

## Fender Tone Master Pro Glooper-inspired two-lane looper (2026-11-30)

Fender's [feature article](https://www.fender.com/articles/instruments/tone-master-pro-firmware-update) describes Glooper as multiple loops at different speeds that can be adjusted, pitch-shifted, frozen, and reversed; the official [firmware history](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates) records its introduction in v1.4.71. The current official Model Guide-H PDF is [linked](https://www.fmicassets.com/Damroot/Original/10146/OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf), but its body could not be inspected. A secondary [v1.4 / Rev-E mirror](https://www.scribd.com/document/830997091/OM-2274900000-Tone-Master-Pro-Model-Guide-EN) (PN7729032000, printed p.61) lists Time and other controls; it does not establish current Guide-H applicability. Numeric ranges/defaults, simultaneous loop count/capacity, algorithm, DSP, and latency remain unverified. Firmware pages checked 2026-12-05 differ by region: en-US v1.8.85 (2026-11-18); en-GB/en-AU v1.8.87 (2026-11-23). Installed firmware is unknown. TabletFX's two lanes, fixed two-second buffers, Time cap, controls, and defaults are project-authored. Rate changes use linear resampling and change pitch; they do not implement pitch-preserving shifting.

The standalone native Glooper state is 1,536,128 B at 48 kHz stereo, including 1,536,000 B of preallocated stereo loop samples; the new Time state adds 32 B versus the prior 1,536,096 B baseline. `process()` performs no allocations and adds zero fixed latency; input passes through in the current frame. At different playback rates, interpolation can skip/repeat source positions, particularly above 1×. The browser's 85,352,288 B `chainMemoryBytes` report is the entire chain, and its fixed WebAssembly heap is 100,663,296 B; these are not the standalone Glooper allocation. The fixed two-second buffers are not resized by the project-authored Time capture cap.

The isolated desktop benchmark used an AMD Ryzen 9 5950X 16-Core Processor, Release build, 48 kHz stereo, 128-frame callbacks (2.6667 ms deadline), 1,000 warm-up callbacks, and 5,000 measured callbacks per profile. Values are p50/p95/p99/p99.9/max as percent of one callback deadline; each profile had 0/5,000 deadline misses:

| Profile | p50 | p95 | p99 | p99.9 | Max | Misses |
|---|---:|---:|---:|---:|---:|---:|
| Empty / bypassed-equivalent | 0.0143% | 0.0146% | 0.0259% | 0.0319% | 0.0349% | 0/5,000 |
| Recording two lanes | 0.0296% | 0.0304% | 0.0398% | 0.0998% | 0.2652% | 0/5,000 |
| Simultaneous playback at different rates | 0.1384% | 0.2025% | 0.2205% | 0.5771% | 0.6874% | 0/5,000 |
| Overdub two lanes | 0.1403% | 0.1410% | 0.1414% | 0.3360% | 0.9724% | 0/5,000 |
| Reverse and forward playback | 0.1406% | 0.1414% | 0.2149% | 0.3341% | 0.5737% | 0/5,000 |
| Frozen playback | 0.1380% | 0.1388% | 0.2021% | 0.3435% | 0.8074% | 0/5,000 |

`make test-glooper` passed focused native tests, `make web-test-glooper` passed local prerecorded-guitar browser UI Play/capture, and `make windows-cross-build` passed the MinGW shared-core/offline-renderer build. Desktop timing is a project measurement, not a total-chain result or a target-device estimate. Human listening, physical-device comparison, installed firmware, native Windows UI/runtime, and target-device timing remain open; no Fender DSP, latency, or sound parity is claimed.

### Time cap follow-up (2026-12-05)

Each lane now exposes a project-authored Time capture cap of 0.25–2.00 s (default 2.00 s). The original two-second backing store remains fixed; 48 kHz stereo storage remains 1,536,000 B, and `process()` neither allocates nor resizes memory. A shorter preselected Time finalizes the take at its frame limit; reducing Time below an active take's captured length finalizes it immediately. Later Time edits do not truncate an existing loop. The native regression tests verify these cases and fixed capacity. The new native state is 1,536,128 B (+32 B compared with the pre-Time 1,536,096 B baseline). Fixed latency remains zero.

`make web-test-glooper` passed HeadlessChrome 151 using local prerecorded stereo Guitar-TECHS DI. The UI assertion verifies Time bounds/defaults and independent lane values `[0.25, 1.25]` through appended WASM parameters 10–11; a request-ID acknowledgment after `_tf_chain_set_glooper()` returns the same pair. Lane 0 is the 0.25 s playback/capture lane; lane 1 is set to 1.25 s and reaches the WASM setter but is not the browser playback lane. The full one-second dry/loop output captures contained 96,000 interleaved samples; playback difference RMS was 0.0638389088, peak 0.191192627. Whole-chain memory was 85,352,288 B and the fixed WASM heap was 100,663,296 B. The browser assertion verifies the parameter path and Play/capture, while native tests assert the exact cap frame count.

The fresh Ryzen 9 5950X Release benchmark used 48 kHz stereo, 128-frame callbacks (2.6667 ms deadline), 1,000 warm-up and 5,000 measured callbacks/profile. Values are p50/p95/p99/p99.9/max as percent of the callback deadline; each profile had 0/5,000 misses:

| Profile | p50 | p95 | p99 | p99.9 | Max | Misses |
|---|---:|---:|---:|---:|---:|---:|
| Empty | 0.0150% | 0.0319% | 0.0341% | 0.2944% | 0.6379% | 0/5,000 |
| Recording two lanes | 0.0315% | 0.0503% | 0.0874% | 0.3150% | 0.8048% | 0/5,000 |
| Two-lane playback at different rates | 0.1406% | 0.2385% | 0.3630% | 1.2090% | 3.1771% | 0/5,000 |
| Overdub two lanes | 0.2235% | 0.3450% | 0.4512% | 0.8303% | 1.4284% | 0/5,000 |
| Reverse and forward playback | 0.1403% | 0.2715% | 0.5471% | 1.8473% | 3.0402% | 0/5,000 |
| Frozen playback | 0.1410% | 0.2786% | 0.3683% | 0.4871% | 0.7178% | 0/5,000 |

The benchmark does not emit an average. The observed p50 changes versus the previously recorded run are +0.0007, +0.0019, +0.0022, +0.0832, −0.0003, and +0.0030 percentage points in profile order. Since these are separate host runs with scheduler-sensitive tails, this is not a controlled attribution of added CPU to the Time branch; the current measurement shows callback-budget cost, not total-chain DSP use. The checked Windows MinGW cross-build also passes; native Windows UI/runtime, manual listening, physical-device comparison, and target-device CPU/latency remain open.

## Glooper-inspired shared loop-return pitch shift (2026-12-14)

Fender's official feature article describes Glooper loops that can be adjusted, pitch-shifted, frozen, and reversed. The official U.S. firmware history, checked 2026-12-14, lists v1.8.87 dated 2026-11-23 and records Glooper's introduction in v1.4.71 dated 2024-11-20; its current release note does not mention a Glooper change. This does not establish unchanged behavior or installed firmware. Fender publishes no Glooper algorithm, pitch range/default, latency, or DSP figure. TabletFX's shared ±12-semitone control (default 0) is project-authored and uses the existing Eco STFT pitch shifter after summing both loop lanes. It does not alter loop playback rate/duration or pitch-shift the live dry path. Zero semitones bypasses the shifter and retains immediate output; active pitch reports 128 samples of latency on the wet loop return (2.667 ms at 48 kHz). One shared instance avoids the memory and processing cost of a separate shifter on each lane.

At 48 kHz stereo, the native Glooper object reports 1,786,200 B, up 250,072 B from the prior 1,536,128 B native state; 1,536,000 B remains the two loop sample buffers. The focused browser/WASM effect reports 1,783,508 B. Construction prepares the pitch-shifter state; `process()` adds no allocations. At neutral pitch, the measured profile skips the shifter work.

The isolated native benchmark ran on an AMD Ryzen 9 5950X 16-Core Processor, Release build, 48 kHz stereo, 128-frame callbacks (2.6667 ms deadline), 3,000 warm-up calls, and 20,000 measured calls/profile. Percentages are wall time as a share of that single callback deadline, not manufacturer DSP or whole-chain use. Every profile had zero deadline misses:

| Profile | p50 | p95 | p99 | p99.9 | Max | Misses |
|---|---:|---:|---:|---:|---:|---:|
| Two-lane playback, neutral pitch | 0.1448% | 0.1452% | 0.2276% | 0.4718% | 0.8899% | 0/20,000 |
| Two-lane playback, +12 semitones | 10.7973% | 13.2874% | 14.7484% | 18.8004% | 29.2932% | 0/20,000 |
| Two-lane playback, −12 semitones | 11.5252% | 12.8913% | 15.0777% | 18.5716% | 35.6638% | 0/20,000 |

The latest run measured the active Eco pitch path at 12.9–13.3% p95 and 18.6–18.8% p99.9 of the desktop callback budget; maximum callbacks reached 29.3% (+12) and 35.7% (−12), with no miss in 20,000 calls. Against the same-run two-lane playback baseline, this is a material CPU increase. A prior independent run recorded 14.0–14.1% active p95; scheduler-sensitive results vary, so these isolated desktop measurements are not target-device guarantees. Sustained Android, Linux audio-device, and Windows device load is unmeasured. Native tests verify both pitch directions against 220 Hz test tones, loop duration/rate retention, bounds, reported latency, and zero process allocations. HeadlessChrome 151 played local Guitar-TECHS stereo DI through the visible browser Record/Finish/Play flow; at +12 semitones the captured output differed from the unshifted loop capture by RMS 0.102501, and the test read the 1,783,508 B per-effect WASM memory. This verifies routing and signal change, not listening quality or Fender parity.

`make test-glooper`, `make web-test-glooper`, the focused Windows route/parser test, and `make windows-cross-build` cover native, browser/WASM, and compile/runtime-call paths. A portable Windows processor test is not physical Windows endpoint playback. Human listening, the exact current Model Guide-H applicability, installed firmware, physical Windows output, and sustained target-device timing remain manual or unknown.

## Fractal FM9-family Plex Verb role coverage — project-authored feedback reverb (2026-11-30)

The November 2026 [Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf), printed pp. 87–90, describes Plex Verb as a type inside Plex Delay and names Reverb Size and Decay Time; it publishes no numeric bounds/defaults or separate topology. The PDF cover lists FM9, though the FM9 Downloads page describes the guide as covering Axe-Fx III/FM3. The project uses Size 0–1 (0.5), Decay 0.2–12 s (3 s), Mix 0–100% (25%), disabled by default. These are project-authored controls, not Fractal values.

Native state is 97,096 B; active browser/WASM effect state is 97,056 B and is 0 B while disabled. Processing performs no allocation, the dry path adds 0 samples, and wet onset is 1,065 samples at default Size and 1,528 at maximum Size. HeadlessChrome 151 played local Guitar-TECHS stereo DI through the Reverb picker row: dry RMS 0.0569744, settled zero-Mix error RMS 0, wet difference RMS 0.0601934, and reset replay error RMS 0.

On AMD Ryzen 9 5950X Release, 48 kHz stereo/128-frame callbacks (2.6667 ms deadline), with 3,000 warm-up and 20,000 measured calls, both profiles had zero deadline misses. Default Size/Decay p50/p95/p99/p99.9/max were 0.3397/0.3446/0.5201/0.6034/1.2762% of the callback budget. Maximum Size/long Decay measured 0.3379/0.4320/0.5737/0.8663/11.9640%. The maximum-size max is a callback outlier; it remained below the deadline, with 0/20,000 misses. These are isolated desktop processor calls, not full-chain or target-device guarantees.

## Line 6 Helix Stadium Hard Gate — project-authored fast gate (2026-11-29)

Stadium's current [model catalogue](https://line6.com/helix-stadium-models/) lists a Mono/Stereo Line 6 Original Hard Gate, but the current [Effects manual](https://manuals.line6.com/en/helix-stadium/live/effect-blocks) does not publish its individual controls, numeric bounds, or defaults. Its generic Dynamics Sidechain behavior is not a Hard Gate parameter table. TabletFX therefore uses its own threshold −55 dB, floor −96 dB, hysteresis 4 dB, attack 0.2 ms, hold 35 ms, and release 30 ms. This section measures only that project processor.

The native Fast Hard Gate owns 88 B of fixed state; the browser/WASM effect reports 68 B in the 81,727,344 B chain. It adds zero fixed audio-path samples and `process()` performs no allocations. HeadlessChrome 151 played the existing local Guitar-TECHS stereo DI through the categorized Dynamics row (ID 128): the focused UI-to-Play/capture test measured dry RMS 0.0592033, gated RMS 0.0337345, and relative difference RMS 0.806618 using test-only controls derived from the recorded file. This validates the browser signal path, not a preset sound or gate-quality judgment.

On an AMD Ryzen 9 5950X Release build, 48 kHz stereo with 128-frame callbacks (2.6667 ms), after 3,000 warm-up and 20,000 measured calls, the default and threshold-transition stress profiles each had 0/20,000 deadline misses and zero processing allocations. p50/p95/p99/p99.9/max were 0.0191/0.0191/0.0240/0.0308/0.5501% (default) and 0.0191/0.0251/0.0289/0.1024/0.6139% (transition stress). These are isolated desktop DSP calls, not total-chain timing, audio-device latency, or a target-device estimate. `make windows-cross-build` compiled the shared core and offline renderer; it does not validate the native Windows UI/audio runtime. Human listening and Android/Linux/Windows device timing remain open.

### Synchronized external detector route (2026-12-12)

The optional project-authored route reuses the gate's existing detector logic
and the browser chain's preallocated 32,768 B detector scratch, which was
already present for Studio Compressor sidechain processing. The Fast Hard Gate
owns 88 B native / 68 B browser-WASM state. The Windows portable processor
object is 6,896 B including all members; its 512 B detector scratch is reused
for this route, not added for the gate. The browser smoke reports 89,516,596 B
for the entire active chain, not incremental Fast Hard Gate memory. The route
adds no fixed samples and `process_with_detector()` allocates nothing.

`make -s test-windows-fast-hard-gate-sidechain` directly times 16,000 calls per
route on an AMD Ryzen 9 5950X Linux Release build (the portable WASAPI
processor, not a Windows endpoint), 48 kHz stereo and 128 frames per callback
(2,666.667 µs deadline). Values are callback time as a percentage of that
deadline; individual calls are timed and p50/p95/p99/p99.9/max include normal
host scheduling noise:

| Route | p50 | p95 | p99 | p99.9 | max | Deadline misses / calls | Callback allocations |
|---|---:|---:|---:|---:|---:|---:|---:|
| Block Input (default) | 0.03787% | 0.03787% | 0.06713% | 0.26775% | 21.10744% | 0/16,000 | 0 |
| Synchronized stereo Right detector | 0.03862% | 0.03862% | 0.06338% | 0.20625% | 1.00991% | 0/16,000 | 0 |

The largest timings are scheduling outliers but remained below the callback
deadline. A single paired run does not establish a stable marginal CPU cost;
the p95 difference was small and changed direction in earlier runs. The
focused browser/WASM Play test uses the local prerecorded Guitar-TECHS guitar
DI as Left program audio plus a test detector on Right; output is duplicated
exactly to stereo (L/R error 0), with no additional audio buffers. Native gate
tests, browser/WASM Play/capture, focused Windows processor tests, and the
MinGW build pass. Physical Windows playback, sustained target-device timing,
and human listening remain manual.

## Line 6 Helix Stadium Noise Gate — project-authored sidechain route (2026-12-12)

The current Stadium catalogue lists Noise Gate Mono and Noise Gate Stereo,
first appearing in firmware 1.0. The shared Effects-manual Dynamics Sidechain
choice defaults to Off/block input and has Instrument, Mic, Return, USB, and
S/PDIF as examples; the full selector and Noise Gate-specific routing are not
published. The manual selector lists v1.4 Rev D, v1.3 Rev B, and v1.2; the
hardware v1.4.2 release notes (2026-10-27) have no Noise Gate-specific entry.
Installed firmware is unknown. TabletFX therefore implements only its own
optional synchronized stereo Left-program / Right-detector route, retaining
Block Input as default; it does not claim Stadium routing or settings parity.

The native `NoiseGate` state is 64 B and the browser/WASM effect reports 52 B.
On Windows, the selected-only `NoiseGateState` wrapper (gate plus retained
settings) is 104 B; the complete portable WASAPI processor object is 6,912 B.
Its existing 512 B detector scratch is reused. Browser/WASM reuses its
preallocated 32,768 B detector scratch and adds no audio buffer. The focused
browser test reported 89,516,604 B for the complete active chain, not
incremental gate cost. The route adds no fixed samples and allocates nothing
on the processing/callback path.

`make -s test-windows-noise-gate-sidechain` measured 16,000 callbacks per route
on the AMD Ryzen 9 5950X Linux Release build, using the portable WASAPI
processor (not a Windows audio endpoint), at 48 kHz stereo / 128 frames per
callback (2,666.667 µs deadline). Each entry is the individual callback time
as a percent of that deadline. A single paired sample is not a stable marginal
CPU estimate; maximums include scheduler noise:

| Route | p50 | p95 | p99 | p99.9 | max | Deadline misses / calls | Callback allocations |
|---|---:|---:|---:|---:|---:|---:|---:|
| Block Input (default) | 0.03450% | 0.03450% | 0.06750% | 0.24225% | 2.02729% | 0/16,000 | 0 |
| Synchronized stereo Right detector | 0.03563% | 0.03563% | 0.06488% | 0.24900% | 0.92329% | 0/16,000 | 0 |

HeadlessChrome 151 played the existing local Guitar-TECHS DI through the real
browser Play/capture path: active detector RMS was 0.00210254, silent-detector
RMS was 0.000000547, and duplicated L/R output error was 0. The selected route
does not change the browser's global chain-memory figure or allocate another
audio buffer. Focused native gate CTest, browser/WASM Play/capture, the Windows
processor test, and Windows MinGW build pass. Physical Windows playback,
sustained target-device timing, and human listening remain manual.

## HeadRush Prime Drum Machine project-authored generator (2026-11-28)

The Prime User Guide v5.0.0 and v5.2.0 cumulative notes identify a Drum Machine feature and list 16 kits/134 styles but do not publish its numeric controls, defaults, DSP use, latency, or CPU budget. TabletFX's separate synthesized rhythm source is a project implementation at Loop & performance picker ID 127; it does not load samples and starts disabled. Its four styles, bounds, defaults, and synthesis are project choices.

At 48 kHz stereo, the native object owns 49,504 B and the active browser/WASM effect reports 49,480 B; the disabled effect allocates 0 B. The output adds zero fixed frames of latency. `process()` allocates no memory. HeadlessChrome 151 with the local stereo Guitar-TECHS DI reports stopped-path identity RMS error 1.8718e−16 and generated-pattern difference RMS 0.0320189. The complete browser test retains its fixed 100,663,296 B WASM heap; these figures are incremental effect state, not whole-browser memory.

On an AMD Ryzen 9 5950X Release build, 48 kHz stereo with 128-frame callbacks (2.6667 ms), after 2,000 warm-up and 10,000 measured callbacks, the generated-style profile used 0.179/0.183/0.258/0.491/1.814% of the deadline at p50/p95/p99/p99.9/max. There were 0/10,000 misses and no processing allocations. This isolated desktop processor-call result excludes host scheduling and the rest of the chain; Android, Linux live-route, and Windows runtime timing remain unmeasured. The MinGW Windows cross-build passes but does not verify a native Windows UI or audio device.

### One-bar Count-In launch (2026-12-06)

Count-In reuses the existing kick/hat synthesizers and pattern scheduler. It adds
no samples, delay line, heap allocation in `process()`, or fixed audio-path
latency. The added transport flag increases `sizeof(DrumMachine)` by 8 B: native
state is 49,512 B; the browser reports 49,488 B active and 0 B while disabled
inside its fixed 100,663,296 B WASM heap.

The browser test captures 4.2 seconds of local prerecorded stereo Guitar-TECHS
DI at 48 kHz. RMS difference from the dry capture was 0.034970 during the first
1.9 seconds (count-in) and 0.034454 from 2.1–4.1 seconds (pattern after
count-in). The test checks both windows, the button/status, finite samples, and
capture length; it is automated playback/capture, not human listening.

AMD Ryzen 9 5950X Release, 48 kHz stereo, 128-frame callbacks, 2.667 ms
deadline; 2,000 warm-up and 10,000 measured callbacks for the continuous
profile, with separate 750-callback one-bar captures:

| Profile | p50 | p95 | p99 | p99.9 | Max | Native state | Allocations | Deadline misses |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Continuous pattern | 0.177% | 0.181% | 0.273% | 0.459% | 0.822% | 49,512 B | 0 | 0/10,000 |
| Immediate first bar | 0.140% | 0.186% | 0.210% | 0.848% | 0.848% | 49,512 B | 0 | 0/750 |
| Count-In first bar | 0.116% | 0.145% | 0.173% | 1.322% | 1.322% | 49,512 B | 0 | 0/750 |

The one-bar profiles contain different sparse/dense voice activity, so their
percentiles are measurements rather than evidence that one launch mode is
faster. `make test-windows-host` verifies the 44.1 kHz WASAPI processor path,
including mono capture to stereo processing; `make windows-cross-build`
compiles `tabletfx_windows_live_host.exe` with the new
`prime-drum-machine` and `prime-drum-machine-count-in` modes. The Windows
device/audio runtime is not available here. These isolated Linux timings do
not predict Windows, Android, or tablet performance.

### Project Auto Tempo and Auto Fill controls (2026-12-08)

Auto Tempo applies the project BPM map only when the selected pattern/style
changes; ordinary parameter edits and manual tempo changes do not trigger it.
Auto Fill checks the selected bar interval and uses the generator's existing
tom/crash turnaround. The controls add 8 B to native state (49,520 B total)
and 8 B to active browser/WASM state (49,496 B); disabled browser state remains
0 B. They add no audio buffers, fixed latency, or `process()` allocations.
Auto Tempo is configuration-time work. Auto Fill adds a bounded counter check
at bar/step boundaries, not an extra audio-rate oscillator or sample source.

The focused browser/WASM test used the existing prerecorded stereo Guitar-TECHS
DI. With Auto Fill enabled at every bar, output differed from Auto Fill Off by
0.0122118 RMS; the Browser/native chain comparison passed. This verifies
control wiring and audible generated output, not Prime fill sound or quality.

On an AMD Ryzen 9 5950X Release build at 48 kHz stereo/128 frames (2.667 ms
deadline), the benchmark measures 2,000 warm-up and 10,000 continuous callbacks
per profile. CPU values are processor-call time as a percentage of one callback
deadline. The profile pairs were measured three times after tightening the fill
bar counter; scheduling-sensitive maxima are retained rather than hidden.

| Run | Profile | p50 | p95 | p99 | p99.9 | Max | Native state | Allocations | Deadline samples |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | Pattern, Auto Fill off | 0.225% | 0.339% | 0.545% | 1.104% | 29.801% | 49,520 B | 0 | 0/10,000 |
| 1 | Auto Fill every 4 bars | 0.258% | 0.347% | 0.544% | 0.902% | 2.266% | 49,520 B | 0 | 0/10,000 |
| 2 | Pattern, Auto Fill off | 0.175% | 0.248% | 0.347% | 1.028% | 13.683% | 49,520 B | 0 | 0/10,000 |
| 2 | Auto Fill every 4 bars | 0.176% | 0.250% | 0.351% | 0.687% | 17.331% | 49,520 B | 0 | 0/10,000 |
| 3 | Pattern, Auto Fill off | 0.218% | 0.262% | 0.411% | 1.318% | 42.252% | 49,520 B | 0 | 0/10,000 |
| 3 | Auto Fill every 4 bars | 0.175% | 0.271% | 0.371% | 0.736% | 15.695% | 49,520 B | 0 | 0/10,000 |

The p95 difference (Auto Fill on minus off) was +0.008, +0.002, and +0.009
percentage points; active p95 ranged from 0.250–0.347% of the callback
deadline. All 60,000 measured callbacks met the deadline with zero processing
allocations. Maxima varied between runs due to host scheduling; these
processor-only measurements are not a real-time guarantee and do not predict
full-chain or Android/Linux/Windows-device performance. The UI default remains
disabled; effect CPU when bypassed/disabled is not represented by the
active-pattern profile.

## Line 6 Helix Stadium Dynamics Sidechain project mode (2026-11-27; external route 2026-12-12)

The live [Stadium Effects manual](https://manuals.line6.com/en/helix-stadium/live/effect-blocks) selector lists v1.4 Rev D / v1.3 Rev B / v1.2. It describes Sidechain for all Dynamics models except Feedbacker, defaulting Off/block input, with examples of Instrument, Mic, Return, USB, and S/PDIF source levels. The complete source list and selector ranges are not published. [Hardware v1.4 release notes](https://kb.line6.com/helix-stadium-1-4-release-notes) list v1.4.2 dated 2026-10-27 but do not mention Sidechain; installed hardware firmware is unknown. TabletFX offers the project-authored Studio Compressor's Block Input (default), Pre-effect Dry Chain, or External synchronized stereo input. The new route uses one stereo stream: Left is mono program audio, Right is the mono detector, and Left is duplicated to stereo output. It does not select separate Stadium buses, synchronize independent devices, or add a sidechain filter. Native and browser paths add no fixed frames or process-time allocations. Native compressor state is 64 B; browser compressor state is 60 B.

The browser/WASM chain preallocates 8,192 detector samples (32,768 B per chain, included in `memory_bytes()`). The current external-route Play test reports 89,498,416 B for the entire chain, not incremental sidechain storage. The Windows WASAPI host has a fixed 128-frame detector array (512 B per processor) and requires stereo capture. Windows native UI/runtime and physical device routing have not been tested.

The original 2026-11-27 two-mode benchmark and browser observation are retained here as historical results. HeadlessChrome 151 played the local prerecorded Guitar-TECHS stereo DI through Dynamics picker ID 6. The earlier browser test measured relative output-difference RMS 0.777148 when switching Block Input to Pre-effect Dry Chain; the current repeated-Play test duplicates mono program audio and measures 0.289279 for that comparison. The focused test at that time reported 81,727,276 B for the entire 128-effect worktree chain; neither figure describes the new external route. On an AMD Ryzen 9 5950X Release build at 48 kHz stereo/128-frame callbacks (2.6667 ms), after 3,000 warm-up callbacks and 20,000 measured callbacks:

| Detector mode | p50 | p95 | p99 | p99.9 | Max | Fixed state | Allocations | Deadline misses |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Block Input (default) | 0.0930% | 0.0934% | 0.1226% | 0.3034% | 1.3388% | 64 B native / 60 B WASM | 0 | 0/20,000 |
| Pre-effect Dry Chain | 0.0911% | 0.0919% | 0.1249% | 0.2948% | 14.5808% | 64 B native / 60 B WASM | 0 | 0/20,000 |

These 2026-11-27 percentages are processor-call time divided by the callback deadline; maximum values are scheduling-sensitive, with the Pre-effect Dry Chain maximum an outlier. This is not a tablet or whole-chain guarantee.

The 2026-12-12 benchmark adds the external synchronized mono-detector path (Left program / Right detector). It uses the same preallocated 128-frame benchmark scratch as the native host. Browser/WASM Play uses a synchronized local stereo prerecorded guitar file, verifies finite and stereo-identical output, and compares the route against the default Block Input:

| Detector mode | p50 | p95 | p99 | p99.9 | Max | Compressor state | Allocations | Deadline misses |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Block Input (default) | 0.0971% | 0.1114% | 0.1335% | 0.3409% | 0.9780% | 64 B native / 60 B WASM | 0 | 0/20,000 |
| Pre-effect Dry Chain | 0.0986% | 0.1343% | 0.1583% | 0.4103% | 0.5224% | 64 B native / 60 B WASM | 0 | 0/20,000 |
| External synchronized mono detector | 0.0983% | 0.1313% | 0.1601% | 0.3807% | 1.5345% | 64 B native / 60 B WASM | 0 | 0/20,000 |

The external route's p95 was +0.0199 percentage points versus Block Input in this run; that small difference is subject to scheduling variation and is not a stable cross-device cost estimate. The latest browser Play run differs from Block Input by relative RMS 1.0179174602, with identical left and right output channels. The full browser chain reports 89,498,416 B, including the 32,768 B external-detector scratch; the feature does not add fixed latency. The focused native/Windows/browser checks and the MinGW Windows core, host, and offline-renderer build pass. These processor timings are not Android, tablet, Windows-device, or whole-chain guarantees. Hardware bus behavior, Windows live playback/UI, human listening, and target-device timing remain manual.

## Pedal Compressor synchronized External Right route (2026-12-12)

The existing project-authored Pedal Compressor at Dynamics ID 5 can use its
ordinary linked peak detector from **Block Input** (the unchanged default), or
replace only the detector source with **External Right**. The synchronized
stereo convention is Left mono program / Right mono detector; output uses the
processed program on both channels. It adds no lookahead, effect-owned detector
state, or fixed sample latency. Program and detector frames are checked before
the processor changes audio or envelope state. Invalid layouts are rejected
without advancing state; non-finite and extreme values are sanitized.

On an AMD Ryzen 9 5950X Release build, 48 kHz stereo, 128-frame callbacks
(2.666667 ms deadline), each profile used 3,000 warm-up and 20,000 measured
callbacks. The timed External Right route includes preallocated stereo
Left/Right splitting; the Block Input profile includes its program-buffer copy.
Values are processor-plus-routing time as a percentage of one callback budget:

| Paired run | Mode | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | Block Input | 0.095625% | 0.138750% | 0.147000% | 0.435413% | 0.681000% | 0/20,000 |
| 1 | External Right | 0.105750% | 0.261038% | 0.303375% | 0.564413% | 2.660700% | 0/20,000 |
| 2 | Block Input | 0.099375% | 0.141375% | 0.153000% | 0.466913% | 1.597538% | 0/20,000 |
| 2 | External Right | 0.186375% | 0.273413% | 0.312413% | 0.601538% | 9.289388% | 0/20,000 |

The p95 route cost was 0.2610–0.2734% of the callback deadline (about
6.96–7.29 µs); paired Block Input p95 was 0.1388–0.1414% (about
3.70–3.77 µs). Both stayed below one callback deadline. Maximum values vary
with shared-host scheduling and are not device timing. The p95 difference is
not a manufacturer DSP percentage or a hardware guarantee. The effect remains
72 B native / 68 B active WASM. The native test verifies zero process
allocations. HeadlessChrome 151 Play/capture on the local Guitar-TECHS stereo DI
measured active External Right Left-channel RMS 0.0018877865 versus 0.0058059869
for a silent Right detector, with zero max left/right error for the External
route. Across both external captures, the whole active chain measured
89,516,604 B, a 0 B route-specific delta; this includes the existing 32,768 B
detector scratch and is not incremental effect memory. The route adds no DSP
audio buffer or fixed latency. The portable Windows processor callback test
uses the existing 512 B detector scratch and a 6,928 B processor object. Across
three Linux-hosted portable test runs at 48 kHz stereo/128 frames, Block Input
p95 was 4.500–6.700 µs (0.16875–0.25125% of the 2.667 ms budget) and External
Right p95 was 3.900–8.430 µs (0.14625–0.31613%). No route had a deadline miss
in 16,000 callbacks; callback allocations were zero. The high-load run showed
large tail variance and reversed which profile was faster, so these samples do
not establish a stable marginal route cost. They do not measure a physical
Windows endpoint. Physical Windows playback, human listening, and sustained
Android/Linux/Windows-device timing remain manual.

## Optical Compressor synchronized External Right route (2026-12-12)

The existing project-authored optical-style compressor at Dynamics ID 23 keeps
its linked RMS detector when **Block Input** is selected (the default). Optional
**External Right** replaces only the detector source; program audio remains on
Left and is duplicated to stereo output. The route validates complete frames
and layout before touching samples or compressor state, sanitizes non-finite
and extreme detector samples, and never feeds the detector channel into the
program output.

On an AMD Ryzen 9 5950X Release build at 48 kHz stereo with 128-frame callbacks
(2.666667 ms deadline), each profile used 3,000 warm-up and 20,000 measured
callbacks. Values are processor-plus-routing time as a percentage of one
callback budget:

| Detector source | p50 | p95 | p99 | p99.9 | Max | Deadline misses / calls |
|---|---:|---:|---:|---:|---:|---:|
| Block Input (default) | 0.149625% | 0.150375% | 0.150750% | 0.347625% | 1.071787% | 0/20,000 |
| Synchronized External Right | 0.156000% | 0.156375% | 0.202913% | 0.367125% | 0.721875% | 0/20,000 |

The External Right p95 was 4.170 µs (0.156375% of the 2.667 ms callback
budget); Block Input p95 was 4.010 µs (0.150375%). This paired result includes
normal host scheduling variation and is not a stable marginal CPU estimate or
manufacturer DSP percentage. The native compressor state is 232 B; the focused
WASM effect reports 224 B. Neither the route nor detector choice adds effect
state, a DSP audio buffer, process-time allocations, or fixed frames.

HeadlessChrome 151 played 48,000 frames of the local prerecorded Guitar-TECHS
stereo DI through the Dynamics picker and normal Play/capture path. The test
verified the ID 23 category, Block Input default, External Right availability
for synchronized stereo and disable/fallback for mono, exact duplicated stereo
output, and unchanged effect/chain memory. The active Right detector produced
0.0034890595 Left RMS; a silent Right key produced 0.0057990099. The full active
WASM chain reported 89,516,604 B in both modes, including its existing 32,768 B
shared detector scratch; this is not incremental feature memory. The test made
two fixture buffers outside the realtime path; the DSP route adds none.

The focused portable Windows processor/parser test passed on Linux with
16,000 callbacks per route at the same sample rate and block size. The effect
state was 232 B, the processor object 6,928 B, and its existing 512 B detector
scratch was reused. Block Input / External Right p95 was 4.620 / 6.410 µs,
0.17325 / 0.24038% of the callback budget; both had 0/16,000 misses and callback
allocations were zero. `make -s windows-cross-build` compiled the MinGW Windows
core, WASAPI processor, host, and offline renderer. These checks do not measure
a physical Windows endpoint. Human listening and sustained Android/Linux/
Windows-device timing remain manual; no Line 6 optical model, routing, settings,
DSP, or sound parity is claimed.

## FET Compressor synchronized External Right route (2026-12-12)

The existing generic, project-authored FET-style Compressor at Dynamics ID 24
uses a linked fast peak detector. **External Right** replaces only that
detector; **Block Input** remains the default. Left is mono program audio and
Right is the synchronized mono detector; processed Left program is duplicated
to stereo output, so key samples never leak into the result. Complete-frame
and layout checks happen before audio or compressor state changes, and
non-finite/extreme detector samples are sanitized. The route adds no effect
state, DSP buffer, processing allocation, or fixed latency. This is not a Line 6
model or hardware bus implementation: the current Stadium Effects manual only
documents Sidechain as a shared Dynamics concept and does not specify this
project convention or this compressor's settings.

On an AMD Ryzen 9 5950X Release build at 48 kHz stereo with 128-frame callbacks
(2.666667 ms deadline), each profile used 3,000 warm-up and 20,000 measured
callbacks. These are isolated processor-plus-routing times as a share of one
callback budget, not vendor DSP percentages:

| Detector source | p50 | p95 | p99 | p99.9 | Max | Deadline misses / calls |
|---|---:|---:|---:|---:|---:|---:|
| Block Input (default) | 0.147000% | 0.214500% | 0.372000% | 0.739913% | 0.982163% | 0/20,000 |
| Synchronized External Right | 0.158663% | 0.234750% | 0.396000% | 0.755288% | 2.223075% | 0/20,000 |

External Right p95 is 6.260 µs versus 5.720 µs for Block Input in this run.
The percentile difference is not a stable incremental CPU estimate; timing
includes normal shared-host scheduling variance. Native state is 72 B and the
focused WASM effect reports 68 B. The browser's existing shared 32,768 B
detector scratch and Windows' existing 512 B scratch are reused; the focused
browser chain reports 89,516,604 B in either mode and the portable WASAPI
processor is 6,928 B. None of those whole-chain/host values is incremental
effect memory.

HeadlessChrome 151 played 48,000 frames of the local prerecorded Guitar-TECHS
stereo DI through the Dynamics picker and normal Play/capture path. The test
checks ID/category, Block Input default, External Right key response, mono
disable/fallback, identical L/R program output, and unchanged chain memory.
The active/silent Right key produced Left RMS 0.0009960311 / 0.0058059869.
The route adds zero WASM buffers or frames; two fixture buffers are made
outside the realtime audio callback. The focused Linux-hosted WASAPI processor
test passed with zero callback allocations. In the same 48 kHz/128-frame
configuration, Block Input p50/p95/p99/p99.9/max was 3.340/4.510/5.170/10.930/
28.321 µs; External Right was 3.590/5.580/5.770/11.480/24.711 µs. Both had
zero deadline misses in 16,000 callbacks and zero process allocations. The
portable test's p95 was 0.16912% / 0.20925% of the 2.667 ms deadline. This is
a Linux-hosted processor test, not a physical Windows endpoint measurement.
Human listening, physical Windows playback, and sustained
Android/Linux/Windows-device timing remain manual.

## Fender Tone Master Pro Harmonic Tremolo mode switch (2026-11-27)

The Model Guide v1.1.100 / Rev. A, printed p. 33, names 1960 6G4 and 1963 6G4A but does not describe their circuit differences or publish numeric bounds/defaults. TabletFX preserves the existing 6G4 output and applies a smoothed, project-authored 1.25× effective-crossover shift for 6G4A (700→875 Hz); it does not claim to reproduce either historic circuit. The existing one-pole split and LFO remain in place. Native state is 136 B, browser/WASM effect state is 112 B, and the mode adds no fixed audio-path latency or process allocation.

Release benchmark: AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame callbacks (2.6667 ms deadline), 3,000 warm-up callbacks and 20,000 measured callbacks. Values are processor time as a percentage of one callback deadline:

| Profile | p50 | p95 | p99 | p99.9 | Max | Native state | Fixed added latency | Process allocations | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1960 6G4 (default) | 0.084% | 0.087% | 0.098% | 0.363% | 1.720% | 136 B | 0 frames | 0 | 0/20,000 |
| 1963 6G4A (project profile) | 0.084% | 0.085% | 0.094% | 0.318% | 1.157% | 136 B | 0 frames | 0 | 0/20,000 |

The focused browser test uses local prerecorded Guitar-TECHS DI and observes output-difference RMS 0.00164583899 between profiles. Browser timer granularity is insufficient for isolated CPU reporting, so the native benchmark provides the percentage figures. These desktop processor timings are not whole-chain or tablet guarantees. The focused native tests, browser/WASM playback, and MinGW Windows core/offline-renderer build pass. Human listening, physical Tone Master Pro comparison, and target-device timing remain manual.

## HeadRush Prime Orange Phaser Stereo project control (2026-11-27)

Prime v5.0.0 User Guide §4.4.2, printed p. 23/PDF p. 24, shows an Orange Phaser Stereo toggle but does not define its signal behavior, numeric settings, default, or persistence. The v5.2.0 firmware notes (October 2026) do not mention an Orange Phaser change; installed firmware is unknown. TabletFX adds a project-authored toggle to the existing Phaser: on preserves the processor's previous opposite L/R LFO phases, off links them. It adds no audio delay, buffer, or `process()` allocation. Native state is 296 B; browser/WASM reports 280 B.

The Release benchmark used AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame callbacks (2.6667 ms deadline), 3,000 warm-up callbacks, and 20,000 measured callbacks. Values are full Phaser processor time as a percentage of one callback deadline:

| Profile | p50 | p95 | p99 | p99.9 | Max | Native state | Fixed added latency | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Stereo on (default) | 0.099% | 0.141% | 0.147% | 0.578% | 1.618% | 296 B | 0 frames | 0/20,000 |
| Stereo off | 0.099% | 0.099% | 0.145% | 0.299% | 1.143% | 296 B | 0 frames | 0/20,000 |

The benchmark profiles include the full Phaser and do not isolate marginal toggle cost; short-run percentile variance is visible in the tail. The local prerecorded Guitar-TECHS DI browser smoke observes output-difference RMS 0.05312 between Stereo on/off. These desktop measurements are not a target-device or full-chain performance guarantee. Native, browser/WASM, and Windows build checks pass; listening and hardware comparison remain manual, and no HeadRush DSP or sound parity is claimed.

## Line 6 Helix Stadium Pitch Ring Mod project effect (2026-11-27)

The Stadium model catalogue lists Pitch Ring Mod as a Stereo Line 6 Original in Modulation, first appearing in v1.0. The live manual selector is v1.4 Rev D / v1.3 Rev B / v1.2, but no model-specific parameter table was available. The project-authored kernel uses a bounded monophonic autocorrelation tracker on the mono average of the channels. Its carrier is shared across stereo output; chords and noisy/polyphonic input can mislead the tracker. Project defaults are Carrier Ratio 1.0, Fallback Pitch 110 Hz, Tracking Confidence 0.55, Mix 0.5, and Level 0 dB. Project bounds are recorded in `IMPLEMENTATION_CHECKLIST.md`.

The audio path has no fixed delay, but pitch acquisition is not instantaneous: measured initial tracking warm-up is 42.7 ms, a 220→440 Hz note transition settles within 5 Hz in 48 ms, and silence releases to fallback in 26.7 ms. This is tracking response, not buffered audio latency.

The Release benchmark used AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame callbacks (2.6667 ms deadline), and 20,000 measured callbacks. Values are processor time as a percentage of one callback deadline:

| Profile | p50 | p95 | p99 | p99.9 | Max | Native state | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Project defaults | 1.0065% | 1.0812% | 1.2739% | 2.1676% | 4.3437% | 2,176 B | 0/20,000 |

The tracker uses approximately 7,180 B of temporary stack scratch during pitch estimation; this transient memory is not included in the object-state number. The browser reports 2,148 B effect state. Native processing allocates nothing. The local-Guitar-TECHS-DI browser/WASM smoke verifies finite output and distinct parameter profiles; the browser timer's millisecond fallback is too coarse to report isolated DSP percentage. These results are host measurements, not a target-device guarantee. Human listening, physical comparison, installed firmware, and tablet timing remain manual; no Line 6 DSP/settings/sound parity is claimed.

## Fender Tone Master Pro Modulated Large Hall project effect (2026-11-27)

The Fender Model Guide v1.1.100 / Rev. A, printed p. 55, lists Level, Decay, Dwell, Diffuse, Rate, Depth, High Cut, Low Cut, and Spillover. High/Low Cut are shelf gains. It gives no numeric defaults/ranges, shelf pivots, DSP, or latency. TabletFX uses project-chosen controls and a four-line modulated FDN; the immediate dry path has zero added fixed latency. Native tests verify `process()` has no allocations. Native state accounting is `sizeof(object)` plus vector capacity and excludes allocator metadata; WASM effect state uses the chain's `memory_bytes()` report.

Release benchmark: AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame callbacks (2.6667 ms deadline), 3,000 warm-up callbacks and 20,000 measured callbacks. Cost is isolated processor time as a percentage of one callback deadline:

| Profile | p50 | p95 | p99 | p99.9 | Max | Native state | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Project default | 0.618% | 0.773% | 0.937% | 1.188% | 1.847% | 118,184 B | 0/20,000 |
| Maximum project decay/modulation | 0.618% | 0.656% | 0.895% | 1.179% | 1.806% | 118,184 B | 0/20,000 |

The browser reports 117,976 B of effect state at 48 kHz stereo. Its HeadlessChrome timing source was millisecond-granularity fallback, so its per-callback CPU readings are too coarse for an isolated effect percentage; the native benchmark above is the reported DSP budget. The browser smoke verifies two project profiles produce finite, different output from local prerecorded stereo Guitar-TECHS DI. These are desktop measurements and are not a tablet or full-chain performance guarantee. Human listening, physical Tone Master Pro comparison, and target-device timing remain manual.

## Fender Tone Master Pro 3D Chorus project modes (2026-11-26)

The exact-model Model Guide v1.1.100 / Rev. A, printed p. 42, documents four modes described from subtle to extreme; it does not specify their names, curves, numeric controls, stereo behavior, DSP, or latency. TabletFX implements four project-authored choices on one existing Chorus processor, defaulting to Mode 1. The implementation adds no separate fixed-delay stage or process-time allocation. At 48 kHz stereo the native state is 34,864 B and the focused browser/WASM effect state is 34,820 B.

The Release benchmark used AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame callbacks (2.6667 ms deadline), 3,000 warm-up callbacks, and 20,000 measured callbacks. Values are elapsed processor time as a percentage of one callback deadline:

| Project mode | p50 | p95 | p99 | p99.9 | Max | Native state | Fixed added latency | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mode 1 (subtle default) | 0.0859% | 0.1354% | 0.1436% | 0.3536% | 6.5184% | 34,864 B | 0 frames | 0/20,000 |
| Mode 2 | 0.0859% | 0.1354% | 0.1470% | 0.4271% | 4.4090% | 34,864 B | 0 frames | 0/20,000 |
| Mode 3 | 0.0859% | 0.1073% | 0.1706% | 0.3649% | 4.1919% | 34,864 B | 0 frames | 0/20,000 |
| Mode 4 (most pronounced) | 0.0859% | 0.1073% | 0.1500% | 0.3326% | 0.7031% | 34,864 B | 0 frames | 0/20,000 |

Mode 1's maximum is an outlier relative to its p99.9; the measured maximum across all four modes remained below 6.52% of the callback deadline, with no deadline misses. These are isolated desktop processor timings, not whole-chain cost or an Android/tablet guarantee. `make test`, `make web-test`, `make windows-cross-build`, and `make bench` pass; the browser test checks all four categorized local Guitar-TECHS DI Play outputs. Manual listening and physical-device comparison remain open. No Fender DSP, settings, or sound parity is claimed.

## Line 6 Helix Stadium global TAP modulation reset (updated 2026-12-15)

The live Helix Stadium Effects manual (selector v1.4 Rev D / v1.3 Rev B / v1.2) says one TAP press resets LFO-based modulation, with tremolos and rotary speakers as examples. It does not specify exact phase semantics or explicitly name Chorus as a TAP target. TabletFX routes the global UI action to existing Tremolo, Rotary Speaker, Phaser, and Chorus processors. Chorus resets its project-authored local LFO phase to 0° while preserving delay/filter history and control ramps. The Chorus DSP change adds no effect-state bytes, audio buffer, fixed latency, or per-sample work. The browser worklet performs virtual phase-reset dispatches on a TAP press. The Windows single-effect WASAPI host now offers M for phase-only resets on Chorus, Flanger, Manual Through-Zero Flanger, Step Tremolo, Stereo Harmonic Tremolo, Tone Master Tube Bias Tremolo, Barber Pole Phaser, and XR1 Wow Flutter, separately from T tap-tempo. These routes poll one lock-free request flag per callback; there is no new effect state, audio buffer, callback allocation, or per-sample reset work. Flanger delay history is retained and Step Tremolo's existing gain ramp smooths step changes. Rotary remains unsupported by the Windows host because the project has no live Rotary route. The callback timing increment for polling the flag is not separately benchmarked.

For context, the complete default Chorus processor (`chorus_free_0_8_hz`) was measured on an AMD Ryzen 9 5950X in Release at 48 kHz stereo with 128-frame callbacks (2.667 ms deadline), 3,000 warm-up callbacks, and 20,000 measured callbacks. Its p50/p95/p99/p99.9/max costs are 0.084/0.089/0.132/0.324/1.493% of one callback deadline. Native fixed state is 34,864 B; algorithmic latency is 0 frames. This measures the whole default effect, not the marginal cost of a TAP event or the project phase-reset hook. No per-sample processing was added by the hook.

The earlier full suite passed at the original checkpoint, including the Phaser phase/state-preservation coverage. `make test-stadium-tap-chorus` passes the focused native Chorus test, `make web-test-stadium-tap-chorus` passes local prerecorded Guitar-TECHS DI playback with WASM acknowledgement of visible TAP and changed post-TAP output, and `make test-windows-stadium-tap-chorus` confirms the queued host request changes the next callback without allocating. Active WASM Chorus state is 34,836 B; the new phase hook adds no processor state or fixed latency. `make windows-cross-build` compiles the shared DSP and Windows host route; physical endpoint playback remains untested. These desktop/whole-effect measurements do not establish the TAP event cost or target-device performance. Human listening/device checks and broader TAP coverage for other project LFO processors remain open. [Helix Stadium Effects manual](https://manuals.line6.com/en/helix-stadium/live/effect-blocks) · [v1.4.2 release notes](https://kb.line6.com/helix-stadium-1-4-release-notes)

The Windows M phase-reset command now also covers the existing WASAPI Flanger, Manual Through-Zero Flanger, Step Tremolo, Stereo Harmonic Tremolo, Tone Master Tube Bias Tremolo, Barber Pole Phaser, and XR1 Wow Flutter routes. Supported routes perform one lock-free atomic request-flag load per callback and an exchange only when a reset is pending; the flag reuses the existing Chorus flag's storage, so processor object size does not grow. The reset is event-only: no new per-sample DSP, buffer, allocation, or fixed latency. The Flanger phase hook retains its existing delay ring; Step Tremolo retains gain state and applies its existing ramp after phase reset. The new focused callback test checks zero allocations and non-silent output. No dedicated timing benchmark isolates the atomic flag load, so its incremental callback-budget percentage remains unmeasured; these changes add no effect algorithm whose DSP share requires a new effect benchmark. Rotary remains unsupported by the Windows host.

## Fender Tone Master Pro Chorus Low Cut, High Cut, and Stereo Width (2026-11-26)

The Tone Master Pro Model Guide v1.1.100 / Rev. A, printed p. 41, lists Low Cut and High Cut for Chorus Mono and Stereo, with Width only for Stereo. It publishes no units, ranges, defaults, topology, DSP cost, or latency. Fender firmware history was checked through v1.8.87 (2026-11-23); its notes identify no specific change for these controls. Installed firmware is unknown. TabletFX's 0–1,200 Hz Low Cut, 0–20,000 Hz High Cut, and 0–200% Width controls (defaults: both cuts off, Width 100%) and processing are project-authored.

At 48 kHz stereo and 128-frame callbacks, a Ryzen 9 5950X Release run used 3,000 warm-up and 20,000 measured callbacks against a 2.667 ms deadline. Percentages below are complete Chorus callback cost, not marginal control cost:

| Profile | p50 / p95 / p99 / p99.9 / max callback budget (%) | Native state |
|---|---:|---:|
| Defaults (cuts off, Width 100%) | 0.082 / 0.083 / 0.085 / 0.279 / 0.900 | 34,848 B |
| Low Cut 200 Hz | 0.107 / 0.109 / 0.166 / 0.323 / 1.086 | 34,848 B |
| High Cut 6,000 Hz | 0.108 / 0.108 / 0.165 / 0.347 / 0.551 | 34,848 B |
| Width 200% | 0.086 / 0.087 / 0.138 / 0.368 / 1.135 | 34,848 B |
| Both cuts plus Width 200% | 0.145 / 0.147 / 0.210 / 0.449 / 2.193 | 34,848 B |

The benchmark adds no algorithmic delay and the tests confirm no processing allocations. Browser/WASM reports 34,812 B for Chorus effect state. Native tests, CLI compatibility checks, local Guitar-TECHS DI browser/WASM Play, full browser/native comparison, Windows MinGW cross-build, full test suite, and `make diff-check` pass. These are isolated desktop processor timings, not Android or full-chain load. Human listening, physical Fender comparison, and target-device performance remain manual; no Fender settings, DSP, or sound parity is claimed.

## Fender Tone Master Pro Electric Flanger Filter mode (2026-11-26)

The Tone Master Pro Model Guide v1.1.100 / Rev. A, printed p. 39, describes Electric Flanger Filter mode as retaining harmonic flanging without frequency modulation; Rate changes its tonality and Color adjusts intensity. It publishes no numeric ranges/defaults, DSP topology, or latency. Firmware history is checked through v1.8.87 (2026-11-23); installed firmware is unknown.

TabletFX adds a project-authored static short-comb Filter mode to the existing Flanger at Modulation ID 17. Flanger remains the default. In Filter mode, the project Rate position (0.05–8, default 0.25) maps linearly to a fixed 0.5–10 ms comb delay; project Color (0–0.9, default 0.35) sets positive feedback. Mix remains active; tempo division, movement depth, feedback polarity, and stereo phase are disabled. The existing delay ring is reused, so there is no new audio buffer, fixed latency, or process-time allocation. Native state is 4,840 B; focused browser/WASM state is 4,804 B.

The Release benchmark used AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame callbacks (2.667 ms deadline), 3,000 warm-up blocks, and 20,000 measured blocks. The Filter profile was p50/p95/p99/p99.9/max 0.0308/0.0311/0.0495/0.0570/0.2291% of the callback budget. This is an isolated desktop processor measurement, not Android or live-chain performance, and it should not be interpreted as a measured CPU reduction relative to Flanger mode. Native and CLI tests, browser/WASM Play on local prerecorded guitar DI, Windows MinGW cross-build, and `make diff-check` pass. Physical Fender comparison and human listening remain manual; no Fender DSP/settings/sound parity is claimed.

## Fractal FM9-family Synth block output Level (2026-11-26)

The November 2026 Fractal Audio Blocks Guide, printed pp. 4 and 102, documents the Synth block's shared Level and describes block Level as overall output. It does not publish a numeric Level range/default. FM9 v12.0 downloads list FM9 Original and Turbo, not Mark II Turbo by name; installed firmware is unknown.

TabletFX adds a project-authored −24…+12 dB Level, default 0 dB, with a 10 ms linear gain ramp. The scalar is applied to complete dry-plus-synth output. `pow()` runs during configuration, not in the audio callback. Processing adds one gain multiply per sample and no allocation, buffer, or fixed algorithmic latency. Native object state is 1,031,360 B, 16 B larger than before. This is total Synth state, including the tracker and its fixed analysis buffers.

The Release benchmark used AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame callbacks (2.667 ms deadline), 2,000 warm-up blocks, and 5,000 measured blocks. Elapsed processor time is shown as a percentage of one callback deadline:

| Profile | p50 / p95 / p99 / p99.9 / max callback budget (%) | Native state |
|---|---:|---:|
| Three-voice tracked Synth, Level 0 dB | 11.4427 / 12.0082 / 12.3555 / 18.2566 / 19.9783 | 1,031,360 B |
| Three-voice tracked Synth, Level −12 dB | 9.0295 / 12.0416 / 12.4717 / 15.0525 / 21.1311 | 1,031,360 B |

The percentile spread and run-to-run variation do not isolate the extra gain multiply; these rows report full Synth usage, not marginal Level cost. No additional note-detection or synthesis work is introduced by the control. Native gain/ramp/bounds/allocation tests, HeadlessChrome local prerecorded Guitar-TECHS DI Play, browser/native comparison, and the Windows MinGW core/offline build pass. Manual listening, target-device timing/memory, and Fractal settings/DSP/sound parity remain open.

## Previous checkpoint — Line 6 Helix Stadium Delay Trails on bypass (2026-11-26)

The live Helix Stadium Effects manual's common-parameter table says Trails Off mutes delay repeats/reverb decay after bypass, while Trails On allows the tail to fade after bypass or a snapshot change. No default is stated. Manual labels are inconsistent: the selector/header says v1.4 Rev D, the cover says Firmware 1.4, and the footer says Rev E / v1.4.1. Separate hardware v1.4.2 notes are dated 2026-10-27. Installed firmware is unknown, and Simple Delay applicability remains unresolved.

TabletFX adds a default-off, project-authored Trails toggle to the existing Delay row at picker ID 21. Enabled bypass preserves the incoming dry signal and drains wet repeats through the existing Delay state without new excitation. It adds no slot, delay ring, or fixed algorithmic latency. The 48 kHz stereo, 2 s Delay state is 768,824 B whether the toggle is on or off; `process()` and the bypass drain path allocate no memory. Snapshot/preset changes are not implemented.

The isolated Release benchmark used an AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame blocks (2.667 ms deadline), 160 blocks of excitation, and 5,000 measured bypass callbacks. Values are elapsed processor time divided by the callback deadline:

| Profile | p50 / p95 / p99 / p99.9 / max callback budget (%) | Native state |
|---|---:|---:|
| Trails Off, bypassed | 0.0008 / 0.0011 / 0.0011 / 0.0011 / 0.0030 | 768,824 B |
| Trails On, draining | 0.1350 / 0.2858 / 0.3098 / 0.7028 / 1.1097 | 768,824 B |

The active drain adds 0.3087 percentage points at p99 and 0.6998 points at p99.9 compared with the bypassed/off path. It retains the zero-frame dry path and processes stored repeats until they decay. These processor-call timings are isolated desktop measurements, not live audio, Android/tablet, or hardware DSP estimates. The full native CTest suite, offline CLI regression, local prerecorded Guitar-TECHS browser/WASM Play test, full browser/native comparison, and Windows MinGW compile pass. Manual listening, device timing, physical behavior, and Line 6 DSP/sound parity remain open.

## Fractal FM9-family Chorus Delay Time/Minimum Delay and Delay Range (2026-11-26)

The November 2026 Fractal Audio Blocks Guide, printed pp. 25–26, documents Chorus Delay Time (shown as Minimum Delay on the Expert page) at 0.1–50 ms and Delay Range at 1–40 ms. It does not state defaults. The source is family-level; FM9 downloads list v12.0 for FM9 Original/Turbo, not Mark II Turbo by name. Exact applicability and installed firmware remain unconfirmed.

TabletFX adds project-authored Minimum Delay/Delay Range controls at the existing Modulation Chorus ID 16, with 0.1–50 / 1–40 ms project bounds and 8/14 ms defaults. The previous 15 ms center / 7 ms depth maps to 8/14, preserving the one-voice default sample-for-sample. The fixed ring covers the maximum 90 ms tap and is preallocated; native effect state is 34,752 B at default and both timing endpoints. No fixed algorithmic latency or processing allocation is added. Old C ABI, CLI center/depth flags, and browser parameter-array values continue to map through the compatibility conversion. These are project controls and do not claim Fractal algorithm or sound parity.

The dedicated make bench-fractal-chorus-tempo run used AMD Ryzen 9 5950X Release, 48 kHz stereo, 128-frame callbacks (2.667 ms deadline; 3,000 warm-up and 20,000 measured callbacks). Percentages are callback time divided by the deadline:

| Profile | p50 / p95 / p99 / p99.9 / max callback budget (%) | Native state |
|---|---:|---:|
| Free 0.8 Hz, 1 voice, 8/14 ms | 0.060 / 0.062 / 0.084 / 0.249 / 0.929 | 34,752 B |
| Quarter-note 120 BPM, 1 voice, 8/14 ms | 0.059 / 0.061 / 0.090 / 0.362 / 2.554 | 34,752 B |
| 1 voice, 8/14 ms | 0.060 / 0.061 / 0.092 / 0.320 / 2.551 | 34,752 B |
| 2 voices, 8/14 ms | 0.099 / 0.114 / 0.153 / 0.680 / 5.784 | 34,752 B |
| 4 voices, 8/14 ms | 0.171 / 0.174 / 0.288 / 1.617 / 2.333 | 34,752 B |
| 8 voices, 8/14 ms | 0.305 / 0.308 / 0.502 / 1.817 / 2.815 | 34,752 B |
| 1 voice, minimum endpoint 0.1/1 ms | 0.061 / 0.061 / 0.062 / 0.273 / 2.432 | 34,752 B |
| 1 voice, maximum endpoint 50/40 ms | 0.061 / 0.061 / 0.095 / 0.365 / 3.230 | 34,752 B |

The focused browser/WASM test played local prerecorded Guitar-TECHS DI at both endpoint settings; the full browser/native suite passed. Full make test (117/117 CTest), make web-test, make windows-cross-build, make diff-check, and the dedicated benchmark passed. These are isolated desktop measurements, not target-device guarantees. Human listening, physical-device behavior, installed firmware, and exact FM9 Mark II Turbo applicability remain open.


## Fractal FM9-family Chorus Number Of Voices (2026-11-26)

The November 2026 Fractal Audio Blocks Guide (printed pp. 25–26) places `Number Of Voices` on the Expert page and says it increases delay-line count up to eight. It suggests two voices for vintage chorus and up to eight for a lush ensemble but does not state a numeric minimum or default. Above two voices automatically selects SINE; choosing a non-SINE LFO resets the count to two. The same pages document Delay Time/Minimum Delay 0.1–50 ms and Delay Range 1–40 ms as separate controls. The source is family-level; FM9 downloads list v12.0, released July 7, 2026, for FM9 Original/Turbo only. Exact applicability to Mark II Turbo and installed firmware remain unconfirmed.

TabletFX adds a project-authored 1–8 voice count, default 1, to the existing Modulation Chorus at ID 16. One voice is sample-identical to the old signal path. Additional voices share the existing delay ring with evenly spaced sine-phase offsets and averaged wet output. This is not Fractal DSP or algorithm parity. Native state is 12,472 B at each count; browser/WASM effect state is 12,436 B. No new ring storage, fixed algorithmic latency, or process-time allocation is added.

The benchmark used AMD Ryzen 9 5950X Release, 48 kHz stereo, 128-frame callbacks (2.667 ms budget; 3,000 warm-up and 20,000 measured callbacks). Percentages are callback time divided by budget:

| Voice count | p50 / p95 / p99 / p99.9 / max callback budget (%) | Native state |
|---:|---:|---:|
| 1 | 0.059 / 0.076 / 0.109 / 0.303 / 0.615 | 12,472 B |
| 2 | 0.117 / 0.169 / 0.198 / 1.044 / 105.721 | 12,472 B |
| 4 | 0.174 / 0.177 / 0.178 / 0.422 / 0.745 | 12,472 B |
| 8 | 0.248 / 0.310 / 0.492 / 0.746 / 2.252 | 12,472 B |

The two-voice maximum is a host scheduling spike; its p50–p99.9 profile is not evidence of steady DSP cost above budget. Focused local Guitar-TECHS DI Play captures at 1, 4, and 8 voices produced RMS differences of 0.03633 from one to four and 0.01165 from four to eight. Focused native/offline/browser checks, full `make test` (117/117 CTest), full `make web-test`, `make windows-cross-build`, `make diff-check`, and the Chorus benchmark passed. These isolated desktop timings do not establish target-device performance. Human listening, physical Fractal comparison, installed firmware, and exact Mark II Turbo applicability remain open.

## Fender Tone Master Pro Tremolo Duty Cycle (2026-11-26)

The Model Guide v1.1.100 / Rev. A, printed p. 34, defines Duty Cycle as the percentage of time signal is on, but publishes no numeric bounds/default or interaction with Shape. TabletFX applies a project-authored 5–95% control, default 50%, only to Square Tremolo; at 50% it produces the exact pre-change `phase < 0.5` waveform. The control is separate from LFO Clip. It adds no fixed latency or processor buffer; native state is 128 B, focused browser/WASM effect state is 104 B, and processing allocates nothing.

`make bench-fender-tremolo-duty-cycle` measured AMD Ryzen 9 5950X Release, 48 kHz stereo, 128-frame blocks (2.667 ms callback deadline; 3,000 warm-up and 20,000 measured callbacks). Percentages are p50/p95/p99/p99.9/max of callback duration divided by deadline.

| Profile | CPU time p50/p95/p99/p99.9/max (µs) | Callback budget p50/p95/p99/p99.9/max (%) | State | Fixed latency / allocations |
|---|---:|---:|---:|---:|
| Square, 50% | 0.450 / 0.740 / 0.870 / 1.110 / 12.960 | 0.017 / 0.028 / 0.033 / 0.042 / 0.486 | 128 B | 0 samples / 0 |
| Square, 20% | 0.400 / 0.460 / 0.470 / 0.960 / 9.550 | 0.015 / 0.017 / 0.018 / 0.036 / 0.358 | 128 B | 0 samples / 0 |
| Sine control | 1.620 / 1.660 / 1.720 / 8.780 / 23.391 | 0.061 / 0.062 / 0.065 / 0.329 / 0.877 | 128 B | 0 samples / 0 |

Focused HeadlessChrome 151 Play on local prerecorded stereo Guitar-TECHS DI verified Square mode at 50% and 20%, with RMS output difference 0.03231. These are isolated desktop callback timings, not full-chain or target-device guarantees. Human listening and installed-device behavior remain open.

## HeadRush Prime Eleven Reverb — project-authored wrapper (2026-12-02)

The Prime User Guide v5.0.0 section 4.4.1, printed p. 22, names Eleven Reverb controls Decay, Tone, Pre-Delay, Mix, and Tails. Its displayed values are examples, not published bounds/defaults. The v5.2 guide is listed but could not be inspected; installed firmware is unknown. TabletFX's optional picker ID 143 / display 144 Reverb is a project-authored wrapper around the existing Hall engine, disabled by default; its ranges/defaults are project choices. It does not claim Prime's algorithm, DSP, settings, or sound parity.

make test-prime-eleven-reverb, make web-test-prime-eleven-reverb, and make windows-cross-build pass. Browser Play used the local prerecorded Guitar-TECHS stereo DI at 48 kHz for 48,000 frames. Category/default, active output, parameter changes, exact dry mix, bypass, tails, and deterministic reset checks passed. Active WASM effect state was 193,552 B; the full browser chain was 84,573,440 B in the 2026-12-02 rerun. Added fixed latency was 0 frames. The native benchmark reported 193,804 B state.

Two Release benchmark runs used an AMD Ryzen 9 5950X with 48 kHz stereo, 128-frame callbacks, and a 2.667 ms deadline. For default settings, run 1 p50/p95/p99/p99.9/max was 0.181125/0.28725/0.373125/0.655875/13.653% and run 2 was 0.19125/0.26325/0.345/0.726375/3.18649%. For the maximum profile, run 1 was 0.189/0.289125/0.352912/0.577875/1.31441% and run 2 was 0.189375/0.237/0.408375/0.910538/1.36091%. Each profile had 0/20,000 deadline misses in both runs. The first default run's high maximum did not repeat; these host results do not predict tablet/device load. Human listening, Prime hardware comparison, target-device timing, installed firmware, and v5.2 guide control continuity remain manual/open.

## HeadRush Prime Reverb Tails on bypass (2026-11-26)

The Prime User Guide v5.0.0 documents per-effect reverb/delay tails continuing after bypass (printed p. 11 §4.1.3). TabletFX adds project-authored, default-off `Tails on bypass` to its existing Room, Hall, Plate, and Spring Reverbs. When enabled, the reverb network advances with zero new excitation and adds only stored wet tail over the unchanged dry path. It reuses existing delay state, adds no fixed latency or delay storage, and allocates nothing during processing. The v5.0.0 Eleven Reverb screen lists Decay, Tone, Pre-Delay, Mix, and Tails, but the pictured values are examples rather than ranges/defaults. The v5.2.0 guide could not be read in this pass; installed firmware is unknown. No Eleven algorithm, DSP, or settings parity is claimed.

`make bench` measured active processing and the bypass-tail drain sequence on AMD Ryzen 9 5950X Release, 48 kHz stereo, 128-frame callbacks (2.667 ms deadline). Each drain case follows 96 active excitation blocks with zero-input bypass blocks. Percentages are processor callback time divided by the deadline; values are p50/p95/p99/p99.9/max.

| Reverb | Active CPU (%) | Tail-drain CPU (%) | Owned state (active = drain) | Drain aggregate RMS |
|---|---:|---:|---:|---:|
| Room | 0.1418 / 0.1436 / 0.2213 / 0.4478 / 2.3828 | 0.1414 / 0.1433 / 0.2359 / 0.4223 / 1.2390 | 115,696 B | 0.0084 |
| Hall | 0.1913 / 0.2591 / 0.3236 / 0.8614 / 2.3168 | 0.3083 / 0.3863 / 0.5753 / 0.7613 / 2.1417 | 193,764 B | 0.0090 |
| Plate | 0.4046 / 0.5325 / 0.6769 / 0.8198 / 0.9657 | 0.8659 / 0.9038 / 1.1828 / 1.7749 / 5.3259 | 147,496 B | 0.0004 |
| Spring | 0.7107 / 1.0002 / 1.0613 / 1.4858 / 2.8396 | 0.9698 / 1.4269 / 1.6122 / 1.7817 / 3.0856 | 51,700 B | 0.0031 |

The one-profile maxima are desktop processor-call measurements, not full-chain or target-device bounds. Browser tail-output verification uses a local prerecorded guitar DI, and native tests cover all four reverbs; real-device behavior and human listening remain open.

## Fender Tone Master Pro Stereo Flanger L/R Phase (2026-11-26)

Fender's Model Guide v1.1.100 / Rev. A, printed p. 38, lists L/R Phase on Stereo Flanger and describes its left/right phasing role, but publishes no numeric range/default. TabletFX adds a project-authored 0–360° right-channel LFO offset, default 180° to preserve the existing opposing modulation. It follows the Flanger's 10 ms parameter ramp, adds no delay buffer or fixed latency, and keeps process() allocation-free. Native stereo state is 4,816 B; the focused WebAssembly effect reports 4,784 B at 48 kHz. The browser full chain continues to pass native/WASM comparison.

The isolated Flanger benchmark on AMD Ryzen 9 5950X Release at 48 kHz stereo/128-frame callbacks (2.667 ms deadline; 2,000 warm-up/5,000 measured blocks) reports p50/p95/p99/p99.9/max callback use of 0.0533/0.0536/0.0536/0.2595/0.7339%. These are processor-call timings, not a complete-chain or target-device guarantee. HeadlessChrome 151 Play with local stereo prerecorded Guitar-TECHS DI captured 48,000 frames at 0° and 180°: output difference RMS 0.060924, 47,809 samples changed, no extra stage or buffer. Native, CLI, browser/WASM, and Windows MinGW checks pass. Manual listening and device behavior remain open; these values are project measurements, not Fender performance claims.

## HeadRush Prime Drop Tune project workflow (2026-11-26)

The project-authored Drop Tune selector reuses the existing Pitch picker ID 22 `PolyPitchShifter`: whole-note downward offsets −1…−12, Mix locked to 100%, and no extra processor instance or DSP allocation. It shifts the entire signal uniformly; it does not model string-specific tunings or Prime's Legacy/Refined algorithms. At 48 kHz stereo the existing shifter has 256 samples / 5.333 ms algorithmic latency. Its measured native state is 496,080 B and focused browser effect state is 491,472 B; Drop Tune adds no state beyond that one shifter. The full wet output retains the shifter latency.

On AMD Ryzen 9 5950X Release at 48 kHz stereo/128-frame callbacks (2.667 ms deadline; 2,000 warm-up and 5,000 measured blocks), the dedicated −12-semitone/full-wet profile used 10.1545/13.2390/16.0808/19.6764/34.8081% at p50/p95/p99/p99.9/max. This is isolated processor-call timing, not a complete-chain or target-device estimate. The focused HeadlessChrome 151 Play smoke used a local prerecorded guitar DI (48,000 stereo frames), checked integer −1…−12 bounds and locked wet mix, and compared two captures: measured browser state 491,472 B, zero extra shifter instances, and difference RMS 0.0594638 between −1 and −12 output. `make test`, the focused browser test, and the Windows MinGW core/offline-renderer build pass. These measurements describe TabletFX, not HeadRush performance. Manual guitar listening, target-device timing, and per-preset/scene persistence remain open.

## Fractal FM9-family Formant Control LFO (2026-11-26)

The existing project-authored Formant Filter (Filters & wah, picker ID 43) now has a default-off LFO source for its three-vowel Control morph. The project choices are Sine/Triangle/Square, 0.05–8 Hz with 0.5 Hz default, and a 0–100% Control range with 0/100% endpoints. Control coefficients update every 32 frames and retain the existing 10 ms smoothing. The processor adds no audio buffer or fixed latency; its fixed native state is 680 B (the focused browser reports 664 B), and native tests verify no process allocation.

On AMD Ryzen 9 5950X Release at 48 kHz stereo/128-frame callbacks (2.667 ms deadline; 2,000 warm-up and 5,000 measured blocks), the manual profile uses 0.1125/0.1721/0.1946/0.5880/1.6020% and the active LFO profile uses 0.1613/0.2318/0.2985/0.6079/1.3935% at p50/p95/p99/p99.9/max. The LFO path costs 0.0488 percentage points at p50 and 0.1039 at p99 in this isolated test; both profiles remain below 1% at p99 on this desktop. This is processor-call timing, not an Android or complete-chain guarantee.

The 2026-12-02 bypass-control extension adds project-authored **Thru** (default) and **Mute** behavior when the effect is bypassed. The active browser/WASM effect state is now 668 B, 4 B above the previous build; no audio buffer, fixed latency, or callback allocation is added. Native tests verify sample-exact Thru and exact Mute silence, and focused browser Play on local prerecorded guitar verifies audible Thru and silent Mute. The bypass-only Mute fill's incremental CPU percentage is not separately measured; this is a control on an existing effect, not a new active DSP stage. Formant hardware mode availability is unverified.

Native tests, the focused categorized browser/WASM Play smoke using local prerecorded Guitar-TECHS DI, and the Windows MinGW core/offline build pass. The official November 2026 Blocks Guide permits Formant Control assignment to LFO/expression/modifier; the FM9 Owner’s Manual v3.x (2022-08-17 per downloads page) documents LFO controls but not this project mapping. The project’s LFO values, bounds, defaults, and coefficient-update interval are independent choices. Human listening and device checks remain open; no Fractal settings, DSP, or sound parity is claimed.

## Fractal FM9-family Dual/Quad Diatonic Harmony (2026-11-25)

The November 2026 Blocks Guide (printed pp. 76 and 80) describes Dual Diatonic (2 voices), Quad Diatonic (4), and Quad Diatonic Delay (4) as intelligent monophonic shifters. TabletFX's project-authored Pitch effect at index 115 uses a single-note YIN-like tracker to drive two or four generated voices; the voice count does not mean chord tracking. Its STFT shifter adds 256 frames / 5.333 ms fixed audio latency at 48 kHz. Conservative tracker-plus-shifter control-response bounds are 21.333 ms for 220 Hz and 29.333 ms for low E (82.407 Hz), already above the provisional ≤20 ms target before host, browser, device and output buffering. On the existing prerecorded EGFxSet guitar DI, the tested takes accepted notes after 1,408 / 2,688 / 1,536 samples (34.667 / 61.333 / 37.333 ms); matched note counts and cent errors are tracker test results, not a sound-quality or latency claim. The measured response gate is therefore **not met**.

The processor uses 728,984 B native stereo state without voice delays; two 2-second delay lines raise it to 1,496,992 B, and four raise it to 2,265,000 B. The browser creates the processor only when enabled; its focused no-delay smoke reports 724,036 B after enable. Processing itself has no heap allocation. A full browser/native comparison with local prerecorded Guitar-TECHS DI passed for 79 optional processors (maximum absolute error 1.6867683e−6; RMS error 2.9085876e−7). The browser reports 81,115,396 B processor state plus 10,364 B tuner state within 100,663,296 B fixed WASM memory for that full chain. These full-chain totals are not the incremental memory cost of this effect.

An isolated Release benchmark on an AMD Ryzen 9 5950X at 48 kHz stereo/128-frame callbacks (2.667 ms deadline; 2,000 warm-up and 5,000 measured blocks per profile) measured the following project processor callback load. Inputs are synthetic steady 220 Hz and 82.407 Hz tones; these timings are not Android/device or complete-chain results.

| Profile | Native memory | Response bound | p50 / p95 / p99 / p99.9 / max callback use | Deadline misses |
|---|---:|---:|---:|---:|
| Dual, 220 Hz, no delay | 728,984 B | 21.333 ms | 12.768 / 16.511 / 18.991 / 22.640 / 34.109% | 0/5,000 |
| Dual, low E, no delay | 728,984 B | 29.333 ms | 14.382 / 18.588 / 21.365 / 26.137 / 32.306% | 0/5,000 |
| Quad, 220 Hz, no delay | 728,984 B | 21.333 ms | 22.099 / 28.010 / 31.360 / 39.018 / 63.458% | 0/5,000 |
| Quad, low E, no delay | 728,984 B | 29.333 ms | 24.088 / 30.562 / 34.355 / 41.665 / 63.661% | 0/5,000 |
| Dual, 220 Hz, two 2-second delays | 1,496,992 B | 21.333 ms | 12.465 / 15.746 / 17.827 / 22.602 / 30.293% | 0/5,000 |
| Quad, 220 Hz, four 2-second delays | 2,265,000 B | 21.333 ms | 21.349 / 27.051 / 30.699 / 38.103 / 49.026% | 0/5,000 |
| Dual, low E, two 2-second delays | 1,496,992 B | 29.333 ms | 14.448 / 18.711 / 21.929 / 29.585 / 46.133% | 0/5,000 |
| Quad, low E, four 2-second delays | 2,265,000 B | 29.333 ms | 23.088 / 29.862 / 34.084 / 41.589 / 110.787% | 1/5,000 |

CPU columns are percent of one 2.667 ms callback deadline. The Quad/low-E/four-delay profile had a single deadline overrun; its maximum is not hidden by its percentile values. `make test`, full `make web-test`, and `make windows-cross-build` pass. Human listening, real playing, Android device measurements, and physical FM9 validation remain open. This project implementation makes no Fractal DSP/settings/sound parity claim. The November 2026 guide is FM9-family evidence; firmware v12.0 lists FM9 Original/Turbo but not Mark II Turbo by name, and installed firmware is unknown.

## Line 6 Helix Stadium XL seven-band Parametric EQ-inspired project effect (2026-11-25)

The project-authored Equalizer row at picker ID 114 uses seven independently configured second-order filter sections with fixed per-channel state. Coefficients are prepared when controls change, outside audio processing. It owns **944 B**, adds **zero fixed algorithmic latency**, and allocates nothing during `process()`. The worst-case benchmark enables one low cut and six high cuts at the project's maximum 36 dB/oct slope.

On an AMD Ryzen 9 5950X Release build at 48 kHz stereo/128-frame callbacks (2.667 ms deadline; 2,000 warm-up and 5,000 measured blocks), `make bench` recorded p50/p95/p99/p99.9/max callback use of **0.7924/0.8295/1.0114/1.2855/1.7550%**. This is isolated desktop processor-call timing, not whole-chain or target-device performance. Native DSP and the local prerecorded guitar-DI browser/WASM path pass automated checks, including the Windows MinGW cross-build. Human listening and device behavior remain unverified; these project measurements do not establish Line 6 DSP/settings parity.

## Fractal FM9-family Volume/Pan utility (2026-11-25)

The existing project-authored Utility stage is picker ID 93. It performs volume, taper, balance, stereo input selection, independent L/R pan, Output Level, and pass/mute bypass; Auto-Swell remains a separate effect. All ranges, defaults, curve approximations, and routing are project choices. The utility owns **80 B**, adds **zero fixed latency**, and makes no process-time allocation. The focused local guitar-DI Play test verifies audible Utility-row output.

On an AMD Ryzen 9 5950X Release build at 48 kHz stereo/128-frame blocks (2.667 ms callback deadline; 2,000 warm-up and 5,000 measured blocks), `make bench` reports p50/p95/p99/p99.9/max at **0.0180/0.0180/0.0382/0.3428/1.2195%** of the deadline. This is isolated processor-call timing, not whole-chain or target-device performance. Human listening and physical Fractal behavior remain open; the November 2026 FM9-family guide does not publish numeric bounds/defaults or curve laws, and v12.0 does not name Mark II Turbo explicitly.

## Fractal FM9-family Resonator Mix-page controls (2026-12-10)

The November 2026 Fractal Blocks Guide lists Mix-page Mix, Level, Balance, Bypass/Bypass Mode, Input Gain, and Global Mix for the Resonator (printed p. 92). Common Mix/Level definitions (printed p. 4) describe Level as overall block output, Balance as reducing the opposite side on both wet and dry, and Global Mix as opt-in to a shared ±50% Effects Mix offset. The guide does not specify Resonator-specific numeric Level/Balance ranges, a Balance law, or the Global Mix equation. FM9 downloads list v12.0 for Original/Turbo, not Mark II Turbo by name; installed firmware remains unknown.

The existing Four-band Resonator (ID 49) now includes project-authored Output Level, stereo Balance, and an opt-in Global Mix offset. Defaults are neutral: 0 dB, centered Balance, Global Mix Off/0 pp. Project bounds are −24…+12 dB, −100…+100% Balance, and −50…+50 percentage points. Project Balance linearly attenuates only the opposite stereo side and is ignored for mono. When enabled, Global Mix applies `clamp(base Mix + offset, 0, 1)`; this is an in-chain per-effect value, not shared preset/global Effects Mix assignment or Fractal's unpublished formula. There is no new chain stage or audio buffer; cached scalars add 40 B total state (31,184 B at 48 kHz stereo, versus the prior 31,144 B), no fixed latency, and no callback allocation. Native allocation tests exercise non-neutral values.
The Windows live host now accepts `--four-band-resonator-enabled on|off` and `--four-band-resonator-bypass-mode thru|mute` for the existing stage. Default remains enabled/THRU; `off` routes through the project-selected THRU or MUTE behavior. The portable host callback test verifies exact passthrough/silence and no callback allocations. A local Linux Release sample (48 kHz stereo, 128 frames, 2.667 ms deadline; 128 warm-up and 2,000 timed callbacks per mode) measured active/THRU/MUTE p95 at 0.5329/0.0184/0.0188% of the budget. The effect owns 31,184 B; the WASAPI processor object is 5,048 B; no additional audio buffer or fixed latency was introduced. MinGW compiles the Windows CLI; actual Windows endpoint execution remains manual.

HeadlessChrome 151 browser/WASM Play on the local prerecorded stereo Guitar-TECHS DI verifies the 40-value UI/WASM vector while preserving 35-/36-value legacy vectors. Disabled +25 pp differs from the base 25% Mix by aligned RMS 9.393220889e−14; enabled +25 pp matches direct 50% Mix exactly. +6 dB Level changes output by aligned RMS 0.007729819; full-right Balance yields left peak 0 and right RMS 0.044402475. The Ryzen 9 5950X Release benchmark at 48 kHz stereo/128 frames (2.666667 ms; 2,000 warm-up and 20,000 measured callbacks) reports:

| Profile | p50 | p95 | p99 | p99.9 | Max | Misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Neutral Mix-page controls | 0.564% | 0.775% | 1.142% | 4.235% | 39.243% | 0/20,000 |
| Global Mix +20 pp | 0.549% | 0.865% | 1.321% | 4.568% | 59.800% | 0/20,000 |
| Level +6 dB, Balance +50, Global Mix +20 pp | 0.384% | 0.755% | 1.187% | 2.451% | 18.588% | 0/20,000 |

Adjacent-profile spread is too variable to estimate a stable marginal CPU cost per control. These are isolated host processor-call timings, not a full chain, target-device CPU, or Fractal DSP meter. Native, offline CLI, browser/WASM Play, Windows host, and MinGW checks pass; human listening, FM9 comparison, exact Mark II Turbo applicability, installed firmware, and sustained device timing remain open.

## Fractal FM9-family Resonator Input Gain (2026-11-25)

The existing Four-band Resonator at picker ID 49 now has project-authored Input Gain. It defaults to 0 dB with a project-selected −24…+12 dB range; the June 2023 Blocks Guide, printed p. 81, documents only the wet-input role and unchanged dry signal, not numeric bounds/defaults. The cached gain scales samples before the resonator's band routing and delay excitation. Dry signal and the existing feedback return are not multiplied. The gain control adds no processor stage, fixed algorithmic latency, or process-time allocation; total processor state is 31,144 B at 48 kHz stereo.

An AMD Ryzen 9 5950X Release benchmark at 48 kHz stereo/128-frame blocks (2.667 ms callback deadline, 2,000 warm-up and 5,000 measured blocks) recorded unity p50/p95/p99/p99.9/max at **0.3484/0.5359/0.7466/1.9940/3.0263%** of the deadline; +12 dB measured **0.4283/0.5625/0.7350/1.8207/2.6288%**. This is isolated processor-call timing on a desktop, not whole-chain or target-device performance. The focused browser/WASM smoke played local prerecorded guitar DI at 0 and +6 dB, with RMS difference 0.0103064 and peak difference 0.0429585 over 95,706 active samples. Full native tests and the Windows MinGW core/offline build pass. The 2026-12-04 project-authored THRU/MUTE bypass choice adds **0 B**, **0 samples**, and no active-path DSP; THRU returns without touching the samples, while MUTE clears the block when this stage is disabled. The browser test measured legacy 35-value THRU RMS 0.0584603, full-vector THRU-bypass RMS 0.0588512, and MUTE peak 0. MUTE buffer-clear CPU was separately sampled in the 2026-12-11 local Linux host-wrapper benchmark recorded in the following paragraph. Human listening, physical FM9 behavior, exact Mark II Turbo firmware applicability, and device timing remain open. The project control is in-chain; it does not reproduce any preset-global/output-bus assignment. No Fractal settings, DSP, or sound parity is claimed.

## Fender Tone Master Pro Pitch Sequencer coverage benchmark (2026-11-25)

The existing project-authored Pitch Sequence at Pitch picker ID 74 combines programmed Pitch, Glitch, and sample-loop Freeze steps. Its project-reported pitch-shifter latency is **256 frames / 5.333 ms at 48 kHz**; it adds no further sequence buffer. Native owned state is **542,480 B** at 48 kHz stereo. In `make bench`, a three-step mixed Pitch/Glitch/Freeze sequence at 48 kHz stereo/128 frames (2.667 ms callback deadline; 2,000 warm-up and 5,000 measured blocks) used **13.7265/17.0997/20.0034/25.8018/34.1402%** of the callback at p50/p95/p99/p99.9/max. This is isolated processor-call timing on an AMD Ryzen 9 5950X Release build, not a mobile or whole-chain guarantee. The random-noise benchmark input is for repeatable load coverage; the browser Play test separately uses local prerecorded guitar DI. Fender documents the effect's broad creative behaviors but publishes neither its parameter table nor DSP/latency, so these figures describe only the project implementation.

### Windows WASAPI live-host route (2026-12-11)

The Windows host now offers `--effect pitch-sequence` and project-authored CLI controls. `--pitch-sequence-run` defaults to `off`; the stopped path preserves input samples exactly and allocates **0 B** of Pitch Sequence effect state. The active callback allocates **544,568 B** of effect state at 48 kHz stereo; the containing WASAPI processor object is **5,624 B**. These are measured at the test's one-step +7-semitone settings, not Fender settings. Algorithmic pitch-shifter latency remains **256 frames / 5.333 ms at 48 kHz**; the sequence adds no further buffer.

On the Linux Release host, the regression measured 1,536 128-frame callbacks at 48 kHz stereo, with a **2.667 ms** callback budget. Direct core Pitch Sequence p50/p95/p99/max was **10.9972/12.3442/14.8335/17.2419%** of budget; the full `process_callback` path measured **10.9128/12.1327/14.0501/19.1465%**. Stopped baseline p50/p95 was **0.0214/0.0311%**. Paired timing over 32 alternating batches of 64 callbacks measured core/host median **297.7491/295.1631 μs per callback**; paired wrapper delta median/p95 was **−2.7312/+5.0895 μs**, or **−0.1024/+0.1909%** of the deadline. The negative median is timer noise, not a speedup; the wrapper cost is not resolved beyond the small p95 bound. All stopped/core/active profiles had **0/1,536** wall-clock deadline misses and **0** callback allocations. Timings cover the project's callback function and exclude the WASAPI endpoint, COM, and device scheduling overhead; they are local Linux measurements, not Windows or target-device CPU guarantees.

The focused callback test also processed **48,000 frames** from the existing local Guitar-TECHS stereo DI through the live-host processor path. Output differed from dry input by RMS **0.04928398** and matched the shared `PitchSequence` processor with RMS error **0.00000000**; callback allocation count remained zero. `make -s test-windows-host`, `make -s windows-cross-build`, `make -s test-pitch-sequence`, and `make -s web-test-pitch-sequence-glide` pass. Physical Windows endpoint playback and human listening remain manual. These measurements describe the project implementation only and make no claim about Fender's unpublished DSP or latency.

## Fender Tone Master Pro Cirrostratus Synthverb control roles / project implementation (2026-12-07)

Fender lists Cirrostratus Synthverb as introduced in firmware v1.8.45 (2026-06-03); current listed firmware is v1.8.87 (2026-11-23), but the installed unit firmware is unknown. The official Tone Master Pro Model Guide H, printed p. 103, lists Decay, Synthesis, Mix, Waveform, Cutoff, Attack, Pitch, Modulation, Damping, Gate, High Cut, Low Cut, and Spillover, with qualitative roles. It does not publish numeric ranges/defaults, waveform options, modulation target/rate, note tracking/polyphony, DSP, or latency. These notes describe a project-authored implementation of those control roles and do not claim Fender parameter, algorithm, tracking, DSP, or sound parity.

The Reverb picker entry remains ID 126 / display row 127 and defaults off. Its four-oscillator palette is fixed-frequency with an optional user transposition; it responds to an amplitude envelope and does not track the input note. Project defaults/ranges are Mix 0.25 (0–1), Synthesis 0.45 (0–1), Decay 4.5 s (0.2–12 s), Damping 7.2 kHz (500 Hz to a Nyquist-aware ceiling), Waveform Sine (project choices Sine/Triangle/Saw/Square), Cutoff 20 kHz (100 Hz to a Nyquist-aware ceiling), Attack 3 ms (0–2,000 ms), Pitch 0 semitones (−24…+24), Modulation 0 (0–1; fixed project LFO 0.25 Hz amplitude modulation), Gate 0 (0–1), Low Cut Off (0–1,000 Hz), High Cut Off (0–20 kHz), Level 0 dB (−24…+12 dB), Envelope Release 240 ms (20–2,000 ms), and Spillover Off. Level and Envelope Release are additional project controls. The numeric values, waveform options, modulation rate/target, gating/filter curves, and fixed oscillator transposition are project choices.

At 48 kHz stereo the effect reports **43,344 B** native state and **43,216 B** active WASM state; disabled WASM effect memory is **0 B**. It has **zero fixed latency** and performs no processing-time allocation or locking. On an AMD Ryzen 9 5950X Release build, 128-frame callbacks (2.667 ms deadline; 3,000 warm-up and 20,000 measured), the project-default profile measured p50/p95/p99/p99.9/max at **0.2869/0.4691/0.5059/0.9806/11.1314%** of the deadline, with **0/20,000** deadline misses. The dense saw/pitch/modulation/gate/filter profile measured **0.3011/0.4444/0.5003/1.0137/21.0460%**, also with **0/20,000** misses. The maxima are scheduler-sensitive outliers; the benchmark's longest callbacks were approximately 0.297 ms and 0.561 ms, both below the 2.667 ms deadline. These are isolated desktop processor-call results, not whole-chain or mobile/Windows device guarantees. `make web-test-synth-texture-reverb` passed the focused browser/WASM local prerecorded-guitar Play and native comparison in the integrated workspace (HeadlessChrome 151; 155 effect rows); active/disabled WASM memory was 43,216/0 B. Zero-mix and disabled-again captures matched identity to 4.42e-15 maximum sample error. Human listening, physical device behavior, installed firmware, and target-device performance remain manual.

Sources: [Fender firmware history](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates), [v1.8 effects article](https://www.fender.com/articles/instruments/the-latest-tone-master-pro-update-is-here), [official Model Guide H](https://www.fmicassets.com/Damroot/Original/10146/OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf), and [Tone Master Pro product/downloads page](https://www.fender.com/products/tone-master-pro).

## Fractal FM9 family — four-voice chromatic harmonizer (2026-11-25)

TabletFX's project-authored Pitch row at picker ID 112 uses four fixed-interval STFT pitch voices. The asymmetric 2048/128 analysis/synthesis path reports 256 frames of algorithmic latency, or **5.333 ms at 48 kHz**. This does not include audio-device, browser, or output buffering. The processor has no process-time allocation. Lazy state accounting is 675,480 B native with delay off and 670,556 B for the browser/WASM effect; requesting all four two-second voice delay lines raises native state to 2,211,496 B. The first enable allocates and prewarms the processor in the worklet control handler; target-device first-use timing is unmeasured.

On an AMD Ryzen 9 5950X Release build at 48 kHz stereo/128-frame blocks (2.667 ms callback deadline; 2,000 warm-up, 5,000 measured), `make bench` reports p50/p95/p99/p99.9/max at **19.8103/26.3085/30.3267/35.6049/39.2801%** of the callback deadline. This is isolated processor-call timing, not a whole-chain load or mobile-device guarantee. Full native tests, focused browser/WASM Play with local prerecorded guitar DI, full browser suite, and Windows MinGW core/offline build pass. Human listening, physical FM9 validation, firmware applicability to Mark II Turbo, and target-device real-time behavior remain open.

## Line 6 Helix Stadium Mutant Filter-inspired effect (2026-11-25)

TabletFX's project-authored Mutant Filter row reuses the existing sample-by-sample envelope/TPT filter core. It has no block buffer, added fixed algorithmic latency, or processing-time allocation; reported native object state is 624 B. In an AMD Ryzen 9 5950X Release benchmark at 48 kHz stereo with 128-frame callbacks (2.667 ms deadline; 2,000 warm-up and 5,000 measured blocks), `make bench` recorded p50/p95/p99/p99.9/max at **0.1073/0.1211/0.1339/0.4118/0.9383%** of the callback deadline. This is processor-call timing on that desktop, not a live device guarantee. The browser/WASM test plays a local prerecorded guitar-DI fixture and verifies distinct Low-pass, Band-pass, and High-pass output. Human listening and target-device checks remain open. Stadium's v1.4 catalogue identifies Mutant Filter as Mono/Stereo, based on Mu-Tron III and first appearing in firmware 1.0, but the checked manual does not publish its exact parameters, DSP cost, or latency; these project metrics do not establish Stadium parity.

## Fractal Touch-Wah / Touch-Ladder physical detector source (2026-11-25)

The existing Stereo Filter at picker index 96 can detect its Touch-Wah or Touch-Ladder envelope from either the processed block input or the original chain input. The physical-input option passes a read-only view of the already-available raw input; it adds no audio copy, buffer, processor stage, or fixed algorithmic latency. The control value adds 8 B to the filter object's reported state (38,968 B total at 48 kHz stereo). This is the project's routing interpretation of the family guide, not a separate physical jack or Fractal routing emulation.

`make bench` on AMD Ryzen 9 5950X, Release, 48 kHz stereo/128-frame blocks (2.667 ms deadline), 2,000 warm-up and 5,000 measured blocks, recorded p50/p95/p99/p99.9/max at **0.3023/0.4178/0.5666/1.4787/4.6944%** of the deadline. This is isolated native processor-call timing; the peak is a scheduler/measurement outlier candidate and device performance is unknown. Focused native/browser tests verify a measurable output difference between Block and Physical sources with local prerecorded guitar; full browser/native parity and Windows cross-build pass. No human listening or target-device latency data is available.

## Related Melofty AXOM MAX Filtered Delay controls (2026-11-25)

The AXOM app V1.9.2 notes mention 1/64–1/1 divisions and High/Low Cut but do not identify the model or control ranges. TabletFX's existing Filtered Delay already offers tempo sync and repeat-path cuts; the new tests validate that path and add no extra processor or memory. The `make bench` Filtered Delay row reports existing processor use of 768,864 B and p50/p95/p99/p99.9/max of 0.1365/0.2715/0.3323/0.6270/3.1332% of a 2.667 ms callback. These figures characterize TabletFX's effect, not Melofty hardware or an incremental change from the controls.

## Line 6 Stadium XL 1 Switch Looper controller profile (2026-11-25)

The one-switch controller profile drives the existing Deluxe Looper; it adds no audio processor stage, recording buffer, or signal latency. The profile uses project UI timing (280 ms double press, 1 s hold). The audio callback and looper memory are those of Deluxe Looper and were not remeasured specifically for the alternate controller profile. Browser interaction tests cover transport and undo/redo/clear states. Physical Stadium footswitch behavior remains a manual check.

## Fractal FM9 Touch-Wah MIX interpretation (2026-11-24)

The November 2026 Fractal Blocks Guide (p. 46) lists Touch-Wah modes LOWPASS, BANDPASS, HIGHPASS, and MIX, but gives no MIX topology, amount range, or default. TabletFX defines MIX as a linear dry/band-pass crossfade with a project-selected 50% default, a 0–100% range, and a 10 ms blend ramp. It uses the existing Touch-Wah filter, adds one scalar parameter/state value and no buffer, delay, or fixed latency; shared filter state remains 38,960 B at 48 kHz stereo. This is not Fractal DSP or control parity.

On AMD Ryzen 9 5950X, GCC 13.3 Release, 48 kHz stereo/128-frame (2.667 ms) blocks, 2,000 warm-up and 5,000 measured blocks, the isolated processor measured p50/p95/p99/p99.9/max **0.3064/0.3195/0.4174/0.5363/1.1738%** of the callback deadline. This is desktop processor-call timing, not full-chain or target-device load. The processor adds no fixed algorithmic delay. Human listening and target-device/round-trip checks remain open.

## Fender Tone Master Pro Pedal Detune interpretation (2026-11-24)

Pedal Detune at Pitch picker index 110 reuses the existing `PolyDetune` core. The project defaults to Shallow, 50% POSITION, a 0.25 Hz modulation rate, two voices, 75% width, and 0 dB level; project depths are 0.35 ms in Shallow and 1.4 ms in Deep. These mappings are not published Fender settings. The dry signal is immediate and the wet micro-delay is about 5 ms. At 48 kHz stereo the processor owns 3,672 B natively and the browser reports 3,632 B. The native test confirms no processing-time allocations.

`make bench` on AMD Ryzen 9 5950X, Release, 48 kHz stereo/128-frame blocks (2.667 ms callback), with 2,000 warm-up and 5,000 measured blocks, measured p50/p95/p99/p99.9/max at **0.0563/0.0570/0.0836/0.2460/0.6330%** of the callback deadline. This is an isolated processor-call estimate on that desktop, not full-chain or target-device performance. Focused browser/WASM Play used the local prerecorded Guitar-TECHS DI at 48 kHz stereo/48,000 frames; dry-to-Shallow difference RMS was 0.02655, Shallow-to-Deep was 0.09162, and full POSITION to zero-POSITION was 0.09069. Peak output remained below 0.241. Full chain parity, listening, and hardware checks remain open.

## Fractal-family Diatonic custom-scale extension (2026-11-24)

The existing Diatonic Harmonizer now supports a project-authored custom scale of 4–8 ascending semitone offsets in the native processor, offline CLI, and categorized Pitch browser/WASM control at picker index 50. It reuses the same one-voice processor and audio path; no separate block, voice, sample buffer, or fixed latency was added. Native owned state is 1,024,664 B in stereo (the focused browser reports 1,020,012 B effect memory). Processing remains allocation-free. The shared shifter contributes 5.333 ms nominal buffering at 48 kHz, while the tracker frame plus shifter gives an estimated 26.7 ms first-note response before host/device buffers; this exceeds the provisional ≤20 ms live-transposition target.

The focused local prerecorded Guitar-TECHS DI browser/WASM Play check verified the Pitch category, index 50, a four-note custom scale [0, 2, 5, 7], and captured output change (peak 0.314677, difference RMS 0.0705676, 93,944 changed samples). `make test` passes 111/111 CTest tests and 11/11 audio-fixture safety checks; Windows MinGW core/offline build passes. The custom-mode test does not validate guitar note accuracy or sound quality.

An AMD Ryzen 9 5950X, GCC 13.3.0, Release `make bench` run at 48 kHz stereo/128 frames (2.667 ms deadline; 2,000 warm-up and 5,000 measured blocks) measured custom mode at p50/p95/p99/p99.9/max 15.9815/19.8729/24.5211/29.4923/34.2197% of the callback deadline. The same-run 13-preset C-major configuration measured 15.9001/21.1528/26.7656/33.0583/46.7383%. These are isolated native processor-call timings; they do not predict Android, Windows runtime, or other device performance. Human listening, chord/transient behavior, and target-device latency remain open.

## Existing polyphonic pitch shifter — Fractal-range profile (2026-11-24)

The browser Pitch row (index 22) and offline-renderer pitch stage now configure the existing `PolyPitchShifter` with a ±24-semitone limit; neutral remains 0 semitones. Other `PolyPitchShifter` instances retain their existing per-instance profiles. A wider limit creates no second engine: it adds no processor state or extra fixed latency. The shifter itself has 5.333 ms algorithmic latency at 48 kHz, owns 494,016 B in the native stereo benchmark, and reports 489,416 B for the focused WASM effect.

The June 2023 FM9-family Blocks Guide documents up to ±24 semitones per voice for Dual/Quad Chromatic types. The project still has one global shift control, not independent two/four-voice routing or Fractal algorithm parity. A Ryzen 9 5950X Release benchmark with +24 semitones at 48 kHz stereo/128-frame blocks (2.667 ms deadline; 2,000 warm-up, 5,000 measured) recorded p50/p95/p99/p99.9/max at 10.2614/13.7768/17.9694/26.8763/40.8795% of the callback deadline. This is an isolated desktop processor-call measure; the p99.9 and maximum tail, whole-chain load, and mobile hardware performance still warrant caution. Native tests check ±24 endpoint tones and chords. Focused browser Play on local prerecorded Guitar-TECHS DI compares captured ±12 and ±24 outputs for both polarities; Windows MinGW build passes. Human listening and target-device checks remain open.

## Project-authored Line 6 Helix Stadium Poly Detune-inspired Modulation (2026-11-24)

The project effect is a short modulated-delay widener, not a note tracker or static pitch shifter. Its direct path is immediate; the wet path uses up to two modulated taps around a 5 ms base delay. Defaults are two taps, 0.25 Hz, 0.75 ms depth, 0.75 width, 25% mix, and 0 dB level. Project bounds and smoothing are not Line 6 controls. The effect uses one preallocated shared ring, does not evaluate trigonometric functions per sample, and allocates nothing in `process()`. At 48 kHz stereo it owns 3,656 B natively; the browser reports 3,620 B of effect memory. This is a project-authored approximation, not Line 6 DSP or sound parity.

An isolated AMD Ryzen 9 5950X Release benchmark at 48 kHz stereo/128-frame callbacks (2.667 ms deadline; 2,000 warm-up and 5,000 measured blocks) recorded p50/p95/p99/p99.9/max at 0.0548/0.0818/0.0862/0.3075/0.6544% of the callback deadline. This is processor-call timing on that desktop, not whole-chain, WebAssembly-device, or hardware performance. The modulated wet taps are delayed; there is no added fixed delay on the dry path.

Native tests, focused browser/WASM Play with local prerecorded Guitar-TECHS DI, full browser/native comparison, and Windows MinGW core/offline build pass. The focused browser capture used 48,000 stereo frames, with peak 0.1852493, 95,999 active samples, difference RMS 0.0218924, and 3,620 B reported effect memory. Full `make web-test` passes 111/111 CTest cases and 11/11 fixture-safety checks; its 110-entry/78-stage comparison reports maximum absolute error 3.400965e−6 and RMS error 5.880495e−7. Human listening and target-device checks remain open.

## Project-authored Line 6 4 OSC Generator-inspired Synth source (2026-11-24)

The source uses four fixed-phase oscillators with per-voice waveform, static MIDI note and octave controls; the sum replaces input before the downstream chain. Defaults are sine C3/G3/C4/E4 (MIDI 48/55/60/64), 0.15 voice levels, and 0.35 output. At 48 kHz stereo its native owned state is 176 B (the browser reports 168 B); it adds zero fixed algorithmic delay and `process()` allocates no memory. This is project-authored DSP and not Line 6's implementation.

An AMD Ryzen 9 5950X Release benchmark at 48 kHz stereo/128 frames (2.667 ms deadline; 2,000 warm-up and 5,000 measured blocks) recorded p50/p95/p99/p99.9/max at 0.0709/0.1552/0.1706/0.4751/0.7286% of the callback deadline. These are isolated native processor-call measurements, not whole-chain, WebAssembly-device, or hardware performance.

Native allocation/bounds tests and focused browser/WASM Play using the existing local Guitar-TECHS DI fixture pass. The Play check confirms the Synth category, source off by default, captured output after downstream distortion, 95,998 active samples, peak 0.3548134, difference RMS 0.3102750, and 168 B reported effect memory. Full-chain browser parity intentionally keeps the independent source off. Human listening and target-device checks remain open.

## Project-authored Chorus quarter-note tempo control (2026-11-26)

The existing sine-LFO Chorus now accepts a project-authored Free Hz / quarter-note tempo mode. Free defaults to 0.8 Hz and preserves the 0.05–8 Hz manual rate bounds; quarter-note rate is BPM ÷ 60, with project tempo bounds of 20–300 BPM and a 120 BPM default. The November 2026 Fractal Blocks Guide p. 25 documents the Rate/Tempo relationship and `NONE` for manual control, but publishes no numeric ranges/defaults. At this 2026-11-26 checkpoint the separate `LFO1 SYNC` control was not implemented; the project shared-phase route is measured below. No phase alignment or Fractal DSP/settings/sound parity is claimed.

At 48 kHz stereo, the project Chorus owns 12,456 B natively and reports 12,424 B for the WASM effect. Its dry path has zero fixed algorithmic latency; its wet delay is part of the chorus effect. A native test confirms `process()` allocates nothing in tempo-sync mode. On AMD Ryzen 9 5950X Release with 128-frame callbacks, 3,000 warm-up and 20,000 measured callbacks, Free 0.8 Hz p50/p95/p99/p99.9/max was 0.043/0.066/0.072/0.270/1.030% of the 2.667 ms callback deadline. Quarter-note/120 BPM was 0.043/0.069/0.073/0.264/0.510%. These are isolated desktop processor-call measurements, not target-device performance.

Native tests cover 120/60/20/300 BPM mapping, rate bounds/default preservation, audible sample differences, and zero allocation. Offline rendering distinguishes Free/120/60 BPM. Chromium 151 browser/WASM Play on the existing local stereo guitar-DI fixture captured all three modes; peaks were 0.1894/0.2084/0.1958 and RMS difference between Free→120 and 120→60 was 0.0573/0.0553. Full browser/native comparison across 71 active processors passed. Windows MinGW core and offline-renderer builds pass. Listening, target-device timing, and physical hardware comparison remain open.

## Project-authored Fender Uni-Verse Vibe-inspired Modulation (2026-11-24)

The project implementation uses two first-order all-pass stages, a swept phase coefficient, and a 10 ms control ramp. Defaults are 1.5 Hz, 65% intensity, unity linear Volume, Modern tone, and Chorus. Project bounds are 0.1–10 Hz, 0–100% intensity, and 0–2 linear Volume; local tempo sync uses 20–300 BPM and 12 project-chosen divisions. Vintage adds a project-selected 6 kHz one-pole low-pass. Vibrato selects the project wet-only phase path. These DSP choices are independent of Fender's documented control roles and do not claim algorithm or sound parity. The processor adds zero fixed algorithmic delay, owns 240 B of native state (224 B reported for the WASM effect), and allocates nothing during processing.

On an AMD Ryzen 9 5950X Release build at 48 kHz stereo with 128-frame callbacks (2.667 ms deadline, 2,000 warm-up and 5,000 measured blocks), the isolated processor recorded p50/p95/p99/p99.9/max of 0.0964/0.1032/0.1418/1.0774/2.8602% of callback deadline. This is desktop processor-call timing, not whole-chain or target-device load.

`make test`, focused browser/WASM Play with the local prerecorded Guitar-TECHS DI fixture, and the full `make web-test` pass. The full comparison has 108 picker entries and 78 optional active processors; maximum absolute native/browser error is 3.400965e−6 and RMS error is 5.880495e−7. Human listening and device-route verification remain open.

## Project-authored Fender Vibratone-inspired Modulation (2026-11-24)

The project effect reuses the Rotary Speaker processor with a project-selected single-pole output Tone filter and envelope-controlled Fast/Slow switching. Defaults: Drive 0%, Tone 80%, Level 0 dB, Fast 6.5 Hz, Slow 0.85 Hz, Speed Switch Slow, Ramp 650 ms, Sensitivity 50%, Dynamics off. Project ranges: Drive 0–100%, Tone mapped to 800 Hz–20 kHz, Level −24…+12 dB, Fast 1–10 Hz, Slow 0.1–5 Hz capped at half Fast, Ramp 50–3,000 ms, and Sensitivity mapped to a −5…−45 dB threshold. Dynamics uses project-selected 20 ms attack, 250 ms release, and 0.75 hysteresis. These are not Fender settings, topology, or sound parity. The product guide lists controls but no numerical bounds, dynamics behavior, rotor geometry, DSP, or latency.

At 48 kHz stereo, the native processor owns 1,304 B and the WASM chain reports 1,264 B effect memory. It adds zero fixed algorithmic latency and allocates no memory in `process()`. On an AMD Ryzen 9 5950X Release build, 48 kHz stereo/128-frame callbacks (2.667 ms deadline; 2,000 warm-up and 5,000 measured blocks) recorded p50/p95/p99/p99.9/max of 0.4298/0.5963/0.8708/1.5859/1.9392% of the callback deadline. This is desktop processor-call timing, not tablet/device performance.

`make test` passes 110/110 CTest cases plus 11 fixture-safety tests. Focused browser Play uses local prerecorded Guitar-TECHS DI and verifies a Modulation-category effect at picker index 106, audible output change, and 1,264 B effect memory. Full `make web-test` passes the 107-entry picker and 78-stage native/browser comparison (max absolute error 3.400965e−6; RMS error 5.880495e−7); processor state is 80,341,868 B plus 10,364 B tuner state within fixed 100,663,296 B WASM memory. Windows MinGW core and offline renderer build pass. Native tests cover parameter bounds, manual/dynamics switching, envelope switching, tone/level behavior, reset, irregular blocks, finite output, and zero process-time allocation. No human listening or physical-device result is available.

## Project-authored Fractal Bias Trem (2026-11-24)

The effect owns 136 B of native state (the browser/WASM chain reports 132 B) at 48 kHz stereo, has zero fixed algorithmic latency, and allocates no memory in process(). Defaults and ranges are project choices; the curve is a bounded nonlinear modulation shape, not a tube-bias circuit model.

An isolated Release benchmark on an AMD Ryzen 9 5950X at 48 kHz stereo/128-frame blocks (2.667 ms deadline; 2,000 warm-up and 5,000 measured blocks) recorded p50/p95/p99/p99.9/max of 0.0570/0.1118/0.1256/0.7474/1.7708% of the deadline. This is desktop processor-call timing, not a tablet/device guarantee. Native test coverage checks bounds, waveform choices, trigger, stereo behavior, reset, finite output, irregular blocks, and no allocations. Focused and full browser/WASM tests exercise local prerecorded Guitar-TECHS DI and native/browser comparison; Windows MinGW core/offline build passes. No human listening or target-device result is available.


## Project-authored Fractal Optical / Neon Tremolo (2026-11-24)

At 48 kHz stereo the fixed processor object owns 216 B. Its process path has no fixed algorithmic latency and performs no allocation. A Ryzen 9 5950X Release benchmark with 128-frame blocks (2.667 ms callback deadline; 2,000 warm-up and 5,000 measured blocks) recorded p50/p95/p99/p99.9/max of 0.0743/0.0746/0.1204/0.2895/0.3638% of the deadline. These are isolated desktop processor-call timings, not Android, Windows, or end-to-end device measurements.

Native tests cover defaults/bounds, three distinct variants, all ten LFO mappings, deterministic random reset, tempo/phase/mix, stereo behavior, trigger, finite recovery, irregular callback sizes, and zero allocation. Offline CLI, local prerecorded Guitar-TECHS DI browser Play smoke, and full browser/native parity pass; the comparison's max absolute error is 6.2784e-6 and RMS error 1.2600e-6 across 76 optional processors. The chain reports 80,340,048 B processor state plus 10,364 B tuner state within fixed 100,663,296 B WASM memory. Windows MinGW core and offline renderer build pass. Optical response curves, LFO mappings, Neon pulse width, ranges, defaults, tempo/trigger/ducking behavior are project-authored. The Fractal guide does not publish exact Optical response curves or numeric ranges. No Fractal DSP/sound parity, human listening, or device test is claimed.

## Fender Tone Master Pro EQ5 Graphic-inspired Equalizer (2026-11-24)

The project-authored five-band peaking EQ uses fixed 80/240/750/2,200/6,600 Hz centers and a separate overall Gain control. Bands and overall Gain default to 0 dB with project-selected ±12 dB bounds and fixed Q=1. It has 224 B owned state at 48 kHz stereo, no fixed algorithmic latency, and no process-time allocation. These topology and controls do not reproduce Fender DSP or settings.

An isolated Release benchmark on an AMD Ryzen 9 5950X at 48 kHz stereo/128-frame blocks (2.667 ms deadline; 2,000 warm-up and 5,000 measured blocks) recorded p50/p95/p99/p99.9/max of 0.1054/0.1227/0.3221/0.8700/1.1606% of the deadline. `make test` covers centers/defaults/bounds, response, overall gain, stereo isolation, irregular blocks, reset, finite recovery, and zero allocation; CLI, local prerecorded Guitar-TECHS DI browser Play, full browser/native parity, and Windows MinGW core build pass. The 104-row browser comparison reports maximum absolute error 6.4534569e-6 and RMS error 1.2677618e-6. These are desktop processor-call measurements, not tablet/device guarantees. No human listening result is available.

## Line 6 Helix Stadium Double Take-inspired Modulation (2026-11-24)

The project-authored Double Take processor uses four preallocated delay voices with a 24 ms maximum ring. The default two-double configuration uses Slop 0.25, Sensitivity 0.55, Dry 0.85, Wet 0.15, and Mono Source. Project bounds, dynamic envelope response, timing drift, voice placement, delay values, and mixing do not claim Line 6 settings or DSP parity. Stereo processor-owned state is 9,504 B at 48 kHz. The dry path is immediate; wet voices use a 7–10.75 ms base delay with up to ±2.5 ms modulation. Construction allocates the fixed ring; process() performs no allocation.

An isolated Release benchmark on an AMD Ryzen 9 5950X at 48 kHz stereo/128-frame blocks (2.667 ms deadline; 2,000 warm-up and 5,000 measured blocks) recorded p50/p95/p99/p99.9/max of 0.2528/0.3424/0.4823/0.6792/2.1484% of the deadline. This is processor-call timing on that desktop, not an Android/Windows live-route or end-to-end measurement. Native tests cover defaults/bounds, all Source choices, immediate dry timing, wet onset, irregular callback partitioning, reset, finite recovery, and no allocation. Browser Play smoke uses existing local prerecorded Guitar-TECHS DI and verifies measurable changed output; browser/native comparison and Windows MinGW core cross-build pass. No human listening or physical-device result is available.

## Project-authored Fractal-inspired Octave Divider (2026-11-24)

The fixed crossing-derived square-wave divider adds independent −12 and −24 semitone sub voices without an FFT, note tracker, delay line, or process-time allocation. Its measured state is 192 B at 48 kHz stereo, with zero fixed algorithmic latency. A Ryzen 9 5950X Release run (48 kHz stereo, 128-frame blocks, 2,000 warm-up and 5,000 measured blocks) measured p50/p95/p99/p99.9/max at 0.0503/0.0953/0.1050/0.2940/0.4571% of the 2.667 ms callback deadline. These processor-call timings are desktop estimates, not tablet or end-to-end latency evidence.

Native tests cover −12/−24 voice frequency, parameter bounds, stereo pan/mix, reset, irregular blocks, finite recovery, and no allocation. The offline CLI smoke uses a 220 Hz tone. `make web-test` passes the local prerecorded Guitar-TECHS DI Play smoke and full browser/native comparison; the 73-stage comparison reports maximum absolute error 6.568e-6 and RMS error 1.360e-6. Browser memory is fixed at 96 MiB; the complete chain reports 80,329,680 B processor state plus 10,364 B tuner state. The effect's individual WASM memory is included in that total. Windows MinGW core cross-build passes. No Fractal algorithm/settings/sound parity, human listening, Android measurement, or device test is established.

## Fractal Rotary Speaker Hi Depth behavior (2026-11-24)

The November 2026 FM9-family Blocks Guide (printed p. 98) says setting Hi Depth to zero can simulate drum-only operation; it does not publish numeric bounds or define the control mapping. The project now scales the horn/Doppler path with Hi Depth, so Rotor Length cannot move the horn at zero depth. A regression checks that zero-depth case and verifies that Rotor Length still changes the high-rotor output with nonzero depth. This is project-authored behavior, not Fractal DSP/settings/sound parity.

`make bench` on an AMD Ryzen 9 5950X, Release build, 48 kHz stereo, 128-frame blocks (2.667 ms deadline), 2,000 warm-up and 5,000 measured blocks reports p50/p95/p99/p99.9/max 0.4819/0.4917/0.6994/1.0369/1.5627% of the callback deadline. Owned state is 1,208 B; there is no fixed algorithmic latency, and `process()` does not allocate. This is a desktop processor-call estimate. FM9-family v12.0 download listings name FM9 Original and Turbo but not Mark II Turbo; installed firmware and device performance are unknown. [Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) · [FM9 downloads](https://www.fractalaudio.com/fm9-downloads/)

## XRecer Cabinet IR loader and HPF/LPF filters (2026-11-30)

The project-authored IR Loader at picker ID 100 uses a user-supplied mono 24-bit/48 kHz PCM WAV with exactly 2,048 frames, matching the file shape stated in the XR1 FAQ. The FAQ does not state channel count or explain its dual variant; the project accepts one mono IR and applies it separately to mono/stereo host channels. The exact-model XR1 User Manual V1.1.0 “Single IR - Cab” page names HPF and LPF but provides no numerical filter bounds/defaults, slope, placement, processing cost, or latency.

The project implements HPF Off / 80 Hz (range 20–2,000 Hz) and LPF Off / 12 kHz (range 1,000–20,000 Hz), first-order 6 dB/octave, after convolution. Values, slopes, and placement are project-authored. Both filters default off. The native stereo object is 54,296 B, including 48 B fixed filter state; browser filter effect state is 54,248 B. No dynamic filter storage or process() allocation is added. A 64-frame uniform FFT partition adds 1.333 ms at 48 kHz; these filters add no additional latency. Browser processor memory is 81,752,784 B and the fixed WASM heap is 100,663,296 B.

make bench-xr1-cabinet-ir-filters on an AMD Ryzen 9 5950X, Release, 48 kHz stereo/128-frame blocks (2.667 ms deadline), 2,000 warm-up and 10,000 measured callbacks reports p50/p95/p99/p99.9/max as a percent of the deadline: filters off 1.2657/1.4959/1.6932/2.0160/5.0409; HPF only 1.2792/1.4963/1.7430/2.0393/3.9320; LPF only 1.1592/1.4393/1.4910/2.0022/3.1730; both 1.2780/1.4610/1.7262/2.1083/4.8369. Each repeat had 0/10,000 deadline misses. One earlier LPF-only sample had a single >deadline callback, absent from this rerun; desktop maxima are host-sensitive and should be checked on target hardware. The focused HeadlessChrome 151 test uses the existing local Guitar-TECHS stereo DI: filtering changes captured audio, explicit Off exactly reproduces the default-Off capture, and the convolver retains 64-frame latency. Native tests cover bounds, response, invalid values, stereo, reset, and zero allocation; the Windows MinGW core cross-build passes. This is not an XR1 latency/DSP or real-device guarantee. Manual listening, physical hardware, installed firmware, and target-device timing remain open. [XR1 User Manual V1.1.0](https://wiki.xrecer.com/docs/intro/index.html) · [XR1 Effects List](https://wiki.xrecer.com/docs/effect-list/index.html) · [XR1 FAQ](https://www.xrecer.com/pages/faq)

## Cabinet IR import and zero-latency convolution follow-up (2026-12-20)

Cabinet IR picker ID 100 keeps its strict mono PCM24/48 kHz/2,048-frame
XR1-shaped entrypoint and adds a separate project-authored native library API
and browser/WASM local WAV import. The generic boundary accepts mono/stereo
PCM16/24/32 or IEEE Float32, 8–192 kHz, up to two seconds and 16 MiB encoded.
Import rejects silent, non-finite, or out-of-bound samples, normalizes mean
response energy from 80–8,000 Hz, and replaces the active convolver only after
the candidate is prepared successfully. The browser computes SHA-256 for the
exact selected source file. Native tests process the maximum two-second stereo
response across partition boundaries with zero callback allocations. The
HeadlessChrome test imports a WAV and plays local Guitar-TECHS stereo DI. The
Cabinet IR stays in the shared Float32 chain, with no per-effect ADC/DAC or PCM
conversion.

The shared direct-head/nonuniform convolver adds zero algorithmic frames. This
does not claim total endpoint latency; 128 frames is the live callback size.
Native state is 467,704 B for the 2,048-frame mono response and 3,565,136 B
for the two-second stereo response supplied at 96 kHz and prepared at 48 kHz.
The browser test reports 467,036 B effect state, 104,373,864 B processor
state, and a fixed 120,848,384 B WASM heap. Browser per-callback CPU is not
measured by this test harness.

AMD Ryzen 9 5950X Release, 48 kHz stereo, 128-frame callbacks, 2.6667 ms
budget, 2,000 warm-up and 10,000 measured calls per profile. For the mono
2,048-frame response, repeat p50/p95/p99/p99.9/max uses 1.72–1.94% /
2.03–2.39% / 2.27–2.58% / 3.30–3.88% / 8.27–11.40% of budget across filter
settings, with zero misses. For the maximum two-second stereo IR resampled
96→48 kHz, p50 is 2.34–2.44%, p95 3.08–3.44%, p99 51.10–56.28%, p99.9
64.82–67.36%, and repeat maximum 72.18–76.67%, with zero misses in all four
profiles. The first long-IR run had one HPF+LPF callback at 114.82%; its repeat
had no miss. The periodic partition workload causes high tail percentiles, so
this desktop result is not a mobile/device guarantee. The persistent
user/factory library, safe path/hash storage, refresh, provenance sidecars,
capture recommendations, lock/bypass persistence, and Windows/Linux/Android
library UI/host integrations remain open.

### Browser-local IR storage slice (2026-12-20)

The new IndexedDB library is separate from the Cabinet DSP: at most 16 files,
64 MiB total, and 16 MiB per WAV, indexed by exact source SHA-256. The isolated
storage test's 556 B fixture passes hash deduplication with original metadata
retained, refresh, corruption rejection, active-hash restore request after a
real reload, and removal. The production HeadlessChrome test loads the hash
through the app bridge and plays local Guitar-TECHS stereo DI; loaded processor
state is 104,374,384 B and the WASM heap remains 120,848,384 B. Cabinet effect
state is 467,556 B for that 256-frame test IR, and the tested IR path reports
zero added algorithmic frames. These are existing Cabinet processor/heap costs,
not memory added by IndexedDB storage. The library adds no new per-callback DSP
operation, callback buffer, or format conversion. Browser storage transfer
peak memory and UI-thread WAV/hash/import time are unmeasured. The native
desktop CPU measurements above remain the available Cabinet effect figures;
browser callback CPU is not measured. Library loads are refused during
playback, so this checkpoint does not claim a live, gapless IR swap. Native
user/factory roots, relative paths and symlink safety, preset asset restore,
provenance sidecars, capture recommendations, lock/bypass persistence, and
Windows/Linux/Android library integrations remain open.

## XRecer Global EQ in-chain approximation (2026-11-25)

The project-authored Equalizer effect at picker ID 113 reuses the fixed five-band biquad core. It offers Stereo/Left/Right assignment, Peak/High-pass/Low-pass/High-shelf/Low-shelf types, per-band gain, frequency, Q, and bypass, plus master bypass/reset. The XR1 User Manual V1.1.0 names these control roles but publishes no numeric ranges/defaults or filter topology. Project choices are ±12 dB, 20–20,000 Hz capped at 0.45 × sample rate, Q 0.25–10, with neutral peaking defaults at 80/250/750/2,200/6,600 Hz. It is one signal-chain slot; selected-output routing across presets and the XR1 dry-DI bypass are outside its scope.

The processor owns 1,680 B, adds zero fixed algorithmic latency, and allocates nothing in `process()`. On an AMD Ryzen 9 5950X Release build at 48 kHz stereo/128-frame callbacks (2.667 ms deadline; 5,000 warm-up/50,000 measured), neutral/default p50/p95/p99/p99.9/max is 0.001/0.001/0.001/0.001/0.296% of the callback; active five-band is 0.112/0.117/0.186/0.388/0.888%. This is isolated processor-call timing on one desktop CPU, not XR1 DSP or target-device performance. Native tests, full browser/WASM with prerecorded local guitar Play, and Windows MinGW cross-build pass. Human listening and hardware checks remain open. [XR1 User Manual](https://wiki.xrecer.com/docs/global-eq/index.html) · [XR1 FAQ](https://www.xrecer.com/pages/faq)

## Fractal FM9-family Chromatic Pitch (2026-12-03)

The project-authored Dual/Quad/Quad Chromatic Delay processor was measured in a
Release build on an AMD Ryzen 9 5950X at 48 kHz stereo with 128-frame callbacks
(2.667 ms deadline). Dual at 0.9 feedback p50/p95/p99/p99.9/max was
5.26/10.31/13.91/22.57/77.84 µs (0.20/0.39/0.52/0.85/2.92% of the deadline).
Plain Quad was 8.94/15.82/19.17/25.93/59.83 µs
(0.34/0.59/0.72/0.97/2.24%). Quad Chromatic Delay at 60 ms per voice and 0.65
feedback was 12.30/18.46/25.18/36.83/331.62 µs
(0.46/0.69/0.94/1.38/12.44%). No callback deadline misses were observed in
these profiles. These are isolated processor-call measurements on one desktop
CPU, not a target-device or whole-chain guarantee.

The native Quad Chromatic Delay profile owns 822,384 B with four active 60 ms
lines; the focused browser test reported 787,692 B with one active 60 ms line.
The browser and native tests use local prerecorded Guitar-TECHS guitar DI and
verify the categorized Play path; native tests also cover cumulative Dual
feedback repeats and zero `process()` allocations. Dry remains immediate. The
wet read ages are 0.021–20.021 ms before per-voice delay, not end-to-end
latency. Human listening, hardware comparison, and target-device measurements
remain open.

Repeat benchmark (2026-12-03, AMD Ryzen 9 5950X, Release; 48 kHz stereo,
128-frame callbacks, 2,666.67 µs deadline). Values are p50/p95/p99/p99.9/max
processor time as a percentage of the callback deadline; memory is processor
state bytes.

| Profile | Memory | p50 | p95 | p99 | p99.9 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Dual Chromatic Pitch | 776,272 B | 0.20% | 0.41% | 0.61% | 1.42% | 7.56% |
| Quad Chromatic Pitch | 776,272 B | 0.33% | 0.57% | 0.82% | 1.60% | 4.73% |
| Quad Chromatic Delay | 822,384 B | 0.45% | 0.72% | 1.02% | 1.77% | 2.84% |

This benchmark does not emit an explicit deadline-miss counter. Every measured
maximum was below 2,666.67 µs, so no over-deadline callback was observed. These
are isolated desktop-host measurements and do not predict tablet DSP use.

## Fractal Chromatic Pitch delay-routing correction (2026-12-04)

The November 2026 Blocks Guide's Pitch table labels Dual Chromatic feedback
“Shift Inside” and lists a per-voice 0–2,000 ms delay; its pp. 76–79 diagram
places the delay after pitch shifting and returns the delayed voice before the
shifters, cross-feeding the two voices. The prior project path applied Dual and
plain-Quad delay before shifting. TabletFX now applies each voice delay after
its shifter, cross-feeds the delayed Dual output into the other shifter, leaves
plain Quad without feedback, and retains Quad Chromatic Delay's independent
post-shift feedback lines. These are project-authored paths, not Fractal DSP or
sound parity.

The focused native regression uses a 7 ms (336-frame) delay and verifies that
Dual and Quad output equals the corresponding no-delay shifted output offset
by 336 frames. It also checks memory accounting, reserved real-time delay
changes, rejection of a longer unreserved delay, and zero allocations while
processing. The local prerecorded Guitar-TECHS DI HeadlessChrome/WASM test
passed three Play captures at Pitch ID 112; the shifted-parameter difference
RMS was 0.0339807 and the Quad-delay difference RMS was 0.00390579. These
output differences verify parameter routing, not musical tracking quality.

Repeat benchmark (2026-12-04, AMD Ryzen 9 5950X, Release; 48 kHz stereo,
128-frame callbacks, 2,666.67 µs deadline). Values are p50/p95/p99/p99.9/max
processor time as a percentage of one callback deadline:

| Profile | Memory | p50 | p95 | p99 | p99.9 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Dual Chromatic Pitch, cross-feedback 0.9 | 776,272 B | 0.20% | 0.43% | 0.52% | 1.01% | 2.53% |
| Quad Chromatic Pitch | 776,272 B | 0.36% | 0.57% | 0.71% | 1.04% | 11.51% |
| Quad Chromatic Delay, four 60 ms lines, feedback 0.65 | 822,384 B | 0.51% | 0.85% | 1.00% | 1.55% | 14.80% |

All measured maxima stayed below the 2,666.67 µs callback deadline; the
benchmark does not emit a separate miss counter. Focused browser telemetry
reported 787,692 B for the active single-line case. These are isolated desktop
processor-call and memory measurements, not tablet performance or whole-chain
guarantees. Wet shifter read ages remain 0.021–20.021 ms before the configured
post-shifter delay; dry remains immediate. Human listening, hardware comparison,
exact FM9 Mark II Turbo applicability, installed firmware, and target-device
timing remain open.

## Fractal Chromatic Pitch STFT correction (2026-12-06)

The Release assertion suite exposed that the prototype two-tap shifter failed
the octave-accuracy check. The current implementation uses the existing
project `PolyPitchShifter` instead: its reported wet algorithmic latency is
256 frames / 5.333 ms at 48 kHz, with a 2,048-sample STFT analysis window
(42.667 ms). The analysis window describes transient spreading, not a fixed
audio-path delay; dry remains immediate. The older 2026-12-03 and 2026-12-04
tables above describe the superseded prototype and are not current cost or
latency measurements.

WebAudio setup creates the four shifters and four maximum 2-second delay rings
while the processor is still initializing, before it reports ready. Mode and
delay edits then reuse this storage without allocation or freeing. This trades
a fixed 2,789,096 B native footprint (2,771,484 B in browser WASM) for stable
parameter changes in every mode. The Release assertion suite verifies
±12-semitone sine tracking, STFT impulse timing, post-shifter delay offsets,
feedback routing, the 2-second limit, and allocation-free mode/delay changes.
The focused HeadlessChrome/WASM test passed on prerecorded Guitar-TECHS stereo
DI with three Play captures and browser/native chain comparison. Windows MinGW
shared-core and live-host compilation passed; Windows audio-device runtime was
not exercised.

Latest repeat benchmark (2026-12-06, AMD Ryzen 9 5950X, Release; 48 kHz stereo,
128-frame callbacks, 2,666.67 µs deadline, 20,000 callbacks per profile). Values
are processor time as a percentage of one callback deadline:

| Profile | Memory | p50 | p95 | p99 | p99.9 | Max (repeat run) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Dual Chromatic Pitch, cross-feedback 0.9 | 2,789,096 B | 12.83% | 17.58% | 20.83% | 25.28% | 43.60% |
| Quad Chromatic Pitch | 2,789,096 B | 25.89% | 35.09% | 41.97% | 51.05% | 99.70% |
| Quad Chromatic Delay, four 60 ms lines, feedback 0.65 | 2,789,096 B | 25.94% | 34.66% | 41.70% | 48.06% | 68.95% |

In the first of two runs, isolated Quad and Quad-Delay maxima reached 119.68%
and 194.89%; in the repeat run every sampled maximum was within the deadline.
Percentiles were similar across runs, while maxima varied with host scheduling.
The benchmark emits no separate miss counter. These isolated desktop-host
measurements do not predict Android/tablet load, device scheduling, or
whole-chain cost.

## Chromatic Pitch Delay and extended Arpeggiator range (2026-11-24)

The project-authored Chromatic Pitch Delay was measured in a Release build on an AMD Ryzen 9 5950X at 48 kHz stereo/128-frame callbacks (2.667 ms deadline; 2,000 warm-up and 5,000 measured blocks). Its processor-call p50/p95/p99/p99.9/max was 10.4013/14.0888/16.7569/22.0945/26.3696% of one callback, with 1,262,216 B directly owned state. A wet pitch repeat has 256 samples (5.333 ms) of pitch-engine latency; dry remains immediate. `process()` allocates no memory. These are one desktop benchmark run and do not predict Android tablet load or end-to-end route latency.

The project Pitch Arpeggiator's ±24 scale-degree range benchmarked at 15.8172/25.3743/26.5185/38.7033/63.0741% p50/p95/p99/p99.9/max, with 1,024,888 B owned state, under the same settings. It is still monophonic and retains an approximately 26.7 ms first-note response estimate at 48 kHz. Its higher tail latency/load deserves device testing and optimization if the target tablet cannot maintain the audio deadline. The wider scale-degree clamp did not add per-callback memory or a new processor. Both figures are isolated processor-call measurements; multiple simultaneous effects add cost, and browser millisecond timing is too coarse for precise per-effect real-time guarantees.

## Dynamic Delay controls and modulation (2026-11-24)

The Fender-informed, project-authored controls were measured with the Release build on an AMD Ryzen 9 5950X at 48 kHz stereo and 128-frame callbacks (2.667 ms deadline; 2,000 warm-up and 5,000 measured blocks). Default Free Time with repeat cuts and modulation depth off measured p50/p95/p99/p99.9/max processor-call time of 0.1331/0.1335/0.1797/1.7003/2.8043% of that deadline. The filtered/modulated case (150/7,000 Hz repeat cuts, 1.25 Hz, 6.5 ms, Sine) measured 0.1823/0.1838/0.2355/1.6733/1.7640%. The fixed 2-second stereo processor owns 768,296 B in either case; `process()` performs no allocation. At this tested setting the additional filters and modulation stay below 0.24% p99 of the callback deadline on this desktop CPU. These are synthetic processor-call measurements, not Android/Windows live-route or round-trip latency evidence.

Native tests cover Sine/Triangle/Random/Triggered Ramp, delay-headroom limits, threshold retriggering, stereo linkage, reset determinism, callback partitioning, finite samples, and zero allocations. `make web-browser-test` captured actual local prerecorded Guitar-TECHS DI Play output in the categorized Delay row at index 39 with 120 BPM/eighth timing, 150/7,000 Hz repeat cuts, and 1.25 Hz/6.5 ms Sine modulation (peak 0.0614053, 71,430 active samples, difference RMS 0.0138586). The 73-active-stage browser/native comparison passed with max absolute error 6.683e-6 and RMS error 1.218e-6. WASM uses a fixed 96 MiB heap with 78,988,648 B processor state plus 10,364 B tuner state. Windows MinGW core cross-build passed.

The whole synthetic chain in the same benchmark run measured p50/p95 61.3303/163.4947% and 25,971,736 B owned state, so full-chain live safety is not established by this benchmark.
## Fractal Formant Morph and 93-entry picker (2026-11-23)

The existing project-authored Formant Filter retains its five-position A/E/I/O/U sweep and now adds a three-vowel mode with Start/Middle/End selections, a manual Control position, Resonance, Mix, Level, and stereo Balance. Project-authored filter profiles and bounds do not reproduce Fractal DSP or settings. The C++ processor has fixed 648 B state, no process-time allocation, and no added algorithmic delay. On the 48 kHz stereo/128-frame Release benchmark, one isolated processor used p50 0.0896%, p95 0.1425%, p99 0.1560%, p99.9 0.9098%, and maximum 1.4400% of the 2.667 ms callback deadline; this is a processor-call estimate, not a live audio-device measurement.

`make test` passed 96/96 CTest cases and 11 fixture-safety checks. `make web-browser-test` passed the 93-row categorized picker and 71-active-stage native/browser comparison using the existing local prerecorded stereo Guitar-TECHS direct-input recording (maximum absolute error 0.00000694227; RMS error 0.00000122863); the three-vowel Formant Play capture produced finite changed output. The full stereo chain used 32,959,916 B processor state plus 10,364 B tuner state inside a fixed 64 MiB WASM heap. Human listening and physical device checks remain open. The source guide does not name Mark II Turbo, and installed firmware is unknown.

## AM Ring Mod preset recall (2026-12-28)

With prerecorded stereo guitar at 48 kHz, `make web-test-rig-am` measured 59.9925% effective depth across 10,640 qualifying sample pairs after restoring 80% Depth and 75% Mix at 1000 Hz and −6 dB. The same run reported 56 bytes of effect state and zero bypass error. The browser timer reported zero for all 368 measured wet callbacks, so it could not resolve the CPU cost. The existing effect adds zero fixed latency. Native preset handoffs passed the allocation and sample checks.

## AM Ring Mod and 86-entry picker (2026-11-23)

The project-authored Modulation stage at index 83 has zero fixed latency and no process-time allocation. A separate HeadlessChrome 151 Play smoke on the generated local guitar fixture (713 Hz, depth 0.8, mix 0.83, level 0 dB) produced peak 0.7991722 and 47,996 active samples. The browser/native comparison keeps this stage disabled and remains at 70 active stages (maximum absolute error 0.0000139684; RMS error 0.0000026858). `make audio-regression` also passed with AM enabled on prerecorded pickup and direct-input files; full-chain levels are very quiet, so this is stability evidence. Full chain memory is 21,253,996 B plus 10,364 B tuner state in a fixed 24 MiB heap; no isolated AM memory or CPU result has been measured. This project-authored carrier-amplitude effect does not claim Line 6 model parity.
## Octobot and 85-entry picker (2026-11-23)

Project-authored Octobot has separate Direct, Down, and Sizzle branches. The local guitar Play smoke through browser/WASM produced finite output with peak 0.679103732 across 47,804 active samples. The 70-active-stage browser/native comparison passed with Octobot disabled because the offline renderer has no matching stage (maximum absolute error 0.0000139687; RMS error 0.0000026858). Full browser chain state was 21,253,940 B plus 10,364 B tuner state inside the fixed 24 MiB WASM heap; this is not Octobot's isolated memory cost. The project shifter's reported 256-sample latency is 5.333 ms at 48 kHz; the direct branch is delayed by the same 256 samples. No isolated CPU measurement, human listening, device-route check, or Fender DSP/control/sound parity has been established. Chrome 151 exposes only millisecond-fallback AudioWorklet timing here.

## Three-Stage Distortion and 83-entry picker (2026-11-23)

The project-authored Drive & fuzz stage has three smoothed soft-clipping gain stages with active Bass/Mid/Treble shaping, two Bright switches, and Level. Tests cover parameter bounds, reset, finite-sample recovery, no process-time allocation, and the expected effect on a driven signal. The native CLI smoke confirms finite output that differs from dry. `make web-test` passes the 83-entry picker and 70-active-stage browser/native comparison (maximum absolute error 0.0000139687; RMS error 0.0000026858); the separate local generated-guitar Play smoke at slot 80 captured peak 0.7934932 and 47,999 active samples. The full chain uses 20,630,044 B of processor state plus 10,364 B tuner state in a fixed 20 MiB WASM heap; this does not isolate the distortion's memory cost. No isolated CPU benchmark, human listening, device route, aliasing/quality evaluation, or Line 6 DSP parity has been established. Chrome 151 exposes only millisecond-fallback AudioWorklet timing here.

### Three-Stage Distortion CPU and regression recheck (2026-12-23)

`make test-mercator-distortion` passes 1/1 focused native cases for project defaults, control bounds, fixed state, and zero process-time allocations. Three Release runs on a Ryzen 9 5950X at 48 kHz stereo / 128-frame callbacks (2.6667 ms deadline) each report 200 B effect state, zero fixed algorithm latency, and zero deadline misses in 20,000 callbacks. With project defaults, p50 is 0.1317–0.1500%, p95 0.1324–0.1673%, p99 0.1845–0.2171%, p99.9 0.4568–0.5685%, and observed maximum 1.4052–4.3513% of the deadline; high-drive/bright p95 is 0.1133–0.1241%. This is an isolated native processor microbenchmark; host scheduling explains why maxima vary, and neither these percentages nor the miss counts predict complete-chain or device performance.

Reused local EGFxSet bridge-pickup audio produces finite output through the default isolated effect (240,000 frames; peak 1.0, RMS 0.402138). The current 71-stage chain gives peak 0.891251 with Formant Control LFO both disabled and enabled (RMS 0.683279 / 0.682410), so that LFO setting does not explain the current chain level. The 2026-11-23 full-chain result used 67 processors and is not a like-for-like baseline; this check reproduces no standalone distortion regression. Human listening, physical device behavior, and target-device timing remain unverified.

## Cloud Reverb and 82-entry picker (2026-11-23)

Project-authored Cloud Reverb uses bounded mono/stereo state, smoothed controls, and no allocation in `process()`. Its browser/WASM smoke ran on a generated guitar-like input; the general browser/native comparison disables it because the offline renderer has no matching stage. The 70-active-stage comparison reports 0.0000139687 maximum absolute error and 0.0000026858 RMS error. The separate Cloud smoke returned peak 0.0864311 with 47,997 active samples. Full-chain browser state was 20,629,216 B plus 10,364 B tuner state inside a fixed 20 MiB WASM heap; this is not Cloud's isolated memory cost. No isolated Cloud callback benchmark, listening result, or device-route measurement has been run. Chrome 151 exposes only millisecond-fallback AudioWorklet timing in this environment, which is too coarse for an isolated processor benchmark.

## Rhythm Tap Delay and 78-entry picker (2026-11-22)

The project-authored Rhythm Tap stage adds a preallocated ring capped at 1 MiB and a 20 s requested maximum; effective maximum depends on sample rate and mono/stereo storage. C++ processing has no per-block allocation. The browser chain uses 17,793,612 B of processor state plus 10,364 B tuner state in a fixed 20 MiB WASM heap. `make test` passed 81/81 CTest cases and `make web-test` passed the 78-entry picker, 70-stage browser/native parity, and separate Play capture on a generated local guitar-like fixture. The Rhythm Tap capture was peak 0.7162358 / 46,079 active samples; the effect is excluded from numeric parity because the offline CLI has no matching implementation. No Rhythm Tap isolated CPU benchmark, listening check, or live device-route measurement has been run. Chrome 151 exposes only millisecond-resolution worklet timing here; its per-stage percentages are too coarse for a processor benchmark.

## Pitch Sequence and 77-entry picker (2026-11-22)

Project-authored Pitch Sequence uses the shared STFT polyphonic pitch shifter, with a programmed semitone transposition per step and no note tracker or scale quantizer. Its pitch-shifter algorithm reports 5.33 ms nominal latency at 48 kHz; host buffering and end-to-end response have not been measured. The effect preallocates a 120 ms input-history ring for sample-loop Freeze and an aligned dry delay. Glitch offsets are deterministic pseudo-random pitch changes; Freeze is not spectral freezing. These are project-authored controls and DSP, not Fender model parity.

`make web-test` passed 81/81 CTest cases and 11 fixture-safety tests. The 77-entry categorized picker and 70-stage browser/native comparison passed; the local-guitar Pitch/Glitch/Freeze smoke captured peak 0.6217259 and 47,801 active samples at slot 74. The comparison keeps Pitch Sequence disabled because the native offline chain does not implement it. The full mono browser chain uses 16,744,464 B of processor state plus 10,364 B tuner state in a fixed 20 MiB heap. No isolated Pitch Sequence CPU benchmark, stereo-chain heap measurement, human listening, or device-route test has been run.

## Porta Preamp and 76-entry picker (2026-11-22)

The project-authored Porta Preamp uses two gain stages with soft clipping, fixed Bass/Treble shelves, and Level. Defaults are 6/3/0/0/0 dB. The gain stages range −12…+24 dB; Bass/Treble −12…+12 dB; Level −24…+12 dB. Control changes smooth over 10 ms. The implementation has fixed state, no delay line or fixed latency, and no per-process allocation. No isolated CPU measurement or human listening result is available.

`make test` passed 80/80 CTest cases. `make web-test` passed the 76-entry Amp / preamp picker and HeadlessChrome 151 local-guitar Play smoke at slot 73 (peak 0.8912509; 47,906 active samples). Browser/native parity excludes this project-authored stage because the offline CLI has no matching processor. Line 6's Stadium v1.4 notes document PortaBox 424 control labels but no ranges, defaults, or DSP; project settings and behavior do not claim Line 6 parity.

## Vibe and 74-entry picker (2026-11-22)

The project-authored Vibe processor follows the control concepts documented for Line 6 Helix Stadium Essex Vibe. It uses one or two swept first-order all-pass stages, a dry/wet depth blend, amplitude modulation, stereo spread, and a linear output level. Rate is 1.5 Hz default (project range 0.1–10 Hz), Depth 70%, Trem 20%, Stages 2, Spread 50%, Level 1.0 (0–2). Defaults, ranges, topology, and DSP are project choices. Processing uses fixed state and no delay line; no isolated callback CPU measurement or human listening result has been run.

`make test` passed 78/78 CTest cases and `make web-test` passed the 74-entry Modulation picker plus HeadlessChrome 151 local-guitar Play smoke through slot 71 (peak 0.4336884; 47,998 active samples). The offline comparison disables Vibe because it has no matching CLI reference. Line 6's v1.4 notes document control names but no numeric bounds/defaults/topology; no Line 6 DSP or sound parity is claimed.

## Dual-Engine Distortion and 73-entry picker (2026-11-22)

The project-authored Dual-Engine Distortion uses two independent soft-clipping/tone paths with parallel Blend or Series routing, optional low-shelf Bass Boost, and output Level. A/B Gain/Tone and Blend are normalized project values; Level is −24…+12 dB. Controls ramp over 10 ms. It uses fixed per-channel scalar state, adds no delay, and allocates nothing in `process()`. No isolated CPU/aliasing measurement or human listening result has been run.

`make test` passed 77/77 CTest cases. `make web-test` passed the 73-entry Drive & fuzz picker and HeadlessChrome 151 local-guitar Play smoke through slot 70 (peak 0.8912509; 47,999 active samples). The offline browser/native comparison disables this effect because the CLI reference lacks the stage. Fender's Tone Master Pro Model Guide v1.1.100 p. 27 documents Pugilist's control concepts but not numeric ranges/defaults or DSP details; all TabletFX bounds/processing are project-authored, and current firmware applicability is unverified.

## De-Esser and 72-entry picker (2026-11-22)

The project-authored split-band De-Esser uses a fixed band-pass detector per channel, attack/release envelope smoothing, and attenuation of the detected band. It has no lookahead or allocated audio buffer; no isolated callback CPU measurement has been run. The frequency, Q, threshold, maximum reduction, attack, release, DSP, and ranges are project-authored because the checked HeadRush product page does not publish its De-Esser settings.

`make test` passed 76/76 CTest cases. `make web-test` passed the 72-entry Vocal FX picker and HeadlessChrome 151 local-guitar Play smoke for slot 69 at 6.5 kHz (captured peak 0.4818548; 47,999 active samples). De-Esser is disabled in the 66-stage browser/native comparison because the offline reference has no equivalent stage. There is no voice fixture, intelligibility test, human listening result, isolated CPU benchmark, or hardware test; the guitar smoke only confirms the browser control-to-WASM output path.

2026-12-24 isolated project measurement: `make -s test-de-esser` passes 1/1, including a synthesized voiced-plus-fricative signal. With project defaults, measured high-band components fall below 80% of input while the 150 Hz fundamental stays above 98%. This deterministic synthetic test does not represent recorded speech or prove intelligibility. Three `make -s bench-de-esser` Release runs use the same synthetic signal at 48 kHz stereo/128 frames, 3,000 warm-up and 20,000 measured callbacks on an AMD Ryzen 9 5950X. State is 104 B; fixed algorithmic latency is 0 frames; processing allocations and deadline misses are zero in every run. Default median average/p50/p95/p99/p99.9/max are 0.0722/0.0686/0.1024/0.1155/0.2884/0.8498% of the 2.6667 ms callback deadline, with across-run ranges 0.0666–0.0723/0.0642–0.0690/0.0814–0.1076/0.1058–0.1155/0.2711–0.2963/0.7493–0.9623%. Maximum-reduction medians are 0.0719/0.0686/0.1058/0.1144/0.3623/0.8014%, with ranges 0.0650–0.0804/0.0641–0.0776/0.0645–0.1106/0.1016–0.1298/0.2561–0.3627/0.4688–1.0275%. These processor-only desktop measurements exclude chain/host/device overhead. Recorded voice fixture, human intelligibility/listening, and target-device measurements remain open.

## Quad Tape topology and 79-entry picker (2026-11-23)

The existing Multi-Delay adds project-authored Quad Tape-like playback using four fractional read heads. Motor Speed scales target echo spacing and causes a bounded, interpolated read-head move; project limits are 0.8–1.2× and the maximum slew tracks the requested speed change (capped at 0.2 samples per output sample). These choices do not reproduce Fractal tape processing. make test passes the motor bounds and synthetic 1 kHz pitch-bend tests at 0.8× and 0.9×. make web-test reports 18,843,104 B processor state plus 10,364 B tuner state in a fixed 20 MiB WASM heap; its millisecond-fallback timing is too coarse for an isolated Quad Tape CPU benchmark. The 512 KiB delay ring remains shared across the four lines.

## Multi-Delay and 75-entry picker (2026-11-22)

The project-authored four-line Multi-Delay uses a shared 512 KiB ring-storage budget. At 48 kHz this permits about 682 ms per requested line; the upper control bound remains 2,000 ms and is clamped to the storage-supported maximum. Constructor allocation is fixed and `process()` does not allocate. No isolated CPU benchmark has been run.

`make web-test` passed 79/79 CTest cases, the 75-entry picker checks, and local-guitar browser Play smoke with the stage at slot 72. Numerical browser/native parity disables this effect because the offline reference has no corresponding processor. These results do not establish useful loudness, musical quality, Fractal behavior, or performance on a live audio route.
## Megatap Delay and 71-entry picker (2026-11-22)

The project-authored Megatap Delay is a mono delay ring with mono/stereo input selection and dry-path channel preservation. Its fixed 1 MiB storage cap can hold the documented four-second tap line plus one-second predelay at 48 kHz; the available delay span falls at higher sample rates. It allocates at construction, not in `process()`. No isolated CPU benchmark or live-route measurement has been run.

`make web-test` passed the current native and browser/WASM checks, including 75/75 CTest cases, picker/category assertions, and HeadlessChrome 151 Play. The browser smoke played local guitar audio through Megatap at slot 68 using a 50 ms, four-tap setup; captured output had a 0.8912509 peak and 47,400 active samples. The 66-active-stage browser/native numerical comparison deliberately leaves Megatap disabled because its offline CLI reference is not implemented; the smoke test verifies audible-path data flow, not Megatap parity. No audio-device listening or quality conclusion follows from this synthetic fixture.

## Auto-Pan and 70-entry picker (2026-11-22)

Auto-Pan uses an equal-power stereo pan law with project-authored Rate 0.5 Hz (0.05–20 Hz), Depth 75% (0–100%), square/sine/triangle Type, optional tempo sync at 30–300 BPM, and a project-selected Tap Division. It adds no fixed latency, uses fixed object state, and does not allocate in `process()`. These values and DSP are project-authored; Fender's Tone Master Pro Model Guide v1.1.100 gives Orbit Stereo Panner control names and waveforms but no numeric bounds, defaults, or topology. No isolated Auto-Pan CPU or memory benchmark, listening check, or hardware test has been run.

`make test` passed 74/74 CTest cases. `make web-test` passed HeadlessChrome 151 browser/WASM Play/native comparison at 48 kHz/128 frames with 66 active processors (maximum absolute error 0.0000147457; RMS error 0.00000286683), categorized control checks, and captured Play output. The browser WASM processor state is 14,859,928 B plus 10,364 B tuner state within a fixed 16 MiB heap. The comparison fixture is mono, so browser numerical parity does not exercise stereo movement or establish audible quality. The overall synthetic full-chain maximum remains above one callback deadline as documented in the benchmark tables below.

## Previous checkpoint: Ten-Tap Delay and 69-entry picker (2026-11-22)

`make test` passed documentation validation, 11 audio-fixture safety tests, and 73/73 CTest cases. `make web-test` passed HeadlessChrome 151 browser/WASM Play/native comparison at 48 kHz/128 frames with 66 active processors (maximum absolute error 0.0000147457; RMS error 0.00000286683). Ten-Tap is included in the categorized Delay chain. The browser processor state is 14,859,844 B plus 10,364 B tuner state inside the fixed 16 MiB heap; browser Play output was captured. No isolated Ten-Tap CPU measurement or human listening/hardware check was run. The synthetic chain output remains quiet, so numerical parity is not evidence of useful loudness or musical quality.

## Previous checkpoint: Shuffling Looper and 68-entry picker (2026-11-22)

The categorized browser picker now has 68 rows; Shuffling Looper is effect slot 65, followed by Output level at 66 and Peak limiter at 67. Its fixed mono/stereo loop storage is included in a 14,475,504 B browser/WASM processor-chain state estimate. The browser/native Play comparison covers the 64 default-active processors and reports maximum absolute error 0.0000146203 and RMS error 0.00000285181; the looper is disabled in that parity chain and is exercised separately by its transport smoke test. No isolated CPU benchmark or live-route measurement has been run for Shuffling Looper. The test page uses a fixed 16 MiB WebAssembly heap and reports 10,364 B for tuner state separately.

## Previous DSP verification (Auto-Swell Delay and 67-entry picker, 2026-11-22)

The project-authored Auto-Swell Delay has no added fixed dry-path latency, allocates its fixed delay storage at construction, and does not allocate in `process()`. At 48 kHz stereo, the 2 s ring uses 770,080 B. The isolated synthetic processor-call benchmark measured 0.2145% p50 / 0.2160% p95 / 0.2175% p99 / 0.4763% p99.9 / 2.7717% maximum of a 2.667 ms callback. This is not a live-device route measurement.

The synthetic 64-stage full chain reported 62.8599% p50 / 81.0416% p95 / 100.8492% p99 / 126.6740% p99.9 / 154.3636% maximum with 12,054,680 B owned state; its maximum exceeds one callback deadline. This stress measurement does not establish real-time safety on hardware.

`make test` passed 71/71 CTest cases plus offline CLI checks. `make web-test` passed the categorized 67-entry picker and HeadlessChrome 151 browser/WASM Play/native comparison over 64 active processors (maximum absolute error 0.0000146203; RMS error 0.00000285181); processor memory was 13,706,624 B plus 10,364 B tuner state within 16 MiB. `make audio-regression` passed five pickup positions plus Guitar-TECHS DI stereo/mono using local prerecorded fixtures; bridge, stereo-DI, and mono-DI output RMS were 6.90773e-6, 6.05366e-6, and 1.30725e-5. Output is very quiet. Browser timing has millisecond-fallback resolution, and no human listening or live hardware result is established.

## Previous DSP verification (Harmonic Tremolo and 66-entry picker, 2026-11-22)

Harmonic Tremolo is a project-authored complementary low/high-band tremolo with opposing LFO phases. Its 48 kHz stereo/128-frame isolated synthetic benchmark measured 0.0776% p50 / 0.0795% p95 / 0.0825% p99 / 0.2944% p99.9 / 0.8258% maximum of a 2.667 ms callback and 136 B processor-owned memory. The effect has no fixed algorithmic latency; construction owns fixed state and process() allocates nothing.

The synthetic full-chain benchmark reported 63.3250% p50 / 83.6152% p95 / 100.9092% p99 / 110.6711% p99.9 / 135.7905% maximum and 11,284,600 B owned memory. Its maximum exceeds one callback deadline; this processor-call stress result is not evidence of real-time safety on a device.

make test passed 70/70 CTest cases plus offline CLI checks. make web-test passed browser Play/native parity in HeadlessChrome 151 with maximum absolute error 0.0000177590 and RMS error 0.00000292105; the 63-active-processor browser chain used 13,320,996 B plus 10,364 B tuner state within the fixed 16 MiB WASM heap. make audio-regression passed the 63-processor chain across five pickup positions and stereo/mono DI. Output remains very quiet, and browser callback timing has millisecond fallback resolution. No listening, live-device, or Fender sound/control parity is established.

## Previous DSP verification (Resonant Delay and 65-entry picker, 2026-11-22)

The project-authored Resonant Delay filters delayed audio through a per-channel band-pass biquad before output and feedback; dry input stays immediate. Controls are Time 350 ms (1–2,000 ms), Feedback 0.35 (0–0.95), Center 800 Hz (50…min(8,000 Hz, 0.45×sample rate)), Resonance Q 2 (0.5–12), and Mix 0.25 (0–1). Bounds/defaults and topology are project-authored, not HeadRush Prime RESO DELAY controls. A 2 s stereo ring uses 768,008 B at 48 kHz; construction allocates and process() does not. No isolated CPU benchmark was run. make web-test passed 69 CTest cases and the 65-entry picker/browser capture with a 62-active-processor native/WASM maximum absolute error of 0.0000121512 and RMS error 0.00000203987. make audio-regression passed five pickup positions plus stereo/mono DI through all 62 processors. Output is very quiet, so parity and finite audio do not establish useful musical level or sound quality. Manual listening, hardware-route performance, and device latency remain open.


## Initial DSP verification (Stereo Enhancer and 64-entry picker, 2026-11-22)

The project-authored Stereo Enhancer is integrated in the Stereo & image category. At 48 kHz stereo it allocates its delay ring at construction and process() performs no allocation. Modern and Stereoizer add no fixed latency; Classic intentionally delays the right channel by 0–20 ms while the direct path remains immediate. Mono buffers remain mono. The isolated Linux CPU cost and a human-listening/device result have not been measured. make web-test passed 68 CTest cases, offline CLI checks, and HeadlessChrome 151 Play/native comparison with Enhancer bypassed; the enabled offline CLI test confirms a changed stereo result. Browser processor memory is 12,936,760 B plus 10,364 B tuner state in the fixed 16 MiB WASM heap. Numerical parity does not establish sound quality, mono-to-stereo behavior, or Fractal parity.

## Fractal FM9-family Enhancer verification (2026-11-25)

The current November 2026 Blocks Guide, p. 44, documents Modern, Classic, and Stereoizer and says Modern can convert mono to stereo. TabletFX's browser host duplicates mono input when Modern is enabled; a 12,000-frame local Guitar-TECHS DI Play smoke produced two-channel output with peak 0.299382 and mean left/right difference 0.057090. The core in-place mono processor remains pass-through, and native/live host routing is unverified. The project-authored stereo processor uses 4,016 B at 48 kHz and makes no processing-time allocation. On an AMD Ryzen 9 5950X Release build at 48 kHz stereo/128-frame callbacks (2.667 ms deadline), isolated p50/p95/p99/p99.9/max use was Modern 0.0424/0.0551/0.0578/0.2231/0.3683%, Classic 0.0338/0.0338/0.0540/0.2363/0.3038%, and Stereoizer 0.0506/0.0510/0.0656/0.2093/0.3240%. These processor-call timings are desktop estimates, not Android or live-route guarantees. Modern and Stereoizer add no fixed algorithmic latency; Classic's wet right channel uses a 7 ms default delay (0–20 ms), while the dry path is immediate. No Fractal DSP/settings/sound parity, hardware test, or human listening is claimed. Firmware v12.0 is listed for FM9 Original/Turbo, not Mark II Turbo by name; installed firmware is unknown.

## Latest DSP verification (Phrase Looper and 63-entry browser picker, 2026-11-22)

On a Ryzen 9 5950X Release build, the project-authored Shimmer Reverb measured 11.7097% p50 / 18.5503% p95 / 20.0691% p99 / 23.5008% p99.9 / 27.3648% maximum of a 2.667 ms callback at 48 kHz stereo/128 frames, with 647,792 B processor-owned memory. Its direct dry path is immediate; the pitch-return ring holds 128 frames (2.667 ms at 48 kHz) before pitch-shifter processing, which adds separate wet latency. This synthetic processor-call benchmark is not a live-route or listening measurement.

At 48 kHz stereo/128 frames, the project-authored five-band peaking/shelf/cut EQ measured 0.0998% p50 / 0.1005% p95 / 0.2104% p99 / 0.4301% p99.9 / 0.6533% maximum of a 2.667 ms callback and owned 680 B. It has no algorithmic latency; coefficients are prepared when parameters are configured, outside `process()`.

The earlier 0.5-second Convolution Reverb checkpoint used 128-frame partitions and measured 5.1043% p50 / 6.4862% p95 / 18.1629% maximum of a 2.667 ms callback, with 1,549,968 B processor-owned state. That measurement is superseded by the 10-second implementation below.

At 48 kHz stereo/128-frame callbacks, the 10-second maximum-length Convolution Reverb IR owns 15,888,856 B. Its nonuniform engine uses a direct 128-frame head, 128-frame middle partitions through frame 4,096, and 4,096-frame tail partitions accumulated over 32 128-frame slices; measured fixed algorithmic latency is 0 frames. The Ryzen 9 5950X isolated maximum-IR benchmark measured 4.7405% p50 / 13.1122% p95 / 59.1417% p99 / 80.4326% p99.9 / 90.7184% maximum of the 2.667 ms callback. The recorded maximum was below one callback budget in this run; this does not guarantee live or target-device performance. Browser assertions load and replace a 10-second stereo PCM WAV within the bounded 128 MiB WASM heap and check immediate independent left/right output. A prior run failed the tuner startup-plus-detection assertion (398.59 ms against 300 ms); on 2026-12-24, `make -s web-browser-test` passes with valid A4 in 210.155 ms.
Multichannel WAV import checkpoint (2026-12-12): native C++ and offline CLI select the first two channels from an eight-channel-capable reader; the browser WAV parser creates only a one/two-channel AudioBuffer and retains source-channel metadata for its status. No convolution process-time DSP or persistent effect state changed, so the existing 15,888,856 B stereo state and 4.7405/13.1122/59.1417/80.4326/90.7184% p50/p95/p99/p99.9/max callback benchmark is unchanged. `make test-convolution-reverb`, `make test-convolution-reverb-cli`, `make web-test-convolution-ir-multichannel`, and `make windows-cross-build` pass. The complete `make web-test` retry stopped at the unrelated active Poly Sustain deadline criterion before launching Chrome.

Uncompressed AIFF/AIF import checkpoint (2026-12-12): native/offline and browser/WASM import support covers one to eight channels, signed PCM 8/16/24/32-bit, and source durations up to 10 seconds; stereo output uses only channels 1–2. The native reader streams source audio in 4,096-frame blocks (at most 131,072 bytes of encoded 8-channel/32-bit block data) and retains only the selected output channels. The browser decoder likewise creates a one/two-channel AudioBuffer and preserves source-channel metadata. Compressed AIFF-C and declared over-10-second AIFF fixtures are rejected. `make web-test-convolution-ir-aiff` passes the native 1/1 CTest, offline CLI, WASM build/API, and HeadlessChrome 151 file-picker checks; `make windows-cross-build` passes the MinGW shared core and offline renderer compile, not live WASAPI playback. This changes file preparation only: convolution process-time CPU, persistent processor state (15,888,856 B maximum-length stereo), fixed latency (0 frames), and per-block allocation behavior are unchanged. Import-time CPU was not separately benchmarked. The full `make web-test` rerun stopped before Chrome at the unrelated active Poly Sustain callback-deadline test. Human listening, live Windows endpoint playback, and target-device timing remain open.

Ogg Opus import checkpoint (2026-12-12): browser/WASM C-Verb now accepts bounded, single-stream Ogg Opus with mapping family 0 (mono/stereo) or family 1 (multichannel), 1–8 channels, an 8 MiB compressed-file limit checked from a 12-byte header before reading the full file, and at most 480,000 decoded frames at 48 kHz. The Ogg page framing, page sequence, CRC, OpusHead/OpusTags, channel map, granule duration, and chained/multiplexed-stream boundary are checked before `decodeAudioData`; the target-rate frame limit is also estimated before decode. HeadlessChrome 151 verified mono, six-channel and eight-channel fixtures and exact first-two-stored-channel selection without surround downmix; RFC 7845 defines family-1 speaker ordering, so those first two channels are not necessarily a conventional left/right pair. The decoded 0.5-second eight-channel fixture occupies 768,000 B of PCM data (0.5 × 48,000 × 8 × 4), before the 192,000 B selected stereo copy. The measured values describe AudioBuffer dimensions, not browser heap profiling. The import is file preparation only: no convolver process-time DSP, persistent effect state, fixed latency, callback allocation, or C-Verb callback benchmark changed. Import-time CPU was not benchmarked. Ogg Opus is lossy and may alter IR fidelity; WAV/AIF remains preferred. Native/offline import rejects Opus because the project does not bundle a portable Ogg Opus decoder; the local Linux runtime had libopus but lacked libopusfile development headers/pkg-config, and the MinGW sysroot had neither dependency. Microsoft’s Media Foundation native-format list does not include Ogg Opus. No codec dependency was added. `make web-test-convolution-ir-opus` and the native/offline rejection check pass. Browser decoder support is documented for Ogg Opus by [MDN’s container guide](https://developer.mozilla.org/en-US/docs/Web/Media/Guides/Formats/Containers); `decodeAudioData` decodes complete ArrayBuffer file data and resamples to the AudioContext rate ([MDN API reference](https://developer.mozilla.org/en-US/docs/Web/API/BaseAudioContext/decodeAudioData)). The channel mapping and pre-skip/granule rules follow [RFC 7845](https://www.rfc-editor.org/rfc/rfc7845). No physical browser/device listening or live Windows WASAPI endpoint playback was performed.

Phrase Looper storage is fixed at 192,000 frames: its two loop/history buffers use 1,536,000 B in mono or 3,072,000 B in stereo, plus object state. It adds no fixed algorithmic latency, and `process()` allocates nothing. Record/overdub/clear snapshot copies are issued through the AudioWorklet message handler between `process()` calls but still run on that worklet thread; no isolated CPU benchmark or glitch test has measured the scheduling impact.

The synthetic 61-stage native/offline stress chain measured 62.8345% p50 / 80.8368% p95 / 98.5455% p99 / 112.0174% p99.9 / 162.0700% maximum and owned 11,284,464 B; its maximum crossed one callback deadline. The 62-stage HeadlessChrome 151 browser/native Play capture, including Phrase Looper and with Note Generator disabled for phase-independent parity, passed with maximum absolute error 0.0000172342 and RMS error 0.00000269834. The browser loaded a local IR into WASM, decoded local input audio, captured processed Play output, and verified a nonempty loop recording; processor memory was 12,936,616 B plus 10,364 B tuner state in the fixed 16 MiB WASM heap. The same browser test separately enabled only Note Generator and measured A4 at 440 Hz with RMS 0.452548; no isolated CPU benchmark has measured it. Browser callback timing fell back to millisecond resolution, so its per-processor timing samples are too coarse for dependable CPU estimates. `make audio-regression` remains a separate 61-stage offline run and passed five EGFxSet pickup positions and stereo/mono Guitar-TECHS DI with a deterministic local 4,096-frame IR; all reports showed 61 processors. Bridge, stereo-DI, and mono-DI RMS were 9.43956e-6, 8.07260e-6, and 1.69201e-5. The browser/native and prerecorded output remain very low, so parity and bounded processing do not establish sound quality or useful musical output. Manual listening, real-guitar tracking, hardware-route performance, and round-trip latency remain open.
### Feedback Generator interval modes and 58-stage browser chain (2026-11-25 update)

Feedback Generator now uses one project-authored sine oscillator at one selected interval, driven by the existing monophonic tracker; the selected interval does not add stacked voices. At 48 kHz stereo, its state is 1,028,976 B. The inherited tracker analyzes about 55–1,100 Hz in a 1,024-sample frame; its reported 21.333 ms response bound misses the provisional ≤20 ms target. The oscillator avoids the prior pitch-shifter buffer but does not reduce the note detector's analysis response. On AMD Ryzen 9 5950X Release with 48 kHz stereo/128-frame (2.667 ms) callbacks, 1,000 warm-up and 3,000 measured blocks per profile, isolated callback load was:

| Interval mode | p50 | p95 | p99 | p99.9 | Maximum |
| --- | ---: | ---: | ---: | ---: | ---: |
| −12 semitones, 220 Hz | 10.677% | 14.860% | 18.411% | 22.402% | 57.810% |
| Unison, 220 Hz | 10.694% | 14.502% | 17.643% | 22.002% | 25.141% |
| +12 semitones, 220 Hz | 10.682% | 14.132% | 16.720% | 19.548% | 22.234% |
| +19 semitones, 220 Hz | 10.844% | 13.802% | 17.085% | 19.164% | 24.809% |
| +24 semitones, 220 Hz | 10.763% | 14.043% | 16.865% | 21.814% | 27.553% |
| +28 semitones, 220 Hz | 10.741% | 12.505% | 14.870% | 17.848% | 19.056% |
| +31 semitones, 220 Hz | 10.729% | 13.556% | 16.201% | 19.165% | 20.024% |
| +35 semitones, 220 Hz | 10.722% | 13.504% | 16.641% | 22.377% | 25.435% |
| −12 semitones, low E (82.4 Hz) | 10.755% | 13.538% | 15.862% | 20.368% | 24.541% |
| +35 semitones, low E (82.4 Hz) | 10.680% | 14.402% | 17.387% | 25.169% | 34.222% |

No callback deadline misses occurred in the 3,000 measured blocks per profile. These CPU percentages measure one processor call on this desktop; they do not predict full-chain, mobile, Windows hardware or live-route performance. The callback latency and detector response are separate: the oscillator adds no pitch-shifter buffering, while the tracker still determines first-note response.

The older default Unison measurement used 11.5597% p50 / 15.0252% p95 / 19.0037% p99 / 24.8748% p99.9 / 46.3632% maximum and 1,522,968 B state. It measured the prior implementation and is retained here for historical comparison; do not combine it with the current direct-oscillator figures.

The synthetic full stress chain measured 45.1569% p50 / 56.0070% p95 / 62.2363% p99 / 73.6962% p99.9 / 101.9552% maximum and owned 9,086,704 B; the maximum crossed one callback deadline. The 58-stage HeadlessChrome 151 browser/native Play capture passed with maximum absolute error 0.00002568498 and RMS error 0.00000416202. Local-file decode and processed Play capture passed; browser processor memory was 10,233,752 B plus 10,364 B tuner state in the fixed 16 MiB WASM heap. The all-stages output RMS remained extremely low, so the parity check does not establish useful musical level or sound quality. make audio-regression passed all five EGFxSet pickup-position renders and Guitar-TECHS stereo/mono DI at processors=58; bridge, stereo DI, and mono DI output RMS were about 1.26e-5, 1.00e-5, and 2.13e-5. This validates bounded processing, not useful musical level. Listening, real-guitar tracking, hardware-route performance, and round-trip latency remain open.

### Feedback Generator isolated callback benchmark (2026-12-03)

The complete 2026-11-25 interval-mode table above is retained as a historical run. The latest isolated rerun on AMD Ryzen 9 5950X Release used 48 kHz stereo/128-frame callbacks (2.667 ms deadline), with 1,000 warm-up and 3,000 measured callbacks per profile. Native stereo state is 1,028,992 B. The tracker response bound remains 21.333 ms at 48 kHz; this first-note control response is separate from callback execution time. Isolated processor-call load, as a percentage of the callback deadline, was:

| Interval mode | p50 | p95 | p99 | p99.9 | Maximum |
| --- | ---: | ---: | ---: | ---: | ---: |
| −12 semitones, 220 Hz | 11.269% | 17.475% | 23.700% | 30.030% | 32.856% |
| Unison, 220 Hz | 11.483% | 19.991% | 25.784% | 35.576% | 51.584% |
| +12 semitones, 220 Hz | 11.184% | 16.718% | 23.910% | 27.603% | 32.156% |
| +19 semitones, 220 Hz | 11.293% | 17.875% | 23.290% | 31.494% | 71.272% |
| +24 semitones, 220 Hz | 11.295% | 17.832% | 23.013% | 31.340% | 62.032% |
| +28 semitones, 220 Hz | 11.268% | 17.369% | 24.005% | 33.379% | 47.171% |
| +31 semitones, 220 Hz | 11.299% | 17.997% | 25.094% | 31.124% | 44.067% |
| +35 semitones, 220 Hz | 11.291% | 17.610% | 24.762% | 35.608% | 60.128% |
| −12 semitones, low E (82.407 Hz) | 11.505% | 18.437% | 24.680% | 40.072% | 53.736% |
| +35 semitones, low E (82.407 Hz) | 11.474% | 19.977% | 25.043% | 41.564% | 58.202% |

All 10 profiles had 0/3,000 callback deadline misses. These measurements cover one isolated processor call on this desktop host; they do not predict full-chain, browser, mobile/device, hardware-route, or live performance and do not establish vendor DSP or performance parity.

### Three-voice tracked synth benchmark (2026-11-25)

At the 2026-11-25 checkpoint, the project-authored synth shared one monophonic detector across three generated voices; this was not chord tracking. The detector path differed by Guitar/Bass selection. At 48 kHz, Guitar mode decimated to about 24 kHz and analyzed 512 samples (~21.3 ms); the then-current Bass mode analyzed 1,024 samples near 8 kHz (~128 ms) with 32 ms hops. Bass mode's observed response was about 0.1–0.22 s depending on buffering. These were analysis/control-response intervals, not fixed audio-path latency or measured end-to-end response. A fixed 80 ms release was applied to the envelopes. **The Bass detector was changed on 2026-11-29** to a 768-sample frame near 8 kHz with 256-sample hops; the dated 2026-11-29 checklist below and this 2026-12-08 revalidation record the current response.

On Ryzen 9 5950X/GCC 13.3 Release, 48 kHz stereo/128-frame blocks (2.667 ms deadline; 2,000 warm-up, 5,000 measured calls), all three voices active in Pitch + envelope mode measured **Guitar** p50/p95/p99/p99.9/max **11.7641/15.1125/17.0858/20.6417/22.3742%** and **Bass** **11.8406/17.3034/20.9259/27.9432/50.2461%** of the callback deadline. Owned processor state was **1,031,344 B**. Input was deterministic synthetic benchmark data; the Bass-mode peak is a material callback spike and these isolated CPU figures do not predict tablet/device behavior or tracking accuracy.

**Synth Mix follow-up (2026-11-27):** A dedicated 48 kHz stereo/128-frame benchmark (3,000 warm-up, 20,000 measured calls) on the same Ryzen 9 5950X/GCC 13.3 Release used deterministic 110 Hz harmonic input and a fixed synth seed. Mix 50%/Global Mix Off measured p50/p95/p99/p99.9/max **10.4043/11.3212/11.8638/16.5845/38.6332%** of the 2.667 ms callback budget. Global Mix +20 pp measured **10.5175/11.8724/12.4503/17.4949/19.7132%**; −20 pp measured **10.4857/11.7423/12.0569/16.3043/34.7889%**. Mix 0 measured **10.4932/11.7495/12.3022/17.1826/20.9312%**. The all-voices-off profile still runs the shared input detector and measured p50/p95/p99/p99.9/max **10.4846/10.8250/11.1367/12.0266/16.7975%**. All profiles had **0/20,000 deadline misses**, finite output, and zero warm-up/measured process allocations. Native effect state is **1,031,392 B**, 48 B above the previous three-voice build; no new audio buffer or fixed latency was added. These isolated processor-call measurements include the existing note detector and three voices; the maxima contain scheduler outliers, and this is not a tablet/device guarantee.

**Synth Balance follow-up (2026-11-29):** The project added a signed Balance control to the existing three-voice Synth. The Fractal Audio Blocks Guide (November 2026, pp. 4 and 102) describes its Balance role but publishes no range, default, or curve. The project uses −100…+100, default 0, attenuating only the opposite stereo output after dry/wet mixing; center is identity and mono is unchanged. This adds no buffer, fixed latency, or process allocation and increases native state by 8 B over the preceding Mix/Global Mix build (1,031,392 B → 1,031,400 B). On Ryzen 9 5950X Release at 48 kHz stereo/128 frames, the **full Synth** at 50% Mix measured Balance center p50/p95/p99/p99.9/max **10.6661/12.2073/13.2011/17.6304/34.0018%**, hard left **10.5085/11.5930/12.3659/16.5548/29.5470%**, and hard right **10.6495/12.0978/13.3383/17.8527/26.2616%** of the 2.667 ms callback deadline. Each profile had 0/20,000 misses and zero process allocations. The close figures do not resolve Balance-only marginal CPU above measurement noise; these are full Synth measurements, not a tablet/device guarantee. Browser/WASM Play on local guitar DI verified Global Mix equivalence/clamps and distinct Balance output at left, center, and right; left/right versus center max absolute differences were 0.280856/0.268207 and relative RMS differences 0.738898/0.673818. Human listening and target-device measurements remain open.

The browser smoke now plays the local prerecorded Guitar-TECHS DI through three active voices (Sine/Triangle/Square), Pitch + envelope tracking and Bass range at picker ID 78. It changed 95,596 samples with RMS difference 0.44038 versus dry input. `make web-test` also passed the wider native/WASM chain comparison. These establish operation and numeric parity, not useful musical levels, note accuracy, listening quality or performance on hardware. Real-bass input and human listening remain outstanding.

**Current revalidation (2026-12-08):** `make test-fractal-three-voice-synth-mix`
passed the focused native CTest (1/1); `make web-test-fractal-three-voice-synth-mix`
passed HeadlessChrome 151/WASM Play using the local prerecorded Guitar-TECHS
DI; and `make windows-cross-build` passed the MinGW shared-core/offline-renderer
build. The browser exercised three voices (Sine/Triangle/Square), Bass tracking,
Mix, Level, Global Mix, Balance, and THRU/MUTE bypass; disabled-offset identity,
enabled-offset equivalence, both clamps, and THRU identity were exact, with zero
fixed-path frames. The effect is 1,030,400 B according to `memory_bytes()`
(`sizeof(FractalThreeVoiceSynth)` 534,360 B); both benchmark runs measured zero
`process()` allocations.

Two Release benchmark runs on an AMD Ryzen 9 5950X used deterministic 110 Hz
harmonic input, 48 kHz stereo, 128-frame callbacks (2.6667 ms), 3,000 warm-up,
and 20,000 measured callbacks per profile. For the normal three-active-voice
default Mix, Run 1 p50/p95/p99/p99.9/max was 11.3741/18.3391/22.2231/28.3433/
56.9678%; Run 2 was 11.3996/18.4216/21.6790/27.6998/71.2448% of the callback
budget. Both default profiles had 0/20,000 misses. In other profiles, Run 1
had one miss at Mix Off (p95 19.5527%, max 119.0657%); Run 2 had 24 Mix-Off,
28 Global-Mix +20 pp, 43 Global-Mix −20 pp, 29 all-voices-off, and 13 single-
voice misses. Run 2's p95 in those profiles ranged from 27.72% to 30.28%, and
p99.9 from 87.33% to 131.89%; its maximum ranged from 140.47% to 339.68%.
The zero-voice and Mix-Off profiles also varied, so the cause of this run-to-run
spread was not isolated. Keep it visible rather than treating the default
profile as a universal worst case. These single-processor desktop measurements
do not establish stable full-chain, browser, mobile, or live-device load; target
device timing remains open. The project adds zero fixed sample-path latency;
the benchmark does not measure algorithmic response or note tracking.

## Fractal FM9-family Synth detector-demand optimization (2026-12-09)

The Three-Voice Tracked Synth at Pitch ID 78 now runs its shared Guitar/Bass
pitch detector only while at least one non-Off voice uses Pitch + Envelope or
Quantize. Manual-frequency and Envelope-only modes retain their prior audio
behavior. The frequency diagnostic is 0 Hz when no voice needs pitch tracking;
enabling tracking clears stale detector history and starts a fresh analysis
window. The change does not reset the active shifter, dry-delay, or filter
state. It adds no processing-time allocation, audio buffer, or fixed
sample-path latency; reported native state increases by 8 B to 1,030,408 B.

The regression first failed before the optimization because an all-Off synth
reported 330 Hz. `make test-fractal-three-voice-synth-mix` passes the focused
native tests for idle Guitar/Bass detection, manual-frequency/envelope-only
operation, and fresh re-enable tracking. `make
web-test-fractal-three-voice-synth-mix` passes HeadlessChrome/WASM Play with the
local prerecorded Guitar-TECHS DI, and `make windows-cross-build` compiles 86
MinGW targets.

Matched Release measurements on an AMD Ryzen 9 5950X at 48 kHz stereo with
128-frame callbacks (2.6667 ms budget) showed all-Off p50/p95/p99/p99.9/max
falling from 10.7658/14.2924/19.3408/23.0200/36.5564% to
0.0338/0.0585/0.0750/0.2070/2.2485%. Active-profile output checksums matched the
pre-change run. Every final profile had zero process allocations and zero
deadline misses. These are isolated desktop processor-call measurements, not a
Fractal DSP meter, full-chain estimate, or Android/Linux/Windows guarantee.
Human listening, real-bass response, exact FM9 Mark II Turbo applicability,
installed firmware, and sustained device timing remain open.

## Fractal FM9-family Synth Bypass Mode subset (2026-12-07)

The November 2026 Blocks Guide, printed pp. 4 and 102, lists Synth Bypass Mode
but not the exact Synth choices/default. TabletFX's project-authored THRU/MUTE
subset adds no processing to the active Synth `process()` path. THRU returns
without touching samples; MUTE clears the bypassed block in place in O(frames ×
channels). The native bypass regression reports zero processing allocations.
No buffer, fixed audio-path delay, or new effect row is added. The measured
native state is 1,030,400 B (`sizeof(FractalThreeVoiceSynth)`: 534,360 B), 24 B
above the previously recorded state; this net ABI size difference is observed,
not an attribution of every byte to the enum alone.

Two current Release runs on an AMD Ryzen 9 5950X measured the full existing
three-voice Bass Synth at 48 kHz stereo/128 frames (2.6667 ms budget, 3,000
warm-up and 20,000 measured callbacks each). Run 1 p50/p95/p99/p99.9/max was
321.259/865.094/1,267.124/1,916.672/4,200.704 μs, or
12.047/32.441/47.517/71.875/157.526% of the callback budget, with 7/20,000
deadline misses. Run 2 was 319.799/785.062/1,270.444/1,835.860/3,054.083 μs, or
11.992/29.440/47.642/68.845/114.528%, with 1/20,000 misses. Both runs had
finite output, zero process allocations, and the same 96 ms first accurate F#0
estimate / 117.333 ms first voice-within-1% response. These results are
diagnostic reruns of the full Synth, not an isolated measurement of THRU or
MUTE cost and not a regression attributed to Bypass Mode. They are more
variable than the 2026-11-29 baseline and should not replace that historical
result. An isolated bypass-mode percentage and target-device timing remain
unverified; human listening, real-bass tracking, and exact Mark II Turbo
firmware applicability remain manual.

### Previous Mono Guitar Synth and 56-stage chain (2026-11-22)

The project-authored monophonic guitar oscillator was integrated in the Synth category alongside the existing tracked effects in Pitch. Its 1,024-sample pitch-analysis frame is about 21.3 ms at 48 kHz; this is not an end-to-end response or note-accuracy measurement. The effect offers sine/triangle/saw/fixed-square waveforms, Mix, Level, Gate Threshold, Attack, Release, and Portamento, but no variable pulse width, chord tracking, sampled tones, or flagship sound parity. On a Ryzen 9 5950X / GCC 13.3.0 Release build at 48 kHz stereo/128-frame blocks (2,000 warm-up and 5,000 measured calls), isolated Synth CPU was 11.8248% p50 / 15.4065% p95 / 18.9369% p99 / 23.8271% p99.9 / 26.4458% maximum of the 2.667 ms callback deadline; owned memory was 1,024,760 B. This synthetic processor benchmark does not establish live tracking quality or device suitability.

The full stress chain plus signal controls/meters measured 34.6378% p50 / 43.8957% p95 / 49.9198% p99 / 70.7078% p99.9 / 99.4793% maximum and owned 7,563,736 B. The standalone processor and stress chain use synthetic pseudorandom benchmark buffers; these are processor-call measurements, not a device route or guitar-quality measurement. The 56-stage browser/native Play capture passed on HeadlessChrome 151 with maximum absolute error 0.0000250265 and RMS error 0.00000515164; local file decoding and processed Play output capture both passed. `make audio-regression` also passed all five pickup positions and stereo DI at `processors=56`, with finite output under the limiter. However, the full stress chain output RMS was only 1.46e-5 on the bridge pickup and 1.16e-5 on stereo DI; this does not validate musical level or the synth's real-guitar tracking. Device performance, real-guitar tracking quality, listening, and actual round-trip latency remain open.

### Previous Grain Delay / 54-stage build (2026-11-22)

The project-authored Grain Delay owns 895,156 B in its 48 kHz stereo configuration. It has no fixed dry-path latency; wet grains are delayed and windowed. The previous Ryzen 9 5950X / GCC 13.3.0 Release benchmark at 48 kHz stereo/128-frame blocks recorded isolated Grain Delay p50/p95/p99/p99.9/max of 0.3079/0.3600/0.4976/0.8160/1.9407% of the 2.667 ms callback deadline. The earlier 54-stage browser/audio measurements remain historical. Processor-call measurements do not establish live-device load, musical output level, or listening quality.

### Previous 52-stage aggregate benchmark (2026-11-22)

The project-authored four-band feedback-delay Resonator adds no fixed dry-path latency and owns 31,136 B at 48 kHz stereo. The isolated Linux benchmark measured 0.3432% p50 / 0.5318% p95 / 0.6319% p99 / 1.9103% p99.9 / 2.0985% maximum of the 2.667 ms callback deadline. The full 52-effect chain plus signal controls/meters measured 18.1929% p50 / 23.6661% p95 / 27.9240% p99 / 33.2338% p99.9 / 38.1689% maximum and owns 6,538,848 B. This remains the 52-stage run; do not read those aggregate figures as the current 53-stage chain cost.

## Earlier DSP verification (Triple-Double Chorus and 51-stage browser/audio chain, 2026-11-22)

Triple-Double Chorus has no fixed dry-path latency and owns 98,448 B at 48 kHz stereo. Its isolated Linux benchmark measured 0.4631% p50 / 0.4733% p95 / 0.6630% p99 / 1.1963% p99.9 / 1.7423% maximum of the 2.667 ms callback deadline. The 51-effect full chain plus signal controls/meters measured 17.5224% p50 / 19.0832% p95 / 22.5944% p99 / 25.3751% p99.9 / 26.5578% maximum and owns 6,507,712 B. The run used the Release build, Ryzen 9 5950X, GCC 13.3.0, 48 kHz stereo, 128-frame blocks, 2,000 warm-up blocks and 5,000 measured blocks. These are processor-call estimates, not live-device load. The HeadlessChrome 151 Play/native comparison passed with 51 stages, maximum absolute error 0.00000403326703235507 and RMS error 0.0000003046496675773319; browser chain state was 3,898,796 B plus 10,364 B tuner state in the fixed 16 MiB WASM heap. `playOutputCaptured=true`; the browser's 1 ms timer fallback makes per-effect CPU percentages coarse. Offline prerecorded guitar regression also passed for five pickup positions and the stereo Guitar-TECHS DI fixture.

## Multiband Compressor baseline verification (2026-12-02)

The project-authored three-band compressor has zero fixed audio-path latency, 1,736 B native state, 1,732 B active browser/WASM effect memory, and no allocation in `process()`. The November 2026 Fractal FM9-family Blocks Guide, p. 60, documents the MBC crossovers/slope and per-band controls, Auto A/R direction, and block-level Level, Balance, and Bypass Mode. It publishes no MBC Knee Type choice list, numeric per-band ranges/defaults, or block-level ranges/defaults. The project's numeric Knee Width and block-level ranges/defaults/behavior are project-authored; they do not claim Fractal settings or DSP parity. Exact Mark II Turbo firmware applicability and installed firmware are unknown.

`make test-multiband-compressor` passes native checks for transparent defaults, project bounds, +6 dB output gain, stereo balance endpoints, Thru/Mute bypass behavior, crossover/mute behavior, and existing DSP coverage. `make web-test-multiband-compressor` passes on the local Guitar Techs stereo DI: ID45/Dynamics/display46, all-muted RMS/peak 0, Low/Mid/High solo RMS 0.0430037/0.00862635/0.000624969, +6 dB RMS ratio 1.99526238, project Balance endpoint mapping, bypass Thru RMS 0.04702685 and Mute RMS 0, and active effect memory 1,732 B. `make windows-cross-build` passes the MinGW shared-core/offline-renderer and configured benchmark builds.

`make bench-multiband-compressor` measured 20,000 callbacks after 3,000 warm-up callbacks on an AMD Ryzen 9 5950X, Linux Release, 48 kHz stereo, 128 frames (2.6667 ms deadline). Manual-default callback budget share p50/p95/p99/p99.9/max was 0.3409/0.3424/0.5655/0.6139/1.6564%; Auto-transient stress was 0.6514/0.6574/0.8111/0.9769/2.1867%. Both profiles had zero deadline misses and zero process allocations. These host measurements do not predict target-device performance. Crossover defaults/ranges/constraints, output Level −24…+12 dB, Balance L100…R100, Thru/Mute bypass choices, Auto law, 10 ms RMS window, Knee Width, coefficients, and signal behavior are project-authored. Human listening and target-device checks remain open.

### Multiband Compressor External Right per-band detector (2026-12-12)

The optional project-authored External Right route leaves the program signal on Left and uses the synchronized Right signal only as a detector key. It runs that key through the same low/mid/high crossover frequencies and slopes, then feeds each band’s existing Peak or RMS detector from the corresponding key band. The key is not sent to the output. Block Input remains the default; the browser disables the option for mono capture. Peak Limiter ID 95 remains program-driven so external silence cannot bypass output protection. This is a project convention and does not establish a Line 6 hardware bus or Fractal MBC source/routing specification.

The additional detector crossover states increase fixed native effect memory from 1,736 to 2,248 B (+512 B per MBC instance; 2,244 B active state in browser/WASM). Those states are reserved even while Block Input is selected. The route adds no audio buffer, callback allocation, or fixed algorithmic latency; Windows reuses the existing 512 B detector scratch. Browser chain memory is 89,517,116 B for both active-key and silent-key captures, and the normal categorized Dynamics Play path with the local Guitar-TECHS stereo DI reported active-key Left RMS 0.0005861 versus silent-key 0.0045797, confirming that the key changes compression without entering the output. Mono capture disables External Right and falls back to Block Input.

`make -s test-multiband-compressor` passes the native per-frequency low/mid/high key tests, nonmatching-band isolation, stereo-linked gain, key non-leakage, malformed-layout no-op/state preservation, and no-allocation regression. The portable Windows processor test passes CLI parsing/rejection, stereo-only selection, mono rejection, shared-DSP parity, and no callback allocations; it reports a 7,048 B processor object and reuses 512 B of detector scratch. The browser/WASM regression verifies that the selector enables only for stereo and that active and silent key captures reuse the same chain memory.

`make -s bench-multiband-compressor` on an AMD Ryzen 9 5950X Linux Release build used 48 kHz stereo/128-frame callbacks (2.6667 ms budget), 3,000 warm-up and 20,000 measured callbacks per profile. Callback time is percent of one deadline; this processor-call benchmark is not device CPU or end-to-end latency. The table is the later of two same-day paired runs; the first run measured p95 at 1.0969%/1.3905% for Manual Block Input/External Right and 1.3369%/2.0003% for Auto Block Input/External Right. Both runs had zero misses/allocations in every profile. The difference between pairs and the scheduler-sensitive maxima show that these host measurements are approximate, not a constant route overhead.

| Profile | p50 | p95 | p99 | p99.9 | Max | Deadline misses | Process allocations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Manual, Block Input | 0.3312% | 0.5606% | 0.6435% | 0.9109% | 15.2682% | 0/20,000 | 0 |
| Manual, External Right | 0.6045% | 0.9510% | 1.1246% | 1.5188% | 4.1420% | 0/20,000 | 0 |
| Auto transient, Block Input | 0.6563% | 0.9611% | 1.1532% | 1.7614% | 6.2934% | 0/20,000 | 0 |
| Auto transient, External Right | 0.9968% | 1.4959% | 1.9936% | 3.4711% | 12.3648% | 0/20,000 | 0 |

In the later run, External Right measured 0.3904 percentage points above Block Input p95 in Manual mode and 0.5348 points above it in Auto transient mode. The external key's additional crossover work is reflected in those matched profiles, along with shared-host timing variation. All profiles remain below the deadline in both runs. Re-measure on target devices. Human listening, physical Windows endpoint playback, and sustained Android/Linux/Windows timing remain manual.

## Earlier DSP verification (Dimension Chorus, Bit Crusher, Multiband Compressor, and 50-stage browser/audio chain, 2026-11-22)

Swept Filter Delay adds no fixed dry-path latency and owns 768,952 B for its two-second stereo ring. Its project-authored biquad band-pass sweep runs on the delayed wet output after the delay; dry audio passes immediately. The isolated Linux benchmark measured 0.5018% p95 of the 2.667 ms callback deadline at 48 kHz stereo/128 frames. Reverse Delay has no fixed dry-path latency; its rolling reverse output starts after the selected capture interval. Its current stereo state is 1,536,264 B. Dimension Chorus has no fixed dry-path latency and owns 11,712 B at 48 kHz stereo; it measures 0.0555% p50 / 0.0559% p95 / 0.0563% p99 / 0.1995% p99.9 / 0.2622% maximum. Its Version/Mode labels follow the cited manufacturer documentation, while its internal modulation profiles and DSP are project-authored. The Formant Filter is a manual four-band A/E/I/O/U spectral morph (not tracking or automatic humanizer movement); it owns 616 B. The project-authored Harmonic Resonator uses eight band-pass modes at integer multiples of a root frequency; it owns 688 B and measures 0.1939% p50 / 0.1958% p95 / 0.2981% p99 / 0.7988% p99.9 / 1.0819% maximum. Bit Crusher has no fixed algorithmic latency, owns 40 B, and measures 0.0386% p50 / 0.0386% p95 / 0.0390% p99 / 0.1894% p99.9 / 2.0067% maximum. The project-authored Multiband Compressor has no fixed algorithmic latency, owns 584 B, and measures 0.7264% p50 / 0.8059% p95 / 1.1873% p99 / 1.3954% p99.9 / 1.7888% maximum. The full 50-effect chain plus signal controls/meters measures 17.0209% p50 / 21.1431% p95 / 23.6466% p99 / 28.0362% p99.9 / 30.7531% max, with 6,409,264 B owned state. These are processor-call estimates, not measured live-device load. Prior full-chain measurements remain in the historical baseline below.

The current HeadlessChrome 151 mono Play/native comparison enables Auto Swell, Rotary Speaker, Ring Modulator, Rhythmic Slicer, Step Filter, static Notch Filter, manual Formant Filter, Harmonic Resonator, three-band compression, Bit Crusher (8-bit depth, divisor 4, 0.65 wet), Dimension Chorus (Version C, Mode 1, 50% Mix, 0 dB project-authored Level), Reverse Delay, Ducking Delay, Modulated Delay, Filtered Delay, Room and Hall Reverb, Tape Echo, the four-head multi-head route, and compressor/EQ stages in the 50-stage chain. Formant Filter uses vowel position 1.5, Q 6, mix 0.72, and output level −2 dB. Harmonic Resonator uses 220 Hz root, 0.8 s decay, 0.7 brightness, and 0.65 mix. Multiband Compressor uses 500/4,000 Hz crossovers, 12 dB/oct slope, and distinct low/mid/high thresholds, ratios, knees, attacks, releases, levels, Peak/RMS detectors, and mute states. Filtered Delay uses 350 ms Time, 0.25 Feedback/Mix, 120 Hz Low Cut, and 6,000 Hz High Cut. Swept Filter Delay uses a project-authored biquad band-pass sweep on the delayed wet output, with immediate dry audio. Reverse Delay uses 350 ms free Time, 0.25 Feedback, 0.35 Mix, 10 ms Crossfade, Run on, repeat cuts off, Forward Level 0, and Spillover off; the browser/WASM setter also carries tempo mode, division, tempo, cuts, forward level, and spillover. Ducking Delay uses 350 ms Time, 0.25 Feedback/Mix, −30 dB Threshold, 12 dB Attenuation, and 250 ms Release; Modulated Delay uses 350 ms Time, 0.25 Feedback/Mix, 0.8 Hz Rate, 2 ms Sine depth, 180° Spread, and −24 dB trigger threshold. Maximum absolute error was 0.000005093228537589312 and RMS error was 0.00000037695482632659376. The browser Play capture reported `playOutputCaptured=true`; the stage chain owns 3,800,352 B and tuner state is reported separately as 10,364 B inside the fixed 16 MiB WASM heap. The mono fixture centers panned echoes; stereo CLI/core tests verify stereo placement. The browser 1 ms timer fallback makes its live CPU percentage coarse. Older test and benchmark history remains below.

Status: Linux desktop processor-call and owned-memory measurements are recorded below. A browser AudioWorklet also reports per-processor and whole-chain callback load, but HeadlessChrome 151 falls back to a 1 ms timer, so those live browser percentages are coarse. Native hardware round-trip, Windows/Android routes, and sustained live callback measurements remain unverified.

## Fender Tone Master Pro Pedal Shifter mode (2026-11-24)

The software Pedal Shifter mode reuses the existing `PolyPitchShifter` at Pitch index 22. Target/position control only changes the shifter's pitch ratio; it adds no second engine, effect state, buffer, processing stage, or fixed algorithmic latency. The underlying stereo processor owns 494,016 B natively and has nominal 5.333 ms buffering at 48 kHz; the focused browser reports 489,416 B for the effect. Native tests exercise repeated expression updates while allocation counting is active; `process()` remains allocation-free. Repeated identical pitch settings now return early without recalculating the shifter factor.

The refreshed `make bench` direct midpoint case uses `set_expression_position(12, 0.5)` (effective +6 semitones). On AMD Ryzen 9 5950X, Release, 48 kHz stereo, 128-frame blocks (2.667 ms callback), with 2,000 warm-up and 5,000 measured blocks, it measured p50/p95/p99/p99.9/max at **11.1318/14.1837/16.5968/22.5467/70.4258%** of the callback deadline and 494,016 B owned state. In the same run, the ordinary +5-semitone shifter measured 11.2316/14.6498/17.4455/25.0946/37.6191%, so the expression mode's typical audio cost is consistent with the same existing engine and does not establish a CPU reduction. The maximum was a large timing outlier; p50/p95 are processor-call estimates, not live-device results. Expression-message setter time, full-chain load, the browser/Windows runtime, and target-device performance are separate. Fender's guide supplies no CPU, memory, or latency figure for comparison. Existing 5.333 ms buffering consumes part of the provisional ≤20 ms live-transpose budget, before host/device buffering; no electrical round-trip or human listening measurement is claimed.

The provisional targets are ≤15 ms electrical round trip for the dry/basic path and ≤20 ms for an advertised live-transpose configuration, with acceptable chord quality. Measure the actual physical loop through the exact host/interface. Record buffer estimate, algorithm-reported delay, adapter/scheduling delay, and physical round trip separately.

For every processor benchmark, report CPU as `100 × processor_elapsed_time / audio_block_deadline`, not as a vague whole-process CPU percentage. Include processor ID/version, backend, CPU/architecture, compiler/build mode, sample rate, block sizes, channel layout, quality settings, warm-up, number of blocks, median, p95, p99, p99.9 and max; collect timings off the callback or into bounded preallocated telemetry. Report whole-chain callback load separately. Include memory after warm-up and over a sustained run.

Pitch assessment must test −12, −7, −6, −5, −2, −1, 0, +1, +2, +5, +6, +7, +12; 100% wet; low/open/barre/power chords, fast/muted attacks, bends, vibrato, harmonics, slides, decays; clean and driven input; transposer before drive; pitch accuracy, latency, transients, artifacts, dropouts, CPU and memory. Synthetic tests do not replace guitar recordings and human listening.

### Continuous-position and Windows host verification (2026-12-13)

The focused browser/WASM test uses the local Guitar-TECHS DI at 48 kHz stereo / 48,000 frames. Each Play capture starts at the first nonzero source sample. Heel, midpoint, toe, and a live 0→100% software-slider sweep each produce distinct output. A separate 0/50/100% Mix capture confirms the 50% result against the time-aligned wet/dry equation after the first 4,096 frames of shifter startup: RMS error **7.5319e-10**, maximum error **1.49e-8**. The active browser effect state reports **491,500 B**. This verifies browser playback and control wiring; listening remains manual.

The Windows host adds the existing Pitch index 22 processor as a selectable WASAPI route. It accepts target semitones (−24…+24), expression position (0…1), Mix (0…1), and Level (−24…+12 dB), defaults to +12 target / heel / 100% wet / 0 dB, and updates position at callback boundaries through an atomic request. The position can be changed with Left/Right keys in 2% increments. Configuration and pitch-factor changes reuse the existing shifter; no extra audio buffer or callback allocation is added. Its reported algorithm buffering remains **5.333 ms** at 48 kHz; electrical round-trip latency includes additional host/device scheduling and was not measured.

On an AMD Ryzen 9 5950X, x86_64 Linux host, GCC 13.3.0 Release build, 48 kHz stereo / 128-frame (2.667 ms) callbacks, the portable Windows processor route was exercised on 48,000 frames of prerecorded guitar DI. After 300 warm-up callbacks, 5,120 individually timed callbacks measured p50/p95/p99/p99.9/max at **18.886/24.463/27.261/35.047/92.497%** of the callback deadline; the Clean Boost baseline measured **0.056/0.083/0.098/0.571/7.031%**. There were **0/5,120** deadline misses and **0** callback allocations. The configured shifter owns **496,104 B** and the processor object is **9,576 B**. This measures portable processor-call cost under Linux, not a running Windows WASAPI endpoint. `make -s windows-cross-build` separately compiles the Windows host and test executable; physical Windows playback, hardware expression input, human listening, and sustained target-device timing remain open.

## Fender Tone Master Pro Volume Pedal exact heel mute (2026-11-25)

The existing Utility Volume Pedal now targets digital zero at exactly 0% position, following Fender's v1.3.74 release note. The control-endpoint check is computed during parameter updates, outside `Effect::process()`; the callback loop and object layout are unchanged. A fresh `make bench` Release run on an AMD Ryzen 9 5950X measured the normal pedal processor call (48 kHz stereo, 128 frames / 2.667 ms deadline; 2,000 warm-up and 5,000 measured blocks): p50/p95/p99/p99.9/max **0.0041/0.0041/0.0086/0.0094/0.2790%** of the callback budget, **56 B** owned state, and zero fixed algorithmic latency. This measurement is for the existing processor call, not an incremental cost estimate for the off-callback endpoint check. The exact-zero heel and full-toe browser tests use local prerecorded guitar DI; these desktop timings are not target-device guarantees.

## Earlier Linux desktop DSP baseline (before DLY-20, 2026-11-21)

The saved processor rows below are the prior snapshot before DLY-20 and were measured on 2026-11-21 with `make bench` on an AMD Ryzen 9 5950X 16-Core Processor, GCC 13.3.0, Release build, 48 kHz, 128-frame blocks (2.667 ms deadline), 2,000 warm-up blocks, and 5,000 measured blocks per processor. Filtered Delay is the new isolated row for the 44-stage integration; the saved full-chain CPU and memory row remains from the prior 43-effect run. Ducking Delay, Modulated Delay, Reverse Delay, Notch Filter, Step Filter, Rhythmic Slicer, Ring Modulator, Rotary Speaker, Auto Swell, and that prior full-chain row were refreshed for the 43-effect integration; other individual rows preserve earlier same-day readings. The pitch effect is benchmarked in mono and stereo; other processor rows use stereo unless the operation says otherwise. Effect rows reset the same deterministic buffer before timing `Effect::process()`; source-buffer copy and setup are outside that interval. Tail values vary with host scheduling; treat the median/p95 as processor-call estimates, not live audio-route usage.

| Processor / chain | Median % | p95 % | p99 % | p99.9 % | Maximum % | Owned memory bytes |
|---|---:|---:|---:|---:|---:|---:|
| Input gain | 0.0056 | 0.0064 | 0.0064 | 0.0079 | 0.2288 | 40 |
| Output gain | 0.0049 | 0.0053 | 0.0053 | 0.0053 | 0.2097 | 40 |
| Volume pedal | 0.0060 | 0.0064 | 0.0064 | 0.0064 | 0.0064 | 56 |
| High-pass | 0.0371 | 0.0375 | 0.0379 | 0.1751 | 0.2010 | 64 |
| Low-pass | 0.0375 | 0.0379 | 0.0450 | 0.2610 | 0.9777 | 64 |
| Noise gate | 0.0229 | 0.0390 | 0.0409 | 0.0604 | 0.4358 | 64 |
| Auto Swell | 0.0214 | 0.0217 | 0.0319 | 0.0394 | 0.4249 | 1,104 |
| Rotary Speaker | 0.3942 | 0.5175 | 0.5847 | 0.7969 | 1.5863 | 1,208 |
| Ring Modulator (Classic) | 0.0278 | 0.0281 | 0.0446 | 0.0465 | 0.2707 | 840 |
| Ring Modulator (SSB Upper) | 0.6686 | 0.9432 | 1.1449 | 1.2690 | 1.4798 | 840 |
| Ring Modulator (SSB Lower) | 0.6552 | 0.6559 | 1.0103 | 1.1887 | 1.3909 | 840 |
| Rhythmic Slicer | 0.0371 | 0.0521 | 0.0525 | 0.0784 | 0.2891 | 136 |
| Step Filter | 0.1065 | 0.1414 | 0.1459 | 0.3765 | 0.8213 | 1,200 |
| Static Notch Filter | 0.0548 | 0.0825 | 0.0859 | 0.2993 | 0.4463 | 96 |
| Pedal compressor | 0.1185 | 0.1189 | 0.1658 | 0.3364 | 0.3589 | 72 |
| Studio compressor | 0.1087 | 0.1095 | 0.1444 | 0.3244 | 0.7459 | 64 |
| Wah | 0.0540 | 0.0548 | 0.0630 | 0.2580 | 0.2764 | 104 |
| Envelope wah | 0.1305 | 0.1313 | 0.1459 | 0.3533 | 0.3866 | 616 |
| Clean boost | 0.0056 | 0.0060 | 0.0101 | 0.0116 | 0.0206 | 48 |
| Transparent overdrive | 0.0214 | 0.0217 | 0.0364 | 0.0420 | 0.2677 | 64 |
| Mid-focused overdrive | 0.0371 | 0.0551 | 0.0589 | 0.3154 | 0.8265 | 104 |
| High-gain distortion | 0.0386 | 0.0619 | 0.0641 | 0.2205 | 0.7328 | 136 |
| Round fuzz | 0.0319 | 0.0323 | 0.0323 | 0.2231 | 0.2419 | 64 |
| Soft drive | 0.1444 | 0.1448 | 0.2378 | 0.4905 | 0.8805 | 16 |
| Tremolo | 0.0720 | 0.0724 | 0.0743 | 0.5599 | 0.7947 | 96 |
| Chorus | 0.0544 | 0.0548 | 0.0555 | 0.2449 | 0.3319 | 12,448 |
| Flanger | 0.0638 | 0.0649 | 0.1005 | 0.2592 | 0.3570 | 4,792 |
| Phaser | 0.0821 | 0.0825 | 0.1230 | 0.2816 | 0.3431 | 280 |
| Vibrato | 0.0525 | 0.0529 | 0.0724 | 0.2415 | 0.2704 | 1,696 |
| Three-band parametric EQ | 0.0656 | 0.0926 | 0.1046 | 0.2974 | 0.4084 | 160 |
| Five-band parametric EQ | 0.0998 | 0.1005 | 0.2104 | 0.4301 | 0.6533 | 680 |
| Delay, normal (2 s stereo allocation) | 0.1103 | 0.1155 | 0.2153 | 0.3465 | 0.7313 | 768,720 |
| Room Reverb (large, 1.2 s decay) | 0.1736 | 0.1796 | 0.3225 | 0.4706 | 0.5430 | 115,688 |
| Hall Reverb (3.2 s decay) | 0.2213 | 0.2246 | 0.3750 | 0.4538 | 0.7462 | 193,748 |
| Delay, BBD Classic mono | 0.0814 | 0.0821 | 0.1140 | 0.2801 | 0.3124 | 384,820 |
| Delay, BBD Mod mono | 0.0803 | 0.0814 | 0.1320 | 0.2895 | 0.3116 | 384,820 |
| Delay, BBD Classic stereo | 0.1305 | 0.1350 | 0.2449 | 0.3499 | 0.3671 | 768,824 |
| Delay, BBD Mod stereo | 0.1309 | 0.1354 | 0.2640 | 0.4298 | 0.5550 | 768,824 |
| Delay, Tape mono | 0.1658 | 0.1699 | 0.1714 | 0.3806 | 0.5442 | 384,716 |
| Delay, Tape stereo | 0.2614 | 0.2771 | 0.2794 | 0.5194 | 0.6420 | 768,720 |
| Delay, ping-pong (2 s stereo allocation) | 0.1399 | 0.2599 | 0.3105 | 0.6236 | 1.1629 | 768,720 |
| Delay, independent dual mono (two 2 s lines) | 0.1185 | 0.1196 | 0.1958 | 0.4324 | 0.8040 | 768,720 |
| Delay, independent dual stereo (two 2 s lines) | 0.1395 | 0.1470 | 0.1496 | 0.4032 | 0.4916 | 768,720 |
| Delay, four-tap mono (2 s ring) | 0.1493 | 0.1515 | 0.1519 | 0.3705 | 0.7676 | 384,716 |
| Delay, four-tap stereo (2 s ring) | 0.2134 | 0.2171 | 0.2231 | 0.4834 | 0.5292 | 768,720 |
| Poly pitch shifter, mono | 5.6619 | 6.8222 | 7.5197 | 9.6858 | 13.4340 | 311,056 |
| Poly pitch shifter, stereo | 13.1989 | 13.6684 | 16.0325 | 19.8782 | 22.8201 | 494,016 |
| Peak limiter | 0.0206 | 0.0338 | 0.0375 | 0.0450 | 0.3334 | 32 |
| Signal controls (input + dry/wet) | 0.0019 | 0.0019 | 0.0019 | 0.0019 | 0.0019 | 80 |
| Input + output meters | 0.0176 | 0.0180 | 0.0180 | 0.0180 | 0.2179 | 72 |
| Stereo → mono (average) | 0.0015 | 0.0019 | 0.0019 | 0.0019 | 0.0045 | 0 |
| Stereo → mono (equal-power) | 0.0015 | 0.0019 | 0.0019 | 0.0019 | 0.0019 | 0 |
| Mono → stereo | 0.0023 | 0.0026 | 0.0026 | 0.0045 | 0.2104 | 0 |
| Parallel split (copy to two branches) | 0.0030 | 0.0030 | 0.0060 | 0.0064 | 0.0176 | 0 |
| Parallel mix (dry + two branches) | 0.0064 | 0.0064 | 0.0064 | 0.0064 | 0.2216 | 112 |
| Chromatic tuner monitor | 0.0101 | 0.5014 | 0.6893 | 0.7812 | 0.8629 | 10,400 |
| Optical compressor | 0.1534 | 0.1545 | 0.1857 | 0.3623 | 0.9210 | 232 |
| FET compressor | 0.1035 | 0.1043 | 0.1043 | 0.3416 | 0.4163 | 72 |
| Guitar graphic EQ (7-band) | 0.1324 | 0.1328 | 0.2187 | 0.3341 | 0.4875 | 304 |
| Bass graphic EQ (7-band) | 0.1305 | 0.1316 | 0.1317 | 0.3274 | 0.4279 | 304 |
| Shelf/tilt EQ | 0.0405 | 0.0409 | 0.0409 | 0.2141 | 0.2472 | 96 |
| Delay, multi-head (four heads, 110 ms spacing) | 0.2040 | 0.2134 | 0.4077 | 0.6101 | 1.1149 | 768,720 |
| Reverse Delay, stereo (2 s maximum) | 0.0420 | 0.0600 | 0.1403 | 0.2918 | 0.4601 | 1,536,160 |
| Ducking Delay, stereo (2 s maximum) | 0.0986 | 0.0990 | 0.1013 | 0.3818 | 0.6604 | 768,184 |
| Modulated Delay, stereo (2 s maximum) | 0.2663 | 0.2963 | 0.3210 | 0.5445 | 0.9570 | 768,216 |
| Filtered Delay, stereo (2 s maximum) | — | 0.1200 | — | — | — | 768,832 |
| Full 42-effect chain at DLY-10 checkpoint + controls + meters | 16.1900 | 20.5858 | 24.1638 | 32.9570 | 87.9204 | 4,101,784 |
| Full 43-effect chain + controls + meters | 16.2747 | 21.7457 | 27.6349 | 33.5364 | 131.2431 | 4,870,000 |
| Full 44-effect chain + controls + meters | 16.4300 | 20.5149 | 23.6335 | 29.7180 | 30.8194 | 5,638,904 |

The effect sequence is Input Gain → Volume Pedal → High-pass → Low-pass → Noise Gate → Pedal Compressor → Studio Compressor → Wah → Envelope Wah → Clean Boost → Transparent Overdrive → Mid-focused Overdrive → High-gain Distortion → Round Fuzz → Soft Drive → Tremolo → Chorus → Flanger → Phaser → Vibrato → Parametric EQ → Delay → Poly Pitch Shifter → Optical Compressor → FET Compressor → Guitar Graphic EQ → Bass Graphic EQ → Shelf/Tilt EQ → Room Reverb → Hall Reverb → Plate Reverb → Spring Reverb → Auto Swell → Rotary Speaker → Ring Modulator → Rhythmic Slicer → Step Filter → Static Notch Filter → Reverse Delay → Ducking Delay → Modulated Delay → Filtered Delay → Swept Filter Delay → Formant Filter → Harmonic Resonator → Multiband Compressor → Bit Crusher → Dimension Chorus → Triple-Double Chorus → Four-band Resonator → Output Gain → Peak Limiter. Input mute and the input meter run before that sequence; the output meter and global dry/wet crossfade run after it. The tuner independently analyzes the original input and its optional mute stage runs after the output limiter; it is not included in the full-chain row. Effect timing includes processor calls, both meter passes and their status reads, and signal-control/copy work. Utility rows include their validation and sample work. The tuner monitor uses 10,400 B; its 1,024-sample window is 85.3 ms at 48 kHz, so its periodic analysis batches make tail percentiles higher than its median. This is pitch-display response, not signal-path latency. Memory estimates include processor objects and directly owned buffers, but exclude caller buffers, allocator metadata, input/output scratch buffers, UI, and backend/runtime overhead.

Historical context: the 38-stage snapshot and the 39-, 40-, and 41-stage checkpoints below are older runs. The 44-stage benchmark row is the prior pre-DLY-20 full-chain measurement; the 45-stage row predates Formant Filter; the 46-stage run predates Harmonic Resonator; the 47-stage run predates Multiband Compressor. The older 49-stage results are an earlier checkpoint; current 52-stage results are reported at the top.

The pitch shifter uses a 2,048-sample analysis window, 128-frame processing block, and 64-frame hop. It reports 256 samples (5.333 ms at 48 kHz) of buffered latency; an impulse regression bounds the observed output onset and peak around this delay. A fresh `make bench` run gives the 38-effect stereo chain 18.4332% p50 / 23.6950% p95 and 1,795,936 B; its 62.2003% maximum reflects host scheduling outliers. Rhythmic Slicer adds no fixed latency and uses 0.0382% / 0.0529% p50/p95 with 136 B state. Ring Modulator uses 0.0266% / 0.0270% with 72 B; Rotary Speaker uses 0.3942% / 0.5175% with 1,208 B; Auto Swell uses 0.0214% / 0.0217% with 1,104 B. Room, Hall, Plate, and Spring Reverb also add no fixed dry-path latency. The local prerecorded regression passed across five clean pickup-position samples and a 72.5-second stereo DI excerpt through all 38 effects, with Tape Echo and multi-head routing in separate passes. HeadlessChrome 151 passed the Rhythmic Slicer + Auto Swell + Rotary Speaker + Ring Modulator + Room + Hall + Plate Reverb + Tape + four-head Play/native comparison at 0.000515713 maximum absolute error and 0.0000248161 RMS error. Windows runtime, Android device performance, actual interface latency, and human listening remain unverified. Maximum benchmark values include host scheduling noise; measure device routes separately.
# Manual Through-Zero Flanger checkpoint

The project-authored manual through-zero flanger delays both dry and wet paths. At 48 kHz, the declared maximum path latency is 384 frames with the browser's default 8 ms maximum-time setting, or 960 frames when configured to the supported 20 ms maximum. The chain does not yet compensate this time-varying latency at the host/graph level.

The browser/WASM implementation reserves delay-vector capacity for the fixed 20 ms limit. Source layout gives 15,392 bytes for the two stereo delay vectors and an expected wasm32 `memory_bytes()` value of 15,544 bytes. These are source-derived estimates, not a runtime allocation measurement. The browser fixed heap was raised to 24 MiB with growth disabled after the 20 MiB build failed during the browser test; the 24 MiB browser test passes.

Native, CLI, prerecorded-input stability, and browser smoke checks pass. The browser Play smoke produced a finite signal (peak 0.1059155; 47,813 active samples) on a locally generated guitar fixture. Five EGFxSet mono pickup-position renders completed with the effect enabled, but their output levels were very quiet (peak range 0.00003294–0.00006639). These results establish processing and numeric stability only. No isolated CPU measurement, hardware latency measurement, human listening result, or Fractal device/DSP parity is established.

## Fender Tone Master Pro Virtual Capo Mix (2026-11-25)

The project-authored Mix control reuses the existing `PolyPitchShifter` at Pitch picker index 22. Mix ranges from 0–100%, defaults to 100% shifted, and blends the shifted signal with the original input. Because the wet engine has a 256-frame nominal delay, the dry path uses one fixed 256-frame stereo history ring. This adds 2,048 B of ring storage and 2,064 B of total native stereo state after object alignment (494,016 B before Mix; 496,080 B with Mix). It adds no further fixed latency, no second shifter, and no process-time allocation. The mono state was not remeasured.

`make test` passed 115/115 CTest cases and 11/11 fixture-safety checks. `make web-build`, the focused `make web-test-fender-pedal-shifter` local Guitar-TECHS DI Play test at 0/50/100% Mix, and `make windows-cross-build` passed. The 50% browser output matched the captured wet/dry mean to 1.51e−9 RMS error and 7.45e−9 maximum error. The full `make web-browser-test` passed after its page deadline was raised to 180 seconds; browser/native comparison across 78 optional stages reported 3.4009653e−6 maximum absolute error and 5.8804948e−7 RMS error.

On AMD Ryzen 9 5950X Release at 48 kHz stereo, 128-frame callbacks (2.667 ms), 3,000 warm-up and 20,000 measured callbacks, full-wet CPU load was p50/p95/p99/p99.9/max 10.339/13.341/16.002/19.865/38.989%; 50% Mix was 10.597/13.989/17.349/21.551/35.216% of callback budget. Mix adds dry-ring reads/writes and output blending; these values measure the full processor, not the incremental Mix-only cost. They are desktop processor-call timings and do not predict Android/tablet performance. Nominal algorithm latency remains 256 frames / 5.333 ms at 48 kHz. Human listening and hardware/device checks remain open; Fender's measured latency, DSP, and sound parity are unknown.

## Current checkpoint: Stadium Shuffling Looper capacity (2026-11-25)

The existing categorized Shuffling Looper keeps a 4 s default and now supports user-selected capacity up to 60 s mono / 30 s stereo at 48 kHz. Maximum-capacity playback was benchmarked after recording a full-duration loop, with 16 slices, 32 sequence steps, active pitch/reverse/repeat/shuffle probabilities, smoothing, sequence drift, and low/high cuts. On an AMD Ryzen 9 5950X Release build, 48 kHz mono/stereo and 128-frame callbacks (2.667 ms deadline), 5,000 measured callbacks plus 1,000 warm-up callbacks yielded:

| Capacity | Effect state | Sample storage | Transition peak (old + replacement) | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 60 s mono | 11,521,440 B | 11,520,000 B | 12,288,000 B | 0.0881% | 0.1444% | 0.1519% | 0.3559% | 0.4920% | 0/5,000 |
| 30 s stereo | 11,521,440 B | 11,520,000 B | 13,056,000 B | 0.1245% | 0.1256% | 0.2070% | 0.3836% | 0.4436% | 0/5,000 |

The transition sample-storage cap is 16 MiB. `process()` performs no allocation and the looper adds no fixed dry-path latency. The UI keeps 4 s as its default, reports actual accepted/clamped capacity, rejects unsafe truncation/allocation requests, and only resizes after source playback is stopped. Native tests cover limits and transition peaks; browser/WASM playback tests use the local prerecorded guitar fixture; the Windows MinGW cross-build passes. These isolated Linux desktop timings do not predict target-device behavior. Human listening, hardware timing, and live-device checks remain open.

## XRecer XR1-inspired Shuffling Looper beat scheduler (2026-11-25)

The XR1 FAQ says its Quantize aligns recording start and end to a selected beat, but gives no subdivisions, default, tempo-change policy, or firmware-specific controls. TabletFX therefore adds a project-authored Off/Beat selector to the categorized Shuffling Looper. Beat mode uses quarter-note boundaries, a project tempo of 40–300 BPM (120 BPM default), and latches tempo when recording is armed. Waiting for the start/stop edge does not interrupt live input monitoring or add fixed audio-path latency. The scheduler uses constant-size state and allocates nothing from `process()`. At 120 BPM, one beat is 24,000 frames at 48 kHz; requested capture capacity must fit a whole beat within the existing accepted buffer.

On an AMD Ryzen 9 5950X Release build at 48 kHz, 128-frame callbacks (2.667 ms), 1,000 warm-up and 5,000 measured callbacks per profile, the fixed scheduler state is 1,488 B. Maximum-profile effect memory is 11,521,488 B, including 11,520,000 B of sample storage; the old-plus-replacement transition peaks remain 12,288,000 B mono and 13,056,000 B stereo, below the 16 MiB transition cap.

| Channel/profile | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mono, quantize Off | 0.0803% | 0.1298% | 0.1759% | 0.3945% | 1.5919% | 0/5,000 |
| Mono, Beat | 0.0836% | 0.1346% | 0.1455% | 0.4234% | 1.5240% | 0/5,000 |
| Stereo, quantize Off | 0.1376% | 0.1391% | 0.2344% | 0.6402% | 2.0322% | 0/5,000 |
| Stereo, Beat | 0.1406% | 0.2276% | 0.2591% | 1.9227% | 2.4706% | 0/5,000 |

`make test`, `make web-build`, `make web-browser-test`, `make windows-cross-build`, and `make bench-shuffling-looper` pass. Browser playback uses the repository's local prerecorded guitar DI. These isolated Linux processor-call timings do not predict Android/tablet load or XR1 performance. Manual listening, target-device timing, and physical footswitch checks remain open; no XR1 DSP/settings/sound parity is claimed.

## Tone Master Pro Studio Delay Envelope pan-mode mapping (2026-11-25)

The existing categorized Stereo Panner now exposes an `Envelope` option that follows input strength and reduces the sine-pan excursion on louder passages. This maps the Tone Master Pro Model Guide v1.1.100 / Rev. A's Studio Delay Envelope Pan Mode description, but remains a standalone project panner; it is not a Studio Delay block, does not pan only wet repeats, and does not claim Fender DSP or sound parity.

`make test` passed documentation validation, 11/11 audio-fixture safety checks, and 117/117 CTest cases, including Envelope response, finite output, fixed state, and no allocation in `process()`. `make web-test-stereo-panner` passed HeadlessChrome 151 WASM playback capture from the local prerecorded stereo Guitar-TECHS DI; measured output peak was 0.242084, L/R difference RMS 0.039952, and the selected mode was Envelope. `make windows-cross-build` passed the MinGW core and offline renderer build.

The isolated Release benchmark used a synthetic stereo guitar-like signal, 3,000 warm-up and 20,000 measured 128-frame callbacks at 48 kHz, on an AMD Ryzen 9 5950X. The callback deadline is 2,666.667 μs. The effect object owns 120 B, allocates nothing during processing, and adds zero algorithmic latency. Percentages are elapsed effect-call time as a share of one callback deadline:

| Mode | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Sine | 0.373% | 0.474% | 0.587% | 0.807% | 4.954% | 0/20,000 |
| Envelope | 0.355% | 0.437% | 0.540% | 0.837% | 5.084% | 0/20,000 |

These are isolated desktop estimates, not tablet/Android performance. A prior broad `make web-browser-test` run passed panner playback but exceeded the tuner startup-plus-detection limit at 398.59 ms. On 2026-12-24, `make -s web-browser-test` passes with valid A4 in 210.155 ms; the focused panner browser test also passes. Human listening and live-device timing remain open.
## Initial Manual Through-Zero Flanger checkpoint (2026-11-23)

The project-authored manual through-zero flanger initially delayed both dry and wet paths. At 48 kHz, the declared maximum path latency was 384 frames with the browser 8 ms maximum-time setting or 960 frames at the supported 20 ms maximum. Host/graph compensation was not implemented.

The browser/WASM implementation reserved fixed 20 ms delay vectors. The first checkpoint estimated the 15,392 bytes of ring storage and 15,544-byte wasm32 state from source, rather than a runtime measurement. That estimate predates the Off/Auto/Manual controls and should not be used for the current processor size.

## Current Through-Zero Flanger Off/Auto/Manual checkpoint (2026-11-26)

At 48 kHz stereo the current native processor owns 15,664 B, including two fixed delay rings reserved for 20 ms. Construction allocates the rings; process() performs no heap allocation. Off leaves dry immediate and still delays the wet tap; Auto and Manual delay both paths. The maximum configured wet-path delay is 384 frames at the default 8 ms range and 960 frames at 20 ms. Host/graph latency compensation is not implemented.

On AMD Ryzen 9 5950X Release with 48 kHz stereo/128-frame callbacks (2.667 ms deadline; 2,000 warm-up and 5,000 measured callbacks), Manual mode measured p50/p95/p99/p99.9/max callback use of 0.1219/0.1223/0.1766/0.4208/1.2222%. Auto sine at 1 Hz and full depth measured 0.2321/0.2880/0.3578/0.5813/0.9372%. The Auto path adds 0.1102 percentage points at p50 and 0.1812 points at p99 versus Manual. This is isolated desktop processor timing, not a complete chain, Windows/Android device, or live-route guarantee.

The focused HeadlessChrome 151 browser/WASM Play test used local prerecorded Guitar-TECHS direct-input guitar, 48 kHz stereo and 48,000 frames. The effect remains in Modulation at index 81 with no extra stage. Auto vs Manual output RMS difference was 0.0370055 and Auto vs Off was 0.0314842; Auto peak was 0.165524, with 95,795 samples above 1e−6. `make web-test-fractal-tzf-auto` and `make windows-cross-build` pass, including all 117 CTest cases and the existing browser/native chain comparison. Listening, hardware behavior, firmware-specific comparison, and target-device timing remain manual.

## Fender Tone Master Pro Flanger Tap Division (2026-11-26)

Tempo sync extends the existing Flanger stage and does not add an effect slot, audio buffer, or fixed dry-path latency. The rate from BPM/division is calculated when parameters change, outside `process()`; the callback retains the existing flanger modulation path and performs no heap allocation. Native state is 4,832 B; browser/WASM effect state is 4,796 B.

The sync-specific benchmark profile uses quarter-note division at 120 BPM, 48 kHz stereo, 128-frame callbacks, and a 2.667 ms callback deadline on an AMD Ryzen 9 5950X Release build. It runs 2,000 warm-up and 5,000 measured callbacks. Percentages show elapsed processor-call time as a share of one callback deadline:

| Mode | p50 | p95 | p99 | p99.9 | Max | State | Fixed latency | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Quarter-note sync, 120 BPM | 0.0533% | 0.0795% | 0.0829% | 0.4763% | 2.3255% | 4,832 B | 0 frames | 0/5,000 |

`make test-fender-flanger-tap-division`, `make web-test-fender-flanger-tap-division`, `make windows-cross-build`, and `make bench` pass. Browser Play uses the local prerecorded stereo Guitar-TECHS DI. This isolated desktop processor-call timing does not predict Android/tablet load. Manual listening, physical Tone Master Pro comparison, and target-device timing remain open; no Fender DSP, settings, or sound parity is claimed.

## Fender Tone Master Pro Phaser 90 Tap Division (2026-11-26)

Tempo sync reuses the existing Phaser LFO and adds no effect stage, buffer, or fixed dry-path latency. BPM/division is converted to an LFO rate when parameters change, outside the audio callback. Native processor state remains 288 B (276 B for the browser/WASM effect state), and `process()` performs no heap allocation.

The sync benchmark uses quarter-note division at 120 BPM, 48 kHz stereo, 128-frame callbacks, and a 2.667 ms callback deadline on AMD Ryzen 9 5950X Release. It runs 2,000 warm-up and 5,000 measured callbacks. Percentages show processor-call time as a share of one callback deadline:

| Mode | p50 | p95 | p99 | p99.9 | Max | State | Fixed latency | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Quarter-note sync, 120 BPM | 0.0679% | 0.0990% | 0.1031% | 0.4144% | 1.5439% | 288 B | 0 frames | 0/5,000 |

`make test-fender-phaser-90-tap-division`, `make web-test-fender-phaser-90-tap-division`, `make windows-cross-build`, and `make bench` pass. Browser Play uses the local prerecorded stereo Guitar-TECHS DI. These isolated desktop timings do not predict Android/tablet performance. Manual listening, physical Tone Master Pro comparison, and target-device timing remain open; no Fender DSP, settings, or sound parity is claimed.

## Phaser stage-count and stereo control measurements (2026-11-27)

The project Phaser now allocates a fixed 12-stage all-pass bank, including when the selected count is lower. Expanding capacity from eight to twelve stages adds 64 B of `StageState` storage across two channels. Current object memory is 360 B native and 344 B browser/WASM; its dry path remains immediate, and `process()` allocates nothing. The HeadRush-inspired Stereo On/Off choice changes LFO phase linkage only and adds no delay buffer. These are project costs, not manufacturer DSP figures.

`make bench-headrush-phaser-stereo` measured 20,000 warm-up-excluded stereo callbacks per profile on AMD Ryzen 9 5950X Release: 48 kHz, 128 frames, 2.667 ms callback budget. Percentages are the entire Phaser processor-call duration divided by that callback budget.

| Project profile | p50 | p95 | p99 | p99.9 | Max | Native state | Fixed latency | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 stages, Stereo On | 0.072% | 0.089% | 0.108% | 0.296% | 0.787% | 360 B | 0 frames | 0/20,000 |
| 6 stages, Stereo On | 0.099% | 0.123% | 0.149% | 0.321% | 1.033% | 360 B | 0 frames | 0/20,000 |
| 8 stages, Stereo On | 0.127% | 0.159% | 0.186% | 0.596% | 1.688% | 360 B | 0 frames | 0/20,000 |
| 10 stages, Stereo On | 0.157% | 0.158% | 0.217% | 0.572% | 2.138% | 360 B | 0 frames | 0/20,000 |
| 12 stages, Stereo On | 0.192% | 0.192% | 0.245% | 0.464% | 8.231% | 360 B | 0 frames | 0/20,000 |
| 6 stages, Stereo Off | 0.099% | 0.099% | 0.148% | 0.662% | 1.337% | 360 B | 0 frames | 0/20,000 |

The 12-stage maximum is an OS scheduling outlier; measured callback execution remained below the 2.667 ms budget. `make web-test-fender-phaser-90-tap-division` passed native coverage, all 123 CTest cases, local prerecorded guitar Play in the categorized Modulation Phaser, and browser/native comparison. The 4/12-stage Play output RMS difference was 0.085007. `make windows-cross-build` passed. Human/device listening and target-device timing remain open; desktop processor-call timing is not a tablet performance guarantee.

## Fender Tone Master Pro Tremolo LFO Clip (2026-11-26)

LFO clipping is applied to the existing normalized oscillator value before tremolo gain is calculated. Zero percent bypasses the clipping math and preserves the previous output exactly. At nonzero amounts, the project maps the selected percentage to a symmetric threshold from 1.0 to 0.5, clamps the bipolar LFO, and normalizes it back to its full range. The clip amount is prepared once per `process()` call; the callback uses no extra buffer, fixed latency, or heap allocation. Native state is 96 B; the browser/WASM effect state is 84 B.

The benchmark measures 100% clip on a sine LFO at the default 5 Hz/50% depth, 48 kHz stereo, and 128-frame callbacks on AMD Ryzen 9 5950X Release. The callback deadline is 2.667 ms; 2,000 warm-up and 5,000 measured callbacks are used. Percentages are processor-call time relative to one callback deadline:

| Mode | p50 | p95 | p99 | p99.9 | Max | Native state | Fixed latency | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Full LFO Clip | 0.0743% | 0.0750% | 0.0765% | 0.5374% | 2.0974% | 96 B | 0 frames | 0/5,000 |

The unmodified tremolo benchmark in the same run measured p50/p95/p99/p99.9/max 0.0645/0.0803/0.0806/0.5798/1.8045%, also with 96 B state. `make test-fender-tremolo-lfo-clip`, `make web-test-fender-tremolo-lfo-clip`, `make windows-cross-build`, and `make bench` pass. Browser Play uses local prerecorded stereo guitar DI. These isolated desktop timings do not predict Android/tablet load. Manual listening and target-device timing remain open; the project curve is not Fender DSP parity.

## Fender Tone Master Pro Standard Tremolo control coverage (2026-12-02)

Tone Master Pro Model Guide v1.1.100 / Rev. A, printed p. 34, names Rate, Intensity, Tap Division, Duty Cycle, Shape, and LFO Clip. The guide publishes no numeric bounds/defaults, waveform curves, clip law, or control interactions. TabletFX exposes the corresponding project-authored controls on Modulation Tremolo ID 15: Shape 0–100% (50% neutral; Sine/Triangle only), Duty 5–95% (50% default; Square only), 11 beat divisions (quarter-note default), and LFO Clip 0–100% (0% default). Shape bends a normalized LFO curve; clipping moves a symmetric threshold from full peak to half peak and renormalizes. These choices are not Fender control or sound parity. Step Tremolo is a separate effect at ID 97.

`make web-test-fender-tremolo-controls` passes native checks and Headless Chrome Play using the local prerecorded stereo guitar-DI fixture. It verifies the categorized Modulation row, neutral defaults, rate/tap mapping, distinct Shape/Clip/Duty output, reset repeatability, exact bypass, 136 B active browser effect storage, and 0 added fixed frames. Native `make test` and `make windows-cross-build` also pass; the native allocation test confirms no process-time allocation. The native object is 160 B.

`make bench-fractal-tremolo-ducking` on AMD Ryzen 9 5950X Release used 48 kHz stereo, 128-frame callbacks, and a 2.6667 ms deadline. Values are isolated processor-call time as a percentage of that deadline:

| Profile | p50 | p95 | p99 | p99.9 | Max |
| --- | ---: | ---: | ---: | ---: | ---: |
| Off | 0.0626% | 0.0705% | 0.0709% | 0.2689% | 1.5964% |
| Sine LFO Clip 0% | 0.0623% | 0.0627% | 0.0754% | 0.2737% | 0.8209% |
| LFO Clip 100% | 0.0675% | 0.0679% | 0.0780% | 0.3060% | 0.8798% |
| Square Duty Cycle 50% | 0.0161% | 0.0169% | 0.0173% | 0.0379% | 0.3716% |
| Square Duty Cycle 95% | 0.0165% | 0.0165% | 0.0169% | 0.0401% | 0.8749% |
| Sine Shape 50% | 0.0623% | 0.0626% | 0.0627% | 0.2707% | 0.8352% |
| Sine Shape 0% | 0.0855% | 0.0859% | 0.0863% | 0.3079% | 0.7733% |
| Sine Shape 100% | 0.0855% | 0.0859% | 0.0863% | 0.2925% | 0.8130% |

The highest measured maximum was 1.5964% of the desktop callback deadline. These are processor-call measurements on one desktop CPU, not Android/Linux/Windows target-device predictions. Human listening, hardware comparison, installed firmware, and target-device timing remain open.

## Fractal FM9-family Surround Delay (2026-11-26)

The isolated benchmark uses an AMD Ryzen 9 5950X Release build, 48 kHz, stereo, 128-frame callbacks (2.667 ms deadline), 3,000 warm-up callbacks and 20,000 measured callbacks. The processor grows delay history only during parameter updates, not in `process()`. Default stereo owns 144,168 B natively; the browser/WASM smoke reports 144,124 B. The project caps each selected delay at four seconds; maximum-time stereo owns 1,536,168 B at 48 kHz. Dry audio has no fixed algorithmic latency; wet echoes follow their selected time.

| Profile | p50 | p95 | p99 | p99.9 | Max | Native state | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Default stereo | 0.0649% | 0.0803% | 0.0979% | 0.2606% | 1.4629% | 144,168 B | 0/20,000 |
| Short, rotating, high-feedback stereo | 0.0641% | 0.0668% | 0.0694% | 0.2445% | 1.0065% | 9,768 B | 0/20,000 |
| Maximum-time / ratio stereo | 0.1324% | 0.1537% | 0.1609% | 0.3559% | 0.4740% | 1,536,168 B | 0/20,000 |
| Default mono | 0.0244% | 0.0315% | 0.0323% | 0.0435% | 0.2385% | 144,168 B | 0/20,000 |

`make test`, `make web-test`, `make windows-cross-build`, and `make bench` pass. These are isolated processor-call measurements, not total-chain or device latency; the new effect's native/WASM parity remains untested because the offline CLI does not expose it. Manual listening and target-device timing remain open.

## Fractal FM9-family Surround Delay Global Mix follow-up (2026-11-27)

At 48 kHz stereo the project Global Mix switch and offset add 8 B to native state (144,176 B) and browser/WASM state (144,132 B) without enlarging the 144,000 B default delay ring. The processor makes no heap allocations during `process()`. The dry path has no added fixed algorithmic latency; the wet path follows the selected delay time. Manufacturer Global Mix eligibility is documented for Delay, but the equation is not; this local additive offset is not Fractal parity.

The isolated Release benchmark ran on AMD Ryzen 9 5950X at 48 kHz, stereo, 128-frame callbacks (2.6667 ms deadline), with 3,000 warm-up and 20,000 measured callbacks. Values are isolated processor-call time as a percentage of one callback deadline:

| Profile | p50 | p95 | p99 | p99.9 | Max | Native state | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Default stereo | 0.0713% | 0.0761% | 0.0803% | 0.3034% | 0.9825% | 144,176 B | 0/20,000 |
| +20 pp stored, opt-in Off | 0.0713% | 0.0765% | 0.0814% | 0.2805% | 26.8556% | 144,176 B | 0/20,000 |
| +20 pp enabled | 0.0709% | 0.0885% | 0.1118% | 0.2625% | 1.0260% | 144,176 B | 0/20,000 |
| Short rotating, high-feedback stereo | 0.0709% | 0.0761% | 0.1155% | 0.3506% | 4.1079% | 9,776 B | 0/20,000 |
| Maximum-time/ratio stereo | 0.1519% | 0.1763% | 0.3116% | 0.4755% | 5.4718% | 1,536,176 B | 0/20,000 |
| Default mono | 0.0263% | 0.0349% | 0.0465% | 0.2239% | 0.7609% | 144,176 B | 0/20,000 |

All measured calls stayed below the deadline. The 26.8556% disabled-offset maximum is an isolated scheduling outlier and remains well below 100%. This does not predict tablet or full-chain load. The focused native, local prerecorded guitar browser/WASM, Windows MinGW, and benchmark checks pass; physical listening and target-device measurements remain manual.

## Fender Tone Master Pro Memory Delay (2026-11-26)

At 48 kHz stereo, the project allocates 768,272 B of native effect state, including 768,024 B for the two-second delay ring; the browser/WASM effect reports 768,236 B. The added stereo-time state is fixed object data; `process()` performs no heap allocations and needs no extra ring. The direct dry path has zero fixed algorithmic latency; repeats use the selected delay time. This is project memory and timing, not Fender hardware specifications.

The isolated benchmark uses AMD Ryzen 9 5950X Release, 48 kHz stereo, 128-frame callbacks (2.667 ms deadline), 3,000 warm-up and 20,000 measured callbacks. CPU percentages are processor-call time relative to one callback deadline:

| Profile | p50 | p95 | p99 | Max | Native state | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Default Chorus | 0.221% | 0.222% | 0.284% | 1.474% | 768,272 B | 0/20,000 |
| Gain + Grit Chorus | 0.231% | 0.235% | 0.299% | 0.600% | 768,272 B | 0/20,000 |
| Gain + Grit Vibrato | 0.231% | 0.294% | 0.324% | 1.014% | 768,272 B | 0/20,000 |
| Linked stereo timing | 0.231% | 0.235% | 0.297% | 2.219% | 768,272 B | 0/20,000 |
| Independent stereo timing | 0.231% | 0.235% | 0.310% | 1.092% | 768,272 B | 0/20,000 |

The browser/WASM local prerecorded Guitar-TECHS stereo DI test measured 768,236 B and passed three audible Play captures with distinct input, Chorus/Vibrato, and independent-right timing responses. Native regression confirms linked and independent settings produce identical left-channel output for identical stereo input while the right output changes. `make test` passes 130 CTests and 13 fixture-safety checks; the full browser/native run, Windows MinGW core/offline build, and five-profile benchmark pass. These isolated desktop timings do not predict tablet performance. Human listening and target-device measurements remain open.

## Fender Tone Master Pro Modulated Small Hall (2026-11-26)

The project-authored effect uses 145,368 B of native processor state and reports 144,984 B from the browser/WASM chain. Its direct dry signal has no added fixed algorithmic latency. The native benchmark observed no heap allocation in processing. These are TabletFX measurements, not Fender hardware specifications.

On an AMD Ryzen 9 5950X Release build at 48 kHz stereo, 128-frame callbacks (2.667 ms deadline), 3,000 warm-up and 20,000 measured callbacks, isolated processor-call time relative to one callback deadline was:

| Profile | p50 | p95 | p99 | Max | Native state | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Sane default | 1.308% | 1.956% | 2.055% | 14.703% | 145,368 B | 0/20,000 |
| Maximum decay and modulation | 1.310% | 1.571% | 1.934% | 8.119% | 145,368 B | 0/20,000 |

The maximum values are occasional host callback outliers; neither profile missed its measured deadline. This isolated desktop benchmark does not predict tablet load. The browser smoke used local prerecorded stereo Guitar-TECHS DI and captured two Play outputs that changed with input/profile. `make test`, `make web-build`, `make web-browser-test`, and the Windows MinGW `make windows-cross-build` pass. Human listening, physical hardware comparison, and target-device timing remain open; no Fender DSP or sound parity is claimed.

## Fractal FM9-family Plex Shift project subset (2026-11-26)

Plex Shift is a separate Fractal block from Plex Delay and Plex Detune. TabletFX places an optional project-authored granular shifter within the existing Plex Matrix Delay at Delay picker ID 76, off by default. It adds no processor or picker row. The wet tap path uses a 5.333 ms target grain; actual history lookback varies with pitch ratio and direction, so a single fixed wet-latency value is not specified. The unshifted dry path remains immediate. Pitch history is preallocated at construction, capped at 256 KiB, and included in the 1,132,152 B native Plex processor state at 48 kHz stereo. Processing allocates nothing. Master scales and project bounds are documented in `EFFECTS_MATRIX.md`; they are not manufacturer ranges/defaults.

The Release benchmark ran on an AMD Ryzen 9 5950X at 48 kHz stereo with 128-frame callbacks (2.6667 ms deadline), 3,000 warm-up callbacks, and 20,000 measured callbacks per profile. Percentages show isolated processor-call time relative to one callback deadline:

| Profile | p50 | p95 | p99 | p99.9 | Max | Native state | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Plex matrix, no pitch | 0.1324% | 0.2025% | 0.2434% | 0.5689% | 4.7803% | 1,132,152 B | 0/20,000 |
| One shifted line, Forward | 0.2145% | 0.3124% | 0.3675% | 0.9188% | 1.9463% | 1,132,152 B | 0/20,000 |
| Four shifted lines, Forward | 0.4688% | 0.6945% | 0.8340% | 1.5825% | 14.9479% | 1,132,152 B | 0/20,000 |
| Eight shifted lines, Forward | 0.7069% | 0.9803% | 1.1625% | 1.9602% | 10.3679% | 1,132,152 B | 0/20,000 |
| Eight shifted lines, Reverse | 0.6529% | 0.9514% | 1.2019% | 3.5836% | 7.8759% | 1,132,152 B | 0/20,000 |

These are isolated desktop CPU readings, not total-chain cost or Android/tablet performance. The maxima are occasional host outliers. `make test`, `make web-build`, `make web-browser-test`, `make windows-cross-build`, and `make bench` pass. Browser validation uses local prerecorded Guitar-TECHS DI. Human listening, physical Fractal comparison, firmware applicability, and target-device timing remain open; no manufacturer DSP or sound parity is claimed.

## Fractal FM9-family Flanger VCO Response project control (2026-11-27)

The VCO selector extends the existing Modulation Through-Zero Flanger at ID 81 and adds no new delay storage. Native state is 15,672 B at 48 kHz stereo, including the processor and its existing delay buffers. Processing has no heap allocation. The supported 8 ms maximum range means up to 384 frames of path latency at 48 kHz; this is unchanged by the VCO curve. Host/graph latency compensation is not implemented.

The Release benchmark used AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame callbacks (2.6667 ms deadline), 3,000 warm-up callbacks, and 20,000 measured callbacks per profile. Percentages are isolated processor-call time relative to one callback deadline:

| Project profile | p50 | p95 | p99 | p99.9 | Max | Native state | Observed deadline overruns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Linear | 0.179% | 0.264% | 0.282% | 0.633% | 18.595% | 15,672 B | 0/20,000 |
| Exponential, 1.5 | 0.296% | 0.489% | 0.561% | 0.939% | 9.319% | 15,672 B | 0/20,000 |
| Exponential, 4.0 | 0.298% | 0.440% | 0.711% | 1.416% | 2.500% | 15,672 B | 0/20,000 |
| Square Law | 0.193% | 0.283% | 0.405% | 0.992% | 1.993% | 15,672 B | 0/20,000 |

The Linear maximum is a scheduler outlier; every observed maximum was below one callback deadline. The exponential curve uses `std::pow` once per frame when selected; its p50 cost is approximately 0.12 percentage points above the Linear profile at the tested 1.5 exponent. This is a host-only benchmark, not a tablet, Windows runtime, or full-chain estimate. The browser/WASM local-DI test confirms distinct output profiles, but its timer resolution is not used for an isolated CPU percentage. The manufacturer does not document the curves or their CPU cost, and no Fractal DSP/settings/sound parity is claimed.

## HeadRush Prime Phase Invert project control (2026-11-27)

Prime v5.1.0 firmware notes added Phase Invert to Advanced Block Edit and mention Block Mix phase cancellation; v5.2.0 notes reproduce that v5.1.0 entry but do not document its parameter mapping or explicitly state unchanged retention. Project placement after the selected enabled stage, all-channel polarity flip, default-off setting, and bypass dormancy are independent design choices. This is a sign operation on the existing interleaved stage output: no buffer, fixed delay, or `process()` heap allocation is added. The helper object is 8 B; the per-chain packed masks for 122 stages use 16 B; browser UI state is 122 B.

Release benchmark: AMD Ryzen 9 5950X, 48 kHz stereo, 128 frames per callback (2.6667 ms budget), 3,000 warm-up and 20,000 measured helper calls. Values are elapsed helper time as a percentage of one audio callback deadline:

| Profile | p50 | p95 | p99 | p99.9 | Max | Helper state | Process allocations | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Sample-wise polarity inversion | 0.001500% | 0.001875% | 0.002625% | 0.003375% | 0.324750% | 8 B | 0 | 0/20,000 |

The maximum is a scheduler outlier. This isolated helper benchmark excludes UI, the full processor chain, and host scheduling; these desktop measurements do not predict target-device cost. Focused native, browser/WASM Play on local prerecorded guitar, and Windows MinGW core/offline-renderer checks pass. The Windows desktop UI/audio path is not yet integrated. Listening and Prime hardware comparison remain manual.

## Fractal FM9-family Global Mix — Chorus subset (2026-11-27)

The project offset is clamped and applied while Chorus parameters are configured; the audio callback continues using the existing smoothed wet/dry mix. It adds no `process()` allocation, audio buffer, or fixed path latency. The native Chorus instance is 34,856 B including its existing delay storage; enabling/disabling Global Mix does not change that memory. The focused browser/WASM chain reports 34,820 B for this effect.

Release benchmark: AMD Ryzen 9 5950X, 48 kHz stereo, 128 frames per callback (2.6667 ms budget), 3,000 warm-up and 20,000 measured callbacks. These values are processor-call elapsed time as a percentage of one callback budget:

| Profile | p50 | p95 | p99 | p99.9 | Max | Native state | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Offset +20 pp stored, opt-in Off | 0.076% | 0.096% | 0.114% | 0.268% | 0.502% | 34,856 B | 0/20,000 |
| Offset +20 pp, opt-in On (effective Mix 50%) | 0.076% | 0.101% | 0.128% | 0.264% | 2.111% | 34,856 B | 0/20,000 |

The enabled maximum is a scheduling outlier; all measured calls remained under the 2.6667 ms budget. The comparison is an isolated Chorus processor benchmark on this desktop, not a full-chain, tablet, or Fractal DSP estimate. Focused native and browser tests confirm defaults, the enabled signal change, endpoint clamps, smooth retargeting, and no process allocations. Human listening and device timing remain manual.

## Fractal FM9-family Chorus Phase Reverse project control (2026-12-11)

The phase selector reuses the existing Chorus wet sample: it conditionally changes its sign before the existing dry/wet mix. The four choices add no delay storage, fixed latency, or processing allocation. Current state at 48 kHz stereo is 34,856 B native and 34,824 B in the browser/WASM effect report. In the latest full Guitar-TECHS DI browser Play capture, RMS differences from Phase Reverse None were 0.0397970 (Left), 0.0400990 (Right), and 0.0331869 (Both). The Play capture windows are not sample-aligned across runs, so these values are run-specific evidence of routed output change, not a controlled loudness/quality comparison or Fractal parity. The Windows live-host processor wrapper measures 5,280 B in this build; that includes the shared host state and is not the incremental Chorus effect memory.

Release benchmark: AMD Ryzen 9 5950X, 48 kHz stereo, 128 frames per callback (2.6667 ms budget), 20,000 measured callbacks per profile. Percentages are processor-call elapsed time relative to one callback budget:

| Phase Reverse | p50 | p95 | p99 | p99.9 | Max | Native state |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| None | 0.084% | 0.131% | 0.159% | 0.504% | 1.344% | 34,856 B |
| Left | 0.084% | 0.136% | 0.153% | 0.362% | 4.611% | 34,856 B |
| Right | 0.084% | 0.134% | 0.140% | 0.357% | 1.933% | 34,856 B |
| Both | 0.085% | 0.131% | 0.139% | 0.369% | 3.027% | 34,856 B |

The maximum remains below 5% of the callback budget in this run; the small high-percentile variation is host timing noise, not a device CPU estimate. At p95, the modes span 0.131–0.136% of budget. Focused native/browser and complete browser/native checks pass. Windows WASAPI host parser/callback tests verify the CLI selector and wet-channel inversion without callback allocations, and the MinGW build includes the live host. This is a project CPU measurement, not Fractal DSP usage or target-device timing; human listening and physical-device checks remain open.

## Fractal FM9-family Chorus LFO Phase project control (2026-12-15)

Project-authored LFO Phase uses the existing stereo Chorus delay ring and changes only the right-channel LFO phase. Parameter updates reuse the existing ramp; setup precomputes sine/cosine values, while the callback applies a complex rotation only for intermediate phase values or an active ramp. Exact endpoints use sign/identity paths. This adds no per-sample trigonometry, audio buffer, delay storage, fixed algorithmic latency, or processing allocation. At 48 kHz stereo the reported Chorus state is 34,904 B native and 34,872 B browser/WASM, each 48 B above the prior published build. The project default is 180°; the source does not publish a default or numeric range. Exact FM9 Mark II Turbo applicability and installed firmware remain unverified.

Release benchmark: AMD Ryzen 9 5950X, 48 kHz stereo, 128 frames per callback (2.6667 ms budget), 3,000 warm-up and 20,000 measured calls per profile. Values are processor-call elapsed time as a percentage of one callback budget:

| LFO phase profile | p50 | p95 | p99 | p99.9 | Max | Native state |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 180° opposite-phase baseline | 0.087% | 0.127% | 0.144% | 0.375% | 0.882% | 34,904 B |
| 90° intermediate phase | 0.089% | 0.090% | 0.146% | 0.390% | 0.621% | 34,904 B |

The host had elevated background load (about 10.7/10.8/10.5 on 32 CPUs). The 0.04 µs median difference and the reversed p95 ordering do not establish a stable incremental cost; these are preliminary desktop processor-call measurements, not a device or whole-chain estimate. The maximum observed callback remained below the 2.6667 ms budget in both profiles. Automated native tests separately verify zero process allocations. HeadlessChrome 151 local Guitar-TECHS DI Play/capture reports a 0.0427002 RMS difference between 180° and 0°; this confirms the control reaches the output but is not a sample-aligned listening or quality comparison. Human listening and target-device timing remain open.

## Fractal FM9-family Chorus Right Delay Width — project control (2026-12-15)

The November 2026 Fractal Audio Blocks Guide, printed p. 26, describes Chorus Width as reducing the right delay from the selected Delay Time toward 1 ms over 0–100%. It publishes no default or interpolation curve. Exact FM9 Mark II Turbo applicability and installed firmware remain unresolved. TabletFX maps a project-authored 0–100% control linearly toward 1 ms on the stereo right-channel base delay, retaining existing LFO modulation; 0% is the default and preserves the prior path exactly. Mono ignores the control. The feature adds no ring/buffer, fixed latency, or process allocation. The native reported Chorus state is 34,912 B; browser/WASM effect memory is 34,884 B at 48 kHz stereo.

Release benchmark: AMD Ryzen 9 5950X, 48 kHz stereo, 128 frames per callback (2.6667 ms budget), 3,000 warm-up and 20,000 measured calls per profile. Values are processor-call elapsed time as a percentage of one callback budget:

| Right Delay Width | p50 | p95 | p99 | p99.9 | Max | Native state | Misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0% (default) | 0.084% | 0.146% | 0.153% | 0.449% | 2.084% | 34,912 B | 0/20,000 |
| 50% | 0.084% | 0.107% | 0.173% | 0.413% | 1.896% | 34,912 B | 0/20,000 |
| 100% | 0.084% | 0.150% | 0.168% | 0.440% | 0.641% | 34,912 B | 0/20,000 |

The observed p50 span is 2.23–2.25 µs (0.02 µs between 0% and 100%, about 0.00075% of budget); this single sequential run cannot establish a stable incremental cost. Host load was elevated at approximately 11.65/9.21/10.54 on 32 logical CPUs, so percentile and maximum variation are scheduling-sensitive. All three profiles returned finite output with no deadline misses. Native tests report zero processing allocations; the control reuses existing delay storage and smoothing. `make -s web-test-fractal-chorus-width` passes 20 HeadlessChrome 151 Play captures using local 48 kHz stereo Guitar-TECHS DI; 50% and 100% Width output differs from default by RMS 0.0319545 and 0.0315697, with active WASM effect memory of 34,884 B. `make -s test-windows-fractal-chorus-width` and the Windows MinGW cross-build verify the host route/build; physical endpoint playback and low-load/target-device timing remain manual. These are processor-call measurements on one desktop, not Fractal DSP or full-chain/device estimates. [November 2026 Blocks Guide, p. 26](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=26)

## Fractal FM9-family Global Mix — Delay subset (2026-11-27)

The November 2026 Blocks Guide lists Delay for Global Mix up to ±50%, and separately notes that Delay uses a different Mix law (printed pp. 4 and 39). It does not specify the Global Mix equation. TabletFX's local opt-in applies a clamped additive percentage-point offset to the existing Delay Mix and reuses the existing smoothing ramp. Native processor state is 768,832 B; browser/WASM effect state is 768,648 B. No extra buffer, fixed latency, or `process()` allocation is introduced.

Release benchmark: AMD Ryzen 9 5950X, 48 kHz stereo, 128 frames per callback (2.6667 ms budget), 3,000 warm-up and 20,000 measured callbacks. Values are processor-call elapsed time as a percentage of one callback budget:

| Profile | p50 | p95 | p99 | p99.9 | Max | Native state | Process allocations | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Offset +20 pp stored, opt-in Off | 0.225% | 0.263% | 0.318% | 1.049% | 9.368% | 768,832 B | 0 | 0/20,000 |
| Offset +20 pp, opt-in On (effective Mix 50%) | 0.111% | 0.252% | 0.290% | 0.582% | 10.501% | 768,832 B | 0 | 0/20,000 |

The high maxima are scheduling outliers, remain below the 100% deadline, and do not predict tablet or full-chain cost. On local prerecorded Guitar-TECHS DI, browser Play measured disabled-offset RMS below 1e-7, enabled +20 pp RMS 0.0130543164, and upper/lower clamp RMS 0. Native Delay tests, offline CLI, browser/WASM playback, Windows MinGW cross-build, and the benchmark pass. Human listening, exact-model firmware applicability, and target-device timing remain manual; the published manufacturer equation remains unknown.

## Fractal FM9-family Global Mix — Flanger subset (2026-11-27)

The November 2026 Blocks Guide lists Flanger as eligible for the per-block Global Mix offset up to ±50%, but leaves the equation unspecified. TabletFX's project interpretation adds the normalized offset to base Mix and clamps to [0,1] only when opted in and in Flanger mode. The setting is prepared outside `process()`, uses the existing mix ramp, and adds no buffer, fixed path latency, or processing allocation. Native effect state is 4,840 B; focused browser/WASM state is 4,808 B.

Release benchmark: AMD Ryzen 9 5950X, 48 kHz stereo, 128 frames per callback (2.6667 ms budget), 3,000 warm-up and 20,000 measured callbacks. Values are processor-call elapsed time as a percentage of one callback budget:

| Profile | p50 | p95 | p99 | p99.9 | Max | Native state | Process allocations | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Offset +20 pp stored, opt-in Off | 0.059% | 0.060% | 0.140% | 0.415% | 1.177% | 4,840 B | 0 | 0/20,000 |
| Offset +20 pp, opt-in On (effective Mix 55%) | 0.059% | 0.073% | 0.092% | 0.413% | 1.059% | 4,840 B | 0 | 0/20,000 |


The desktop maxima are scheduler-sensitive; these isolated calls do not predict tablet or whole-chain cost. Local Guitar-TECHS DI browser Play measured disabled +20 pp RMS difference 0, enabled +20 pp RMS difference 0.018654, upper clamp 0, and lower-clamp difference below 1e−15. Native/browser, Windows MinGW build, and offline CLI checks pass. Human listening, exact-model firmware applicability, and target-device timing remain manual.

## Fractal FM9-family Megatap Delay Global Mix subset (2026-11-27)

The project-only Global Mix option reuses the existing Megatap delay ring and adds no delay storage or fixed dry-path latency. The full isolated native processor state is 1,028,132 B at both 16 and 64 taps; the native test confirms zero processing-time allocations. Wet output still follows the configured tap delay. This memory and DSP are the project implementation, not Fractal hardware measurements.

Release benchmark on AMD Ryzen 9 5950X used 48 kHz stereo, 128-frame callbacks (2.6667 ms deadline), 3,000 warm-up and 20,000 measured callbacks. Values are isolated processor-call time as a percentage of one callback deadline:

| Profile | p50 | p95 | p99 | p99.9 | Max | State | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 16 taps, default | 0.2985% | 0.3731% | 0.4995% | 0.7545% | 28.4089% | 1,028,132 B | 0/20,000 |
| 16 taps, offset stored/disabled | 0.2981% | 0.3518% | 0.4995% | 0.6015% | 28.9875% | 1,028,132 B | 0/20,000 |
| 16 taps, offset +20 pp enabled | 0.2959% | 0.3079% | 0.4939% | 0.6810% | 20.0769% | 1,028,132 B | 0/20,000 |
| 64 taps, default | 0.9878% | 1.1513% | 1.6380% | 1.8548% | 26.4637% | 1,028,132 B | 0/20,000 |
| 16 taps, mono | 0.2460% | 0.4234% | 0.4440% | 0.6679% | 20.0510% | 1,028,132 B | 0/20,000 |

All measured calls stayed below the callback deadline. Maximum values are scheduler-sensitive outliers and remain below 100%; these isolated calls do not predict tablet or full-chain load. HeadlessChrome 151 Play on local prerecorded stereo Guitar-TECHS DI found disabled-offset RMS difference 0 and enabled +20 pp difference 0.0108016722. Human listening, target-device timing, physical-device comparison, and Fractal Mix-law parity remain open.

## Fractal FM9-family Multitap Delay Global Mix subset (2026-11-27)

The project-only offset reuses the existing four-line delay ring. It adds no storage, fixed latency, or processing-time allocation. The measured native state is 524,920 B at the benchmark's 48 kHz stereo setup; the configured 512 KiB ring is the existing memory cap. Wet repeats still follow the selected delay topology and time settings.

Release benchmark on AMD Ryzen 9 5950X used 48 kHz, 128-frame callbacks (2.6667 ms deadline), 3,000 warm-up, and 20,000 measured callbacks. Percentages are isolated processor-call time relative to one callback deadline:

| Profile | p50 | p95 | p99 | p99.9 | Max | State | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Default stereo | 0.1159% | 0.1748% | 0.2115% | 0.6008% | 1.1903% | 524,920 B | 0/20,000 |
| +20 pp stored, opt-in Off | 0.1155% | 0.1691% | 0.1834% | 0.4455% | 0.7812% | 524,920 B | 0/20,000 |
| +20 pp enabled | 0.1166% | 0.1819% | 0.1901% | 0.4560% | 0.5325% | 524,920 B | 0/20,000 |
| Default mono | 0.1095% | 0.1534% | 0.1845% | 0.3968% | 0.5614% | 524,920 B | 0/20,000 |

The native tests confirm the offset is combined at configuration time, not in the sample loop, and `process()` performs no allocation. Local prerecorded Guitar-TECHS DI browser Play confirms an audible enabled +20 pp change (RMS difference 0.0152142) and disabled-offset identity (0). Maxima are desktop scheduler-dependent; the measurement does not predict tablet, Windows-runtime, or full-chain load. Human listening and target-device timing remain open.

## Fractal FM9-family Phaser Global Mix subset (2026-11-27)

The project-only Phaser Global Mix control reuses the existing Modulation processor at ID 18. It adds two scalar configuration fields, no audio buffer, fixed signal latency, or `process()` allocation. Native state is 360 B at 48 kHz stereo. The offset is combined during configuration, outside the sample loop.

Release benchmark on AMD Ryzen 9 5950X used 48 kHz stereo, 128-frame callbacks (2.6667 ms deadline), 3,000 warm-up and 20,000 measured callbacks. Percentages are isolated Phaser processor-call time relative to one callback deadline:

| Profile | p50 | p95 | p99 | p99.9 | Max | State | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Default | 0.0720% | 0.0724% | 0.1076% | 0.3124% | 0.4384% | 360 B | 0/20,000 |
| +20 pp stored, opt-in Off | 0.0720% | 0.0724% | 0.1091% | 0.3218% | 0.4354% | 360 B | 0/20,000 |
| +20 pp enabled | 0.0720% | 0.0896% | 0.1084% | 0.2741% | 1.8184% | 360 B | 0/20,000 |
| −20 pp enabled | 0.0720% | 0.0724% | 0.0904% | 0.2629% | 0.7440% | 360 B | 0/20,000 |

All maxima remain below the callback deadline; the larger opt-in maxima are scheduler-sensitive desktop outliers. The local guitar-DI browser test measures disabled-offset RMS difference 0 and enabled ±20 pp difference 0.0164916291. These are isolated desktop measurements and do not predict tablet, Windows-runtime, full-chain, or Fractal DSP load. Human listening, device comparison, and target-device timing remain open.
## Fractal FM9-family Resonator processor-call benchmark (2026-11-27)

Release build on AMD Ryzen 9 5950X, 48 kHz stereo, 128 frames per callback (2.6667 ms deadline), 20,000 measured callbacks per profile. Native owned state is 31,208 B; fixed algorithmic latency is zero; processing performs no allocation. A repeat run measured Manual p50/p95/p99/p99.9/max at **0.297/0.413/0.460/0.726/2.110%** of the deadline and Chordal at **0.297/0.362/0.473/0.884/2.348%**, with **0/20,000** deadline misses in both profiles. The first run had one Chordal maximum outlier (2,846 µs; one miss); it did not recur on repeat. Treat the tail maxima as host timing outliers requiring target-device measurement, not as a real-time guarantee. Browser/WASM reports 31,176 B for the effect; the test environment uses a fixed 100,663,296 B linear memory for the full chain. No Fractal processor utilization, sound, or latency comparison is implied.

After adding the optional project Global Mix offset (off by default), a fresh 20,000-callback run measured Manual p50/p95/p99/p99.9/max at **0.287/0.290/0.407/0.588/4.340%**, Chordal at **0.287/0.384/0.494/0.695/2.394%**, and Global Mix enabled at **0.290/0.401/0.481/0.719/2.215%** of the same callback deadline. All three had zero deadline misses. Native owned state is now **31,216 B** and browser/WASM effect state is **31,188 B**; fixed algorithmic latency remains zero and processing remains allocation-free. The enabled profile is not a controlled incremental-cost comparison because host scheduling varies between runs; these figures describe project processor-call load only.
## Fender Tone Master Pro Studio Pan Delay — 2026-11-28

The active processor uses a fixed 2-second stereo ring. Native memory is 768,288 B; browser/WASM reports 208 B while bypassed/unprepared and 768,224 B while active, including the 768,016 B ring. Activation allocates through the explicit prepare path; `process()` remains allocation-free. Fixed signal latency is 0 samples.

On AMD Ryzen 9 5950X Release at 48 kHz stereo with 128-frame callbacks (2.667 ms), repeat-run callback load was:

| Pan mode | p50 | p95 | p99 | p99.9 | max |
|---|---|---:|---:|---:|---:|---:|
| Sine | 0.0979% | 0.1223% | 0.1526% | 0.3761% | 2.5156% |
| Triangle | 0.0979% | 0.0990% | 0.1511% | 0.3296% | 0.7181% |
| Envelope | 0.0979% | 0.0990% | 0.1005% | 0.3068% | 0.4448% |

The 20,000-callback run had no deadline misses. Browser/WASM local guitar playback changed output RMS by 0.227378 relative to dry, and reset replay difference was 0. The browser result validates control plumbing and deterministic reset, not Fender algorithm or sound parity. These desktop figures do not predict Android, Windows, or other target-device timing.

## Line 6 Helix Stadium Essex Vibe — 2026-11-27

The project-authored native module reports 1,128 B state and 0 samples fixed latency. It uses fixed all-pass state and performs no processing-time allocation. On AMD Ryzen 9 5950X Release at 48 kHz stereo/128 frames (2.667 ms callback), callback load was p50/p95/p99/p99.9/max **0.09675/0.10575/0.151875/0.329663/28.9433%** (max 771.821 µs). The maximum remained below one callback budget; this processor benchmark does not include browser/UI overhead and is not a target-device guarantee.

*** End of File
## Essex Vibe browser/WASM playback checkpoint (2026-11-27)

HeadlessChrome 151 played local prerecorded stereo guitar audio through Essex Vibe at Modulation picker ID 124. Active-vs-bypass output RMS difference was 0.1674; reset/replay output difference was 0. The browser reports 1,124 B for the effect and 82,544,872 B for the chain; WASM linear memory remained fixed at 100,663,296 B. Native state is 1,128 B. The processor adds zero fixed samples and performs no allocation in its audio callback. Native Ryzen 9 5950X Release timing at 48 kHz stereo/128 frames: p50/p95/p99/p99.9/max 0.09675/0.10575/0.151875/0.329663/28.9433% of the 2.667 ms callback (maximum 771.821 µs; no deadline misses). These desktop processor timings do not predict tablet performance. Human listening and target-device timing remain manual.

*** End of File

## Essex Vibe processor optimization rerun (2026-11-28)

The native review removed an unused phase accumulator and its per-frame update. Native state decreased from 1,128 B to 1,120 B; the all-pass recurrence remains the active phase source. The latest `make bench-essex-vibe` rerun on AMD Ryzen 9 5950X Release at 48 kHz stereo/128 frames (2.667 ms callback) measured p50/p95/p99/p99.9/max load of **0.084/0.0844125/0.105/0.253875/0.946163%** (maximum 25.231 µs; finite output). Native tests verify no processing-time allocation, and fixed algorithmic latency remains zero. A full `make web-test` passed on 2026-11-28, including the optimized local-guitar browser/WASM path; active effect state was 1,116 B, chain state 82,545,444 B, and linear memory stayed fixed at 100,663,296 B. An earlier full browser run had an unrelated Global Mix capture failure; the successful rerun does not rule out suite repeatability issues. These desktop processor timings do not predict target-device performance.

*** End of File

## Fractal FM9-family Global Mix — Pitch, Plex Delay, Reverb, and Ten-Tap (2026-11-27)

Measurements below are isolated native processor-call time as a share of a 2.6667 ms callback budget on AMD Ryzen 9 5950X, Release, 48 kHz stereo, 128 frames/callback. They do not measure Fractal DSP or target-device load. The Mix offset is combined during configuration; it adds no per-sample calculation. The three additional-block benchmarks monitor process allocations and callback-budget misses. Pitch's dedicated benchmark records timing but does not count deadline misses.

| Existing processor | Native state | WASM effect state | Fixed feature latency | Profile | p50 | p95 | p99 | p99.9 | Max |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| Pitch shifter, ID 22 | 496,088 B | 491,484 B | 0 added; existing shifter latency 256 samples (5.333 ms at 48 kHz) | +20 pp stored, Off | 10.013% | 10.798% | 12.112% | 15.441% | 20.870% |
| Pitch shifter, ID 22 | 496,088 B | 491,484 B | 0 added | +20 pp enabled | 10.230% | 11.583% | 13.898% | 18.375% | 24.694% |
| Pitch shifter, ID 22 | 496,088 B | 491,484 B | 0 added | −20 pp enabled | 10.750% | 12.037% | 14.007% | 17.072% | 33.806% |
| Plex Matrix Delay, ID 76 | 1,132,168 B | 1,132,036 B | 0 added | Default Off | 0.2445% | 0.3698% | 0.4542% | 0.6090% | 1.2360% |
| Plex Matrix Delay, ID 76 | 1,132,168 B | 1,132,036 B | 0 added | +20 pp enabled | 0.2438% | 0.2494% | 0.2565% | 0.5100% | 0.7977% |
| Ten-Tap Delay, ID 66 | 768,512 B | 768,396 B | 0 added | Default Off | 0.3101% | 0.3131% | 0.5224% | 0.6514% | 1.3092% |
| Ten-Tap Delay, ID 66 | 768,512 B | 768,396 B | 0 added | +20 pp enabled | 0.3098% | 0.3195% | 0.5438% | 0.6132% | 4.8466% |
| Hall Reverb, ID 29 | 193,764 B | 193,524 B | 0 added | Default Off | 0.1916% | 0.2381% | 0.3218% | 0.4706% | 1.9835% |
| Hall Reverb, ID 29 | 193,764 B | 193,524 B | 0 added | +20 pp enabled | 0.1916% | 0.1939% | 0.2513% | 0.4185% | 0.5021% |

Plex, Ten-Tap, and Hall each had 0 process allocations and 0/20,000 callback-budget misses for all four tested profiles (default, +20 pp stored/disabled, +20 pp enabled, −20 pp enabled). The Pitch CPU figures are total pitch-shifter time, not incremental Global Mix cost; the project-only offset is not applied inside the processing loop. Pitch's measured maximum was 33.806% of the callback budget. The browser chain uses a fixed 100,663,296 B WASM linear memory; effect-state figures isolate each selected effect. Desktop tail maxima are scheduler-sensitive and these measurements do not predict Android/Linux, Windows runtime, or multi-effect-chain performance. Human listening and target-device timing remain manual.
## Line 6 Helix Stadium Euclidean Delay processor-call benchmark (2026-11-27)

Ryzen 9 5950X, Release build, 48 kHz stereo, 128 frames per callback (2.6667 ms deadline), 3,000 warm-up and 20,000 measured callbacks. Native effect state is 768,216 B, including a 768,000 B stereo ring; fixed latency is zero and `process()` uses zero allocations. Percentages are isolated processor-call duration relative to the callback deadline.

| Pattern | p50 | p95 | p99 | p99.9 | Maximum | Deadline misses |
|---|---:|---:|---:|---:|---:|---:|
| Default, 3/8 pulses | 0.1455% | 0.1541% | 0.2404% | 0.3915% | 0.9657% | 0/20,000 |
| Sparse, 1/16 pulses | 0.1451% | 0.1522% | 0.1537% | 0.3626% | 0.5299% | 0/20,000 |
| Dense, 8/16 pulses | 0.1451% | 0.1526% | 0.1538% | 0.3600% | 0.7729% | 0/20,000 |
| Muted, 0/16 pulses | 0.1455% | 0.1530% | 0.2246% | 0.3649% | 0.9773% | 0/20,000 |

These are desktop measurements, not an Android/Linux or Windows device estimate. The browser chain keeps a fixed 100,663,296 B WASM heap; Euclidean Delay's 768,160 B browser state is allocated only while enabled. Full-chain CPU and physical listening remain unmeasured.

## Line 6 Helix Stadium Euclidean Delay remeasurement (2026-11-28)

After removing temporary diagnostic state, the current 48 kHz stereo native effect owns 768,272 B, adds zero fixed latency, and allocates nothing in `process()`. On the same Ryzen 9 5950X Release setup (128-frame callbacks, 2,666.6667 µs budget, 3,000 warm-up / 20,000 measured callbacks), callback load as p50/p95/p99/p99.9/max is:

| Pattern | p50 | p95 | p99 | p99.9 | Maximum | Deadline misses |
|---|---:|---:|---:|---:|---:|---:|
| Default, 3/8 pulses | 0.1444% | 0.1508% | 0.1969% | 0.3694% | 0.9608% | 0/20,000 |
| Sparse, 1/16 pulses | 0.1436% | 0.1508% | 0.2254% | 0.4778% | 1.2690% | 0/20,000 |
| Dense, 8/16 pulses | 0.1437% | 0.1515% | 0.2258% | 0.4628% | 0.7002% | 0/20,000 |
| Muted, 0/16 pulses | 0.1437% | 0.2213% | 0.2288% | 0.4714% | 1.1419% | 0/20,000 |

The focused HeadlessChrome 151 test captured the stored bypass tail from local prerecorded Guitar-TECHS DI and then zero input: the first 0.8-second window measured RMS 0.0199466, followed by 0.00073736. Browser effect memory is 768,208 B, chain memory is 82,495,724 B, and the fixed WASM heap is 100,663,296 B. The previous section's benchmark and browser-state values remain the earlier measurement; this retest does not establish target-device performance or manufacturer parity.

*** End of File
## Studio Pan Delay earlier repeat run (superseded; 2026-11-28)

AMD Ryzen 9 5950X Release, 48 kHz stereo/128 frames (2.6667 ms callback), 2,000 warm-up and 20,000 measured callbacks. The active delay state is 768,288 B; fixed algorithmic latency is 0 frames, wet repeat delay is parameter-controlled, and processing allocates nothing. All three modes had 0/20,000 deadline misses.

| Pan mode | p50 | p95 | p99 | p99.9 | max |
|---|---:|---:|---:|---:|---:|
| Sine | 0.0986% | 0.1549% | 0.1909% | 0.5847% | 1.6343% |
| Triangle | 0.0983% | 0.1253% | 0.1575% | 0.4099% | 1.5908% |
| Envelope | 0.0986% | 0.1493% | 0.1748% | 0.3619% | 1.5143% |

The newer Studio Pan Delay benchmark above supersedes this earlier run. This historical run is retained for comparison; host percentiles do not establish Android, Windows, or other target-device timing. Browser/WASM Play on the local stereo guitar DI reports 768,224 B active effect state (768,016 B delay ring) and 208 B while bypassed/unprepared; the chain uses a fixed 100,663,296 B WASM heap. The full `make web-test` passed after adding worklet barriers to the Essex Vibe smoke, including Studio Pan Delay wet/dry and deterministic reset capture. This verifies local playback/control plumbing only, not Fender algorithm or sound parity.

## Studio Pan Delay repeat cuts follow-up — 2026-11-29

Low Cut and High Cut filter the feedback repeat path only; the direct dry signal remains unchanged. Both are project-authored one-pole filters because Fender's checked guide names the controls but does not specify their topology, range, or defaults. Zero disables each filter; active values are bounded to 20 Hz through `min(20 kHz, 0.45 × sample rate)`. No extra delay line, fixed latency, or `process()` allocation is added.

Native active state is 768,336 B. Browser/WASM reports 260 B while bypassed/unprepared and 768,276 B active, including the unchanged 768,016 B stereo ring; the browser test uses a fixed 100,663,296 B heap. On AMD Ryzen 9 5950X Release at 48 kHz stereo, 128-frame callbacks (2.6667 ms deadline), 2,000 warm-up and 20,000 measured callbacks, each profile had 0/20,000 deadline misses:

| Pan mode | Repeat-cut profile | p50 | p95 | p99 | p99.9 | max |
|---|---|---:|---:|---:|---:|---:|
| Sine | Off | 0.1091% | 0.1129% | 0.1819% | 0.3480% | 0.6938% |
| Triangle | Off | 0.1095% | 0.1133% | 0.1759% | 0.3540% | 0.9356% |
| Envelope | Off | 0.1091% | 0.1129% | 0.1793% | 0.4159% | 0.6840% |
| Sine | Low 250 Hz + High 8 kHz | 0.1313% | 0.1324% | 0.1658% | 0.3953% | 1.3860% |
| Triangle | Low 250 Hz + High 8 kHz | 0.1313% | 0.1324% | 0.2111% | 0.3994% | 0.9615% |
| Envelope | Low 250 Hz + High 8 kHz | 0.1313% | 0.2070% | 0.2160% | 0.4395% | 1.2608% |

These are whole-processor callback profiles, not a controlled estimate of incremental filter CPU; host scheduling varies. They show this implementation's measured callback share on this desktop and do not establish target-device performance or Fender DSP/sound parity. Native and browser tests verify that cuts change the repeat output while leaving the dry path unchanged and that reset is deterministic. The browser smoke used the local prerecorded stereo Guitar-TECHS DI.

## Studio Pan Delay tempo-sync UI/WASM follow-up — 2026-11-29

The browser controls reuse the existing native tempo-sync API. No audio DSP, delay storage, fixed latency, or audio-path processing was added. The UI offers project-authored 20–300 BPM and 16 divisions, defaulting to 120 BPM/Quarter when enabled; Fender's Model Guide only names Tap Division as selecting a subdivision of current tempo and publishes no BPM range, division list, or defaults. The 350 ms manual setting remains editable and retained during sync, then returns when sync is disabled.

`make bench-studio-pan-delay` measured the existing native processor on an AMD Ryzen 9 5950X Release build at 48 kHz stereo, 128-frame callbacks (2.6667 ms deadline), 2,000 warm-up and 20,000 measured callbacks. It compares free-time at 350 ms with 120 BPM/Quarter sync at 500 ms, across Sine/Triangle/Envelope pan modes, with repeat cuts Off or Low 250 Hz + High 8 kHz. Every profile had 0/20,000 deadline misses, 768,336 B object/fixed-delay state, and 0 fixed latency. Values below are callback budget percentages; they are whole-processor profiles and do not isolate incremental sync or UI cost.

| Pan mode | Timing | Repeat cuts | p50 | p95 | p99 | p99.9 | max |
|---|---|---|---:|---:|---:|---:|---:|
| Sine | Free 350 ms | Off | 0.1088% | 0.1350% | 0.1804% | 0.3972% | 1.0973% |
| Sine | Sync 120 BPM/Quarter | Off | 0.1091% | 0.1133% | 0.1800% | 0.4290% | 0.8194% |
| Sine | Free 350 ms | Low 250 Hz + High 8 kHz | 0.1313% | 0.1328% | 0.2235% | 0.4065% | 0.8355% |
| Sine | Sync 120 BPM/Quarter | Low 250 Hz + High 8 kHz | 0.1313% | 0.1328% | 0.2096% | 0.4500% | 0.7054% |
| Triangle | Free 350 ms | Off | 0.1091% | 0.1136% | 0.1804% | 0.4369% | 0.7845% |
| Triangle | Sync 120 BPM/Quarter | Off | 0.1091% | 0.1136% | 0.1800% | 0.4084% | 0.5171% |
| Triangle | Free 350 ms | Low 250 Hz + High 8 kHz | 0.1313% | 0.1328% | 0.2096% | 0.4590% | 0.8520% |
| Triangle | Sync 120 BPM/Quarter | Low 250 Hz + High 8 kHz | 0.1313% | 0.2066% | 0.2153% | 0.4451% | 0.9072% |
| Envelope | Free 350 ms | Off | 0.1091% | 0.1140% | 0.1800% | 0.4077% | 0.9124% |
| Envelope | Sync 120 BPM/Quarter | Off | 0.1088% | 0.1129% | 0.1808% | 0.4226% | 0.8445% |
| Envelope | Free 350 ms | Low 250 Hz + High 8 kHz | 0.1313% | 0.1328% | 0.2089% | 0.4376% | 0.5115% |
| Envelope | Sync 120 BPM/Quarter | Low 250 Hz + High 8 kHz | 0.1309% | 0.1335% | 0.2100% | 0.4377% | 1.2439% |

These host measurements describe the existing processor only; they are not a controlled CPU delta for the browser controls and do not establish target-device timing. The separate `make web-test` DI smoke verified browser-to-worklet-to-WASM configuration, exact legacy/default parity, changed tempo-synced output, and exact restoration of retained manual timing when sync is disabled.

## Fractal FM9 Through-Zero Flanger LFO High Cut — 2026-11-29

### LFO Bypass Reset — 2026-11-29

The default-off `lfo_bypass_reset` option resets the Through-Zero Flanger LFO to a project-selected 0° phase when re-enabled after bypass; when Off, the LFO keeps free-running, preserving prior behavior. The Fractal Audio Blocks Guide (2026, p. 49) documents the toggle's behavior but does not publish the exact phase, bounds, or default. The 0° phase and Off default are TabletFX choices. The feature adds no audio buffer or fixed latency; the existing configured maximum path latency remains 384 frames (8 ms at 48 kHz). `make bench-fractal-flanger-vco` on an AMD Ryzen 9 5950X, Release, 48 kHz stereo/128-frame callbacks (2.667 ms deadline) reports 15,696 B of effect state in both existing profiles; the 50 Hz LFO High Cut profile measured p95 at 0.275% of callback budget and the 2 Hz profile at 0.191%. These are baseline flanger-profile measurements, not an isolated `lfo_bypass_reset` on/off comparison; the toggle-specific incremental CPU cost was not isolated. Native tests verify process-time allocation freedom. Desktop timing does not predict device load. [2026 Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf)

The project adds a one-pole smoother to the Flanger LFO below a project-selected 50 Hz endpoint. The 50 Hz default bypasses smoothing to preserve existing output; lower values round the modulation waveform. The documented Fractal control is named **LFO High Cut** and the Blocks Guide describes this behavior, but does not give the lower bound, exact response, or default. The smoother adds no audio-path latency: the existing configured maximum path remains 384 frames. Native processing allocates nothing.

On AMD Ryzen 9 5950X Release at 48 kHz stereo with 128-frame callbacks (2.667 ms deadline), the prepared effect state was 15,688 B for both profiles, including its existing delay storage. The benchmark reported:

| Project LFO High Cut | p50 | p95 | p99 | p99.9 | max | p50 callback budget |
|---|---:|---:|---:|---:|---:|---:|
| 50 Hz (smoothing bypassed) | 4.820 µs | 4.871 µs | 5.100 µs | 12.160 µs | 32.781 µs | 0.181% |
| 2 Hz (smoothing enabled) | 5.050 µs | 5.130 µs | 7.510 µs | 12.570 µs | 36.671 µs | 0.189% |

The p50 difference was 0.230 µs, about 0.009 percentage points of the 2.667 ms callback budget (4.8% of the bypassed p50 processor-call time). This is a single-host microbenchmark, not a portable CPU guarantee. `make web-test` passed its browser/native comparison and Through-Zero Flanger smoke on the local prerecorded Guitar-TECHS DI; the smoke confirmed the 50 Hz default matches the legacy 15-value parameter tuple and that 2 Hz changes the rendered output. Detailed browser RMS values were not emitted in the retained summary.

### Auto Depth — project-authored profiles (2026-11-29)

The November 2026 Fractal Audio Blocks Guide (printed Flanger p. 50) lists Auto Depth Off/Low/Med/High and says it scales Depth with Rate for a consistent sound; it recommends Off for precise or extreme sounds. It publishes no profile curve/equation, numeric range, or default. TabletFX maps the control to project-authored profiles on the existing Through-Zero Flanger at Modulation ID 81, default Off and active only in Auto mode; the mapping is not Fractal data or parity. Auto Depth adds no per-sample work, audio buffer, or fixed path latency. Native processor state is 15,696 B; the configured 8 ms maximum path latency is 384 frames at 48 kHz. Host/graph latency compensation remains unimplemented.

## Fractal FM9-family Through-Zero Flanger Bass Focus (2026-12-03)

The Blocks Guide (November 2026, printed Flanger p. 48) only says Bass Focus cuts bass in the wet path and compensates the dry path. It provides no cutoff, filter law, parameter range/default, compensation equation, or DSP cost. TabletFX implements a project-authored 0–100% amount, default Off, using a one-pole 120 Hz split. It cuts `amount * low(wet)` from the wet path and adds `wet_sign * dry_gain * min(amount * mix / max(dry_gain, 0.25), 1) * low(dry)` to the dry path. The wet polarity sign makes the correction follow Normal/Left/Right/Both; the 0.25 denominator floor and 1.0 cap bound the added dry gain to at most the existing dry-path gain (+6 dB relative to that branch). Amount 0 preserves the old output bit-exactly, Mix 0 is exact dry, and Mix 100 has no audible dry correction. The cutoff, one-pole law, range/default, equation, and cap are project choices and do not claim Fractal settings or DSP parity.

`make test-fractal-tzf-auto` passed focused native tests, including 80 Hz low-band reduction at 100% wet, >94% RMS retention at 1.2 kHz, exact Mix 0, aligned Mix 50 paths, Mix 100, stereo independence, all four wet polarity modes, reset/bypass, finite output, and no process allocation. `make web-test-fractal-tzf-auto` passed local prerecorded Guitar-TECHS stereo DI Play in HeadlessChrome 151 with 15 captures. Full-guitar Mix 50 RMS ratios for Phase Reverse None/Left/Right/Both were 1.132/0.997/0.991/0.805; peak ratios were 1.252/0.954/1.073/0.768. These phase-dependent whole-program differences do not support a global level-neutrality claim. Mix 0 difference RMS was exactly 0. The active browser report counted 15,696 B for this effect, 85,352,440 B for the chain, and 100,663,296 B of WASM linear memory; the chain and linear-memory figures are not per-effect state. The native benchmark object reports 15,736 B; platform-specific native/browser values use separate accounting scopes.

`make bench-fractal-tzf-bass-focus` ran on an AMD Ryzen 9 5950X, Linux Release, 48 kHz stereo, 128-frame callbacks (2.667 ms deadline), and 20,000 measured callbacks/profile. All profiles reported 15,736 B state, zero deadline misses, and finite output.

| Profile | p50 / p95 / p99 / p99.9 / max (% of 2.667 ms callback) | Output peak / RMS |
| --- | --- | --- |
| Bass Focus Off, Mix 50% | 0.126 / 0.161 / 0.248 / 0.430 / 2.039% | 0.200 / 0.135 |
| Bass Focus 100%, Mix 50% | 0.148 / 0.237 / 0.285 / 0.573 / 3.488% | 0.200 / 0.135 |
| Bass Focus Off, Mix 100% | 0.129 / 0.227 / 0.268 / 0.585 / 2.993% | 0.200 / 0.135 |
| Bass Focus 100%, Mix 100% | 0.133 / 0.226 / 0.266 / 0.515 / 0.998% | 0.174 / 0.118 |

These are isolated processor-call measurements on one desktop host, not complete-chain or device guarantees. Bass Focus adds no delay storage or fixed path latency; the existing configured path maximum remains 384 frames at 8 ms or 960 frames at 20 ms (48 kHz). The current full `make web-test` run stopped at the independently tracked Three-Stage Distortion Play/reset assertion before reaching the Through-Zero Flanger route; focused TZF browser coverage passed. Human listening, physical Fractal validation, Mark II Turbo applicability, installed firmware, and target-device timing remain open.

`make bench-fractal-flanger-vco` on AMD Ryzen 9 5950X Release, 48 kHz stereo/128-frame callbacks (2.667 ms budget), with 20,000 measured callbacks per profile, reported isolated processor-call time as a percentage of one callback budget:

| Auto Depth profile | p50 | p95 | p99 | p99.9 | max |
|---|---:|---:|---:|---:|---:|
| Off | 0.182% | 0.188% | 0.284% | 0.415% | 0.734% |
| High | 0.182% | 0.187% | 0.284% | 0.424% | 1.562% |

These are isolated desktop measurements, not tablet or full-chain performance. Human listening, device timing, exact FM9 Mark II Turbo applicability, and installed firmware remain unverified; no Fractal profile values, settings, DSP, or sound parity are claimed.

### Through-Zero Flanger LFO Quantize browser/WASM bridge (2026-12-04)

The project-authored selector now passes Off or 2–16 phase bins from the categorized browser UI through the WebAssembly setter to the existing native `lfo_quantize_steps` implementation. It is Off by default and disabled outside Auto mode. The November 2026 Fractal Blocks Guide (printed Flanger p. 50) describes stepped LFO behavior similar to sample-and-hold but publishes no step range, default, or phase-bin algorithm. The selector does not claim Fractal setting, DSP, or sound parity. The existing processor already owns the per-channel bin state; exposing the control adds no DSP state, delay storage, or fixed latency. Native tests cover allocation-free processing and mode/reset behavior.

`make web-test-fractal-tzf-auto` passed HeadlessChrome 151 Play using the local prerecorded stereo Guitar-TECHS DI. The 2/8/16-step captures differed from Off by RMS 0.036587/0.016588/0.009248; pairwise 2-vs-8/2-vs-16/8-vs-16 differences were 0.037473/0.036730/0.015324. A legacy 19-value message reproduced Off exactly (RMS 0). Browser per-effect state is 15,696 B; whole-chain memory is 85,352,616 B and the fixed WASM heap is 100,663,296 B. The project Off/2/8/16 control adds zero state and zero fixed path latency; the existing Auto mode may delay both paths by up to 384 frames at the default 8 ms maximum time (48 kHz).

Revalidated `make bench-fractal-flanger-vco` on an AMD Ryzen 9 5950X Linux Release build at 48 kHz stereo with 128-frame callbacks (2.666667 ms budget), 3,000 warm-up and 20,000 measured calls per profile. These figures are whole processor time, not an isolated incremental quantizer cost; all profiles completed without a callback deadline miss:

| LFO Quantize | p50 | p95 | p99 | p99.9 | max | Native state |
|---|---:|---:|---:|---:|---:|---:|
| Off | 0.183% | 0.313% | 0.378% | 0.789% | 11.187% | 15,736 B |
| 8 steps | 0.181% | 0.314% | 0.365% | 0.670% | 1.838% | 15,736 B |
| 16 steps | 0.183% | 0.296% | 0.347% | 0.645% | 1.599% | 15,736 B |

Revalidated 2026-12-07 with 20,000 callbacks per profile. The highest quantizer-profile callback was 298.318 µs (11.187% of budget); all profiles stayed below the 2.667 ms deadline. Median and tail differences across step counts are within host timing variability, so these results do not establish a CPU increase or reduction from quantization. These isolated desktop measurements are not device or full-chain guarantees. Native state includes the existing LFO-bin state; selecting a bin count changes no allocated memory or fixed path latency. Physical Fractal comparison, firmware/model applicability, tablet timing, and human listening remain open.

## Fender Tone Master Pro Studio Pan Delay Modulation and Spillover — revalidated 2026-12-07 (first implemented 2026-11-29)

The older Model Guide v1.1.100 / Rev. A, printed p. 50, names Mod Rate, Mod Depth, Mod Mode, and Spillover; it describes SINE, TRI, RAND, and TRIG qualitatively, with TRIG restarting a ramp when input reaches a threshold. That guide publishes no numeric modulation ranges/defaults, waveform curves, trigger threshold, or DSP topology. A newer official Guide-H PDF is listed in current Fender downloads, but the available document reader rejected the PDF; its revision and Studio Delay parameter details are unverified. Firmware notes through v1.8.87 dated 2026-11-23 list no Studio Delay changes. TabletFX uses project-authored Mod Rate 0.05–10 Hz (0.8 Hz default), Mod Depth 0–10 ms (0 ms default, peak excursion around the selected delay), and Sine/Triangle/Random/Triggered modes (Sine default). Triggered is implemented as a bipolar ramp restarted on a project-authored −36 dBFS input crossing and rearmed below −42 dBFS. Spillover defaults off; when on, bypass passes dry at unity, adds the stored wet tail at the current Mix, and stops writing incoming audio into the delay ring. These are project controls and do not claim Fender settings, DSP, or sound parity.

The new state is held in the existing processor object and uses the existing two-second stereo ring. Native effect memory is 768,472 B; browser/WASM state is 384 B unprepared and 768,400 B active, including the existing 768,016 B ring. Removing the redundant triggered sine state reduced the object by 8 B without adding ring storage. Fixed latency remains zero and native `process()` allocates nothing. The focused browser test on HeadlessChrome 151 at 48 kHz stereo with 48,000 local Guitar-TECHS DI frames verified Delay ID 123, wet/dry RMS difference 0.034596, modulation RMS difference 0.035594, Triangle/Random/Triggered mode differences 0.038546/0.038161/0.039769, a Spillover-on/off tail difference of RMS 0.014095 and peak 0.076943, and reset replay RMS 0. Its tail check primes with prerecorded guitar, then drains a direct silent source through the ready worklet without resetting the DSP chain. Three Release benchmark runs on AMD Ryzen 9 5950X used 48 kHz stereo/128-frame callbacks (2.6667 ms deadline), 2,000 warm-up, and 20,000 measured callbacks per profile. The table shows median per-run p50/p95/p99/p99.9 values and the maximum observed across the three runs; all runs had 0/20,000 deadline misses. These are whole-processor callback-budget percentages, not an isolated DSP delta:

| Modulation / bypass profile | p50 | p95 | p99 | p99.9 | max | Misses |
|---|---:|---:|---:|---:|---:|---:|
| Sine, depth 0 ms (baseline) | 0.1290% | 0.2359% | 0.2663% | 0.5689% | 5.5389% | 0/20,000 in each run |
| Sine, depth 10 ms / rate 3 Hz | 0.1294% | 0.2393% | 0.2914% | 0.5846% | 3.6091% | 0/20,000 in each run |
| Triangle, depth 10 ms / rate 3 Hz | 0.1328% | 0.2457% | 0.2850% | 0.5797% | 3.2742% | 0/20,000 in each run |
| Random, depth 10 ms / rate 3 Hz | 0.1324% | 0.2535% | 0.2854% | 0.6814% | 20.3034% | 0/20,000 in each run |
| Triggered ramp, depth 10 ms / rate 3 Hz | 0.1313% | 0.2408% | 0.2839% | 0.6177% | 5.5787% | 0/20,000 in each run |
| Random tail drain, bypass, Spillover off | 0.2126% | 0.3042% | 0.3671% | 0.6566% | 16.5143% | 0/20,000 in each run |
| Random tail drain, bypass, Spillover on | 0.2085% | 0.3360% | 0.4159% | 0.7455% | 3.3927% | 0/20,000 in each run |

The active profiles show no consistent modulation cost difference at these percentiles; host timing varies between runs. A 20.3034% maximum occurred in one Random profile but remained below the 2.6667 ms callback deadline; its cause is unknown. Bypass-tail drain continues reading the existing ring. The bypass profiles use a primed delay tail and feed no new input while measuring. Desktop timings do not establish Android, Windows-device, or Fender DSP performance.

## Fender Big Green / Big Horn Fuzz control-role coverage — project-authored Two-Stage Fuzz (remeasured 2026-11-30)

The Tone Master Pro Model Guide v1.1.100 / Rev A names Sustain, Level, Tone, Blend, and Mids for Big Green and Big Horn Fuzz. Numeric ranges/defaults and circuit DSP are unpublished. TabletFX's Sustain 0–1 (0.65), Level −24…+12 dB (0 dB), Tone 0–1 (0.5), Clean signal Blend 0–1 (0), and Mids 0–1 (0.5) are project-authored. Clean signal Blend is 0=fuzz only and 1=clean only; this direction is not represented as Big Horn's fully-clockwise-full-effect convention. Firmware history was checked through v1.8.87 (2026-11-23); installed unit firmware is unknown.

On AMD Ryzen 9 5950X Release at 48 kHz stereo/128-frame callbacks (2.6667 ms deadline), 3,000 warm-up and 20,000 measured callbacks, default and high-Sustain profiles each missed 0/20,000 deadlines, allocated 0 times in processing, and used 152 B of native effect state. Values below are whole-processor callback budget percentages, not an isolated effect-only CPU delta:

| Profile | p50 | p95 | p99 | p99.9 | max | Misses |
|---|---:|---:|---:|---:|---:|---:|
| Default controls | 0.0368% | 0.0589% | 0.0638% | 0.2126% | 0.6431% | 0/20,000 |
| High Sustain | 0.0360% | 0.0559% | 0.0626% | 0.2153% | 0.8577% | 0/20,000 |

The focused HeadlessChrome 151 test played the existing local Guitar-TECHS stereo DI through Drive & fuzz ID 130 at 48 kHz. Dry RMS was 0.0592033 and fuzz RMS was 0.8684967; the capture confirms an output difference, not subjective quality or a Fender match. A 100% clean-signal Blend capture matched the dry output to approximately 2.66×10⁻¹⁶ RMS error after the control ramp. Active effect state was 140 B; the latest whole-chain measurement was 81,703,016 B and the fixed WASM heap was 100,663,296 B. The effect adds zero fixed latency. Native automated tests and the Windows MinGW shared-core/offline-renderer cross-build pass; native Windows runtime, device timing, and human listening remain untested.
## Line 6 Helix Stadium XL Nonlinear Reverb (2026-12-01)

The project-authored Reverb picker ID 135 / display 136 uses a fixed, preallocated eight-line network and shaped wet-tail envelope. Native state is 163,000 B at 48 kHz stereo; the focused browser/WASM report is 162,800 B active. The maximum project setting is 2 s decay plus 250 ms predelay and reuses the same fixed storage. The dry signal has zero fixed algorithmic latency; wet predelay affects only the effect path. Focused native tests verify no processing-time allocations.

`make bench-nonlinear-reverb` on an AMD Ryzen 9 5950X Release build measured 48 kHz stereo/128-frame callbacks against a 2.667 ms deadline. Native state was 163,000 B in both profiles. Callback time as a percentage of that deadline, p50/p95/p99/p99.9/max: default 0.3795/0.534412/0.639750/1.295290/5.928530%; maximum decay/predelay 0.382912/0.518663/0.633413/0.994538/2.295080%. These are isolated host measurements and do not predict tablet or other target-device load.

Latest rerun 2026-12-08 on the same host/build/callback settings: default p50/p95/p99/p99.9/max = 0.39225/0.4815/0.603/1.03016/1.99016%; maximum decay/predelay = 0.394125/0.46875/0.639413/1.28216/6.3789%. Both use 163,000 B native state with zero fixed dry-path latency; focused tests verify no processing-time allocation. These desktop callback-budget figures do not predict Fractal DSP use or Android/Linux/Windows target-device performance.

`make web-test-nonlinear-reverb` used the existing local stereo Guitar-TECHS DI, 48 kHz, 48,000 input frames, and 24,000 silent tail frames. In tail frames 48,000–71,999, Gaussian wet-vs-dry difference RMS was 0.0001256441 and Full-vs-Gaussian difference RMS was 0.0010776971. With bypass applied at frame 48,000, Trails On retained a 0.0003589833 difference from dry in that window; Trails Off residual was 0. The test-only worklet scheduler acknowledged the exact boundary at 96,000 interleaved samples. Active effect memory was 162,800 B. These are test-fixture output differences, not perceptual or device comparisons. Manual listening and physical-device/target-hardware checks remain open.

## Line 6 Helix Stadium XL Heliosphere-Inspired Delay (2026-12-01)

The project-authored Delay ID136 / display137 has fixed 2-second stereo ring storage: native effect state is 830,688 B and active browser/WASM effect memory is 830,472 B. It adds zero fixed input latency. Storage is allocated outside the audio callback and remains bounded across parameter settings; processing performs no heap allocation.

`make bench-heliosphere-delay` on an AMD Ryzen 9 5950X Release build used 48 kHz stereo, 128-frame callbacks, a 2.66667 ms deadline, 2,000 warmups, and 20,000 measured callbacks per profile. Native memory was 830,688 B in both profiles, with zero deadline misses. Callback time as a percentage of the deadline, p50/p95/p99/p99.9/max: default 0.22687/0.23363/0.35287/0.56588/5.09903%; maximum controls 0.22800/0.23404/0.34313/0.56325/3.79961%. These isolated desktop measurements do not predict target-device timing.

A subsequent `make bench-heliosphere-delay` run on 2026-12-01, using the same machine and callback setup, again reported 830,688 B native state, zero fixed latency, and zero deadline misses. Callback-budget percentages were: default p50/p95/p99/p99.9/max 0.26925/0.27379/0.41400/0.56363/1.04029%; maximum controls 0.27075/0.38250/0.41550/0.59250/86.47211%. The maximum-controls profile had one high maximum in this run; no cause is inferred. These isolated desktop measurements do not predict target-device timing.

`make web-test-heliosphere-delay` passed Headless Chrome 151 using the existing stereo Guitar-TECHS DI at 48 kHz, with 48,000 input frames followed by 96,000 silent frames. The picker reported Delay ID136/display137. Against the same-browser dry capture, the default processed output difference RMS was 0.0115951754 and the post-input tail-window difference RMS was 0.0049190668. Trails On retained that tail difference; Trails Off residual was 0. The active browser effect memory report was 830,472 B. These fixture comparisons establish code-path behavior only, not subjective quality or a Line 6 match. Manual listening, physical-device comparison, installed firmware, and Android/Linux/Windows target-device timing remain open.

On 2026-12-04, the browser smoke test added note-time UI assertions: dotted eighth at 90 BPM resolves to 500 ms, whole-note sync at 20 BPM caps at 2,000 ms, and switching back restores the 380 ms manual value. The test uses the fixture's appended zero-PCM window to check that Trails On emits a tail and Trails Off emits none; a same-browser dry capture was not used for this tail assertion because its sample alignment sometimes included DI signal in that window. The UI sends the resolved milliseconds through the existing 11-value message, so the update adds 0% audio DSP work, 0 B to native/WASM processor state, and zero fixed latency. This reports processor/callback cost only; DOM controls use a small amount of main-thread/UI memory.

The 2026-12-04 `make bench-heliosphere-delay` run used an AMD Ryzen 9 5950X Release build, 48 kHz stereo, 128-frame callbacks, a 2.66667 ms deadline, 2,000 warmups, and 20,000 measured callbacks/profile. Native state remained 830,688 B, fixed latency was 0 frames, and there were no deadline misses. Callback-budget percentages p50/p95/p99/p99.9/max were default 0.28837/0.38175/0.47213/1.03204/8.60122% and maximum controls 0.29325/0.44138/0.49991/0.76691/36.73972%. The maximum-controls profile had a high isolated maximum; its cause is unknown. This UI-only update adds no callback operations, and these desktop measurements do not predict target-device timing.

## Fractal FM9-family Crystal Echoes — project-authored granular pitch delay (2026-12-02)

The project-authored Pitch effect at picker ID 138 / display 139 uses two independent granular pitch-delay voices with bounded, preallocated histories. Native state is 2,139,832 B; active browser/WASM effect memory is 2,139,744 B. Processing makes no heap allocations and the dry path has zero fixed latency. Wet grains read backward through bounded history by up to 120 ms at 48 kHz; this is source look-back, not dry-path latency, and is separate from user-set delay. It does not track input notes or claim Fractal DSP/settings/sound parity. The November 2026 Fractal Audio Blocks Guide, printed p. 84, documents two pitch voices, reverse snippets, splice/delay timing, feedback routing, diffusion, and crossfade. That Crystal-specific section publishes no numeric ranges/defaults. Do not transfer limits from other Fractal pitch types. Exact FM9 Mark II Turbo applicability remains unknown.

`make test-crystal-echoes` passed its focused CTest (1/1), including independent voices, reverse snippet order, splice seam/crossfade continuity, DUAL/BOTH/PING-PONG feedback routing, bounded feedback decay/no sustained clipping, stereo, block invariance, reset, finite output, and no process allocation. `make windows-cross-build` passed the MinGW core/offline-renderer build with Crystal Echoes.

`make bench-crystal-echoes` on AMD Ryzen 9 5950X Release used 48 kHz stereo, 128-frame callbacks (2.6667 ms budget). Callback time as a share of the deadline, p50/p95/p99/p99.9/max: default 0.3019/0.3761/0.4879/0.7950/20.9293%; maximum project settings 0.4320/0.5393/0.6563/0.8423/3.2817%. Both observed maxima were below one callback budget. These isolated host measurements do not predict target-device performance.

`make web-test-crystal-echoes` passed the focused Headless Chrome browser/WASM Play check with the existing local stereo Guitar-TECHS direct-input fixture: 48,000 guitar frames followed by 96,000 silent frames at 48 kHz. The categorized Pitch row, ID 138/display 139, was disabled by default and exposed all 30 project controls. Wet-vs-dry output difference RMS during the guitar input was 0.0389442 (peak 0.1440469); the post-input 2 s tail-window difference RMS was 0.0122780. Active effect memory was 2,139,744 B (stage-only, not whole-chain memory). The offline CLI has no Crystal reference stage, so this web-only effect is excluded from CLI parity counts. Fixture measurements establish code-path behavior, not audible quality. Human listening, physical Fractal comparison, exact model/firmware matching, and target-device timing remain open.

## Line 6 Helix Stadium XL Dynamic Bloom Reverb (2026-12-01)

The project-authored Reverb picker ID 137 / display 138 has native state of 140,676 B and active browser/WASM effect memory of 140,476 B. Its delay lines and filters are preallocated; processing makes no heap allocations. Dry-path latency is zero. Infinity decay uses unity feedback with an explicit ±8 internal-state clamp to keep state bounded under maximum input; this is a project stability choice, not a Line 6 design claim.

`make bench-dynamic-bloom` on an AMD Ryzen 9 5950X Release build used 48 kHz stereo, 128-frame callbacks, a 2.667 ms deadline, 2,000 warmups, and 20,000 measured callbacks/profile. Callback time as a percentage of the deadline, p50/p95/p99/p99.9/max: default 0.295125/0.297787/0.561038/0.708375/2.26958%; maximum dynamics 0.310875/0.3135/0.508875/0.7755/1.59679%. These isolated desktop processor-call measurements do not predict target-device performance.

`make web-test-dynamic-bloom` passed the focused HeadlessChrome 151 WASM test using the existing local Guitar-TECHS direct-input guitar recording at 48 kHz. The fixture contains 48,000 guitar frames followed by 96,000 silent frames. Picker category/ID and Play/capture assertions passed; in the post-input tail window, wet-vs-dry difference RMS was 0.0032839882 with Trails On, while Trails Off residual was zero. Active effect memory was 140,476 B. The targeted test also checked bounded Infinity processing and the feedback-only duck, cut, and trails controls. These fixture results verify code-path behavior, not audible quality or Stadium similarity. Human listening, physical device comparison, installed firmware, and Android/Linux/Windows target-device timing remain open.

## Line 6 Crisscross Delay — project-authored web-only effect (2026-12-01)

At 48 kHz stereo, the native effect reports 1,536,376 B of state and the prepared browser/WASM effect reports 1,536,328 B. The two-second delay history is preallocated. The dry path is immediate with zero fixed latency, and processing performs no callback allocations.

`make bench-crisscross-delay` on AMD Ryzen 9 5950X Release used 48 kHz stereo, 128-frame callbacks (2.66667 ms budget), and 20,000 measured callbacks per profile. Callback time as a share of the deadline, p50/p95/p99/p99.9/max: default project settings 0.1815/0.1852/0.3101/0.4665/1.6410%; maximum project settings 0.1485/0.1545/0.1643/0.3623/1.8210%. These isolated desktop processor-call measurements do not establish target-device performance.

`make web-test-crisscross-delay` passed the focused Headless Chrome browser/WASM Play check using the existing local Guitar Techs stereo direct-input fixture: 48,000 guitar frames followed by 96,000 silent frames at 48 kHz. The picker reports Delay ID 139/display 140. Wet-vs-dry RMS difference over the captured output was 0.0586819419, wet peak was 0.3362829685, and natural post-input tail RMS was 0.0275221074. A sample-count scheduled bypass at the end of the 48,000 stereo input frames was acknowledged at 96,000 interleaved samples; Trails On tail RMS was 0.0279309626 and Trails Off residual was 0. Active effect memory was 1,536,328 B (not whole-chain WASM memory). The web-only effect is not part of the 79-stage native CLI parity set. Human listening, physical-device comparison, and target-device timing remain open.

## Fractal FM9 Mark II Turbo Custom Shifter — project-authored (2026-12-02)

The project-authored Pitch ID 146 has zero fixed dry-path latency. At 48 kHz, its test tone at 220 Hz reached a confirmed tracker note after 640 samples (13.33 ms), separate from audio-path latency and below the provisional 20 ms live-response target for that input tone only. Input transients and other pitches may respond differently; no polyphonic input tracking is established. Wet pitch history reads 1–960 samples behind; this read age is not additional fixed dry-path latency. Optional per-voice delay is a separate control.

On an AMD Ryzen 9 5950X, GCC 13.3.0, CMake Release, 48 kHz stereo with 128-frame callbacks (2.6667 ms budget), `make bench-fractal-custom-shifter` used 1,024 warm-up and 4,096 measured callbacks. The default effect profile averaged 382,528 ns (14.34% of budget), with p95/p99 19.60%/26.05%; processing allocated zero times. In the paired Formant Correction Off/On-at-zero-shift profiles, p50/p95/p99/p99.9/max budget use was 13.11/16.75/22.78/30.31/31.48% Off and 20.93/27.20/34.84/49.56/52.95% On; neither profile missed its callback deadline. The p95 increase was 10.45 percentage points. These are isolated desktop processor-call measurements, not whole-chain, vendor DSP, or target-device performance.

A later validation rerun on 2026-12-06 overlapped unrelated CPU-heavy local FFmpeg jobs. It measured Off p95/p99.9 at 24.85%/37.94% with one callback overrun, and On at 38.34%/59.25% with none. I rejected this rerun as an effect-performance comparison because host scheduling was contended; the dedicated run above remains the reported baseline. Target-device timing remains unmeasured.

Native owned memory is 676,128 B by default and 1,444,144 B with both voice delays at 2,000 ms. Browser/WASM telemetry is 667,240 B by default and 1,435,256 B at the same maximum. The native/WASM baseline differs by 8,888 B because of platform object layout; both report the same 768,016 B increment for the two 2 s delay rings. Zero-delay startup leaves the rings unallocated; changing delay controls allocates required ring storage on the control-message path, never in the audio render callback. Formant controls add 0 B and do not increase latency. Focused native and browser processing reported zero callback allocations.

`make test-fractal-custom-shifter`, `make test-fractal-chromatic-pitch`, `make web-test-fractal-custom-shifter`, and `make windows-cross-build` passed. The focused HeadlessChrome 151 browser test used the existing local prerecorded Guitar-TECHS stereo guitar DI at 48 kHz and captured five Play outputs; default effect memory was 667,240 B and two maximum delays raised it by 768,016 B. Formant Correction and +12-semitone envelope shift each produced distinct finite output without increasing memory. Manual listening, physical FM9 comparison, exact Mark II Turbo applicability, installed firmware, and target-device timing remain open; no Fractal DSP/settings/tracking/sound parity is claimed.

## Fractal Plex Detune subset — 2026-12-03

The existing Delay ID 76 offers a project-authored Detune-only mode. It shares the Plex Matrix Delay's preallocated history with the project Plex Shift subset; Detune fixes all semitone offsets at zero and applies per-line cents with Master Detune. Project Granule Length is bounded to 1–20 ms (default 5.333 ms); the 256 KiB pitch-history cap narrows the possible maximum at higher sample rates. The mode adds no fixed dry-path latency and performs no process-time allocation. The native object's complete allocated state for this Plex processor instance measured 1,312,400 B; this is the processor instance total, not incremental Detune-only memory. The browser smoke verifies audible-difference captures but does not report isolated WASM processor memory separately.

On AMD Ryzen 9 5950X, GCC 13.3.0, CMake Release, 48 kHz stereo with 128-frame callbacks (2.6667 ms budget), `make bench-fractal-plex-detune` used 3,000 warm-up and 20,000 measured callbacks per profile. The Detune-only profiles measured:

| Profile | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
|---|---:|---:|---:|---:|---:|---:|
| 1 voice, 2 ms granule | 0.1969% | 0.3968% | 0.6266% | 1.2372% | 29.9802% | 0/20,000 |
| 4 voices, 2 ms granule | 0.4009% | 0.9934% | 1.4487% | 2.2040% | 40.1917% | 0/20,000 |
| 8 voices, 2 ms granule | 0.6818% | 1.8139% | 2.5100% | 4.4277% | 81.2872% | 0/20,000 |
| 8 voices, 15 ms granule | 0.6968% | 1.7314% | 2.6596% | 3.5753% | 6.6531% | 0/20,000 |

The large isolated maxima are scheduler/host outliers; no profile missed its callback deadline. These are processor-call timings on this desktop, not whole-chain load or a prediction for mobile hardware. One, four, and eight voices run respectively at 0.397%, 0.993%, and 1.814% p95 of the callback budget in this test. `make test` and the focused local-guitar `make web-test-fractal-plex-detune` pass; `make windows-cross-build` passes the Windows MinGW core/offline-renderer build. A separate full `make web-browser-test` run still fails in its unrelated existing Through-Zero Flanger smoke; the focused Detune test passes. Human listening, Windows runtime/UI, Android/Linux/Windows device timing, exact FM9 Mark II Turbo applicability, and installed firmware remain unverified. No Fractal DSP/settings/latency/sound parity is claimed.

## Fractal Plex MUTE FX IN series bypass — 2026-12-05

`make test-plex-delay-bypass-metrics` ran the focused Plex Delay test in the Linux CMake Release build. The benchmark warmed the same 48 kHz stereo Plex processor for 16 active callbacks, then timed 10,000 `process_bypassed()` calls per block size with the project MUTE FX IN default. The CTest harness does not print the CPU model; percentages are isolated processor-call wall time divided by each callback deadline, not whole-chain CPU or a device prediction.

The processor reports 1,312,400 B of allocated state before and after both profiles (0 B persistent memory delta). MUTE FX IN uses a fixed 1,024 B stack scratch array for its zero-input tail blocks; this is the array size, not total compiler stack usage. The dry path has no added fixed latency. The focused native allocation guard observed zero allocations while processing.

| Stereo frames | Deadline | p50 | p95 | p99 | p99.9 | Max | State | Persistent delta | Fixed scratch | Deadline misses |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 64 | 1.333 ms | 0.336% | 0.4215% | 0.543% | 1.47758% | 5.06415% | 1,312,400 B | 0 B | 1,024 B | 0/10,000 |
| 128 | 2.667 ms | 0.332288% | 0.446625% | 0.586875% | 1.34704% | 3.50411% | 1,312,400 B | 0 B | 1,024 B | 0/10,000 |

The benchmark reports callback-cost fractions as percentages of the deadline, not as an absolute DSP hardware utilization measure. `make test-plex-delay-bypass-metrics` also passed the full 157-test native CTest suite, 13 fixture-safety tests, and docs validation; its verbose focused CTest output prints these measurements. The local prerecorded Guitar-TECHS DI browser Play smoke captured Mix-scaled dry output with relative RMS error 0 and an existing delay tail that decayed from 0.0185010 early RMS to 0.0130918 late RMS over the capture. `make windows-cross-build` compiled the MinGW shared core and offline renderer. Browser/native runtime on Windows, device CPU, and human listening remain unverified.

## Phrase Looper Double / Short Cut — 2026-12-03

On AMD Ryzen 9 5950X, GCC 13.3.0, CMake Release, the Phrase Looper was benchmarked with a maximum 192,000-frame (4 s) stereo loop and fixed effect memory of 3,072,152 B (3,072,000 B sample storage). Each profile used 256 warm-up and 30,000 measured 128-frame callbacks at 48 kHz; the callback budget is 2.666667 ms. Timed regions contain only `process()`: loop recording, Play/overdub setup and snapshots, and deterministic input-block regeneration are outside the timing. Values are percentages of that callback budget, not whole-chain or hardware CPU load.

| Profile | `process()` budget share p50 / p95 / p99 / p99.9 / max | Deadline misses |
|---|---:|---:|
| Stopped/idle with maximum loop loaded (no auto-record; pass-through early return) | 0.000750 / 0.001125 / 0.001125 / 0.001125 / 0.279000% | 0/30,000 |
| Playback, maximum loop | 0.022875 / 0.044625 / 0.051000 / 0.257625 / 0.992287% | 0/30,000 |
| Overdub, maximum loop | 0.027375 / 0.055500 / 0.062250 / 0.335250 / 8.849475% | 0/30,000 |

The stopped profile measures the current dry pass-through path; the project has no separate Phrase Looper bypass control. One-time `double_loop()` command timing was measured separately, with three warm-up and 101 measured operations: p50/p95/p99/max was 0.0279/0.0463/0.0503/0.0546 ms, with 0/101 longer than the 2.666667 ms callback budget. Native tests cover fixed memory and absence of callback allocations. These isolated desktop timings are not target-device or whole-chain guarantees; the large overdub maximum is a host timing outlier, still below the callback deadline.

The focused HeadlessChrome 151 browser/WASM smoke used local prerecorded Guitar-TECHS DI. Two passing time-gated captures produced 9,216 recorded → 18,432 doubled → 9,216 kept → 3,686 recut frames with Play RMS 0.08894536, and 11,264 → 22,528 → 11,264 → 4,505 frames with Play RMS 0.0819448273. The capture frame count and output RMS vary between runs because the smoke drives record/stop controls on a browser clock; the reported WASM effect memory remained 3,072,112 B in both runs. These are functional smoke captures, not repeatable timing or audio-quality measurements.

## Phrase Looper replacement Short Cut playback — 2026-12-06

The project-authored **Replace from playhead** command adds a two-tap replacement take to the existing Phrase Looper. The first tap pauses forward, full-speed cyclic playback and records a new suffix beginning at the current playback frame; the second tap ends capture, stops the transport, and makes playback start from the beginning of the edited phrase. Reverse, half-speed, one-shot, and pending-quantized states are rejected. This is a project interpretation of the XR1 manual's replacement-recording gesture, not a claim about XR1 behavior or DSP. Existing **Keep Prefix** remains a separate prefix-trim command.

At 48 kHz stereo, fixed native effect state is 3,072,216 B, including the same 3,072,000 B sample storage as before and 56 B additional object state. Browser/WASM effect state is 3,072,152 B. Replacement uses the existing two fixed sample buffers, adds no sample storage or fixed latency, and `process()` performs no allocation. Capture length remains bounded by the existing 192,000-frame loop capacity.

On AMD Ryzen 9 5950X, GCC 13.3.0, CMake Release, the latest benchmark run used 48 kHz stereo, a 128-frame callback (2.666667 ms budget), a two-second loop, 256 warm-up callbacks, and 30,000 measured callbacks per profile. Timed regions contain `process()` only; recording setup and deterministic input regeneration are outside timing. The contiguous-playback comparison measured p50/p95/p99/p99.9/max at 0.048000/0.067125/0.069750/0.512663/5.137650% of the callback budget. Split playback during the replacement-suffix splice measured 0.054750/0.085125/0.089250/0.469125/4.581488%, a p95 increase of 0.018 percentage points for the split path in this run. Both profiles had 0/30,000 deadline misses; neither approached the callback deadline. Desktop maximums varied substantially between runs, so interpret those as host-scheduling outliers. These are isolated processor timings, not full-chain CPU, target-device performance, or a glitch-free guarantee.

## Fractal Multi-Delay per-tap Ring Mod — processor-call benchmark (2026-12-04)

Latest make bench-fractal-multitap-global-mix run on an AMD Ryzen 9 5950X, GCC 13.3.0, CMake Release, 48 kHz stereo, 128-frame callbacks (2.6667 ms deadline), 3,000 warm-up and 20,000 measured callbacks. All four per-tap modulators used 713/887/1,109/1,427 Hz, per-line Mix 100%, Master Frequency 1.25×, Master Mix 100%. Ring Mod uses a sine/cosine recurrence and normalizes every 1,024 samples; it adds no sample buffer, fixed latency, or process-time allocation. The benchmark reports MultiDelay::memory_bytes(), which includes the full effect object and existing delay storage (525,048 B), not an isolated Ring Mod allocation.

| Profile | p50 / p95 / p99 / p99.9 / max of the 2.6667 ms callback budget | Deadline misses |
|---|---:|---:|
| Default stereo Multi-Delay | 0.1219 / 0.1973 / 0.2543 / 0.5734 / 6.7603% | 0/20,000 |
| Quad Parallel, all four Ring Mods active | 0.3836 / 0.4725 / 0.5989 / 0.9027 / 2.4042% | 0/20,000 |
| Quad Series, all four Ring Mods active | 0.1635 / 0.4328 / 0.5224 / 0.9068 / 1.8413% | 0/20,000 |

These measurements are isolated processor-call costs on this desktop CPU, not full-chain load, tablet/phone performance, or Fractal hardware DSP utilization. The native tests verify no allocations; local prerecorded stereo DI browser/WASM Play confirms changed output. Listening, hardware comparison, exact device firmware, and target-device timing remain open.

## Focused Multi-Delay Ring Mod benchmark (2026-12-23)

`make -s bench-multi-delay-ringmod` measured the existing `MultiDelay` processor on an AMD Ryzen 9 5950X, GCC 13.3.0, CMake Release. Both profiles used 48 kHz stereo, 128-frame callbacks (2.666667 ms deadline), 3,000 warm-up callbacks, and 20,000 measured callbacks. The Quad Parallel delay used 125/250/375/500 ms taps, 0.2 feedback per tap, zero cross-feedback, 50% overall delay Mix, and a 220 Hz stereo sine input at 0.4 amplitude. The disabled profile set every Ring Mod Mix and Master Mix to 0. The enabled profile used 55/440/880/1,760 Hz, 50% per-tap Mix, and 100% Master Mix. Timings cover `MultiDelay::process()` only; allocation accounting checks each process call.

| Profile | p50 / p95 / p99 / p99.9 / max (% of 2.666667 ms budget) | Deadline misses | Process allocations | `memory_bytes()` | Object bytes | Fixed added latency |
|---|---:|---:|---:|---:|---:|---:|
| Ring Mod disabled | 0.143 / 0.145 / 0.271 / 0.436 / 0.897 | 0/20,000 | 0 | 1,553,256 B | 1,864 B | 0 frames |
| Four Ring Mods, 50% each | 0.176 / 0.287 / 0.355 / 0.624 / 28.415 | 0/20,000 | 0 | 1,553,256 B | 1,864 B | 0 frames |

The benchmark also reports a 12,288,016 B delay-storage cap; `memory_bytes()` includes the full effect object and its existing delay storage. The enabled profile's maximum was 28.415% of the callback budget, with no deadline miss in this run. Treat this as one host-only processor-call measurement, not device CPU or full-chain performance. The durable checklist records separate Wine passes for the Windows WinMM CLI smoke (259.74 s) and Windows preset-graph host smoke (280.19 s); neither exercises this benchmark, and this checkpoint did not run it under Wine. Listening and hardware checks remain open.

## Sweep Delay Goose kernel checkpoint (2026-12-04)

The production Sweep Delay wrapper now calls the generated Goose kernel. At 48 kHz, stereo, 128 frames per callback (2.66667 ms budget), isolated measurements are:

| Profile | Goose p50 / p95 / p99 / p99.9 / max (% of callback budget) | C++ reference p50 / p95 / p99 / p99.9 / max (% of callback budget) |
| --- | --- | --- |
| Defaults, 2 s delay ceiling | 0.319 / 0.394 / 0.476 / 0.674 / 1.087 | 0.395 / 0.524 / 0.605 / 0.845 / 1.001 |
| Maximum bounds, 6 s ring, 2 s tap, Q=12, 10 Hz square | 0.369 / 0.497 / 0.562 / 0.783 / 0.803 | 0.386 / 0.549 / 0.773 / 1.331 / 1.517 |

These are callback-budget percentages for the isolated processor on the benchmark host, not a device DSP-meter reading or full-chain guarantee. The 20,000-callback production run measured mean/p95/p99/p99.9/max at 0.328/0.394/0.476/0.674/1.087% for defaults and 0.353/0.497/0.562/0.783/0.803% at maximum bounds. The production wrapper matched the C++ reference exactly across all 23 static profiles, including the 60,000-frame default and 98,400-frame maximum-bound renders. A separate 90,441-sample lifecycle/reconfiguration comparison had 203 near-zero differences (maximum absolute error 2.98e-8, RMS error 7.53e-10, maximum 85 ULP); static profile renders remained exact.

The production object plus stereo ring used 768,312 B at defaults and 2,304,312 B at the maximum bound. The C++ reference plus the same rings used 769,008 B and 2,305,008 B. Allocation instrumentation observed zero allocations over 128 callbacks for both default and maximum-bound profiles.

Native tests and 48 kHz browser/WASM playback of 48,000 stereo frames from the local prerecorded guitar DI passed. Headless Chrome capture matched the isolated native ID42 render with maximum absolute error 2.98e-8 and RMS error 1.06e-9. Windows MinGW cross-build passed; Windows runtime, Android NDK/device execution, and human listening remain unverified. The current default control vector is 350 ms, 25% feedback, 25% mix, 250–6,000 Hz sweep, Q 1.2, 0.5 Hz sine, 90-degree phase, Bandpass, with the remaining controls at their existing defaults.
*** End of File

### Repeated Goose-versus-C++ measurement — 2026-12-09

`make bench-sweep-delay-goose` passed on an AMD Ryzen 9 5950X using the
48 kHz stereo, 128-frame callback budget (2.66667 ms). The default profile ran
2,500 timed callbacks; the maximum-bound profile ran 1,250. The host harness
uses `-O2 -DNDEBUG -fno-fast-math`; the values below are isolated effect-call
times, not full-chain or hardware DSP utilization.

| Profile | Implementation | Mean (% budget) | p50 / p95 / p99 / p99.9 / max (% budget) | Effect memory | Callback allocations |
|---|---|---:|---|---:|---:|
| Default, 2 s delay ceiling | C++ ID42 reference | 0.7191 | 0.6675 / 0.7365 / 2.0517 / 6.7948 / 22.3510 | 769,008 B | 0 |
| Default, 2 s delay ceiling | Goose production wrapper | 0.5212 | 0.4748 / 0.5393 / 1.7940 / 12.4803 / 24.9168 | 768,312 B | 0 |
| Maximum, 6 s ring and 2 s tap | C++ ID42 reference | 0.5595 | 0.5667 / 0.8108 / 1.0485 / 2.4743 / 5.4455 | 2,305,008 B | 0 |
| Maximum, 6 s ring and 2 s tap | Goose production wrapper | 0.4557 | 0.4178 / 0.6169 / 0.8850 / 3.8401 / 13.4370 | 2,304,312 B | 0 |

All measured maxima stayed below one callback budget. Goose had lower mean and
p99 in both profiles, while C++ had lower p99.9 and maximum times in both
profiles on this run. The run therefore supports Goose for this Sweep Delay
kernel's average cost and exact static-profile output, but does not establish
better worst-case timing or a general language advantage. Static-profile
renders matched exactly; the 90,441-sample lifecycle/reconfiguration test had
203 near-zero differences, maximum absolute error 2.98e-8 and RMS error
7.53e-10. Timing outliers are host-sensitive; Android/Windows device timing
and listening remain unverified.

### Fresh repeat — 2026-12-23

`make -s test-sweep-delay-goose bench-sweep-delay-goose` passed on the AMD
Ryzen 9 5950X. The existing native build is Release with `-O3 -DNDEBUG`.
At 48 kHz stereo and 128 frames (2.66667 ms callback budget), the tests
passed the production/C++ parity matrix and the 90,441-sample reconfiguration
comparison (203 differing samples, maximum absolute error 2.98e-8, RMS
7.53e-10). Allocation instrumentation reported zero allocations over 128
callbacks for both implementations.

| Profile | Implementation | Mean (us) | p50 / p95 / p99 / p99.9 / max (us) | Mean (% budget) | Max (% budget) | Effect memory | Callback allocations |
|---|---|---:|---|---:|---:|---:|---:|
| Default, 2 s delay ceiling | C++ ID42 reference | 10.7872 | 10.430 / 11.800 / 17.581 / 22.750 / 25.510 | 0.404519 | 0.956625 | 769,008 B | 0 |
| Default, 2 s delay ceiling | Goose production wrapper | 8.8975 | 8.431 / 11.820 / 13.030 / 19.621 / 22.201 | 0.333656 | 0.832538 | 768,312 B | 0 |
| Maximum, 6 s ring and 2 s tap | C++ ID42 reference | 9.4128 | 9.340 / 14.051 / 16.200 / 21.740 / 21.971 | 0.352980 | 0.823913 | 2,305,008 B | 0 |
| Maximum, 6 s ring and 2 s tap | Goose production wrapper | 7.89299 | 7.720 / 10.760 / 11.400 / 17.540 / 18.750 | 0.295987 | 0.703125 | 2,304,312 B | 0 |

The Goose wrapper had lower mean time in both profiles (17.5% lower at
defaults and 16.1% lower at maximum bounds). Default p95 was effectively tied
(11.82 us Goose, 11.80 us C++); Goose was lower at default p99, p99.9 and max,
and across the maximum-bound percentiles. This is one CPU/build measurement
of these specific implementations, not a general language-performance claim
or a device/full-chain DSP estimate.

## Phrase Looper Half Time capture — 2026-12-05

**Project Phrase Looper Play Once (2026-12-05).** This is a transport command on the existing project-authored four-second, single-layer looper, not a separate effect. From Stopped it plays one recorded pass and stops at the wrap; when requested during playback it finishes the current pass then stops. Ordinary Play remains cyclic. Native tests cover one-shot completion and first-pass-recording/overdub transitions. Four HeadlessChrome 151 browser runs using prerecorded Guitar-TECHS DI passed: three implementer runs captured 65,536 full-speed / 32,768 Half Time frames (0.5 ratio), and the independent root run captured 66,560 / 32,768 (0.4923077) because browser polling advanced by one 1,024-frame quantum, within the 2% assertion. Play Once output RMS was 0.0924477, with stopped state 0 and post-wrap RMS 0; ordinary Play remained state 2 after two passes. Native processor memory was 3,072,160 B (3,072,000 B sample storage); the browser reported 3,072,120 B effect memory. Play Once adds no sample buffer, callback allocation, or fixed latency. The native 1,024-callback full-speed profile measured p50/p95/p99/p99.9/max 0.021000/0.094500/0.141000/0.243375/0.292125% of the 2.666667 ms budget; Half Time measured 0.014250/0.026625/0.033750/0.036000/0.974288%, with zero deadline misses. These are the existing full-speed and Half Time profiles, not a separate one-shot CPU measurement. `make windows-cross-build` passed. Manual listening and device timing remain open.
The XR1 User Manual V1.1.0 says Half Time plays back and records at half speed; it does not publish the capture method, model-specific range/default, DSP, or latency. TabletFX implements a default-off project mode that stores every other input frame (including the final odd endpoint when necessary) and uses the existing half-speed playback. Five input frames produce three stored frames. This is a project interpretation, not an XR1 algorithm claim.

On AMD Ryzen 9 5950X, GCC 13.3.0 Release, 48 kHz stereo with 128-frame callbacks (2.666667 ms budget), the latest diagnostic measured 1,024 callbacks per profile after warmup. Full-speed capture used 3,072,160 B total fixed memory and measured p50/p95/p99/p99.9/max at 0.034163/0.233625/0.301875/0.442163/1.583288% of the callback budget, with 0/1,024 deadline misses. Half Time used the same 3,072,160 B and measured 0.025875/0.039000/0.064125/0.093000/0.366375%, also with 0/1,024 misses. The prior build used 3,072,152 B, so the mode adds 8 B and no sample buffer. Native instrumentation found no `process()` allocations. These are short, isolated desktop diagnostics; run-to-run scheduler outliers vary, and the results are not whole-chain, tablet, or XR1 DSP guarantees.

The focused HeadlessChrome 151 browser/WASM test with local prerecorded Guitar-TECHS DI passed replacement capture and nonzero playback checks. Its latest time-gated run recorded 11,264 full-speed frames and 4,096 Half Time frames (ratio 0.364, playback RMS 0.05711); browser-clock timing makes those counts variable. The mode adds no fixed audio latency. Windows MinGW cross-build and focused native boundary tests passed. Real-device timing and human listening remain unverified.

## Fractal FM9-family Multi-Delay per-voice Chorus — callback benchmark (2026-12-05)

On an AMD Ryzen 9 5950X with GCC 13.3.0 / CMake Release, 48 kHz stereo and 128-frame callbacks (2.6667 ms budget), `make bench-fractal-multitap-global-mix` measured 3,000 warm-up and 20,000 callbacks. Both profiles used Quad Parallel, 10 ms base delay for every voice, rates 0.7/0.9/1.1/1.3 Hz, Master Rate 1.5× and Master Depth 1.25×. The active profile used 4 ms per-voice depth; the matched baseline used zero depth. The per-voice sine LFO recurrence adds no buffer, fixed latency, or processing allocation. Total `MultiDelay::memory_bytes()` is 525,192 B including the existing effect object and delay storage, 144 B above the previously recorded pre-chorus state.

| Profile | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
|---|---:|---:|---:|---:|---:|---:|
| Matched zero-depth baseline | 0.1418% | 0.2033% | 0.2940% | 0.5827% | 15.0533% | 0/20,000 |
| All four Chorus voices active | 0.5854% | 0.7009% | 0.9008% | 1.2158% | 6.7629% | 0/20,000 |

The active profile adds 0.4436 / 0.4976 / 0.6068 / 0.6331 percentage points at p50/p95/p99/p99.9 over that matched baseline. The 15.0533% baseline maximum is an isolated scheduling outlier; it remains below the deadline and did not recur at that level in the active profile. These are isolated host processor-call measurements, not total-chain use, device latency, or Fractal hardware DSP. Native allocation tests, phase-preserving live configuration checks, browser/WASM playback of local prerecorded stereo guitar DI, and the MinGW Windows cross-build pass. Listening, target-device timing, and physical FM9 comparison remain manual.

2026-12-06 retest with the same workload measured the matched zero-depth baseline at 0.1384/0.1414/0.2025/0.4354/0.9379% and all four Chorus voices active at 0.5096/0.5591/0.7046/1.0260/4.9557% p50/p95/p99/p99.9/max. Both profiles had 0/20,000 deadline misses. The active-minus-baseline differences were 0.3712/0.4177/0.5021/0.5906 percentage points. Memory remained 525,192 B, with zero process allocations and no added fixed latency. HeadlessChrome 151 reported active-Chorus difference RMS 0.0079623 at zero-frame alignment on the local Guitar-TECHS DI. Scheduler outliers vary between runs; all percentages are isolated desktop processor-call cost, not target-device or hardware DSP estimates.
An independent same-day rerun using the same parameters and callback counts measured baseline p50/p95/p99/p99.9/max at 0.1391/0.2209/0.2591/0.4999/0.9882% and four-voice Chorus at 0.5802/0.6780/0.8948/1.1940/2.2426%, with 0/20,000 misses in each profile. The active p95 delta was 0.4571 percentage points. State remained 525,192 B; processing remained allocation-free with zero added fixed latency. This spread across same-day runs is retained as host-timing variation, not a change in effect quality or target-device DSP.
## XR1 Wow Flutter descriptor-control rerun (2026-12-05)

After moving XR1 control-path default/range sanitation to its static parameter
descriptor, `make bench-xr1-wow-flutter` passed. The audio processing loop was
unchanged; this rerun confirms the effect's current callback budget and memory
cost, not a claim that descriptor access adds measurable DSP work. Percentages
are callback processing time divided by that block's deadline. Each profile ran
20,000 isolated processor callbacks with no deadline misses.

| Sample rate / channels | Frames / deadline | Effect state | p50 / p95 / p99 / p99.9 / max of deadline | Misses |
| --- | ---: | ---: | --- | ---: |
| 48 kHz stereo | 64 / 1.333 ms | 1,736 B (184 B object plus ring) | 0.05025% / 0.09525% / 0.12975% / 0.50550% / 2.61675% | 0 / 20,000 |
| 48 kHz stereo | 128 / 2.667 ms | 1,736 B (184 B object plus ring) | 0.04988% / 0.07275% / 0.10838% / 0.36566% / 1.15800% | 0 / 20,000 |

This is a Linux isolated processor-call benchmark. It is not total application CPU use, a Windows/Android device result, or a hardware comparison. The setter and descriptor lookup run outside `process()`; the audio callback remains allocation-free.

## Rock Box Boost descriptor UI follow-up (2026-12-06)

This change connects the existing Boost, Level, and parameter-smoothing controls
to the native descriptor and generated browser manifest. It does not change the
audio algorithm or `process()` path. Added per-instance state is 0 B; added
fixed latency and audio buffers are 0; incremental DSP use is 0.00% of the
callback budget by construction. This is not an absolute CPU measurement of the
existing Rock Box Boost processor. The browser's reported whole-chain state is
not per-effect memory and is unchanged by the descriptor metadata.

The native suite passed all 158 CTests, manifest verification covered four
descriptors, the browser/WASM playback suite passed with the local prerecorded
Guitar-TECHS DI, and the MinGW Windows build completed all 87 targets. No
manufacturer DSP/settings/sound parity is claimed.

## Rock Box Dist descriptor UI follow-up (2026-12-06)

Drive, Tone, Level, and parameter-smoothing metadata now comes from the native
descriptor and generated browser manifest. The Rock Box Dist DSP and
`process()` implementation did not change: added instance memory is 0 B,
added audio buffers and fixed latency are 0, and descriptor-only incremental
callback DSP is 0.00% by construction. This is not an absolute CPU measurement
of the existing Rock Box Dist processor.

`make test` passed all 158 CTests; generated-manifest verification covered five
descriptors; `make web-build` produced a 1,235,283-byte module; the full
`make web-browser-test` passed its local Guitar-TECHS DI playback and
browser/native comparisons; and `make windows-cross-build` compiled all 87
MinGW targets. Listening and physical device checks remain manual. No Line 6 or
Z.Vex algorithm, settings, or sound parity is claimed.

## Rhythm Tap Delay preset recall (UI-14d85)

Chrome played stereo DI at 48 kHz in 128-frame blocks. Recall of the learned free-time scene at zero mix returned dry audio within 1e−6 after settling. The sixteenth-note base at 150 BPM restored 100 and 300 ms arrivals with a −6 dB second tap. Both channels matched the filtered reference within 1.26e−8. No silent or nonfinite blocks crossed either switch. THRU bypass had zero sample error. The wet edit averaged 0.299% over 376 callbacks and recall averaged 0.306% over 368, both peaking at 37.5% on the coarse browser clock. This short run measures processing load, not hardware latency. Native tests compared both interval modes against the standalone effect.

## Pitch Sequence preset recall (UI-14d84)

At 48 kHz stereo and 128 frames, live activation passes the input through for the 256-frame pitch delay (5.33 ms), then blends into the aligned signal over 256 frames. Initial renders retain normal latency. Native tests checked each transition sample, reset, scene switching without callback allocations and standalone agreement. Chrome/WASM on Guitar-TECHS DI had finite nonzero transition blocks, exact dry bypass and zero error against delayed input on the 16-step, 175 ms, Mix 0% scene during its first step. Reported memory was 540,004 bytes.

The four-step base used shifts 0/+7/+12/+7, Glitch ±3 every 25 ms on step 2, Freeze 60 ms on step 3, eighths at 150 BPM, Glide 15 ms, Mix 75%, Level 100%. It averaged 22.92% over 301 callbacks with a **112.5% peak** during concurrent compilation. The short 16-step scene averaged 23.44% over 32 callbacks. Sustained deadline compliance needs a quiet host. Device latency is unmeasured.

## Porta Preamp preset recall (UI-14d83)

Chrome/WASM processed stereo Guitar-TECHS DI at 48 kHz in 128-frame blocks. With 21.5/9 dB gains and +3.5/−2 dB shelves, the recalled −24 dB scene and −7.5 dB base matched the two-stage saturation and EQ reference within 2.70 × 10⁻⁸ and 1.98 × 10⁻⁷ maximum sample error after settling. Both handoffs had finite nonzero blocks and bypass matched dry. Over 248 callbacks each the scene averaged 0.30% and the base 0.45% of the block budget (37.5% peak each, coarse timer). The block reported 120 bytes. Native graph switches matched standalone processing without callback allocations. Device latency remains unmeasured.

## Multi-Delay browser scene recall (UI-14d82c)

Chrome/WASM processed local stereo Guitar-TECHS DI at 48 kHz in 128-frame blocks. All six route transitions had finite nonzero output around the switch, without restarting playback. At 50% Mix, Quad-Tap reproduced hard-panned 75/150 ms echoes and Parallel reproduced 50/100 ms echoes within 5.63 × 10⁻⁹ maximum sample error. Bypass matched dry. Over 272 callbacks each, the block averaged 0.69% for Tap and 0.14% for Parallel (37.5% peak each, timer quantization applies). Reported memory was 1,553,176 bytes. Physical round-trip latency remains unmeasured.

## Multi-Delay native scene recall (UI-14d82b)

At 48 kHz stereo in 128-frame callbacks, the six routing modes matched the standalone effect within 10⁻⁶ outside crossfades on prerecorded Guitar-TECHS DI. The switch test checked samples against the dry/wet bounds during both handoffs and detected no callback allocations. These comparisons use 3, 5, 7 and 11 ms lines, 60% Mix and a +10 point global offset. Parameter lookup and delay allocation happen during graph preparation. This adds no sample format conversion.

With Comb off, Series needs a 26 ms lead (1,248 frames). The drain test accepted twice that lead plus 128 quiet frames and the tail ramp, and rejected one frame less. This tests admission of a drain request, not the full decay time of feedback. Windows cross-compilation passed. Device latency and live Windows audio remain unverified.

## Vibe preset recall (UI-14d81)

Chrome at 48 kHz and 128 frames reported 224 bytes. After recall, 4 Hz tremolo averaged 0.19% over 200 callbacks with a 37.5% peak. The 6 Hz window read zero at timer resolution. With Depth zero, Trem 80%, Spread 180° and Level 0.9, relative stereo errors were below 8.37 × 10⁻⁶ at 4 Hz and 3.68 × 10⁻⁶ at 6 Hz. Both transition windows contained finite nonzero blocks and bypass matched dry. Native graphs matched standalone processing with 65% phase depth in both modes. Device latency remains unmeasured.

## Dual-Engine Distortion preset recall (UI-14d80)

At 48 kHz and 128 frames, Chrome reported 160 bytes and 0.20% mean, 37.5% peak DSP time over 192 callbacks per manual route. The shorter recall windows registered zero at timer resolution. With Bass Boost and −6 dB output, maximum errors against the settled reference were 4.70 × 10⁻⁷ for Series and 1.25 × 10⁻⁷ for the 70/30 blend. Both recall windows had finite nonzero blocks. Bypass matched dry. Native graph output matched the standalone processor in both modes. Device latency remains unmeasured.

## De-Esser preset recall (UI-14d79)

Chrome at 48 kHz and 128 frames reported 96 bytes and 0.10% mean, 37.5% peak wet load over 377 callbacks. On prerecorded guitar, the zero-reduction scene and bypass matched dry in the measured windows. Restoring 2400 Hz, Q 0.8, −68 dBFS threshold, 15.5 dB cap and 0/50 ms attack/release matched a separate split-band calculation within 2.46 × 10⁻⁸ over 96,000 interleaved samples. Peak removed amplitude was 0.0244. The native preset graph matched the standalone processor. This test does not measure device latency or establish vocal intelligibility.

## Megatap Delay preset recall (UI-14d78)

The extended Chrome test filled its four-second buffer at 384,000 samples. A seven-second test capture now covers both recalls, randomized 64-tap playback and bypass. At 48 kHz and 128 frames, the block reported 1,027,816 bytes. The dense run averaged 1.30% with a 37.5% peak over 376 callbacks. The two-tap window read zero at timer resolution. After restoring the 125 and 225 ms repeats, maximum stereo reference error was 2.73 × 10⁻⁸. Both switch windows had finite nonzero blocks and bypass matched dry. Native graphs size delay storage to span plus predelay and matched full-capacity processing for two and 64 taps. This short test excludes device latency.

## Auto-Pan preset recall (UI-14d77)

Chrome at 48 kHz and 128 frames reported 104 bytes, 0.20% mean and 37.5% peak wet load over 380 callbacks. The free 1.75 Hz triangle scene and synced sine preset both switched with nonzero, finite blocks in the capture windows. At 120 BPM with eighths selected, three measured periods each lasted 12,000 frames. Maximum stereo power error on dual mono was 2.13 × 10⁻⁸. Bypass matched dry. Native graph audio matched standalone processing in both modes. The short run does not measure hardware latency.

## Ten-Tap Delay preset recall (UI-14d76)

Chrome at 48 kHz and 128 frames reported 768,400 bytes and 0.50% mean, 37.5% peak wet load over 375 callbacks. The ten-tap scene used 170 ms spacing with 25% base Mix and +25 points enabled. Returning to two synced taps restored 125 ms spacing and 100% wet. Both recall windows contained finite, nonzero blocks. Stereo sample errors against the two-tap reference stayed below 1.4 × 10⁻⁸. Bypass returned to dry with zero measured residual. Native graph output matched the ten-tap processor through the last repeat in both timing modes. These short checks do not measure hardware latency.

## Shuffling Looper preset recall (UI-14d75)

Chrome at 48 kHz and 128 frames reported 1,536,928 bytes, 0.58% mean and 37.5% peak over 390 wet callbacks. A stopped 25,600-frame take retained its capacity and twelve steps. The muted scene replay matched dry input exactly in the measured window. Restoring 75% playback produced a peak difference of 0.0761 from dry. The source and worklet stayed active. Native transport and processing allocated nothing in the focused test. These checks cover short runs and exclude physical switch timing and device latency.

## Auto-Swell Delay preset recall (UI-14d74)

Chrome at 48 kHz and 128 frames reported 770,016 bytes and 0.30% mean, 37.5% peak wet callback time over 376 callbacks. The closed swell peaked at zero against 0.0149 input. Live recall returned from the 280 ms manual swell scene to 200 ms synced dry plus echoes without stopping playback. Bypass spillover peaked at 0.0642. Native stereo graph output matched the standalone effect for both timings. These short browser measurements do not establish device latency or sustained CPU headroom.

## Harmonic Tremolo preset recall (UI-14d73)

Chrome WASM at 48 kHz stereo and 128 frames reported 112 bytes and 0.098% mean over 384 wet callbacks. The 37.5% peak is one coarse timer tick. On dual-mono guitar the free-rate scene with band swapping off produced identical channels. Restoring the synced 80% depth triangle produced a peak channel difference of 0.07445. The channel sum stayed within 1e−6 of 1.2× dry. Both recall windows kept the worklet and source with no silent blocks. Bypass had zero peak error. Native comparisons against free and synced reference processors covered 256-frame handoffs with no callback allocations. Smoothing changes the modulation ramp without delaying the dry signal.

## Resonant Delay preset recall (UI-14d72)

At 48 kHz stereo, 128-frame callbacks, a 125 ms echo at 1200 Hz and Q 3.5 matched an independent band-pass calculation on both channels. Maximum error was below 2.07e−8 after recalling zero feedback and below 1.23e−8 after restoring 45% feedback at 65% mix. Both switches kept the same source and worklet with no silent blocks around recall. Bypass returned sample-aligned dry with zero peak error. The coarse timer rounded to zero over 344 wet callbacks. UI-14c74 measured 0.10% average over 378 callbacks. Browser state stayed at 768,120 bytes. The setter reuses the 68-byte Enhancer control buffer. Native preset graphs now size their stereo ring for the scene, using 48,008 sample bytes for 125 ms versus 768,008 for two seconds. The native test compared both capacities through three repeats with no callback allocations.

## Stereo Enhancer preset recall (UI-14d71)

Chrome WASM stereo guitar at 48 kHz and 128 frames averaged 0.78% over 96 wet ADT callbacks (37.5% peak). The earlier UI-14c73 windows averaged 0.39% and 0%. A single 1 ms timer tick accounts for 37.5% of one block, so these short windows cannot establish a speed change. The worklet now reserves 68 bytes once for the 17 controls instead of allocating and freeing them per edit. The DSP state stayed at 5,308 bytes before and after the ADT switch. The focused switch measured a maximum step of 0.00555 against 0.02555 allowed, zero silent transition blocks and no worklet restart. Live Classic and ADT recalls changed both channels without silent blocks around either recall. Bypass peak error was zero. Classic and ADT deliberately offset one side. The preset path adds no buffering.

## Phrase Looper preset recall (UI-14d70)

At 48 kHz stereo with 128-frame callbacks, Chrome reported 3,072,248 bytes and 0.195% average over 384 playback callbacks (37.5% coarse peak). The stopped 25,600-frame take survived settings recall and a separate local slot round trip of 204,844 WAV bytes. Replay differed from dry by 0.04454 peak. Stop and bypass both returned sample-aligned dry audio with zero peak error. No new audio buffer or algorithmic delay was added to browser playback. The native graph prepares a separate loop per graph before switching. Record, Stop, Play and processing passed the allocation counter at unity and −20 dB. Quantized commands can still wait for a beat.

## Convolution Reverb preset recall (UI-14d69)

Chrome WASM at 48 kHz stereo with 128-frame callbacks used 420,564 reported bytes for a 250 ms mono WAV with taps at 0 and 200 ms. The first 193 callbacks averaged 3.50% of the block budget. Wet playback averaged 3.29% over 376 callbacks. Both peaked at 37.5%. This fixture adds zero algorithmic frames and does not measure the 10 s maximum or device round-trip latency. Bypass with tails reached a residual peak of 0.00514 and decayed within 250 ms. Clearing while stopped restored dry playback. The native 3 s WAV scene test verified allocation-free processing and rejected a mismatched digest without replacing the scene.

## Shimmer Reverb preset recall (UI-14d68)

At 48 kHz stereo and 128 frames Chrome reported 645,196 bytes. Mix zero initially played the default wet signal on startup. With the worklet initialization fix the same DI capture passed within 1e-6 of dry. Control writes reuse the WASM input buffer between blocks. The dry-mix window averaged 25% over 192 callbacks with a 112.5% peak. With 65% mix, 60% shimmer and +7.5 semitones, 376 callbacks averaged 22.34% and peaked at 75%. Coarse browser timing warrants a quiet-host check (UI-14d68b). The peak difference from dry after bypass was 0.00198 with tails enabled. This checks block bypass only. Preset replacement follows the host transition policy.

## Feedback Generator preset recall (UI-14d67)

Chrome at 48 kHz and 128 frames reported 1,024,660 bytes. Defaults averaged 2.73% over 192 callbacks. Octave up at 65% generated and 80% dry averaged 4.18% over 377 callbacks. Both peaked at 37.5% with coarse browser timing. The recalled oscillator RMS was 0.4391 solo and 0.4582 after subtracting the dry contribution on return. Bypass error was zero. Native stereo scene changes matched the reference with Dry Kill on and off. Presets store controls only. A fresh tracker needs a note and a 1,024-sample analysis frame (21.3 ms at 48 kHz) before the generated voice responds. Dry Kill can therefore leave silence during acquisition.

## Pitch Feedback Delay preset recall (UI-14d66)

Chrome at 48 kHz and 128 frames reported 2,795,728 bytes. Defaults averaged 24.74% over 194 callbacks. With 180 ms, 50% feedback, 65% mix and −4.5 semitones per repeat the mean was 23.04% over 376 callbacks. Both peaked at 75% with coarse browser timing. After recall the wet RMS measured 0.03041 per channel and bypass error was zero. The existing delay compensates for shifter latency when targeting repeat peaks. Native impulse timing and stereo scene transitions passed. These measurements exclude device latency.

## Grain Delay preset recall (UI-14d65)

Chrome at 48 kHz and 128 frames reported 895,044 bytes. Default settings averaged 0.78% over 192 callbacks. At 180 ms, 35% feedback, 65% mix, 120 ms grains, four overlaps, −7.5 semitones and 30 ms spray, the mean was 0.90% over 376 callbacks. Both peaked at 37.5% with coarse browser timing. Recalled wet RMS was 0.02183 on each channel. Bypass error was zero. The unchanged delay adds no new buffering for preset support. Native stereo guitar playback matched the reference through delayed repeats at −7.5 and +24 semitones with no callback allocations or dropout in the tested switches. Device latency remains unmeasured.

## Note Generator preset recall (UI-14d64)

Chrome measured 440 Hz before and after recall, RMS 0.14142 and zero bypass error. Removing the generator restored guitar. The unchanged oscillator needs no pitch detection or extra buffering. The 160-byte block measured below browser timer resolution over 376 callbacks. Keep UI-14c65's 0.10% mean and 37.5% peak as a timing reference. This does not measure device latency.

## Pitch Arpeggiator preset recall (UI-14d63)

At 48 kHz stereo and 128 frames, a switch into the waiting state at 0 dBFS
reproduced a silent block with input power 1.65. Triangle at phase zero muted
the voice. Idle shapes now use unity amplitude and center pan. Chrome verified
nonzero output through three recalls, equal waiting channels, zero bypass error
and the initial 256 stereo frames matching input within 1e-6 on reactivation.
A second 256 frames blend into the linked voice. Steady dry alignment remains
256 frames (5.33 ms) with about 26.7 ms pitch-control latency before host I/O.

For UI-14d63b use G Dorian, 65% Mix, 90% Level, shifts +3/+2/+4/+7,
infinite eighth notes at 100 BPM, manual Run, Triangle 40% and Ping-pong 70%.
The browser reported 1,022,460 bytes (+16 bytes for activation state).
UI-14c63 measured 24.66% mean / 75% peak over 368 callbacks. The first build
here measured 24.06% / 75% over 374. The final functional check measured
26.03% / 187.5% over 376. This exceeded the deadline. Sustained performance
and attribution remain open until a quiet-host comparison. The preset setter
reuses the WASM input buffer between callbacks instead of allocating per edit.

## Diatonic Harmonizer preset recall

Cold activation during browser playback and replacement of a native preset graph
pass input through for 256 frames, then blend into aligned harmony over 256 frames.
This avoids fading into an empty delay line. Initial renders retain the existing
256-frame dry delay (5.33 ms at 48 kHz). Pitch estimation takes additional time.
The native stereo DI graph test checks allocation-free scene changes. Chrome
kept 40 consecutive blocks finite and nonzero around each of three recalls,
matched the first 256 reactivation frames to dry within 1e-6 and measured zero
error on both bypasses. No device latency or spillover claim.

At 48 kHz stereo, 128 frames, G Custom at 65% wet averaged 24.43% of the
callback budget with a 75% peak over 376 callbacks and 1,022,220 bytes.
UI-14c62 recorded 26.34% mean and 75% peak over 383 callbacks at the same
settings. The additional four bytes track activation. Short samples on a
shared host cannot establish a speedup or sustained deadline margin.

## Four-band Resonator preset recall

Chrome at 48 kHz stereo, 128 frames, reported 31,156 bytes and 0.59% mean
callback budget during the dry Mix check (192 callbacks). Edited Manual at 50% effective
wet measured 0.80% mean over 376 callbacks. Both peaked at 37.5%. Manual and
Chord recalls each kept 40 blocks finite and nonzero on the same source and
worklet. THRU bypass error was zero. MUTE silenced the output and the next
rig without this effect matched dry input within 1e-6. The setter reuses the
input buffer between callbacks, removing the per-edit WASM malloc/free pair.
No extra delay stage was added. Hardware latency remains unmeasured here.

## Triple-Double Chorus preset recall

At 48 kHz stereo with 128-frame callbacks, Wide averaged 0.50% of the browser
callback budget over 376 callbacks (37.5% peak, 98,436 bytes, zero bypass error).
Wide stereo and Manual mono each kept 40 consecutive blocks finite and nonzero
across recall on the same source and worklet. After settling, only Wide stereo
had a difference between channels. The existing immediate dry path and fixed
72% dry blend are unchanged. This short check does not measure device latency.

## Dimension Chorus preset recall

Chrome at 48 kHz stereo and 128 frames reported 11,680 B and a coarse 0.10% wet average over 376 callbacks (37.5% peak). Earlier isolated Linux p95 was 0.0559% of the callback budget. Dry audio stays immediate. Recall restored D with 3+4 at 65% mix and −3 dB, then C with 3 at 50% and 0 dB. Each switch kept the same source and worklet with 40 finite nonzero blocks around recall. Bypass error was zero. Native scenes matched the standalone processor for both versions in modes 3 and 3+4 without callback allocations.

## Formant Filter preset recall

Chrome at 48 kHz stereo and 128 frames reported 676 B. Its timer could not resolve the wet cost over 368 callbacks. Earlier isolated Linux p95 was 0.0968% for Manual and 0.0975% for Expression. All 40 blocks around expression recall were finite and nonzero with the same source and worklet. Thru bypass error was zero. Mute intentionally silenced the bypassed stage. A subsequent rig without Formant Filter initially inherited Mute. Resetting absent Formant settings to defaults restored dry audio within 0.000001. Native scenes matched the standalone processor for Manual, LFO and software expression without callback allocations. Parameter smoothing takes 10 ms without adding a fixed audio delay.

## Sweep Delay preset recall

Chrome at 48 kHz stereo and 128 frames reported 768,292 B and a coarse 0.30% wet average over 376 callbacks (37.5% peak). Earlier isolated Linux p95 was 0.4046% of the callback budget. Dry audio stays immediate. Recall restored a 420 ms echo, 35% mix and a descending high-pass sweep at half notes, 100 BPM. All 40 blocks around recall were finite and nonzero with the same source and worklet. Wet RMS was 0.00144 left and 0.00094 right. Bypass error was zero. Native scenes matched the standalone processor at 1.25 Hz free and 80 Hz synced without callback allocations. The native graph rejects either endpoint above 45% of sample rate.

## Filtered Delay preset recall

Chrome at 48 kHz stereo and 128 frames reported 768,708 B. The timer could not resolve the dry cost over 192 callbacks. Earlier isolated Linux p95 was 0.1200% of the callback budget. Dry audio stays immediate. Recall restored 31.25 ms sync with 417 ms stored manual time, 42% feedback, 35% mix and 240–4500 Hz repeat filtering. All 40 blocks around recall were finite and nonzero with the same source and worklet. Both channels had wet audio and bypass matched dry within 0.000001. Native scenes matched the standalone processor in free and synced modes without callback allocations. The native graph rejects high cuts above 45% of sample rate.

## Modulated Delay preset recall

Chrome at 48 kHz stereo and 128 frames reported 768,236 B and a coarse 0.10% average over 376 callbacks (37.5% peak). Earlier isolated Linux p95 was 0.2963% of the callback budget. Dry audio stays immediate. Recall from a dry 10 ms sine setting restored a 380 ms triggered ramp with 14 ms depth, 1.25 Hz rate, 120° spread and 54% mix. All 40 blocks around recall were finite and nonzero with the same source and worklet. Wet RMS was 0.03065 left and 0.03042 right. Bypass error was zero. Native scenes matched the standalone processor for all four waveforms with no callback allocations. This check does not measure hardware latency.

## Ducking Delay preset recall

Chrome at 48 kHz stereo and 128 frames reported 768,240 B and a coarse 0.10% average over 376 callbacks (37.5% peak). Earlier Linux p95 was 0.1335% at defaults and 0.1838% with filtering and modulation. Dry audio stays immediate. Recall restored 62.5 ms sync, 430 ms stored manual time, random modulation and 16 dB attenuation at a −36 dB threshold. All 40 blocks around recall were finite and nonzero with the same source and worklet. Wet RMS was 0.00629 per channel and bypass retained a tail (peak difference from dry 0.0172). Native scene tests compared 0 and 16 dB attenuation against the standalone processor on stereo guitar with no callback allocations. Spillover across preset changes remains unverified.

## Reverse Delay preset recall

Chrome at 48 kHz stereo and 128 frames reported 1,536,216 B and a coarse 0.10% average over 376 callbacks (37.5% peak). The earlier isolated Linux p95 was 0.1710% of the callback budget. The dry path is immediate. The wet tap waits one snippet. At 100 BPM the dotted eighth restored 450 ms and an 18 ms crossfade after a 12 ms manual time had limited the control to 6 ms. All 40 blocks around recall were finite and nonzero with the same source and worklet. Both channels had wet RMS 0.00795 after the first snippet. Bypass retained a tail (peak difference from dry 0.0355). Native scene tests compared Run on and off against the standalone processor with no callback allocations. These checks do not establish tail continuity across preset changes.

## Step Filter preset recall

Chrome at 48 kHz stereo with 128-frame blocks reported 1,192 B of state. Its timer could not resolve processor cost over 376 callbacks. The earlier isolated Linux measurement was 0.1414% of the callback budget at p95. Bypass error was zero. Recall from dry to 65% band-pass mix at 180–4,750 Hz preserved the source and worklet with 40 finite nonzero blocks around the switch. Native graph tests verified the final step against the standalone processor with no callback allocations and rejected a cutoff above 40% of the sample rate. The filter adds no fixed buffering delay.

## Rhythmic Slicer preset recall

At 48 kHz stereo with 128-frame blocks, Chrome reported 132 B of state. Two short runs averaged 0.306% and 0.100% of the callback budget over 368 and 376 callbacks, both peaking at 37.5% with coarse timing. Zero depth settled to dry and bypass error was zero. Recall restored a 126 BPM eighth-note pattern at 45% depth. All 40 blocks around recall had finite nonzero energy with the same source and worklet. Partial depth avoids mistaking deliberate rests for dropouts. Native scene tests started inside step 16 to check its level against the standalone processor without callback allocation. The gate adds no fixed buffering delay.

## Ring Modulator preset recall

Chrome at 48 kHz stereo with 128-frame blocks reported 4,972 B for SSB Down with Bass tracking. Two runs averaged 2.194% and 1.751% of the callback budget over 376 and 364 callbacks, both peaking at 37.5% with coarse timing. With Mix at zero, captured input matched SSB Down after 31 frames (0.646 ms) and Classic after zero frames. Bypass error was zero. All 40 blocks around recall from Classic to tracked SSB Down had finite nonzero energy without restarting playback. Native scene tests matched Classic and both sidebands without callback allocation. The tracking analysis window affects response separately from this audio delay.

## Rotary Speaker preset recall

Chrome at 48 kHz stereo with 128-frame blocks reported 1,216 B of active state and an average 0.499% of the callback budget over 376 callbacks, peak 37.5% with coarse timing. Bypass error was zero. From dry playback, recalling Fast at 132 BPM, 0.75 beats per rotation and 72% mix kept the source and worklet running. All 40 captured blocks around recall had finite nonzero energy. Native speed scene switching matched the standalone processor without callback allocation. This check measures digital continuity only. Rotor acceleration and wet Doppler modulation remain part of the sound.

## Auto Swell preset recall

Chrome at 48 kHz stereo reported 1,100 B. Its timer could not resolve the work over 376 callbacks. The earlier isolated Linux processor and routing measurements at 128 frames gave p95 of 0.05513% for Block Input and 0.05588% for External Right. These exclude preset preparation. Across three recalls, each 40-block capture had finite nonzero energy with the same playback source and worklet. Only External right duplicated the left program. Bypass error was zero. Native tests checked sample agreement, mono rejection and no callback allocations. Attack shapes the onset and adds no fixed buffering delay.

## Harmonic Resonator preset recall

Chrome at 48 kHz stereo with 128-frame blocks reported 676 B and an average 0.299% of the callback budget over 376 callbacks, peak 37.5% with coarse timing. Bypass error was zero. Recalling 713 Hz, 6.25 s, 64% brightness and 72% wet from dry kept the same source and worklet. All 40 blocks around recall had finite, nonzero energy and settled audio differed from dry. The existing 10 ms coefficient ramp adds no fixed delay. This check does not measure hardware latency or prove complete tail preservation.

## Bit Crusher preset recall

Chrome at 48 kHz stereo with 128-frame blocks reported 36 B and an average 0.100% of the callback budget over 376 callbacks, peak 37.5%. The timer is coarse. Bypass error was zero. Recalling 8 bits, ÷4 and 65% wet from dry changed the captured signal with continuous nonzero blocks and the same source and worklet. The processor adds no fixed delay. The divisor holds each sample for four frames. No hardware round-trip measurement was made.

## Static Notch Filter preset recall

Chrome at 48 kHz stereo and 128 frames measured 80 bytes of WASM state,
0.343% average and 37.5% peak callback load over 328 blocks before recall.
Earlier isolated Linux p95 was 0.0825%. Zero mix matched the guitar DI
within 1e-6. Recalling 72% wet kept the source and worklet running with
40 finite, non-silent blocks and output distinct from dry. Bypass error
was zero. Native scene output matched a separate filter without callback
allocations. These checks do not measure hardware latency.

## Five-band parametric EQ preset recall

Chrome at 48 kHz stereo and 128 frames measured 872 bytes of WASM state,
0.399% average and 37.5% peak callback load across 376 blocks before recall.
Earlier isolated Linux p95 was 0.1005%. The browser recalled a bypassed
850 Hz band in Solo, then the full EQ. Each transition kept the source
and worklet running with 40 finite, non-silent blocks. Final bypass
matched dry exactly. Native scene processing matched independent EQ
instances without callback allocations. Hardware latency remains open.

## Bass graphic EQ preset recall

The 48 kHz stereo DI test recalled four bands then seven without replacing
the source or worklet. Each recall window had 40 finite, non-silent
128-frame blocks and the processed signal differed from dry. Native scene
switches matched separate four- and seven-band instances with no callback
allocations. Chrome reported 908 bytes of state and approximately 0.20%
average callback load across 192 blocks before recall. Earlier isolated
Linux seven-band p95 was 0.1316%. Neither figure measures switch peaks
or hardware latency.

## Pedal wah preset recall

At 48 kHz the browser restored 73% position from 21% on stereo guitar DI.
The same source and worklet delivered 40 finite, non-silent 128-frame
blocks around recall. Wet audio differed from dry and bypass error was zero.
The native scene test matched a separate wah instance without callback
allocations. Earlier isolated Linux p95 was 0.0548% of the callback budget.
Chrome reported 96 bytes of WASM state and no measurable time over 374
callbacks. Its timer cannot resolve this cost. Hardware latency remains open.

## High-pass and Low-pass preset recall

On 48 kHz stereo guitar DI the browser recalled 317 Hz High-pass and
1357 Hz Low-pass after edits to 600 Hz. Each recall kept the source and
worklet running with 40 finite, non-silent 128-frame blocks and a wet
signal distinct from dry. Native scene output matched separate filter
instances without callback allocations. The existing 256-frame cutoff
crossfade adds no block of buffering. Earlier isolated Linux p95 costs
were 0.0375% and 0.0379% respectively. Those figures exclude switching.
The browser uses 136 bytes of filter state per block.

## Noise Gate preset recall

Chrome replayed stereo DI with the left channel attenuated. Gate settings
recalled at −68 dB threshold, −96 dB attenuation, 4.5 dB hysteresis and
5/40/120 ms attack/hold/release. Block input → External right → Block input
kept the same source and worklet. All 40 stereo blocks around each recall
had finite nonzero energy. Only External right produced matching channels.
Native processing matched the independent gate instance with no callback
allocations. The earlier isolated Linux p95 of 0.0390% and 64-byte gate size
exclude routing and handoff. This test does not measure hardware latency.

## Pedal compressor preset recall

The live stereo DI test changed 45/45/25% and 0 dB to 42/60/35% and −2.5 dB.
It recalled Block input → External right → Block input without replacing
the playback source or worklet. Each window contained 40 finite, non-silent
128-frame blocks. The two channels converged only for External right.
Native graph processing passed the allocation check. The earlier isolated
Linux p95 of 0.1189% and 72-byte effect size exclude preset switching and
routing. These checks do not measure end-to-end latency or prove click-free playback.

## Optical and FET preset recall

The Chrome tests attenuated the left channel of the dual-mono DI by 20 dB in memory. Each compressor switched from block input to external right and back. Each of three recalls retained the source and worklet with 40 finite, nonzero blocks. The output channels matched only when the right input keyed compression. Native tests compared both detectors to standalone processing, rejected active external keys on mono and observed zero callback allocations. Active external detection adds one shared float per prepared frame (512 B at 128 frames) plus wrapper and vector metadata, with no delay line. The earlier isolated Linux 48 kHz stereo baseline measured 0.1545% p95 for Optical and 0.1043% for FET. Those readings exclude external routing and switching.

## Tremolo preset recall

Chrome stereo DI playback continued through bypass and recall, each with 40 nonzero 128-frame blocks. The old enable order used 270° instead of the incoming 90° and failed at 12% of the first cycle. Both channels now match dry bypass and the expected 10 Hz square pulse away from transitions within 1e-5. Native scene entry matched a separately engaged processor without callback allocations. The existing square 50% duty profile measured 0.028% p95 at 48 kHz and 128 B state with zero fixed latency. That benchmark excludes switching and differs from the 40% duty recall test.

## Phaser preset recall

The Chrome stereo guitar test checked 40 nonzero 128-frame blocks around each of two recalls, with no source or worklet restart. After 2,048 frames, the fixed 900 Hz preset matched a six-stage all-pass reference within 1e-5 on both channels at −0.25 feedback and 55% effective mix. Native free and synced scenes matched the standalone processor without callback allocations. Recall reuses the existing Phaser with zero fixed delay. The earlier default stereo benchmark measured 0.141% p95 at 48 kHz and 296 B native state, excluding switching.

## Flanger preset recall

Chrome played stereo guitar continuously through two recalls. Each check covered 40 nonzero 128-frame blocks around the switch, with the same source and worklet. After 2,048 frames both channels matched the 40% wet static 0.5 ms comb or the zero-effective-mix dry reference within 1e-5. Native scenes also matched the standalone moving sweep and Filter without callback allocations. Recall adds no signal stage. The earlier isolated Filter benchmark measured 0.0311% p95 at 48 kHz stereo, excluding switch overhead.

## Chorus preset recall

The Chrome stereo DI test switched from 125% width and 50% effective wet mix to a dry mono fold. All 40 surrounding 128-frame blocks had finite, nonzero energy. Both channels matched the input average within 1e-5 after 2,048 frames. Playback kept the same source and worklet. Native scene switching matched the standalone three-voice effect after the fade without callback allocations. Recall reuses the existing delay lines and adds no processing stage. The earlier single-voice benchmark measured 0.076% p95 at 48 kHz stereo and 12,472 B of native state. That figure excludes switch overhead.

## Vibrato preset recall

At 48 kHz, recalling zero depth from 0.42 ms at 6.2 Hz and 65% wet retained the 96-frame center delay. After the 480-frame smoothing interval, the browser output matched the expected dry/delayed blend within 2.2e−8 on stereo Guitar-TECHS DI. All 18 inspected 128-frame blocks around recall had finite, nonzero energy. The same player and worklet stayed active. WASM reported 1,664 B of effect state. This is a focused transition check, with device timing still open.

## XRecer XR1 Mice Distortion — project-authored effect (2026-12-06)

Preset recall on 48 kHz stereo Guitar-TECHS DI kept the same source and worklet. After allowing 2,048 frames for the 15 ms ramp and reference warmup, peak absolute error against the soft clip and one-pole reference was below 7.3e−8 per channel. Bypass error was zero. This check covers settled samples and does not measure switch latency or worst-case callback load.

The XR1 User Manual V1.1.0 (November 2026) Effects List puts Mice Distortion
under Advance Overdrive and names Pro Co RAT as its reference. The manual does
not provide model-specific controls, bounds, defaults, circuit/DSP, or latency.
TabletFX's Drive & fuzz ID 151 / display 152 is a separate project-authored
implementation: Distortion 35% (0–100%), Filter 25% (0–100%; increasing the
control lowers the high-cut frequency), Volume 0 dB (−24…+12 dB), project-only
Mix 100% (0–100%), and project-only parameter smoothing 10 ms (0–100 ms). The
cubic soft clip and logarithmic 600–18,000 Hz cutoff mapping are project
choices; the cutoff is capped at 0.45× the active sample rate. There is no
XR1/RAT circuit, DSP, setting, or sound-parity claim. The manufacturer source
is the [XR1 User Manual V1.1.0 Effects List](https://wiki.xrecer.com/docs/effect-list/index.html).

Native state is 104 B. The browser reports 92 B of active effect state in its
fixed 96 MiB WASM heap. The native and WASM dry paths add 0 fixed frames of
latency; the native `process()` path performs no allocations or locks. The WASM
processor object is allocated lazily on the control path when enabled, rather
than in the audio callback. `make test-mice-distortion`,
`make effect-descriptor-manifest-verify`, `make web-test-mice-distortion`,
`make test`, and `make windows-cross-build` passed. The focused browser test used
the existing local Guitar-TECHS stereo DI at 48 kHz; its changed-parameter
capture had RMS 0.5062, peak 0.7079, and difference RMS 0.4649 from the dry
capture. This verifies that the project effect runs in the browser; it is not a
subjective tone or hardware-parity evaluation.

`make bench-mice-distortion` on an AMD Ryzen 9 5950X, GCC 13.3.0 Release, 48 kHz
stereo with 128-frame callbacks (2.66667 ms deadline), measured 20,000 callbacks
per profile. CPU cost is isolated processor time divided by the callback
deadline:

| Profile | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
|---|---:|---:|---:|---:|---:|---:|
| Defaults | 0.02925% | 0.04613% | 0.05025% | 0.22163% | 2.27179% | 0/20,000 |
| Maximum Distortion / darkest Filter | 0.02738% | 0.04238% | 0.04725% | 0.05813% | 0.29250% | 0/20,000 |

The maximum observed default callback used 2.27179% of the budget; all samples
met the deadline. These are Linux desktop processor-call measurements, not
whole-chain CPU, Android/Windows device timing, or a hardware DSP-meter reading.
Human listening, physical XR1/RAT comparison, installed XR1 firmware, and
target-device runtime/timing remain manual or unknown.

### Windows WASAPI host route (2026-12-11)

The live host exposes the existing project-authored effect as
`--effect mice-distortion`, with project defaults and bounded CLI controls.
This adds no picker row or effect-processing stage beyond the selected Mice
Distortion processor. At 48 kHz stereo/128 frames, effect state is **104 B**
and the WASAPI processor object is **5,680 B**; fixed sample latency remains
zero. A 1,024-callback Linux Release smoke measured p50/p95/p99/max at
**0.0600/0.0604/0.0893/0.8336%** of the 2.667 ms deadline, with **0/1,024**
misses and **0** callback allocations. The measurement includes the full
processor callback, output EQ, limiter, and host wrapper; it excludes Windows
endpoint/COM/device scheduling and is not an isolated effect-only CPU delta.

The callback processed 48,000 frames of the existing local Guitar-TECHS stereo
DI with output-vs-dry RMS difference **0.14113123**, shared-DSP comparison RMS
error **0.00000000**, and zero callback allocations. `make -s
test-windows-host`, `make -s windows-cross-build`, and full `make -s test`
(168/168 CTests) pass. Physical Windows playback and listening remain manual;
these project measurements do not establish XR1 or RAT parity.

## XR1-inspired Phrase Looper Single Play transport — 2026-12-06

The official XR1 User Manual V1.1.0 Looper page (checked 2026-12-05) documents Single Play as a state-dependent transport: from stopped, play once; while playing, finish the current pass and stop; during first-pass recording, finish/save then play once; during overdub, finish/save and stop at the pass end. This is a manual revision, not installed-firmware evidence, and applicability to Simple Looper remains unknown. The FAQ does not identify the Quantize block variant or publish subdivisions/defaults or tempo-change behavior. [XR1 Looper manual](https://wiki.xrecer.com/docs/looper/index.html) · [XR1 FAQ](https://www.xrecer.com/pages/faq)

**Correction to the 2026-12-05 Play Once note above:** the project command starts a one-shot from the loop beginning (or end in reverse); invoking it while already playing restarts that one-shot. It does not finish the current pass. The new project-authored **Single Play** control implements the four XR1-documented transport cases above while retaining Play Once's existing restart behavior. This is functional inspiration only, not XR1 UI, DSP, firmware, or sound parity.

Single Play's active-playback diagnostic on AMD Ryzen 9 5950X, GCC 13.3.0 Release, 48 kHz stereo, 128-frame callbacks and a 2.666667 ms deadline measured 1,024 callbacks (192,000-frame loop, after warmup) at p50/p95/p99/p99.9/max 0.025125/0.025500/0.026625/0.040500/0.043125% of the callback budget, with 0/1,024 deadline misses. This is an isolated `process()` measurement, not total-chain or target-device DSP use. Current native state is 3,072,216 B (3,072,000 B sample storage) and browser/WASM effect memory is 3,072,152 B; Single Play adds no measured state bytes, sample storage, process-time allocation, or fixed audio latency.

The Single Play focused HeadlessChrome 151 smoke on local prerecorded Guitar-TECHS DI completed the current 26,214-frame pass in 227.835 ms, with active playback RMS 0.044411 and post-wrap RMS 0; browser/WASM effect memory was 3,072,152 B. Native tests cover stopped, active cyclic playback, first-pass recording, overdub, quantized stop, restart distinction, fixed memory, and zero callback allocations. `make windows-cross-build` verifies compilation only; Windows runtime, listening, target-device timing, and XR1 hardware comparison remain manual.

## Project-authored Step Tremolo benchmark (2026-12-06)

`make test-step-tremolo` passed (CTest 1/1). `make bench-step-tremolo` measured the project-authored Step Tremolo on an AMD Ryzen 9 5950X Linux Release build at 48 kHz stereo with 128-frame callbacks (2.6667 ms budget), using 3,000 warm-up and 20,000 measured callbacks per profile. The benchmark reports the `process()` call only; input copying and setup are outside the timed interval. Native state is 136 B, fixed audio-path latency is 0 frames, and all three runs recorded zero `process()` allocations and zero callbacks over the deadline. Three runs are retained because host scheduling varies; maxima were 10.289%, 48.173%, and 21.895% for defaults, and 7.280%, 21.868%, and 0.855% for stress, all below the deadline. These are isolated desktop processor-call measurements, not whole-chain or target-device DSP. `make windows-cross-build` passed and compiled the MinGW benchmark executable; Windows runtime timing was not tested. Manual listening and target-device measurements remain open.

| Profile | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
|---|---:|---:|---:|---:|---:|---:|
| Project defaults (4 Hz, 75% depth, 8 steps, 4 ms transition), run 1 | 0.018% | 0.033% | 0.038% | 0.238% | 10.289% | 0/20,000 |
| Project defaults, run 2 | 0.023% | 0.043% | 0.068% | 0.433% | 48.173% | 0/20,000 |
| Project defaults, run 3 | 0.021% | 0.030% | 0.036% | 0.065% | 21.895% | 0/20,000 |
| Stress (20 Hz, full depth, 16 alternating steps, 100 ms transition), run 1 | 0.027% | 0.038% | 0.064% | 0.308% | 7.280% | 0/20,000 |
| Stress, run 2 | 0.023% | 0.079% | 0.126% | 0.381% | 21.868% | 0/20,000 |
| Stress, run 3 | 0.024% | 0.037% | 0.045% | 0.067% | 0.855% | 0/20,000 |

### Windows WASAPI host follow-up (2026-12-11)

The Windows live host now selects the existing project-authored Step Tremolo (ID 97) and applies its project controls before the callback starts. On an AMD Ryzen 9 5950X Linux Release build at 48 kHz stereo / 128-frame callbacks (2.6667 ms budget), a fresh 3,000-warm-up / 20,000-callback benchmark measured only the shared effect's `process()` call. The native Step Tremolo state is 136 B; fixed latency and process allocations are zero. Both profiles had 0/20,000 deadline misses. The p95 values are 0.017% of the callback budget at defaults and at the 20 Hz / full-depth / 16-step / 100 ms transition stress setting. These are isolated Linux desktop processor-call measurements, not whole-host, Windows endpoint, or target-device CPU guarantees.

| Profile | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
|---|---:|---:|---:|---:|---:|---:|
| Defaults (4 Hz, 75% depth, 8 steps, 4 ms transition) | 0.014% | 0.017% | 0.026% | 0.030% | 0.453% | 0/20,000 |
| Stress (20 Hz, full depth, 16 steps, 100 ms transition) | 0.016% | 0.017% | 0.024% | 0.031% | 0.814% | 0/20,000 |

The WASAPI host regression and MinGW cross-build pass. Physical Windows endpoint timing/playback, human listening, and sustained Android/Linux/Windows device timing remain manual.

## Phrase Looper split replacement playback — 2026-12-07

`make bench-phrase-looper` on an AMD Ryzen 9 5950X Linux Release build compared a contiguous two-second loop with a 96,000-frame Short Cut split at frame 48,000. Both profiles used 48 kHz stereo, 128-frame callbacks (2.666667 ms deadline), 256 warm-up callbacks, and 30,000 measured callbacks. The fixed looper state remained 3,072,216 B. The split source reads replacement samples from the existing history buffer; it adds no sample storage or fixed audio latency.

| Profile | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
|---|---:|---:|---:|---:|---:|---:|
| Contiguous playback | 0.027375% | 0.049875% | 0.065250% | 0.336750% | 0.754913% | 0/30,000 |
| Short Cut split playback | 0.045000% | 0.069375% | 0.094125% | 0.412500% | 1.470413% | 0/30,000 |

Split playback raised p95 callback use by 0.0195 percentage points in this run. Native tests verify sample correctness and allocation-free processing. These isolated desktop processor-call measurements do not predict Android, Linux, or Windows device performance; human listening and physical XR1 comparison remain open.

Repeat run on the same Ryzen 9 5950X Release build, with the same 48 kHz stereo / 128-frame callback shape and 30,000 measured callbacks per profile: contiguous p50/p95/p99/p99.9/max was 0.025125/0.038250/0.045375/0.070125/0.852413% of the 2.666667 ms deadline; split playback was 0.030375/0.030750/0.035625/0.064875/1.129163%. Both had 0/30,000 deadline misses and 3,072,216 B fixed state. This repeat produced a lower split p95 than the contiguous p95, illustrating run-to-run timing noise; it is recorded without treating the difference as an optimization or a device guarantee.

## Fractal FM9-family Feedforward Comb mode — 2026-12-08

The November 2026 Fractal Audio Systems Blocks Guide (printed p. 45) documents the Stereo Filter's Feedforward and Feedback Comb types, Delay Time 0–40 ms, and qualitative Depth behavior. It provides no numeric Depth range/default, exact tap equation/polarity, or DSP/latency measurements. The guide describes blocks for Axe-Fx III/FM3; FM9 downloads list v12.0 for Original/Turbo but do not name Mark II Turbo. Exact Mark II Turbo applicability and installed firmware remain unknown. See the comparison section in `FLAGSHIP_EFFECT_COMPARISON.md` for source links and control qualifications.

TabletFX reuses the existing Stereo Filter at picker ID 96: no effect row, delay storage, or state was added. The native object reports 38,968 B at 48 kHz stereo before and after selecting comb mode; `process()` performs no allocations. Fixed dry-path latency is 0 frames. The project Feedforward Comb uses its existing positive-tap equation and project-authored 0–1 Depth scale (0.5 default). Its zero-time tap coincides with the input. Feedback Comb displays/accepts 0 ms but internally uses at least one sample to avoid an algebraic loop. The browser hides LFO controls for comb types, matching the processor and the guide's documented LFO type scope. These behaviors are project choices, not Fractal settings or DSP parity.

The browser smoke used the existing local 48 kHz stereo Guitar-TECHS DI fixture, category picker index 96, and Play capture. One invocation stopped before the comb assertions at the existing Touch-Wah Physical Input comparison with zero difference RMS; four fresh invocations passed. The test now allows up to three independent source-comparison capture pairs and still fails if the routes never produce a measurable difference. The Windows MinGW build is compile-only; native Windows playback has not been tested.

The benchmark measured only the `StereoFilter::process()` call on an AMD Ryzen 9 5950X Linux Release build, 48 kHz stereo, 128-frame callbacks (2.666667 ms deadline), 3,000 warm-up and 20,000 measured callbacks per profile. Percentiles are processor-call elapsed time divided by the callback deadline:

| Profile | Run | p50 | p95 | p99 | p99.9 | Max | Deadline-sized samples |
|---|---:|---:|---:|---:|---:|---:|---:|
| Existing-filter baseline (Low-pass) | 1 | 0.2573% | 0.2771% | 0.5194% | 3.4943% | 561.9778% | 2/20,000 |
| Feedforward Comb default (5 ms / 0.5) | 1 | 0.2603% | 0.3075% | 0.4602% | 1.9340% | 118.8445% | 1/20,000 |
| Feedforward Comb max delay/depth (40 ms / 1.0) | 1 | 0.2516% | 0.2786% | 0.3945% | 1.5904% | 65.1501% | 0/20,000 |
| Feedforward Comb zero delay / max depth | 1 | 0.2404% | 0.4328% | 0.7219% | 4.2500% | 63.5586% | 0/20,000 |
| Existing-filter baseline (Low-pass) | 2 | 0.2772% | 0.4290% | 0.5152% | 3.8360% | 101.3210% | 1/20,000 |
| Feedforward Comb default (5 ms / 0.5) | 2 | 0.2561% | 0.3349% | 0.4965% | 1.8057% | 35.7662% | 0/20,000 |
| Feedforward Comb max delay/depth (40 ms / 1.0) | 2 | 0.2591% | 0.3919% | 0.6105% | 1.2552% | 18.5754% | 0/20,000 |
| Feedforward Comb zero delay / max depth | 2 | 0.2441% | 0.4136% | 0.9927% | 4.1364% | 43.9298% | 0/20,000 |
| Existing-filter baseline (Low-pass) | 3 | 0.2389% | 0.4107% | 0.4969% | 6.0009% | 235.6339% | 2/20,000 |
| Feedforward Comb default (5 ms / 0.5) | 3 | 0.2352% | 0.5138% | 0.6454% | 2.8411% | 37.3056% | 0/20,000 |
| Feedforward Comb max delay/depth (40 ms / 1.0) | 3 | 0.2415% | 0.3941% | 1.4475% | 23.4614% | 169.9854% | 5/20,000 |
| Feedforward Comb zero delay / max depth | 3 | 0.2400% | 0.3825% | 1.1254% | 9.4049% | 50.2000% | 0/20,000 |

The paired p95 deltas against the Low-pass baseline vary in sign: default Comb +0.0304/−0.0941/+0.1031 percentage points, maximum delay/depth +0.0015/−0.0371/−0.0166, and zero delay/maximum depth +0.1557/−0.0154/−0.0282. These differences do not isolate a reliable incremental CPU cost. Callback maxima are highly host-scheduling-sensitive; baseline had deadline-sized samples in all three runs, and one maximum-delay profile had five in run 3. The processor has 38,968 B state in all profiles; the comb mode adds 0 B, delay storage, and fixed latency. Measurements cover one `StereoFilter::process()` call, not total-chain CPU, and do not predict Android, Windows, or other device performance. The Windows MinGW build verifies compilation only; device timing and human listening remain open.

## Line 6 Helix Stadium Ducking Reverb — Hall wet-output ducker (2026-12-08)

These are isolated native processor-call times on an AMD Ryzen 9 5950X Release build at 48 kHz stereo, 128 frames per callback (2.6667 ms deadline), with 2,000 warm-up and 5,000 measured callbacks per profile. This project-authored option attenuates the Hall wet bus and performs no fixed-latency buffering. The existing Stadium documentation establishes the broad ducking role but not the current model's control values, detector law, or DSP; no product parity is claimed.

| Hall Reverb profile | Native state | Increment over previous Hall record | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Wet ducking Off | 193,804 B | +56 B | 0.1901% | 0.3184% | 0.4530% | 0.7388% | 0.7875% | 0/5,000 |
| Wet ducking On | 193,804 B | +56 B | 0.2134% | 0.3919% | 0.5978% | 0.8040% | 2.1642% | 0/5,000 |

The median On-minus-Off difference was 0.0233 percentage points, about 0.62 µs per 2.667 ms callback; the higher percentiles vary with host scheduling. Both profiles have the same 193,804 B state, use the existing reverb buffers, add zero fixed latency, and record zero `process()` allocations. The maximum observed callback time remained below the 2.667 ms budget. These are desktop processor-call measurements, not target-device, round-trip, or full-chain guarantees. Full `make test`, browser/WASM, and MinGW build results are in `IMPLEMENTATION_CHECKLIST.md`.

## Room Reverb Hold/Stack/Gated modes (2026-12-08)

Isolated processor-call timings on AMD Ryzen 9 5950X Release, 48 kHz stereo,
128-frame callbacks (2.6667 ms deadline), with 3,000 warm-up and 20,000 measured
callbacks per profile. All project-authored modes reuse the existing reverb
network and add no fixed dry latency or process-time allocations.

| Room Reverb mode | Native state | Mode-specific buffers | Fixed dry latency | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Off | 115,800 B | 0 B | 0 samples | 0.1961% | 0.3128% | 0.4099% | 0.6686% | 32.0960% | 0/20,000 |
| Hold | 115,800 B | 0 B | 0 samples | 0.2366% | 0.3274% | 0.4137% | 0.7549% | 1.9103% | 0/20,000 |
| Stack | 115,800 B | 0 B | 0 samples | 0.1564% | 0.2400% | 0.3308% | 0.6919% | 3.3983% | 0/20,000 |
| Gated | 115,800 B | 0 B | 0 samples | 0.1992% | 0.3390% | 0.4564% | 0.7534% | 1.7461% | 0/20,000 |

The embedded project-authored NoiseGate increases the reported instance size by
104 B versus the prior 115,696 B measurement. All four profiles share the same
115,800 B state and delay storage; Gated adds scalar detector/gain state but no
ring or buffer. Processing uses zero heap allocations. Stack keeps the existing
tank input open and uses a project-authored ±8 internal wet-state cap that may
color unusually loud material. Gated processes the naturally decaying tank and
attenuates its wet output from the pre-reverb dry-input detector. Maximum timings
are host-scheduling-sensitive; these results measure one processor call, not the
whole chain, Fractal DSP, or Android/Linux/Windows device performance.

## Room Reverb Diffuse control (REV-19, 2026-12-11)

Three Release runs on AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame callbacks
(2.6667 ms deadline), with 3,000 warm-up and 20,000 measured callbacks per
profile. Each table cell is the median of the corresponding percentile across
the three runs. Off uses the default Diffuse value of 68%; the other two
profiles change only Diffuse. This measures the full Room Reverb processor,
not the marginal cost or DSP percentage of the parameter.

| Tail mode Off / Diffuse | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
|---|---:|---:|---:|---:|---:|---:|
| 68% (default) | 0.1635% | 0.3041% | 0.4298% | 0.8667% | 5.3315% | 0/20,000 |
| 0% | 0.1631% | 0.3327% | 0.4692% | 0.9822% | 3.9721% | 0/20,000 |
| 90% | 0.1628% | 0.3251% | 0.5738% | 1.0403% | 4.8376% | 0/20,000 |

The small, inconsistent percentile differences do not establish a reliable
incremental CPU cost over run-to-run variation. Native processor state is
115,808 B, 8 B above the pre-control Room+NoiseGate state; the current browser
Play test reports 115,596 B active Room Reverb effect memory. The two existing
allpass delay buffers are reused. Diffuse adds no buffer, fixed latency, or
`process()` allocation. The wet pre-delay remains a separate existing control;
the dry path remains immediate.

The categorized HeadlessChrome 151/WASM Play test uses the existing local
stereo Guitar-TECHS DI at Reverb ID 28. Relative to the default 68% capture,
the 0% and 90% captures have RMS differences of 0.04806895 and 0.03272368.
The same route checks the displayed 0–90% bounds, 68% default, active effect
memory, and existing Hold/Stack/Gated behavior. A portable WASAPI live-host
processor test reports 4,656 B for the wrapper object and callback-batch
average p50/p95/max of 0.1867/0.2157/0.2623% of the 2.6667 ms deadline; it
reports no callback allocations. MinGW builds the Windows live-host executable
and processor tests. These are host measurements and a cross-build, not physical
Windows playback or target-device timing. No Fender DSP, setting, or sound
parity is implied.

## Project-authored Spring Reverb tank voicings (REV-05, 2026-12-08)

On AMD Ryzen 9 5950X with a Release build, 48 kHz stereo, and 128-frame
callbacks (2.6667 ms budget), `make bench` used 2,000 warm-up and 5,000 measured
callbacks for each profile. Timing is the Spring Reverb processor call as a
share of one callback budget; the max profile selects Series-Parallel and 100%
Scattering. State is 51,796 B for both profiles; the algorithm adds no delay
storage, fixed dry-path latency, or `process()` allocations.

| Profile | p50 | p95 | p99 | p99.9 | Max | Callback deadline misses |
|---|---:|---:|---:|---:|---:|---:|
| Parallel defaults (3 springs) | 0.8359% | 1.0069% | 1.2120% | 1.5259% | 3.1002% | 0/5,000 (max below 100%) |
| Series-Parallel, 3 springs, 100% Scattering | 0.8524% | 1.1082% | 1.3437% | 2.6498% | 5.0491% | 0/5,000 (max below 100%) |

The browser/WASM chain reports 51,624 B effect memory and zero fixed dry
latency. `make web-test-spring-reverb` passed on the local prerecorded 48 kHz
stereo Guitar-TECHS DI: Reverb index 31/display 32, defaults, disabled
Scattering under Parallel, changed output when enabled, and browser/native
comparison. The Parallel output differed from dry at RMS 0.0112805 / peak
0.0504987; Series-Parallel at 90% Scattering differed from Parallel at RMS
0.0060871 / peak 0.0204192. These desktop measurements do not predict device
performance or a hardware modeler's DSP meter; device timing and listening
remain manual.

## Project-authored Chamber Reverb early/late controls (REV-07, 2026-12-08)

REV-07 extends the existing Chamber Reverb at Reverb ID 156 without adding a picker row. The six project-authored controls are Late Level, Early Decay, Early Diffusion, Early Diffusion Time, Late Input Mix, and Mic Spacing. Neutral defaults are 100%, 0%, 0%, 2 ms, 0%, and 0 ms; zero early diffusion leaves Early Diffusion Time inactive. At 48 kHz stereo, the native processor state is 112,064 B and active WASM effect state is 111,824 B (0 B while disabled). The direct dry path has zero fixed latency, and `process()` allocates no memory. No vendor DSP, controls, or sound parity is claimed.

`make bench-chamber-reverb` measured the isolated processor call on an AMD Ryzen 9 5950X Linux Release build, at 48 kHz stereo with 128-frame callbacks (2.6667 ms budget), 3,000 warm-up callbacks, and 20,000 measured callbacks per profile. Percentages divide processor-call time by one callback budget. Both profiles recorded zero deadline misses and zero process-time allocations.

| Profile | Native state | p50 | p95 | p99 | p99.9 | Max | Misses |
|---|---:|---:|---:|---:|---:|---:|---:|
| Project defaults | 112,064 B | 0.695% | 0.711% | 1.058% | 1.292% | 1.565% | 0/20,000 |
| Dense maximum controls | 112,064 B | 0.879% | 1.104% | 1.429% | 1.730% | 37.661% | 0/20,000 |

The dense run's maximum was a single 1.004 ms host scheduling/timing outlier; it remained below the 2.667 ms callback deadline. The focused HeadlessChrome 151 test used 48,000 frames of local prerecorded Guitar-TECHS stereo DI and verified all 16 controls, defaults/ranges, a changed capture (difference RMS 0.0309663), 111,824 B while enabled and 0 B while disabled, and input-frame-zero dry onset. Browser callback CPU is not exposed by this smoke harness. The Windows MinGW cross-build checks compilation only; native Windows playback, human listening, and sustained Android/Linux/Windows device measurements remain manual.

## Project-authored Chamber Reverb (REV-06, 2026-12-08)

`make bench-chamber-reverb` measured the isolated processor call on an AMD
Ryzen 9 5950X Linux Release build, at 48 kHz stereo with 128-frame callbacks
(2.6667 ms budget), 3,000 warm-up callbacks, and 20,000 measured callbacks per
profile. Percentages divide the processor-call time by one callback budget.
Both profiles recorded zero deadline misses and zero `process()` allocations.

| Profile | Native state | p50 | p95 | p99 | p99.9 | Max | Misses |
|---|---:|---:|---:|---:|---:|---:|---:|
| Default | 102,752 B | 0.677% | 0.789% | 1.089% | 1.329% | 2.084% | 0/20,000 |
| Large/dense | 102,752 B | 0.674% | 0.697% | 0.934% | 1.130% | 1.919% | 0/20,000 |

The browser/WASM smoke reports 102,512 B while Chamber is enabled and 0 B
while disabled. The processor adds no fixed dry-path latency; the browser
capture starts at input frame 0. A local Guitar-TECHS stereo DI capture with
the effect enabled differs from the dry capture by RMS 0.0311361. The browser
test does not expose a reliable isolated CPU percentage. The WASM state and
captured signal comparison are not timing or sound-quality claims.

These measurements time one processor call on this desktop, not the full
effect chain, Android/Linux/Windows device performance, or a vendor DSP meter.
The Windows MinGW cross-build verifies compilation only. Human listening,
owned-device comparison, exact FM9 Mark II Turbo applicability, installed
firmware, and sustained target-device timing remain open.

## Reverb bypass tails — REV-17 (2026-12-08)

This checkpoint audits shared control roles across the six flagship product
families and adds an optional bypass-tail drain to three existing project
reverbs. It does not claim manufacturer settings, algorithms, preset-change
spillover, DSP, or sound parity. The block option defaults Off; when On, the
existing reverb state continues over the immediate dry path without another
buffer. Native tests verify both clear-on-bypass and retained tails. Browser
tests use local prerecorded Guitar-TECHS stereo DI and the categorized
Reverb/WASM Play route. All reported CPU values are isolated C++ processor
time as a share of a 2.6667 ms desktop callback budget (48 kHz stereo,
128 frames, Ryzen 9 5950X Release), not end-to-end/device cost or a hardware
modeler's DSP meter.

| Effect | Native / active WASM state | Latency and wet timing | CPU p50 / p95 / p99 / p99.9 / max (% budget) | Deadline misses |
|---|---:|---|---|---:|
| Plex Verb, project default active | 97,096 / 97,064 B | Dry 0 frames; wet onset 1,065 frames at default Size | 0.3589 / 0.5712 / 0.8003 / 1.4974 / 4.1457 | 0/20,000 |
| Plex Verb, maximum Size/Decay, tails on bypass | 97,096 / 97,064 B | Dry 0 frames; existing tail state only | 0.3533 / 0.5550 / 0.7598 / 1.1569 / 6.3958 | 0/20,000 |
| Plex Verb, default-off steady bypass | 97,096 / 0 B while disabled | Dry 0 frames; network is cleared once | 0.0008 / 0.0011 / 0.0011 / 0.0011 / 0.0776 | 0/20,000 |
| Shimmer Verb, project default active | 164,072 / 164,048 B | Dry 0 frames; wet onset 528 frames (11 ms) | 0.3762 / 0.6626 / 0.7695 / 1.0373 / 2.8290 | 0/20,000 |
| Shimmer Verb, maximum Size/Decay/Shimmer, tails on bypass | 164,072 / 164,048 B | Dry 0 frames; existing tail state only | 0.7493 / 0.9987 / 1.2206 / 2.0056 / 9.3388 | 0/20,000 |
| Shimmer Verb, default-off steady bypass | 164,072 / 0 B while disabled | Dry 0 frames; network is cleared once | 0.0008 / 0.0011 / 0.0011 / 0.0011 / 0.2832 | 0/20,000 |
| Shimmer Reverb, project default active | 649,896 / 644,936 B | Dry 0 frames; wet pitch return has 128-frame ring plus pitch-shifter latency | 11.6407 / 17.2985 / 20.1868 / 23.9088 / 34.0322 | 0/20,000 |
| Shimmer Reverb, maximum decay, tails on bypass | 649,896 / 644,936 B | Dry 0 frames; existing tail state only | 13.2941 / 19.0985 / 21.7652 / 26.9250 / 54.0345 | 0/20,000 |
| Shimmer Reverb, default-off steady bypass | 649,896 / 0 B while disabled | Dry 0 frames; network is cleared once | 0.0008 / 0.0011 / 0.0011 / 0.0011 / 0.0105 | 0/20,000 |

The bypass-tail profiles add no state bytes or process-time allocations.
Observed first bypass-callback cost was 0.5487% of budget for Plex Verb,
0.3791% for Shimmer Verb, and 12.6011% for Shimmer Reverb; these are
one-run transition timings. `make web-test-fractal-plex-verb` checks dry
identity, zero Mix, wet output, and deterministic replay. `make
web-test-hall-reverb-ducking` checks tails on bypass for Plex Verb, Shimmer
Verb, Shimmer Reverb, and the other supported project reverb types. Human
listening, physical-device comparison, exact installed firmware, and sustained
Android/Linux/Windows timing remain manual.

## Celestial Reverb — REV-18 (2026-12-08)

This is a project-authored effect, not Fender Celestial DSP or a Fender DSP
meter reading. The native regression reproduced feedback growth at high Pitch
Decay when either pitch shift was zero. The fix fades each voice's feedback
contribution to zero across its first semitone and splits the feedback gain;
six native parameter combinations cover zero, near-unison, and separated
voices. This does not claim to reproduce Fender's v1.3.74 fix.

The isolated benchmark used an AMD Ryzen 9 5950X, Release build, 48 kHz stereo,
128-frame callbacks (2.6667 ms deadline), 3,000 warm-up callbacks and 20,000
measured callbacks/profile. Each measured call processes a synthesized guitar-
like signal; the browser acceptance test separately uses local prerecorded
Guitar-TECHS DI. Reported percentages are individual processor time divided by
the callback deadline. Celestial holds 1,145,992 B of native processor state
at all profiles, adds no fixed dry latency, and the wet pitch shifter's
algorithmic latency is 5.3333 ms. The 128-frame feedback recurrence is 2.667
ms at 48 kHz. The instrumented `process()` path reported zero `operator new`
allocations; this is not a count of every possible allocator API.

| Profile | Average / p50 / p95 / p99 / p99.9 / max (% of budget) | Misses | First bypass callback |
|---|---|---:|---:|
| Project defaults, active | 25.7731 / 24.5883 / 32.8906 / 39.7484 / 45.5394 / 148.8186 | 2/20,000 | — |
| Maximum decay/pitch, active | 24.5503 / 23.5368 / 31.4765 / 36.7851 / 47.2636 / 98.2902 | 0/20,000 | — |
| Maximum tail, bypassed | 24.7784 / 23.4704 / 33.2371 / 38.6257 / 51.9801 / 161.2405 | 1/20,000 | 22.1830% |
| Default Spillover Off, steady bypass | 0.0009 / 0.0008 / 0.0011 / 0.0015 / 0.0019 / 0.0101 | 0/20,000 | 0.7962% |

These are single-run desktop processor-call measurements; isolated maxima
overran the callback budget in two profiles, so zero-overrun performance is
not established. The active averages and tails are not full-chain figures or
target-device estimates. The browser uses the fixed project WASM heap and the
native state figure above is not a whole-chain WASM heap size. Re-run on target
Android/Linux/Windows hardware and listen for wet-path latency, stability, and
tail behavior before making device-performance or sound-quality claims.

## Studio Pan Delay current verification (2026-12-08)

This is the project-authored Delay-category Studio Pan Delay at picker ID 123,
not a Fender DSP meter or parity result. `make test` passed documentation and
descriptor validation, 13 fixture-safety tests, and 164/164 CTests.
`make web-test-studio-pan-delay` passed HeadlessChrome 151 with 48,000 frames of
the local prerecorded stereo Guitar-TECHS DI. The browser confirmed repeat
Low/High Cut response, all project modulation modes, spillover tail output,
reset replay, and tempo-sync/manual-time restoration. Active WASM effect state
was 768,400 B, including its 768,016 B delay ring; unprepared state was 384 B.
Native state is 768,472 B, fixed dry latency is zero, and native `process()`
does not allocate. `make windows-cross-build` succeeded with no targets needing
rebuild; this is MinGW compile evidence, not Windows device playback.

The fresh isolated benchmark used an AMD Ryzen 9 5950X Release build, 48 kHz
stereo, 128-frame callbacks (2.6667 ms deadline), 2,000 warm-up and 20,000
measured callbacks per profile. Across 19 active, filter, tempo-sync,
modulation, and bypass profiles, p95 callback use ranged from 0.1305% to
0.2700%; the largest individual callback used 19.7529% of the budget. Every
profile had 0/20,000 deadline misses. These are whole-processor desktop
measurements; they do not isolate the incremental cost of any one control,
predict target-device load, or establish Fender DSP use. The manufacturer guide
does not specify whether Studio Delay panning affects only wet repeats.

## Mono Guitar Synth arpeggiator — SYN-17 (2026-12-09)

This project-authored arpeggiator is an optional mode of the existing Mono
Guitar Synth at picker ID 52; it is Off by default and adds no picker entry.
Three Release runs used an AMD Ryzen 9 5950X at 48 kHz stereo with 128-frame
callbacks (2.6667 ms deadline), 3,000 warm-up callbacks and 20,000 measured
callbacks per profile. The arpeggiator reuses the existing tracked oscillator
and adds no audio buffer or fixed audio latency. The pitch detector analyzes a
1,024-sample window (~21.333 ms); this affects pitch-control response and is
not a fixed delay in the audio path.

| Profile | Median CPU mean / p50 / p95 / p99 / p99.9 (% of callback budget) | Maximum across three runs | Deadline misses | State |
|---|---:|---:|---:|---:|
| Existing synth, arpeggiator Off | 2.4538 / 2.9250 / 5.7000 / 8.5500 / 11.7750 | 16.8750–20.1375% | 0/20,000 each run | 1,027,032 B |
| Four steps, project default `[0,+4,+7,+12]` | 2.4952 / 4.0875 / 5.7000 / 8.4375 / 11.8875 | 14.0250–46.9125% | 0/20,000 each run | 1,027,032 B |
| Sixteen-step stress pattern | 2.4696 / 2.7375 / 5.6625 / 8.3250 / 11.8125 | 14.4000–26.0250% | 0/20,000 each run | 1,027,032 B |

The arpeggiator adds 2,272 B to the earlier 1,024,760 B synth-state record
(about 0.22%) and allocates nothing in `process()`. Detector-only processing
skips the unused pitch-shifter, delay, and output mixer, but the detector still
owns their prior fixed state. Per-callback maxima vary with host scheduling;
all measured callbacks stayed below one deadline. Percentages describe the
whole Mono Guitar Synth processor, not an isolated arpeggiator increment, a
full-chain workload, the six flagship devices' DSP meters, or target-device
performance. Windows WASAPI processor tests and MinGW cross-build pass, but
physical Windows playback, Android/Linux/Windows target-device timing, and
human listening remain manual.

## Mono Guitar Synth PWM waveform (2026-12-25)

The optional PWM waveform is project-authored and selectable in the existing
Mono Guitar Synth ID 52. It uses one phase accumulator and a PolyBLEP pulse
edge, with a fixed 0.5 Hz triangle sweep from 30% to 70% duty. This is not a
Zoom Ba Synth control or sound match. Saw remains the default; the ordinary
Square waveform remains a fixed 50% duty signal. PWM adds no audio buffer,
fixed algorithmic latency, or process allocation. The existing tracker still
uses a 1,024-sample pitch-analysis frame (about 21.333 ms at 48 kHz); that is
pitch-control response, not added fixed delay in the audio path.

One paired Linux Release run on an AMD Ryzen 9 5950X used 48 kHz stereo,
128-frame callbacks (2.6667 ms budget), and 20,000 measured calls per profile.
The profiles share the same benchmark configuration except for waveform. The
current full state and object memory were identical between Saw and PWM; the
benchmark does not isolate the memory change against a pre-PWM build. These
values are one desktop run, not a hard real-time guarantee or target-device
measurement:

| Profile | Mean / p50 / p95 / p99 / p99.9 / max (% of callback budget) | Deadline misses | Process allocations | State / object |
| --- | ---: | ---: | ---: | ---: |
| Saw (default waveform) | 2.5857 / 1.3313 / 5.6203 / 6.4952 / 7.3614 / 26.7390 | 0/20,000 | 0 | 1,027,256 / 531,008 B |
| PWM, 0.5 Hz, 30–70% duty | 2.3221 / 0.9893 / 5.1122 / 5.9319 / 7.2538 / 13.2798 | 0/20,000 | 0 | 1,027,256 / 531,008 B |

The single-run lower PWM percentiles do not establish that PWM is faster; the
whole-processor measurement includes the same tracker, and callback timing can
vary with host scheduling. The shared benchmark slot delayed this run by
703.92 seconds; the measured command completed in 7.87 seconds. Focused native,
offline CLI, local-prerecorded-guitar browser/WASM, Windows host, and MinGW
cross-build checks are recorded in the implementation checklist. Physical
output/listening, guitar-tracking quality, and sustained device timing remain
manual.

HeadlessChrome 151 with the local prerecorded Guitar-TECHS stereo DI also
tested live enable/bypass of Mono Guitar Synth ID 52. The switch is requested
at frame 22,528 with a 256-frame transition; maximum adjacent output step is
0.0036010, below the 0.0236010 limit. The AudioWorklet did not restart and the
captured left/right outputs remained identical. This verifies the browser
transition path, not callback CPU or real-guitar tracking quality.

Browser preset schema v11 and scene schema v20 now preserve all 30 synth
controls, including the PWM selection, through scene capture, portable scene
export/import, local preset copy save/reopen, and preset Apply. The local
Guitar-TECHS stereo DI regression applies PWM/arpeggiated base state, a Square
scene with the arpeggiator disabled, then restores the base. All 256-frame
transitions pass the strict adjacent-sample bound without silent blocks or a
Worklet restart. For the scene change, the maximum step is 0.278412 against a
0.297794 limit; the PWM base Apply is 0.003199 against 0.029717, and the return
is 0.071013 against 0.357238. The output remains audibly different between
base and scene. Effect state is 1,022,516 B, chain memory is 103,907,664 B,
and WASM memory is 120,848,384 B; these values remain stable across Apply.

Changed synth configuration blends the previous processed-signal delta into
the new state over 256 frames. The state adds 32 B and a transition allocates
no memory or audio buffer; fixed audio latency remains zero. The synth still
has its existing 1,024-frame pitch-control analysis window (21.333 ms at
48 kHz), which is not added playback delay. A Linux Release Ryzen 9 5950X run
used 48 kHz stereo, 128-frame callbacks, 3,000 warm-ups and 20,000 calls per
profile. Alternating between the exact PWM/arpeggiator base and Square/no-arp
scene every 256 frames exercises the transition on every measured pair of
callbacks:

| Profile | CPU-clock p95 / p99.9 callback budget | CPU deadline misses | Process allocations |
| --- | ---: | ---: | ---: |
| PWM/arpeggiator base | 5.5125% / 7.4625% | 0/20,000 | 0 |
| Square/no-arpeggiator scene | 5.2125% / 6.7875% | 0/20,000 | 0 |
| Alternating 256-frame transitions | 5.1750% / 7.5750% | 0/20,000 | 0 |

This one host run did not show a p95 increase, but it cannot establish a CPU
improvement or a browser/device bound. HeadlessChrome's timer cannot measure
the short transition callback cost; physical playback/listening and sustained
Android/Linux/Windows endpoint timing remain manual.

A later rerun of the full `web-test-effect-switch-continuity` suite timed out
in its Spectral Reverb tail-reset capture at 287,744 of 288,000 samples, one
stereo 128-frame callback short. An unrelated FFmpeg media decode was active at
about 220% CPU during the run; this is a possible scheduling confounder, not a
confirmed cause. The run stopped before the synth preset case. The focused
Mono Guitar Synth local-guitar browser target, native CTests, scene v20 Apply,
schema-v11 share, diagnostics, and standard-delay compatibility tests passed;
the full switch suite still needs a quiet-host rerun before a fresh full-suite
pass can be claimed.

## Fractal-family-inspired Guitar Graphic EQ expansion — EQF-03 (2026-12-09)

The November 2026 Fractal Audio Blocks Guide, printed p.53, documents 5/7/8/10-band graphic layouts, Constant/Variable Q, individual gain through ±12 dB, Master Q, and shelving outer bands. The project adds a selectable 10-band layout, Constant/Variable Q, and Master Q to the existing Guitar Graphic EQ picker ID 25. Existing 5/7-band layouts and the 7-band Constant-Q default are preserved. All project bands currently remain peaking filters; the Fractal outer shelves are a documented gap. The guide names FM9 among its original products, while the FM9 Downloads page describes its coverage as Axe-Fx III/FM3 and firmware v12.0 as FM9 Original/Turbo; exact Mark II Turbo applicability and installed firmware remain unknown. No Fractal DSP, settings, or sound parity is claimed.

Native Release measurements used an AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame callbacks (2.6667 ms deadline), 2,000 warm-up and 5,000 measured callbacks per profile. Each profile processes deterministic noise; coefficients and input-buffer copies are outside the timed `process()` call. The 7-band comparison activates all seven bands with alternating +3/−3 dB; each 10-band profile activates all ten with the same pattern. The 10-band Variable-Q profile uses Master Q 1.5. Percentages are isolated processor-call time as a share of one callback budget; these do not measure a complete chain or target-device DSP.

| Profile | Median across four runs p50 / p95 / p99 / p99.9 (%) | Maximum observed across runs (%) | Fixed state |
|---|---:|---:|---:|
| 7-band, all seven bands active | 0.1530 / 0.3844 / 0.5565 / 0.8625 (one recorded run) | 2.5842 | 432 B |
| 10-band, Constant Q | 0.3353 / 0.5770 / 0.8589 / 2.3081 | 30.3042 | 432 B |
| 10-band, Variable Q, Master Q 1.5 | 0.4701 / 0.6164 / 0.8746 / 3.7805 | 433.9032 | 432 B |

The all-active 7-band row has one run because the earlier 7-band benchmark activates only three bands; that older profile is retained separately in the historical table above. The four Variable-Q runs had individual maxima of 22.2955%, 58.8481%, 1.2908%, and 433.9032%; the last is a scheduler-sensitive outlier and exceeds one callback deadline, so it is retained rather than hidden. Median p95 for the same profile was 0.6164%, and median p99.9 was 3.7805%. The Constant-Q maxima were 8.4779%, 30.3042%, 3.7947%, and 12.6611%. These maxima are host timing observations, not a hard real-time guarantee.

Native tests verify no allocation in `process()`; the EQ adds no delay line or fixed algorithmic latency. The 10-band native state remains 432 B, unchanged from the existing 7-band object. A focused WASAPI processor harness reports 0.3298% active p95 and 0.2852% incremental p95 at the same callback size, with 1,680 B EQ memory in that wrapper; it runs under the Linux test harness and is not a physical Windows timing claim. Browser/WASM Play/native parity passes on the local prerecorded Guitar-TECHS guitar DI; the browser uses the existing fixed 96 MiB linear memory (100,663,296 B), so this run does not measure per-effect incremental WASM memory. Physical Windows playback, Android/Linux/Windows device timing, exact installed firmware, and human listening remain manual.

## Greer Lightspeed control-role overdrive — DRV-24 (2026-12-09)

Greer publishes the Lightspeed control roles but not a digital topology, numeric
settings, DSP usage, or latency. The project-authored processor uses a bounded
rational soft clipper, complementary first-order tone tilt, and output gain.
It adds zero fixed algorithmic latency, uses 72 B native state / 68 B active
WASM effect state, and allocates nothing in `process()`. The benchmark compares
the production C++ processor with the equivalent Goose-generated C kernel;
both produce matching output energy. Percentages are measured callback time as
a share of one 2.667 ms budget on an AMD Ryzen 9 5950X, not total application
CPU, device timing, or a Fender DSP meter.

Each profile used 48 kHz stereo, 128-frame callbacks, 2,000 warm-up and 20,000
measured callbacks per run, five alternating-order runs per implementation.
The table reports medians of the five per-run percentiles. The callback timer
covers only `process()`; setup, signal creation, copying, and statistics are
outside the timed region. C++ state is its 72 B effect object. Goose state is
the 44 B per-instance host control/target/filter state; the separate shared
Goose runtime allocation is excluded, so this is not a total binary/runtime
memory comparison.

| Profile / implementation | p50 / p95 / p99 / p99.9 / max callback budget (%) | Deadline misses / 100,000 callbacks | Per-instance state |
|---|---:|---:|---:|
| Default, C++ production | 0.0435 / 0.0443 / 0.0747 / 0.2790 / 1.1280 | 0 | 72 B |
| Default, Goose-generated C | 0.0435 / 0.0439 / 0.0743 / 0.2693 / 0.9900 | 0 | 44 B |
| High Drive / bright Freq / −2 dB, C++ production | 0.0383 / 0.0405 / 0.0641 / 0.2378 / 1.2773 | 0 | 72 B |
| High Drive / bright Freq / −2 dB, Goose-generated C | 0.0371 / 0.0578 / 0.0675 / 0.2175 / 0.6795 | 0 | 44 B |

There is no consistent timing winner: Goose-generated C has slightly lower
default p95, while C++ has lower high-Drive p95 and p99. No callback-budget
misses occurred in this run, but desktop timing does not guarantee device
deadlines. C++ remains the production implementation because it is the shared
native/WASM core; the generated Goose kernel stays a benchmark reference.
Human listening and physical device checks remain manual.

## Guitar Graphic EQ outer shelves — EQF-17 (2026-12-09)

The November 2026 Fractal Audio Blocks Guide, printed p.53, lists shelving outer bands for its Graphic EQ. The existing project-authored Guitar Graphic EQ at picker ID 25 now offers optional RBJ low/high shelves on the first/last active band in its 5/7/10-band layouts. The legacy all-peaking response remains the default, preserving saved presets. Project Master Q maps to the RBJ shelf slope and Variable Q scales that slope with gain; this mapping is project-authored and does not claim Fractal parameter, DSP, or sound parity. The guide names FM9 in its introduction, but exact applicability to FM9 Mark II Turbo and the installed firmware remain unknown.

Native Release measurements used an AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame callbacks (2.6667 ms deadline), 2,000 warm-up and 5,000 measured callbacks per profile. Each profile processes deterministic noise; coefficient generation and input-buffer copies are outside the timed `process()` call. The seven-band profile activates all seven bands at alternating +3/−3 dB. Each ten-band profile activates all ten bands with the same pattern; Variable Q uses Master Q 1.5. This was one run of the repository-wide benchmark suite, so high percentiles and maxima include host scheduling effects.

| Profile | p50 / p95 / p99 / p99.9 / max callback budget (%) | Fixed state |
|---|---:|---:|
| 7-band, all-peaking (comparison) | 0.3893 / 0.6117 / 0.6885 / 5.0000 / 39.1278 | 432 B |
| 7-band, outer shelves | 0.3983 / 0.6030 / 0.7024 / 5.4002 / 16.9808 | 432 B |
| 10-band, Variable Q, all-peaking (comparison) | 0.2149 / 0.4170 / 0.4834 / 0.7511 / 8.3421 | 432 B |
| 10-band, Variable Q, outer shelves | 0.3101 / 0.4515 / 0.5787 / 0.7883 / 0.9604 | 432 B |

In this single run, the 7-band shelf p95 was 0.6030% and the 10-band Variable-Q shelf p95 was 0.4515% of one callback budget; these are isolated processor timings, not a complete chain, hardware DSP meter, or target-device guarantee. The shelf mode changes prepared coefficients but retains the same per-band biquad processing loop. Native state remains 432 B; the browser/WASM descriptor reports 424 B effect state. CTest confirms `process()` allocates nothing, and the effect adds no delay line or fixed algorithmic latency. Browser playback used the existing fixed 96 MiB WASM heap, so incremental browser heap use was not isolated. Native CTest, CLI checks, HeadlessChrome local Guitar-TECHS guitar-DI Play/native comparison, Linux-hosted WASAPI processor tests, and MinGW cross-build pass. Physical device timing and human listening remain manual.

## ToneGrid Graphic EQ comparison bank — EQF-18 (2026-12-17)

The pinned ToneGrid GraphicEqProcessor.h documents seven fixed centers (100/200/400/800/1,600/3,200/6,400 Hz), constant-Q peaking sections, and the eight source-derived curves now offered as editable project comparisons. Its RBJ formula uses Q≈1.414. The exact vector bank is embedded with its provenance; the source licensing file does not separately classify this numeric subset. Multifx independently implements the filters and UI. It does not copy the source processor or preset file. ToneGrid's 20 ms smoothing and per-16-sample coefficient refresh are not adopted; project changes crossfade two preallocated filter paths for 256 frames.

The bank leaves the existing zero-gain/Flat behavior as the default, adds no effect-picker row or sample buffer, and does not add fixed latency. Relative to the former single-path filter state, the second coefficient/history path brings owned state to 848 B native and 832 B focused browser effect state. Native tests report zero process allocations. HeadlessChrome 151 Play/capture with local prerecorded 48 kHz stereo Guitar-TECHS DI checks all eight voices, manual edits returning the selector to Custom, saved schema-v7 scene and native-v2 preset values, and audible 256-frame effect/scene changes with no silent blocks, AudioWorklet restart, or state/chain/WASM memory growth. Portable WASAPI parser/processor tests, Android endpoint-contract tests, Linux JACK tests, and MinGW Windows builds pass. Physical endpoint playback and listening remain manual.

The Release benchmark ran on AMD Ryzen 9 5950X / GCC 13.3.0 at 48 kHz stereo with 128-frame callbacks (2.6667 ms deadline), 2,000 warm-up and 5,000 measured blocks. Each timed region is one processor call; configuration and copies are outside the measurement. The first-half transition profile processes two filter paths during the crossfade.

| Profile | p50 / p95 / p99 / p99.9 / max callback budget (%) | Fixed state |
|---|---:|---:|
| 7-band Mid push | 0.1433 / 0.1440 / 0.2861 / 0.7489 / 1.3827 | 848 B native |
| 10-band Variable-Q, outer shelves | 0.2340 / 0.3353 / 0.4358 / 1.3388 / 5.5029 | 848 B native |
| Parameter transition, first 128 of 256 frames | 0.4579 / 0.5843 / 0.7947 / 1.3718 / 3.7254 | 848 B native |

No measured callback exceeded the deadline, and the focused native test reports zero process allocations. These are isolated desktop callback costs, not whole-chain, hardware-DSP, or target-device estimates. Browser effect state is 832 B; the browser heap is shared/preallocated, and no incremental heap guarantee is inferred.

## Fractal FM9-family Gate/Expander — DYN-03 (2026-12-09)

The November 2026 Fractal Audio Blocks Guide, printed p. 52, documents four Gate/Expander types and control roles; numeric ranges/defaults, DSP, latency, and exact FM9 Mark II Turbo applicability are not established. The project-authored Dynamics effect is disabled by default and adds no fixed latency. Its owned state is 144 B native and 124 B in the active browser/WASM chain; `process()` performs no allocations. Browser verification uses the existing local Guitar-TECHS guitar DI at 48 kHz stereo. The browser's fixed linear memory is 96 MiB and is not incremental effect memory.

The Release benchmark used an AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame callbacks (2.6667 ms deadline), 3,000 warm-up and 20,000 measured callbacks. It exercised the default RMS Modern Expander on deterministic noise. The timer covers only the processor callback; setup and statistics are outside the timed region.

| Profile | p50 / p95 / p99 / p99.9 / max callback budget (%) | Deadline misses | Native state | Active WASM state | Added latency | Process allocations |
|---|---:|---:|---:|---:|---:|---:|
| Modern Expander defaults | 0.1136 / 0.1230 / 0.1421 / 0.4125 / 1.5840 | 0 / 20,000 | 144 B | 124 B | 0 frames | 0 |
| Repeat run, same profile | 0.1136 / 0.1196 / 0.1249 / 0.3848 / 6.4187 | 0 / 20,000 | 144 B | 124 B | 0 frames | 0 |

Both maxima remained below one callback budget, with the larger tail in the repeat run illustrating host-scheduling variation. These are isolated desktop measurements, not target-device CPU or Fractal DSP percentages. `make test-gate-expander`, `make web-test-gate-expander`, `make test-windows-host`, and `make windows-cross-build` pass. Human listening, physical device/Windows playback, Android/Linux/Windows target-device timing, exact Mark II Turbo applicability, and installed firmware remain open. No Fractal DSP, settings, or sound parity is claimed.

### External synchronized detector route (2026-12-12)

The optional project-authored **External Right** route uses a synchronized
stereo input: Left is mono program audio, Right is a mono detector, and the
processed program is duplicated to stereo output. Block Input remains the
default. It uses the same configured Peak/RMS detector, cuts, envelope, and
gain path; its low/high-cut filter state is separate from the in-block source.
The route adds 16 B of persistent detector-filter state: 160 B native versus
144 B before the route, and 140 B active WASM versus 124 B before. It adds no
fixed latency, callback allocation, or audio buffer. The browser reuses its
existing 32,768 B detector scratch, and the Windows processor reuses its 512 B
scratch. The tested Windows `WasapiLiveEffectProcessor` object is 6,928 B;
this is object storage, not total process memory.

HeadlessChrome 151 Play/capture on the existing local stereo Guitar-TECHS DI
measured output RMS of 5.62e−9 for Block Input, 3.55e−4 for an active external
detector, and 2.40e−5 for a silent external detector. The maximum left/right
output difference was 0. The whole active browser chain reported 89,516,744 B;
that is not incremental Gate/Expander memory.

Two sequential native Release runs used an AMD Ryzen 9 5950X, 48 kHz stereo,
128-frame callbacks (2.6667 ms deadline), with 3,000 warm-up and 20,000 measured
calls per profile. The external-route timer includes the frame-wise L/R split
into preallocated program/detector arrays; the block route copies its input
before the timer. Both profiles allocate nothing in the effect and had 0/20,000
deadline misses.

| Profile | Run | p50 / p95 / p99 / p99.9 / max callback-budget use (%) | Native state | Fixed latency |
|---|---:|---:|---:|---:|
| Block Input | 1 | 0.1350 / 0.1373 / 0.1407 / 0.5667 / 1.5282 | 160 B | 0 frames |
| External Right | 1 | 0.1061 / 0.1088 / 0.1140 / 0.5002 / 1.1963 | 160 B | 0 frames |
| Block Input | 2 | 0.0611 / 0.0612 / 0.1054 / 0.2561 / 1.0635 | 160 B | 0 frames |
| External Right | 2 | 0.0521 / 0.0529 / 0.0866 / 0.2779 / 0.6806 | 160 B | 0 frames |

Across these two runs, p95 varied substantially with host scheduling. The
external profile also filters one detector channel while Block Input filters
both program channels, so the difference is not a controlled marginal-cost
estimate. These values are software callback-budget shares, not hardware DSP
percentages or device guarantees. The focused Windows portable-host check ran
16,000 callbacks with 0 allocations and 0 deadline misses; its External Right
p95 was 1.540 μs (0.05775% of the 2,666.667 μs budget). Physical Windows
playback and target-device timing remain untested.

## Tone Master Pro EQ-5 band bypass role — project-authored ID 59 control (2026-12-09)

The Tone Master Pro Model Guide H, printed p. 120, lists per-band BYPASS and
Low Cut, Low Shelf, Peaking, High Shelf, and High Cut choices for EQ-5. It does
not publish numeric bounds/defaults, bypass defaults, topology, DSP, or
latency. Fender firmware history lists v1.8.87 dated 2026-11-23; v1.8.58
corrected the EQ-5 Band 5 label when neither cut is selected, and v1.8.87 has
no EQ-5-specific note. The guide's firmware applicability and installed
firmware are unknown. TabletFX adds independent per-band bypass to the existing
Equalizer ID 59, with every project band enabled by default and a project-chosen
5 ms live linear crossfade. This is not Fender DSP/settings/sound parity.

Release benchmark: AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame callbacks
(2.6667 ms deadline), 2,000 warm-up and 5,000 measured callbacks per profile.
The timer covers only the prepared processor's process() call; coefficient
preparation and buffer setup are outside the timed region. One repository-wide
benchmark run measured the following callback-budget shares:

| Profile | p50 / p95 / p99 / p99.9 / max (%) | Fixed native state | Deadline misses observed |
|---|---:|---:|---:|
| All five bands active | 0.2119 / 0.2873 / 0.3405 / 2.0615 / 15.5580 | 880 B | 0/5,000 (all timed callbacks below budget) |
| Three active, two bypassed (same configured gains as above) | 0.1001 / 0.1707 / 0.2036 / 0.4628 / 1.9422 | 880 B | 0/5,000 |
| All five bypassed | 0.0008 / 0.0011 / 0.0011 / 0.0011 / 0.0169 | 880 B | 0/5,000 |

The active browser/WASM effect reports 872 B and does not change when bands are
bypassed. Native processing tests confirm no heap allocations; the bypass adds
no delay buffer or fixed latency (0 frames). A HeadlessChrome 151 test uses the
existing local Guitar-TECHS guitar DI and captures Play output both enabled and
with Band 3 bypassed; the captured-output RMS difference is 0.072809. The test
enables the effect through the browser picker's change handler. Native
tests cover independent bypass, exact dry output with all bands off, and a
chunk-independent 5 ms transition. The Windows parser/processor tests and
MinGW cross-build pass. CPU values are isolated desktop measurements, not an
application-wide load, hardware DSP meter, or tablet/Windows-device guarantee;
physical playback and listening remain manual.

## Fractal FM9-family Manual Thru-Zero Flanger tempo sync — existing ID 81 (2026-12-09)

The November 2026 Fractal Blocks Guide, printed p. 48, documents that Tempo
locks Flanger Rate; a quarter-note setting at 120 BPM gives 2 Hz, while Tempo
“NONE” leaves Rate under manual control. The Guide does not publish a complete
division menu or numeric BPM bounds. This project keeps Sync Off, 120 BPM, and
quarter note as defaults; its 14 divisions, 20–300 BPM range, and 80 Hz synced
Rate ceiling are project-authored. Tempo-to-Rate conversion happens when
parameters change. No per-sample tempo arithmetic is added.

At 48 kHz stereo, native effect memory is 15,752 B, 16 B above the preceding
15,736 B version; active browser/WASM effect memory is 15,708 B, 12 B above
15,696 B. The effect adds no delay buffer, callback allocation, or fixed
latency. At the default 8 ms maximum delay, the existing Auto/Manual path bound
is 384 frames; at the configured 20 ms maximum it is 960 frames. Tempo Sync
adds 0 frames. Browser linear memory remains the existing fixed 96 MiB heap,
not incremental memory for this effect.

The Release benchmark ran on an AMD Ryzen 9 5950X at 48 kHz stereo with 128
frames per callback (2.666667 ms budget), 3,000 warm-up and 20,000 measured
callbacks per profile. Each timed region covered the effect `process()` call;
setup and result aggregation were outside it. The table uses a share of one
callback budget, not a Fractal hardware-DSP percentage.

| Profile | p50 / p95 / p99 / p99.9 / max budget (%) | State | Max elapsed | Process allocation |
|---|---:|---:|---:|---:|
| Free Rate 2 Hz | 0.191 / 0.344 / 0.433 / 0.767 / 7.076 | 15,752 B native | 188.706 µs (7.076% budget) | 0 |
| Tempo Sync, quarter note at 120 BPM | 0.194 / 0.323 / 0.419 / 0.821 / 11.798 | 15,752 B native | 314.608 µs (11.798% budget) | 0 |

Both profiles remained below the 2.667 ms callback deadline. Their p95 values
do not show an added processing cost for Sync; the small difference is within
desktop timing variation and does not establish a speedup. The browser capture
matched Sync quarter/120 BPM against free Rate 2 Hz at RMS 0, and matched an
older 20-value worklet payload against the existing reference at RMS 0. These
are equivalence checks, not sound-quality measurements. Native and browser
tests, Windows WASAPI parser/processor checks, and MinGW cross-build passed.
Human listening, physical Fractal/Windows playback, installed firmware,
exact FM9 Mark II Turbo applicability, and sustained Android/Linux/Windows
device timing remain manual. No Fractal DSP, settings, or sound parity is
claimed.

## HeadRush Prime Drum Machine accents — Select / One-Shot / Quantize / Volume (2026-12-09)

Prime User Guide v5.0.0 §4.11.3 (printed p. 46) names Accent Select,
One-Shot, Quantize, and Volume. It gives no complete Select list, numeric
bounds/defaults, quantize grid, or trigger boundary; pictured settings are
examples. The official Downloads page lists the v5.2 guide, and the v5.2
notes do not identify a Drum Machine change, but this does not establish the
v5.0 control details on every v5.2 unit. Installed firmware is unknown.

TabletFX adds these project-authored controls to its existing sample-free
generator: synthetic Kick/Snare/Hi-hat/Tom/Crash selection; One-Shot on by
default; Quantize off by default; and Accent Volume 100%, separate from kit
Volume. Project Quantize waits for the next quarter-note boundary only while
the pattern runs; otherwise it triggers immediately. One-Shot Off uses a
2 ms linear release fade. Assistive-technology click activation has a
60 ms minimum hold to produce an audible momentary accent. These details,
timings, and defaults are local design choices and are not Prime settings.

The effect adds 40 B to the prior browser/WASM state (49,536 B active; 0 B
disabled) and 48 B to the prior native state (49,560 B). It adds no audio
buffer or fixed latency; the processing path allocates no memory. The browser
test uses HeadlessChrome 151 at 48 kHz on the existing prerecorded stereo
Guitar-TECHS DI. Accent RMS difference is 0.202138; half/full Accent Volume
ratio is 0.500000. One-Shot On continues after pointer release with 0.200660
tail RMS difference. One-Shot Off gives exact silence after the acknowledged
release plus a 20 ms callback-scheduling margin. The accessible-click path
produces a 0.153227 RMS difference with One-Shot Off. Browser effect memory is
49,536 B active and 0 B disabled; the preexisting 96 MiB WASM heap is fixed
and is not incremental effect memory.

The Release CPU benchmark used an AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame
callbacks (2.6667 ms deadline), deterministic noise input, 2,000 warm-up and
10,000 measured callbacks per continuous profile (750 measured callbacks for
the two launch profiles). The timer covers the effect `process()` call;
buffer restoration is outside it. Values are the processor time as a share of
one callback deadline, not a Prime or hardware DSP meter:

| Project profile | p50 / p95 / p99 / p99.9 / max budget (%) | Deadline misses | Native state | Process allocations |
|---|---:|---:|---:|---:|
| Default continuous pattern | 0.193 / 0.197 / 0.270 / 0.483 / 1.234 | 0/10,000 | 49,560 B | 0 |
| Auto Fill every 4 bars | 0.194 / 0.278 / 0.319 / 0.697 / 1.856 | 0/10,000 | 49,560 B | 0 |
| Crash, immediate One-Shot every 100 callbacks | 0.193 / 0.197 / 0.283 / 0.518 / 0.802 | 0/10,000 | 49,560 B | 0 |
| Crash, quantized One-Shot every 100 callbacks | 0.194 / 0.198 / 0.266 / 0.483 / 0.606 | 0/10,000 | 49,560 B | 0 |
| Crash, press/release every 100 callbacks | 0.192 / 0.198 / 0.269 / 0.506 / 0.720 | 0/10,000 | 49,560 B | 0 |
| Snare, immediate One-Shot every 100 callbacks | 0.205 / 0.282 / 0.307 / 0.563 / 0.995 | 0/10,000 | 49,560 B | 0 |
| Immediate first bar | 0.153 / 0.217 / 0.377 / 0.690 / 0.690 | 0/750 | 49,560 B | 0 |
| Count-In first bar | 0.123 / 0.171 / 0.184 / 0.434 / 0.434 | 0/750 | 49,560 B | 0 |

`make -s test-prime-drum-machine`, `make -s web-test-prime-drum-machine`,
`make -s test-windows-host`, `make -s windows-cross-build`, and full
`make -s test` pass; the full run includes 13 fixture-safety tests, 6 effect
descriptor tests, documentation validation, and 167/167 CTests. The WASAPI
processor test covers the shared Windows audio processor; the 92-step MinGW
build compiles the Windows live host. These Linux-hosted checks do not prove
physical Windows playback or target-device timing. Human listening, Prime
hardware comparison, installed firmware, and sustained Android/Linux/Windows
device timing remain manual. No Prime samples, factory patterns, settings,
DSP, or sound parity are claimed.

## HeadRush Prime Drum Machine Fill Select — project-authored bank and modes (2026-12-10)

Prime User Guide v5.0.0 §4.11.3 (printed pp. 46–47) documents Rnd-Rob
(available fills in list order), Random, numbered fill choices, and enable
boxes for Random/Round Robin. A screenshot shows eight slots with four enabled;
it is an example, not proof of a universal count or default. The official
Downloads page lists the v5.2 guide and firmware; cumulative v5.2 notes do not
describe a Fill Select change, so continuity and installed-unit firmware remain
unknown.

TabletFX adds four original generated turnaround variations, Fixed,
Round-robin, and Random selection, and a four-bit enabled-fill mask. Project
defaults are Fixed Fill 1 and all four enabled; an empty mask falls back to the
fixed choice. Automatic Fill uses the same mode. These are project behaviors,
not Prime settings, fills, samples, DSP, or sound parity. Selection occurs on
fill commands or automatic-fill boundaries; the per-sample audio path adds no
selection work. The effect remains sample-free and has no output buffer, added
fixed latency, or processing allocation.

At 48 kHz stereo, the native object owns 49,568 B (+8 B from the preceding
49,560 B checkpoint); HeadlessChrome reports 49,552 B active WASM effect state
(+16 B from 49,536 B) and zero while disabled. The browser test played the
existing prerecorded stereo Guitar-TECHS DI. Fixed Fill 2 vs. Fill 3 had RMS
difference 0.0097417; one-enabled Round-robin and Random each matched fixed
Fill 3 at RMS 0. The existing WASM heap is fixed and not incremental effect
memory. Browser and Windows checks do not validate physical-device playback.

The Release benchmark runs on an AMD Ryzen 9 5950X with 48 kHz stereo and
128-frame callbacks (2.666667 ms budget), 2,000 warm-up and 10,000 measured
callbacks/profile. The timed region is `process()`; input restoration is outside
it. High-frequency stress uses 300 BPM, one-bar phrases, and Auto Fill every
bar, selecting roughly every 300 callbacks. Values are callback processor time
as a share of the deadline, not an effect-unit DSP meter:

| Project profile | p50 / p95 / p99 / p99.9 / max budget (%) | Deadline misses | Native state | Process allocations |
|---|---:|---:|---:|---:|
| Fixed Fill stress, every bar | 0.190 / 0.259 / 0.350 / 0.604 / 5.078 | 0/10,000 | 49,568 B | 0 |
| Round-robin stress, every bar | 0.191 / 0.281 / 0.345 / 0.764 / 2.909 | 0/10,000 | 49,568 B | 0 |
| Random stress, every bar | 0.195 / 0.274 / 0.380 / 0.789 / 25.992 | 0/10,000 | 49,568 B | 0 |

All maxima stayed below the 2.667 ms deadline; the largest observed value
(25.992%, about 693 µs) reflects a desktop timing outlier and is not a stable
DSP estimate. The mode p95 differences are within host timing variation, and
selection runs only at the fill boundary rather than per sample. The focused
native test, local-guitar browser/WASM test, Windows WASAPI processor test, and
MinGW live-host cross-build pass. The browser reports zero added fixed frames.
Human listening, Prime-device comparison, v5.2 control continuity, installed
firmware, physical Windows playback, and sustained target-device timing remain
manual or unknown.

### Project Next Pattern gesture behavior (2026-12-10)

Prime User Guide v5.0.0 §4.11.3 (printed pp. 46–47) documents Bridge, Fill,
Fill Hold, and double-press Outro/stop. TabletFX implements project-authored
Bridge/Fill/Fill Hold gestures and Outro behavior on the existing sample-free
Drum Machine. The project adds no samples, pattern buffer, or fixed audio-path
latency. Its state decisions occur at pattern step/bar boundaries; no
per-sample selection loop or processing allocation is added. Native state is
49,576 B (+8 B from the preceding Fill Select checkpoint), active WASM effect
state is 49,560 B (+8 B), and disabled browser state remains 0 B.

HeadlessChrome 151 at 48 kHz with the local prerecorded stereo Guitar-TECHS DI
verified the Fill-mode Part B transition (aligned RMS difference 0.00001727),
continued long-hold and pointer-cancel patterns after 4.5 s, and the double-tap
Outro/stop. Outro-vs-Part RMS difference was 0.0260482. The stopped tail's
5.5–6.0 s RMS was 0.00002690; its late/early decay ratio was 0.0154618 and its
late-tail/active-Part ratio was 0.0008498274. This is a signal-path regression,
not listening-quality evidence. The browser test does not compare the
post-cancellation Round-robin fill against separate fixed-fill captures
because that cross-capture output comparison remained phase-sensitive; a
deterministic native regression verifies that canceled Next Pattern gestures
do not consume Round-robin or Random state.

`make bench-prime-drum-machine` measured 2,000 warm-up and 10,000 callbacks per
profile on an AMD Ryzen 9 5950X Release build, 48 kHz stereo and 128-frame
callbacks (2.666667 ms deadline). The timed region is `process()`; input restore
is outside it. Next Pattern fill/advance sends a short press/release every 750
callbacks (one 2 s bar at 120 BPM), with one-bar phrases:

| Project profile | p50 / p95 / p99 / p99.9 / max (% budget) | Deadline misses | Native state | Process allocations |
|---|---:|---:|---:|---:|
| Default continuous pattern | 0.226 / 0.234 / 0.504 / 1.324 / 3.402 | 0/10,000 | 49,576 B | 0 |
| Auto Fill every 4 bars | 0.226 / 0.234 / 0.295 / 0.474 / 0.940 | 0/10,000 | 49,576 B | 0 |
| Fixed Fill selection stress, every bar | 0.226 / 0.234 / 0.301 / 0.464 / 6.480 | 0/10,000 | 49,576 B | 0 |
| Round-robin Fill selection stress, every bar | 0.225 / 0.233 / 0.239 / 0.908 / 1.308 | 0/10,000 | 49,576 B | 0 |
| Random Fill selection stress, every bar | 0.226 / 0.234 / 0.305 / 0.886 / 2.194 | 0/10,000 | 49,576 B | 0 |
| Next Pattern Fill advance, every bar | 0.223 / 0.227 / 0.308 / 0.884 / 4.916 | 0/10,000 | 49,576 B | 0 |

The Next Pattern profile's p50/p95/p99/p99.9/max correspond to about
5.95/6.05/8.21/23.57/131.09 µs of the 2,666.667 µs deadline. All measured
profiles had zero misses and zero process allocations. This isolated desktop
processor-call benchmark is not Prime DSP or target-device performance.
`make test-prime-drum-machine`, `make web-test-prime-drum-machine`,
`make test-windows-host`, `make windows-cross-build`, and full `make test`
pass. Human listening, physical Prime/Windows playback, v5.2 control
continuity, installed firmware, and target-device timing remain open.

### Project Drum Machine hold-to-mute (2026-12-15)

This is a momentary control on the existing project-authored ID 127 generator,
not a new effect. It suppresses generated drum voices while preserving the
incoming guitar and pattern progression. The effect already had a mute state;
the browser control uses its existing WASM control route. Windows adds one
lock-free atomic mute-state load per audio callback; its live host uses hold M
for mute while Space remains the accent key. It reuses the existing effect
state. No audio buffer, fixed algorithmic latency, or processing
allocation is added. State remains 49,576 B native and 49,560 B active WASM;
disabled browser state is 0 B.

`make -s bench-prime-drum-machine` on an AMD Ryzen 9 5950X Release build at
48 kHz stereo / 128-frame callbacks (2.666667 ms budget), 10,000 callbacks per
profile, measured default whole-generator p50/p95/p99/p99.9/max as
0.195/0.198/0.260/0.479/1.928% of the callback budget. It had zero misses and
zero processing allocations; all eleven additional fill/accent/Count-In profiles
also had zero misses and allocations. This benchmark is not a matched muted vs.
unmuted test and does not isolate the incremental cost of the Windows atomic or
mute branch. No new per-sample algorithm was introduced. These desktop
processor measurements are not a whole-chain or target-device guarantee.

HeadlessChrome 151 at 48 kHz using the local prerecorded stereo Guitar-TECHS
DI measured RMS difference 0 while mute was held and 0.02421315 vs. the dry
reference after a 213 ms hold/release. Focused native and Windows WASAPI tests
verify guitar passthrough, resumed generated audio, and zero callback
allocations. Device playback, human listening, physical Prime comparison, and
sustained target-device timing remain open; the Prime v5.2 guide body and exact
release/interactions remain unverified.

## Fractal FM9-family Multi-Delay feedback BPF and Filter LFO — 2026-12-10

`make -s bench-fractal-multitap-global-mix` measured matched project-authored
feedback-filter-off and all-four-filter-on profiles on an AMD Ryzen 9 5950X,
48 kHz stereo, with 128-frame callbacks (2.6667 ms budget), 3,000 warm-up and
20,000 measured callbacks. The disabled profile measured p50/p95/p99/p99.9/max
at 0.1819/0.1887/0.3116/0.5681/1.7614% of one callback deadline. With all four
filters active at Master Q 1, it measured 0.2063/0.2078/0.3154/0.7054/3.5247%.
The matched p95 difference was +0.0191 percentage points in this run; timing
variation means this single run does not establish a stable marginal CPU cost.
Both profiles had zero deadline misses. The benchmark reported 525,352 B for
the full Multi-Delay object plus existing ring storage, 160 B above the prior
pre-BPF record. The BPF adds no delay buffer or fixed latency; native tests
verify that `process()` does not allocate.

These are isolated desktop processor-call timings, not a whole-chain, tablet,
phone, Windows-device, or Fractal hardware DSP estimate. `make -s
test-fractal-multitap-global-mix` covers static-filter bounds, default-off
identity, feedback routing, high-Q stability, reset, partitioning, and
allocation. HeadlessChrome local prerecorded-guitar Play changed the capture at
existing Delay ID 72. MinGW Windows cross-build and the generic Windows host
test pass; actual Windows audio-device playback remains untested. The Filter LFO
is now implemented. Manual listening and device checks remain open.

The Filter LFO follow-up benchmark used the same Ryzen 9 5950X Release,
48 kHz stereo / 128-frame setup, with 3,000 warm-up and 20,000 measured
callbacks. All four static feedback BPFs measured p50/p95/p99/p99.9/max at
0.1958/0.2764/0.3683/0.9218/6.5961% of the 2.6667 ms deadline; the same BPFs
with the Filter LFO at 10 Hz and one-octave depth measured
0.2752/0.2888/0.4860/1.0819/8.9436%. The adjacent-profile p95 difference was
0.0124 percentage points in this run. Both profiles had zero misses. Full
object-inclusive state is 525,432 B, +80 B over the static-BPF measurement;
the LFO adds no delay buffer or fixed latency, and the native regression
confirms zero `process()` allocations. This single host run is not a stable
target-device cost estimate. Manual listening, physical FM9 comparison, exact
Mark II Turbo applicability, installed firmware, Windows audio-device playback,
and sustained Android/Linux/Windows timing remain open.

## Fender Tone Master Pro Large Plate Tone shelves — project-authored (2026-12-10)

The exact-model Model Guide v1.1.100 / Rev. A, printed p. 54, lists Large
Plate High Tone and Low Tone as post-reverb high/low shelves. It publishes no
numeric ranges, defaults, or pivots. The current Fender firmware history lists
v1.8.87 dated 2026-11-23; its notes do not mention Large Plate, and the
installed firmware is unknown. Low Damp's position is unspecified and it is
not implemented. [Model Guide, printed p. 54](https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=56)
· [firmware history](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates)

TabletFX adds two project-authored one-pole shelves after the existing wet
plate network and before dry/wet mixing. Low Tone and High Tone each range
from −12 to +12 dB and default to 0 dB. Their 240 Hz and 6.5 kHz pivots,
filter shape, post-wet placement, and 20 ms ramps are project choices, not
Fender parameter mappings. Neutral defaults leave shared Spectral, Shimmer,
and Celestial wrapper sounds unchanged. Native state is 147,552 B (+56 B vs.
the prior 147,496 B measurement); focused active browser/WASM effect memory is
147,216 B. This adds no buffer, fixed latency, or processing-time allocation.

`make -s test-plate-reverb`, `make -s web-test-plate-reverb`, `make -s
test-windows-host`, `make -s windows-cross-build`, and `make -s test` pass.
HeadlessChrome 151 played the local prerecorded Guitar-TECHS DI at 48 kHz.
Two fresh runs produced identical neutral-to-Low −12 dB RMS difference
0.0039506672 and neutral-to-High −12 dB RMS difference 0.00008730485. These
fixture-specific values confirm that both controls change the wet output; they
are not frequency-response measurements. Neutral-output tests pass exactly;
the Windows host regression verifies response, bounds, finite output, and no
callback allocation. Physical Windows playback and human listening remain
open.

One matched Release benchmark on an AMD Ryzen 9 5950X used 48 kHz stereo,
128-frame callbacks (2.666667 ms budget), 3,000 warm-up, and 20,000 measured
callbacks. Values are p50/p95/p99/p99.9/max callback time as a percentage of
one callback budget:

| Plate profile | p50 / p95 / p99 / p99.9 / max (%) | Native state |
|---|---:|---:|
| Tone shelves neutral | 0.5948 / 0.8588 / 1.2312 / 4.8879 / 7.2906 | 147,552 B |
| Low Tone −12 dB, High Tone +12 dB | 0.5963 / 1.0534 / 1.4820 / 4.3303 / 10.1766 | 147,552 B |

The matched p95 difference was +0.1946 percentage points in this run; the
largest callbacks stayed below 11% of the 2.667 ms deadline. This single-run
desktop processor timing is not a stable marginal CPU estimate, whole-chain
result, target-device guarantee, or Fender DSP percentage. Manual listening,
physical Tone Master Pro comparison, installed firmware, and sustained
Android/Linux/Windows device timing remain open.

## Fender Tone Master Pro Large Plate Low Damp — 2026-12-10

The current official [Tone Master Pro Model Guide H, printed p. 102 / PDF
p. 104](https://www.fmicassets.com/Damroot/Original/10146/OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf#page=104)
says Low Damp adjusts low-frequency content in the reverb. It publishes no
range, default, curve, pivot, or routing. Fender's current [firmware history](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates)
lists v1.8.87 dated 2026-11-23 and no Large Plate control change; installed
firmware remains unknown. Low Damp is distinct from the separately documented
post-reverb Low Tone shelf.

TabletFX implements Low Damp as a project-authored one-pole 240 Hz low shelf
inside the eight-line feedback network before existing High Damp. The project
range is −12…0 dB, default is neutral at 0 dB, and parameter smoothing is 20 ms.
Range, default, curve, pivot, position, and ramp are design choices, not
Fender settings or DSP/sound parity. At 48 kHz stereo, effect state is 147,640
B native and 147,300 B active WASM, increases of 88 B and 84 B from the
Tone-shelves checkpoint. No delay buffer, fixed latency, or `process()`
allocation is added. Shared Spectral, Shimmer, and Celestial wrapper controls
stay neutral.

The browser test uses HeadlessChrome 151 with the existing local prerecorded
Guitar-TECHS DI at 48 kHz stereo. At 100% wet, Low Damp −12 dB changes the
capture by 0.0015660755 RMS / 0.0069096172 peak relative to neutral. This
confirms a signal change only; it is not a response curve or listening-quality
result. Native tests cover bounds, the low/high-band response distinction,
neutral identity, dry mix, irregular-block continuity, reset, finite recovery,
and no processing allocation. The Windows WASAPI test verifies parser bounds,
feature routing, response, and allocation behavior; the MinGW build includes
the shared core, offline CLI, and Windows host.

`make -s bench-plate-reverb` measured one paired profile run on an AMD Ryzen 9
5950X Release build at 48 kHz stereo, 128-frame callbacks (2.666667 ms budget),
3,000 warm-up and 20,000 measured callbacks per profile:

| Profile | p50 / p95 / p99 / p99.9 / max (% of callback budget) | State | Allocations | Misses |
|---|---:|---:|---:|---:|
| Low Damp neutral (0 dB) | 0.890 / 1.129 / 1.442 / 4.197 / 24.342 | 147,640 B | 0 | 0/20,000 |
| Low Damp −12 dB | 0.964 / 1.275 / 1.531 / 3.636 / 50.187 | 147,640 B | 0 | 0/20,000 |

These are isolated desktop processor-call times, not a whole-chain share,
incremental comparison against the pre-change binary, target-device timing, or
Fender's hardware DSP meter. The high max values are below the callback
deadline but reflect host scheduling variability. Human listening, physical
Tone Master Pro comparison, installed firmware, physical Windows audio, and
sustained Android/Linux/Windows device timing remain open.

## XR1 Phrase Looper Playback Level role — 2026-12-10

The exact XR1 User Manual V1.1.0 Looper page lists Playback Level from −50 dB to 0 dB, but publishes no default or explanation of overdub monitoring. This is a project-authored control on the existing Phrase Looper at picker ID 60: 0 dB default, with a dB slider down to −50 dB. It multiplies only the loop return in Play and overdub monitoring; live input remains unity, and the stored overdub sum does not include Playback Level. This behavior is an explicit project choice, not XR1 behavior or DSP parity. Simple Looper applicability and installed firmware are unknown. See the [XR1 Looper manual](https://wiki.xrecer.com/docs/looper/index.html).

On the AMD Ryzen 9 5950X, GCC 13.3.0, CMake Release build, the maximum 192,000-frame stereo loop uses 3,072,224 B native state (3,072,000 B sample storage), an increase of 8 B. No new sample buffer, callback allocation, or fixed latency is added. The 48 kHz / 128-frame callback budget is 2.666667 ms. Each profile below uses 256 warm-up and 30,000 measured calls to `process()`; recording/setup and input-block regeneration are outside timed intervals. Values are percentages of the callback budget, not whole-chain or target-device CPU load.

| Profile | p50 / p95 / p99 / p99.9 / max budget share | Deadline misses |
|---|---:|---:|
| Playback, 0 dB (run 1) | 0.053625 / 0.078000 / 0.094125 / 0.558000 / 57.907537% | 0/30,000 |
| Playback, −50 dB (run 1) | 0.056287 / 0.087000 / 0.103875 / 0.552412 / 169.726200% | 1/30,000 |
| Playback, 0 dB (repeat) | 0.034125 / 0.054788 / 0.059250 / 0.332250 / 4.351650% | 0/30,000 |
| Playback, −50 dB (repeat) | 0.033750 / 0.054000 / 0.059625 / 0.255000 / 8.995762% | 0/30,000 |
| Playback, 0 dB (run 3) | 0.033000 / 0.053250 / 0.080250 / 0.301125 / 7.491188% | 0/30,000 |
| Playback, −50 dB (run 3) | 0.033000 / 0.057375 / 0.072000 / 0.217500 / 1.888575% | 0/30,000 |

The first run includes host scheduling outliers, including one deadline miss in the −50 dB profile; runs two and three had no misses. The p95 difference changed sign across runs, so these measurements do not establish a stable marginal CPU cost. The two cleanest runs kept both p95 values near 0.055% of one callback budget. The control adds a gain multiply per loop-return sample, with no observed repeatable p95 increase. These isolated desktop measurements are not a device guarantee.

The HeadlessChrome 151 / WASM browser test used the existing local prerecorded Guitar-TECHS DI, then replayed the captured phrase through the same picker path with silent live input. The latest −20 dB capture measured 0.0062768 RMS versus 0.0674190 at unity (ratio 0.09310; expected approximately 0.1, with capture-window variation). Native coverage verifies exact sample scaling, −50…0 dB clamping, non-finite input handling, overdub-monitoring separation, preserved stored overdub audio, and zero process allocations. The browser reports 3,072,160 B effect memory, +8 B from the prior state. The 102-target Windows MinGW build and WASAPI live-host processor regression pass; they do not constitute physical Windows device playback or XR1 hardware verification. No XR1 defaults, control law, DSP, sound, or firmware parity is claimed.

## XR1 Phrase Looper High Pass and Low Pass — 2026-12-12

The XR1 User Manual V1.1.0 (November 2026) Looper page names High Pass and
Low Pass and says each reduces frequencies on one side of its selected
frequency. It does not publish numerical bounds/defaults, filter slope or
topology, or signal placement; the manual date does not establish installed
firmware. TabletFX adds project-authored 0–20,000 Hz cuts to existing Phrase
Looper ID 60, default Off, with an effective maximum of min(20,000 Hz, 0.45 ×
sample rate). Its one-pole filters affect only the wet loop return during
playback and overdub monitoring. Live input and stored loop samples are
unchanged. The browser slider step is 100 Hz. The controls add no fixed latency,
loop buffer, or `process()` allocation.

At maximum stereo capacity the two existing sample buffers account for
3,072,000 B; total native looper state is 3,072,264 B (+40 B from the prior
Playback-Level state). Active browser/WASM effect memory is 3,072,200 B (+40 B).
Native tests check Off defaults, valid and invalid cutoffs, the 0.45 × sample
rate cap, high/low frequency response, unchanged sample storage, and zero
processing allocations. HeadlessChrome 151 used the existing local prerecorded
Guitar-TECHS DI through Play at 48 kHz stereo: the latest unity loop-return RMS
was 0.0682748, High Pass at 1,200 Hz produced 0.0118517, and Low Pass at 100 Hz
produced 0.0386199. Browser capture-window timing varies, so these values show
the controls reach the playback route rather than defining a transfer curve or
listening-quality score. Active WASM looper memory was 3,072,200 B.

The Windows host exposes startup options `--phrase-looper-high-pass-hz` and
`--phrase-looper-low-pass-hz` (0 means Off), prepares the fixed loop buffers
before stream start, and queues Record/Play/Stop via a lock-free byte atomic.
On a Linux test host, five 5,000-callback paired processor-route runs used
48 kHz stereo and 128 frames per callback (2.666667 ms deadline). Median p95
callback time was 0.076125% of budget with both cuts active (1,000 Hz HP and
5,000 Hz LP) and 0.063000% with both Off, a median paired p95 difference of
0.013125 percentage points (about 0.35 μs per callback budget). Across the five
runs, active p95 ranged 0.056625–0.238875%, Off p95 0.046500–0.196875%, and
paired p95 differences +0.010125…+0.042000 points; the first high observation
and run-to-run spread show host timing variation. All runs had zero deadline
misses and callback allocations. These processor timings do not measure the
physical WASAPI endpoint, whole-chain CPU, target-device load, or XRecer's DSP.
`make -s test-windows-host` and the 108-target MinGW build pass; physical Windows
playback remains manual.

## Fractal Multi-Delay Low/High Cut slopes — 2026-12-11

The project-authored slope controls are on the existing Multi-Delay at Delay picker ID 72. Native and WASM defaults are 6 dB/octave on both cut filters; this follows the Fractal Blocks Guide's documented 6–36 dB/octave range while preserving the previous one-pole response exactly. Settings step by 6 dB/octave through 36. The source publishes no defaults. Both filters affect only the wet delay path. The project uses fixed, precomputed Butterworth cascade sections for steeper settings, with no heap use or coefficient calculations in `process()`. It adds no delay storage or fixed path latency and allocates nothing while processing.

At 48 kHz stereo, native object-inclusive state is 541,472 B (+320 B); the focused browser reports 541,388 B for the active WASM Multi-Delay instance. These values include the existing delay storage and are not the incremental filter-state size alone.

HeadlessChrome 151 played the existing local Guitar-TECHS DI at 48 kHz. In Quad Series with 100% wet mix, moving Low Cut at 700 Hz from 6 to 36 dB/octave changed the captured output by RMS 0.0023306877; moving High Cut at 2,500 Hz from 6 to 36 dB/octave changed it by RMS 0.0002654270. The browser check also verifies 6 dB/octave defaults, displayed values, WASM parameter routing, native/browser chain agreement, and active effect memory. These fixture-specific differences establish that both controls reach the wet audio path; they are not response curves or listening-quality results.

The focused native test covers project defaults, clamp/snap behavior, stronger attenuation, dry-path identity, unchanged tap onset, and allocation-free processing at maximum slope. The Windows host test checks `--effect multi-delay`, both discrete slope options, invalid-step and missing-effect rejection, live callback output, finite samples, and zero callback allocations. The final `make -s windows-cross-build` rebuilt and linked 7 affected MinGW targets, including the shared C++ core and live host. An earlier 103-target full build preceded the host-option change; no physical Windows playback was done.

The matched Linux Release benchmark used an AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame callbacks (2.666667 ms budget), 3,000 warm-up and 20,000 measured callbacks. The repeat run produced:

| Multi-Delay topology / slope profile | p50 / p95 / p99 / p99.9 / max (% of callback budget) | Native state | Deadline misses |
|---|---:|---:|---:|
| Quad Parallel, 6 dB/oct both cuts | 0.1537 / 0.1552 / 0.2910 / 0.4463 / 1.0853 | 541,472 B | 0/20,000 |
| Quad Parallel, 36 dB/oct both cuts | 0.2453 / 0.2479 / 0.4234 / 0.5532 / 1.0931 | 541,472 B | 0/20,000 |
| Quad Series, 6 dB/oct both cuts | 0.1624 / 0.1643 / 0.2944 / 0.4729 / 1.1955 | 541,472 B | 0/20,000 |
| Quad Series, 36 dB/oct both cuts | 0.2389 / 0.2475 / 0.4129 / 0.5164 / 0.9626 | 541,472 B | 0/20,000 |

The matched p95 rises by 0.0927 percentage points for Quad Parallel and 0.0832 points for Quad Series. In this repeat, the 36 dB/oct profiles stayed below 0.25% of the callback budget at p95, with no deadline misses. An earlier run had host-scheduling spikes (including 0.4245% p95 for Quad Series at 36 dB/octave) but also 0/20,000 misses. These are isolated processor-call measurements, not whole-chain/device CPU or Fractal's hardware DSP meter; system timing varies, so the repeats do not establish a stable marginal cost. The additional 320 B is fixed across settings; increasing slope adds no further memory.

## Fractal FM9-family Chromatic Pitch Input Gain (project-authored, 2026-12-11)

The November 2026 Blocks Guide, printed p. 4, defines Input Gain as changing the signal fed into the effect processor without changing dry audio; printed p. 86 lists it on the Pitch Mix page. The Guide gives no bounds or default. The project adds a cached linear gain to the active pitch-voice feed only, with a 0 dB neutral project default and −24…+12 dB project range. The immediate dry path and Dual Chromatic feedback returns are not scaled. At unity, the sample multiply is skipped. No buffer, fixed latency, or processing allocation is added. This is not a Fractal range, default, algorithm, or DSP estimate.

The paired benchmark used an AMD Ryzen 9 5950X, Release build, 48 kHz stereo, 128-frame callbacks (2.666667 ms budget), 2,000 warm-up calls and 20,000 measured callbacks per profile. It reports process CPU as a percentage of one callback deadline, not whole-system CPU or device DSP.

| Pitch mode | Input Gain | p50 / p95 callback budget share | Deadline misses |
|---|---:|---:|---:|
| Dual, Mix 50% | 0 dB | 12.525 / 16.613% | 0/20,000 |
| Dual, Mix 50% | +6.021 dB | 12.562 / 16.613% | 0/20,000 |
| Quad, Mix 50% | 0 dB | 25.763 / 34.013% | 1/20,000 |
| Quad, Mix 50% | +6.021 dB | 25.800 / 34.050% | 2/20,000 |
| Quad Chromatic Delay, Mix 50% | 0 dB | 25.763 / 33.750% | 1/20,000 |
| Quad Chromatic Delay, Mix 50% | +6.021 dB | 25.650 / 33.488% | 0/20,000 |

Across paired modes, observed p50 differences were −0.113 to +0.037 percentage points and p95 differences were −0.262 to +0.037 points; these do not show a stable marginal cost. Deadline misses varied from zero to two per 20,000 calls, so they are not attributed to the gain control. Median callback use remains driven by the existing pitch engine (about 12.5% Dual and 25.7% four-voice for this measured configuration); target-device headroom still requires testing.

The native object reports 2,789,192 B across the measured modes; focused HeadlessChrome 151 reports 2,771,580 B for the active WASM effect. Each increased by 8 B from the preceding Kill Dry checkpoint. Existing wet-path latency remains 256 samples / 5.333 ms at 48 kHz, with a 2,048-sample analysis window (42.667 ms); Input Gain adds no latency.

The browser smoke uses the existing local prerecorded Guitar-TECHS stereo DI. At +6 dB it changes the captured output (difference RMS 0.0190009843) and confirms no memory change; Mix=0 plus +12 dB is verified in the routed payload, while exact dry identity is checked natively. Browser Play also covers Kill Dry, formant correction/shift, wet filtering, pitch shift, and Quad Delay. Windows-host tests cover the CLI range and processed audio without callback allocations; the final MinGW cross-build compiled and linked all 104 targets, including the live host. Physical Windows playback, human listening, exact Mark II Turbo applicability, installed firmware, and sustained target-device timing remain unverified.

## Fender Tone Master Pro Large Room High/Low EQ — 2026-12-11

The exact-model Model Guide v1.1.100 / Rev. A, printed p. 54, names High EQ
and Low EQ for Large Room but does not publish ranges, defaults, pivots, filter
law, or placement. The current official Model Guide H could not be inspected;
its applicability is unknown. The official firmware page lists v1.8.87
(2026-11-23) without a Large Room EQ note, which does not show that behavior is
unchanged. Installed firmware remains unknown. These are source limits, not
manufacturer parameter specifications.

TabletFX maps the roles as project-authored one-pole shelves after the Room
Reverb tank on the wet path only: Low EQ −12…+12 dB (0 dB default, 280 Hz
project pivot) and High EQ −12…+12 dB (0 dB default, 5.2 kHz project pivot).
Changes ramp over 20 ms. Mix 0 preserves exact dry samples, the existing ±8
Stack wet-state cap remains after the shelves, and no new picker entry or delay
buffer is added. This adds no fixed path latency or process-time allocation.
At 48 kHz stereo, native `memory_bytes()` is 115,872 B (+64 B versus the
115,808 B Diffuse build) and the active WASM effect reports 115,656 B (+60 B
versus 115,596 B). These are full Room Reverb effect-state measurements, not
the memory of just the EQ fields.

HeadlessChrome 151 played the existing local prerecorded stereo Guitar-TECHS
DI through the Reverb ID 28 picker path. At +12 dB versus the neutral capture,
the observed output-difference RMS was 0.1086502 for Low EQ and 0.00371306 for
High EQ. These fixture-specific changes establish browser parameter routing,
not a response curve or listening-quality result. Native tests cover defaults,
bounds/non-finite fallback, independent wet response, live-ramp partition
invariance, exact dry identity at Mix 0, state, and zero processing allocations.
The portable WASAPI host test passes; its default profile measured p50/p95/max
of 0.2607/0.3038/0.3173% of a 2.6667 ms callback budget, with no callback
allocations. This default-profile result is not an isolated EQ CPU increment.
The MinGW cross-build includes the Windows live host and tests; physical device
playback was not tested.

The matched Release benchmark used an AMD Ryzen 9 5950X, 48 kHz stereo,
128-frame callbacks (2.6667 ms budget), 3,000 warm-up and 20,000 measured
callbacks per profile, repeated three times. Values below are the median across
the three runs of each profile's p50/p95/p99/p99.9/max process-CPU share of one
callback deadline. Wall-clock deadline misses were zero in every run/profile.

| Room Reverb profile | p50 / p95 / p99 / p99.9 / max (% of callback budget) | Native state |
| --- | ---: | ---: |
| Neutral (Low/High EQ 0 dB) | 0.1609 / 0.2715 / 0.3570 / 0.6345 / 4.6344 | 115,872 B |
| Low EQ +12 dB | 0.1725 / 0.2171 / 0.2869 / 0.6521 / 2.5032 | 115,872 B |
| High EQ +12 dB | 0.1725 / 0.2681 / 0.3600 / 1.2829 / 3.5034 | 115,872 B |
| Low and High EQ +12 dB | 0.1755 / 0.2809 / 0.3964 / 1.1171 / 5.7834 | 115,872 B |

The active-profile p95 deltas versus neutral were −0.0544, −0.0034, and
+0.0094 percentage points for Low, High, and both shelves. Differences are
small and vary between runs; they do not establish a stable incremental CPU
cost. One both-shelves run had a 26.9021% maximum outlier but no wall-clock
deadline miss. These isolated processor-call measurements are not Fender DSP,
whole-chain usage, or Android/Linux/Windows device estimates. Human listening,
physical Tone Master Pro comparison, installed firmware, and sustained target
device timing remain open.

## Fender Tone Master Pro Large Room low-frequency Dispersion (REV-21, 2026-12-12)

The exact-model [Model Guide v1.1.100 / Rev. A](https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=56), printed p. 54, describes the Large Room Dispersion Switch as adjusting the amount of delay applied to low frequencies in the reverb trail. It does not specify a numeric delay, range, default, switch states, filter law, placement, topology, DSP, or latency. The current [U.S. firmware history](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates), checked 2026-12-12, lists v1.8.87 dated 2026-11-23; its notes correct a Virtual Capo semitone issue and do not mention Large Room. This does not establish unchanged behavior or installed firmware. The newer official Model Guide H PDF could not be inspected, so its applicability remains unknown.

TabletFX implements a project-authored default-Off control on the existing Room Reverb ID 28: a one-pole 250 Hz low-pass of the wet signal, fixed 4 ms delay on that low component, immediate high remainder, and 20 ms blend ramp. These choices are not Fender parameters or parity. The dry path keeps zero added latency, while the low wet component has the intentional 4 ms delay. Its stereo storage is preallocated even while Off, avoiding allocation when toggled; the Off path skips dispersion sample work after the 20 ms ramp completes. At 48 kHz stereo this changes `RoomReverb::memory_bytes()` from 116,088 to 117,720 B (+1,632 B) and active WASM memory from 115,876 to 117,476 B (+1,600 B). The same state is held Off and On; `process()` does not allocate.

The HeadlessChrome local prerecorded stereo Guitar-TECHS DI Play check goes through the categorized Reverb picker at ID 28. Off is the default; changing dispersion to On yields a captured-output difference RMS of 0.0624786. This verifies routed audible output on that fixture, not response quality or product parity. The portable WASAPI host tests cover the project option and active DSP callback, and the 107-target MinGW build compiles the live host and tests. No physical Windows endpoint was played.

The matched benchmark used an AMD Ryzen 9 5950X Release build, 48 kHz stereo, 128-frame callbacks (2.6667 ms deadline), 3,000 warm-up and 20,000 measured callbacks per profile, repeated three times. Entries show Off / On p50 and p95 CPU time as a percentage of one callback deadline:

| Run | Dispersion Off p50 / p95 | Dispersion On p50 / p95 | Deadline misses Off / On |
| --- | ---: | ---: | ---: |
| 1 | 0.1673 / 0.3360% | 0.1901 / 0.3657% | 0 / 0 |
| 2 | 0.1721 / 0.3600% | 0.1924 / 0.3750% | 0 / 0 |
| 3 | 0.3071 / 0.6825% | 0.3131 / 0.5408% | 0 / 0 |
| Median of runs | 0.1721 / 0.3600% | 0.1924 / 0.3750% | 0 / 0 per run |

The median-of-run p50 difference is +0.0203 percentage points; p95 is
+0.0150 points, but the paired p95 delta changes sign in the scheduling-noisy
third run. Do not treat the small marginal difference as a stable cost
estimate. These are full Room Reverb process timings, not vendor DSP, whole-chain
load, or Android/Linux/Windows device performance. Human listening, physical
comparison, Guide H applicability, installed firmware, endpoint playback, and
sustained target-device timing remain open.

## Fractal FM9-family Plex Delay time-LFO project role (2026-12-11)

The November 2026 Fractal Blocks Guide (printed p. 90) lists Plex Delay LFO
Rate, Depth, and Tempo sync, but leaves waveform, numeric limits/defaults,
detailed routing, and DSP cost unpublished. TabletFX implements a project-
authored sine LFO inside existing Delay ID 76: Off/0 ms depth by default,
0.05–10 Hz (0.50 Hz default), 0–8 ms depth, 14 tempo divisions, bounded
fractional delay reads, and a 5 ms depth ramp. It shares one phase/sine
calculation across active lines per frame and reuses existing delay history.
Native state is 1,312,536 B (+136 B); active browser/WASM effect state is
1,312,392 B. The feature adds no delay ring, fixed latency, or processing-time
allocation.

AMD Ryzen 9 5950X, GCC 13.3, CMake Release, 48 kHz stereo, 128-frame callbacks
(2.6667 ms deadline), 3,000 warm-up and 20,000 measured calls/profile, three
runs. Values are median-of-run isolated `process()` time as a percent of one
callback deadline; they do not represent whole-chain load, Fractal DSP use, or
target-device CPU.

| Active lines / mode | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 / Off | 0.1200% | 0.2186% | 0.2603% | 0.5925% | 4.8332% | 0/20,000 |
| 1 / On, 1 Hz / 4 ms | 0.1751% | 0.3008% | 0.4013% | 0.7242% | 5.5670% | 0/20,000 |
| 8 / Off | 0.2453% | 0.7467% | 1.0718% | 1.5559% | 5.3443% | 0/20,000 |
| 8 / On, 1 Hz / 4 ms | 0.4639% | 1.0875% | 1.5458% | 2.4462% | 4.9899% | 0/20,000 |

All profiles had zero deadline misses. The maximums are scheduler-sensitive host
outliers; measured p95 increases by 0.0822 percentage points at one line and
0.3408 points at eight lines. Focused native and offline CLI tests pass; the
HeadlessChrome 151 local Guitar-TECHS DI browser smoke reports free-rate and
quarter-note/120-BPM output-difference RMS 0.00041004 and 0.00039355. Windows
host checks and the MinGW cross-build pass. Human listening, exact model/firmware
applicability, physical Windows playback, and target-device timing remain open.

## Fractal-family Reverb frequency-dependent decay role — project-authored (2026-12-11)

The November 2026 [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf), printed p. 94, describes the Reverb block as multiband and names Crossover Frequency, Low Freq Time, and High Freq Time. It describes shortening the high-frequency decay for an absorptive room. Spring types show a different Basic-page parameter set. Numeric bounds/defaults and DSP cost are not published; exact FM9 Mark II Turbo applicability and installed firmware remain unknown.

TabletFX maps those control roles onto existing Room Reverb ID 28. Frequency-dependent decay is Off by default. When enabled, a one-pole split weights the already damped comb feedback with independent low/high T60 gains. Project settings are 80 Hz to min(8 kHz, 0.4 × sample rate) crossover (500 Hz default), Low/High Freq Time 0.15–8 s (both 0.8 s default), and 20 ms control smoothing. Enabling the mode seeds both T60s from the current Decay slider; equal T60s reproduce the prior damped feedback response. This project-authored algorithm does not claim Fractal settings or sound parity.

At 48 kHz stereo, `RoomReverb::memory_bytes()` is 116,088 B, +216 B from the prior 115,872 B state; the active browser/WASM effect reports 115,876 B, +220 B from 115,656 B. All settings use the same fixed state. The change adds no delay buffer, fixed path latency, or `process()` allocation. The focused test asserts zero processing allocations and equal-time compatibility.

The isolated Linux Release benchmark used AMD Ryzen 9 5950X, 128-frame callbacks (2.6667 ms budget), 3,000 warm-up and 20,000 measured callbacks/profile, repeated three times. The table reports the median across runs of each percentile as a percentage of one callback budget. These are Room processor-call measurements, not whole-chain load, Fractal's hardware DSP meter, or target-device estimates.

| Room Reverb profile | p50 / p95 / p99 / p99.9 / max budget share | Deadline misses | Native state |
| --- | ---: | ---: | ---: |
| Frequency decay Off | 0.1733 / 0.3019 / 0.3540 / 0.5329 / 1.6763% | 0/20,000 per run | 116,088 B |
| On, Low/High 1.8/1.8 s | 0.1890 / 0.2876 / 0.4114 / 0.6866 / 1.8450% | 0/20,000 per run | 116,088 B |
| On, Low/High 3.0/0.3 s | 0.1852 / 0.1932 / 0.3799 / 0.5153 / 2.6600% | 0/20,000 per run | 116,088 B |
| On, Low/High 0.3/3.0 s | 0.1872 / 0.3480 / 0.4163 / 0.7654 / 3.3710% | 0/20,000 per run | 116,088 B |

The p50 increase over Off is 0.0119–0.0157 percentage points of the callback budget. p95 differences vary by run and direction; the host had concurrent workload, so these results do not establish a stable incremental cost. They do show the measured isolated processor remains far below the 2.6667 ms deadline in these runs. Human listening, physical comparison, Windows device playback, and sustained Android/Linux/Windows target timing remain open.

## Fractal Plex Delay project Bypass Mode — THRU and MUTE FX IN (2026-12-11)

The Linux Release Plex callback benchmark ran three times at 48 kHz stereo with 10,000 timed calls/profile after warm-up. Percentages are the median across the three runs of each percentile divided by one callback deadline. The processor reports 1,312,536 B of state in either mode, 0 B persistent memory delta, no process allocations, and no fixed dry-path latency. The MUTE FX IN path uses a fixed 1,024 B tail scratch array; that is the array capacity, not total compiler stack usage. THRU returns without processing the block. These are isolated desktop callback timings, not whole-chain CPU, Fractal's DSP meter, or device predictions.

| Mode / callback | p50 / p95 / p99 / p99.9 / max budget share | Misses | Native state |
| --- | ---: | ---: | ---: |
| THRU · 64 frames / 1.333 ms | 0.0015 / 0.00225 / 0.00225 / 0.00225 / 0.17475% | 0/10,000 | 1,312,536 B |
| MUTE FX IN · 64 frames / 1.333 ms | 0.33675 / 0.557325 / 0.705075 / 1.35157 / 3.00233% | 0/10,000 | 1,312,536 B |
| THRU · 128 frames / 2.667 ms | 0.00075 / 0.001125 / 0.001125 / 0.001125 / 0.16275% | 0/10,000 | 1,312,536 B |
| MUTE FX IN · 128 frames / 2.667 ms | 0.334875 / 0.539625 / 0.673538 / 0.999375 / 2.3892% | 0/10,000 | 1,312,536 B |

HeadlessChrome 151 local Guitar-TECHS DI Play reports 1,312,392 B active WASM Plex state and verifies the UI-to-WASM mode routing. The project-authored selector does not establish Fractal's Bypass Mode choices or behavior. Human listening, physical hardware/firmware comparison, Windows device playback, and sustained Android/Linux/Windows timing remain open.

## Fractal FM9-family Through-Zero Flanger Square LFO (2026-12-11)

`make -s bench-fractal-flanger-vco` measured the existing Through-Zero Flanger on an AMD Ryzen 9 5950X Linux Release build at 48 kHz stereo, 128 frames per callback (2.667 ms budget), with 3,000 warm-up and 20,000 measured callbacks. The Square profile used LFO High Cut 2 Hz. Reported p50/p95/p99/p99.9/max process-call times were 5.090/8.590/10.590/19.330/64.452 microseconds, or 0.191/0.322/0.397/0.725/2.417% of one callback budget. It recorded zero deadline misses. A matched Triangle/2 Hz profile measured p95 at 0.304%; the 0.018 percentage-point difference is a single-host timing result, not a stable isolated cost claim. This is the complete flanger processor-call share, not Fractal's DSP meter, full-chain cost, or a device prediction.

The measured native effect state is 15,752 B and the active browser/WASM effect state is 15,708 B. Square reuses the existing waveform parameter and High Cut smoothing path, adds no delay storage, no process-time allocation, and no fixed path latency. The existing through-zero paths can delay up to 384 frames at the default 8 ms maximum-time setting or 960 frames at the supported 20 ms maximum (48 kHz); Square adds none. The browser used local prerecorded Guitar-TECHS stereo DI and verified the UI selection and audible-path output difference, but this does not establish that damping eliminates every click on all material or rates. Physical Fractal behavior, human listening, Windows endpoint playback, exact Mark II Turbo applicability, installed firmware, and sustained Android/Linux/Windows device timing remain unverified.

## Standard Delay repeat Low/High Cut (2026-12-11)

The MELOFTY App Store V1.9.2 notes (2026-10-26) mention Delay High/Low Cut,
but do not identify the model, filter path/topology, parameter bounds/defaults,
or applicable installed firmware. TabletFX adds project-authored first-order
high-pass/low-pass filtering to the feedback signal before it is written back
into the existing Standard Delay ring (picker ID 21). It is disabled by default
with 120 Hz / 6 kHz reference values. Project controls are 20–1,000 Hz low cut
and 2–20 kHz high cut at 48 kHz, with core limits tightened at lower sample
rates. The initial dry pass is unaffected; the 350 ms repeat changes. This is
generic related coverage, not an AXOM effect match.

On an AMD Ryzen 9 5950X Linux Release build at 48 kHz stereo/128-frame blocks
(2.6667 ms budget; 3,000 warm-up and 20,000 measured callbacks), one run
measured p50/p95/p99/p99.9/max as 0.116/0.237/0.265/0.500/0.929% Off and
0.139/0.230/0.331/0.711/7.343% On. Under tempo-retarget-every-callback stress
the same run measured 0.165/0.323/0.329/0.737/23.328% Off and
0.209/0.356/0.396/0.723/20.959% On. All profiles had zero callbacks beyond the
2.6667 ms deadline, zero processing allocations, and finite output. The maximum
outliers are scheduler-sensitive. Repeated paired p95 changes are small and
vary in sign, so no precise marginal CPU percentage is established. Delay state
remains 768,832 B; active browser/WASM memory is 768,648 B Off and On. No ring,
fixed latency, or processing allocation is added. These isolated desktop
measurements are not full-chain or target-device guarantees.

## Rhythm Tap Delay isolated CPU and memory (2026-12-11)

`make -s bench` on the AMD Ryzen 9 5950X, Linux Release build, measures 48 kHz stereo blocks of 128 frames (2.6667 ms callback budget), with 2,000 warm-up and 5,000 measured processor calls. The printed percentage is elapsed processor-call time divided by that block deadline; buffer-copy time is outside the timed call. Two captured Rhythm Tap rows were:

| Run | p50 | p95 | p99 | p99.9 | max | Owned native memory |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Earlier run | 0.2895% | 0.3484% | 0.5175% | 0.8194% | 1.5863% | 1,049,232 B |
| Repeat | 0.3098% | 0.5786% | 0.7673% | 5.0034% | 5.8171% | 1,049,232 B |

Both maximum measured calls remained below the 2.6667 ms deadline; the high-percentile spread shows host scheduling/timing variability, so these two samples are not a stable device-cost estimate. The repeat's p95 was 0.5786% of the deadline (about 15.43 microseconds). Native and Windows callback tests verify no process-time allocation. The browser reports 1,049,120 B active effect memory. The effect uses a bounded, preallocated 1 MiB delay ring and adds no fixed dry-path latency; the delayed wet repeats are intentional. These figures are per effect, not total-chain CPU or a Fractal DSP meter, and they do not predict Android, Windows, or Linux device timing. Physical output/listening and sustained target-device timing remain manual.

## Rhythm Tap effect-input gain — paired CPU and memory (2026-12-11)

`make -s bench-rhythm-tap-input-gain` measures one Rhythm Tap processor on an AMD Ryzen 9 5950X Linux Release build. The workload is 48 kHz stereo, 128 frames (2.6667 ms callback budget), four active taps, 3,000 warm-up callbacks and 20,000 measured callbacks per profile. CPU values are measured processor-call time as a percentage of the callback budget; they are not a Fractal DSP meter or a target-device estimate.

| Paired run | Profile | p50 | p95 | p99 | p99.9 | Max | Misses / allocations |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0 dB unity | 0.296% | 0.510% | 0.616% | 0.834% | 1.711% | 0 / 0 |
| 1 | +6.0206 dB | 0.315% | 0.464% | 0.591% | 0.963% | 2.510% | 0 / 0 |
| 2 | 0 dB unity | 0.315% | 0.317% | 0.525% | 0.772% | 2.232% | 0 / 0 |
| 2 | +6.0206 dB | 0.315% | 0.410% | 0.536% | 0.771% | 1.458% | 0 / 0 |
| 3 | 0 dB unity | 0.314% | 0.448% | 0.537% | 0.770% | 5.324% | 0 / 0 |
| 3 | +6.0206 dB | 0.314% | 0.316% | 0.514% | 0.645% | 1.082% | 0 / 0 |

The paired p95 differences are −0.046, +0.093, and −0.132 percentage points, varying in sign with host timing; no stable marginal CPU delta can be claimed. All runs produced finite output, no missed 2.6667 ms deadlines, and no processing allocations. Native owned state is 1,049,240 B (+8 B from the previous Rhythm Tap build); active WASM effect state is 1,049,128 B (+8 B). The gain is cached on parameter changes and adds one multiply per input sample only when non-unity. It adds no ring/buffer storage and no fixed latency; the existing delayed wet path retains its prior delay behavior, and dry output remains immediate. These isolated callback measurements do not establish Android, Windows, Linux-device or full-chain cost.

## Fractal FM9-family Rhythm Tap Delay Global Mix — CPU and memory (2026-12-11)

The November 2026 Fractal Audio Blocks Guide lists Global Mix on the Rhythm Tap Mix page (printed p. 104) and defines it as an opt-in ±50% offset controlled by global Effects Mix (printed p. 4). It does not specify Rhythm Tap's combination law. TabletFX's effect-local project offset is clamped and combined with base Mix when parameters change; the audio callback receives the existing effective Mix and adds no per-sample operation. This implementation does not expose a shared preset/global Effects Mix control or claim Fractal DSP/settings parity.

The isolated Linux Release benchmark ran on an AMD Ryzen 9 5950X at 48 kHz stereo, 128-frame callbacks (2.6667 ms budget), with 3,000 warm-up and 20,000 measured callbacks per profile. Each pair stores +20 percentage points; the Off profile leaves the switch disabled, and the On profile enables it. Percentages are processor-call time divided by one callback budget.

| Paired run | Profile | p50 | p95 | p99 | p99.9 | Max | Misses / process allocations |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Global Mix Off | 0.360% | 0.635% | 0.858% | 1.385% | 5.433% | 0 / 0 |
| 1 | Global Mix +20 pp | 0.293% | 0.501% | 0.602% | 0.882% | 2.582% | 0 / 0 |
| 2 | Global Mix Off | 0.294% | 0.368% | 0.530% | 0.842% | 7.248% | 0 / 0 |
| 2 | Global Mix +20 pp | 0.294% | 0.471% | 0.552% | 0.975% | 5.277% | 0 / 0 |
| 3 | Global Mix Off | 0.294% | 0.302% | 0.495% | 0.851% | 10.669% | 0 / 0 |
| 3 | Global Mix +20 pp | 0.294% | 0.296% | 0.487% | 0.777% | 4.203% | 0 / 0 |

The paired p95 changes (−0.134, +0.103, −0.006 percentage points) vary in sign and do not establish a stable marginal cost. Every run produced finite output, zero deadline misses, and zero `process()` allocations. The highest enabled p95 is 0.501% (about 13.36 μs of 2.667 ms); observed max-call outliers are below the callback deadline. Native state remains 1,049,240 B and active WASM effect state 1,049,128 B; Global Mix adds no state or buffer and no fixed latency. These isolated desktop measurements do not predict full-chain or target-device CPU use.

## Fractal FM9-family Rhythm Tap Delay project Balance — CPU and memory (2026-12-11)

The November 2026 Blocks Guide lists Balance on the Rhythm Tap Mix page (printed p. 104) and describes it on printed p. 4 as shifting left/right while attenuating the opposite channel on both wet and dry output. The Rhythm Tap page publishes no numeric range, response curve, or mono behavior. A separate Output mixer example on printed p. 8 shows −100…+100; that range is not assumed for Rhythm Tap. TabletFX's project-authored balance is centered at 0%, bounded to ±100%, and applies cached linear gains after the wet/dry mix; mono and the exact center setting skip the balance operation. Off-center stereo uses two multiplies per frame and adds no buffer, ring storage, or fixed latency.

`make -s bench-rhythm-tap-input-gain` measures one Rhythm Tap processor on an AMD Ryzen 9 5950X Linux Release build. The paired workload is 48 kHz stereo, 128-frame callbacks (2.6667 ms budget), four active taps, 3,000 warm-up callbacks, and 20,000 measured callbacks/profile. Each center/+25% pair uses the same signal and settings; percentages are measured processor-call time divided by one callback budget.

| Paired run | Balance | p50 | p95 | p99 | p99.9 | Max | Misses / allocations |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Center / +25% | 0.313% / 0.314% | 0.383% / 0.323% | 0.538% / 0.531% | 0.731% / 0.717% | 1.253% / 1.317% | 0 / 0 each |
| 2 | Center / +25% | 0.312% / 0.291% | 0.377% / 0.297% | 0.539% / 0.474% | 0.666% / 0.621% | 1.021% / 1.376% | 0 / 0 each |
| 3 | Center / +25% | 0.290% / 0.291% | 0.293% / 0.293% | 0.486% / 0.441% | 0.674% / 0.536% | 1.738% / 1.590% | 0 / 0 each |

The paired p95 changes are −0.060, −0.080, and 0.000 percentage points. These short host runs do not resolve a stable marginal CPU increment; the highest active p95 is 0.323% (about 8.61 μs of 2.667 ms). Every profile produced finite output with zero deadline misses and zero process allocations. Native effect memory is 1,049,256 B (+16 B from the prior Rhythm Tap checkpoint); active WASM memory is 1,049,140 B (+12 B). Those additions are the Balance parameter and cached gains. These isolated desktop measurements do not predict Android, Windows, or target-device performance.

## Fractal FM9-family Rhythm Tap Delay bypass — CPU and memory (2026-12-11)

`make -s test-rhythm-tap-delay` includes a Release processor-call benchmark on an AMD Ryzen 9 5950X. The workload is a 10-tap Rhythm Tap at 48 kHz stereo, 128 frames per callback (2.6667 ms budget), with 10,000 steady bypass calls after one separately reported first call. Percentages are per-call time divided by the callback deadline; these are project measurements, not a Fractal DSP meter or target-device prediction.

| Run | Mode | First callback | p50 | p95 | p99 | p99.9 | max | Misses / allocations |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | THRU | 2.282% | 0.00075% | 0.00113% | 0.00113% | 0.00113% | 0.003% | 0 / 0 |
| 1 | MUTE FX IN | 0.686% | 0.646% | 0.869% | 1.133% | 1.644% | 22.206% | 0 / 0 |
| 2 | THRU | 4.578% | 0.00113% | 0.00113% | 0.00113% | 0.00113% | 0.00116% | 0 / 0 |
| 2 | MUTE FX IN | 0.826% | 0.762% | 1.142% | 1.335% | 2.044% | 3.738% | 0 / 0 |
| 3 | THRU | 2.145% | 0.00075% | 0.00113% | 0.00113% | 0.00113% | 0.01125% | 0 / 0 |
| 3 | MUTE FX IN | 0.694% | 0.647% | 0.959% | 1.232% | 3.068% | 11.848% | 0 / 0 |

The first THRU callback clears the existing 1 MiB ring; steady THRU then only copies through and does not touch the delay line. MUTE FX IN processes zero-input audio through the existing line using a bounded 1,024-byte stack scratch array (128 stereo frames), with no added heap state, audio buffer, ring storage, fixed latency, or process allocation. Across these three short desktop runs, MUTE FX IN p95 was 0.869–1.142% of the callback budget and every profile had zero misses. The largest single-call values are host scheduling/timing outliers, not missed deadlines. Native memory is 1,049,256 B; active browser/WASM memory is 1,049,144 B. The existing delay's intentionally delayed wet path remains; dry audio is immediate. Repeat the benchmark on target hardware before using these host figures as a device budget.

## Fender Tone Master Pro Large Hall Diffuse — CPU and memory (2026-12-11)

The project-authored 0–90% Diffuse setting changes the coefficient of the Hall Reverb's two existing allpass diffuser stages; default 72% maps to the former 0.72 coefficient. The control is smoothed by the pre-existing 20 ms parameter ramp. No new buffer or ring is allocated, the dry path has zero added fixed latency, and `process()` performs zero heap allocations. These measurements are project processor-call costs, not Fender DSP usage.

`make -s bench-hall-reverb-diffuse` measures the isolated Hall processor on an AMD Ryzen 9 5950X Linux Release build at 48 kHz stereo / 128-frame callbacks (2.666667 ms deadline), with 2,000 warm-up and 20,000 measured callbacks per profile. The table gives callback elapsed time as a percentage of that deadline; all outputs were finite and every row recorded zero deadline misses and zero processing allocations.

| Run | Diffuse | Native state | Added fixed dry latency | p50 | p95 | p99 | p99.9 | Max | Misses / process allocations |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 72% default | 193,820 B | 0 samples | 0.197% | 0.298% | 0.332% | 0.579% | 8.553% | 0 / 0 |
| 1 | 0% minimum | 193,820 B | 0 samples | 0.197% | 0.322% | 0.352% | 0.894% | 7.382% | 0 / 0 |
| 1 | 90% maximum | 193,820 B | 0 samples | 0.197% | 0.313% | 0.376% | 0.891% | 3.253% | 0 / 0 |
| 2 | 72% default | 193,820 B | 0 samples | 0.197% | 0.323% | 0.395% | 0.719% | 5.993% | 0 / 0 |
| 2 | 0% minimum | 193,820 B | 0 samples | 0.197% | 0.286% | 0.335% | 0.570% | 1.276% | 0 / 0 |
| 2 | 90% maximum | 193,820 B | 0 samples | 0.197% | 0.199% | 0.328% | 0.629% | 1.123% | 0 / 0 |
| 3 | 72% default | 193,820 B | 0 samples | 0.230% | 0.332% | 0.386% | 0.621% | 1.471% | 0 / 0 |
| 3 | 0% minimum | 193,820 B | 0 samples | 0.184% | 0.291% | 0.362% | 0.617% | 1.425% | 0 / 0 |
| 3 | 90% maximum | 193,820 B | 0 samples | 0.184% | 0.282% | 0.310% | 0.546% | 1.284% | 0 / 0 |

The three-run median default p50/p95/p99/p99.9/max is 0.197/0.323/0.386/0.621/5.993% of the callback deadline. Maximum call time varied substantially between runs, showing host scheduling sensitivity; no profile missed a callback deadline. Current native effect state is 193,820 B, a +16 B object increase over the immediately preceding Hall build. The browser reports 193,580 B active WASM Hall state; there is no additional diffuser delay line or fixed-latency buffer. These measurements do not predict full-chain CPU use, Windows/Android/Linux device timing, or Fender DSP load.

## Fender Tone Master Pro Large Hall Size — CPU and memory (2026-12-13)

Hall Size is project-authored 50–150%, default 100%, and scales the existing comb/diffuser reflection times. Comb feedback is retargeted to preserve the selected decay; parameter changes use the existing 20 ms ramp. Fixed rings are allocated during construction for 150% capacity. At 48 kHz stereo the effect owns 267,508 B native (+73,704 B from the preceding 193,804 B build) and the active browser/WASM effect reports 267,204 B (+73,624 B from 193,580 B). This adds no fixed dry-path latency, picker row, or `process()` allocation. No Fender DSP or settings are inferred.

`make -s bench-hall-reverb-size` measures the isolated native processor on an AMD Ryzen 9 5950X Release build with 48 kHz stereo, 128-frame callbacks (2.666667 ms deadline), 2,000 warm-up and 20,000 measured callbacks per profile. One run began under heavy host load (1/5/15-minute load averages 25.52/24.65/20.41); use it as an observed stress sample, not a stable size-delta comparison. All five profiles produced finite output, zero counted process allocations, and zero deadline misses.

| Profile | State | p50 | p95 | p99 | p99.9 | Max | Misses / allocations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hall Size 100% / Diffuse 72% | 267,508 B | 0.402% | 0.974% | 1.905% | 2.432% | 8.434% | 0 / 0 |
| Hall Size 50% / Diffuse 72% | 267,508 B | 0.442% | 0.939% | 1.821% | 2.322% | 7.955% | 0 / 0 |
| Hall Size 150% / Diffuse 72% | 267,508 B | 0.443% | 0.747% | 0.850% | 1.335% | 3.957% | 0 / 0 |
| Hall Size 100% / Diffuse 0% | 267,508 B | 0.401% | 0.718% | 0.894% | 1.330% | 4.034% | 0 / 0 |
| Hall Size 100% / Diffuse 90% | 267,508 B | 0.405% | 0.743% | 1.017% | 1.536% | 4.829% | 0 / 0 |

The benchmark covers the complete Hall processor, not an incremental processor stage: the feature changes an existing Hall block. Current callback use stays below 1% p95 and below 2.5% p99.9 in this run. The irregular max-call values and active unrelated workloads show host scheduling sensitivity; the 50/100/150% p95 ordering does not establish a reliable incremental DSP cost. These CPU shares are not Fender measurements or target-device guarantees.

## Fender Tone Master Pro Large Hall High/Low EQ — CPU and memory (2026-12-14)

The EQ controls are project-authored one-pole complementary shelves applied to
wet reflections after the diffuser. At 48 kHz, Low and High use project
coefficient frequencies of 250 Hz and 5 kHz; the High coefficient is clamped
to 0.4×sample rate. Both range ±12 dB, default to
neutral, and reuse the existing 20 ms parameter ramp. The dry path and exact
neutral output are unchanged. At 48 kHz stereo, complete effect state is
267,564 B native / 267,260 B active WASM, +56 B on each path; no extra delay
buffer, fixed latency, or processing allocation is introduced.

`make -s bench-hall-reverb-eq` measures the complete Hall processor on an AMD
Ryzen 9 5950X Linux Release build at 48 kHz stereo / 128-frame callbacks
(2.666667 ms deadline), with 2,000 warm-up and 20,000 measured callbacks per
profile. Each of three runs covered neutral, both independent EQ endpoints,
and both shelves at +12 dB. Values below are medians across the three runs, as
percentages of one callback deadline. All ten profiles in every run produced
finite output, zero counted process allocations, and zero missed deadlines.

| Profile | p50 | p95 | p99 | p99.9 | Median of run maxima | Misses / allocations per run |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Neutral, 0 / 0 dB | 0.414% | 0.419% | 0.689% | 0.882% | 1.467% | 0 / 0 |
| Low EQ −12 dB | 0.485% | 0.491% | 0.713% | 0.797% | 1.418% | 0 / 0 |
| Low EQ +12 dB | 0.485% | 0.603% | 0.768% | 1.028% | 1.847% | 0 / 0 |
| High EQ −12 dB | 0.485% | 0.601% | 0.797% | 1.019% | 2.756% | 0 / 0 |
| High EQ +12 dB | 0.485% | 0.609% | 0.763% | 0.985% | 1.777% | 0 / 0 |
| Low/High EQ both +12 dB | 0.485% | 0.667% | 0.814% | 1.073% | 2.265% | 0 / 0 |

Per-run p95 ranged 0.416–0.524% for neutral and 0.491–0.722% among the EQ
endpoint/combined profiles. These overlapping ranges and occasional long
single-call scheduler outliers mean the profile differences do not establish
a stable marginal DSP cost. The largest observed single call across all ten
profiles used 17.652% of the budget and still did not miss its deadline. These
are desktop processor calls, not full-chain, Windows/Android/Linux device, or
Fender DSP estimates.


## Fender Tone Master Pro Large Hall Dispersion — CPU and memory (2026-12-15)

The exact-model Model Guide v1.1.100 / Rev. A lists a Large Hall Dispersion
Switch and says it adjusts low-frequency delay in the reverb trail; the guide
publishes no amount/range/default, filter split, placement, DSP, or latency.
The current Guide H applicability and installed device firmware are unknown.
TabletFX maps this control role to a project-authored switch on the existing
Hall Reverb ID 29. It defaults Off and uses a 250 Hz one-pole wet split, fixed
4 ms delay on the low component, immediate high remainder, and a 20 ms ramp.
Only the wet low component is delayed; the dry path adds zero frames. Native
state is 269,196 B (+1,632 B) and active WASM state is 268,860 B (+1,600 B) at
48 kHz stereo. The buffer is preallocated at construction in both switch
states; processing allocates nothing, and the settled Off path bypasses the
additional per-sample processing.

`make -s bench-hall-reverb-dispersion` was measured in five serial Release
runs on an AMD Ryzen 9 5950X Linux host, using 2,000 warm-up and 20,000 measured
48 kHz stereo callbacks per profile, 128 frames each (2.666667 ms deadline).
Percentages below are the whole Hall processor's measured call time relative
to one callback deadline, not a vendor DSP meter.

| Profile | State | Median p50 | Median p95 | Median p99 | Median p99.9 | Median run max | Misses / allocations per run |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hall default, Dispersion Off | 269,196 B | 0.413% | 0.419% | 0.708% | 0.907% | 4.879% | 0 / 0 |
| Hall default, Dispersion On | 269,196 B | 0.499% | 0.504% | 0.794% | 1.008% | 2.130% | 0 / 0 |

Across the five runs, p95 ranged 0.417–1.096% Off and 0.502–1.112% On. The
median p95 delta is 2.26 microseconds, or 0.085 percentage points of the
2.667 ms callback budget, but the ranges overlap and the measured delta is
not stable under contention. A local Ollama process used about 16 CPU cores
during two runs; the Off profile was first in each pair, and scheduling/clock
variation materially affected the results. All ten measured profiles had
finite output, zero callback allocations, and 0/20,000 deadline misses. Do not
use these desktop figures as Windows/Android/Linux device guarantees or Fender
DSP estimates. Target-device timing and listening remain manual.

## Fender Tone Master Pro Large Hall Mod Depth — CPU and memory (2026-12-15)

The exact-model Model Guide v1.1.100 / Rev. A, printed p. 53 / PDF p. 55,
lists Large Hall MOD DEPTH and describes it as adjusting modulation depth in
the reverb trail. It publishes no rate, numeric range/default, waveform,
topology, DSP, or latency. Current Guide H applicability and installed device
firmware remain unknown. TabletFX maps the broad role to project-authored
0–100% late modulation on Hall Reverb ID 29, default 0%, with a fixed 0.25 Hz
LFO, up to ±3 ms excursion on six late comb read positions, and a 20 ms
parameter ramp. Zero depth preserves output exactly; the dry path has zero
added frames. It allocates no delay buffer and performs no process-time
allocation. Complete state is 269,220 B native / 268,884 B active WASM at
48 kHz stereo, +24 B from the preceding Hall build.

`make -s bench-hall-reverb-mod-depth` was measured in five serial Linux Release
runs on an AMD Ryzen 9 5950X, using 2,000 warm-up and 20,000 measured 48 kHz
stereo callbacks per profile, 128 frames each (2.666667 ms deadline). Values
are the complete Hall processor call time as a share of one callback budget,
not a Fender DSP meter.

| Mod depth | Median p50 | Median p95 | Median p99 | Median p99.9 | p95 run range | State | Misses / allocations per run |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0% (default) | 0.444% | 0.590% | 0.758% | 1.010% | 0.489–0.738% | 269,220 B | 0 / 0 |
| 100% | 0.553% | 0.651% | 0.962% | 1.232% | 0.556–0.813% | 269,220 B | 0 / 0 |

The median p95 difference is 0.061 percentage points, about 1.63 microseconds
of the callback budget. The ranges overlap and scheduler/clock variation is
visible, so these five runs do not establish a stable incremental CPU cost.
All ten profiles produced finite output with 0/20,000 deadline misses and zero
callback allocations. Browser/WASM reported 268,884 B active Hall state and
changed the local Guitar-TECHS DI Play capture between 0% and 100% without
changing state size. These desktop processor-call results do not predict
Windows endpoint scheduling, Android/Linux/Windows target devices, or Fender
DSP usage. Human listening and physical playback remain manual.

## XRecer XR1 Wow Flutter Windows WASAPI route — CPU and memory (2026-12-11)

This change exposes the existing project-authored Wow Flutter ID 150 in the Windows live host; it does not change its algorithm, picker entry, defaults, or browser/WASM path. The exact-model XR1 User Manual V1.1.0 lists Wow Flutter under Modulation but publishes no model-specific controls, bounds, defaults, topology, DSP use, or latency. Host flags reuse the existing project ranges and defaults and must be selected with `--effect xr1-wow-flutter`; they do not establish XR1 settings or sound parity. The wet tap remains centered at 2 ms with up to ±1.5 ms variation, while the dry path has zero fixed added frames.

`make -s test-windows-host` verifies parser defaults/bounds, wrong-effect rejection, pre-startup configuration, shared-DSP callback output, local prerecorded guitar DI, and zero callback allocations. The test processes 48,000 stereo frames from the existing Guitar-TECHS DI fixture and reports output-vs-dry RMS 0.00986201 with shared-DSP error RMS 0.00000000. `make -s windows-cross-build` builds the MinGW Windows host and test executable; physical Windows endpoint playback remains manual.

The route smoke runs on an AMD Ryzen 9 5950X Linux Release build at 48 kHz stereo / 128 frames, with a 2.6667 ms callback deadline, 512 warm-up and 20,000 measured callbacks on a low-level synthetic input. It measures the complete prepared host callback, including the selected effect stage and shared output EQ/limiter wrapper, not just the algorithm. The peak-limiter-only baseline is paired and alternated with the active route to estimate the incremental callback cost.

| Profile | Native effect memory | WASAPI processor object | p50 | p95 | p99 | p99.9 | max | Misses / callback allocations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Peak-limiter baseline | 0 B | 5,840 B | — | 0.0244% | — | — | — | 0 / 0 |
| Wow Flutter project settings (0.8 Hz / 0.7 ms, 8 Hz / 0.3 ms, Mix 65%, smoothing 10 ms) | 1,736 B | 5,840 B | 0.0660% | 0.0829% | 0.1144% | 0.3060% | 1.1089% | 0 / 0 |
| Paired p95 increment over baseline | — | — | — | 0.0585% | — | — | — | — |

The 1,736 B native effect state includes its preallocated ring; active browser/WASM effect memory remains 1,704 B. This route adds no separate audio buffer, ring, fixed latency, or callback allocation. The measured p95 increment is the 95th percentile of paired active-minus-baseline call times; the run had zero deadline misses and zero callback allocations. This is not a vendor DSP meter or device guarantee. These desktop processor-call measurements do not include WASAPI endpoint scheduling, other live chain stages, Android runtime overhead, or XR1 DSP use.

## Helix Stadium Tesselator — Windows WASAPI route (2026-12-12)

This exposes the existing project-authored Tesselator Delay at picker ID 140
through `--effect tesselator-delay`; it adds no effect, picker row, or algorithm.
The host leaves the effect internally bypassed at startup while its outer
processing stage pre-rolls the bounded stereo capture history. Holding Space
triggers playback and releasing it returns to current live input. The host
checks Space at a 5 ms control-loop cadence. Existing project parameters remain
configurable before audio startup; their defaults and bounds are project
choices. The existing effect's dry path adds no fixed frames. The route does
not establish Stadium's trigger, controls, DSP, or sound parity.

`make -s test-windows-host` checks default settings and CLI bounds, rejection
for the wrong selected effect, configuration before runtime only, transparent
live dry output while capturing, captured-sequence output against the shared
DSP, and zero callback allocations. It also routes 48,000 frames from the
existing local prerecorded Guitar-TECHS stereo DI fixture through the bypassed
capture and then plays the capture against silence: captured-playback RMS is
0.03518244 and shared-DSP error RMS is 0.00000000. The focused
`make -s web-test-tesselator-delay` separately passes browser/WASM playback
using the same local guitar fixture; captured-sequence difference RMS is
0.0470517 and peak difference is 0.133566, with 768,160 B active WASM effect
memory. This verifies signal routing, not listening quality. The MinGW build
target `make -s windows-cross-build` builds the Windows host; physical Windows
endpoint playback remains manual.

The Linux Release profile ran on an AMD Ryzen 9 5950X at 48 kHz stereo with
128-frame callbacks and a 2.6667 ms deadline. It used 512 warm-up callbacks,
20,000 measured active callbacks, and an alternating peak-limiter-only
baseline. The WASAPI processor object is 5,904 B and the existing native
Tesselator state, including its preallocated history, is 768,200 B; the
active-WASM effect reports 768,160 B. p50/p95/p99/p99.9/max are percentages of
one callback budget, not percentages of total device DSP capacity.

| Profile | Native effect state | Processor object | p50 | p95 | p99 | p99.9 | max | Misses / allocations |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Peak-limiter baseline | 0 B | 5,904 B | — | 0.0244% | — | — | — | 0 / 0 |
| Tesselator active, project defaults | 768,200 B | 5,904 B | 0.1950% | 0.2021% | 0.2985% | 0.5820% | 2.5606% | 0 / 0 |
| Paired active-minus-baseline p95 | — | — | — | 0.1777% | — | — | — | — |

The route is below the callback deadline in this run, with no misses or
callback allocations. These are isolated desktop processor-call measurements;
they exclude WASAPI endpoint scheduling, other live chain stages, Android or
Windows device timing, and Line 6 DSP use. Human listening and physical
Windows playback remain open.

## Fractal FM9-family Multi-Delay four two-second Diffusor stages (2026-12-12)

The November 2026 Blocks Guide, printed pp. 67–68, describes four Diffusors in
series and Config Time 1–4 from 1 to 2,000 ms. The project supports that stage
time span in its existing Delay ID 72, while retaining its own mono-derived
four-stage all-pass recurrence. This is not evidence of Fractal's internal
topology or DSP. FM9 Downloads lists v12.0 for Original/Turbo but does not name
Mark II Turbo separately; exact applicability and installed firmware are
unknown.

The old 512 KiB delay-ring ceiling is replaced with four mono-derived rings
that each cover two seconds at the project maximum 384 kHz. Ring memory is
1,536,016 B at 48 kHz and capped at 12,288,016 B at 384 kHz. Complete native
Multi-Delay state reports 1,553,200 B at 48 kHz, including 15,376 B of separate
Comb history and the object itself; the active browser effect reports
1,553,116 B. All ring allocation occurs at construction. Processing makes no
allocations and adds no fixed dry-path latency. The normal dry path remains
immediate; the wet path has its intended delay.

`make -s bench-fractal-multitap-global-mix` measures the processor on an AMD
Ryzen 9 5950X Linux Release build with 48 kHz stereo, 128-frame callbacks
(2.6667 ms deadline), 3,000 warm-up and 20,000 measured callbacks. Percentages
are the time for this isolated processor call divided by one callback budget;
they are not total device CPU, full-chain cost, or Fractal DSP load.

| Diffusor profile | p50 | p95 | p99 | p99.9 | max | Misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 45/90/135/180 ms stages; filters and swell off | 0.1118% | 0.1673% | 0.2677% | 0.5322% | 6.8687% | 0 / 20,000 |
| Four 2,000 ms stages; filters and swell off | 0.1122% | 0.2970% | 0.3383% | 0.5929% | 1.3399% | 0 / 20,000 |

The long-stage p95 is 0.1297 percentage points above the shorter profile in
this run. A second long-stage run measured p95 0.3180%, with zero deadline
misses; maximum-call values varied with host scheduling. The focused native
test checks the eight-second serial return with no allocations. The focused
HeadlessChrome Play test consumes 48,000 frames of the existing local
Guitar-TECHS DI, reports peak 0.1113387 / RMS 0.0112771, and verifies active
effect memory and the 2,000 ms browser control limit. The Windows host parser
and callback test and MinGW cross-build pass; physical Windows playback and
target-device CPU remain untested.

## Fractal FM9-family Chorus / Through-Zero Flanger shared LFO1 routing (2026-12-12)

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

## Phrase Looper Prime-inspired Quantize Changes — 2026-12-12

The project-authored **Speed Tempo Sync** and **Quantize Changes** controls
default Off and schedule only the existing full/half-speed toggle. With both
enabled, a request during playback or overdubbing waits for the next local 4/4
measure boundary, using the current BPM on a sample-frame phase that begins at
the looper's first processed frame. Stopped changes are immediate; disabling
either option or stopping applies the queued value. This is separate from the
record-start/stop quantization grid. The project has no shared song-position or
MIDI-clock input and does not implement the Prime's 2× Speed mode.

On an AMD Ryzen 9 5950X Linux Release build, `make -s bench-phrase-looper`
measured a 48 kHz stereo, 128-frame callback (2.666667 ms budget). In the
single pending-state diagnostic, baseline and queued-playback p95 were both
0.000830 ms (0.031125% of the callback budget); the measured boundary callback
was 0.000890 ms (0.033375%). The run used 256 callbacks in each comparison
profile, so it is a short host diagnostic rather than a stable device-load
estimate. The effect state is 3,072,280 B, +16 B versus the preceding state;
the browser reports 3,072,216 B, also +16 B. It adds no sample buffer, callback
allocation, or fixed audio latency. The broader 30,000-callback playback
profile reports p95 0.001300 ms (0.048750% of budget), with zero deadline
misses; these isolated desktop processor calls do not predict Android or
Windows-device performance or any HeadRush DSP use.

## Phrase Looper Prime-inspired 2× Speed — 2026-12-14

The exact-model Prime User Guide v4.1.0 §4.14 (printed p. 47 / PDF p. 46)
documents separate 1/2 Speed and 2X Speed looper controls. HeadRush's current
Downloads page lists the Prime v5.2 guide and firmware (checked 2026-12-14), but the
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

## Fender Tone Master Pro Spring Reverb Wet Tone — 2026-12-12

The exact-model Tone Master Pro Model Guide v1.1.100 / Rev. A, printed pp.
51–52, describes Tone as the treble heard in the reverb for the regular ’63
and ’65 Spring Reverb models. The ’63 model's Dwell is signal level entering
the circuit and affects decay length. Fender publishes no numeric ranges or
defaults. The convolution-only one-per-preset restriction does not establish a
limit for the regular spring models. Firmware history checked 2026-12-12 lists
v1.8.87 (2026-11-23), with no spring Tone change in its release notes. The
current Model Guide H spring table, installed unit firmware, and exact current
control continuity remain unknown.

TabletFX adds project-authored Wet Tone to existing Reverb ID 31, from −12 to
+12 dB with a neutral 0 dB default. It applies a one-pole 6.5 kHz high shelf to
the wet return only, with 20 ms parameter smoothing. These range, pivot, law,
and default values are project choices, not Fender settings or sound parity.
The active filter reuses existing reverb storage, adds no fixed latency, and
allocates nothing during processing. At neutral 0 dB the added filter work is
skipped. At 48 kHz stereo, native Spring Reverb state is 51,828 B (+32 B from
the prior build); active browser/WASM effect state is 51,652 B (+28 B). The
Windows host reports the same effect-owned native state through its memory
accessor; wrapper size is separate.

`make -s bench-spring-reverb-wet-tone` measured an AMD Ryzen 9 5950X Linux
Release build at 48 kHz stereo and 128-frame callbacks (2.6667 ms budget), with
3,000 warm-up and 20,000 measured calls per setting. The rows show isolated
processor-call wall time as a share of one callback deadline, not total device
CPU or Fender DSP:

| Wet Tone | p50 | p95 | p99 | p99.9 | max | Misses / allocations |
|---|---:|---:|---:|---:|---:|---:|
| 0 dB default | 0.744% | 0.936% | 1.178% | 1.469% | 9.691% | 0 / 0 |
| −12 dB | 0.750% | 0.763% | 0.912% | 1.166% | 5.596% | 0 / 0 |
| +12 dB | 0.942% | 1.078% | 1.476% | 1.789% | 2.633% | 0 / 0 |

The per-setting p95 variation does not establish a stable incremental CPU cost;
all three profiles stayed below the 2.6667 ms deadline in this run. The
HeadlessChrome Play smoke uses the existing local prerecorded Guitar-TECHS DI,
checks Reverb picker ID 31/display 32 and the 0 dB serialized default, and
measures peak 0.0156650 and RMS 0.00412287 between −12 and +12 dB captures
after resetting the reverb state for each capture. Focused native tests,
the Windows WASAPI parser/callback tests, and the 101-target MinGW build pass.
Physical Windows playback, human listening, Android/runtime timing, and
sustained target-device load remain manual. No Fender DSP, settings, or sound
parity is claimed.

## Fractal FM9-family 16-second Standard Delay capacity — project-authored (2026-12-12)

The November 2026 Fractal Audio Blocks Guide's general FM9-family product
comparison lists Delay up to 16 seconds. The guide does not establish that
every Delay algorithm or the FM9 Mark II Turbo has this range; current FM9
downloads list v12.0 for Original/Turbo without naming Mark II Turbo separately.
Exact model and installed firmware remain unknown. TabletFX therefore applies
the duration only as a project-authored maximum to existing Standard Delay ID
21. Its 350 ms default, Delay category, picker row, and active model count stay
unchanged; this is not Fractal settings, algorithm, DSP, or sound parity.

At 48 kHz stereo, the preallocated float ring grows from 768,008 B at 2 seconds
to 6,144,008 B at 16 seconds (+5,376,000 B). Total native Delay state is
6,144,832 B; active browser/WASM effect memory is 6,144,648 B. No extra audio
buffer or fixed algorithmic latency is added, and processing makes zero heap
allocations. Native regression verifies the 16,000 ms echo at its exact frame
and the immediate dry path. The offline CLI test renders a wet impulse at the
exact 16-second frame at 8 kHz.

`make -s bench-standard-delay-range` ran on an AMD Ryzen 9 5950X Linux Release
build at 48 kHz stereo with 128-frame blocks (2.666667 ms callback budget),
3,000 warm-up and 20,000 measured calls per profile. Percentages are measured
processor-call elapsed time divided by one callback budget; they are isolated
DSP timing, not total device CPU, full-chain load, or pedal DSP. This was one
run, and maximum values include host scheduling variation:

| Profile | p50 | p95 | p99 | p99.9 | max | Deadline misses / allocations |
|---|---:|---:|---:|---:|---:|---:|
| 2 s capacity, 350 ms | 0.278% | 0.294% | 0.647% | 1.726% | 10.336% | 0 / 0 |
| 16 s capacity, 350 ms default | 0.278% | 0.315% | 0.460% | 1.281% | 14.417% | 0 / 0 |
| 16 s capacity, 16,000 ms | 0.273% | 0.294% | 0.332% | 0.775% | 2.646% | 0 / 0 |

The `make -s web-test-standard-delay-range` Play/capture run uses the existing
local prerecorded Guitar-TECHS stereo DI in HeadlessChrome 151 at 48 kHz. The
active chain reports 94,893,116 B and the allocated WASM memory is
100,663,296 B (96 MiB), within the existing 128 MiB maximum. At 16,000 ms the
active-vs-bypass captured RMS difference is 0.0253057. Focused native, Windows
processor/parser, and offline CLI tests pass; `make -s windows-cross-build`
builds all 115 MinGW targets including the WASAPI host. Physical Windows
playback, human listening, exact Fractal comparison, and sustained
Android/Linux/Windows target-device timing remain manual.

## Windows live Convolution Reverb cap — 2026-12-13

The existing 10-second stereo Convolution Reverb configuration owns
15,888,856 B. In an unrestricted Linux processor-wrapper trial on the Ryzen 9
5950X (48 kHz, stereo, 128 frames, 2.666667 ms deadline, 3,000 warm-up and
20,000 measured calls), the p50/p95/p99/p99.9/max callback shares were
3.4340/5.2198/54.9840/66.1166/199.3479%; 2 callbacks missed the deadline.
The Windows live route therefore caps source IR duration at 2 seconds and the
endpoint rate at 48 kHz. A dense 2-second stereo IR at 48 kHz owns 3,565,080 B
of effect state, adds zero fixed algorithmic latency, and allocates nothing in
the callback.

Four repeated 48 kHz stereo/128-frame runs, with 3,000 warm-up and 20,000
measured calls each, produced:

| Run | p50 | p95 | p99 | p99.9 | max | Deadline misses | Callback allocations |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2.4297% | 3.3439% | 55.6609% | 67.3841% | 83.5459% | 0/20,000 | 0 |
| 2 | 2.4327% | 3.0905% | 55.0530% | 61.1000% | 69.6368% | 0/20,000 | 0 |
| 3 | 2.4215% | 3.1163% | 55.0826% | 58.4330% | 72.0091% | 0/20,000 | 0 |
| 4 | 2.4132% | 2.9408% | 55.2338% | 57.8120% | 66.5268% | 0/20,000 | 0 |

These are processor-call measurements on Linux, not Windows endpoint scheduling
or a target-device guarantee. The focused Windows host parser/processor tests
also compare output against a local 48,000-frame Guitar-TECHS guitar-DI fixture
(RMS difference 0.01360366) and verify an immediate impulse response; that
signal-difference check does not establish audibility. MinGW cross-build
compiles the Windows host. Physical endpoint playback, listening, and device
timing remain manual.

## XR1-inspired Phrase Looper local WAV slots — 2026-12-13

The project-authored eight-slot store does not change `PhraseLooper::process()`
or its two fixed sample buffers. At the maximum 192,000-frame stereo capacity,
the loop is a 1,536,044-byte IEEE float32 WAV (four seconds at 48 kHz); the
existing fixed DSP state remains 3,072,280 B, with zero added processing
allocations or fixed audio latency. Eight full-size files require about
12.3 MB of persistent storage. Only one slot is loaded at once. This is a
project cap, not XR1's documented four-minute limit, and the file is not known
to be XR1-compatible.

`make -s test-phrase-looper` passed both the slot-store and Phrase Looper native
tests. The maximum stereo round-trip reported 5.809 ms host save and 1.514 ms
host load in this run. Those commands allocate and do file I/O on the host
control path, outside `process()`; these times are not DSP utilization.
`make -s test-windows-phrase-looper` passed the portable WASAPI processor test
with 5,000 callbacks, zero deadline misses, and zero callback allocations. The
existing Phrase Looper playback profile measured p95 at 0.061875% active and
0.052125% Off of the 2.666667 ms budget (0.009750 percentage-point difference);
this comparison is not the cost of file save/load and does not include a
physical WASAPI endpoint.

`make -s web-test-phrase-looper` passed in HeadlessChrome 151 using the local
prerecorded Guitar-TECHS DI. It saved, loaded, and played a 192,000-frame stereo
slot; browser effect memory remained 3,072,216 B. The maximum file was
1,536,044 B. Worklet copy timing reported 1 ms save and 2 ms load, but its
timer fell back to 1 ms resolution. These values cannot establish that the
copy always fits a 2.667 ms callback interval. Browser files live in IndexedDB;
the AudioWorklet message handler copies sample data on the worklet thread but
outside `process()`. Its full-size scheduling/glitch impact and temporary
cross-thread memory peak remain unmeasured. Physical Windows playback, target

## XR1-inspired Phrase Looper saved-file layers — 2026-12-13

The project-authored Phrase Looper can now stage up to four distinct WAV slots
and play them together with one optional recorded/base loop. Layers restart at
frame zero on Play, wrap independently, and are added with `1/sqrt(N)` gain
normalization. Staging and removal require the looper transport to be stopped.
The existing base-loop memory and file limits are unchanged. A maximum stereo
layer holds 192,000 frames at two channels (1,536,000 sample bytes); four full
layers add 6,144,000 sample bytes plus 256 B of fixed layer metadata in the
64-bit native build (the 32-bit WASM layer array is 144 B for the measured two
maximum-size layers). XR1's
actual Loop File format, routing semantics, and stereo-duration behavior remain
unknown; this does not claim XR1 file compatibility or DSP parity.

`make -s test-phrase-looper` passes layer bounds, rate/channel validation,
incremental writes, host-vector adoption, invalid-sample sanitization,
additive base-loop mixing, independent wrap, the four-layer cap, fifth-layer
rejection, removal, and no callback allocations. On an AMD Ryzen 9 5950X
Release build at 48 kHz stereo/128 frames (2.666667 ms callback budget), the
native max-size four-layer test reports 3,072,288 B base / 9,216,544 B active /
6,144,256 B added; p95 use is 0.001125% base and 0.082125% with four layers.
This synthetic loop test and a separate portable Windows processor test are
desktop measurements, not target-device guarantees.

`make -s test-windows-phrase-looper` passes 5,000 portable WASAPI-processor
callbacks with four 192,000-frame layers, zero deadline misses, and zero
callback allocations. In its Release run the same base/active/added memory was
reported; p95 callback-budget use was 0.0199% base and 0.1016% layered (an
increase of 0.0817 percentage points), with 0.9687% layered maximum. The
updated Windows host also passes `make -s windows-cross-build`; actual Windows
WASAPI playback remains a manual check.

`make -s web-test-phrase-looper` passes in HeadlessChrome 151 with the existing
prerecorded Guitar-TECHS DI: maximum-size layers stage, play alone or together,
produce nonzero output with the measured two-layer RMS near the expected
sqrt(2) ratio, allow four layers, reject a fifth, and release sample buffers on
removal. A maximum stereo WAV is 1,536,044 B. Browser transfer ownership moves
that WAV buffer to the AudioWorklet without a second decoded sample array; the
WASM destination then coexists with the transferred WAV during staging. The
worklet copies at most 1,024 samples (4 KiB) per callback, taking 375 callbacks
and 992.7 ms / 997.3 ms end-to-end for the first / second maximum-size layer.
The worklet timer falls back to 1 ms resolution: measured maximum chunk copies
were 1 ms (37.5% of the nominal 2.667 ms callback period), and layer allocation
was reported as 0 ms / 2 ms. Those coarse readings do not prove an underrun
cannot occur. The existing base Load Slot route still uses its earlier
whole-file copy path; bounded base-slot transfer remains an implementation
follow-up. Physical Windows playback, target-device timing, and human listening
remain manual.

## XR1-inspired Phrase Looper bounded browser base-slot import — 2026-12-13

This is a project-authored storage/control-path change, not a new DSP effect. It adds
no algorithmic latency or DSP load. The browser validates the IEEE float WAV in a
view over the transferred file, then the AudioWorklet copies at most 1,024 samples
(4 KiB) per process callback into a temporary WASM scratch buffer. Once complete, it
uses the existing stopped-loop load operation to commit the samples. Play and other
loop edits are rejected while the import is pending. The Windows host and native
slot-loading paths were not changed; their existing file preparation remains before
playback.

`make -s web-test-phrase-looper` passes with the prerecorded Guitar-TECHS DI in
HeadlessChrome 151. For the maximum 192,000-frame stereo file at 48 kHz with
128-frame callbacks, import completed 375 chunks in 997.855 ms. Peak live payload
was 3,072,044 B: the transferred 1,536,044 B WAV plus 1,536,000 B WASM scratch.
The fixed browser Phrase Looper memory remained 3,072,216 B. The test confirmed Play
was rejected while import was pending, then verified post-load guitar playback.

The latest run reported 6 ms total chunk-copy/commit time, 1 ms maximum chunk copy,
1 ms final commit, and 37.5% of the 2.667 ms callback budget for both the maximum
chunk and the whole callback. All browser timing uses a 1 ms fallback timer, so these
figures are coarse and do not establish deadline margin or glitch-free physical
playback. `transientBufferBytes` counts the WAV and explicit scratch payload only;
WebAssembly linear-memory high-water growth/retention after `_free` was not measured.
Physical listening and Android/Linux/Windows target-device timing remain manual.

## XR1-inspired Phrase Looper playback Double and Cut at Playhead — 2026-12-13

The official [XR1 User Manual V1.1.0 Looper page](https://wiki.xrecer.com/docs/looper/index.html) (revision dated
November 2026) documents Doubler during playback and says it extends the
playback time. After doubling, Cut deletes audio after a selected point. It does
not define the Cut gesture, point-selection method, resulting transport state,
applicability to Simple Looper, or installed firmware. The project's separate
**Cut at Playhead** operation keeps the prefix up to the current playback cursor
and stops; this is a project-authored interaction, not an XR1 parity claim.

Project Double during forward, full-speed cyclic playback copies the original
loop into the already allocated history buffer in bounded chunks of at most
1,024 interleaved samples per `process()` call. Playback continues during the
copy. Completion swaps the buffers, extends the logical loop length, and keeps
the original undoable. The project rejects unsupported reverse, half-speed,
one-shot, split-clip, busy, empty, and over-capacity states. Cut-at-Playhead
retains samples in place; both actions add no sample storage or fixed
algorithmic latency. The new operation/status fields add 24 B to the native
maximum-capacity stereo object (3,072,312 B total) and 16 B to active browser/WASM
state (3,072,232 B). The copy adds no runtime allocation or memory growth.

`make -s test-phrase-looper` passes boundary, playback-continuity, output-sample,
undo/redo, zero-allocation, and fixed-memory checks. On an AMD Ryzen 9 5950X
Release build at 48 kHz stereo / 128 frames (2.666667 ms callback budget), the
maximum 96,000-frame loop creates a 192,000-frame result by copying 384,000
samples over 375 callbacks. The latest isolated run measured baseline/Double
p50/p95/p99/p99.9/max at 0.001125/0.074625/0.089250/0.114000/0.114000% and
0.085125/0.100500/0.113250/0.753038/0.753038% of the callback budget; p95
increment was 0.025875 percentage points, with zero misses and allocations.
These are single-host process timings, not target-device guarantees.

`make -s web-test-phrase-looper` passes in HeadlessChrome 151 using the local
prerecorded Guitar-TECHS DI. It records 65,536 frames, doubles to 131,072 while
reporting pending work and audible output (RMS 0.03012); the browser command
completed in 678.395 ms. Cut at Playhead retained 4,096 frames with audible
output (RMS 0.06510), and undo/redo passed. The reported active WASM looper
memory was 3,072,232 B. Browser elapsed time is command-test wall time and does
not measure callback cost or physical audio latency.

`make -s test-windows-phrase-looper` passes portable WASAPI command routing,
playback preservation, exact duplicated samples, Cut prefix, and zero callback
allocations. `make -s windows-cross-build` passes, including the Windows live
host. The focused WASAPI processor test does not separately time the new copy
command; the native core benchmark above measures the shared bounded copy path.
Physical Windows endpoint playback, listening, installed XR1 firmware, and
sustained Android/Linux/Windows target-device timing remain manual. The latest
full `make -s test` run passed 179/180 CTests; an existing unrelated Poly Sustain
deadline benchmark recorded one miss under shared-host load. A subsequent
isolated `make -s test-windows-host` passed all 7/7 tests, including that
benchmark. No source change was made to that unrelated timing test.

## XR1-inspired Phrase Looper Doubler Level — 2026-12-13

The official [XR1 User Manual V1.1.0 Looper page](https://wiki.xrecer.com/docs/looper/index.html) lists Doubler
Level at −50 to 0 dB and says a −5 dB value lowers earlier layers by 5 dB on
each new layer. The manual revision is dated November 2026; it is not evidence
of installed firmware. It does not specify the control default, per-sample
formula, live-monitor effect, or availability on Simple Looper.

TabletFX adds this as a project-authored control to its existing Phrase Looper
ID 60, with a 0 dB neutral default. Each overdub scales the currently stored
mix by `10^(dB/20)` before adding the new input at the configured Overdub Input
level. The live monitor path is unchanged. No picker row or active effect count
is added, and no XR1 UI, firmware, DSP, setting, or sound parity is claimed.

`make -s test-phrase-looper` passes the native looper/slot tests for the neutral
default, dB conversion/clamping, repeated overdubs, unchanged live monitor,
undo restoration, fixed storage, finite output, and zero processing
allocations. The focused browser/WASM Play test passes in HeadlessChrome 151
with the prerecorded Guitar-TECHS DI. At −50 dB it reports 0.061571 RMS before
and 0.062902 after a complete overdub (ratio 1.021624); the tolerated ratio
checks that the fresh pass remains audible while prior audio is strongly
attenuated. Current browser looper state is 3,072,240 B.

`make -s test-windows-phrase-looper` passes the portable WASAPI route, dB
configuration bounds, −6.0206 dB stored-sample comparison, and zero callback
allocations. `make -s windows-cross-build` passes the MinGW build, including the
Windows host. Physical Windows endpoint playback remains untested.

The `make -s bench-phrase-looper` paired run used an AMD Ryzen 9 5950X Linux
Release build, 48 kHz stereo, 128-frame callbacks, a 2.666667 ms deadline, 256
warm-up and 30,000 measured callbacks per profile. At neutral 0 dB, p50/p95/
p99/p99.9/max callback-budget use was
0.073125/0.080625/0.094500/0.391500/1.492538%; at −5 dB it was
0.072750/0.079875/0.094125/0.385912/1.528163%. The p95 difference was −0.000750
percentage points, within measurement noise; both profiles use the new code
path, so this comparison does not isolate the change against a pre-feature
binary. Both had zero deadline misses. Maximum-capacity native/browser state is
3,072,320/3,072,240 B, +8 B per object versus before this control; the two
sample buffers remain 3,072,000 B. The control adds no sample buffer, fixed
latency, or callback allocation. These are desktop-host process measurements,
not target-device CPU guarantees.

Human listening, physical XR1 comparison, installed firmware and Simple Looper
applicability, physical Windows endpoint playback, and sustained Android/Linux/
Windows device timing remain manual checks.

## XR1-inspired Phrase Looper Double during overdubbing — 2026-12-13

The official [XR1 User Manual V1.1.0 Looper page](https://wiki.xrecer.com/docs/looper/index.html) says that when
an overdub runs longer than the original loop, Doubler repeats the original
loop automatically to match. Its example records a four-bar melody over a
one-bar loop. The manual also says Cut can remove audio after a selected point,
but it does not publish exact extension/stop mechanics, Simple Looper
applicability, DSP, or installed-firmware applicability. The manual revision is
not proof of installed firmware.

TabletFX implements a project-authored Double-during-overdub action on existing
Phrase Looper ID 60. The action arms extension at the next loop boundary; the
stored pre-overdub loop is repeated while fresh input is captured into appended
regions. The logical loop length grows after each complete pass. Stopping
mid-extension retains only captured frames; reaching the fixed 192,000-frame
capacity stops at the boundary. This is an independent project mapping, not XR1
control, firmware, DSP, UI, or sound parity.

`make -s test-phrase-looper` passes native coverage for repeated-base audio,
extension and Single Play boundaries, undo, immediate partial stop, fully
initialized capacity tail, fixed memory, and zero process allocations. The
HeadlessChrome 151/WASM local prerecorded Guitar-TECHS DI regression captures
65,536 frames, extends to 131,072, confirms undo/redo lengths, and verifies
unchanged browser effect memory (3,072,248 B). The focused
`make -s test-phrase-looper-wasapi` target passes the Windows processor command
path, repeated base samples, and zero callback allocations. The
`make -s windows-cross-build` MinGW build passes; physical Windows endpoint
playback remains untested.

The paired `make -s bench-phrase-looper` measurement used an AMD Ryzen 9 5950X
Linux Release build, 48 kHz stereo, 128-frame callbacks, a 2.666667 ms deadline,
64 warm-up callbacks, and 1,400 measured callbacks per profile. The 24,000-frame
source loop was measured in baseline overdub and armed long-overdub extension;
the latter had 96,000 logical frames while capturing the next extension. The
baseline p50/p95/p99/p99.9/max was
0.033000/0.039000/0.039375/0.040500/0.202163% of budget; extension measured
0.037125/0.042750/0.043125/0.046875/0.231750%. The paired p95 delta was
+0.003750 percentage points. Both had zero deadline misses and fixed state of
3,072,328 B. This is a desktop processor-call measurement, not an XR1 or
target-device DSP guarantee.

The feature adds 8 B of native and WASM state (3,072,328 B / 3,072,248 B at
maximum stereo capacity) over the prior build. The two sample buffers remain
3,072,000 B. It adds no sample storage, callback allocation, or fixed
algorithmic latency. Human listening, physical XR1 behavior, installed
firmware/Simple Looper applicability, physical Windows output, and sustained
Android/Linux/Windows device timing remain manual checks.

## XR1 Phrase Looper Double during first-pass recording — 2026-12-13

The official [XR1 User Manual V1.1.0 Looper page](https://wiki.xrecer.com/docs/looper/index.html) says that Double
during the first pass finishes and saves the recording, starts playback, and
begins an overdub. It also says Quantize aligns record start and end to the
selected beat. The [official FAQ](https://www.xrecer.com/pages/faq) says a preset contains one looper
block, either Looper or Simple Looper, but does not specify whether this control
is available on Simple Looper. The manual revision is dated November 2026; the
installed hardware firmware remains unknown.

TabletFX adds a project-authored Double command to existing Phrase Looper ID 60;
it adds no effect row or active-model count. With project Quantize disabled, the
take ends at the command. When enabled, it continues to the next configured
boundary. To preserve one-step undo without a full-loop copy in a single audio
callback, the looper copies the first-pass snapshot to its fixed history buffer
in chunks of at most 16,384 interleaved float samples (65,536 B) per
`process()` callback, then starts overdubbing. A maximum-capacity recording
automatically ends before the command can be accepted, so the largest
recordable source is 191,999 frames. At stereo, the snapshot has 383,998
samples and takes 24 callbacks. At 48 kHz with 128-frame callbacks, this is up
to 64 ms of control staging. During staging the looper leaves incoming audio
unchanged; the delay is before overdubbing starts and does not add fixed audio
latency. If project Quantize is enabled, waiting for its selected stop boundary
comes before snapshot staging and is additional to this duration.

`make -s test-phrase-looper` passes native first-pass transition, undo,
near-capacity two-channel preservation, exact staging-callback count,
allocation-free processing, fixed-memory, quantized-boundary, and Stop-cancel
coverage. `make -s web-test-phrase-looper` passes HeadlessChrome 151 with local
prerecorded Guitar-TECHS DI through the categorized Loop & performance route;
it exercises first-pass Double, bounded pending-state completion, and the
subsequent overdub transport alongside the existing Play/capture regressions.
`make -s test-phrase-looper-wasapi` passes the portable Windows processor route,
including sample output and zero callback allocations. `make -s
windows-cross-build` passes the MinGW build. Physical Windows endpoint playback
remains untested.

On an AMD Ryzen 9 5950X Linux Release build, the paired callback benchmark used
48 kHz stereo, 128-frame callbacks, and a 2.666667 ms deadline. It paired
24 stopped baseline callbacks with the 24 callbacks required for the maximum
near-capacity snapshot. In the latest run, baseline p50/p95/p99/p99.9/max use
was 0.001125/0.024750/0.029625/0.029625/0.029625% of the deadline; staged use
was 0.758663/1.688325/1.719788/1.719788/1.719788%. The p95 increase was
1.663575 percentage points, with zero misses in both sets. A prior 24-callback
repeat measured staged p95/max at 2.694825/2.714325%, also with zero misses;
these small paired runs show host timing variation and are not device or
whole-chain CPU guarantees. Native tests observe zero process allocations.

At maximum stereo capacity, the current state is 3,072,336 B native and
3,072,248 B browser/WASM; compared with the previous published checkpoint this
adds 8 B native and 0 B in WASM. The two fixed loop buffers remain 3,072,000 B.
No sample storage or fixed algorithmic latency is added. The copy work is
bounded, but target-device callback headroom, physical Windows playback, human
listening, exact Simple Looper applicability, and installed firmware remain
unverified. No XR1 UI, behavior beyond the cited manual statement, DSP, setting,
firmware, or sound parity is claimed.

## XR1-inspired Phrase Looper Double while stopped — 2026-12-13

The exact-model [XR1 User Manual V1.1.0 Looper page](https://wiki.xrecer.com/docs/looper/index.html), checked
2026-12-13, says stopped Double repeats the recorded loop to double its length.
It separately documents Double while playing (extend loop/playback), first-pass
Double (finish/save, start playback, begin overdub), overlong-overdub Double
(repeat the original loop), and Cut after Double. The manual page does not say
which states apply to Simple Looper. The [official FAQ](https://www.xrecer.com/pages/faq) says each
preset can hold one Looper or Simple Looper block but provides no per-control
variant mapping. V1.1.0 is the manual revision, not installed-firmware evidence.

TabletFX implements stopped Double as a project-authored staged operation on
existing Phrase Looper ID 60. The command marks the operation pending while
leaving transport stopped and the prior frame count unchanged. Input remains
dry, and Play, undo, redo, clear, and other state edits are rejected until
copying finishes. The existing history buffer receives no more than 16,384
interleaved float samples (65,536 B) per `process()` callback. A full 96,000-frame
stereo source creates a 192,000-frame loop by copying 384,000 samples across 24
callbacks. At 48 kHz and 128 frames per callback this is 64 ms of audio callback
time; it is control staging, not added fixed audio latency. Completion swaps the
buffers and makes the original take undoable.

`make -s test-phrase-looper` passes native sample-exact stopped Double, stopped
transport and pending-state rejection, exact maximum 24-callback completion,
undo/redo, split replacement audio, unchanged fixed memory, and zero callback
allocations. `make -s test-phrase-looper-double-wasapi` passes the isolated
portable Windows processor regression: pending is observed after the first
copy callback, the 8,193-frame mono source becomes an exact duplicate in two
callbacks, output remains dry, memory stays fixed, and callback allocations
remain zero. `make -s web-test-phrase-looper` passes HeadlessChrome 151 with the
local prerecorded Guitar-TECHS DI: stopped staging was observed, completed in
48.665 ms of browser test wall time, and the resulting Play output RMS was
0.035038 at 48 kHz stereo. Browser elapsed time is not callback latency or a
physical playback measurement. `make -s windows-cross-build` compiles all 114
MinGW targets including the Windows host and test executable; it does not run on
a physical Windows endpoint.

On AMD Ryzen 9 5950X Linux Release, 48 kHz stereo/128-frame callbacks provide a
2.666667 ms deadline. The latest 101-operation run measured stopped-Double
p50/p95/p99/p99.9/max at
0.057750/0.226125/0.487913/1.147538/6.185025% of the deadline with zero misses
across 2,424 staged callbacks. Double command-call p50/p95/p99/max was
0.000020/0.000030/0.000180/0.000720 ms. The copy bound remained 16,384 samples
per callback; 24 callbacks completed each maximum stereo copy. Fixed memory
was 3,072,336 B, with 0 B growth; the two sample buffers total 3,072,000 B.
There were no new allocations or fixed algorithmic-latency frames. One earlier
stopped-Double benchmark run had one over-deadline sample (p50/p95/p99/p99.9/max
0.054375/0.076875/0.282000/0.579000/119.988638%, 1/2,424 misses); the repeat
had no misses. The same broad benchmark also had one unrelated maximum-playback
−50 dB timing outlier in that run. These are processor-call measurements from
one desktop, not total-chain CPU use or Android, Windows, Linux-device, or XR1
DSP guarantees.

Manual listening, physical XR1 comparison, Simple Looper applicability,
installed firmware, physical Windows playback, and sustained Android/Linux/
Windows target-device callback timing remain unverified. No manufacturer UI,
settings, firmware, DSP, latency, or sound parity is claimed.

## Auto Swell External Right detector route (project-authored; 2026-12-13)

The current [Stadium Effects manual](https://manuals.line6.com/en/helix-stadium/live/effect-blocks)
selector lists v1.4 Rev D / v1.3 Rev B / v1.2. It says Sidechain is a shared Dynamics control except Feedbacker and
defaults to block input, but its explanation names compressor/limiter/gate
thresholds and does not state how Autoswell uses this field. The Stadium
[model catalogue](https://line6.com/helix-stadium-models/) lists Autoswell as a
Mono/Stereo Dynamics effect first appearing in firmware 1.0. Hardware [v1.4.2
release notes](https://kb.line6.com/helix-stadium-1-4-release-notes) dated
2026-10-27 have no Sidechain-specific entry; the installed firmware is unknown.
TabletFX's new optional route is project-authored: one
synchronized stereo stream carries mono program on Left and the detector on
Right, and processed program is duplicated to stereo. Block Input remains the
default. It does not claim Stadium hardware bus wiring, a complete source map,
settings, DSP, or sound parity.

The HeadlessChrome 151 browser/WASM Play test used 48,000 frames from the local
prerecorded Guitar-TECHS stereo DI. With the program deliberately below the
project's −36 dB threshold, Block Input produced 0 RMS; External Right opened
the envelope and produced 0.0001351 RMS from 0.0004703 program RMS. Output L/R
difference was 0. The active Auto Swell occupies 1,100 B in WASM; reported
whole-chain memory was 94,893,148 B. Switching to External Right adds no
effect-owned state, WASM audio buffer, process allocation, or fixed latency
frames. The route reuses the existing 32,768 B browser detector scratch. The
focused Windows processor test passes the stereo route, mono rejection,
Block Input default, shared DSP, and zero callback-allocation checks; the
Windows host reuses its existing 512 B detector scratch. Physical Windows
playback remains untested.

The Linux Release isolated benchmark ran on an AMD Ryzen 9 5950X at 48 kHz
stereo with 128-frame callbacks and a 2.666667 ms deadline. Each profile used
3,000 warm-up and 20,000 measured callbacks. External Right timing includes
copying the Right key into fixed scratch and replacing the second program
channel with Left before processing; Block Input uses the ordinary processor
path. Percentages are processor-plus-routing time divided by one callback
budget:

| Detector mode | p50 | p95 | p99 | p99.9 | Max | Effect state | Allocations | Deadline misses |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Block Input (default) | 0.05288% | 0.05513% | 0.05625% | 0.27938% | 0.36713% | 1,104 B native | 0 | 0/20,000 |
| External Right | 0.05363% | 0.05588% | 0.05700% | 0.29550% | 0.64613% | 1,104 B native | 0 | 0/20,000 |

The measured p95 difference was +0.00075 percentage points in this paired
run. This small desktop measurement is scheduling-sensitive and is not a
stable marginal CPU estimate, a whole-chain cost, or a tablet/phone/device
guarantee. The route has no additional processor state, audio buffer,
callback allocation, or algorithmic latency; benchmark detector scratch was
512 B and the chain's reusable scratch cost did not change.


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

## PIT-14 Pitch Sequence and Pitch Arpeggiator recheck (2026-12-13)

Two `make -s bench` runs measured the existing Pitch Sequence and
Pitch Arpeggiator on an AMD Ryzen 9 5950X (x86_64, GNU C++ 13.3.0) in Release mode. Each run used 48 kHz
stereo, 128-frame callbacks (2.6667 ms budget), 2,000 warm-up blocks and 5,000
measured blocks. The benchmark's input is a deterministic generated sample
block, not the prerecorded DI; separate browser and Windows route tests use the
existing local Guitar-TECHS DI. Percentages are processor-call elapsed time as
a share of one callback deadline, not whole-chain CPU or device measurements.

| Processor profile | Run | p50 % | p95 % | p99 % | p99.9 % | Max % | Native state bytes | Algorithm latency |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Pitch Sequence, Pitch/Glitch/Freeze | 1 | 13.4460 | 20.5194 | 31.1360 | 40.8037 | 62.5581 | 544,568 | 5.333 ms |
| Pitch Sequence, Pitch/Glitch/Freeze | 2 | 14.2084 | 21.3808 | 41.4518 | 58.1165 | 61.7781 | 544,568 | 5.333 ms |
| Pitch Arpeggiator, eight active steps | 1 | 16.5188 | 23.9894 | 40.3061 | 73.3640 | 107.5762 | 1,026,992 | about 5.333 ms shifter buffer |
| Pitch Arpeggiator, eight active steps | 2 | 16.5428 | 24.0112 | 32.7669 | 56.1960 | 84.2850 | 1,026,992 | about 5.333 ms shifter buffer |

The first Arpeggiator run's maximum exceeded the callback deadline; the repeat
did not. Keep both readings: this demonstrates host-timing variability and
does not establish sustained deadline safety. The Arpeggiator's estimated
first-note response remains about 26.7 ms at 48 kHz, before host/device
buffering. Pitch Sequence reports 5.333 ms pitch-shifter algorithm buffering.
The native effect tests verify bounds, reset/partition behavior, and allocation
behavior; focused browser/WASM playback, Windows processor tests, and the
MinGW build pass. Physical Windows playback, human listening, and sustained
Android/Linux/Windows target-device timing remain manual. No Fender or Fractal
parameters, algorithms, tracking, DSP, or sound parity is claimed.

## Fractal Chromatic Pitch per-voice wet Mix — partial PIT-16 (2026-12-13)

Each active voice on project-authored Pitch ID 112 now has a 0–100% wet Mix,
default 100%, so the previous fully shifted-voice output is preserved. A
sample-linear 5 ms ramp applies when the parameter changes. The shifter's
internal dry blend uses its existing latency-aligned dry ring; the Fractal
block's direct dry path remains immediate. The new control adds no ring,
buffer, fixed algorithmic latency, or `process()` allocation. Wet shifter
latency remains 256 samples / 5.333 ms at 48 kHz; the fixed STFT analysis
window remains 2,048 samples / 42.667 ms and the processing hop is 64 samples.

The Release benchmark was built for Ryzen 9 5950X and uses 48 kHz stereo,
128-frame callbacks (2.6667 ms budget), 2,000 warm-up and 20,000 measured
callbacks per profile. Its input is deterministic generated audio; separate
browser/WASM tests use local prerecorded Guitar-TECHS DI. CPU percentages below
are `std::clock()` processor-call time divided by one callback deadline; wall
deadline misses are measured separately. Native state is 2,789,272 B (+80 B
from the prior published 2,789,192 B). The browser reports 2,771,644 B active
effect memory (+64 B from 2,771,580 B).

| Mode | Voice Mix | p50 | p95 | p99 | p99.9 | Max | Wall misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Dual Chromatic | 100% | 12.863% | 19.312% | 33.900% | 50.250% | 60.675% | 0/20,000 |
| Dual Chromatic | 50% | 12.825% | 19.350% | 33.712% | 50.475% | 63.825% | 0/20,000 |
| Quad Chromatic | 100% | 23.138% | 29.475% | 32.925% | 41.400% | 45.825% | 0/20,000 |
| Quad Chromatic | 50% | 23.175% | 29.363% | 32.888% | 41.175% | 46.088% | 0/20,000 |
| Quad Chromatic Delay | 100% | 28.088% | 43.875% | 79.500% | 119.062% | 143.363% | 67/20,000 |
| Quad Chromatic Delay | 50% | 27.938% | 43.875% | 78.975% | 116.138% | 145.988% | 49/20,000 |

The paired p95 50%-minus-100% deltas were +2.700, +1.463, and +8.138
percentage points respectively; paired p50 deltas were 0.000, 0.000, and
−0.113 points. This is a single run and the Quad Delay tail is noisy; it does
not establish a stable marginal CPU cost or a deadline guarantee. Existing
Formant Correction profiles had Dual wall misses 3/1, Quad 499/334, and Quad
Delay 29/30 for neutral/+12-semitone shift. The higher quad formant processing
cost is not caused by the new Mix control, and those modes are not shown
deadline-safe; Formant Correction remains Off by default.

The current engine is the vendored MIT-licensed
`third_party/stft-pitch-shift` implementation using `stftpitchshift::RFFT`,
`STFT<double>`, and `StftPitchShiftCore<double>`. Its vendored Git tree is
`9095a1f818252c327d74a69679e4bed3b367358c`; no upstream release/tag is recorded
in the vendored directory. `PolyPitchShifter::profile_info()` and
`FractalChromaticPitch::profile_info()` now expose that stable backend ID/tree,
the selected versioned profile ID, and its window/block/hop/reported-latency values from the
shared core. The descriptor is compile-time metadata and adds no processor
state or callback work. The project still has no general preset serializer, so
this identity and selected profile are not saved per preset. Native focused
tests and HeadlessChrome/WASM Play and chain
comparison pass. The focused `make -s test-windows-poly-pitch-shifter` test
and MinGW cross-build pass. The broader `make -s test-windows-host` target
rebuilt all 308 targets, then 2/7 host checks failed in unrelated Tesselator
deadline and Optical Compressor sidechain timing tests; the other five passed.
The first browser attempt timed out during Chrome DevTools startup while a
separate Chrome job was consuming CPU; its retry passed. Human listening and
sustained Android/Linux/Windows device measurements remain separate.

### Selectable STFT quality/latency profiles — PIT-16 follow-up (2026-12-13)

The same vendored backend now offers three explicitly versioned project profiles.
The browser control defaults to Balanced, labels each profile's reported wet
latency, and blocks profile changes during playback. The Windows WASAPI CLI
accepts `--fractal-chromatic-profile eco|balanced|high-quality`; native callers
select the enum in `FractalChromaticPitchParameters`. Invalid enum values fall
back to Balanced. Profile changes rebuild prepared shifters off the callback;
the realtime parameter path rejects profile changes without altering the
current configuration. No voice count, picker row, or default changed.

| Profile ID | STFT window / block / hop | Reported wet latency at 48 kHz | Native one-/four-voice memory | Browser active-effect memory |
| --- | ---: | ---: | ---: | ---: |
| `stft-1024-window-64-block-32-hop-v1` (Eco) | 1024 / 64 / 32 samples | 128 samples / 2.667 ms | 155,656 / 623,224 B | 2,149,452 B |
| `stft-2048-window-128-block-64-hop-v1` (Balanced, default) | 2048 / 128 / 64 samples | 256 samples / 5.333 ms | 310,280 / 1,241,720 B | 2,759,756 B |
| `stft-4096-window-256-block-128-hop-v1` (High Quality) | 4096 / 256 / 128 samples | 512 samples / 10.667 ms | 619,528 / 2,478,712 B | 3,980,364 B |

The engine version remains vendored Git tree
`9095a1f818252c327d74a69679e4bed3b367358c` under backend ID
`tabletfx.stft-pitch-shift.rfft-phase-vocoder`. The analysis window describes
transient spreading and is not the reported fixed wet delay. Focused native
tests verify all profiles' descriptors, ±12-semitone sine accuracy, impulse
latency bounds, memory scaling, and zero callback allocations. The local
Guitar-TECHS stereo DI browser/WASM test captures Play output under all three
profiles, compares the shared DSP against native output, and confirms profile
changes are blocked while playing. A focused Windows host test covers each CLI
profile plus rejection of an unknown value; the MinGW cross-build compiles the
live-host executable. Browser active-effect means in the latest capture were
57.63% Eco, 59.43% Balanced, and 65.91% High Quality of the measured browser
callback budget; observed peaks were 150%, 150%, and 337.5%. Browser peaks
include startup/measurement spikes and are not device DSP figures.

The Release native benchmark used Ryzen 9 5950X, 48 kHz stereo, 128-frame
callbacks (2,666.67 µs budget), 2,000 warm-up and 20,000 measured callbacks per
profile. CPU columns are processor-call `std::clock()` time as a percentage of
one callback budget; wall misses are counted separately. The three sequential
runs show substantial scheduling/tail variation, and every profile missed the
wall deadline in at least two of three runs. These results do not qualify any
profile as deadline-safe and are not Android, Windows-device, whole-chain, or
manufacturer DSP measurements.

| Run | Profile | p50 | p95 | p99 | p99.9 | Max | Wall misses |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Eco | 22.54% | 34.05% | 36.00% | 42.83% | 45.15% | 3/20,000 |
| 1 | Balanced | 23.70% | 27.90% | 31.46% | 37.31% | 77.93% | 0/20,000 |
| 1 | High Quality | 6.79% | 57.68% | 63.90% | 76.50% | 194.96% | 6/20,000 |
| 2 | Eco | 25.39% | 38.81% | 45.26% | 60.83% | 115.12% | 4/20,000 |
| 2 | Balanced | 31.88% | 56.18% | 58.28% | 111.79% | 197.40% | 29/20,000 |
| 2 | High Quality | 5.78% | 82.20% | 118.24% | 150.49% | 297.71% | 387/20,000 |
| 3 | Eco | 22.99% | 49.05% | 71.17% | 100.39% | 105.56% | 24/20,000 |
| 3 | Balanced | 25.01% | 35.77% | 65.25% | 102.15% | 149.81% | 24/20,000 |
| 3 | High Quality | 5.40% | 76.46% | 122.59% | 155.06% | 290.03% | 415/20,000 |

Keep Balanced as the default, but do not describe it or the other profiles as
qualified for realtime use based on these data. High Quality is explicitly
labelled as potentially missing deadlines. The web app has no general preset
save/load path, so stable backend/profile identity persistence remains open;
adding a global browser preference would not satisfy per-preset storage. Manual
listening, owned-hardware comparison, physical Windows playback, and sustained
Android/Linux/Windows target-device measurements remain separate.

## Shared Project Tap Tempo — Standard and Studio Pan Delay (2026-12-13)

The browser/WASM UI has one session-level BPM slider and tap button for the
existing Standard Delay ID 21 and Studio Pan Delay ID 123. The project range
is 20–300 BPM (default 120); taps use a rolling median of up to four 200–3,000
ms intervals. Invalid spacing starts a fresh estimate. Shared BPM updates do
not toggle either delay's tempo-sync setting or alter its note division. The
existing per-delay Tap Tempo buttons also update the shared BPM while retaining
their local behavior. This state is not saved per preset, and other
tempo-synchronized effects are not linked.

`make -s web-test-project-tap-tempo` passes on HeadlessChrome 151 with the
existing 48 kHz stereo local Guitar-TECHS DI. The test verifies the first tap,
rolling median, exact 20/300 BPM boundaries, invalid-tap resets, per-delay sync
and division preservation, and both local buttons' shared-BPM propagation. It
then captures 47,040 stereo frames through both delays at 120 and 100 BPM; the
output difference is RMS 0.00776198 and peak 0.02819535. Active browser memory
is 6,144,648 B for Standard Delay at the current 16-second ring setting and
768,400 B for Studio Pan Delay. The shared BPM change grows neither state
(0 B delta each).

No effect, audio-processing stage, buffer, or delay ring is added. The UI sends
the new BPM through existing worklet parameter messages; no per-sample DSP or
new callback code is added, so there is no incremental effect-DSP percentage
to report. The browser's main-thread slider/tap event cost was not benchmarked.
On Windows the existing T-key estimator now uses one shared processor dispatch
for the selected Standard or Studio Pan Delay; the WASAPI host runs one effect
at a time and does not fan out to a simultaneous chain. `make -s test-windows-host`
passes 7/7 selected tests with zero callback allocations.
Its existing full Studio Pan Delay callback benchmark measured
0.1538/0.2666/0.4916% p95/p99/max of the 2.667 ms budget with 0/10,000
deadline misses; that is whole-effect cost, not an isolated tempo-control
increment. `make -s windows-cross-build` links the MinGW live host and tests.
Physical Windows playback, listening, and Android/Linux/Windows target-device
timing remain manual. These project controls do not establish Fender's
Seamless Tap Tempo algorithm, eligibility, DSP, or sound.

## Fender Tone Master Pro Grunt Boost — project-authored processor (2026-12-14)

The project-authored Grunt Boost is a disabled-by-default Drive & fuzz effect
at picker ID 160 / display 161. It accepts 0–20 dB, with 0 dB as a neutral
default. Its project-selected one-pole high-pass rises linearly from bypass at
0 dB to 120 Hz at +20 dB; gain and coefficient changes ramp over 10 ms. The
parameter curve, cutoff, smoothing, and DSP are not Fender settings. The
processor is stereo/mono, uses 64 B of native state, adds zero fixed sample
latency, performs no process-time allocation or locking, and reports 64 B of
active browser/WASM effect state.

The current Fender article describes Grunt as a single-knob boost that
tightens low end and reaches +20 dB. Firmware history dates its introduction
to v1.8.45 (2026-06-03) and currently lists v1.8.87 (2026-11-23). No checked
Fender source specifies the exact curve, cutoff, DSP, latency, or control
default; installed hardware firmware is unknown. See `brand/FENDER.md` for
source revisions and links.

The production C++ processor was measured against an equivalent Goose
reference on AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame callbacks (2.666667
ms budget), 512 warm-up and 20,000 measured callbacks in each of five
alternating backend runs. The fixed input combined stereo 82.41 Hz and 997 Hz
sines. C++/Goose output parity passed a 2e−6 maximum-sample tolerance and
checksums matched for each tested gain. Percentiles are per-effect
`process()` elapsed time; percentages below divide them by one callback
budget. They are isolated desktop processor-call measurements, not whole-chain
or device DSP usage.

| Gain | Backend | p50 / p95 / p99 / p99.9 / max (ns) | p95 of callback budget | max of callback budget | Deadline misses | State | `new` calls during processing |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 0 dB | C++ production | 320 / 410 / 720 / 791 / 30,350 | 0.0154% | 1.14% | 0 / 100,000 | 64 B | 0 |
| 0 dB | Goose reference | 340 / 390 / 460 / 520 / 11,911 | 0.0146% | 0.45% | 0 / 100,000 | 52 B | 0 |
| 20 dB | C++ production | 570 / 570 / 940 / 1,080 / 36,051 | 0.0214% | 1.35% | 0 / 100,000 | 64 B | 0 |
| 20 dB | Goose reference | 670 / 860 / 1,060 / 2,540 / 38,612 | 0.0323% | 1.45% | 0 / 100,000 | 52 B | 0 |

Goose was 20 ns faster at the neutral 0 dB p95; C++ was 290 ns faster at +20
dB p95. The maxima include scheduler-sensitive outliers and do not establish
a stable real-time guarantee. The opt-in Goose benchmark's one-time runtime
initialization measured 92 μs and its explicit requested runtime payload is
estimated at 65,704 B (64 KiB alternate signal stack, 128 B stack, and 40 B
registry, excluding allocator overhead); it also changes process-wide signal,
alternate-stack, and stdout-buffering state. The Grunt Goose kernel remains
benchmark-only. The separate existing Fractal Sweep Delay Goose path is not
changed by this decision.

`make -s test-grunt-boost` passes the focused native regression and portable
WASAPI processor checks. `make -s web-test-grunt-boost` passes the descriptor
manifest, WASM build, and HeadlessChrome 151 local-Guitar-TECHS DI Play path at
48 kHz stereo over 48,000 frames. Picker ID 160 is disabled at 0 dB by default;
the 0 dB browser capture differs from dry by at most 5.56e−15, while +12 dB
produces dry/boosted/difference RMS values 0.0444025 / 0.1558318 / 0.1182979.
The active browser effect reports 56 B and fixed latency remains 0 frames.
This verifies routing and the project curve, not listening quality or Fender
parity.

`make -s windows-cross-build` passes 116/116 MinGW targets, including the
Windows live host and processor test executable. The portable WASAPI processor
regression passes on Linux; Wine is unavailable here, so the cross-compiled
Windows test executable itself was not run. The full native suite reached
183/186 tests; three timing-sensitive checks missed deadlines under load: Poly
Sustain 7/20,000, maximum-length convolution 89/20,000, and Optical Compressor
2/16,000. Those failures are outside Grunt Boost and remain a broad-suite
limitation in this run. Human listening, exact Tone Master Pro comparison,
installed firmware, physical Windows endpoint playback, and sustained
target-device timing remain manual; the project effect does not claim Fender
DSP or sound parity.

## Fractal FM9-family All-Pass Order — processor and callback profile (2026-12-14)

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

## Fractal FM9-family Diatonic Pitch Quantize mode (2026-12-14)

The project-authored Smooth/Stepped selector is added to the existing Diatonic Harmony processor, Pitch ID 115. Smooth preserves the prior behavior. Stepped adjusts only the generated non-unison harmony shift using one fractional-semitone subtraction during a tracker update; no per-sample branch, second tracker, buffer, or process allocation is added. Native state remains 745,416 B with no voice delay; two 2-second delay lines use 1,513,424 B and four use 2,281,432 B, independent of mode. The focused browser test reports the same 740,452 B active effect state in each mode. Added fixed latency is zero: the shared pitch shifter still buffers 256 frames / 5.333 ms at 48 kHz, and conservative tracker-plus-shifter response bounds remain 21.333 ms at 220 Hz and 29.333 ms at low E. The pre-existing ≤20 ms response target is not met.

An AMD Ryzen 9 5950X Release run measured paired 48 kHz stereo/128-frame processor calls (2.667 ms deadline; 2,000 warm-up and 5,000 measured callbacks per mode/profile). Values are percentages of one desktop callback budget, not Fractal DSP-meter values, full-chain CPU, or device guarantees.

| Profile | State | Smooth p95 | Stepped p95 | Smooth / stepped deadline misses |
|---|---:|---:|---:|---:|
| Dual, 220 Hz, no delay | 745,416 B | 18.779% | 16.449% | 0 / 0 of 5,000 |
| Dual, low E, no delay | 745,416 B | 19.092% | 18.345% | 0 / 0 of 5,000 |
| Quad, 220 Hz, no delay | 745,416 B | 29.817% | 27.126% | 0 / 0 of 5,000 |
| Quad, low E, no delay | 745,416 B | 33.113% | 30.861% | 1 / 0 of 5,000 |
| Dual, 220 Hz, two 2 s delays | 1,513,424 B | 17.225% | 18.707% | 1 / 0 of 5,000 |
| Quad, 220 Hz, four 2 s delays | 2,281,432 B | 26.596% | 38.301% | 0 / 0 of 5,000 |
| Dual, low E, two 2 s delays | 1,513,424 B | 19.645% | 20.803% | 0 / 0 of 5,000 |
| Quad, low E, four 2 s delays | 2,281,432 B | 31.801% | 42.905% | 0 / 1 of 5,000 |

The one-run p95 deltas change direction across profiles and are not a reliable estimate of incremental mode cost. The selected local EGFxSet `Clean/Bridge/6-0.wav` browser/WASM test verifies processor routing and a Smooth-to-Stepped capture difference of 0.1563486 RMS. Focused native tests verify bent-note behavior, sanitization, unchanged unison, memory bounds, and process allocation behavior; focused portable WASAPI tests and MinGW build cover Windows configuration and processing. Manual listening, physical Windows playback, exact FM9 Mark II Turbo applicability/installed firmware, and sustained target-device timing remain open. This is project-authored role coverage and not Fractal DSP, tracking, or sound parity.

## Fractal FM9-family Stereo Filter LFO Quantize bridge — processor and callback profile (2026-12-14)

The November 2026 Fractal Blocks Guide, printed p. 45 / PDF p. 46, says Filter LFO Quantize creates stepped effects similar to sample-and-hold and lists the LFO for standard Filter types, All-Pass, and Ladder Filter. It publishes no step range, default, phase-bin mapping, DSP meter value, or latency. FM9 is named in the guide's PDF cover and product table. The current FM9 Downloads page lists v12.0 for Original/Turbo but not Mark II Turbo separately and describes the linked guide as covering Axe-Fx III/FM3. Exact Mark II Turbo applicability and installed firmware remain unknown.

The existing Stereo Filter stays at picker ID 96. TabletFX's project-authored quantizer remains Off by default and accepts 2–32 steps. The core computes floor(clamp(phase, 0, 1) × (steps−1)) / (steps−1); the range and phase mapping are project choices. The WASM configuration value at index 20 was capped at 16 and is now capped at 32. This fixes delivery only: it adds no state, audio buffer, fixed latency, or processing allocation. Native state remains 39,264 B at 48 kHz stereo.

HeadlessChrome 151 Play/capture used the existing local Guitar-TECHS direct-input WAV, 48 kHz stereo, 48,000 frames. It verified that 17 and 32 reached the 38-value Worklet configuration and measured RMS differences of 2.0484879 and 1.8751233 against 16 steps in this run. The portable Windows processor test reports 39,264 B state, zero shared-core RMS error, a 0.05990577 RMS smooth/32-step output difference, and zero callback allocations. The MinGW build completed all 8 configured targets, including the Windows live host and processor tests.

The one-run Ryzen 9 5950X GCC Release benchmark used 48 kHz stereo/128-frame callbacks (2.666667 ms budget), 3,000 warm-up callbacks, and 20,000 measured callbacks/profile. Values are whole Stereo Filter processor time divided by one callback budget; they are not vendor DSP-meter readings.

| One-stage All-Pass profile | p95 | Fixed state | Deadline misses |
|---|---:|---:|---:|
| Smooth LFO, Quantize Off | 0.2910% | 39,264 B | 0/20,000 |
| LFO Quantize 2 | 0.3075% | 39,264 B | 0/20,000 |
| LFO Quantize 8 | 0.3236% | 39,264 B | 0/20,000 |
| LFO Quantize 16 | 0.3083% | 39,264 B | 0/20,000 |
| LFO Quantize 32 | 0.3210% | 39,264 B | 0/20,000 |

This single profile-order run does not isolate a reliable CPU delta for quantization; host scheduling and benchmark variability remain. Quantize adds no memory or fixed latency and the test reports no callback allocations. These are isolated desktop processor-call measurements, not whole-chain, target-device, or Fractal DSP guarantees. Human listening, physical output, exact model/firmware applicability, and sustained device timing remain open.

Sources: [November 2026 Blocks Guide, printed p. 45 / PDF p. 46](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=46); [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).

## Fractal FM9-family generic Flanger LFO Quantize — processor and callback profile (2026-12-14)

The November 2026 Fractal Blocks Guide, printed Flanger p. 50, describes LFO Quantize as producing flat LFO stages similar to sample-and-hold. It does not publish a step range, default, phase-bin method, DSP-meter value, or latency. The current Downloads page identifies the linked guide as Axe-Fx III/FM3 material and lists v12.0 for FM9 Original/Turbo without a separate Mark II Turbo listing. Applicability to FM9 Mark II Turbo and installed firmware remain unknown.

The existing generic Modulation Flanger at ID 17 adds a project-authored Off-default 2–16 phase-bin control. Each channel caches the sine value at its current phase-bin center and recalculates only when entering another bin. Runtime activation captures the current oscillator phase. It adds 32 B to native state (4,880 B total, from 4,848 B) and 32 B to the focused browser/WASM effect report (4,844 B total, from 4,812 B). No delay buffer, fixed path latency, or processing allocation is added.

`make -s web-test-fractal-flanger-lfo-quantize` passed the native Flanger CTest/offline CLI checks and HeadlessChrome 151 browser/WASM Play on the existing local Guitar-TECHS stereo direct-input recording (48 kHz, 48,000 frames). The project 2/8/16-bin captures differed from Off by RMS 0.0047349/0.0019785/0.0009882; focused effect memory is 4,844 B and the test adds no audio buffer. The focused portable Windows WASAPI parser/processor test passes; `make -s windows-cross-build` builds all 107 MinGW targets.

`make -s bench-fractal-flanger-lfo-quantize` ran three times on AMD Ryzen 9 5950X GCC Release at 48 kHz stereo, 128 frames/callback (2.666667 ms budget), 3,000 warm-up calls and 20,000 measured calls/profile/run. The table reports the median p95 and min–max range across those three runs for the whole Flanger processor as a share of one callback budget:

| Project phase-bin profile | Median p95 (range) | Native state | Deadline misses / allocations per run |
|---|---:|---:|---:|
| Off | 0.119% (0.108–0.158%) | 4,880 B | 0 / 0 |
| 2 bins | 0.146% (0.120–0.177%) | 4,880 B | 0 / 0 |
| 8 bins | 0.143% (0.136–0.206%) | 4,880 B | 0 / 0 |
| 16 bins | 0.121% (0.095–0.142%) | 4,880 B | 0 / 0 |

The quantized medians differ from Off by 0.002–0.027 percentage points of the callback budget, while the observed ranges overlap and the 16-bin median is close to Off. Timing variability means this is not a stable incremental CPU estimate. These are isolated desktop processor-call measurements, not total-chain load, mobile performance, or a Fractal DSP meter. Human listening, physical device comparison, exact model/firmware applicability, Windows endpoint playback, and sustained target-device timing remain open.

Sources: [November 2026 Blocks Guide, printed Flanger p. 50](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=50) · [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).

## Fractal FM9-family generic Flanger Triangle LFO — 2026-12-14

The November 2026 Blocks Guide lists Triangle in its shared waveform table as a symmetrical linear rise/fall at normal 50% duty (printed p. 111), and identifies Flanger LFO Type on printed p. 49. It notes that Triangle's constant slopes can sound square-like when modulating delay time. The source does not establish the exact current Flanger menu, Triangle-specific Quantize/High Cut interactions, DSP, or latency. The FM9 Downloads page describes the linked guide as Axe-Fx III/FM3 material and lists v12.0 for Original/Turbo without a separate Mark II Turbo entry; exact applicability and installed firmware remain unknown.

The project-authored Triangle option uses the existing generic Modulation Flanger ID 17, with Sine still the default. It reuses the current phase-cycle accumulator, stereo offset, High Cut smoother, and phase-bin Quantize cache; Quantize support for Triangle is a project choice. No processor state, audio buffer, delay storage, fixed path latency, or processing allocation is added. State remains 4,896 B native and 4,864 B focused WASM.

`make -s test-fractal-flanger-lfo-triangle` passes native and offline CLI checks, including waveform, stereo offset, Quantize, High Cut, finite output, phase continuity across Sine/Triangle/Square changes, deterministic reset, and zero processing allocations. `make -s web-test-fractal-flanger-lfo-triangle` passes HeadlessChrome 151 Play/capture on local prerecorded Guitar-TECHS stereo DI (48 kHz, 48,000 frames): Triangle High Cut at 2 Hz differs from the 50 Hz unfiltered Triangle by RMS 0.0059865, and 8-step Quantize differs from unquantized Triangle by RMS 0.0011449. Focused Windows option/processor tests pass, as does the 107-target MinGW cross-build; this is not physical Windows endpoint playback.

Four post-build benchmark runs on AMD Ryzen 9 5950X GCC Release used 48 kHz stereo, 128-frame callbacks (2.666667 ms budget), 3,000 warm-up calls, and 20,000 measured calls per profile/run. The first sample overlapped a 264-target link rebuild and is excluded; the four listed runs include a host-loaded outlier. These are whole-Flanger p95 callback-budget shares, not isolated incremental cost:

| Triangle profile | Median p95 share | Observed p95 range | Native state | Added fixed latency | Allocations / deadline misses per run |
|---|---:|---:|---:|---:|---:|
| 50 Hz High Cut (bypass) | 0.073% | 0.071–0.171% | 4,896 B | 0 frames | 0 / 0 |
| 2 Hz High Cut | 0.079% | 0.076–0.194% | 4,896 B | 0 frames | 0 / 0 |
| 8-step Quantize, 2 Hz High Cut | 0.085% | 0.082–0.229% | 4,896 B | 0 frames | 0 / 0 |

The ranges overlap and vary with host scheduling, so they do not quantify Triangle's incremental CPU cost or predict tablet/phone load. Human listening, physical Fractal comparison, exact FM9 Mark II Turbo applicability, installed firmware, physical Windows endpoint playback, and sustained target-device timing remain open. No Fractal DSP, latency, or sound parity is claimed.

Sources: [November 2026 Blocks Guide, printed Flanger p. 49 and shared waveform reference p. 111](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) · [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).

## Fractal FM9-family generic Flanger Saw Up/Down LFO — 2026-12-14

The November 2026 Fractal Blocks Guide lists Saw Up and Saw Down in the shared modulation-waveform reference (printed p. 111). It says Flanger LFO Type selects the waveform (p. 49), and describes LFO High Cut as rounding sharp transitions, basically unfiltered at 50 Hz, and useful to prevent saw/square/random clicks or pops (p. 50). It gives no numeric DSP-meter use or latency. The FM9 Downloads page describes the linked guide as Axe-Fx III/FM3 material and lists v12.0 for FM9 Original/Turbo without a separate Mark II Turbo entry; exact applicability and installed firmware remain unknown.

The project-authored Saw Up and Saw Down options reuse the existing generic Modulation Flanger ID 17 state, phase offset, High Cut smoother, and Quantize cache. Sine remains default; no extra state, buffer, fixed latency, or process allocation is added. Native state is 4,896 B and focused WASM state is 4,864 B. HeadlessChrome 151 Play/capture on local prerecorded Guitar-TECHS stereo DI (48 kHz, 48,000 frames) measured RMS differences of 0.0096693 (Sine vs. unfiltered Saw Up), 0.0057418 (Saw Up 50 vs. 2 Hz High Cut), 0.0066645 (Saw Up vs. Saw Down at 2 Hz), and 0.0005640 (Saw Up unquantized vs. 8 steps at 2 Hz).

Three AMD Ryzen 9 5950X Release runs used 48 kHz stereo, 128-frame callbacks (2.666667 ms deadline), 3,000 warm-up calls and 20,000 measured calls/profile/run. Values are p95 use of one callback budget for the complete Flanger, not isolated saw cost:

| LFO profile | Median p95 | Observed p95 range | State | Added fixed latency | Allocations / deadline misses per run |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sine, 50 Hz High Cut | 0.065% | 0.065–0.099% | 4,896 B | 0 frames | 0 / 0 |
| Sine, 2 Hz High Cut | 0.071% | 0.070–0.088% | 4,896 B | 0 frames | 0 / 0 |
| Saw Up, 50 Hz High Cut | 0.064% | 0.061–0.108% | 4,896 B | 0 frames | 0 / 0 |
| Saw Up, 2 Hz High Cut | 0.071% | 0.067–0.113% | 4,896 B | 0 frames | 0 / 0 |
| Saw Up, 8 steps, 2 Hz | 0.083% | 0.078–0.125% | 4,896 B | 0 frames | 0 / 0 |
| Saw Down, 50 Hz High Cut | 0.080% | 0.064–0.111% | 4,896 B | 0 frames | 0 / 0 |
| Saw Down, 2 Hz High Cut | 0.108% | 0.086–0.127% | 4,896 B | 0 frames | 0 / 0 |
| Saw Down, 8 steps, 2 Hz | 0.083% | 0.078–0.157% | 4,896 B | 0 frames | 0 / 0 |

The host was heavily contended during these runs (1/5/15-minute load averages ranged 11.21–17.76 / 17.20–19.29 / 17.13–17.76). The profiles' p95 ranges overlap and vary, so they do not establish a stable incremental waveform CPU cost or predict device load. These measurements are not a Fractal DSP-meter reading. Physical Windows endpoint playback, human listening, exact model/firmware applicability, and sustained Android/Linux/Windows target-device timing remain open.

Sources: [November 2026 Blocks Guide, printed Flanger pp. 49–50 and shared waveform reference p. 111](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) · [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).

## Fractal FM9-family generic Flanger Random LFO — 2026-12-14

The November 2026 Blocks Guide lists Random in its shared waveform reference (printed p. 111), and the Flanger section says LFO Type selects the waveform (p. 49). It warns that abrupt Random, Square, or saw changes can click/pop without damping and describes LFO High Cut as rounding sharp transitions; 50 Hz is basically unfiltered (p. 50). It publishes no Random distribution, update/reseed rule, numeric DSP, or latency. The current FM9 Downloads page describes the linked guide as Axe-Fx III/FM3 material and lists v12.0 for Original/Turbo without a separate Mark II Turbo entry; exact applicability and installed firmware remain unknown.

The project-authored Random option uses one fixed-seed xorshift32-generated bipolar value per full LFO cycle, shared by both channels; stereo phase is ignored and reset repeats the sequence. Existing High Cut smooths transitions; Quantize is bypassed. Sine stays default. The 8-byte state raises memory from 4,896/4,864 B to 4,904 B native / 4,872 B focused WASM. It adds no audio buffer, fixed latency, or processing allocation. The generator and behavior do not claim Fractal settings, DSP, or sound parity.

HeadlessChrome 151 Play/capture on local prerecorded Guitar-TECHS stereo DI (48 kHz, 48,000 frames) reports RMS 0.00750764 (Sine vs. Random), 0.00210306 (Random at 50 vs. 2 Hz High Cut), and exactly 0 for both ignored Quantize and ignored stereo-phase comparisons. Five captures pass. The native, offline, portable Windows processor, and 107-target MinGW checks pass.

Three Ryzen 9 5950X Release runs used 48 kHz stereo, 128-frame callbacks (2.666667 ms deadline), 3,000 warm-up calls, and 20,000 measured calls/profile/run. The percentages below cover the complete Flanger, not isolated Random cost:

| Random profile | Median p95 | Observed p95 range | State | Added fixed latency | Allocations / deadline misses per run |
|---|---:|---:|---:|---:|---:|
| 50 Hz High Cut (unfiltered) | 0.067% | 0.054–0.076% | 4,904 B native; 4,872 B focused WASM | 0 frames | 0 / 0 |
| 2 Hz High Cut | 0.081% | 0.056–0.113% | 4,904 B native; 4,872 B focused WASM | 0 frames | 0 / 0 |
| 8-step Quantize requested (ignored), 2 Hz High Cut | 0.060% | 0.056–0.110% | 4,904 B native; 4,872 B focused WASM | 0 frames | 0 / 0 |

The overlapping, variable p95 ranges do not establish an incremental waveform CPU cost. These are isolated desktop processor-call measurements, not a Fractal DSP-meter reading or device guarantee. Physical Windows endpoint playback, human listening, exact model/firmware applicability, and sustained Android/Linux/Windows target-device timing remain open.

Sources: [November 2026 Blocks Guide, printed Flanger pp. 49–50 and shared waveform reference p. 111](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) · [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).

## Fractal FM9-family generic Flanger LFO Square — 2026-12-14

The November 2026 Blocks Guide, printed p. 49, says Flanger LFO Type selects a waveform. Its shared reference on printed p. 111 includes Square in its normal 50%-duty form and warns that a square LFO without effective slope can click while modulating delay time unless damped. The Flanger page (printed p. 50) says High Cut rounds sharp LFO transitions and warns that Square can click or pop without damping. The guide does not publish exact type choices, a Square model, DSP percentage, or latency. Its cover names FM9, while the current Downloads page describes the linked guide as Axe-Fx III/FM3 material and lists v12.0 for Original/Turbo without naming Mark II Turbo separately. Exact Mark II Turbo applicability and installed firmware remain unknown.

The existing generic Modulation Flanger ID 17 now has an opt-in project-authored fixed-50%-duty Square LFO; Sine remains the default. The existing 1–50 Hz project one-pole High Cut smooths the selected waveform; the 50 Hz endpoint bypasses smoothing. Phase-bin Quantize is disabled and bypassed for Square. No picker row, delay storage, buffer, fixed latency, or processing allocation is added. Native state is 4,896 B (+8 B from the preceding 4,888 B generic Flanger); focused WASM effect memory is 4,864 B (+4 B from 4,860 B). The duty, mapping, defaults, and damping law are project choices, not Fractal settings, DSP, or sound parity.

`make -s test-fractal-flanger-lfo-square` and `make -s test-windows-fractal-flanger-lfo-square` pass native and portable Windows checks; `make -s web-test-fractal-flanger-lfo-square` passes HeadlessChrome 151 Play/capture on the existing prerecorded Guitar-TECHS stereo DI at 48 kHz/48,000 frames, where Square/2 Hz High Cut differs from Sine by RMS 0.0039337. `make -s windows-cross-build` builds all 107 MinGW targets. Three Ryzen 9 5950X Release runs at 48 kHz stereo/128 frames (2.667 ms budget), with 3,000 warm-ups and 20,000 measured calls/profile/run, report the following p95 shares of one callback budget for the whole Flanger:

| LFO waveform | High Cut | Median p95 | Observed p95 range | State | Fixed latency added | Allocations / deadline misses |
|---|---:|---:|---:|---:|---:|---:|
| Sine | 50 Hz | 2.070 μs / 0.078% | 1.581–2.241 μs / 0.059–0.084% | 4,896 B native; 4,864 B focused WASM | 0 frames | 0 / 0 per run |
| Square | 50 Hz | 2.380 μs / 0.089% | 1.530–2.600 μs / 0.057–0.098% | 4,896 B native; 4,864 B focused WASM | 0 frames | 0 / 0 per run |
| Sine | 2 Hz | 2.471 μs / 0.093% | 1.731–3.130 μs / 0.065–0.117% | 4,896 B native; 4,864 B focused WASM | 0 frames | 0 / 0 per run |
| Square | 2 Hz | 1.760 μs / 0.066% | 1.750–2.500 μs / 0.066–0.094% | 4,896 B native; 4,864 B focused WASM | 0 frames | 0 / 0 per run |

The host was contended during the measurements (load averages near 11, four active FFmpeg jobs plus OBS/ClickHouse). The run ranges overlap and do not isolate a reliable incremental waveform CPU cost. These are desktop processor-call shares, not a Fractal DSP meter or device prediction. Human listening, physical comparison, exact Mark II Turbo applicability, installed firmware, physical Windows endpoint playback, and sustained target-device timing remain open.

Sources: [November 2026 Blocks Guide, printed pp. 49–50 and 111](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) · [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).

## Fractal FM9-family generic Flanger LFO High Cut — 2026-12-14

Three Release benchmark runs on an AMD Ryzen 9 5950X used 48 kHz stereo, 128-frame callbacks (2.666667 ms deadline), 3,000 warm-up calls and 20,000 measured calls per profile. The timings cover the complete generic Flanger, so they do not isolate the smoother's incremental cost.

| LFO High Cut | Median p95 | Observed p95 range | State | Fixed latency added | Allocations / deadline misses |
|---|---:|---:|---:|---:|---:|
| 50 Hz (project bypass/default) | 2.080 μs / 0.078% | 1.600–2.481 μs / 0.060–0.093% | 4,888 B native; 4,860 B focused WASM | 0 frames | 0 / 0 per run |
| 2 Hz (project smoothing) | 1.830 μs / 0.069% | 1.740–1.830 μs / 0.065–0.069% | 4,888 B native; 4,860 B focused WASM | 0 frames | 0 / 0 per run |

The profiles' p95 ranges overlap, and the smoothed profile was not consistently slower. These runs therefore do not resolve a reliable CPU delta. Adding the control increases reported effect state by 8 B native and 16 B in focused WASM versus the preceding generic Flanger checkpoint; it adds no audio buffer or process allocation. The values are isolated desktop measurements and do not predict mobile or full-chain performance. Physical Windows playback, human listening, exact model/firmware applicability, and sustained Android/Linux/Windows device measurements remain open.

Sources: [November 2026 Blocks Guide, printed Flanger p. 50](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=50) · [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).

## Fractal FM9-family Chromatic Pitch Balance (2026-12-14)

The project-authored Balance control is added to the existing Fractal-inspired Chromatic Pitch at Pitch ID 112. It defaults to centered 0%, accepts −100…+100%, and linearly attenuates only the opposite stereo channel after the wet/dry sum; mono is unchanged. The guide documents the role and wet/dry coverage, not these numeric bounds, curve, or default. Parameter updates cache the gains. Centered output skips balance multiplies; active stereo Balance uses two multiplies per frame. The control adds no delay storage, fixed latency, or `process()` allocation. The project shifter's Balanced profile still reports 5.333 ms wet latency at 48 kHz; the immediate dry path is unchanged. Browser payload index 51 carries Balance and remains backwards-compatible with prior shorter vectors.

HeadlessChrome 151 at 48 kHz used the existing local prerecorded Guitar-TECHS stereo DI and the normal Play/capture path. Each of two runs collected sixteen captures verifying the parameter route and stereo endpoint behavior. Current active WASM effect memory is 2,759,768 B and does not change as Balance moves. The two runs' short captured callback samples reported center/left-favor/right-favor mean use of 31.89/31.25/33.64% and 32.58/31.61/31.79%, respectively; peak use was 75% in each profile for both runs. The variation is a browser-host observation, not a sustained device measurement.

The native paired benchmark uses the full four-voice Balanced Chromatic Pitch mode, 48 kHz stereo, 128-frame blocks, a 2.666667 ms budget, 2,000 warm-up blocks, and 20,000 measured blocks. It reports processor CPU time as a share of one callback budget and measures wall deadline misses separately:

| Ryzen 9 5950X Release run | Center p50 / p95 | Full-right p50 / p95 | Paired p50 / p95 delta | Deadline misses, center / right | Native memory, center / right |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 24.49 / 28.35% | 24.45 / 28.35% | −0.04 / +1.09 points | 0 / 0 of 20,000 | 2,777,760 / 2,777,760 B |
| 2 | 30.79 / 42.79% | 30.79 / 42.56% | −0.04 / +3.98 points | 5 / 9 of 20,000 | 2,777,760 / 2,777,760 B |
| 3 | 31.61 / 43.12% | 31.54 / 43.09% | 0.00 / +4.76 points | 1 / 1 of 20,000 | 2,777,760 / 2,777,760 B |
| 4 | 22.84 / 25.69% | 22.80 / 25.54% | −0.04 / +1.01 points | 0 / 0 of 20,000 | 2,777,760 / 2,777,760 B |

The run-to-run spread and deadline misses in some matched settings occur under the same workload; these data do not show a stable incremental Balance cost or qualify four-voice real-time safety on this host. The same `make -s bench-fractal-chromatic-pitch-balance` target can reproduce the pair. No Fractal DSP percentage, hardware parity, or device guarantee is inferred. `make -s test-fractal-chromatic-pitch`, `make -s web-test-fractal-chromatic-pitch`, `make -s test-windows-fractal-chromatic-pitch-balance`, and `make -s windows-cross-build` pass. The broader Windows host suite also recorded one unrelated Poly Sustain deadline assertion miss (2/20,000) under load; the focused Balance suite passes. Physical listening/playback and sustained Android/Linux/Windows target-device timing remain manual.

Sources: [November 2026 Blocks Guide, common Balance definition](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=5) · [Pitch Mix page](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=87) · [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).

## Fractal FM9-family Chromatic Pitch Block Level (2026-12-14)

The November 2026 Blocks Guide's common Mix/Level section, printed p. 4 / PDF p. 5, defines Level as overall block output level; the Pitch Mix page, printed p. 86 / PDF p. 87, lists Level. No Pitch-specific numeric range or default is published. The FM9 Downloads page describes the linked guide as Axe-Fx III/FM3 material and lists v12.0 for FM9 Original/Turbo without naming Mark II Turbo separately. Exact model applicability and installed firmware remain unknown.

The project-authored output trim on Pitch ID 112 spans −24…+12 dB with 0 dB default. It follows the wet/dry sum and Balance, applies to mono and stereo, and changes ramp linearly over 5 ms. Unity bypasses the multiply; active output adds one multiply per mono sample or two per stereo frame. This adds no buffer, fixed latency, delay storage, or `process()` allocation. Native state is 2,777,784 B (+24 B from the previous Balance checkpoint); active WASM effect state is 2,759,784 B (+16 B). The existing Balanced shifter still reports 5.333 ms wet latency at 48 kHz; its immediate dry path is unchanged. Block Level is appended as WASM payload index 52, preserving accepted legacy vector sizes.

HeadlessChrome 151 at 48 kHz ran the existing local prerecorded Guitar-TECHS stereo DI through the normal Play/capture path. The passing test verified the 53-value payload contains −6 dB, captured gain is 0.501187205 (absolute error 2.82e-8 from the expected 0.501187234), and prepared effect memory is unchanged at 2,759,784 B. During this browser run the whole four-voice Pitch path reported mean callback-budget shares of 58.53% (Eco), 59.90% (Balanced), and 80.97% (High Quality), with observed peaks of 150%, 187.5%, and 300%. These short browser-host observations include scheduling noise, do not isolate Block Level cost, and are not Fractal DSP-meter readings or device guarantees.

Three paired Release runs on an AMD Ryzen 9 5950X used four-voice Balanced Chromatic Pitch at 48 kHz stereo, 128-frame callbacks (2.666667 ms budget), 2,000 warm-up callbacks, and 20,000 measured callbacks per profile. CPU is whole-effect processor time as a share of one callback budget, not an isolated Block Level cost:

| Run | Unity p95 | −6 dB p95 | p95 of paired per-callback deltas | Deadline misses, unity / −6 dB | Native memory, both |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 30.04% | 29.96% | +2.59 points | 17 / 9 of 20,000 | 2,777,784 B |
| 2 | 27.90% | 28.09% | +1.35 points | 0 / 0 of 20,000 | 2,777,784 B |
| 3 | 27.94% | 27.86% | +1.09 points | 0 / 0 of 20,000 | 2,777,784 B |

Whole-effect p95 spans 27.90–30.04% at unity and 27.86–29.96% at −6 dB. The paired p95 values vary and run 1 includes deadline misses; processor-load noise prevents a stable incremental CPU estimate or a deadline-safe claim. At the measured settings, the absolute p95 difference between profiles is −0.08/+0.19/−0.08 percentage points. No Fractal DSP-meter percentage is inferred. The control retains the project's existing 5.333 ms wet latency and adds no fixed latency. Native, local-DI browser/WASM, focused Windows parser/processor, and full MinGW cross-build checks pass. Physical Windows endpoint output, human listening, exact model/firmware applicability, and sustained Android/Linux/Windows device timing remain manual or unknown.

Sources: [November 2026 Blocks Guide, common Level definition](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=5) · [Pitch Mix page](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=87) · [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).

## Fractal FM9-family Chromatic Pitch Global Mix (2026-12-14)

The November 2026 Blocks Guide's common Mix/Level section (printed p. 4 / PDF p. 5) says the Global Mix switch makes a selected effect's Mix subject to a ±50% offset from the shared Effects Mix parameter in SETUP: Global; Pitch is among the supported blocks, and the Pitch Mix page (printed p. 86 / PDF p. 87) lists Global Mix. It does not state the Pitch-specific combination equation. The current FM9 Downloads page describes the linked guide as Axe-Fx III/FM3 material and lists firmware v12.0 for FM9 Original/Turbo without naming Mark II Turbo separately. Exact Mark II Turbo applicability and installed firmware remain unknown.

TabletFX adds an effect-local project switch at Pitch ID 112, Off by default, and a −50…+50 percentage-point offset, default 0. When enabled, the project adds the offset to the preserved base Mix and clamps the effective Mix to 0–100%; for base Mix 35% and +20 points, the effective Mix is 55%. This is not the shared global Effects Mix setting or a cross-preset assignment. No general preset save/load is implemented. The browser/WASM payload appends the enable flag and offset at indices 53 and 54 and continues accepting previous shorter vectors.

The setting adds 8 B compared with the preceding state (2,777,792 B native; 2,759,792 B active WASM). There is no new audio buffer, fixed latency, or processing allocation; the existing 5.333 ms Balanced wet-pitch latency at 48 kHz and immediate dry path remain. The calculation is per callback when controls are applied, not an additional per-sample operation. Native tests verify default-off equivalence, bounds and nonfinite fallback, base-Mix preservation, endpoint clamping, realtime updates, stable memory, and zero processing allocations. HeadlessChrome 151 at 48 kHz runs the existing local prerecorded Guitar-TECHS stereo DI through normal Play/capture; it checks the categorized control, legacy payload handling, 35% base plus 20-point offset, and finite nonzero output. Capture amplitude is intentionally not treated as a precise numerical equivalence because repeat pitch-shifter captures vary. Focused Windows tests verify CLI bounds, route selection, parity to direct Mix 55%, and zero callback allocations; the MinGW build completes all 117 targets. The full native suite passes 193/193 CTests.

Three paired Ryzen 9 5950X Release runs used the whole four-voice Balanced Pitch effect at 48 kHz stereo, 128-frame callbacks (2.666667 ms budget), 2,000 warmups and 20,000 measured callbacks per setting. The reported percentages are processor time as a share of one callback budget, not Fractal's DSP meter and not an isolated Global Mix cost. Host load averages were 24.87, 20.07, and 13.31 over the 1-, 5-, and 15-minute windows during measurement.

| Run | Global Mix Off p50 / p95 / p99 / p99.9 / max | Global Mix On p50 / p95 / p99 / p99.9 / max | p95 paired per-callback delta | Wall deadline misses, off / on |
| --- | ---: | ---: | ---: | ---: |
| 1 | 25.88 / 37.31 / 64.88 / 136.12 / 150.64% | 25.88 / 37.05 / 63.19 / 130.95 / 159.23% | +6.22 points | 135 / 125 of 20,000 |
| 2 | 25.35 / 36.11 / 57.49 / 125.44 / 157.76% | 25.39 / 36.15 / 59.59 / 124.35 / 141.94% | +5.93 points | 90 / 94 of 20,000 |
| 3 | 25.39 / 36.26 / 74.40 / 132.56 / 158.66% | 25.43 / 36.23 / 78.60 / 132.71 / 159.90% | +6.15 points | 141 / 154 of 20,000 |

The p50 pairs are nearly identical; p95 paired deltas are noisier, and every run has missed deadlines with p99.9/max processor shares above 100%. These measurements show that the four-voice effect is not qualified as real-time on this contended host; they do not establish a stable incremental Global Mix cost or any Fractal/device DSP percentage. Physical playback, human listening, exact model/firmware applicability, and sustained Android/Linux/Windows measurements remain open.

Sources: [November 2026 Blocks Guide, common Global Mix definition](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=5) · [Pitch Mix page](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=87) · [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).

## Fractal FM9-family Chromatic Pitch Bypass Mode (2026-12-14)

The November 2026 Blocks Guide (printed p. 4 / PDF p. 5) defines THRU as a complete shunt and MUTE FX IN as muting effect inputs while dry audio and effect tails continue. It says available choices vary by block. Pitch's Mix page (printed p. 86 / PDF p. 87) lists Bypass Mode but does not name its choices. The FM9 Owner's Manual v3.x for Original/Turbo (August 17, 2022), printed p. 59, says Pitch may use MUTE FX IN or a different choice such as THRU depending on type/settings, and recommends trying; it does not establish an exhaustive Pitch menu. The current Downloads page describes the linked guide as Axe-Fx III/FM3 material and v12.0 as compatible with FM9 Original/Turbo, without separately naming Mark II Turbo. Exact model/firmware applicability remains unknown.

TabletFX adds project-authored THRU (default, exact identity while bypassed) and MUTE FX IN (zero new pitch input, preserve the project's dry Mix path and already-stored Quad Chromatic Delay tails) to Pitch ID 112. Input Gain does not change dry signal. The mode is appended at browser/WASM vector index 55; earlier vector lengths remain accepted. No delay memory, fixed latency, or callback allocation is added. Existing Balanced wet latency stays 256 samples / 5.333 ms at 48 kHz; dry is immediate. This is not Fractal control, DSP, setting, or sound parity.

Four sequential AMD Ryzen 9 5950X Linux Release runs used a four-voice Quad Chromatic Delay, 48 kHz stereo, 128-frame callbacks (2.666667 ms budget), 2,000 warmups, and 20,000 measured callbacks per mode. CPU time is divided by the callback budget. The table reports whole-effect CPU time, not the Fractal DSP meter or isolated incremental bypass overhead:

| Mode | p50 range | p95 range | p99 range | p99.9 range | Max range | Wall deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Active | 23.29–23.78% | 29.40–30.08% | 32.33–37.16% | 40.01–45.00% | 45.41–58.73% | 0–2 of 20,000 (2 in one run) |
| MUTE FX IN | 17.40–17.55% | 21.86–22.54% | 23.29–28.01% | 31.16–41.44% | 33.64–50.89% | 0 in all runs |
| THRU | 0.04% | 0.04% | 0.04% | 0.04–0.19% | 0.34–0.71% | 0 in all runs |

The active-minus-MUTE p95 differences across separate runs are 7.16–7.69 points, not a controlled incremental-cost estimate. One active run had two wall-time misses although measured CPU time stayed below one budget; scheduling noise is visible. Native effect memory stayed at 2,777,792 B in all modes (zero measured callback memory delta), processing is allocation-free, and no fixed latency was added. Human listening, physical FM9 confirmation, exact firmware applicability, physical Windows output, and sustained target-device performance remain open.

Sources: [November 2026 Blocks Guide, common Bypass Mode definitions](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=5) · [Pitch Mix page](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=87) · [FM9 Owner's Manual v3.x, printed p. 59](https://www.fractalaudio.com/downloads/manuals/FM9/FM9-Owners-Manual.pdf#page=64) · [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).

## HeadRush Prime Rig Width — project-authored global output control (2026-12-14)

The Prime v4.1.0 guide §4.3.3 (printed p. 20) says Rig Width affects stereo signals only, with 0% producing mono and 100% using the full stereo field; mono is unaffected. It does not state complete numeric bounds or the intermediate response curve. Its §4.4.2 `Out (Guitar/Vocal)` description (printed p. 27) places Rig Width among output settings, but does not establish headphone or alternate-output coverage. The current Downloads page lists v5.2 materials, but the v5.2 guide could not be text-inspected here and the readable v5.2 notes do not revisit Rig Width; installed firmware and unchanged v5.2 behavior remain unverified.

TabletFX implements a project-authored 0–100% linear mid/side control. It defaults to 100%, which skips processing and is bit-exact stereo passthrough; 0% averages L/R to mono; intermediate values linearly scale the side signal. Mono and unsupported channel layouts pass unchanged. The fixed DSP state is 4 B; no audio buffer, processing allocation, or fixed sample latency is added. The browser UI stores its setting for the active session only; the app has no general preset persistence. The Windows WASAPI host accepts startup-only `--prime-rig-width 0..100` and applies it before the limiter. The full project range and midpoint law are project choices between the manual's endpoint examples, not asserted HeadRush limits or settings. These are not Prime DSP estimates.

`make -s bench-prime-rig-width` on an AMD Ryzen 9 5950X GCC Release build, at 48 kHz stereo/128 frames (2.666667 ms callback budget), uses 64 independent callback buffers per timed batch and three 10,000-batch rounds per profile. Median-of-rounds p95 batch-mean process cost is 0.00187 µs (0.00007% of budget) at the exact no-op 100% setting, 0.05531 µs (0.00207%) at 50%, and 0.03062 µs (0.00115%) at 0%. The 50% p99/p99.9 batch means are 0.08533/0.16562 µs; the 0% p99/p99.9 values are 0.03064/0.11266 µs. No 64-call batch mean exceeded one callback budget. These sub-microsecond figures are throughput measurements averaged over 64 calls, not individual-callback worst-case bounds or device estimates. Native tests verify zero processing allocations; 100% adds zero operations per frame, while active stereo width uses scalar mid/side arithmetic. HeadRush does not publish comparable DSP values.

`make -s test-prime-rig-width`, `make -s web-test-prime-rig-width`, `make -s test-windows-prime-rig-width`, and `make -s windows-cross-build` pass. The browser test uses local prerecorded Guitar-TECHS DI at 48 kHz stereo; the audio file is dual-mono, so the browser Play path verifies the 0% mono endpoint and acknowledged UI/worklet reset but cannot demonstrate width change on stereo program material. Synthetic native/WASM tests verify exact 100% passthrough, linear 50%, and mono 0%. Physical headphone/output routing, listening, installed firmware, and sustained Android/Linux/Windows device timing remain manual or unknown.

Sources: [Prime User Guide v4.1.0, §4.3.3 (printed p. 20)](https://cdn.inmusicbrands.com/Software/SGEE/HeadRush%20Prime%20-%20User%20Guide%20-%20v4.1.0.pdf#page=19) · [Prime Downloads](https://www.headrushfx.com/downloads) · [Prime firmware notes v5.2.0](https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf).

## Fractal FM9-family Random Filter LFO — processor and callback profile (2026-12-15)

The November 2026 Blocks Guide describes Filter LFO waveform selection and sample-and-hold-like Quantize (printed p. 45 / PDF p. 46); its shared waveform chart lists Random and states that phase has no effect on Random (printed p. 111 / PDF p. 112). It publishes no Filter Random distribution/cadence, quantizer range/default/mapping, DSP-meter value, or latency. The Downloads page currently describes the linked guide as Axe-Fx III/FM3 material and lists firmware v12.0 for FM9 Original/Turbo without naming Mark II Turbo separately. Exact applicability and installed firmware are unknown.

The project uses the existing Filters & wah Stereo Filter at ID 96. Its deterministic Random value is held per LFO cycle; Sine remains the default shape and the LFO is disabled by default. Quantize is Off by default with a project-authored range of 2–32; its existing mapping is `floor(clamp(position, 0, 1) × (steps−1)) / (steps−1)`. Random plus quantization constrains the held cutoff positions. No picker membership, delay buffer, fixed latency, state memory, or processing allocation is added. Native and portable Windows test paths report 39,264 B effect state.

Three sequential Release runs used an AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame callbacks (2.666667 ms budget), 3,000 warm-up and 20,000 measured callbacks per profile. The host load average was approximately 26–30 during the run sequence; these desktop figures are preliminary and are not Fractal DSP-meter readings.

| Low-pass profile (180 Hz–14 kHz, 10 Hz LFO where enabled) | Median p95 callback budget | Across-run p95 range | State | Deadline misses |
|---|---:|---:|---:|---:|
| Static reference | 0.3866% | 0.3642–0.3987% | 39,264 B | 0/20,000 each run |
| Sine LFO | 0.4406% | 0.4234–0.4594% | 39,264 B | 0/20,000 each run |
| Random, Quantize Off | 0.4271% | 0.3949–0.4305% | 39,264 B | 0/20,000 each run |
| Random, 8 steps | 0.4346% | 0.4238–0.4729% | 39,264 B | 0/20,000 each run |
| Random, 32 steps | 0.4320% | 0.4046–0.4736% | 39,264 B | 0/20,000 each run |

The p95 ranges overlap, so these runs do not establish a reliable incremental CPU cost for Random or Quantize. Native and Windows callback tests report zero processing allocations; the filter adds no buffer or fixed sample latency. These isolated processor-call timings are not whole-chain performance or target-device guarantees. Human listening, physical Windows playback, exact model/firmware applicability, and sustained Android/Linux/Windows timing remain open.

## Fractal FM9-family Filter LFO waveform expansion — processor and callback profile (2026-12-15)

The November 2026 Blocks Guide, printed p. 45 / PDF p. 46, documents Filter LFO Type, Rate, Duty, Tempo, and Quantize and lists the LFO for standard Filter types, All-Pass, and Ladder Filter. Its shared waveform chart, printed p. 111 / PDF p. 112, names Log, Exponential, Trapezoid, and Astable alongside the six shapes already represented by the project. Astable uses its own Beta instead of Duty; the guide publishes no numeric range/default or waveform equation. TabletFX supplies project-authored curves: Log rises logarithmically, Exponential falls exponentially, Trapezoid has fixed 20% edge ramps with Duty distributing the remaining holds, and Astable morphs from a triangle-like shape at Beta 0 to quarter-cycle holds around a smooth rise at Beta 1. Project Beta is 0–1, default 0. Sine remains the default and LFO remains disabled by default. Native implementation is commit `f3271f42`; browser/WASM delivery is commit `5a51411d`.

The focused Windows test now passes all four callback comparisons exactly; all measured profiles use stable 39,272 B state with no measured state change between profiles and zero callback allocations. Every profile recorded zero deadline misses over 20,000 calls. `make -s windows-cross-build` passes all 125/125 MinGW targets, including the Windows host and focused test; this verifies compilation, not physical Windows endpoint playback.

The preliminary single-run benchmark used an AMD Ryzen 9 5950X Release build, 48 kHz stereo, 128-frame callbacks (2.6667 ms budget), 3,000 warm-up calls, and 20,000 measured callbacks per profile. Host load averages were 22.01/18.03/14.32. The six measured loops totaled 0.6570 s (0.0999–0.1341 s per profile), excluding warm-up, sorting, build, and process startup. Percentages are measured whole-Stereo-Filter callback time shares of the 2.6667 ms budget, not Fractal DSP-meter values.

| LFO profile | p50 | p95 | p99 | p99.9 | Max |
|---|---:|---:|---:|---:|---:|
| Sine | 0.1785% | 0.4208% | 0.4755% | 1.1884% | 5.0495% |
| Log | 0.1815% | 0.2850% | 0.3199% | 0.5790% | 4.5571% |
| Exponential | 0.1763% | 0.2903% | 0.3184% | 0.5625% | 5.1305% |
| Trapezoid | 0.1767% | 0.2955% | 0.3221% | 0.6038% | 6.4104% |
| Astable, Beta 0 | 0.1770% | 0.2711% | 0.3128% | 0.5306% | 2.2670% |
| Astable, Beta 1 | 0.1785% | 0.3131% | 0.3252% | 0.5989% | 5.7212% |

This is one preliminary high-load desktop run. The very noisy maxima are wall-clock callback-time shares, not representative per-sample CPU cost. The overlapping profile distributions and maxima do not support a reliable incremental-cost conclusion. The prior recorded state was 39,264 B; the new total is 39,272 B (+8 B) for the Beta parameter, with zero measured memory delta across the six profiles. These measurements are not target-device timing. The current Downloads page lists v12.0 for FM9 Original/Turbo but does not name Mark II Turbo; exact applicability and installed firmware remain unknown. Physical Windows playback and human listening remain manual checks. No Fractal DSP or sound parity is claimed. Sources: [November 2026 Blocks Guide, Filter LFO](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=46); [shared waveform reference](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=112); [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/), checked 2026-12-15.

## XR1 / HeadRush Treble Booster — processor and callback profile (2026-12-15)

The XR1 User Manual V1.1.0 (November 2026) names Treble Booster under Advance
Overdrive and cites Dallas Rangemaster. The HeadRush Prime product page also
lists Treble Booster and its Rangemaster inspiration. The checked sources do
not specify model controls, numeric bounds/defaults, circuit or digital
topology, DSP cost, latency, or installed hardware firmware. These project
measurements are not vendor DSP-meter readings.

Preset recall check (2026-12-28). `make web-test-rig-treble` restored 65% Mix from zero during prerecorded guitar playback at 850 Hz cutoff, +9 dB boost, −4 dB output and 15 ms smoothing. After settling, maximum absolute error against a separate one-pole calculation was below 1.7e-8 on each channel. The audio source and worklet stayed active. The existing processor and its benchmark below are unchanged.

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

Sources: [XR1 Effects List](https://wiki.xrecer.com/docs/effect-list/index.html); [XR1 User Manual revision](https://wiki.xrecer.com/docs/intro/index.html);
[HeadRush Prime product page](https://www.headrushfx.com/products/prime/), checked 2026-12-15.

## Stadium Shuffling Looper — Windows live-processor route (2026-12-15)

The existing project-authored Shuffling Looper is now selectable in the
Windows WASAPI live host. It preallocates the existing four-second stereo loop
before callbacks begin, queues record/finish/play/randomize/stop/clear actions
through one lock-free command slot, and retains the native effect's 96 kHz
runtime ceiling. The host exposes its existing project parameters through
bounded startup options. Defaults remain eight slices, eight sequence steps,
50% shuffle, zero pitch/reverse/repeat probabilities, zero smoothing/drift,
70% loop playback, cuts off, and quantization off at 120 BPM. These are
project-authored settings; the current Stadium manual does not publish most
numeric defaults/ranges or a model parameter table.

The Linux Release regression drives the same portable WASAPI processor with
one second of local prerecorded Guitar-TECHS DI, records a loop, renders sliced
playback, randomizes, stops, replays, and clears. The prepared effect state is
1,537,488 B at 48 kHz stereo, fixed algorithmic latency is zero frames, and
record/playback/transport callbacks allocate zero times. A 128-frame callback
has a 2.667 ms budget. Across three 2,000-callback runs, p95 time was:

| Run | Peak-limiter baseline p95 | Active Shuffling Looper p95 | Increment over baseline | Effect memory | Callback allocations |
|---|---:|---:|---:|---:|---:|
| 1 | 0.600 µs / 0.0225% | 2.070 µs / 0.0776% | 0.0551% | 1,537,488 B | 0 |
| 2 | 0.521 µs / 0.0195% | 4.861 µs / 0.1823% | 0.1628% | 1,537,488 B | 0 |
| 3 | 0.800 µs / 0.0300% | 2.170 µs / 0.0814% | 0.0514% | 1,537,488 B | 0 |

Two runs measured 0.0776–0.0814% of the callback budget at active p95; the
third was a higher 0.1823% outlier. The three-run median is 0.0814% active and
0.0551% incremental p95 budget share. The measurements were taken on an AMD
Ryzen 9 5950X Linux desktop while other desktop services were active (load
average 2.84/3.22/3.97 at 05:36 SGT); treat the result as a callback-cost
estimate, not a stable whole-application CPU percentage. The shared Windows
host and test executable build with MinGW, but no physical Windows endpoint
was available for listening or device-latency measurement. These values are
not Line 6 DSP-meter readings, Stadium hardware timing, or sound parity.

## Fender Tone Master Pro Large Room Room Size — processor and callback budget (REV-22, 2026-12-15)

The exact-model [Tone Master Pro Model Guide v1.1.100 / Rev. A](https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=56), printed p. 54 / PDF p. 56, says higher Large Room Room Size settings lengthen the internal delays and increase perceived room size. It gives no numeric range/default, transfer curve, delay values, topology, DSP, or latency. Current Guide H applicability and installed firmware remain unknown; the current firmware history lists v1.8.87 (2026-11-23) and has no Room Size-specific note.

TabletFX's project-authored 50–100% scale (100% default) multiplies only the selected Small/Large comb-delay lengths; the existing stereo offsets remain unchanged. At 100%, previous timing is preserved. Reconfiguration changes active-tail geometry immediately. The effect keeps the same preallocated delay capacity at 50/75/100%, adds no fixed dry-path latency, and performs no per-sample Room Size calculation or process-time allocation. At 48 kHz stereo, native RoomReverb::memory_bytes() is 117,720 B for all three settings. HeadlessChrome reports 117,480 B for the active WASM effect, 4 B above the previous 117,476 B report; no delay storage was added.

The single Release run used an AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame callbacks (2.6667 ms deadline), 3,000 warm-up and 20,000 measured callbacks/profile. Each percentage is the full Room Reverb processor call as a percentage of one callback deadline:

| Room Size | p50 | p95 | p99 | p99.9 | Max | Deadline misses | Process allocations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 50% | 0.1751% | 0.1781% | 0.3604% | 0.5370% | 2.9768% | 0/20,000 | 0 |
| 75% | 0.1751% | 0.1774% | 0.3630% | 0.5374% | 1.2402% | 0/20,000 | 0 |
| 100% | 0.1751% | 0.1766% | 0.3574% | 0.5629% | 6.0189% | 0/20,000 | 0 |

These are measurements of the whole Room Reverb on this desktop, not Fender's DSP meter, full-chain load, or target-device performance. This was one run; percentile differences do not isolate a stable incremental Room Size CPU cost. The max values include host scheduling outliers and all profiles remained below the callback deadline. The project scale and implementation do not claim Fender settings or sound parity.

## Fractal Multi-Delay Echo Drive — processor callback budget (2026-12-15)

The project-authored Echo Drive runs only on Multi-Delay's wet output. It is disabled by default, uses a stored 6 dB amount (0–24 dB range), ramps edits over 256 frames, and leaves the dry path and feedback history unchanged. It adds 32 B of state, no delay storage, no fixed latency, and no processing allocation. This is not Fractal DSP-meter data or sound parity; the guide only labels a Drive stage in the Quad-Tap flow diagram.

The single initial AMD Ryzen 9 5950X Release run used 48 kHz stereo, 128-frame callbacks (2.6667 ms budget), 3,000 warm-up callbacks, and 20,000 measured callbacks. It used Quad-Tap with 60/80/105/135 ms line times, feedback 0.35/0.30/0.25/0.20, descending line levels, 40% Mix, comparing Drive Off with Drive On at 6 dB. Values below are the Multi-Delay processor call as a share of one callback deadline, not total application CPU:

| Drive | p50 | p95 | p99 | p99.9 | Max | Deadline misses | Process allocations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Off | 0.1440% | 0.2490% | 0.3105% | 0.4583% | 2.3851% | 0/20,000 observed | 0 |
| On, 6 dB | 0.1628% | 0.2734% | 0.3360% | 0.5010% | 4.1397% | 0/20,000 observed | 0 |

The paired On-minus-Off p50/p95/p99 differences were 0.0188/0.0229/0.1047 percentage points. Whole-object effect memory is 1,553,232 B at 48 kHz stereo, +32 B versus the prior Multi-Delay layout; enabling Drive adds no additional storage. This is one run, host-load metadata was not captured, and these percentiles do not establish a stable incremental CPU cost. A controlled low-load repeat remains open. The measurements are project processor-call estimates, not Fractal hardware DSP, target-device timing, or full-chain CPU use.

## Fractal Multi-Delay Kill Dry — processor callback budget (2026-12-15)

Kill Dry defaults Off and changes only the direct-path gain. A 256-frame linear ramp smooths runtime toggles; it adds no fixed signal-path latency, delay buffer, or process allocation. The total 48 kHz stereo Multi-Delay object/state is 1,553,256 B, 24 B above the prior Echo Drive layout. Setting Kill Dry On adds no additional storage. This is project-authored behavior; it does not claim Fractal DSP or mix-law parity.

One AMD Ryzen 9 5950X Release run compared the default path with Kill Dry On in Quad-Tap, using 48 kHz stereo, 128-frame callbacks (2.6667 ms budget), 3,000 warm-up callbacks, and 20,000 measured callbacks. Times below are the Multi-Delay processor call as a share of one callback deadline, not total application CPU:

| Mode | p50 | p95 | p99 | p99.9 | Max | Deadline misses | Process allocations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Kill Dry Off | 0.1474% | 0.1751% | 0.3146% | 0.5051% | 3.8806% | 0/20,000 observed | 0 |
| Kill Dry On | 0.1481% | 0.1774% | 0.3083% | 0.5423% | 3.8393% | 0/20,000 observed | 0 |

Paired On-minus-Off p50/p95/p99 differences are 0.0007/0.0023/0.1399 percentage points. The p99 tail differs substantially while p50/p95 increments are small; host-load metadata was not recorded, so this single run does not establish a stable incremental CPU cost. The browser Play/capture test with local prerecorded 48 kHz stereo Guitar-TECHS DI measured pre-echo RMS 0.0256079 Off and 0 On after the transition ramp, with wet-return RMS 0.0268681. The measurement confirms the path behavior, not Fractal hardware DSP, target-device timing, or whole-chain CPU use.

## ToneGrid 13-slot real-time chain capacity (2026-12-16)

The fixed `RealtimeEffectChain` capacity now matches ToneGrid's documented 13-slot board size. This changes graph capacity only: it adds no effect DSP and does not provide ToneGrid's named NAM captures, model loading, slot assignments, or saved preset flow. Stage ownership and chain construction remain off the callback; the audio chain still uses one float32 stream with no per-effect PCM, ADC, or DAC conversion. Native tests add and process all 13 stages, reject a 14th, confirm zero callback allocations, and exercise 256-frame enable/bypass fades without silent samples or excessive adjacent-sample changes.

`make -s bench-realtime-graph-switcher` measures 13 lightweight gain stages per graph on an AMD Ryzen 9 5950X, Release, 48 kHz stereo, 128 frames (2.6667 ms budget), with 2,000 warm-up and 20,000 measured callbacks. p50/p95/p99/p99.9/max callback-budget use is 0.0195/0.0431/0.0473/0.3439/1.7843% for steady processing, 0.0431/0.0836/0.0979/0.2786/0.8483% during graph crossfade, and 0.0469/0.0983/0.1118/0.3360/0.9128% during the 512-frame tail drain; all profiles report 0/20,000 deadline misses. One fixed chain object is 1,064 B (400 B above its prior eight-stage size); the graph switcher is 120 B, and three 128-frame stereo float workspaces total 3,072 B. The benchmark's two toy graphs use 416 B of processor objects. Host load averaged 10.01/10.32/10.35 before and 9.72/10.21/10.31 after the run, so the timings are preliminary. This measures graph wrapper overhead with simple gain stages, not 13 production effects or target-device performance; repeat under a quieter host load.

## ToneGrid NAM Windows live route — processor budget and memory (2026-12-16)

The portable Windows-host processor accepts a user-supplied local A2 `.nam` model via `--effect nam-amp --nam-model PATH`. It validates the model against the 48 kHz runtime and loads, resets, and prewarms it on the host thread before publishing the processor as ready. Because the current WASAPI backend starts its endpoint before the host learns the runtime format, callbacks during model preparation pass input through as float32 rather than producing silence. The backend decodes endpoint PCM once at capture and encodes final float output once at render; every processor and effect stage between those boundaries uses float32, with channel-layout mapping remaining float-only. Once ready, a 256-frame wet-difference correction transitions to the prepared graph. The Windows host toggles NAM with B; its lock-free request uses the chain's 256-frame transition. Bypass still advances the recurrent model to preserve warm state for re-enable, so model CPU continues while bypassed. Preset replacement remains a separate unsolved graph-switching feature.

`make -s bench-wasapi-nam-model-route` used an AMD Ryzen 9 5950X, CMake Release, the local NeuralAmpModelerCore A2 example and prerecorded Guitar-TECHS stereo DI, 48 kHz stereo, 128-frame callbacks (2.666667 ms budget), 1,000 warm-up and 5,000 measured callbacks. It times the portable processor callback with float32 buffers; it does not time endpoint PCM conversion, actual WASAPI scheduling, or physical-device playback.

| Route | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
|---|---:|---:|---:|---:|---:|---:|
| Peak Limiter baseline | 0.0330% | 0.0413% | 0.0529% | 0.2468% | 0.9657% | 0/5,000 |
| NAM model route | 5.1767% | 6.4333% | 9.0449% | 31.9640% | 53.7615% | 0/5,000 |

The NAM route took 18.418 ms to prepare and prewarm. The prepared model reports 58,180 B for its wrapper, model payload, and scratch lower bound. Known route memory adds the 11,352 B processor object, 315,728 B pre-pedal stage, and 1,888 B output EQ, for 387,148 B total known lower-bound storage. Process RSS rose 3,031,040 B during route preparation; this includes process-wide allocations and is not an exact per-model measure. NAM Core activation/history storage and allocator overhead are not exposed. The route adds zero algorithmic latency samples, and the callback test reports zero process allocations. The observed p99.9/max spikes remain below the block deadline in this single preliminary run; repeat on a quieter host. MinGW cross-compilation validates Windows source compatibility, not Windows execution, endpoint continuity, or device timing.

## ToneGrid NAM per-model input compensation (2026-12-16)

The pinned [ToneGrid input-compensation source](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/NamInputCompensation.h) distinguishes its optional per-model listening trim from interface calibration and metadata-derived post-model normalization. Multifx implements a neutral 0 dB default and a bounded −24…+24 dB pre-inference multiplier. It uses the already allocated mono input scratch, adds 8 B to the known wrapper lower bound (58,180→58,188 B), keeps scratch at 1,024 B, performs no callback allocation, preserves dry bypass exactly, and adds zero fixed latency. Windows exposes the launch-time value as `--nam-input-compensation-db`; native preset v3 also stores it as a NAM stage parameter and supports a scene override, and the Windows preset host can edit and save it with Save As. Browser/WASM NAM editing is not implemented. This is project behavior, not dBu calibration or a ToneGrid implementation claim.

The benchmark used the local NeuralAmpModelerCore A2 SlimmableContainer model and prerecorded 48 kHz stereo Guitar-TECHS DI on an AMD Ryzen 9 5950X Release build, with 128-frame callbacks (2.666667 ms deadline), 1,000 warm-up and 5,000 measured callbacks. Separate 0 dB and +6 dB process runs returned:

| Input compensation | p50 | p95 | p99 | p99.9 | Max | Deadline misses | Known model lower bound |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0 dB | 5.6661% | 17.9116% | 24.1034% | 38.2076% | 41.2275% | 0/5,000 | 58,188 B |
| +6 dB | 13.2004% | 25.9350% | 36.0190% | 38.4787% | 39.3686% | 0/5,000 | 58,188 B |

Host-load metadata was not recorded; the separate runs were noisy, and input amplitude can select a different SlimmableContainer submodel. The table measures the complete NAM call, not the isolated compensation multiply; it does not support an incremental CPU claim. Peak RSS rose 3,641,344 B during the +6 dB process run, including Core/runtime overhead and unrelated process allocation. Repeat paired measurements under a controlled load before making device-performance claims. No physical Windows audio device was used.

The follow-up portable Windows-route run on the same Ryzen 9 5950X used the default 0 dB setting and the same local model/guitar fixture. It reported p50/p95/p99/p99.9/max callback-budget use of 5.8869/9.7735/12.1132/16.2661/52.7058%, with 0/5,000 misses. Route preparation took 21.906 ms; the processor object is 11,360 B, the NAM lower bound is 58,188 B, and the known route lower bound is 387,164 B. Process RSS rose 2,981,888 B during preparation; this is process-wide, not exact model memory. Host load averages rose from 30.25/26.80/20.12 before to 35.48/28.76/21.17 after, so these timings are noisy and preliminary. The route remains zero-allocation in focused callback tests and adds no algorithmic latency; no physical Windows endpoint was used.

### Follow-up native NAM compensation benchmark (2026-12-18)

The updated runtime was measured again on the AMD Ryzen 9 5950X Release build using the local A2 SlimmableContainer model, prerecorded 48 kHz stereo Guitar-TECHS DI, 128-frame callbacks (2.6667 ms budget), 1,000 warm-up blocks, and 5,000 measured blocks per process:

| Input compensation | p50 | p95 | p99 | p99.9 | Maximum | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 dB | 5.7628% | 6.4824% | 10.1425% | 10.7351% | 10.9571% | 0/5,000 |
| +6 dB | 5.7392% | 6.6497% | 8.3743% | 9.9160% | 10.5734% | 0/5,000 |

Both runs report a 58,204 B model-memory lower bound (56,068 B model-weight payload, 1,024 B scratch, and wrapper/control state) and 0.1501–0.1529 ms mean callback duration. The prior runtime lower bound was 58,188 B; the dynamic lock-free control and ramp fields account for the 16 B increase. Host load was not recorded and the separate runs vary, so these whole-NAM timings do not isolate the compensation multiply. The changed control path adds no extra buffer and the native tests still report zero process allocations.

The updated portable WASAPI route benchmark on the same CPU/fixture measured p50/p95/p99/p99.9/max callback use of 4.826738/6.481650/8.927475/10.505513/12.489375%, with 0/5,000 misses. It prepared in 15.224 ms; the processor object is 11,368 B, the NAM lower bound 58,204 B, and the known route lower bound 387,188 B. Process RSS rose 3,035,136 B, which includes Core/runtime overhead. Host load was not captured. `make -s test-wasapi-nam-model-route` and the 141-step MinGW cross-build pass; no physical Windows endpoint was used.

## Browser NAM input compensation (2026-12-18)

HeadlessChrome 151 used the local vendored A2 model (665,758 B) and prerecorded 48 kHz stereo Guitar-TECHS DI (48,000 frames). The browser imports a base compensation of +6 dB, a scene override of −6 dB, and an inherited +6 dB scene; live control changes to +9 dB during playback and ramps over 256 model-input frames without a silent audible block or Worklet restart. The smoke test restores the control to neutral before exit. The browser preset importer rejects compensation outside −24…+24 dB, unsupported stage placement, and extra NAM assets before applying state.

| Measurement | Result |
| --- | ---: |
| Live NAM callback budget use during the compensation run, p50 / p95 / p99 / max | 37.5% / 37.5% / 37.5% / 37.5% |
| Output RMS difference from the neutral run after the +9 dB target | 0.06947 |
| Model memory lower bound | 57,908 B |
| Existing WASM chain memory | 103,727,024 B |
| WASM linear memory | 120,848,384 B |
| Additional chain-sized audio buffers for compensation | 0 B |
| Added fixed latency / DSP stages | 0 frames / 0 stages |

The callback clock falls back to a coarse 1 ms timer, so these percentages describe the whole NAM callback, not the isolated compensation multiply; this run's 37.5% readings are timer-quantized and do not establish device deadline safety. The parameter adds one multiply per mono NAM input sample at a stable non-neutral value; 0 dB keeps the copy-only path. A control update ramps its coefficient for 256 input samples (5.33 ms at 48 kHz, not signal delay). The gain target uses lock-free 32-bit atomics, and an update performs no allocation or model reset. Memory remains identical before and after the live change. The browser-local IndexedDB library now round-trips a validated exact-hash NAM preset's base and scene compensation. Its regression uses an 8-byte test model; save/open/restore wall times near 10.4/10.4/10.4 ms measure UI/storage work, not NAM DSP or production model-load time. Opt-in sidecar persistence adds 0% DSP callback load, 0 audio buffers, and no sample-format conversion. Incremental DSP CPU, target-device timing, physical audio playback, and production browser scheduling safety remain unverified.

## Native preset graph runtime — CPU and overlap memory (2026-12-16)

At the initial 2026-12-16 checkpoint, the native runtime accepted only version 1 CleanBoost and Standard Delay stages. It has since added Grunt Boost, Compressor, Dattorro Reverb, Envelope Wah, Guitar Graphic EQ, and one optional user-supplied NAM stage, with up to 13 serial stages total. IDs, parameters, bounds, defaults, scenes, layouts, assets, controllers, tempo, quality, and tail windows remain validated; unsupported requests preserve the active graph. Replacement graphs and workspaces are prepared off callback, crossfaded over 256 frames, and reclaimed on the control thread. The graph remains a constrained preset subset, not an arbitrary graph editor or complete cross-platform preset UI. Input endpoint samples are decoded to float32 once, all effects share that float32 path, and final samples are encoded once at output; there is no per-effect PCM/device-format conversion.

A single AMD Ryzen 9 5950X Linux Release run after the repeated-tail bound regression fix used the local prerecorded Guitar-TECHS DI graph, 48 kHz stereo, 128-frame callbacks (2.6667 ms budget), 5,000 warm-up callbacks, and 100,000 steady-state callbacks. The benchmark reports the whole graph callback as a share of one callback budget, not an audio-device DSP meter or whole-application CPU:

| Phase | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| One graph | 0.1073% | 0.1343% | 0.2231% | 0.3874% | 1.8919% | 0/100,000 |
| 256-frame crossfade | 0.2258% | 0.4204% | 0.6199% | 1.1355% | 1.1355% | 0/196 |
| Delay-tail drain | 0.2288% | 0.2869% | 0.4692% | 0.6728% | 4.0520% | 0/99,804 |

The measured graph uses 139,854 B with one graph. Peak overlap was 334,004 B total: the active graph reported 136,550 B, the retained graph 194,150 B, and the three stereo workspaces 3,072 B; allocator metadata and the fixture buffer are excluded. This run completed 102 graph switches. Host-load metadata was not captured for this run; an earlier run had 12.02/11.01/13.89 before and 15.20/11.82/14.10 after. These are preliminary desktop timings despite zero measured deadline misses; they do not predict heavier production chains or target-device performance.

### Maximum-capacity graph handoff (2026-12-17)

The Release regression and benchmark use the local prerecorded 48 kHz stereo Guitar-TECHS DI. Each graph fills all 13 serial slots with supported Clean Boost, project-authored Grunt Boost, Compressor, Delay, Dattorro Reverb, Envelope Wah, and Guitar Graphic EQ stages; repeated effect types are allowed. The test switches between two full graphs, then bypasses and re-enables a Dattorro stage through scenes. Native runtime, the portable WASAPI float32 adapter, and the Linux JACK planar-float32 bridge each verify audible active-input blocks, finite output, a maximum adjacent-sample step below 0.75, zero callback allocations, and off-callback graph reclamation. Every handoff uses the existing 256-frame transition. This acceptance profile excludes NAM from the 13-stage graph; NAM's separate route has its own benchmark.

On an AMD Ryzen 9 5950X Linux Release build (GCC 13.3), 48 kHz stereo/128 frames (2.6667 ms callback budget), with 5,000 warm-up and 100,000 measured callbacks, the no-NAM 13-stage graph measured:

| Phase | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| One 13-stage graph | 2.55908% | 4.43486% | 5.50928% | 14.52980% | 106.97300% | 1/100,000 |
| 256-frame graph crossfade | 5.19015% | 6.26419% | 7.53435% | 9.26914% | 9.26914% | 0/304 |
| Tail drain with both graphs active | 5.16277% | 6.30278% | 8.13023% | 10.97580% | 39.81030% | 0/99,696 |

One graph reports 475,294 B. Peak overlap reports 953,892 B total, with 475,294 B in each graph and 3,072 B of three stereo workspaces; allocator metadata, the fixture buffer, and optional NAM Core activation storage are excluded. The benchmark completed 159 graph switches. The host load average sampled after the run was 8.56/10.27/11.30; there were other local background jobs, so treat the isolated 1/100,000 steady-state deadline miss and high maximum as a loaded-host outlier to recheck under quieter conditions. The median and p95 leave substantial callback budget, and the tested crossfade/tail profiles had no deadline misses. These are software callback estimates, not physical Windows/Linux device measurements or a whole-system CPU meter.

### Nine NAM slots in the native 13-stage graph (2026-12-18)

The graph accepts nine NAM stage slots and four pedal slots in one 13-stage preset. Every resolved base preset or scene is limited to one enabled NAM inference engine; disabled NAM slots construct only a small no-op stage and do not load weights. Selecting a slot builds and prewarms its replacement on the control thread while the current graph continues, then reuses the existing 256-frame boundary crossfade. Both the outgoing and incoming NAM engines run during that short fade. Invalid two-engine scenes and ten-slot graphs reject before active state changes. Native, portable WASAPI/Windows, Android Float32 boundary, and Linux JACK bridge regressions use the repository-local A2 file and prerecorded Guitar-TECHS DI. They cover finite audible output, every native/Linux NAM-slot scene, the shared Windows/Android callback handoff, bounded adjacent-sample steps, zero callback allocations, and off-callback graph retirement. The Android Float32 route uses direct endpoint buffers with a 0 B format-conversion workspace; the existing PCM16 bridge tests retain conversion at its input and output boundaries.

The Linux Release profile on AMD Ryzen 9 5950X uses A2.nam and local 48 kHz stereo Guitar-TECHS DI, with 5,000 warm-up and 100,000 measured 128-frame callbacks (2.66667 ms budget). Both compared graphs enable the same four pedal stages; all nine NAM slots reference the same local A2 fixture, and only one is active. This isolates disabled-slot overhead rather than comparing different model weights:

| Graph/profile | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| One NAM + four pedals, five stages | 5.13390% | 6.76744% | 8.74676% | 11.92790% | 84.55690% | 0/100,000 |
| Nine NAM slots + four pedals, 13 stages | 5.26815% | 7.62060% | 9.40039% | 11.89490% | 66.19870% | 0/100,000 |
| 256-frame NAM-to-NAM scene crossfade | 11.35270% | 14.95170% | 17.16910% | 20.34960% | 20.34960% | 0/200 |

The nine-slot graph adds 0.85316 percentage points at steady p95 on this host. Eight disabled slots add 64 B reported graph memory (64,633 B for one model slot versus 64,697 B for nine), with no extra audio buffer or endpoint conversion. The 200 crossfade callbacks peak at 20.34960% of the block budget; the queued active/pending graph pair reports 126,092 B. This runtime counter is a lower bound: allocator metadata and NeuralAmpModelerCore activation/history buffers are excluded. Control-thread graph preparation takes 14.4157/17.9301/19.206 ms p50/p95/max; audio continues on the prior graph during this work. The measurements are preliminary desktop processor-call results, not a target-device guarantee. The crossfade intentionally overlaps two model engines; lower-powered devices may need a different bounded transition policy. Full browser/WASM preset graph and nine distinct user-supplied model files are not covered by this fixture.

The shared graph remains Float32 from input through all effect stages. WASAPI decodes capture PCM once and encodes final render PCM once; Linux JACK receives planar Float32 and the bridge only interleaves/deinterleaves floating-point samples. The audio hardware performs ADC/DAC at its physical endpoints; no per-effect ADC/DAC or PCM conversion is present.

### ToneGrid-inspired bounded multi-active NAM scenes (2026-12-21)

ToneGrid's pinned pedalboard topology gives nine NAM positions independent capture selection and processes enabled positions serially. Multifx now permits up to four enabled NAM stages in a resolved native base preset or scene while retaining all nine slots. Five or more active engines reject during off-callback graph preparation before the active graph changes. Model inference stays serial in one shared Float32 graph. During an existing 256-frame graph handoff, the old and new graphs both run, so a four-engine scene briefly executes eight NAM instances. The shared native runtime covers the Linux/JACK graph and the Windows/WASAPI preset host. This does not add per-effect PCM conversion or software ADC/DAC. Browser/WASM remains at one local NAM stage and is not claimed as multi-model parity; Android still has no integrated preset application route.

The benchmark used the local prerecorded 48 kHz stereo Guitar-TECHS DI and the repository-local full A2 model, with the same A2 file loaded independently into each active slot. The Linux Release host was an AMD Ryzen 9 5950X; callbacks were stereo, 128 frames (2.66667 ms budget), with 5,000 warm-up callbacks followed by 20,000 measured callbacks for each steady profile. Each transition profile measured 12 repeated 256-frame switches (24 callback samples). The first run began with host load averages 11.62/9.81/8.61; the repeat began at 8.21/10.68/9.61. These are desktop callback-time measurements under background load, not a whole-system CPU percentage or a target-device guarantee.

| Active NAM stages per graph | Steady p95 run 1 | Steady p99.9 run 1 | Steady max run 1 | Misses run 1 | Steady p95 run 2 | Steady p99.9 run 2 | Steady max run 2 | Misses run 2 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 6.36653% | 10.4001% | 29.2928% | 0/20,000 | 6.34106% | 9.63439% | 11.6144% | 0/20,000 |
| 2 | 19.2103% | 104.806% | 334.337% | 26/20,000 | 13.0279% | 19.3865% | 41.7229% | 0/20,000 |
| 4 | 26.0535% | 40.6125% | 59.1325% | 0/20,000 | 25.0867% | 36.8042% | 46.9989% | 0/20,000 |

| Active NAM stages per graph | Crossfade p95 / max run 1 | Misses run 1 | Crossfade p95 / max run 2 | Misses run 2 |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 10.8022% / 10.9098% | 0/24 | 11.2492% / 11.2882% | 0/24 |
| 2 | 42.8727% / 44.0708% | 0/24 | 23.6047% / 23.6961% | 0/24 |
| 4 | 49.4522% / 55.0376% | 0/24 | 48.8691% / 56.9888% | 0/24 |

One pre-cap nine-active diagnostic run measured 77.5922% steady p95, 222.215% p99.9, and 800.846% maximum with 212/20,000 missed callbacks. Its 24 crossfade callbacks measured 112.417% p95 and 125.528% maximum, with 21 misses. That result exceeds the callback budget often enough to reject nine active engines for now. The two-active steady profile also had one noisy run with 26 misses and one clean repeat; this variability is why the four-engine cap is a measured desktop limit, not a universal safety claim. The four-active profiles had zero misses across both 20,000-callback runs and both 24-callback transition runs.

| Active NAM stages per graph | Steady known-memory lower bound | Peak old/new graph-pair lower bound | Control-thread preparation p95, repeat |
| ---: | ---: | ---: | ---: |
| 1 | 71,995 B | 140,548 B | 14.2492 ms |
| 2 | 131,103 B | 258,764 B | 29.2111 ms |
| 4 | 249,319 B | 495,196 B | 65.0574 ms |
| 9 (diagnostic only) | 544,859 B | 1,086,276 B | 135.047 ms (first run) |

These graph-memory figures include each model's exposed wrapper, scratch, weights, and existing graph workspaces. They exclude allocator metadata and NeuralAmpModelerCore activation/history storage. Four active models use eight inference instances only during the existing fade; the preparation time is control-thread work while the current graph remains active. Native local-DI regressions verify two- and four-active scene changes stay audible, finite, allocation-free in callbacks, and retire old graphs off callback; a five-active request is rejected without changing playback. MinGW/Wine verifies the Windows host path, but physical Windows audio, distinct capture-model load, quiet-host repeats, low-power hardware, browser multi-model loading, and human listening remain open.

### WASAPI preset-graph callback adapter (2026-12-16)

The portable callback adapter attaches the supported native preset graph to WASAPI's 48 kHz float32 callback. During off-callback graph setup it continues dry float passthrough. A replacement graph is prepared on the control thread, accepted at a callback block boundary, and crossfaded for 256 frames. Native synthetic 440 Hz tests verify preset and CleanBoost on/off changes produce no silent blocks, stay below a 0.04 full-scale adjacent-sample bound at 12 dB boost, and allocate nothing in callback processing. They also verify an oversized host block is dry-through and reported as an error. The 100-switch guitar-DI benchmark checks each block remains audible when its input contains signal. Failed graph processing falls back to a float dry channel map and records the callback error.

The adapter keeps input and output sample-format conversion at the WASAPI endpoint: supported PCM is decoded once into float32 on capture, and the final float32 output is encoded once at render. Effects operate only on that float stream. A mono/stereo layout map is applied once on graph entry or exit only when that side differs from the graph; a matching side directly reuses the endpoint float buffer. The channel map adds no algorithmic latency. This is not another ADC or DAC; those conversions occur once in the audio interface at capture and render. The fixed 48 kHz graph is resampled only at a mismatched device boundary.

On AMD Ryzen 9 5950X, GCC Release, with the local prerecorded 48 kHz stereo Guitar-TECHS DI, a CleanBoost+Delay graph, 128-frame callbacks (2.667 ms budget), 5,000 warm-up and 100,000 measured callbacks, the entire portable route reported:

| Route | p50 | p95 | p99 | p99.9 | Max | Deadline misses | Route-owned bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Stereo input → stereo graph → stereo output | 0.1065% | 0.1084% | 0.2078% | 0.3488% | 0.9068% | 0/100,000 | 139,934 B |
| Mono input → stereo graph → stereo output | 0.1088% | 0.1110% | 0.2291% | 0.3510% | 1.4907% | 0/100,000 | 140,958 B |
| Stereo input → stereo graph → mono output | 0.1084% | 0.1106% | 0.2367% | 0.3593% | 6.0347% | 0/100,000 | 140,958 B |

Matching stereo routing owns 80 B more than the graph runtime wrapper and needs no extra channel scratch. Each mismatched side adds exactly 1,024 B of bounded scratch. On a prepared one-stage CleanBoost graph, 100 repeated effect on/off switches (200 fade callbacks) use 0.0154/0.0161/0.0169/0.0233/0.0233% p50/p95/p99/p99.9/max of the 2.667 ms budget, with 0/200 misses and 6,050 B peak graph-pair/route memory (allocator metadata excluded). Percentages describe the software callback, not whole-device/system CPU; endpoint buffers, physical WASAPI scheduling and actual device latency are excluded. The latest route run has no deadline misses, but lacks host-load metadata and is a single desktop measurement, not a Windows-device or Android/Linux guarantee. The adapter is wired into the Windows console preset host described below; browser/WASM preset loading remains open.

### Windows console preset host (2026-12-16)

`tabletfx_windows_preset_host.exe` loads 1–16 local versioned preset JSON files
using repeated `--preset` arguments, with an optional `--scene` for the first
preset. Its console controls select another loaded preset, the base or numbered
scene, and an effect stage to toggle. A replacement is prepared on the control
thread, retains the outgoing enabled delay path under the bounded tail policy,
crossfades at the callback boundary over 256 frames, and retires old graph state
off callback. Startup stays dry-through while the first graph is prepared.
Stage-toggle changes are transient for the current session; the host does not
write modified presets back to disk. The graph runtime currently accepts only
CleanBoost and Standard Delay stages.

MinGW builds the console host with static GCC and C++ runtime linkage so it does
not depend on adjacent `libgcc_s_seh-1.dll` or `libstdc++-6.dll` files. The
automated Wine smoke target checks the self-contained executable, help output,
unknown/missing arguments, and a missing preset path; it does not open a WASAPI
device. The existing native callback tests verify 256-frame continuity and zero
callback allocations, and the prior Guitar-TECHS benchmark remains the source
of callback CPU/scratch-memory figures above. No physical Windows playback or
host process RSS measurement is available. Endpoint PCM is still decoded once
at capture and encoded once at render; the host and graph add no per-effect
format conversion, ADC, or DAC stage.

## Standalone Dattorro Room/Plate/Large core (2026-12-17)

This independent C++ core implements the shared Dattorro-style Room/Plate/Large
topology, with Spring kept separate. Delay storage is allocated during
construction; `process()` performs no allocations. At 48 kHz stereo, it reports
165,296 B including the ring storage, has zero fixed dry latency, and its
default 12 ms wet predelay produces a first wet sample at frame 1,005 (20.938
ms). With zero predelay, the earliest measured wet response is near frame 429;
12 ms adds 576 frames. These latency figures describe the standalone processor,
not a host device path.

On a Ryzen 9 5950X with 32 logical CPUs and load average 7.15/6.83/6.95, the
48 kHz stereo/128-frame benchmark measured Room/Plate/Large C++ p50 of
23.50–23.73 µs and p95 of 29.49–37.12 µs, or 0.88–0.89% and 1.11–1.39% of a
2.667 ms callback budget. Max samples were 203–466 µs; all modes had 0/20,000
deadline misses and zero callback allocations. This was a short desktop run
(5.229 s for the paired C++/Goose comparison) under moderate load, not a
target-device guarantee.

The locally compiled Goose v2026.5 reference produced output within the
benchmark's 1e-4 tolerance, used 164,984 B, and had zero callback allocations
and deadline misses. Its p50 was 42.04–42.29 µs and p95 52.69–65.18 µs
(1.58–1.59% and 1.98–2.44% of the same deadline), about 1.8× slower at p50.
C++ is the production implementation.

The native version-1 preset graph now accepts `dattorro-reverb` stages with a
typed `room`/`plate`/`large` mode and bounded time, pre-delay, color, and mix
parameters. Prepared graphs are constructed off callback and handed off over
256 frames. Windows and Linux host tail policies sum enabled serial Delay
leads and Dattorro decay/pre-delay bounds (Large uses 1.2× time), then add a
quiet window and 256-frame final ramp. The quiet window does not wait for the
full reverb estimate, allowing genuine silence to retire early. Runtime tests
reject a one-frame-short bound and accept 249,857 frames for the tested serial
Large/Room configuration; the host/runtime float-rounding regression verifies
the 14,705-frame Dattorro and 16,208-frame Delay minima at 48 kHz and 44.1 kHz
respectively. Dattorro graph memory includes its 165,296 B native processor
state, and the handoff/drain path allocates nothing in callbacks. Focused
native, Linux JACK host, Windows preset-host cross-build/CLI smoke, and shared
WASAPI/Android float-boundary tests pass. These are portable tests, not physical
endpoint playback. The categorized browser/WASM Reverb picker and controls now
include Dattorro. HeadlessChrome 151 Play/capture on local 48 kHz Guitar-TECHS
stereo DI verifies Room/Plate/Large controls, preparation of all 32 lazy
optional effects in 8 ms before playback, and 256-frame bypass/re-enable ramps.
Four 128-frame blocks on each side of each boundary remain audible; maximum
adjacent steps are 0.005371 and 0.002718, below the 0.05 threshold. The 165,004
B effect state, 102,859,220 B chain, and 120,848,384 B WASM memory remain stable
through parameter and switch operations. Browser scene/native-v2 persistence
of Dattorro mode and parameters remains open. Chrome's 1 ms worklet timer
reported 1.17% average and a coarse 37.5% peak outlier, so native processor
measurements are more useful for budget estimates. A repeat 48 kHz stereo
native run measured 1.08–1.19% p95 callback use while active, and 1.51–3.14%
after a 12-second bypass tail decay; all modes had zero callback allocations
and deadline misses. Bypassed processing continues the tank to preserve tails.
These short desktop processor-call runs are not target-device guarantees. The
core and graph process float32; Windows decodes endpoint PCM at capture and
encodes once at render, while browser audio uses AudioWorklet Float32. No effect
performs an ADC/DAC or PCM-format conversion between stages.

## ToneGrid-style post-chain modulation, delay, and Dattorro output reverb (2026-12-18)

The native preset graph has separate default-off modulation (Chorus, Tremolo,
Phaser, or Flanger), digital delay, and output-reverb routes for Dattorro
Room/Plate/Large or project-authored Spring. The
new Dattorro output route is distinct from the serial preset-stage Dattorro
effect. All three prepare outside the audio callback and add no picker stage.
Existing in-chain Chorus/Flanger/Phaser keep their 8 Hz free-rate ceiling; only
the separate output modulation route uses the source-referenced 10 Hz ceiling.
Output depth is mapped to existing algorithm-specific controls and a linear
per-effect Level follows the selected modulator. Processing order is modulation,
delay, then Dattorro reverb. Native preset schema v5 introduced Spring while
retaining the v4 output settings; native v1–v4 preserve prior values and migrate
Spring disabled. Browser scene/share schema v12 and the native-v5 importer
introduced the separate Spring route; browser v1–v11 preserve prior settings
and reject Spring. Current formats are native v6 and browser scene v13, which
add the separate Stereo Spread route described below. Spring reuses the
project's independently authored processor and does not claim ToneGrid or
AELAPSE code, DSP, settings, topology, or sound parity. The pinned source applies
Tone Tilt per NAM pedal and implements Stereo Spread as a separate output node;
the standalone ADT output route and per-NAM Tone Tilt are implemented, while
Android full-graph integration remains open.

The benchmark used an AMD Ryzen 9 5950X (32 logical CPUs), GCC 13.3.0, CMake
Release, 48 kHz stereo, 128-frame callbacks (2.6667 ms budget), 2,000 warm-up
and 20,000 measured calls per route, using the local prerecorded Guitar-TECHS
stereo DI. Percentages are the output processor call alone; they exclude the
rest of the graph, crossfade, scheduler, and device I/O. Host load averages were
not recorded, and timing spread makes this single-run data preliminary.

| Route | State bytes | Average | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Disabled | 144 | 0.00099% | 0.00113% | 0.00113% | 0.00113% | 0.00225% | 0.01388% | 0/20,000 |
| Chorus | 35,056 | 0.10681% | 0.10425% | 0.10537% | 0.18338% | 0.39675% | 1.43029% | 0/20,000 |
| Tremolo | 304 | 0.07208% | 0.07125% | 0.07237% | 0.07463% | 0.32475% | 1.51691% | 0/20,000 |
| Phaser | 504 | 0.08562% | 0.08366% | 0.08475% | 0.12713% | 0.35700% | 1.58404% | 0/20,000 |
| Flanger | 5,048 | 0.07755% | 0.07538% | 0.07650% | 0.12375% | 0.33416% | 2.22566% | 0/20,000 |
| Digital Delay | 768,976 | 0.12755% | 0.12300% | 0.12525% | 0.26104% | 0.39791% | 1.05041% | 0/20,000 |
| Chorus + Delay | 803,888 | 0.22825% | 0.22538% | 0.23212% | 0.41104% | 0.55612% | 2.65020% | 0/20,000 |
| Tremolo + Delay | 769,136 | 0.19109% | 0.18975% | 0.19800% | 0.28500% | 0.45863% | 0.64466% | 0/20,000 |
| Phaser + Delay | 769,336 | 0.20552% | 0.20250% | 0.21038% | 0.36038% | 0.54529% | 1.11191% | 0/20,000 |
| Flanger + Delay | 773,880 | 0.20208% | 0.19579% | 0.20700% | 0.36488% | 0.56475% | 13.86000% | 0/20,000 |
| Dattorro Room | 165,440 | 1.06512% | 1.08604% | 1.17116% | 1.65979% | 2.26582% | 8.70251% | 0/20,000 |
| Dattorro Plate | 165,440 | 0.89056% | 0.87638% | 0.89700% | 1.34854% | 1.72091% | 12.50359% | 0/20,000 |
| Dattorro Large | 165,440 | 0.89838% | 0.87866% | 0.98854% | 1.32679% | 2.85908% | 11.71080% | 0/20,000 |

All profiles report zero callback operator-new allocations. Two-graph memory
with Dattorro enabled is 166,893 B active and 166,901 B pending, 337,114 B total
runtime transition memory; output reverb adds 330,592 B over the disabled
two-graph switch. The modulation+delay transition adds 1,572,936 B. Disabled
output DSP owns no effect processor state. Native graph tests cover the Dattorro
route, schema migration, off-callback preparation, audible 256-frame scene
switching, bounded tail drain, and zero callback allocations. Portable WASAPI,
Linux JACK, Android Float32-boundary graph, MinGW/Wine CLI, and Windows
cross-build checks pass. PCM conversion remains only at endpoint capture/render:
one input decode, Float32 throughout the graph, and one final output encode.
These are desktop processor and portable-host measurements, not physical device
or sustained Android/Windows/Linux guarantees. Browser output reverb is covered
by separate local-guitar Play/capture checks below; sustained target-device tests
remain manual.

### Browser/WASM Dattorro output-reverb acceptance (2026-12-18)

`make -s web-test-effect-switch-continuity-cached` passes in HeadlessChrome 151
with local prerecorded Guitar-TECHS stereo DI. Native-v4 import enables the
separate Plate output route on the existing worklet; scene-schema-v11 controls
also enable and bypass it without restarting the worklet. The 256-frame enable
transition has maximum adjacent sample step 0.007376 (limit 0.027376); bypass is
0.008036 (limit 0.028036). Captured Plate-on versus bypass output differs by RMS
0.090747 over the compared samples. Output-DSP memory stays 973,892 B, effect-
chain memory 103,834,224 B, and WASM memory 120,848,384 B through switching.
Dattorro contributes 165,004 B of browser processor state. These checks establish
routing and continuity on this fixture, not subjective reverb quality or sound
parity.

A separate repeat native Release run on Ryzen 9 5950X at 48 kHz stereo/128
frames (2.6667 ms callback budget; 2,000 warm-up and 20,000 measured callbacks)
reported Room/Plate/Large processor-only p95 at 0.95291%/1.04404%/1.15429% of
the budget, with 0/20,000 deadline misses and zero processing allocations in all
three profiles. Maximum samples were 25.28243%/7.68319%/10.19201%; these isolated
desktop timing outliers make the p95 and zero-miss counts preliminary and do not
predict browser or target-device CPU. Browser callback CPU remains unmeasured.

### Project-authored Spring output route (2026-12-18)

The independent ToneGrid source snapshot lists Spring as a fourth output-reverb
mode, with 0.2–10 s time, 0–100 ms predelay, and normalized Color/Mix. The
project route uses its existing independently authored Spring engine and limits
time/predelay to 0.2–10 s and 0–100 ms. The
existing native Room/Plate/Large mappings remain unchanged; Spring color uses a
project mapping and the route is disabled by default. Native preset schema v5
and browser scene schema v12 introduce Spring explicitly; older native and
browser schemas migrate with prior settings preserved and reject Spring before
state mutation. This source-inspired control family does not imply algorithm,
topology, parameter mapping, or sound parity. ToneGrid AGPL/GPL vendor code was
not copied or linked.

On Ryzen 9 5950X, GCC 13.3.0 Release at 48 kHz stereo/128 frames (2.6667 ms
callback budget), 2,000 warm-up and 20,000 measured callbacks gave Spring
processor-only p50/p95/p99/p99.9/max of 0.70650/0.73725/1.12613/1.31291/2.14770%
of the budget; average was 0.72131%. State is 59,652 B. There were zero
processing allocations and zero deadline misses. A prepared switch with Spring
adds 119,016 B over the disabled two-graph transition (125,538 B total versus
6,522 B disabled); these are desktop processor-call and graph-memory figures,
not target-device guarantees.

`make -s test-preset-document`, `test-preset-graph-runtime`, and
`test-spring-reverb` pass. Windows WASAPI preset-graph tests and the MinGW/Wine
Windows preset-host smoke pass; Linux JACK preset-graph tests pass. The rebuilt
WASM browser continuity test passes in HeadlessChrome 151 with local 48 kHz
Guitar-TECHS stereo DI. It imports a native-v5 Spring scene, enables Spring,
then switches to Plate on the same AudioWorklet and prepared memory, with
audible output, no silent transition blocks, and no Worklet restart. Browser
Spring state/chain/WASM memory remains stable during switching; Chrome's
available worklet timer does not support a useful per-effect CPU measurement.
The native and browser paths keep one endpoint decode at capture, a shared
Float32 stream through every effect and output processor, and one final endpoint
encode at render. No effect performs ADC/DAC or PCM conversion between stages.
Android's full graph does not yet include this output route. Human listening,
physical endpoints, and sustained target-device CPU remain manual checks.

## Browser JAM local backing-track player (2026-12-17)

The JAM player accepts up to 50 user-selected audio files per page session,
bounded to 512 MiB each. It creates one object URL per accepted file and revokes
it on removal, clear, or page teardown; metadata is user-entered and remains
in memory for this session. Style, key, and BPM filters do not modify playback.
The player exposes independent backing volume (default 80%), whole-track loop,
and a validated A/B repeat range. A track's key/scale suggestion updates the
existing fretboard only after an explicit button press. No remote catalog,
remote audio, bundled content, or key-detection model is used; there is no upload, tempo
change, transposition, or time-stretch. This follows the workflow distinctions
in the [ToneGrid Manual v1.1.62 JAM section](https://www.tonegrid.net/documentation/)
without copying its code or media. A separate project-authored metadata catalogue
persists version-1 JSON in browser storage (at most 2,000 entries and 512 KiB).
It imports and exports metadata only; the user explicitly selects every audio
file, and filename hints never reopen files. Optional HTTPS references are
inert text. Search and pagination limit the rendered catalogue to 100 rows at a
time.

HeadlessChrome `make -s web-test-jam-tracks` exercises generated local WAVs,
metadata filters/suggestions, playback, volume, both loop modes, file bounds,
XSS-safe filenames, and object-URL cleanup. It observes zero network calls,
zero `AudioContext` creation, zero additional guitar-effect buffers/state, and
0% guitar DSP callback load. Catalogue import/export, validation, and DOM work
run on the user-interface path and do not enter the guitar audio callback. The
backing audio uses the browser's media-element
decoder/output path and remains outside the Float32 guitar effect graph, so it
adds no per-effect ADC/DAC or PCM conversion. Browser decoder/system-mixer CPU,
device buffering, physical playback latency, and retained file-handle memory are
not measured by this UI test. Physical output listening and phone/tablet/screen-
reader checks remain manual.

## Browser JAM metadata catalogue (2026-12-21)

The browser test imports and exports user-authored JSON, validates stable IDs
and metadata before storage mutation, preserves the previous saved value on
invalid input or failed writes, and requires an explicit local file choice to
attach audio. A 105-entry fixture confirms that the list initially renders 100
rows, reveals the next page only after a button press, and narrows through
metadata search. Import performs no URL fetches and never starts playback.
The focused Node suite passes 9/9; the combined `make -s web-test-jam-tracks`
passes the parser suite and HeadlessChrome player workflow. The browser fixture
observes 0% guitar DSP load, 0 new effect buffers/state, and 0 AudioContext
creations. The metadata store is bounded to 512 KiB, but JavaScript heap use and
UI interaction latency on phone/tablet hardware are not measured. Audio stays
outside the Float32 graph; there is no per-effect ADC/DAC or PCM conversion.

## Tone Tilt native preset and browser scene persistence (2026-12-18)

Tone Tilt persists as the existing `tone-tilt` native graph stage and in the
supported browser native-v2–v6 preset subset. Its single `gain_db` value was
introduced in browser scene schema v12 and remains available in current schema
v13; older scene schemas v1–v11 still migrate without inventing Tone Tilt
settings. The control remains fixed at 1 kHz with a neutral 0 dB default and
−6…+6 dB bounds. The native stage uses the existing 128 B `ShelfTiltEQ` state;
the browser reuses its prepared effect ID 27 and AudioWorklet chain. There is no
additional audio buffer, fixed algorithmic latency, or callback allocation.

On the AMD Ryzen 9 5950X Release benchmark at 48 kHz stereo / 128 frames,
2,000 warm-up and 5,000 measured callbacks, fixed-1-kHz Tone Tilt reports
0.0375% p50, 0.0638% p95, 0.0690% p99, 0.2243% p99.9, and 1.2979% maximum of
the 2.667 ms budget, with 128 B state. These are processor-call measurements,
not a whole graph, platform, or target-device guarantee. In HeadlessChrome 151,
the local prerecorded 48 kHz stereo Guitar-TECHS Play/capture test applies
Tone Tilt, bypasses it, restores browser scene and preset values, and checks
audible transition blocks, bounded sample steps, no Worklet restart, and stable
effect/chain/WASM memory. The current chain and WASM memory remain 103,669,108 B
and 120,848,384 B through transitions. The portable Windows WASAPI processor,
Windows preset-editor parameter bounds, MinGW cross-build, native preset graph,
and Linux JACK graph tests pass; physical Windows/Linux endpoints and human
listening remain manual. PCM is converted once at each capture/render endpoint;
Tone Tilt and all other graph stages share Float32 samples, with no per-effect
ADC/DAC or PCM-format conversion.

## Per-NAM Tone Tilt postprocessor (2026-12-18)

Tone Tilt is a separate per-model setting on the existing NAM stage, applied to
the NAM model's mono Float32 output before stereo fan-out. It is distinct from
the existing serial Equalizer-row Tone Tilt and is not a new graph slot. Native
preset schema v7 stores `tone_tilt_gain_db` on the NAM stage and permits scene
overrides; v1–v6 migrate to 0 dB. The browser's supported native-v2–v7 importer
resolves those base/scene values into the existing AudioWorklet, and the
Windows saved-preset host exposes the bounded control. The setting defaults to
0 dB, accepts −6…+6 dB, and changes ramp over 20 ms (960 samples at 48 kHz).
Updating it changes an atomic target consumed at a block boundary; it does not
reload the model or rebuild the graph. At neutral gain the filter state still
advances to stay warm for a later change.

On an AMD Ryzen 9 5950X with GCC 13.3 Release, the isolated `PostProcessor`
Tone Tilt profiles used 48 kHz mono NAM output in 128-frame callbacks against a
2.667 ms budget, with 1,000 warm-up and 5,000 measured callbacks. The latest
neutral, +6 dB, and first 128 samples of a 20 ms ramp from 0 to +6 dB reported:

| Per-NAM Tone Tilt profile | p50 | p95 | p99 | p99.9 | maximum |
| --- | ---: | ---: | ---: | ---: | ---: |
| Neutral, state warm | 0.0259% | 0.0259% | 0.0259% | 0.0262% | 0.2542% |
| +6 dB, settled | 0.0262% | 0.0266% | 0.0274% | 0.0360% | 0.2828% |
| +6 dB, ramping | 0.0278% | 0.0281% | 0.0281% | 0.0285% | 0.3090% |

Percentages are of the 2.667 ms callback budget. At p95 this is about 0.69 µs
neutral, 0.71 µs settled, and 0.75 µs while ramping. Each profile had zero
deadline misses in 5,000 callbacks. The ramp benchmark restores the neutral
processor between blocks and sets the +6 dB target before timing, so all 128
measured samples exercise the ramp's coefficient update; target setup and
`prepare()` are outside the timed interval. An earlier pair of runs reported
neutral/+6 dB p95 values from 0.0259% to 0.0364%; this spread shows that the
small incremental difference is within desktop timing variation and is not a
stable exact cost estimate. These are isolated post-stage measurements, not the
complete NAM model or graph. The latest complete native NAM run on the same
48 kHz/128-frame local prerecorded-guitar fixture measured 6.2308% p95 and
26.7499% maximum of budget, with zero of 5,000 block misses; that whole-model
figure must not be attributed to Tone Tilt. The complete `PostProcessor`
reports 648 B total fixed state, including its other existing fields; Tone Tilt
adds no dynamic allocation, audio buffer, or fixed latency.

HeadlessChrome 151 local Guitar-TECHS stereo DI coverage exercises native-v7
import, base and scene overrides, live Tone Tilt changes, preset/scene
transitions, and exact neutral migration. The same Worklet remains active, the
20 ms ramp has no silent blocks, and observed chain/WASM memory stays at
103,964,732 B / 120,848,384 B; the NAM model lower bound is 58,052 B. This
memory lower bound is not total browser process memory. The separate WASM NAM
C API timing run reported 0.695 ms p95 (26.06% of a 2.667 ms block) and 2.83
ms maximum (106.1%); its maximum exceeded one block and therefore does not
establish deadline safety. HeadlessChrome's 1 ms Worklet timer cannot resolve
the isolated browser Tone Tilt CPU cost.

Native processor/preset/graph tests, the browser/WASM local-DI Worklet test,
Windows saved-preset host tests with MinGW/Wine smoke, Linux JACK graph tests,
and Android Float32-boundary contract tests pass. Android has no integrated
NAM application graph yet; the Android test does not claim Tone Tilt runtime
coverage. Physical Windows/Linux endpoint playback and human listening remain
manual. Endpoint PCM is decoded once at capture and encoded once at final
render when required; every effect and the NAM postprocessor share Float32, so
there is no per-effect ADC/DAC or PCM-format conversion.

## Project-authored native ADT Stereo Spread output route (2026-12-18)

The native preset graph now has a separate, default-off stereo ADT Spread route
after the serial pedal chain and before output. This placement is independent
of the existing serial ADT picker effect. Its project-authored controls are
offset −24…+24 ms (default 15 ms), wobble 0…100% (25%), crossover 32.5…520 Hz
(130 Hz), mix 0…100% (100%), and independently enabled wobble, crossover, and
diffusion branches. The route reuses the existing Enhancer implementation in
ADT Spread mode; the numeric ranges/defaults and processing remain project
choices and do not claim ToneGrid DSP or sound parity. Mono graphs reject the
route rather than silently accepting an inaudible setting.

Graph configuration and processor preparation happen off callback. Switching
the route on/off or switching presets/scenes uses the existing prepared
256-frame old/new graph handoff. The outgoing route contributes a conservative
75.2 ms (3,610 frames at 48 kHz) lead to the tail-drain bound, followed by the
quiet window and final ramp. Regression coverage uses local prerecorded
Guitar-TECHS stereo DI, checks the exact drain boundary and audible outgoing
tail, and confirms finite output, no callback allocation, and control-thread
reclamation. Existing maximum-capacity graph and effect-enable tests assert
non-silent transition samples on prerecorded guitar; these do not prove
physical-device continuity on every host.

On an AMD Ryzen 9 5950X with GCC 13.3.0 Release, 48 kHz stereo/128 frames
(2.6667 ms budget), 2,000 warm-up and 20,000 measured processor calls, ADT
Spread used 0.34071% average, 0.34687% p50, 0.36154% p95, 0.43312% p99,
0.63041% p99.9, and 2.10795% maximum of the budget. There were 0/20,000
deadline misses. The enabled processor reports 5,520 B of state, 5,336 B above
the 184 B disabled object; the prepared two-graph transition reports 10,672 B
incremental state for Spread. It adds no fixed algorithmic latency or new
chain-sized buffer. These are a single desktop processor-call run, not
whole-graph, browser, Android, or target-device guarantees.

The route is persisted in native preset schema v6, including scene overrides;
v1–v5 migrate with Spread disabled and reject version-inappropriate fields.
Browser scene schema v14 persists the route, and the browser's strict preset
importer and reviewed share package accept native v6. Schemas v1–v12 migrate
with Spread disabled. HeadlessChrome 151 Play/capture on local 48 kHz
Guitar-TECHS stereo DI verifies native-v6 import, audible on/off output, bounded
256-frame transitions, no silent blocks, no AudioWorklet restart, and stable
chain/WASM memory. A millisecond-resolution worklet timer makes browser
per-callback CPU unavailable; it is reported as unavailable, not zero. The
native WASAPI graph and Linux JACK graph use the prepared graph contract;
Android's Float32 boundary contract is tested, but its full output graph is not
integrated. Captured PCM is decoded once at the input boundary, all stages share
Float32, and final render is encoded once at the output boundary. Effects do
not perform ADC/DAC or PCM-format conversion between stages. Physical endpoint
continuity and human listening remain manual.

## Live browser NAM normalization and Amp EQ settings (2026-12-18)

Browser native-v2–v7 presets and scenes now carry bounded per-model input
compensation, metadata normalization, and Amp EQ for one explicitly selected,
exact-hash local NAM A2 file. Model bytes are not embedded or downloaded. The
settings remain attached to the final NAM model stage and do not add a picker
slot. Normalization is static metadata gain toward −18 LUFS with ±12 dB
automatic correction and ±24 dB trim; it is not a detector, compressor, or
limiter. Amp EQ is the fixed-state eight-filter model EQ described above.

At 48 kHz the model runtime prepares the inactive processor bank on the control
thread and crossfades old and new settings over 1,200 frames (25 ms). Steady
processing runs one bank. The transition reserves two fixed 648 B banks (1,296
B per loaded model, 648 B above the prior one-bank runtime), adds no audio
buffer, callback allocation, or fixed algorithmic latency, and leaves the
existing endpoint format path unchanged: the host decodes input once, effects
share Float32, and the host encodes the final output once.

On an AMD Ryzen 9 5950X Release build, with the vendored NAM Core A2 example and
local Guitar-TECHS stereo DI, 48 kHz / 128-frame blocks (2.6667 ms budget), the
benchmark measured 1,000 warm-up and 5,000 steady callbacks, then 5,000 blocks
across 250 repeated changes in each direction. One no-compensation run reported:

| Measurement | p50 | p95 | p99 | p99.9 | max | Misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Isolated normalization + eight-filter EQ stage | 0.0998% | 0.1140% | 0.1166% | 0.3870% | 0.5974% | 0 / 5,000 |
| Full NAM model with settled settings | 5.3008% | 6.8961% | — | — | 20.9957% | 0 / 5,000 |
| Full NAM model while the settings crossfade | 5.9803% | 7.0993% | 8.9860% | 12.8925% | 17.5115% | 0 / 5,000 |

These callback timings exclude control-thread preparation of the inactive
processor bank; that preparation runs before the live transition is requested.
They are a single desktop run under unrecorded host load, not target-device or
hard real-time guarantees. The HeadlessChrome 151 production AudioWorklet test
uses the local A2 file and Guitar-TECHS DI, confirms bounded preset/scene
settings, audible processing, no silent transition blocks, no non-finite
samples, no Worklet restart, and unchanged chain/WASM memory. Its 1 ms timer
fallback cannot measure callback CPU precisely; browser CPU remains unmeasured.
Windows cross-compilation confirms the shared C++ runtime builds there, but the
Windows saved-preset editor, Android app graph, physical endpoint playback, and
human listening remain separate work.

## Paired browser dry-input and processed-output recording — 2026-12-19

The browser session recorder now taps raw Float32 AudioWorklet input and final
processed output on each same Worklet frame. A single SPSC ring interleaves dry
channels before processed channels, with common read/write/capture counters; an
overflow seals both files at the same first missing frame. PCM16 conversion and
WAV assembly stay in the background worker. This adds no effect DSP, WASM
memory, chain buffer, fixed latency, per-effect conversion, or Worklet restart.
At 48 kHz stereo, ring memory is 1,048,612 B. The bounded five-minute WAV
payload is 57,600,044 B per file / 115,200,088 B combined. Peak browser heap
during Blob construction is not measured.

HeadlessChrome 151 used the existing local prerecorded Guitar-TECHS stereo DI.
It decoded both exports at 48 kHz / 48,128 frames; each file is 192,556 B.
The exported dry audio matches the Worklet input within 0.00000562 maximum
error; processed output stays within one PCM16 quantization step. There are zero
dropped frames, no Worklet restart, and unchanged chain/WASM memory. A separate
local-guitar `web-test-effect-switch-continuity-cached` run verifies the existing
256-frame effect/preset transition path stays audible with no silent blocks or
Worklet restart; it does not claim a physical endpoint test.

The matched Node v24.18 Linux V8 ring-helper benchmark uses 20,000 stereo
128-frame callbacks at 48 kHz. Processed-only copy averages 0.038476% of the
2.667 ms callback budget; paired copy averages 0.079358%, an observed +0.040882
percentage-point increment, with no dropped frames. These are average helper
timings, not AudioWorklet/device CPU or per-effect DSP percentages. The worker
reports measured per-take chunk-copy/PCM encoding and final Blob assembly CPU
time separately; browser callback CPU remains unavailable at adequate timer
precision. Native endpoint processing remains one capture decode to Float32,
Float32 through every effect,
and one final render encode; physical ADC/DAC conversion occurs at the audio
interface endpoints.

After worker timing was added, a repeated Node V8 run measured 1.044 µs per
processed-only ring block (0.039159% of budget) and 2.065 µs paired
(0.077441%, +0.038282 percentage points), with zero drops. The paired
HeadlessChrome test measured 6.32 ms cumulative worker chunk-copy/PCM encoding
and 3.63 ms final WAV Blob assembly for 48,128 frames. These are worker work
times, not time added to the audio callback; they exclude browser/device
callback CPU and peak Blob heap.

The browser now has a non-destructive frame-range export for that aligned pair.
HeadlessChrome 151 used `[9,625, 38,502)` from the 48,128-frame local-guitar
take and decoded two 28,877-frame stereo WAVs (115,552 B each). Every decoded
trimmed sample matched the same offset in the corresponding full take, and the
original Blob references and full-length download links remained intact. Codec
tests also cover mono, stereo, mono-dry/stereo-processed metadata, fresh RIFF
headers, empty/reversed/out-of-bounds ranges, and source immutability.

## Browser session timeline mix API — 2026-12-21

The browser now has a bounded offline stereo mixer for up to two existing
session timeline tracks. It validates the session document and every selected
processed PCM16 WAV against the take manifest metadata, then maps source and
timeline offsets by integer frame. A selected half-open frame range is exported
as a new PCM16 WAV; gaps are silence, mono is duplicated to stereo, and stereo
channel order is preserved. Per-track gain is bounded to 0–2. The default is
unity for one active track or 0.5 for each of two tracks. There is no automatic
normalizer or limiter; output saturates safely and counts clipped samples.

Mixing is off the live callback and uses 4,096-frame chunks. The maximum sample
workspace per chunk is 65,536 B: 32,768 B for the Int32 stereo accumulator plus
up to 16,384 B each for a stereo PCM16 source slice and stereo PCM16 output
chunk. The completed output is bounded by five minutes: 57,600,044 B at 48 kHz
stereo or 230,400,044 B at the supported 192 kHz maximum. Browser Blob backing
storage and full-duration heap peak are not measured. The API adds 0% live DSP,
callback memory, endpoint conversions, and live-path latency. No real-time DSP
or ADC/DAC work is repeated per track; the files were already decoded/encoded
at their respective host recording boundaries.

The six Node regressions check frame/sample alignment, explicit source offsets,
gaps, half-open ranges, single/two-track defaults, gain bounds, safe clipping,
metadata rejection, and a chunk boundary. A local 512-frame slice of the
prerecorded Guitar-TECHS DI is mixed with a generated mono backing take. This
test validates file/timeline math only, not the final feature's listening
quality.

The user-facing project editor and export path are covered separately by
HeadlessChrome tests. The initial one-run five-minute maximum benchmark on
Linux x64 Node v24.18 used synthetic PCM16 for two 48 kHz stereo guitar lanes
and mono backing: 86,400,088 B of inputs produced 57,600,044 B of stereo output
in 764.731 ms measured render wall time and 841.704 ms process CPU (0.255% and
0.281% of the 300-second audio duration). Three subsequent identical runs had
median render wall time 747.033 ms (range 695.981–779.230 ms; 0.2490%, range
0.2320–0.2597% of audio duration) and median process CPU 815.776 ms (range
770.191–846.244 ms; 0.2719%, range 0.2567–0.2821%). Whole-process peak RSS,
including fixture setup, had a three-run median of 271,056 KiB (range
270,796–272,312 KiB); maximum per-block audio workspace was 65,536 B. The
output uses 0% callback DSP, 0 B callback audio memory, and zero endpoint
conversions. These are synthetic offline Node measurements, not browser
Blob-heap, physical-device, or Windows timing. Browser Blob heap remains
unmeasured.

## Browser recording-start tone snapshot — 2026-12-19

Each browser take now also offers a JSON sidecar containing only the
browser-supported tone settings captured at Record start. The same UUID is used
in the snapshot and dry/processed WAV filenames. The HeadlessChrome 151 local
Guitar-TECHS test changes an effect after recording begins and verifies the
downloaded snapshot retains the original effect mask; it also checks the same
take ID, audio dimensions, frame/drop counts, and exclusion of private paths,
source names, device IDs, and controller IDs. In the recorded run, the two WAVs
and sidecar describe 48,128 frames at 48 kHz with zero drops; the JSON is 5,446
bytes.

Snapshot generation is on the browser control path at recording start, and
completion metadata is added after capture. It adds 0% audio DSP callback work,
0 ring/chain/WASM bytes, no fixed latency, and no PCM conversion. The JSON string
and Blob are temporary browser-side data; Blob backing storage and control-path
serialization time were not measured. It is not a full graph, asset, device,
calibration, controller, or persistent session snapshot.

Trimming runs from the browser control path after recording. It reads each
44-byte source header, creates 44 B of new header bytes per exported track, and
uses Blob slices for the PCM ranges rather than allocating a PCM sample array.
Additional effect/WASM state, callback ring/sample memory, callback DSP CPU,
fixed latency, and in-chain PCM conversions are all zero. Browser Blob backing
storage is implementation-managed and unmeasured; trim control-path CPU is not
separately benchmarked, so no callback-budget percentage is claimed.

Full ToneGrid RECORD parity is still open: persistent full-graph session/tone
snapshots, editable takes, multitrack guitar/backing, punch-in and multi-range
editing, broader formats, Android/Linux capture and export, and Windows range
editing/export. The browser's recording-start sidecar covers supported scene
fields only.
Basic sample-aligned trim/export is covered in the browser; Windows currently
records paired takes but does not provide the same range-edit workflow.

## Windows paired dry-input and processed-output recording — 2026-12-19

The WASAPI console host's F9 toggle taps Float32 capture before the existing
processor and processed Float32 output after it. One bounded SPSC ring hands
aligned frames to a worker that writes two exclusive, no-overwrite PCM16 WAV
files. Overflow seals the pair at the same first missing frame. The recorder
tap in the audio callback only copies fixed frames and updates recorder state;
it does not allocate, lock, wait, log, or write files. Focused automated tests
verify local guitar input, unchanged processor output with recording enabled, sample
alignment and WAV contents, zero callback allocations, overflow-prefix
behavior, and stop/failure handling. The MinGW cross-build compiles the Windows
host and recorder; physical Windows WASAPI recording remains untested.

Default fixed recorder memory is 1,105,920 B: the 1,048,576 B ring plus fixed
scratch and stdio buffers. Five minutes of 48 kHz stereo PCM16 takes use up to
57,600,044 B each / 115,200,088 B total. One matched Linux-hosted callback run
measured capture-off p50/p95/max of 1,240/1,250/13,470 ns and capture-on
2,160/2,190/507,544 ns. The p95 values are 0.04687% and 0.08212% of the
2.667 ms callback budget; the 507,544 ns maximum is a scheduling outlier at
19.03% of budget. The worker wrote and finalized a 260,096-frame pair in
6.330 ms, outside the callback. This single Linux-hosted measurement is a
portable callback-path comparison, not Windows-device performance evidence.
The test also verifies recording does not alter processed samples. Recorder
copy adds no effect DSP stage, graph/WASM memory, float conversion between
effects, or fixed audio latency; input decode and final output encode remain at
the host boundaries, with Float32 through the chain.

A repeat of the same 2,000-block callback benchmark at 02:40 SGT measured
capture-off p50/p95/max of 1,230/1,940/70,622 ns and capture-on
2,630/4,580/40,692 ns. The p95 values were 0.07275% and 0.17175% of budget,
an observed +0.09900 percentage-point increase with recording; the maximum
off/on values are scheduler-sensitive. A background Ollama/llama-server
benchmark was active during this run. It recorded 260,096 frames with zero
drops, and worker write/finalization took 14.998 ms outside the callback.
This repeat is retained to show host-load variation; it does not replace the
earlier matched run or establish a stable Windows-device CPU cost.

## ToneGrid TRI-COMP cross-band link on the existing Multiband Compressor (2026-12-19)

ToneGrid's unmerged `feature/bassv1` snapshot at
`a148f8d77df108d98e5be14ebc354c0a29e05820` defines `linkAmount` as a 0–1
cross-band sidechain blend in `Source/Effects/TriComp/TriCompProcessor.h`.
That branch is not shipped on ToneGrid `main`; its TRI-COMP also contains
harmonic processing and an optional 80 Hz low-band audio high-pass. Multifx
implements only a project-authored control on its existing Dynamics Multiband
Compressor: 0% keeps its three compressor bands independent, and 100% moves
each band’s computed gain reduction to the largest current reduction. The
default is 0%. This adds no picker row, separate TRI-COMP effect, harmonic mode,
audio HPF, or saved-preset claim; the current Multiband Compressor control
values are not persisted through the strict native preset/browser scene subset.
The DSP is independently written, with no ToneGrid code or assets and no
algorithm, settings, or sound-parity claim.

The native 48 kHz stereo processor state is 2,256 B, an 8 B increase from the
preceding external-detector implementation; active browser/WASM state is 2,248
B, 4 B above its previous value. The link adds no sample buffer, process
allocation, fixed latency, or endpoint conversion. Native, WASAPI, offline CLI,
and browser/WASM tests cover parameter bounds, low-band-to-high-band reduction,
the CLI option, and UI-to-WASM mapping. The browser harness uses a deterministic
80 Hz / 6 kHz two-tone fixture to verify that full link reduces the quiet 6 kHz
component to 0.1520 of its independent-band RMS; its other checks continue to
use the prerecorded Guitar-TECHS DI.
The separate effect-continuity test on local Guitar-TECHS audio reports no
silent transition block or AudioWorklet restart and stable chain/WASM memory.

Two runs of `make -s bench-multiband-compressor` used an AMD Ryzen 9 5950X,
Release build, 48 kHz stereo, 128-frame callbacks (2.6667 ms budget), 3,000
warm-up callbacks and 20,000 measured callbacks per profile. The figures below
are processor-call time as a percentage of one callback deadline, not total
chain or device CPU. The range shows the two runs; state, allocations, fixed
latency, and deadline misses were identical in each.

| Full-link profile | p50 % | p95 % | p99 % | p99.9 % | Max % | Misses | Process allocations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Block Input | 0.5895–0.5907 | 0.5944–0.7459 | 0.7872–0.9585 | 1.1062–1.2090 | 1.8871–2.0258 | 0/20,000 | 0 |
| External Right | 0.8157–0.8160 | 0.8183–0.8190 | 1.0069–1.3564 | 1.3590–1.4629 | 1.8743–2.0550 | 0/20,000 | 0 |

The paired independent-link profiles were affected by scheduling variation,
including occasional high maxima, so these measurements do not establish a
stable marginal CPU delta for enabling the link. The measured full-link
processor stays below 0.75% p95 of a block callback with Block Input and 0.82%
p95 with External Right in these runs. The Windows cross-build validates source
compatibility but is not physical WASAPI playback evidence. PCM remains at the
input/output boundaries; all effects share the existing Float32 path, with no
per-effect ADC/DAC or sample-format conversion. Manual listening and physical
endpoint tests remain open.

### ToneGrid `feature/bassv1` low-band audio high-pass subset (2026-12-19)

The same existing Dynamics Multiband Compressor has a separate, default-off
80 Hz two-pole Butterworth high-pass on the processed Low-band audio, after
compression. It does not filter the audio feeding any detector. Enabling or
bypassing the filter crossfades over 8 ms and allocates no audio buffer. The
implementation uses an independently designed RBJ biquad; ToneGrid's source
comment calls its filter Butterworth, while the inspected implementation uses
two cascaded one-pole sections. This is not a code port or DSP/sound parity
claim. The source branch remains unmerged and is not ToneGrid `main` behavior.

`make -s test-multiband-compressor` passes filter response, detector-unchanged,
block-partition, no-allocation, and enable/bypass no-pop checks, including
sample changes at toggle boundaries. The same target passes the WASAPI parser
and live-processor filter-route tests plus offline CLI filtering assertions.
`make -s web-test-multiband-compressor` passes its HeadlessChrome/WASM browser
regression with a default-off checkbox, runtime parameter slot 32 (no
saved-preset persistence claim), and an 80 Hz/6 kHz test tone
(enabled/disabled Low-band RMS ratio 0.70834). The
cached local prerecorded Guitar-TECHS DI effect-switch test confirms the same
AudioWorklet is retained, no transition blocks are silent, and chain/WASM
memory remains 103,907,056 / 120,848,384 B. The continuity fixture separately
validates picker and preset restore paths; it does not test physical hardware.

On an AMD Ryzen 9 5950X Release build at 48 kHz stereo/128 frames (2.6667 ms),
the 20,000-callback enabled-filter profile measured p50/p95/p99/p99.9/max at
0.4185/0.4999/0.6923/0.9079/1.7434% of one callback budget, with zero process
allocations and deadline misses. Manual-default p95 in that run was 0.4939%;
the small difference is within run/scheduling variation and does not establish
a stable marginal CPU cost. Native MBC state is 2,312 B and active WASM MBC
state is 2,300 B. No fixed latency or sample buffer is added. One host capture
decode feeds the shared Float32 chain and one final render encode precedes the
output endpoint; the filter adds no intermediate ADC, DAC, or PCM conversion.
Physical endpoint playback, sustained device timing, and human listening remain
manual.

## Multiband Compressor sample-peak maximizer (2026-12-19)

The existing Dynamics Multiband Compressor ID 45/display 46 has a separate
project-authored sample-peak maximizer, Off by default. It links stereo gain,
targets 0 dBFS, permits at most +24 dB gain, reduces peaks immediately, and
recovers over 250 ms. Turning it off ramps gain back to unity over 8 ms and
keeps the sample ceiling active during that transition. It has no lookahead,
true-peak oversampling, audio buffer, fixed algorithmic latency, or
process-time allocation. It is not a documented ToneGrid TRI-COMP control and
does not claim ToneGrid code, DSP, setting, or sound parity.

The control is available in native DSP, the browser/WASM parameter slot 33,
offline render, and the Windows WASAPI startup option. The native regression
checks a sustained 440 Hz input approaches 0 dBFS without crossing the sample
ceiling, stereo gain stays linked, and Off is the default. Native and Windows
toggle tests verify finite, audible blocks, bounded adjacent-sample steps, and
zero callback allocations. In HeadlessChrome 151, the local Guitar-TECHS DI
profile scaled to 0.1 peak produces 0.62199 peak enabled versus 0.07312 Off
(8.506x); this one-second transient does not reach the browser application's
-1 dBFS output limiter. The browser check tests the measured gain ratio and
ceiling without claiming that every short transient reaches full scale.

On an AMD Ryzen 9 5950X Release build, 48 kHz stereo/128-frame callbacks
(2.6667 ms budget), 3,000 warm-up and 20,000 measured processor calls per
profile, the complete MBC processor with peak maximize enabled uses
0.3773/0.3795/0.6518/0.8378/1.2150% p50/p95/p99/p99.9/max of one callback
budget. It reports 2,344 B native state, zero process allocations, zero
deadline misses, and zero fixed latency. The same run's manual-default profile
uses 0.4545/0.4587/0.7755/1.0005/1.4768%; these different signal profiles do
not establish a stable incremental CPU delta. Active browser/WASM effect state
is 2,328 B. The peak-max state adds 32 B native and 28 B WASM versus the
previous MBC build.

The browser and Windows routes keep endpoint conversion at the edges: capture
decodes once to Float32 where needed, every effect shares the Float32 chain,
and final output is encoded once. No effect performs an intermediate ADC,
DAC, or PCM conversion. The existing 256-frame preset/effect graph handoffs
remain responsible for graph switching; this control adds only its 8 ms gain
ramp. Physical device playback and human listening remain manual.

## MBC browser scene persistence (2026-12-19)

Browser scene schema v14 stores the existing Peak Maximize boolean and
includes it in the reviewed portable scene-share package. Browser schemas
v1–v13 migrate with the control Off. Invalid values reject before scene
mutation. This is control serialization only: it adds no DSP, callback work,
effect memory, audio buffer, fixed latency, or sample conversion.

HeadlessChrome 151 with the local prerecorded Guitar-TECHS stereo DI passes
scene export/import and active restore without restarting the AudioWorklet.
The parameter-only restore maximum adjacent-sample step is 0.003927. The
combined transition that enables MBC and restores Peak Maximize initially had
no silent blocks but reached 0.057218 against the 0.025504 sample-step limit.
The cold crossover state and its verified fix are recorded below.
MBC/chain/WASM memory stays 2,328 / 103,907,084 / 120,848,384 B. Browser CPU
for persistence itself is 0% because no DSP callback operation was added;
browser audio callback timing for the effect remains too coarsely quantized for
a stable estimate.

### MBC bypass crossover warm-state and scene transition (2026-12-19)

The failed transition came from the MBC crossover IIR state not advancing while
the effect was bypassed. `process_bypassed()` now feeds sanitized incoming
Float32 program samples through the same crossover paths used by active MBC,
then leaves Thru samples unchanged or applies Mute. When the optional Low-band
audio HPF is enabled or ramping, it also warms that filter state without
updating compressor detector envelopes. This adds no effect state, audio
buffer, callback allocation, fixed latency, ADC/DAC boundary, or PCM conversion.

The deterministic native regression compares the first enabled block with a
continuously active MBC and passes below 1e-6 maximum sample error for Thru
bypass with HPF off and Mute bypass with HPF on. On the Ryzen 9 5950X Release
build at 48 kHz stereo/128 frames (2.6667 ms budget; 3,000 warm-up and 20,000
measured callbacks), a benchmark-only reference reproduces the previous bypass
body (Thru passthrough or Mute fill plus peak-maximizer state reset) under the
same input and timer. With HPF off, the pre-warm reference p50/p95 is
0.0008/0.0011% of the deadline and the new bypass warm-up is 0.2265/0.2269%,
an observed p95 increase of 0.2258 percentage points. With HPF on, reference
p50/p95 is 0.0008/0.0011% and warm-up is 0.2771/0.2794%, an observed p95
increase of 0.2783 percentage points. The warm-up p99/p99.9/max is
0.4110/0.5929/1.8660% with HPF off and 0.5021/0.6896/1.2762% with HPF on.
All four profiles report zero process allocations and deadline misses; the
MBC object's native state remains 2,344 B. These desktop function measurements
do not predict target-device performance.

HeadlessChrome 151 with the local prerecorded Guitar-TECHS stereo DI
(`directinput_01.wav`, 48 kHz, 48,000 frames) passed three consecutive focused
runs and the full cached effect/preset continuity run. Each focused run had a
0.00550357 baseline adjacent-sample step, a strict 0.02550357 bound, and a
0.00993218 maximum during the combined MBC-enable/Peak-Maximize restore; there
were no silent blocks or AudioWorklet restarts. The browser per-effect timer is
not suitable for estimating this bypass cost: its 376 callback samples had
zero p50/p95 and only 2–3 nonzero values, with a 37.5% maximum timer outlier.
The browser test reports that CPU measurement as unavailable rather than
treating the quantized readings as a stable percentage. `make -s
test-multiband-compressor` and `make -s test-windows-host` pass, and
`make -s windows-cross-build` compiles the updated shared DSP. Actual Windows
device playback and human listening remain manual.

## MBC native preset persistence (2026-12-19)

Native preset schema v8 stores the existing `peak_maximize` boolean on each
Multiband Compressor base stage. A scene can override it with its own boolean.
Native v1–v7 migrate the value to Off; the parser rejects the v8 field in
older schemas, rejects a missing or non-boolean v8 base value, and rejects
non-boolean scene overrides before changing active state. The Windows WASAPI
and Linux JACK preset graph runtimes restore the value through the existing
prepared graph path. Browser native-preset import, portable sharing, the local
library, and redacted diagnostics accept the v8 value; native v7 restores Off.

Focused native document, graph-runtime, Windows WASAPI graph, and Linux JACK
bridge tests pass. HeadlessChrome 151 with local prerecorded Guitar-TECHS
stereo DI applies v8 base and scene values to the same AudioWorklet, restores
Off from a v7 file, produces no silent transition blocks, and preserves MBC,
chain, and WASM state memory at 2,328 / 103,907,084 / 120,848,384 B. Parameter
only On/Off transitions remain within the sample-step regression bound. The
separate combined transition that also enables the MBC now passes the bypass
crossover warm-state regression above. Preset
persistence adds no per-sample DSP, audio buffer, fixed latency, or intermediate
PCM/ADC/DAC conversion. Browser per-callback MBC timing remains too coarsely
quantized for a stable CPU estimate.

`make -s web-test-preset-share`, `web-test-preset-library`,
`web-test-diagnostics`, and `web-test-effect-switch-continuity-cached` pass.
Windows endpoint playback, live JACK server routing, and human listening
remain manual checks.

## MBC Mix control and preset persistence (2026-12-19)

The existing Dynamics Multiband Compressor ID 45/display 46 now has an
independently authored 0–100% Mix parameter. It defaults to 100% wet, preserving
the previous sound. Its dry path sums the processor's phase-aligned crossover
bands before compression; it is not an extra delayed/raw-input route. Live
parameter changes ramp linearly over 12 ms. The dry and wet paths share the
existing Float32 stream and add no fixed latency, audio buffer, or process-time
allocation.

Native preset schema v9 stores `mix` alongside the existing `peak_maximize`
boolean at the base and scene level. Native v1–v8 files migrate Mix to 1.0
(100% wet), while pre-v8 files also retain the established Peak Maximize Off
default. Browser scene schema v15 and reviewed scene-share JSON preserve Mix;
v1–v14 scenes migrate it to 1.0. The strict browser native-preset importer and
local library accept schema v9, reject Mix in older schema versions, and
require it in v9 MBC stages. The actual browser file-import path and
privacy-safe diagnostic summary also validate v9: the diagnostic retains base
and scene Mix but excludes private preset IDs, names, and paths. HeadlessChrome
on local prerecorded guitar restores 60% base, switches to 40% in a scene, and
returns to 60%, with audible 256-frame transitions, no silence, stable chain
and WASM memory, and no Worklet restart. The WASM parameter is appended at slot
34, leaving all previous parameter positions unchanged.

`make -s test-multiband-compressor` passes endpoint, 50% midpoint, 12 ms ramp,
irregular block partition, bounds, and zero-allocation tests. The same target
passes the portable WASAPI sidechain/processor checks and offline CLI suite.
`make -s test-preset-document`, `test-preset-graph-runtime`, and
`test-linux-jack-preset-graph` pass native v9 round-trip/migration and prepared
graph restore checks; the Windows preset-host and MinGW tests passed on this
code before the web-only test-fixture changes. `make -s
web-test-multiband-compressor-cached` passes in HeadlessChrome 151 using local
prerecorded Guitar-TECHS stereo DI. It verifies 40% UI-to-WASM mapping and
scene capture; active MBC memory is 2,348 B, chain memory is 103,907,104 B, and
WASM memory is 120,848,384 B. `make -s web-test-scene-share` passes schema-v15
export/import, schema-v14 Mix default migration, invalid-range rejection
before mutation, and zero network/device requests. The local cached
effect/preset continuity suite passes saved 40% Mix restore without an
AudioWorklet restart or silent transition blocks. Native and browser graph
switching retains the prepared graph transition rather than restarting audio.

On an AMD Ryzen 9 5950X Release build at 48 kHz stereo/128 frames (2.6667 ms
budget; 3,000 warm-up and 20,000 measured callbacks), the 50% Mix profile
measured mean/p50/p95/p99/p99.9/max at 0.4131/0.4001/0.5025/0.6908/0.9462/
8.9170% of one callback deadline. The matching 100% default profile measured
0.4833/0.4793/0.4826/0.6881/0.8097/1.6231%. Both profiles reported zero
deadline misses and process allocations. The p95 ordering varied between
runs, so these figures establish whole-processor CPU use but not a stable
incremental Mix cost. Native state is 2,368 B (+24 B from the prior MBC),
active browser/WASM effect state is 2,348 B (+20 B), and no new audio buffer is
allocated. Desktop timings do not establish Android, Linux hardware, or Windows
device performance.

Endpoint PCM is decoded once at capture where required, all effects share the
Float32 chain, and final PCM is encoded once at render where required. No MBC or
other effect inserts ADC/DAC or integer/float conversion between processors.
The implementation and reference remain separate: ToneGrid's original source
is AGPL-3.0-only, and no source, assets, or algorithm/sound parity are claimed.

## MBC per-band harmonic modes (2026-12-19)

The existing Dynamics Multiband Compressor adds a Clean/Dist2/Dist3 choice to
each Low/Mid/High band. Clean is the safe default and returns the established
band signal unchanged. Dist2 and Dist3 are project-authored, bounded shaping
curves intended to emphasize even- and odd-harmonic coloration; Dist2 uses a
5 Hz DC blocker. This is not an analog circuit model, ToneGrid code, or
sound-parity claim. The source reference is the unmerged ToneGrid
`feature/bassv1` snapshot `a148f8d77df108d98e5be14ebc354c0a29e05820`; the
source project's default branch remains separately pinned at
`d1c6c58d9d4c36f3e6686228d0570c43df66004e`. The original ToneGrid application
code is AGPL-3.0-only, and no source or assets were copied.

Mode changes crossfade over 8 ms. The change adds 160 B to native MBC state
(2,528 B total) and 148 B to active WASM MBC state (2,496 B total), but adds
no audio buffer, process allocation, fixed latency, or callback conversion.
The native preset schema is v10; native v1–v9 load all modes as Clean. Browser
scene schema v16 persists base and partial-scene overrides; browser v1–v15
load all modes as Clean. Strict importers reject unknown modes and reject the
fields in older schemas. Scene overrides merge into the base MBC parameters,
preserving Mix, Peak Maximize, and the two unaffected band modes. The browser
local-guitar test verifies audible Dist2/Dist3 changes and restore on the same
AudioWorklet with stable 2,496 B MBC state, 103,907,252 B chain memory, and
120,848,384 B WASM heap. Its prepared scene switch has no silent blocks or
worklet restart. It exercises browser/WASM only; Android full-graph preset
integration remains open.

The matched desktop benchmark uses an AMD Ryzen 9 5950X, Release build, 48 kHz
stereo, 128-frame blocks (2.6667 ms deadline), 3,000 warm-up callbacks, and
20,000 measured callbacks. These are whole-processor CPU percentages, not
isolated mode overhead:

| Profile | Mean | p50 | p95 | p99 | p99.9 | Max | State | Misses / allocations | Fixed latency |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Clean/default | 0.4331% | 0.4204% | 0.4609% | 0.7467% | 1.0459% | 2.1942% | 2,528 B | 0 / 0 | 0 frames |
| Dist2, Mid | 0.4259% | 0.4133% | 0.4170% | 0.7643% | 0.9698% | 2.0130% | 2,528 B | 0 / 0 | 0 frames |
| Dist3, Mid | 0.4196% | 0.4088% | 0.4144% | 0.7335% | 0.9345% | 2.0003% | 2,528 B | 0 / 0 | 0 frames |
| Mid mode switching | 0.4251% | 0.4125% | 0.4586% | 0.7489% | 0.9814% | 5.3064% | 2,528 B | 0 / 0 | 0 frames |

The run has scheduler variation; the lower Dist2/Dist3 percentiles do not
establish that either mode is cheaper than Clean. The MBC Peak Maximize and the
separate final sample-peak limiter are unchanged; the latter remains bypassable
and is not a true-peak guarantee. Capture audio is converted once at the host
input boundary, processed as shared Float32, and converted once at final
output. No effect performs an intermediate ADC/DAC or PCM conversion.

## Bass Rack pre/post spectrum view (2026-12-19)

The existing Dynamics Multiband Compressor includes a collapsible, project-authored
pre/post spectrum panel. While open during playback, the AudioWorklet copies
samples from its shared in-place Float32 buffer immediately before and after
MBC and captures the MBC's three gain-reduction values. An 8,192-frame
single-producer/single-consumer `SharedArrayBuffer` ring carries seven floats
per frame; a worker reads only the newest 2,048-frame window, drops stale
frames, computes a Hann-windowed stereo spectrum, and draws through
`OffscreenCanvas`. Closing the panel stops capture. The analysis window is
visualization history, not fixed audio-path latency, and the view adds no
effect row, graph stage, processing allocation, or persistent preset state.

For a 48 kHz stereo browser run, the ring occupies 229,408 B, the preallocated
AudioWorklet tap scratch occupies 65,536 B, and the worker reports 1,128,000 B
of known backing storage (168,000 B for FFT/record arrays plus a 960,000 B
800×300 canvas backing estimate). Those known buffers total 1,422,944 B
(about 1.36 MiB); JavaScript object/runtime overhead is excluded. The worker's
FFT/canvas processing measured 1.08% wall-time in HeadlessChrome 151. The
AudioWorklet timer rounded both capture-off and capture-on MBC p95 to 1,000,000
ns, or 37.5% of the 2.6667 ms callback budget. Its 1 ms resolution cannot
resolve a reliable incremental callback CPU percentage; this is not evidence
of zero tap cost. Snapshot work is included in MBC timing while active.

`make -s test-bass-rack` passes the snapshot-ring, FFT, panel, and MBC tests;
`make -s web-smoke-bass-rack` passes HeadlessChrome playback on the existing
local prerecorded stereo Guitar-TECHS DI. It checks the captured pre/post
signal without mutating the live WASM heap, bounded stale-frame handling,
displayed gain reduction, and audible output within its 5% separate-capture
RMS tolerance. The cached effect/preset continuity test reports no silent
blocks, AudioWorklet restart, or chain/WASM memory growth. The project-wide
requirements also keep effect toggles and prepared preset changes on the
continuous callback path; these browser harness results do not replace
physical endpoint listening. `make -s windows-cross-build` compiles the shared
MBC API for MinGW; the analyzer UI itself is the browser/WASM view, and physical
Windows browser/audio-device behavior remains untested.

The endpoint path remains unchanged: the interface performs its hardware ADC
at capture and DAC at render. A host converts endpoint PCM to Float32 once at
chain entry, all effects and the analyzer tap share those Float32 samples, and
the host converts the final output once before render. No effect performs an
intermediate ADC/DAC, PCM-format conversion, or repeated device-rate
conversion. Bass Rack copies are observational float snapshots, not another
audio-processing stage.

## ToneGrid `feature/bassv1` partial three-band drive core (2026-12-19)

The project-authored `ThreeBandDrive` core is an independently implemented
subset of the unmerged ToneGrid `feature/bassv1` TRI-DRIVE. Two complementary
cascaded one-pole splits produce Low/Mid/High bands; Low remains clean while
Mid and High use separate normalized base-rate shaping. The neutral default
has zero drive. Crossover, level, drive, mute, and solo controls ramp over
10 ms. The processor supports mono/stereo, uses 216 B of object/state memory,
adds no fixed sample latency or audio buffer, and allocates nothing while
processing. The nonlinear path is not oversampled, so alias products are
possible. There is no cabinet/IR path, mode bank, post-EQ, preset/UI/picker, or
live-host integration yet; this is not TRI-DRIVE DSP or sound parity.

`make -s test-three-band-drive` passes its focused native signal, parameter,
reset, bounds, and allocation checks. `make -s bench-three-band-drive` uses an
AMD Ryzen 9 5950X, GCC 13.3.0, CMake Release, 48 kHz stereo, 128 frames
(2.6667 ms callback budget), 3,000 warm-up calls, and 20,000 measured calls.
The latest isolated processor run reports:

| p50 | p95 | p99 | p99.9 | Maximum | Deadline misses | Process allocations | State | Fixed latency |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.0900% | 0.1129% | 0.1733% | 0.3169% | 1.1554% | 0/20,000 | 0 | 216 B | 0 frames |

These are processor-call timings on one desktop run, not total-chain,
browser/Windows, or target-device guarantees. Benchmark sampling exposes
rare scheduling outliers; no audio deadline miss occurred in this run.
Endpoint PCM is still decoded once at capture, processed in shared Float32,
and encoded once at final output; no effect performs per-stage ADC/DAC or PCM
conversion. The Windows WASAPI host route is now available with neutral drive
and gain defaults, prepared effect state, and a 256-frame wet transition on
bypass/re-enable. `make -s test-windows-three-band-drive` passed on local
prerecorded Guitar-TECHS DI at 48 kHz stereo/128 frames. Its latest 4,096-call
run measured p50/p95/p99/p99.9/max at 0.121/0.129/0.200/0.344/1.359% of the
2.6667 ms callback budget, with zero deadline misses or callback allocations;
effect state is 216 B and fixed algorithmic latency is zero. This is one
desktop processor/parser run, not physical WASAPI playback or a whole-chain
guarantee. The focused test verifies finite, audible output and no silent
blocks around bypass/re-enable. The MinGW `windows-cross-build` target passes
with the host and focused test target available. Browser/WASM now exposes ID
163 in Drive & fuzz and runs the same local stereo DI through the normal
AudioWorklet chain. HeadlessChrome 151 reports neutral output bit-identical to
dry, driven-minus-dry RMS 0.06575, zero fixed latency, a stable 200 B active
effect object, stable 103,907,004 B chain and 120,848,384 B WASM memory across
switches, and no Worklet restart or silent blocks. Its measured switch peak
step (0.01066) stayed below the dry baseline-based limit (0.02559). Browser
callback CPU is unavailable because the timer produced zero usable active-
effect samples; it is not inferred from native timings. The corresponding
native 20,000-call run measured p50/p95/p99/p99.9/max at
0.0990/0.1234/0.1534/0.3360/1.0811% of the 2.6667 ms budget, with zero
deadline misses, allocations, and fixed latency, and 216 B state. These are
separate native and browser measurements. Linux live-host integration, saved
preset support, and physical Windows endpoint playback remain open.

## TRI-DRIVE-inspired ThreeBandDrive voices (2026-12-19)

The existing partial ThreeBandDrive now has project-authored Mid voices
Soft/Tube/Grind/Fuzz and High voices Soft/Tube/Fizz. Soft/Soft with both drive
amounts at zero remains the safe neutral default. A selected voice uses the
same 10 ms parameter ramp as the band's other controls; tests cover mid-change
crossfades, finite output, partition invariance, and zero process allocations.
The browser/WASM picker exposes both controls and the Windows WASAPI live-host
CLI accepts initial voices. The current implementation does not persist voice
choices in presets and does not add a Linux or Android live-host route. These
project-authored curves do not copy ToneGrid source/assets and make no DSP or
sound-parity claim.

The default 1x path stays at base sample rate and adds zero fixed frames of
latency. Optional 4x Mid/High processing uses precomputed 17-tap halfband FIRs,
delays Low and the block-Mix dry leg to align with the measured 12-frame wet
latency, and crossfades the quality setting over 10 ms. Coefficients are built
outside the callback, with fixed bounded state and no process allocation. At
the endpoint, hardware conversion occurs once at capture and render; host PCM
is decoded once into the shared Float32 graph, then encoded once at final
output. Effects do not perform serial ADC/DAC or PCM conversion.

The following base-rate voice results were captured before the 4x state was
added. They retain the original 296 B processor-state size for that build and
are a historical comparison, not the current object's memory footprint.
On AMD Ryzen 9 5950X, GCC 13.3.0, CMake Release, 48 kHz stereo with 128-frame
callbacks (2.6667 ms budget), the benchmark used 3,000 warm-up plus 20,000
measured callbacks per profile. The table reports p95 processor-call time as a
percentage of one callback budget:

| Mid / High | p95 budget use |
| --- | ---: |
| Soft / Soft (default) | 0.1275% |
| Tube / Soft | 0.1493% |
| Grind / Soft | 0.1815% |
| Fuzz / Soft | 0.1849% |
| Soft / Tube | 0.1189% |
| Soft / Fizz | 0.1943% |
| Grind / Fizz | 0.1129% |
| Tube/Grind switching / Fizz | 0.1646% |

One Soft/Fizz timing outlier reached 19.9678% of a callback budget (about
532 microseconds) without missing the 2.6667 ms deadline. This is an isolated
desktop processor benchmark, not whole-chain or target-device timing.

### Optional 4x Mid/High quality path (2026-12-19)

The project-authored 4x path cascades two halfband stages around Mid/High
nonlinear shaping. Each stage uses 17 taps. Their total aligned latency is 12
frames (0.25 ms at 48 kHz); Low and the generic block-Mix dry leg are delayed to
match. The core blends between 1x and 4x over the existing 10 ms parameter
ramp, so changing quality does not switch the waveform abruptly. 1x remains the
safe default.

On the same Ryzen 9 5950X / GCC 13.3.0 Release setup (48 kHz, stereo, 128-frame
callbacks, 2.66667 ms deadline, 3,000 warm-up plus 20,000 measured callbacks),
the current object occupies 1,744 B in either quality mode. Every profile below
reported zero callback allocations and 0/20,000 deadline misses:

| Profile | Fixed latency | p95 callback-budget use | p99 | p99.9 | Maximum |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1x Soft/Soft | 0 frames | 0.1365% | 0.1706% | 0.3218% | 0.8340% |
| 1x Fuzz/Soft | 0 frames | 0.1871% | 0.2831% | 0.4943% | 4.4776% |
| 1x Soft/Fizz | 0 frames | 0.1673% | 0.2441% | 0.5006% | 9.7188% |
| 1x Tube/Grind/Fizz switching | 0 frames | 0.2025% | 0.2797% | 0.5228% | 1.2551% |
| 4x Fuzz/Fizz | 12 frames | 1.4869% | 1.9111% | 2.1462% | 2.7665% |
| 1x/4x quality switching | ramps between 0/12 | 1.3838% | 1.8522% | 2.2294% | 3.9462% |

The focused Windows WASAPI processor test, using the same 48 kHz stereo,
128-frame callback, reports 1,744 B effect state, 12-frame 4x latency, p95
1.544% and maximum 3.848% callback-budget use across 4,096 callbacks (10.923 s),
with zero allocations and missed deadlines. This is a portable host test on the
Linux build machine, not physical Windows-device timing. The MinGW cross-build
includes the Windows live host and focused test executable.

On a synthetic 7 kHz input with high-band drive 4 and Fizz, the isolated 13 kHz
alias component measured 0.077501 at 1x and 0.001331 at 4x, a 35.3007 dB
reduction in this specific probe. It is not a perceptual or all-signal guarantee.

HeadlessChrome 151 with the local prerecorded Guitar-TECHS stereo DI reports
1,576 B active effect state, 103,908,636 B chain memory, and 120,848,384 B WASM
memory. The actual 50% block-Mix output matches `0.5 × 12-frame-delayed dry +
0.5 × 4x wet` to maximum absolute error 1.49e-8. Live on/off at 50% block Mix
has maximum adjacent-sample step 0.01179 against a 0.02559 limit; surrounding
RMS stays nonzero, the Worklet does not restart, and the chain/WASM memories
remain stable. Browser callback CPU remains unmeasurable: only two active
samples were available, below the 64-sample minimum. The measured desktop CPU
values are not extrapolated to browsers or target devices.

HeadlessChrome 151 with the local prerecorded 48 kHz stereo Guitar-TECHS DI
verifies distinct selectable voice output (Grind/Fizz versus Tube/Tube RMS
difference 0.09808), bit-identical neutral output, and effect on/off continuity
on the same AudioWorklet: no silent blocks or restart; maximum adjacent-sample
step 0.00901 versus the 0.02559 limit. The active effect uses 284 B, chain
memory is 103,907,344 B, and WASM memory is 120,848,384 B across the smoke.
Browser callback CPU could not be measured from this run and is not inferred
from native timings. Physical listening, endpoint playback, saved-preset
integration, and Linux/Android live routes remain open.

### Bounded custom FIR core (2026-12-19)

The published native-only `ThreeBandDrive` core stores at most 512 finite mono
coefficients in the range [-16, 16] and rejects invalid replacements without
discarding the current coefficients. It is disabled by default, warms fixed
stereo history, and ramps enable/disable over 10 ms. It filters only the shaped
Mid+High sum; Low remains outside the FIR. Updating/clearing coefficients is a
stopped-processing operation, not a live callback action. This core has no file
loader, host UI, browser/WASM route, Windows route, Linux/Android route, or
preset persistence. It adds no partition/block buffering, but arbitrary impulse
group delay and phase remain unmeasured and unaligned with Low and dry audio.

`make -s test-three-band-drive` passes tap bounds/finite-value validation,
failed-replacement preservation, scalar stereo-reference output, block
partition invariance, default-off bit-identical output, bypass/re-enable
continuity, and zero process allocations. The benchmark uses an AMD Ryzen 9
5950X, GCC 13.3.0 Release, 48 kHz stereo, 128-frame blocks (2.667 ms budget),
3,000 warm-up callbacks, and 20,000 measured callbacks:

| Profile | State | p50 | p95 | p99 | p99.9 | Maximum | Deadline misses | Allocations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 512-tap FIR | 7,920 B | 3.253% | 4.044% | 4.286% | 5.002% | 7.400% | 0/20,000 | 0 |
| 4x + 512-tap FIR | 7,920 B | 5.259% | 5.651% | 6.655% | 7.976% | 65.355% | 0/20,000 | 0 |

The combined profile's 65.355% maximum was a 1.743 ms scheduling outlier and
remained below the 2.667 ms callback deadline. These are one-host processor
measurements, not browser, Windows-device, Android, or whole-chain guarantees.
The sample-level impulse delay is a property of the chosen coefficients and is
not yet compensated on the clean Low or block-Mix dry path.

### Seven-band post-EQ (2026-12-19)

The independent post-EQ processes the complete Low+Mid+High output sum after
the optional Mid/High cabinet FIR. It uses seven fixed-center peaking biquads
at 80, 180, 400, 800, 1,600, 3,000, and 5,000 Hz, project Q=0.707, ±12 dB per
band, a flat/zero-gain default, and 10 ms coefficient smoothing. The API
sanitizes non-finite values and bounds each band; fixed coefficient/state arrays
are prepared before processing. The native effect state is 8,544 B and the
active WASM effect state is 8,368 B. This EQ adds no fixed latency, audio
buffer, or process allocation. The surrounding optional 4x path retains its
12-frame alignment; the FIR's arbitrary phase/group delay is still not aligned
to Low or block-Mix dry, so this does not establish a fully phase-aligned
integrated cabinet.

`make -s test-three-band-drive` covers exact flat-default output after startup,
bounded/non-finite gains, frequency-selective response, smoothing and block
partition invariance, finite output, and zero process allocations.
`make -s test-windows-three-band-drive` covers WASAPI parser bounds, changed
output, fixed memory, and callback continuity. `make -s web-test-three-band-drive`
builds the current WASM chain and runs HeadlessChrome Play on the existing local
prerecorded Guitar-TECHS stereo DI, checking the neutral and active EQ bands,
4x dry/wet alignment, live effect switching, and stable memory. These are
automated signal/routing checks, not human listening.

The Ryzen 9 5950X Release benchmark at 48 kHz stereo/128 frames (2.667 ms
deadline; 3,000 warm-up and 20,000 measured callbacks) reports the following
whole-processor results:

| Profile | State | p50 | p95 | p99 | p99.9 | Maximum | Misses | Allocations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Seven-band post-EQ only | 8,544 B | 0.3101% | 0.3221% | 0.4309% | 0.6176% | 1.4348% | 0/20,000 | 0 |
| 4x Fuzz/Fizz + 512-tap FIR + post-EQ | 8,544 B | 4.4761% | 5.7448% | 6.5769% | 8.9200% | 15.3780% | 0/20,000 | 0 |

The Windows portable WASAPI processor run used 1.657% p95 of its 2.667 ms
callback budget across 4,096 callbacks, with 8,544 B state, 12 frames through
the surrounding 4x path, zero allocations, and no missed deadlines. This ran
on the Linux test host, not a physical Windows device. Browser callback CPU
could not be measured: the HeadlessChrome timer did not provide 64 usable
callback samples. Native and Windows percentages are not extrapolated to
browser, Android, or target devices. The browser smoke held effect state at
8,368 B and chain/WASM memory at 103,915,460/120,848,384 B, with no growth or
AudioWorklet restart during on/off switching. The existing single endpoint
decode, shared Float32 graph, and final endpoint encode remain in place; no
effect performs intermediate ADC/DAC or PCM conversion.

The 23 ordinary ThreeBandDrive controls now persist in native preset schema v1,
browser scene schema v17, and the browser native-v10 preset/share flow. The
browser requires all 23 typed base values; partial scene overrides are merged
against the base and checked for field types, ranges, choices, and at least
100 Hz between crossovers before mutation. The strict scene importer rejects
the new effect in older schemas, while older saved scenes without the effect
remain loadable. `make -s web-test-scene-share`, `web-test-preset-share`,
`web-test-diagnostics`, `web-test-three-band-drive`, and
`web-test-effect-switch-continuity-cached` pass with local prerecorded
Guitar-TECHS DI. The cached 1:06 continuity run kept the existing AudioWorklet
and chain/WASM memory stable through effect and preset changes. The active
browser effect state is 8,368 B; optional 4x processing still adds 12 frames
(0.25 ms at 48 kHz). Persistence adds 0% DSP callback work, no audio buffer,
fixed latency, endpoint conversion, or per-effect ADC/DAC. Browser callback CPU
remains unmeasured because only four timing callbacks were usable, below the
64-sample minimum.

A separate `make -s bench-three-band-drive` run at 48 kHz stereo/128 frames
measured p95 callback-budget use of 0.2659% for default Soft/Soft, 2.4267% for
4x Fuzz/Fizz, 4.0955% for the 512-tap Mid+High FIR, and 7.0794% for 4x plus FIR
and seven-band post-EQ. Each profile used 8,544 B state with no callback
allocations or misses in 20,000 calls. The table above is a separate earlier
run and retains its own percentile distribution. These are isolated native
processor timings, not a browser or target-device CPU estimate. Linux and
Android live-host controls, custom IR file import/replacement, measured
FIR-to-Low/dry phase alignment, and physical endpoint listening remain open.
This project-authored EQ is not a ToneGrid DSP or sound-parity claim; its source
reference is on the unmerged `feature/bassv1` branch.

## NAM A2 Full/Lite model quality (2026-12-20)

The project-authored native NAM runtime now exposes Full and Lite selection
for a loaded A2 model only when it implements `nam::SlimmableModel`. Full is
the default. The selected size is set on the control thread after model reset
and before prewarm or graph publication. Native preset NAM stage version 2
persists the choice and the exact model `AssetRef` SHA-256; mismatches reject
before Core model loading. Legacy stage version 1 stays Full. A1 and
non-slimmable A2 models are unchanged. This applies the supported NAM Core
interface and does not copy ToneGrid code or claim ToneGrid DSP parity.

`make -s test-nam-model-runtime test-preset-document test-preset-graph-runtime`
passes on the local prerecorded Guitar-TECHS DI. Coverage includes the default
Full choice, Lite selection, mismatched or missing hashes, native preset
round-trip, rejection of a copied identity, A1 rejection, and unchanged output
for non-slimmable A2. `make -s windows-cross-build` compiled all 147 targets
with MinGW; this is a compile check, not physical WASAPI playback.

The browser adds a Full-default selector and a stopped-playback reload path.
Native browser preset stage v2 stores the quality and exact model-file SHA-256;
legacy stage v1 remains Full. The local Guitar-TECHS/A2 HeadlessChrome test
verifies both modes, exact-hash preset application, mismatch rejection before
mutation, active-playback rejection, finite audible output, the existing
256-frame NAM enable/bypass transition, zero silent blocks, no Worklet restart,
and no additional chain-sized audio buffer. Chain/WASM/model lower-bound memory
is 103,965,664 / 120,848,384 / 58,780 B in both modes. The AudioWorklet timer
falls back to millisecond resolution, quantizing both browser CPU profiles too
coarsely to estimate incremental Full/Lite cost; no browser CPU reduction is
claimed. `make -s web-build`, `web-test-nam-model-worklet-current`,
`web-test-preset-library`, `web-test-diagnostics`, and
`web-test-effect-switch-continuity-cached` pass. Physical browser-device and
WASAPI playback remain untested.

The paired benchmark used the vendored A2 SlimmableContainer example and local
48 kHz stereo Guitar-TECHS direct input, 48 kHz stereo/128-frame blocks
(2.6667 ms budget), 1,000 warm-up and 5,000 measured callbacks, on an AMD Ryzen
9 5950X Release build. Each row is a separate process; host-load metadata was
not captured. The model's exact whole-file SHA-256 was checked for the quality
selection. The optional architecture-specific `weights_hash` claim was absent
and remains unverified.

| Selection | Load + prewarm | p50 | p95 | p99 | p99.9 | Maximum | Deadline misses | Weight payload | Reported memory lower bound |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Full | 17.8716 ms | 5.1125% | 5.9721% | 6.2124% | 7.6619% | 7.8981% | 0/5,000 | 56,068 B | 59,116 B |
| Lite | 11.2421 ms | 1.0140% | 1.0658% | 1.3767% | 1.6553% | 3.3886% | 0/5,000 | 56,068 B | 59,116 B |

Lite reduced p95 callback use by about 82% in this run. The weight payload and
reported memory lower bound are unchanged. Process RSS rose by 3,653,632 B in
the Full process and 3,686,400 B in Lite, including Core/runtime allocations;
this does not show a memory saving. These are one-host processor-call results,
not device DSP-meter or sustained-use guarantees. Both paths remain on the
existing Float32 graph with one input conversion and one final output
conversion; no per-effect PCM conversion, callback buffer, or fixed latency
was added.

### Hash-bound Cabinet IR preset graph (2026-12-20)

The native `cabinet-ir` stage binds a preset parameter to an exact
`impulse_response` AssetRef. The loader confines relative paths below the
preset asset root, rejects traversal and symlink/reparse components, reads at
most 16 MiB, hashes the encoded bytes, and decodes that same buffer as bounded
mono/stereo PCM16/24/32 or Float32 WAV (8–192 kHz, no more than two seconds).
Decode, resampling, normalization, and convolution preparation run before the
audio callback. The effect then processes the shared Float32 stream; it adds no
ADC/DAC boundary, per-effect PCM conversion, or algorithmic frames. The 256-
frame preset/scene switch and bypass regression has finite audible output,
bounded adjacent-sample steps, and zero callback allocations. Changed hashes,
missing files, hash-correct malformed WAVs, traversal, and symlink paths fail
without replacing the active graph.

`make -s test-preset-graph-cabinet-ir`, `test-preset-graph-runtime`,
`test-wasapi-preset-graph-processor`, `test-linux-jack-preset-graph`,
`test-xr1-cabinet-ir`, and `windows-cross-build` pass. The cross-build verifies
the shared runtime compiles with MinGW; it does not test Windows device
playback or a native library picker. Linux bridge tests verify that host path,
but an asset-bearing IR preset is not yet exercised through a live JACK
server. Android preset-graph integration is open.

This stage reuses the existing CabinetIr DSP. For the existing 2,048-frame
mono IR on a Ryzen 9 5950X Release build (48 kHz stereo, 128-frame callbacks,
2.667 ms budget), isolated p95 use is 2.03–2.39%, state is 467,704 B, and
algorithmic latency is zero frames. The two-second stereo case uses 3,565,136 B
state; its p95 is 3.08–3.44%, with p99 51.10–56.28%, p99.9 64.82–67.36%, and
repeat maximum 72.18–76.67%, with no deadline misses in the 10,000-callback
profiles. These are existing processor measurements, not an isolated graph
wrapper measurement.

On 2026-12-22, three `make -s test-wasapi-preset-graph-processor` runs measured
the portable WASAPI preset adapter with a generated local 2,048-frame mono WAV
and the existing Guitar-TECHS stereo DI. On an AMD Ryzen 9 5950X Linux Release
host, 48 kHz stereo/128-frame blocks (2.667 ms callback budget), with 2,000
warm-up and 20,000 measured callbacks per state, the whole-route p50/p95/p99/
max budget-share ranges were 0.012–0.0135/0.0135–0.024/0.01425–0.027/0.292162–
1.58629% bypassed and 1.73029–2.14579/2.2092–2.3667/2.5212–2.8287/4.53199–
27.5033% with Cabinet IR enabled. The enabled-minus-bypassed p95 difference
ranged from 2.19495 to 2.3532 percentage points. All six measured state runs
had zero wall-time deadline misses and zero callback allocations. Stable
bypass/active graph memory was 6,349/473,998 B, and the prepared two-graph
overlap was 476,291 B before off-callback reclamation. Four-block on/off
transitions stayed finite and audible and met the test's adjacent-sample
bound. These measurements include the portable graph wrapper and host
scheduling; they are not isolated Cabinet DSP cost or physical Windows timing.
`make -s windows-cross-build` passes, but physical Windows endpoint playback
and human listening remain open.

## Multiband Compressor v11/v18 complete saved state (2026-12-20)

Native preset schema v11 uses Multiband Compressor stage effect version 2 and
requires its complete 38-field state: crossover frequencies/slope and Auto A/R;
eight controls for each Low/Mid/High band; block output level, balance, and
Thru/Mute bypass; cross-band link and Low-band audio high-pass; Peak Maximize,
Mix, and three harmonic modes. Versioned native v1–v10 documents keep their
existing migrations. Native v10's five fields are retained and the 33 new
fields are filled from the existing processor defaults. Numeric bounds, choice
sets, booleans, and the minimum 10 Hz crossover gap are validated before a
document or graph change is accepted.

Browser scene schema v18 validates the same full current MBC shape. Each scene
slot preserves its source schema so existing v14–v17 partial MBC shapes retain
their original validation and migration rules; older scene formats do not gain
invented MBC fields. The browser RMS/Peak dropdown uses a different numeric
ordering from the native ABI, so initial Worklet setup and live updates convert
at the boundary. The complete state round-trips through the browser UI, scene
storage/share validation, native preset parser, and graph runtime.

This persists controls for the existing processor; it adds no processing stage,
per-sample algorithm, audio buffer, or fixed latency. The active MBC DSP state
remains 2,528 B native and 2,496 B browser/WASM. The serialized stage now carries
33 additional typed controls; JSON document/object overhead was not measured
and is separate from DSP state. Persistence itself adds no per-callback work,
but the incremental CPU cost of every possible non-default MBC control
combination was not isolated. Existing full-processor measurements remain the
baseline: p95 callback-budget use was 0.4609% Clean, 0.4170% Dist2, 0.4144%
Dist3, and 0.4586% while switching on the documented Ryzen 9 5950X Release
profile. These are whole-processor timings, not an incremental persistence
cost or a device guarantee.

The native prepared graph paths and browser AudioWorklet retain the existing
256-frame handoff. The local prerecorded Guitar-TECHS stereo-DI regressions
restore saved state with no silent transition blocks and no Worklet restart.
Input PCM is decoded once at the host input boundary, effects share Float32,
and output is encoded once at the final boundary; no per-effect ADC/DAC or PCM
conversion was added. Focused `make -s test-multiband-compressor
test-preset-document test-preset-graph-runtime
test-wasapi-preset-graph-processor test-linux-jack-preset-graph
web-test-scene-share web-test-preset-share
web-test-multiband-compressor-cached
web-test-mbc-peak-maximize-scene-cached
web-test-effect-switch-continuity-cached` passes. The Windows preset-host test
and MinGW cross-build also pass. Physical endpoint playback and human listening
remain manual.

## Native MBC profile selection (2026-12-21)

The Windows preset host now cycles the independently authored eight-profile
bank with `b`. Selection writes all 38 typed fields into the active base or
scene, preserves the stage enabled/bypass state and other stages, and enters
the existing prepared 256-frame graph handoff. Windows Save As can persist the
materialized preset values. Numeric profile matching uses an absolute 1e-7
tolerance for JSON double versus float-bank round trips; choice and boolean
values match exactly.

`make -s test-windows-preset-host-support` passes 12/12, including a decimal
round-trip profile-cycle case. `make -s test-wasapi-preset-graph-processor`
passes the local Guitar-TECHS DI profile handoff: every tested callback block
stays finite and non-silent, the largest adjacent sample step stays below
0.75, the scene bypass state remains true, retired graph memory is reclaimed
off callback, and callback allocations remain zero. The test calls the
portable WASAPI graph processor on Linux; physical Windows playback remains
manual. The MinGW host cross-build and its Wine CLI smoke also pass. The
existing Windows whole-MBC figures remain the processor baseline: 2,528 B
effect state and 11,472 B processor state, with p95 use of 1.04250% without
external sidechain and 1.25362% with it on the prior measured host. The new
selector adds no retained DSP state or steady-state sample work. The profile
selector has no persistent per-sample dispatch branch: the browser
applies its 38 values with one `multiband-compressor` Worklet message, while
Windows and Linux/JACK materialize candidate parameters and request the
prepared graph transition. This does not create a separate steady-state
selector DSP cost. MBC processing still varies with each profile's ordinary
parameter values. The eight project profiles now have whole-processor CPU
measurements below; these reflect MBC's parameter-dependent processing, not a
selector-only delta. Browser message-handler cost and temporary old/new graph
overlap memory remain unmeasured.

Linux/JACK exposes `mbc-profiles` and `mbc-profile <STAGE-ID> <PROFILE-ID>`
on its serialized host-control path. It maps all 38 typed fields into the
active base or scene, updates the process's in-memory preset for later scene
changes, and does not rewrite the loaded preset file. The host suite
`make -s test-linux-jack-host` passes 13/13. The graph suite
`make -s test-linux-jack-preset-graph` passes with the local Guitar-TECHS DI through an active-scene MBC profile
handoff: four blocks remain finite and non-silent, adjacent sample steps stay
below 0.75, callback allocations are zero, and the retired graph is reclaimed
off callback. The general route reports p95 at 0.02775% of a 2.6667 ms
callback budget with zero misses; that is not a profile-specific measurement.
Existing whole-MBC state is 2,528 B. Browser message-handler cost and temporary
old/new graph overlap memory remain unmeasured. The selector adds no DSP stage,
retained processor state, per-sample operation, or PCM conversion between
effects; JACK Float32 is mapped into and out of the shared Float32 graph.

### Eight project-profile whole-processor benchmark (2026-12-23)

`make -s bench-multiband-compressor` measures each entry from the canonical
eight-profile bank by passing that entry's typed `parameters` directly to the
existing `MultibandCompressor`. Before measuring, the benchmark checks the
ordered stable IDs and names and verifies that every one of the 38 browser ABI
values maps exactly to its typed field. Each profile uses active processing,
the block-input detector, and the same deterministic 48 kHz stereo input with
a 110 Hz fundamental and third harmonic. The run used an AMD Ryzen 9 5950X,
GCC 13.3.0, CMake Release, 128-frame callbacks (2.666667 ms budget), 3,000
warm-up callbacks, and 20,000 measured callbacks per profile. Timed regions
cover the whole MBC `process()` call; they do not include profile selection.

| Profile ID | Profile name | p50 / p95 / p99 / p99.9 / max (% of callback budget) | Deadline misses | Process allocations | Processor state | Fixed latency |
|---|---|---:|---:|---:|---:|---:|
| `neutral-default` | Neutral Default | 0.4185 / 0.6623 / 0.8336 / 1.5672 / 2.5006 | 0/20,000 | 0 | 2,528 B | 0 frames |
| `low-anchor` | Low Anchor | 0.5715 / 0.8644 / 1.1370 / 2.0097 / 3.0912 | 0/20,000 | 0 | 2,528 B | 0 frames |
| `pick-clarity` | Pick Clarity | 0.5633 / 0.7103 / 0.8862 / 1.0324 / 1.7828 | 0/20,000 | 0 | 2,528 B | 0 frames |
| `long-sustain` | Long Sustain | 0.4995 / 0.5925 / 0.8269 / 1.0500 / 4.1281 | 0/20,000 | 0 | 2,528 B | 0 frames |
| `slap-headroom` | Slap Headroom | 0.5412 / 0.7342 / 0.9135 / 1.1044 / 1.8113 | 0/20,000 | 0 | 2,528 B | 0 frames |
| `smooth-support` | Smooth Support | 0.4909 / 0.4999 / 0.8063 / 1.0421 / 1.6786 | 0/20,000 | 0 | 2,528 B | 0 frames |
| `bright-attack` | Bright Attack | 0.5524 / 0.5569 / 0.7632 / 1.0189 / 3.1865 | 0/20,000 | 0 | 2,528 B | 0 frames |
| `parallel-density` | Parallel Density | 0.5929 / 0.7654 / 1.0309 / 1.2822 / 1.9497 | 0/20,000 | 0 | 2,528 B | 0 frames |

The benchmark validated all eight IDs and all 38 value mappings. These are
single-run, host-only measurements of the existing compressor at different
settings, not the marginal CPU cost of a selector-only DSP path or a device
performance guarantee. Browser message-handler timing and temporary native
old/new graph overlap memory remain unmeasured.

## Global input gate and final output peak (2026-12-21)

The project-authored input gate runs after the global input trim and before the
replaceable effect graph. It is Off by default, uses a −62 dBFS default
threshold bounded to −80…−20 dBFS, 6 dB opening/closing hysteresis, 2 ms attack,
20 ms detector release, 30 ms hold, and 80 ms close release. Input peak is held
after trim and before the gate. Final output peak is held after the full route
and global output level. Gate state is fixed-size; this path adds no sample
workspace, callback allocation, ADC/DAC conversion, or fixed latency. Browser
route controls are persisted separately from preset/scene documents; native
Windows/Linux settings are persisted per user, while peak readings are
transient.

The focused local Guitar-TECHS DI browser test passes in HeadlessChrome 151 at
48 kHz. It checks the gate-open and gate-closed cases, confirms the pre-gate
input meter remains live when output is gated, confirms the tuner still reads
raw input, verifies tuner mute reaches the final output meter, and checks that
the AudioWorklet is not restarted by global-control changes. The existing
effect/preset/scene switching test also passes with the same Worklet. The
browser's 1 ms timer cannot establish a useful DSP CPU percentage; gate-only
browser CPU and memory deltas remain unmeasured. The observed full route/WASM
memory is 103,906,932/120,848,384 B and remains stable across those switches;
this is whole-chain memory, not a gate-specific allocation.

On the portable WASAPI processor test running on the local Linux Release host,
an empty 48 kHz stereo/128-frame graph measured p95 callback-budget use of
0.022125% with the gate off and 0.037875% with it enabled at the −62 dBFS
threshold, an observed difference of 0.01575 percentage points. Both runs had
zero deadline misses. This is not a physical Windows WASAPI measurement. A
focused Linux/JACK preset-graph test reports 0.02925% p95 of the 2.667 ms
callback deadline, 8,192 B workspace, zero callback allocations, and no misses
over 2,000 measured callbacks. These values describe one desktop Release host,
not sustained target-device performance. Android has only the existing
Float32/PCM16 boundary tests; no Android app gate or meter route is implemented.

## Browser session processed-WAV preview (2026-12-21)

The standalone session editor exposes a browser media player after its bounded
offline render succeeds. The player and download link share the same local WAV
Blob URL, so preview does not create a second encoded output or rerun the effect
graph. An invalid replacement range retains the prior valid preview. Project
revision conflicts and edits pause playback, remove the source, hide the player,
and revoke the stale Blob URL. No live input or AudioContext is opened by this
editor route. Browser media decoding and system endpoint output remain owned by
the browser/OS; their peak memory and playback latency are not measured here.

`make -s test-session-project-editor web-test-session-project-editor` passes
the waveform and editor Node suites (5/5 each) and 54 HeadlessChrome checks,
including local WAV playback, exact player/download URL reuse, invalid-range
preservation, and invalidation after edits and stale revisions. The editor adds
0% audio-callback DSP and 0 B callback audio memory. It does not process or
convert samples between effects; the preview is a separate browser-managed
playback of already-rendered PCM16 WAV.

## Final-output stereo correlation meter (2026-12-22)

The pinned ToneGrid main snapshot computes normalized L/R correlation from
Stereo Spread output blocks, smooths the block means with a 300 ms one-pole,
and publishes −1…+1. Idle or signal below its −100 dBFS mean-square floor
reports +1. Multifx labels its value “Correlation” because it measures the
complete final output bus, including every stage and the separate output route.
It is a diagnostic estimate, not a promise that every signal sums to mono
without cancellation.

Multifx folds the stereo sums into its existing final Float32 peak/RMS pass and
reuses the browser stats ring. This adds one float per 512 ring blocks (2,048 B)
plus fixed scalar state, with no audio buffer, processing allocation, new effect
stage, fixed latency, or endpoint/inter-effect conversion. Mono output reports
+1, and input-meter correlation tracking is disabled. This is a meter, not an
effect block; no per-effect DSP percentage is assigned, and its incremental
callback CPU was not isolated. HeadlessChrome 151 with local prerecorded
Guitar-TECHS stereo DI verifies the visible output reading and reports +1 for
the dual-mono bypass route. Native graph, WASAPI, and Linux JACK correlation
tests pass with zero callback allocations and no measured deadline misses.
Those whole-route measurements do not isolate meter-only CPU. Physical stereo
playback and target-device timing remain unmeasured.

## Native preset graph controller assignments (2026-12-23)

PresetGraphRuntime::set_controller_value accepts finite normalized positions
from 0 to 1 on the control thread and publishes them to saved linear controller
assignments. The current target subset is Clean Boost gain_db in the saved
0…24 dB range and Grunt Boost gain_db in the 0…20 dB range; assignments to
other effects or parameters reject during graph preparation. Inverted
assignments reverse the normalized position before mapping to the saved range.
Until a host sends its first position, the effect keeps the preset's saved
parameter value. Applying a new position changes the existing graph in place,
uses the effect's parameter handling, performs no graph rebuild, adds no fixed
latency, and adds no callback allocation. A value published while a prepared graph is pending is
copied to both current and incoming assignments so the existing 256-frame
handoff remains usable.

The Release benchmark used local prerecorded Guitar-TECHS DI, an AMD Ryzen 9
5950X, 48 kHz stereo, 128-frame callbacks (2.66667 ms budget), 5,000 warm-up
callbacks, and 100,000 measured callbacks. One Clean Boost gain assignment
raised reported graph memory from 140,670 B to 140,923 B (+253 B). The
controller callback profiles were:

| Profile | p50 | p95 | p99 | p99.9 | Max | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Saved assignment idle | 0.1151% | 0.1474% | 0.2862% | 0.4470% | 1.3212% | 0/100,000 |
| Position changes every callback | 0.1279% | 0.2029% | 0.3116% | 0.5119% | 1.9917% | 0/100,000 |

These are whole preset-graph callback times, including Clean Boost DSP, not an
isolated controller percentage or whole-application CPU use. The change-every-
callback profile is a single desktop run and does not establish low-end device
headroom. Native controller regressions check linear and inverted mapping,
finite continuous output, active/pending graph updates, no graph switch, and
zero callback allocations. The native preset-graph and Linux/JACK graph tests
pass; the Windows MinGW cross-build and Wine console smoke pass as well. The
Windows console host and Linux JACK CLI preserve saved controller
records but do not yet expose a physical MIDI/expression input route; their
offline graph validation omits assignments from its temporary validation
copy. Browser/WASM and Android do not yet wire this API.

## Helix Stadium Reel Distorted role coverage (2026-12-24)

The official Helix Stadium v1.5 notes list Reel Distorted controls but publish
no numeric bounds/defaults, transfer curve, topology, DSP use, or latency.
TabletFX adds a separate project-authored Drive & fuzz row at stable ID 164 /
display 165, disabled by default. Defaults are Saturation 0.24, Tape Speed
0.55, Texture 0.40, Low Cut 0 Hz, High Cut 0%, and Level 0 dB. Project bounds
are 0–100% for Saturation, Tape Speed, Texture, and High Cut; 0–300 Hz for Low
Cut; and −24…+12 dB for Level. The code uses a rational soft clipper, fixed
one-pole filters, static mono/stereo state, and 5 ms parameter ramps. This
provides role coverage only, not Line 6/Cartographer circuit, DSP, control, or
sound parity.

Native state is 152 B; active browser/WASM state is 144 B. Fixed latency is
zero frames, and the native process path allocates no memory or takes locks.
`make -s test-reel-distorted` passes default/bounds, neutral identity,
frequency shaping, finite-output, reset, partition/ramp, and zero-allocation
checks. `make -s test-windows-reel-distorted` passes the portable WASAPI
processor/parser checks, including preset defaults and recorded stereo-guitar
processing. `make -s windows-cross-build` compiled all 169 MinGW targets,
including the live host, portable test, and benchmark; this does not test a
physical Windows endpoint.

HeadlessChrome 151 Play used the repository-local prerecorded Guitar-TECHS
stereo DI at 48 kHz for 48,000 frames. Neutral enabled output is bit-identical
to bypass after the initial 1,024-frame comparison window. Driven and changed
control captures differ from their references (RMS 0.10979 and 0.05015).
The focused scheduled on/off test applies transitions near frames 1,792 and
10,368. Maximum boundary step is 0.01787 against a 0.02559 limit, and all
128-frame windows before and after both transitions remain above 0.0274 RMS.
The same Worklet stays active, with 144 B effect state, 103,907,516 B chain
memory, and 120,848,384 B WASM memory unchanged. The cached whole
`make -s web-test-effect-switch-continuity-cached` suite also passes; its
Reel case uses the standard 256-frame transition, measures a maximum step of
0.00673 against a 0.02483 limit, and reports stable state/memory and no
Worklet restart. These are automated local-browser switching checks, not a
real-time device guarantee.

Three serial Linux Release benchmark runs on an AMD Ryzen 9 5950X each used
48 kHz stereo, 128-frame callbacks (2.666667 ms budget), 2,000 warm-up calls,
and 20,000 measured callbacks per profile. The table reports the median of
the three runs for each percentile; all nine profiles had 0/20,000 deadline
misses. Percentages are of one callback budget and describe this isolated
processor, not application-wide CPU or manufacturer DSP use.

| Project profile | State | p50 | p95 | p99 | p99.9 | Median of run maxima | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Defaults | 152 B | 0.055875% | 0.084750% | 0.088125% | 0.339750% | 2.781070% | 0/20,000 per run |
| Neutral controls | 152 B | 0.031875% | 0.055875% | 0.071625% | 0.135750% | 0.445500% | 0/20,000 per run |
| Maximum project controls | 152 B | 0.070538% | 0.109500% | 0.114000% | 0.310538% | 0.980250% | 0/20,000 per run |

The max column includes scheduler outliers; one default-profile run reached
7.34044% of budget, still below one callback budget. The benchmark does not
measure browser callback CPU, the WASAPI endpoint, Android, other CPUs, or
combined-chain headroom. Human listening and sustained device timing remain
manual.

## Helix Stadium Brit Viceroy role coverage (2026-12-24)

The Helix Stadium v1.5 source lists Gain, Diodes, Bass, Mid, Treble, Volume,
and Level for Brit Viceroy, based on Marshall The Guv'nor. Numeric ranges,
defaults, clipping topology, DSP cost, and latency are not published in the
checked sources. TabletFX adds disabled-by-default, project-authored role
coverage at Drive & fuzz ID 165 / display 166. It is not a Line 6 or Marshall
algorithm, circuit, or sound-parity implementation.

Project defaults are Gain 45%, symmetric diode mode, flat three-band EQ,
Volume 75%, and Level 0 dB. Project ranges are Gain and Volume 0–100%, each
EQ band −12…+12 dB, and Level −24…+12 dB. The DSP uses a rational soft clipper,
fixed one-pole tone bands at 180 Hz and 2.2 kHz, a project-authored
Volume-dependent low-pass, and 5 ms control ramps. Native effect state is
176 B; active browser/WASM state is 168 B. Fixed latency is zero frames and
native callback processing allocates no memory or takes locks.

`make -s test-brit-viceroy` passes native defaults, neutral identity, diode
modes, Volume response, sanitization, reset priming, and zero-allocation
checks. `make -s test-windows-brit-viceroy` passes the portable WASAPI parser
and prerecorded-guitar processor regression (1/1). MinGW cross-build passes
all 172 targets, including the live host, portable test, and benchmark; this
does not exercise a physical Windows audio endpoint.

HeadlessChrome 151 Play uses the local Guitar-TECHS stereo DI at 48 kHz for
48,000 frames. The full rebuilt browser target reports dry RMS 0.04438 and
default output RMS 0.14878, with 0.17302 RMS difference from dry. Changed
controls produce 0.22688 RMS and 0.08011 RMS difference from defaults. The
256-frame switching check reports no silent transition blocks or Worklet
restart. Maximum enable step is 0.01455, bypass step is 0.00702, and state
remains 168 B; chain and WASM
memory remain 103,907,548 B and 120,848,384 B across the check.

Three sequential Linux Release runs on an AMD Ryzen 9 5950X use 48 kHz stereo,
128-frame callbacks (2.666667 ms budget), 2,000 warm-up calls, and 20,000
measured callbacks per profile. Table entries are medians of each metric
across the three runs; every run had 0/20,000 deadline misses. Percentages
describe this isolated desktop processor, not application-wide CPU, browser
callback CPU, or manufacturer DSP utilization.

| Project profile | State | p50 | p95 | p99 | p99.9 | Median of run maxima | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Defaults | 176 B | 0.069375% | 0.086250% | 0.112500% | 0.312375% | 0.992625% | 0/20,000 per run |
| Neutral controls | 176 B | 0.035250% | 0.035625% | 0.056625% | 0.184500% | 0.814913% | 0/20,000 per run |
| Maximum project controls | 176 B | 0.067500% | 0.084375% | 0.111788% | 0.263250% | 1.498160% | 0/20,000 per run |

Physical Windows playback, human listening, exact Stadium/firmware behavior,
and sustained target-device CPU/timing remain manual or unknown.

## ThreeBandDrive custom FIR reference-delay alignment (2026-12-24)

The native custom FIR now estimates group delay at the fixed 180 Hz Low/Mid
reference and rounds that estimate to the nearest sample. It applies the delay
to Low and to the block-Mix dry and bypass paths, keeping the existing 1x and
4x paths additive. A five-tap symmetric FIR test verifies its two-frame delay;
unsupported negative or undefined delay at the reference is rejected without
replacing a previously loaded FIR. This is reference-frequency latency
alignment, not full-band phase correction: phase and group delay may vary at
other frequencies, and fractional-sample alignment is not implemented.

The native caller must set or clear coefficients while processing is stopped;
the setter prepares the Low and dry-history vectors before audio resumes, and
processing does not allocate. The browser has a bounded local mono WAV importer
for PCM16/24/32 and float32. It requires an exact context sample-rate match,
does not normalize, trim, or resample, and caps the file at 1 MiB and the decoded
IR at 512 taps. Importing while audio is running only stages coefficients. Stop
and the next Play prepare a fresh WASM chain before playback; the current chain
and Worklet continue until then. The selection stays in browser memory for the
current session and is not saved in presets or shares. Active-chain live
replacement and Windows/Linux/Android FIR loaders or persistence remain open.

The fixed-latency effect-switch correction now has two paths: ordinary effects
retain the previous wet-difference fade and immediate dry input, while an effect
whose enabled path has non-zero fixed latency can anchor its transition to the
prior output when switching to or from its immediate dry/bypass path.
ThreeBandDrive opts into output anchoring only while its fixed-latency FIR/4x
path is present. This keeps the scoped fix from changing NAM startup, Rhythm
Tap tails, or other zero-latency effect semantics.

`make -s test-three-band-drive` passes the custom-FIR reference convolution,
Low alignment, loaded-disabled latency, block-Mix dry alignment, bypass, and
combined FIR+4x delay checks. It also verifies that unsupported replacement
preserves the accepted FIR and that callback processing allocates no memory.
The full `make -s test` run passes 265/265 CTests plus documentation, fixture,
and effect-descriptor validation. It includes the NAM startup passthrough and
WASAPI Rhythm Tap tail checks that caught an overly broad first transition
change; the final implementation restores ordinary wet-only behavior and opts
only the latency-bearing ThreeBandDrive path into output anchoring.

`make -s test-windows-three-band-drive` passes the portable WASAPI test; its
48 kHz stereo/128-frame 4x profile reports 8,648 B, 12 frames, 1.297% p95 of
the 2.667 ms callback budget, and zero allocations or 4,096-callback deadline
misses. `make -s windows-cross-build` links all 435 MinGW targets. Neither test
provides a Windows custom-FIR loader or verifies physical Windows playback.

The HeadlessChrome 151 `make -s web-test-three-band-drive-cabinet-ir` run uses
the local prerecorded Guitar-TECHS stereo DI plus a synthetic local 512-tap
mono float32 WAV through the normal file importer. The FIR is staged during
playback, leaves the current chain unchanged, and loads on the next Play after
Stop into a fresh WASM chain. Target latency is 13 frames (0.271 ms) at 4x and
one frame (0.021 ms) at 1x; the status remains at the 13-frame target during
the measured 1x/4x transition. Browser-reported ThreeBandDrive state is 8,420 B
without the fixture and 8,636 B with it. At both 1x and 4x, the largest adjacent
sample step during switches is 0.004441, below the matched-path reference plus
0.02 (0.024384); the same Worklet remains active, output stays non-silent, and
WASM memory is stable. Browser callback CPU is unmeasured: HeadlessChrome's
timer yielded only one usable callback and 0 ms resolution.

The final local native Release benchmark uses 48 kHz stereo, 128-frame blocks
(2.667 ms budget), 3,000 warm-ups, and 20,000 callbacks per profile. Every
profile recorded zero allocations and deadline misses. The default Soft/Soft
path uses 8,648 B and 0.2325% p95 callback budget. The 512-tap fixture has two
frames of estimated group delay; state is 8,888 B. Loaded-disabled FIR uses
0.2670% p95, active FIR 4.6599%, 4x Fuzz/Fizz plus FIR and seven-band EQ
6.2676%, and bypassed 4x plus FIR 2.2110%. These are isolated desktop
processor measurements, not whole-chain or target-device estimates. At 4x, FIR
and oversampling latency combine to 14 frames (0.292 ms at 48 kHz) in native;
the browser reports 13 because its measured 512-tap fixture has one frame of
FIR group delay.

### Native ThreeBandDrive FIR preset v2 (2026-12-24)

Native preset effect version 2 adds a dedicated coefficient array of at most 512
finite mono Float32 taps in [-16, 16], plus the exact sample rate for which the
coefficients were prepared. The custom FIR remains disabled by default. A
scene can toggle its enabled state when stored coefficients are present; a
scene cannot replace the coefficients. Version-1 ThreeBandDrive presets retain
their original 23 parameters and load unchanged. Version-2 document validation
rejects missing/invalid rates, non-finite or out-of-range taps, excess taps, and
an enabled FIR with no coefficients. The maximum Float32 tap payload is 2,048 B
per stage, excluding JSON and vector metadata. Graph preparation also rejects a
rate mismatch, including a fractional rate that would round to the stored rate,
and unsupported group-delay alignment before audio starts.

`make -s test-preset-document test-preset-graph-runtime test-preset-share`
passes. The local Guitar-TECHS graph test loads the saved coefficients, switches
to the saved FIR-enabled scene, checks finite audible output and bounded sample
steps, and counts zero audio-callback allocations. Stored taps and FIR delay
state are prepared off callback. This persistence adds no new per-sample
algorithm or callback CPU beyond the already measured FIR profiles above; it
does not add an ADC/DAC or PCM conversion. The graph test confirms that the
prepared FIR path uses more graph memory than a v2 stage without stored taps;
this checkpoint does not claim an exact memory delta. Native preset sharing
currently rejects the v2 FIR record rather than dropping it. Browser custom-FIR
import remains session-only until explicit attachment and local-copy save;
browser schema-v11 preset copies and portable preset shares preserve the v2
state. Browser scene sharing is a separate format and still omits this FIR.
Windows and Linux preset-host CLIs now import it offline with
`--set-stage-cabinet-fir STAGE-ID WAV on|off` and an explicit `--save-as`. Both
hosts accept mono PCM/float32 WAV only at the exact 48 kHz preset-host graph rate,
limit the FIR to 1–512 taps, and do not normalize or resample. They validate the
candidate graph before writing and preserve the source preset. Focused Linux
CLI tests and a MinGW/Wine Windows CLI test cover v1-to-v2 authoring, tap/rate
round-trip, explicit bypass, missing Save As, unsupported stage, wrong rate,
stereo input, and excessive tap count. This offline file operation adds 0%
audio-callback DSP, retained processor memory, audio buffering, endpoint
conversion, or playback latency; temporary importer memory and control-path
CPU/RSS are unmeasured. The MinGW cross-build plus Wine is not a physical
Windows endpoint test. Android has no app project/UI integration, and no new
preset-load CPU measurement or physical-device test is claimed. Browser preset
schema v11 and portable preset shares preserve this FIR state after the user
explicitly attaches a local WAV to a supported v2 stage and saves a local copy;
the browser scene-share package is a separate format.

### Browser FIR WAV-to-preset authoring (2026-12-24)

The browser keeps WAV import session-only until an explicit Attach action on a
loaded schema-v11 preset with exactly one ThreeBandDrive effect-v2 stage. The
existing bounded decoder still requires a local mono WAV no larger than 1 MiB,
1–512 finite taps, and an exact AudioContext sample-rate match; it does not
normalize, trim, resample, upload, or persist the file automatically. Attach
stages a cloned preset edit without mutating the loaded document or active
playback. The existing local preset-library Save action stores a new copy, and
the portable preset-share API round-trips its coefficients, exact rate, and
enabled state. Clear discards the unsaved attachment and restores any original
stored taps, base bypass, and scene override from the loaded preset.

`make -s web-test-three-band-drive-cabinet-ir` and
`make -s web-test-preset-edit-snapshot` cover attachment, bounded validation,
local copy save/reopen/delete, portable share, source immutability, and Clear
rollback with an existing different stored FIR and scene state. HeadlessChrome
151 on local prerecorded Guitar-TECHS DI reports 8,420 B effect state without
the test FIR and 8,636 B with it; this is effect state, not total browser/WASM
heap. The file/preset/share control path adds 0% callback DSP and 0 fixed
frames. Callback CPU remains unmeasured at HeadlessChrome's 0 ms timer
resolution. This does not add active-chain live FIR replacement, frequency-
dependent/fractional phase correction, Android app integration, or physical
playback/listening.

### Frequency-dependent and fractional-sample phase evaluation (2026-12-24)

The processor estimates group delay from the coefficient response at the fixed
180 Hz reference and rounds it to an integer frame. Group delay is the negative
frequency derivative of phase; for a general FIR it can vary with frequency
([definition](https://www.mathworks.com/help/comm/ug/group-delay.html)). The new
native regression `test_custom_cabinet_ir_reference_alignment_is_not_full_band`
checks both frequency dependence and integer rounding with synthetic FIRs at
48 kHz:

- For the asymmetric four-tap fixture `[0.8, 0.4, 0.1, 0.2]`, group delay is
  0.799649 samples at 180 Hz and 0.473325 samples at 5 kHz. The current setter
  rounds the reference to one frame; residual phase is 0.270158° at 180 Hz and
  11.300078° at 5 kHz against that delayed Low/dry path.
- For the symmetric four-tap fixture `[0.1, 0.4, 0.4, 0.1]`, group delay is
  1.5 samples at both frequencies. The setter rounds to two frames, leaving a
  half-sample offset; at 5 kHz its phase error is 18.75°.

These are controlled test vectors, not measurements of a user's cabinet IR or
listening results. Fractional-delay processing could reduce integer-rounding
error for a declared passband, but it adds a filter/state/CPU decision and does
not flatten the phase of a general frequency-dependent IR. A full-band claim
would need an explicit passband and phase-error bound, treatment of deep
response nulls, measured callback cost and latency, and actual-IR validation.
No DSP correction was added because the current low-latency API accepts
arbitrary FIRs without those constraints. Keep the 180 Hz reference-only claim;
physical playback and human listening remain manual.

### Project-authored Bass Attack Softener (2026-12-25)

The project-authored Bass Attack Softener is a limited role neighbor for the
Zoom B1on Defret label. Its two envelope followers identify transient rises and
reduce the high band above a one-pole tone split. It does not use pitch tracking
or model fretless slides. Zoom's ©2014 effect-list PDF lists Defret controls but
does not publish its transformation, defaults, DSP, or latency. No Zoom
algorithm, settings, DSP, or sound parity is claimed.

The disabled-by-default browser/WASM stage uses picker ID 166 / display 167 in
Instrument simulation. Defaults are Sensitivity 1.5×, Attack Softening 45%,
Tone 4,500 Hz, Mix 50%, Level 0 dB, and Smoothing 10 ms. Project ranges are
0.25–4×, 0–100%, 800–18,000 Hz (effective maximum also capped at 0.45× sample
rate), 0–100%, −24…+12 dB, and 0–100 ms. Native state is 128 B; active WASM
effect state is 120 B. Added fixed latency is zero and native/WASM processing
allocation counters report zero. The browser route reuses the existing shared
Float32 chain and adds no endpoint/inter-effect PCM conversion.

`make -s test-bass-attack-softener` passes CTest 1/1 for defaults, bounds,
transient-sensitive response, low-note preservation, stereo state,
partition/reset determinism, finite output, and zero process allocations.
`make -s web-smoke-bass-attack-softener` passes with local prerecorded
Guitar-TECHS stereo DI in HeadlessChrome 151: effect-on RMS difference from dry
is 0.0001493; zero-Mix maximum error is 3.53e-14; bypass maximum error is
1.06e-13; parameter change RMS difference is 0.004699; reset replay error is
zero. At frame 16,384, both enable and bypass apply at the requested capture
boundary, produce zero silent audible blocks, and retain the same Worklet.
This is route verification with guitar audio, not a bass-suitability result.
Native preset v11 and browser scene schema v22 persist the six controls and
enabled state. Browser-local preset save/reopen and portable-share checks pass;
the active Worklet applies both native base and scene values, then restores the
captured scene. Persistence changes no callback DSP, audio memory, fixed
latency, or processing allocations. Browser callback CPU remains unmeasured.

Three sequential `make -s bench-bass-attack-softener` Release runs on an AMD
Ryzen 9 5950X measured 20,000 callbacks after 3,000 warm-ups per profile at
48 kHz stereo/128 frames (2.666667 ms callback budget). Values are medians of
the three runs' per-run percentiles; profile ranges appear in parentheses.

| Profile | Native state | Fixed latency | p50 / p95 / p99 / p99.9 / max as % of budget | Deadline misses / run |
|---|---:|---:|---:|---:|
| Project defaults | 128 B | 0 frames | 0.071 (0.070–0.071) / 0.109 (0.107–0.112) / 0.122 (0.112–0.130) / 0.316 (0.311–0.433) / 4.244 (1.565–10.242)% | 0 / 20,000 in every run |
| Maximum Sensitivity, Softening, Tone, and Mix | 128 B | 0 frames | 0.071 (0.070–0.071) / 0.110 (0.088–0.110) / 0.113 (0.113–0.135) / 0.335 (0.330–0.360) / 2.208 (1.125–2.346)% | 0 / 20,000 in every run |

All profiles counted zero processing allocations. Host load exceeded 17 on 32
CPUs; the 10.242% maximum is a scheduler/host outlier, not an effect deadline
miss. These are contended-host diagnostics, not controlled-device timing or a
stable incremental-cost comparison. No browser CPU measurement is available
from this test. Native preset stage-v1 validation and prepared-graph scene
switching and browser scene/local-preset/share persistence now pass focused
tests. The offline renderer exposes the same six controls and passes endpoint,
zero-Mix, finite-output, frame-count, default-bypass, and invalid-range tests
with a deterministic synthetic bass-like transient fixture; this validates
command routing, not bass suitability. It reuses the existing 128 B processor
state, zero-frame-latency DSP, and zero-allocation process path.

The Windows WASAPI live host now accepts the same six bounded startup controls
and defaults the effect off. It uses the existing shared Float32 chain and its
preallocated 256-frame wet transition; no per-effect ADC/DAC or sample-format
conversion was added. The Windows live host has no preset load/save path, so
there is no Windows-specific persisted-state migration; native preset schema
v11 already validates and stores the effect controls and disabled state.
`make -s test-windows-host` passes 9/9 native CTests, and
`make -s test-windows-bass-attack-softener` builds the MinGW test and passes its
focused local Guitar-TECHS DI case under Wine. That case checks option bounds
and rejection, default bypass identity, active output, and the first four
callback blocks after both enable and bypass without a silent block. It reports
128 B effect state, zero fixed latency, and zero callback allocations.
Two 256-callback native smokes measured means of 2.852 and 3.923 µs (0.10696%
and 0.14710% of the 2.666667 ms budget); the Wine smoke measured 3.629 µs
(0.13608%). These scheduler-sensitive samples are host wall-time observations,
not Windows-device CPU measurements, percentile profiles, or target-device
guarantees. The recorded-bass fixture and human listening remain open.
Human listening and physical-device timing remain manual.

## Rock Box Dist isolated DSP measurement (UI-14d98)

Rock Box Dist is an existing project-authored picker ID 88 processor. UI-14d98
adds saved-rig, scene/share and recovery persistence, plus missing browser
effect-memory telemetry. It does not add a DSP stage or algorithm. Native state
is 88 B; active WASM effect state is 76 B. The processor has zero fixed
algorithmic latency and counted zero allocations in each native run. Persistence
does not add effect-state memory, callback processing, PCM conversion, or
latency.

Three sequential Release benchmarks ran 20,000 callbacks after 3,000 warm-ups
per profile on an AMD Ryzen 9 5950X at 48 kHz stereo / 128 frames (2.666667 ms
per callback). CPU is the isolated processor-call wall time as a percentage of
that callback deadline, not total-chain or device CPU. Each row is the median
of the three per-run percentiles; parentheses show the observed min–max range.

| Profile | State (native / WASM) | Fixed latency | p50 / p95 / p99 / p99.9 / max as % of callback budget | Deadline misses / run |
|---|---:|---:|---:|---:|
| Project defaults (Drive 0.5, Tone 0.5) | 88 B / 76 B | 0 frames | 0.0263 (0.0214–0.0266) / 0.0270 (0.0214–0.0401) / 0.0413 (0.0270–0.0518) / 0.1489 (0.0529–0.1500) / 1.0568 (0.3004–1.1393)% | 0 / 20,000 in every run |
| High Drive, dark Tone | 88 B / 76 B | 0 frames | 0.0214 (0.0210–0.0263) / 0.0368 (0.0214–0.0465) / 0.0416 (0.0405–0.0514) / 0.0521 (0.0450–0.1511) / 1.3673 (0.3060–13.9560)% | 0 / 20,000 in every run |

One run began while host load was 11.28/10.07/10.82 on 32 logical CPUs, with
three unrelated FFmpeg jobs active. The 13.9560% maximum is an isolated
scheduler outlier; it still completed below the 2.666667 ms deadline. Use the
percentiles as desktop diagnostics, not a target-device guarantee or a stable
incremental comparison against another effect. The HeadlessChrome playback
review reported the 76 B effect state, but its millisecond-fallback timer
quantized the effect-specific callback estimate to zero; browser CPU percentage
is therefore unavailable rather than zero-cost.

## Rock Box Boost isolated DSP measurement (UI-14d99)

Rock Box Boost is the existing project-authored picker ID 89 processor.
UI-14d99 adds saved-rig, scene/share, and recovery persistence; it does not add
a DSP stage or change the effect algorithm. Native state is 64 B and active
WASM effect state is 52 B. The processor has zero fixed algorithmic latency and
counted zero allocations in every native run. Persistence adds no processor
state, buffer, PCM conversion, or algorithmic latency.

Three sequential Release runs measured 20,000 callbacks after 3,000 warm-ups
per profile at 48 kHz stereo / 128 frames (2.666667 ms per callback). CPU is
the isolated processor-call wall time as a percentage of that callback
deadline, not total-chain or device CPU. Each cell is the median of the three
per-run percentiles; parentheses show the observed minimum–maximum range.

| Profile | State (native / WASM) | Fixed latency | p50 / p95 / p99 / p99.9 / max as % of callback budget | Deadline misses / run |
|---|---:|---:|---:|---:|
| Project defaults (Boost 0 dB, Level 0 dB) | 64 B / 52 B | 0 frames | 0.0124 (0.0113–0.0143) / 0.0128 (0.0116–0.0217) / 0.0158 (0.0120–0.0270) / 0.0232 (0.0229–0.0293) / 0.6372 (0.2884–1.5270)% | 0 / 20,000 in every run |
| Representative edit (Boost +8.4 dB, Level −4.5 dB, smoothing 73 ms) | 64 B / 52 B | 0 frames | 0.0143 (0.0113–0.0143) / 0.0191 (0.0146–0.0244) / 0.0278 (0.0221–0.0285) / 0.0304 (0.0244–0.0341) / 0.6521 (0.2078–0.8370)% | 0 / 20,000 in every run |
| Maximum controls (Boost +24 dB, Level +12 dB, smoothing 1,000 ms) | 64 B / 52 B | 0 frames | 0.0158 (0.0154–0.0158) / 0.0278 (0.0278–0.0278) / 0.0293 (0.0289–0.0293) / 0.0405 (0.0368–0.0409) / 0.6409 (0.4759–0.8528)% | 0 / 20,000 in every run |

All outputs were finite. Host load was not recorded; these are desktop
processor-call diagnostics, not controlled-device timing or an incremental
comparison against another effect. The HeadlessChrome persistence review
reported 52 B effect state, but its timer did not resolve effect-specific
callback time; browser CPU is unavailable rather than zero-cost. Listening
and physical-device timing remain manual.

## Stereo Panner preset persistence (UI-14d100)

The existing project-authored Stereo Panner at picker ID 90 now persists all
fourteen controls through saved-rig presets, schema-37 scenes, portable scene
shares, and tab-local recovery. Schema-36 scenes default the new stage; invalid
current-schema values are rejected. Opening a saved copy stays staged until
explicit Apply. No audio algorithm or processor was added by this persistence
checkpoint. The browser test reports 116 B of existing active effect state; it
did not isolate native processor state or run a new native benchmark.

No new DSP stage, effect buffer, host conversion, or fixed algorithmic latency
is introduced. The browser's 1 ms fallback timer is too coarse against a
2.667 ms callback to quantify the observed approximately 0.1–0.4% averages or
37.5% peak as panner CPU; report browser CPU as unavailable, not zero. These
values do not establish target-device performance. Six 390x844 and 1280x900
scene, Save Rig, and recovery screenshots were reviewed and removed through
exact reviewed-scratch plans. Linux HeadlessChrome is not a Windows endpoint or
physical-device playback test. Human listening and sustained target-device
timing remain open.

## Poly Sustain preset persistence (UI-14d101)

The existing project-authored Poly Sustain at picker ID 91 now persists all
six controls through saved-rig presets, schema-38 scenes, portable scene
shares, and tab-local recovery. Schema-37 scenes default the new stage;
incomplete or off-step schema-38 values are rejected. Opening a saved copy
stays staged until explicit Apply. This persistence checkpoint adds no audio
algorithm, processor, or effect buffer.

The browser harness reports 548,260 B for active Poly Sustain effect state in
this run. The previous published browser record was 548,140 B; the 120 B
difference is unisolated and is not attributed to the persistence changes.
The browser timer does not provide a reliable isolated CPU percentage. No new
native benchmark was run. Six 390x844 and 1280x900 scene, Save Rig, and
recovery screenshots were reviewed and removed through exact reviewed-scratch
plans. Linux HeadlessChrome is not a Windows endpoint or physical-device
playback test. Human listening and sustained target-device timing remain open.

## Step Filter Delay preset persistence (UI-14d102)

The existing project-authored Step Filter Delay at picker ID 92 now persists
all thirty-three controls through saved-rig presets, schema-39 scenes, portable
scene shares, and tab-local recovery. Schema-38 scenes apply project defaults;
incomplete, off-step, or inverted schema-39 cutoff values are rejected.
Opening a saved copy stays staged until explicit Apply. Persistence adds no
DSP stage, audio buffer, or fixed latency.

The browser harness reports 769,244 B of active effect state in this run. This
is not isolated to Step Filter Delay or attributed to the persistence change.
Its timer cannot resolve effect-specific CPU percentage, so CPU remains
unmeasured. No new native benchmark was run. Six 390x844 and 1280x900 scene,
Save Rig, and recovery captures were visually reviewed and removed through
exact reviewed-scratch plans. The recovery source card shows no selected file
because the harness injects local Guitar-TECHS audio. No Windows-specific
preset path changed and no new Wine run was performed. Human listening and
sustained target-device timing remain open.

## Volume/Pan preset persistence (UI-14d103)

The existing project-authored Volume/Pan at picker ID 93 now persists all
eleven controls through saved-rig presets, schema-40 scenes, portable scene
shares, and tab-local recovery. Schema-39 scenes apply project defaults;
missing or off-step schema-40 values are rejected. Opening a saved copy stays
staged until explicit Apply. Persistence adds no DSP stage, audio buffer, or
fixed latency.

The browser harness reports 76 B of effect state in this run. This is not
isolated to Volume/Pan or attributed to the persistence change. Its timer
cannot resolve effect-specific CPU percentage, so CPU remains unmeasured. No
new native benchmark was run. Six 390x844 and 1280x900 scene, Save Rig, and
recovery captures were visually reviewed and removed through exact
reviewed-scratch plans. The recovery source card shows no selected file because
the harness injects local Guitar-TECHS audio. No Windows-specific preset path
changed and no new Wine run was performed. Human listening and sustained
target-device timing remain open.

## Stereo Filter preset persistence (UI-14d104)

The existing project-authored Stereo Filter at picker ID 96 now persists all
thirty-nine controls through saved-rig presets, schema-41 scenes, portable
scene shares, and tab-local recovery. Schema-40 scenes apply project defaults;
missing or off-step schema-41 values are rejected. Opening a saved copy stays
staged until explicit Apply. Persistence adds no processor state, DSP stage,
audio buffer, or fixed latency.

The browser review does not isolate the existing Stereo Filter state or its
CPU. Its timer cannot resolve effect-specific CPU percentage, so CPU remains
unmeasured. No new native benchmark was run. Six 390x844 and 1280x900 scene,
Save Rig, and recovery captures were visually reviewed and removed through
exact reviewed-scratch plans. The recovery source card shows no selected file
because the harness injects local Guitar-TECHS audio. No Windows-specific
preset path changed and no new Wine run was performed. Human listening and
sustained target-device timing remain open.

## Step Tremolo preset persistence (UI-14d105)

The existing project-authored Step Tremolo at picker ID 97 now persists all twenty controls through saved-rig presets, schema-42 scenes, portable scene shares, and tab-local recovery. Schema-41 scenes apply project defaults; incomplete or off-step schema-42 values are rejected. Opening a saved copy stays staged until explicit Apply. The new preset/scene plumbing reuses the existing Step Tremolo processor and adds no processor state, DSP stage, audio buffer, or fixed latency.

This persistence review does not isolate existing processor memory or incremental callback CPU, so no new DSP percentage is claimed. No native benchmark or Wine run was performed. The unrelated existing Wine smokes remain Pick Burst 2.453 μs / 0.09199% and Bass Attack Softener 3.629 μs / 0.13608% of a 48 kHz stereo/128-frame budget; they are not Step Tremolo measurements. Six 390x844 and 1280x900 scene, Save Rig, and recovery captures were visually reviewed and removed through exact reviewed-scratch plans. Human listening and sustained target-device timing remain open.

## Deluxe Looper preset persistence (UI-14d106)

The existing project-authored Deluxe Looper at picker ID 98 now persists six
durable controls through saved-rig presets, schema-43 scenes, portable scene
shares, and tab-local recovery. Schema-42 scenes apply project defaults;
invalid current-schema values are rejected. Saved-copy review remains staged
until explicit Apply, and recorded loop audio and transport remain volatile.

`make -s web-test-rig-dlp` reports 46,080,128 B and a browser timer-quantized
0.097656% mean / 37.5% peak over 384 playback callbacks. That is an existing
effect playback observation, not incremental persistence CPU or a hardware
guarantee. Persistence adds no DSP stage, audio buffer, or fixed latency; no
incremental persistence CPU measurement was made. Windows-specific preset code
did not change and no Wine run was performed. Six 390x844 and 1280x900 browser
captures were reviewed; cleanup remains blocked after the direct move command
was refused by the command hook. No retry was made.
