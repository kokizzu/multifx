# Fender

### Tone Master Pro reverb control scope (REV-17, 2026-12-08)

The exact-model [Model Guide v1.1.100 / Rev. A](https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf)
names Mix/blend, predelay, decay, damping, tone, filtering, and Spillover
Switches on several reverb models, but the controls differ by model. For
example, Large Hall/Small Hall name Mix, Pre-Delay, Decay, Damping, Diffuse,
Hall Size, High/Low EQ, Mod Depth, Dispersion, and Spillover; Cloud names Mix,
Tone, Decay, Diffuse, High/Low Damp, Rate, Depth, and Spillover; Celestial
names Mix, Decay, Pitch 1/2, Pitch Decay, High Cut, Blend, and Spillover;
Shimmer names Mix, Decay, Damping, Diffuse, Feedback, High Pass Filter, and
Spillover. The guide gives no numeric ranges/defaults. Its Modulated Small/Large
Hall High/Low Cut controls are described as post-reverb shelving gain, not
cutoff-frequency controls.

Firmware notes currently list v1.8.87 dated 2026-11-23; that does not establish
the installed version. The v1.1.100 guide predates later reverb additions,
including Cirrostratus, Synthverb, Spectral, and the newer convolution entries;
their exact control tables were not verified here. A 2023 firmware note says
spillover was enabled by default on then-existing reverbs, not what every
current algorithm defaults to. The product page advertises preset-level delay
and reverb tail spillover; this is separate from an effect's block-bypass
switch. No Fender control ranges, DSP, latency, or defaults are inferred.

### Large Hall Diffuse — project-authored Hall Reverb mapping (2026-12-11)

The exact-model [Tone Master Pro Model Guide v1.1.100 / Rev. A](https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=55),
printed p. 53, lists Diffuse for Large Hall and describes it as adjusting the
build-up of echo density and reverb reflections. The guide publishes no
numeric range, default, transfer curve, allpass/network topology, DSP cost, or
latency. The current [firmware history](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates)
lists v1.8.87 dated 2026-11-23; its notes do not identify a Large Hall
Diffuse change, which does not prove unchanged behavior. Firmware installed
on any unit is unknown, and current Guide H applicability was not verified.

TabletFX adds a project-authored Diffuse control to the existing Hall Reverb
at Reverb picker ID 29 / display 30. Its 0–90% range maps linearly to the two
existing allpass stages' coefficient; 72% maps to the previous fixed 0.72
coefficient and remains the default. A 20 ms ramp smooths changes. The control
adds no delay storage, fixed latency, process allocation, picker row, or active
model. This is not a Fender numerical setting, topology, DSP, or sound-parity
claim. Native, browser/WASM local-guitar Play, Windows live-host, and
benchmark evidence is in `IMPLEMENTATION_CHECKLIST.md` and
`LATENCY_AND_QUALITY.md`.

### Large Hall Size — project-authored Hall Reverb control (2026-12-13)

The same exact-model Model Guide v1.1.100 / Rev. A, printed p. 53, lists Hall
Size for Large Hall and describes it as adjusting the size of hall reverb
reflections. It publishes no numeric range/default, mapping, algorithm,
topology, DSP cost, or latency. The current firmware-history page lists
v1.8.87 dated 2026-11-23; its release entry does not identify a Hall Size
change. This does not establish unchanged behavior or installed firmware, and
current Guide H applicability remains unverified.

TabletFX adds a project-authored 50–150% control to the existing Hall Reverb
at Reverb picker ID 29 / display 30; 100% reproduces the pre-control output
bit-for-bit. The implementation scales the existing comb and diffuser
reflection times, adjusts comb feedback to preserve the selected decay, and
ramps changes over 20 ms. Fixed buffers are allocated during construction for
the maximum setting: 267,508 B native and 267,204 B active browser/WASM state
at 48 kHz stereo. This adds 73,704 B native / 73,624 B browser state relative
to the prior build, but no picker row, fixed dry-path latency, or process-time
allocation. The control is role-inspired, not Fender settings, topology, DSP,
or sound parity. Native, browser/WASM local-guitar Play, Windows-host,
MinGW-build, and callback-budget evidence is recorded in
`IMPLEMENTATION_CHECKLIST.md` and `LATENCY_AND_QUALITY.md`.

### Large Hall High/Low EQ — project-authored Hall Reverb controls (2026-12-14)

The exact-model [Tone Master Pro Model Guide v1.1.100 / Rev. A](https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=55),
printed p. 53, lists HIGH EQ and LOW EQ for Large Hall and says they adjust the
high and low frequencies of the reverb reflections. The guide does not publish
numeric ranges, defaults, filter curves, pivots, internal placement, DSP cost,
or latency. The [current Fender firmware/app history](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates) lists
firmware v1.8.87 (2026-11-23) and Pro Control v1.8.11.10280 for Windows /
v1.8.11.10267 for macOS; its current release notes do not identify a Large
Hall EQ change. That is not proof of unchanged behavior or installed firmware.
The newer Model Guide H PDF could not be inspected, so its revision and control
applicability remain unknown.

TabletFX adds project-authored Low EQ and High EQ controls to the existing
categorized Hall Reverb at Reverb ID 29 / display 30. Both default to 0 dB and
range from −12 to +12 dB. They are one-pole complementary shelves on the wet
reflections, using project coefficient frequencies of 250 Hz (Low) and 5 kHz
(High) at 48 kHz; the High coefficient is clamped to 0.4×sample rate. They
reuse the existing 20 ms ramp. They run after the diffuser and before wet
ducking/mix; the direct path is untouched, and 0 dB bypasses the added filters
exactly. These ranges, frequencies, filter shape, placement, and defaults are
project choices, not Fender specifications or sound parity. No picker row,
fixed latency, or processing allocation is added. The two stereo filter states
increase complete effect state by 56 B: 267,564 B native and 267,260 B active
browser/WASM state at 48 kHz stereo. Automated evidence and callback-budget
measurements are in `IMPLEMENTATION_CHECKLIST.md` and `LATENCY_AND_QUALITY.md`.


### Large Hall Dispersion Switch — project-authored Hall Reverb control (2026-12-15)

The exact-model [Tone Master Pro Model Guide v1.1.100 / Rev. A](https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=55),
printed p. 53, lists a Large Hall DISPERSION SWITCH and describes it as
adjusting the amount of delay applied to low frequencies in the reverb trail.
It does not publish a delay amount/range, default, resolution, split/filter
law, topology, processing placement, DSP cost, or latency. Fender's official
firmware page checked 2026-12-15 lists v1.8.87 (2026-11-23); its current notes
do not mention this switch. This does not establish unchanged behavior or
installed firmware. The current official Model Guide H PDF could not be
inspected, so the newer guide's applicability remains unknown.

TabletFX adds a project-authored, default-Off wet-tail low-frequency delay to
the existing categorized Hall Reverb at Reverb ID 29 / display 30. It uses a
one-pole 250 Hz low-pass split, a fixed 4 ms delay on the low component, the
immediate high-frequency remainder, and the existing 20 ms blend ramp. The
direct dry path remains immediate; only the wet low component is delayed. The
fixed ring is allocated at construction regardless of switch state, processing
does not allocate, and the settled Off path skips its additional per-sample
work. At 48 kHz stereo, total state is 269,196 B native / 268,860 B active
browser/WASM, +1,632 / +1,600 B from the prior Hall EQ state. No picker row,
active-model count, or fixed dry-path latency is added.

Five paired 48 kHz stereo / 128-frame Linux Release runs on a Ryzen 9 5950X
measured median whole-Hall p50/p95 callback shares of 0.413%/0.419% Off and
0.499%/0.504% On against the 2.667 ms callback deadline. Per-run p95 ranges
were 0.417–1.096% Off and 0.502–1.112% On; two runs were heavily contended,
including a local Ollama process using about 16 CPU cores. The median p95
difference is 2.26 microseconds, or 0.085 percentage points of the callback
budget, but the overlapping ranges do not support a stable incremental CPU
claim. All profiles had finite output, zero callback allocations, and zero
deadline misses. These are project processor-call measurements, not Fender
DSP usage or device guarantees. Native, browser/WASM local-guitar Play,
portable Windows-host, and MinGW evidence plus manual limitations are in
`IMPLEMENTATION_CHECKLIST.md` and `LATENCY_AND_QUALITY.md`.

### Large Hall Mod Depth — project-authored Hall Reverb control (2026-12-15)

The exact-model [Tone Master Pro Model Guide v1.1.100 / Rev. A](https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=55),
printed p. 53, lists MOD DEPTH for Large Hall and describes it as adjusting
the modulation depth of the reverb trail. It gives no rate, range/default,
waveform, topology, placement, DSP use, or latency. Firmware history checked
2026-12-15 lists v1.8.87 dated 2026-11-23; its current notes do not mention
Large Hall Mod Depth. Current Guide H applicability and installed hardware
firmware remain unknown.

TabletFX adds project-authored late modulation depth to existing Hall Reverb
ID 29 / display 30: 0–100%, default 0%, fixed 0.25 Hz modulation with up to
±3 ms excursion on six late comb read positions, and the existing 20 ms
parameter ramp. Zero depth preserves the unmodulated output exactly. No new
picker row or delay buffer is added; the direct path remains immediate and
`process()` does not allocate. This does not claim Fender's rate, bounds,
topology, DSP, settings, or sound parity. At 48 kHz stereo the control adds
24 B to complete native and active WASM state. Five Linux Release runs measured
median whole-Hall p95 shares of 0.590% at 0% and 0.651% at 100%; overlapping
run ranges make incremental CPU cost inconclusive. Test and manual limitations
are in `IMPLEMENTATION_CHECKLIST.md` and `LATENCY_AND_QUALITY.md`.

### Large Plate High/Low Tone shelves (REV-03, 2026-12-10)

The exact-model [Model Guide v1.1.100 / Rev. A](https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=56),
printed p. 54, lists Mix, Decay, Diffuse, High/Low Damp, High/Low Tone,
Balance, and Spillover for Large Plate. The guide describes High Tone and Low
Tone as post-reverb high- and low-shelf gain. It does not publish their numeric
ranges, defaults, or shelf pivots. Low Damp is described as adjusting low
frequencies in the reverb, but the checked guide does not specify where that
control sits in the signal path; do not equate it with the post-reverb Low Tone
shelf.

Fender's current U.S. firmware history lists v1.8.87 dated 2026-11-23. Its
notes correct Virtual Capo and do not describe a Large Plate change. That does
not establish the installed firmware on any unit.

TabletFX extends its existing Plate Reverb with project-authored Low Tone and
High Tone controls, each −12…+12 dB and neutral at 0 dB. Fixed one-pole shelf
pivots at 240 Hz and 6.5 kHz, post-wet placement, and 20 ms parameter ramps
are project design choices, not Fender settings or DSP parity. The fields
default neutral in all users of the shared Plate processor, so Spectral,
Shimmer, and Celestial wrappers retain their previous defaults. Low Damp is
not implemented at this Tone-shelf checkpoint; its later implementation and
source limits are recorded below. The project has native, browser/WASM
local-guitar, Windows host, and MinGW cross-build checks; CPU and memory
results are recorded in `LATENCY_AND_QUALITY.md`. Listening and physical-device
behavior remain open.

### Large Plate Low Damp follow-up (REV-03, 2026-12-10)

The current official [Tone Master Pro Model Guide H](https://www.fmicassets.com/Damroot/Original/10146/OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf#page=104),
printed p. 102 (PDF p. 104), says Low Damp adjusts the amount of low
frequencies in the reverb. It does not publish Low Damp's numeric range,
default, curve, pivot frequency, or signal-path position. This role remains
distinct from Low Tone, which the earlier exact-model guide describes as a
post-reverb shelf. Guide H's date/revision is not exposed in its checked front
matter. Fender's current U.S. firmware history lists v1.8.87 dated
2026-11-23; its notes mention a Virtual Capo correction and no Large Plate
change. Installed firmware remains unknown.

TabletFX adds project-authored Low Damp to the existing Plate Reverb only:
−12…0 dB, default 0 dB, with a one-pole 240 Hz low shelf inside the feedback
network before the existing High Damp filter. The range, neutral default,
filter, pivot, placement, and 20 ms ramp are project design choices, not Fender
settings or DSP/sound parity. The added state is 88 B native and 84 B active
WASM versus the earlier Tone-shelves checkpoint; no delay buffer, fixed
latency, or processing-time allocation is added. Shared Spectral, Shimmer, and
Celestial wrappers keep Low Damp neutral. Focused tests cover response, bounds,
neutral identity, reset, and no allocation. `make web-test-plate-reverb`,
`make test`, Windows host tests, and the MinGW cross-build pass. Isolated
desktop CPU, memory, and browser Play measurements are in
`LATENCY_AND_QUALITY.md`. Human listening and physical-device behavior remain
open.

## Tone Master Pro

### Seamless Tap Tempo Delay global preference (2026-12-11)

Fender's official [firmware history](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates), checked 2026-12-11, says firmware v1.8.45 (2026-06-03) added a Global Settings preference for seamless Tap Tempo for Delays. At that release, Fender noted that Pro Control could not change the preference and it was available only on the Tone Master Pro screen. Firmware v1.8.58 (2026-07-15) added the preference to Pro Control's Global Settings > Preferences. The page currently lists firmware v1.8.87 (2026-11-23); its notes do not describe another change to this preference. This does not prove behavior is unchanged on all delay models or establish installed hardware firmware. Fender requires the Pro Control app and device firmware to be on the same release to communicate.

The checked source does not describe the tap estimator, supported tap interval/BPM range, tempo default, delay-model eligibility, transition algorithm, echo-history behavior, DSP, or latency. “Seamless” is Fender's feature label; it is not evidence for TabletFX's transition design.

TabletFX now has a session-level Project Tempo control in the browser/WASM app. It accepts project-authored 20–300 BPM values, estimates tapped tempo from the rolling median of up to four 200–3,000 ms intervals, and updates BPM on existing standard Delay ID 21 and Studio Pan Delay ID 123. The shared control does not enable or disable either block's tempo-sync switch or change its note division. The two block-local Tap Tempo buttons also update the shared BPM; each retains its existing local behavior of engaging the tapped block's sync mode. Standard Delay retargeting reuses its 10 ms delay-head transition and ring, preserving echoes already in flight. The shared value is browser-session state, not saved per preset; the application has no general preset save/load path. Other tempo-synced effects are not linked, and no all-delays global assignment or named Tone Master Pro model coverage is claimed. On Windows, the WASAPI host accepts T-key taps for the selected Standard or Studio Pan Delay, one effect at a time; this is not a simultaneous full-chain Project Tempo controller. The existing callback consumes tempo requests without allocation or locks. Memory, callback load, platform checks, and remaining manual work are recorded in `LATENCY_AND_QUALITY.md`.

### Studio Delay Tap Tempo UI (2026-12-13)

The exact-model [Tone Master Pro Model Guide v1.1.100 / Rev. A](https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=52),
printed p. 50, lists `Tap Division` as a Studio Delay control and describes
selecting a subdivision of the current tempo. It publishes no tap interval,
BPM range, division list, default, estimator, transition, DSP, or latency.
Fender's current downloads link a newer [Guide-H PDF](https://www.fmicassets.com/Damroot/Original/10146/OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf), but its
revision and Studio Delay table could not be read; do not infer its contents.

Fender's [firmware history](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates), checked 2026-12-13, lists v1.8.45
(2026-06-03) as introducing the global `Seamless Tap Tempo Delay` preference;
the release note initially said Pro Control could not change it. Firmware
v1.8.58 (2026-07-15) added that preference to Pro Control. The page currently
lists v1.8.87 (2026-11-23), whose notes do not name another Studio Delay
change. This global preference does not identify eligible delay models or
explain their tap algorithms; installed Tone Master Pro firmware is unknown.

TabletFX retains a block-local `Tap Tempo` button on the existing Studio Pan
Delay at Delay picker ID 123. It estimates a rolling median of up to four
intervals, accepts 200–3,000 ms (20–300 BPM), clears the estimate on an invalid
interval, and enables this block's existing tempo-sync mode. Its BPM also
updates the browser session's shared Project Tempo value and Standard Delay;
their sync switches and divisions remain independent. The separate shared
Project Tempo tap changes both BPM values without changing either sync switch
or division. This controller is session state, not saved per preset, and does
not link other tempo-synced effects. The Windows WASAPI live host accepts
T-key taps for the selected Standard or Studio Pan Delay, one effect at a
time. Its callback consumes a bounded atomic tempo request and adds no mutex,
allocation, delay ring, effect state, or fixed latency. This is project
behavior, not Fender's `Seamless` transition or a claim that every Fender
delay supports it. Browser, Windows host, CPU, and memory checks are recorded in
`IMPLEMENTATION_CHECKLIST.md` and `LATENCY_AND_QUALITY.md`; listening and
physical-device checks remain manual.

### Step Tremolo project coverage and Windows host (2026-12-11)

Fender's official [firmware history](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates), checked 2026-12-11, records Step Tremolo in v1.8.45 (2026-06-03), a step-effects crash fix in v1.8.58 (2026-07-15), and v1.8.87 (2026-11-23) as the current listed release. The notes do not publish Step Tremolo's parameter table, ranges, defaults, DSP, or tempo behavior. Installed Tone Master Pro firmware is unknown.

TabletFX's project-authored Step Tremolo remains at Modulation ID 97 with rate 0.05–20 Hz (4 Hz default), depth 0–1 (0.75 default), 1–16 steps (8 default), 16 editable levels (default pattern 1, 0.75, 0.5, 0.75 repeating), and 0–100 ms transition (4 ms default). The Windows WASAPI live host can select it with `--effect step-tremolo` and configure those project controls before audio startup. This reuses the shared processor, adds no picker row or active-model entry, and does not claim Fender control, DSP, or sound parity. Native state is 136 B; the effect adds no fixed latency or processing allocation. Browser, Windows-host, and CPU measurements are recorded in `LATENCY_AND_QUALITY.md`. Physical Windows playback and human listening remain manual.

### Stereo Harmonic Tremolo — Windows WASAPI route (2026-12-11)

Fender's [firmware history](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates) lists Stereo Harmonic Tremolo as introduced in v1.4.71 and currently lists v1.8.87 (2026-11-23); the installed device firmware is unknown. Fender's [feature description](https://www.fender.com/articles/instruments/tone-master-pro-firmware-update) says its frequency bands move between the left and right channels. Neither source publishes this model's numeric settings, crossover/modulation law, DSP, latency, or instance limit.

TabletFX's existing project-authored effect stays at Modulation ID 133 with Rate 0.05–15 Hz (3 Hz default), Depth 0–1 (0.55), Crossover 80–6,000 Hz (800 Hz, additionally capped at 0.45×sample rate), Stereo Width 0–1 (0.7), Mix 0–1 (0.65), and smoothing 0–100 ms (10 ms). The Windows host selects it with `--effect stereo-harmonic-tremolo`; CLI controls configure this project processor before runtime. No picker row or DSP is added by the route, and no Fender settings, DSP, algorithm, or sound parity is claimed.

`make -s test-windows-host` checks default selection, bounded CLI values, active callback output against the shared DSP, local Guitar-TECHS stereo DI, and zero callback allocations. At 48 kHz stereo/128 frames, the effect reports 136 B state; the processor object is 5,656 B. It adds no fixed sample delay. The 1,024-call Linux Release host-callback smoke measured p95/p99/max at 0.0694/0.0814/0.8734% of the 2.667 ms budget, with no deadline misses or callback allocations; this includes the host callback path and is not an isolated Windows endpoint or device measurement. The local guitar fixture's 48,000-frame output differs from dry at RMS 0.01818910 and matches the shared effect with 0.00000000 RMS error. The MinGW host and test binary build passes. Human listening, physical Windows playback, installed firmware, and target-device timing remain open; see `IMPLEMENTATION_CHECKLIST.md` and `LATENCY_AND_QUALITY.md`.

### Large Room Diffuse control role (REV-19, 2026-12-11)

The exact-model [Model Guide v1.1.100 / Rev. A](https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=56), printed p. 54, lists Diffuse for Large Room and describes it as adjusting the build-up of echo density and reverb reflections. It gives no range, default, transfer curve, or implementation topology. The current official [Model Guide H](https://www.fmicassets.com/Damroot/Original/10146/OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf) could not be inspected in the available document viewer, so continued applicability in Guide H is unverified. Fender's official [firmware history](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates), checked 2026-12-11, lists v1.8.87 dated 2026-11-23; its notes do not identify a Large Room Diffuse change. This does not establish unchanged behavior or installed firmware.

TabletFX adds a project-authored Diffuse control to existing Room Reverb ID 28 / Reverb display 29: 0–90%, default 68%, linearly mapped to 0.00–0.90 for the two existing allpass stages and smoothed over 20 ms. The 68% default retains the former fixed 0.68 coefficient. This is a control-role experiment using the project's Schroeder-style room effect; its mapping, range, default, topology, and sound are not Fender settings or parity. It adds no delay buffer, fixed latency, or processing-time allocation. Native/WASM memory and callback measurements are recorded in `LATENCY_AND_QUALITY.md`. Human listening and physical Tone Master Pro comparison remain open.

### Large Room High/Low EQ control roles (REV-20, 2026-12-11)

The exact-model [Model Guide v1.1.100 / Rev. A](https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=56), printed p. 54, lists High EQ and Low EQ for Large Room. It does not give numeric ranges, defaults, pivot frequencies, filter laws, or signal-path placement. The current official [Model Guide H](https://www.fmicassets.com/Damroot/Original/10146/OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf) could not be inspected in the available document viewer, so current applicability remains unverified. Fender's official [firmware history](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates), checked 2026-12-11, lists v1.8.87 dated 2026-11-23; its notes do not identify a Large Room EQ change. This does not establish unchanged behavior or installed firmware.

TabletFX maps those roles as project-authored post-reverb, wet-only one-pole shelves on existing Room Reverb ID 28 / Reverb display 29. Low EQ and High EQ each range from −12 to +12 dB with neutral 0 dB defaults; the project pivots are 280 Hz and 5.2 kHz, respectively, with 20 ms parameter ramps. The range, defaults, pivots, filter law, and placement are project choices, not Fender specifications or parity. Mix 0 preserves exact dry samples; the existing ±8 Stack wet-state cap still applies after EQ. This adds no picker row, delay buffer, fixed latency, or processing-time allocation. Native/WASM state growth, browser Play evidence, Windows checks, and isolated callback measurements are recorded in `LATENCY_AND_QUALITY.md`. Human listening and physical Tone Master Pro comparison remain open.

### Large Room low-frequency Dispersion Switch (REV-21, 2026-12-12)

The exact-model [Model Guide v1.1.100 / Rev. A](https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=56), printed p. 54, says the Large Room **Dispersion Switch** adjusts the amount of delay applied to low frequencies in the reverb trail. It gives no delay range, default, control resolution, filter/split law, topology, signal-path placement, DSP cost, or latency. The current official [Model Guide H](https://www.fmicassets.com/Damroot/Original/10146/OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf) could not be inspected, so current applicability is unverified. Fender's [U.S. firmware history](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates), checked 2026-12-12, lists v1.8.87 dated 2026-11-23; its notes correct a Virtual Capo semitone issue and do not mention Large Room Dispersion. This does not establish unchanged behavior or the firmware installed on any unit.

TabletFX adds a project-authored, default-Off Dispersion control to existing Room Reverb ID 28 / Reverb display 29. When enabled, a one-pole 250 Hz split routes the wet low-pass component through a fixed 4 ms delay while the high remainder stays immediate; the blend ramps over 20 ms. The direct dry path is unchanged, although the wet low component is deliberately shifted by 4 ms. Storage is allocated at construction so toggling does not allocate in the audio callback. At 48 kHz stereo this adds 1,632 B native and 1,600 B active WASM state relative to the immediately preceding frequency-decay checkpoint; total Room Reverb state is 117,720 B native / 117,476 B active WASM. These filter, delay, range, default, ramp, and placement choices are not Fender settings or algorithm/sound parity. The project adds no picker row or active model. Native, browser/WASM local-guitar Play, Windows host, MinGW, and benchmark evidence is in `IMPLEMENTATION_CHECKLIST.md` and `LATENCY_AND_QUALITY.md`. Physical comparison, listening, current Guide H applicability, installed firmware, and sustained device timing remain open.

### Large Room Room Size control role (REV-22, 2026-12-15)

The exact-model [Tone Master Pro Model Guide v1.1.100 / Rev. A](https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=56), printed p. 54 / PDF p. 56, says higher Large Room Room Size settings lengthen the internal delays and increase the perceived room size. It does not publish a numeric range, default, transfer curve, delay values, algorithm topology, DSP cost, or latency. The current official [Model Guide H](https://www.fmicassets.com/Damroot/Original/10146/OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf) could not be inspected in the available reader, so its applicability remains unknown. Fender's [firmware history](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates), checked 2026-12-15, lists v1.8.87 dated 2026-11-23; its notes do not mention Large Room Room Size. This does not establish unchanged behavior or the firmware installed on any unit.

TabletFX adds a project-authored Room Size scale to the existing Room Reverb at ID 28 / Reverb display 29: 50–100%, with 100% as the default. It scales the selected Small/Large comb-delay lengths while retaining the existing stereo offsets. At 100% the prior geometry is unchanged. Changing the setting reconfigures the comb geometry immediately, including an active tail, which can briefly change that tail's texture. The preallocated delay capacity remains unchanged; Room Size adds no delay buffer, fixed dry-path latency, or processing-time allocation. Native processor memory_bytes() remains 117,720 B; the active browser/WASM effect reports 117,480 B, 4 B above the previous 117,476 B report. Values, scale, default, and implementation are project choices, not Fender settings, DSP, algorithm, or sound parity. No picker row or active-model membership changes.

The 48 kHz stereo callback-budget measurements and fixture-specific browser output checks are in LATENCY_AND_QUALITY.md and IMPLEMENTATION_CHECKLIST.md. Human listening, physical Tone Master Pro comparison, Guide H applicability, installed firmware, physical Windows output, and sustained target-device timing remain open.

### Greer Amps Lightspeed overdrive role (DRV-24, 2026-12-09)

Fender's official firmware history says v1.8.85 (2026-11-18) officially
rebranded the existing Lightyear Overdrive as **Greer Amps Lightspeed**. The
same page currently lists v1.8.87 (2026-11-23), with no later Lightspeed
behavior change in its notes. This identifies an effect in Tone Master Pro
firmware; it does not establish the installed firmware on any unit.

Greer Amps' 2026 Lightspeed Owner's Manual, page 4, gives the control roles:
Loudness sets overall effect output volume; Drive sets gain/overdrive; Freq
sets the overall frequency range, with center close to flat and clockwise
brighter; the footswitch toggles the effect. Greer's product page describes
touch-sensitive response and smooth clipping. Neither source gives numeric
control ranges/defaults, DSP use, latency, model topology, or a digital
algorithm. No Tone Master Pro control table for the renamed model was verified
in this pass.

TabletFX adds a separate project-authored Drive & fuzz effect using a bounded
rational soft clipper, complementary first-order tone tilt, and output gain.
Drive 25%, Freq 50%, Loudness 0 dB, and 10 ms smoothing are project defaults;
its values, processing, CPU cost, and sound are not Greer/Fender settings or
parity. It is disabled in a new chain, adds zero fixed sample latency, uses
fixed state, and performs no processing-time allocations. Isolated desktop
callback measurements are in `LATENCY_AND_QUALITY.md`; they are not Fender DSP
percentages or target-device guarantees.

Sources: [Tone Master Pro firmware history](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates)
(v1.8.85 rebrand; current listed v1.8.87) · [Greer Lightspeed Owner's Manual](https://cdn.shopify.com/s/files/1/0267/1537/files/LIGHTSPEED-MANUAL-mid.pdf?v=1767410264)
(©2026, p. 4) · [Greer Lightspeed product page](https://www.greeramps.com/products/lightspeed).

### Grunt Boost — Tone Master Pro (2026-12-14 source check)

Fender's release notes list Grunt Boost as a new Stompbox effect in Tone Master
Pro firmware v1.8.45 (2026-06-03). Its current firmware page lists v1.8.87
(2026-11-23); that later release does not call out a Grunt change. Fender's
update article describes Grunt as a single-knob high-gain boost that tightens
the low end and provides up to +20 dB. Neither source specifies the knob's
printed name, taper, default, low-end filter curve/cutoff, circuit or digital
algorithm, DSP use, latency, or channel behavior. The v1.8.45 introduction is
not evidence of the firmware installed on any unit.

Sources: [Tone Master Pro update article](https://www.fender.com/articles/instruments/the-latest-tone-master-pro-update-is-here)
(single-knob, low-end tightening, up to +20 dB) · [Tone Master Pro firmware
history](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates)
(v1.8.45 effect listing; current listed v1.8.87 dated 2026-11-23).

### EQ-5 Parametric band bypass controls (EQ-5, 2026-12-09)

The exact-model Tone Master Pro Model Guide H, printed p. 120, lists a per-band
BYPASS control and the EQ-5 filter choices Low Cut, Low Shelf, Peaking, High
Shelf, and High Cut. The table establishes those control roles, not their
numeric ranges/defaults, bypass-state defaults, filter topology, DSP use, or
latency. The PDF asset is Model Guide H; its firmware/revision applicability
was not established from the accessible revision text. Fender's firmware
history lists v1.8.87 dated 2026-11-23. It records a v1.8.58 correction to the
EQ-5 Band 5 label when Low Cut or High Cut is not selected, but v1.8.87's notes
do not mention EQ-5. Installed device firmware remains unknown.

TabletFX implements per-band bypass on its existing Five-band Parametric EQ,
Equalizer picker ID 59. All five project bands start enabled with neutral 0 dB
gain, preserving the existing sound by default. A live checkbox change uses a
project-authored 5 ms linear crossfade between that band's filtered and dry
signal. It adds no fixed latency or processing-time allocation. The current
native object state is 880 B and active browser/WASM effect state is 872 B;
neither is a Fender DSP measurement. On an AMD Ryzen 9 5950X Release build at
48 kHz stereo with 128-frame callbacks, five active bands measured
0.2119/0.2873/0.3405/2.0615/15.5580% p50/p95/p99/p99.9/max of one 2.667 ms
callback budget. Three active bands with two bypassed measured
0.1001/0.1707/0.2036/0.4628/1.9422%; all bands bypassed measured
0.0008/0.0011/0.0011/0.0011/0.0169%. These are isolated host processor-call
measurements, not Tone Master Pro DSP use or target-device guarantees. A
focused local prerecorded-guitar browser Play test confirms the live control
changes captured output; native tests cover smooth, chunk-independent ramps,
independent bands, exact all-bypassed passthrough, and zero allocations. The
Windows live host exposes startup states and an audio-thread runtime setter;
its automated parser/processor tests and MinGW cross-build pass. Listening,
physical-device comparison, and sustained Android/Linux/Windows timing remain
manual.

Sources: [Tone Master Pro Model Guide H, English](https://www.fmicassets.com/Damroot/Original/10146/OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf)
(printed p. 120) · [Tone Master Pro firmware history](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates)
(v1.8.58 EQ-5 Band 5 label fix; current listed v1.8.87, 2026-11-23).

### Shimmer, Celestial, and Spectral pitch roles (REV-10, 2026-12-08)

The reviewed Tone Master Pro Model Guide v1.1.100 / Rev. A describes Shimmer
Reverb as reverb with a two-octave pitch shift and names Mix, Decay, Damping,
Diffuse, Feedback, High Pass Filter, and Spillover Switch. It does not say
whether either pitch voice can be shifted downward, and gives no pitch interval
controls, numeric bounds/defaults, DSP percentage, or effect latency. Celestial
has Pitch 1, Pitch 2, Pitch Decay, and Blend roles, but the guide does not
establish a lower-octave setting from those names alone. The newer Spectral
Reverb is described in firmware material as pitch-shifted, without a published
direction or interval table. Damping/high-pass controls remain filtering roles,
not evidence of downward pitch shifting.

The official update history listed v1.8.87 dated 2026-11-23 when checked
2026-12-08; this is not evidence of installed firmware and did not resolve the
Shimmer direction/range questions.

Sources: [Tone Master Pro Model Guide v1.1.100 / Rev. A](https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf);
[firmware and Pro Control App updates](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates).

### Celestial Reverb zero-pitch behavior and project stability (REV-18, 2026-12-08)

The Model Guide v1.1.100 / Rev. A, printed p. 56, lists Mix, Decay, Pitch 1,
Pitch 2, Pitch Decay, High Cut, Blend, and Spillover. It gives no numeric
ranges/defaults, pitch-tracking or polyphony specification, feedback equation,
DSP cost, or latency. Fender's v1.3.74 release notes (2024-06-03) explicitly
fixed Celestial Reverb self-oscillation when Pitch 1 or Pitch 2 is set to
0.00. The current published firmware is v1.8.87 (2026-11-23), whose notes
mention a Virtual Capo correction and no Celestial change; the installed
hardware firmware remains unknown.

TabletFX has a separate project-authored feedback design. A native regression
reproduced output growth at zero pitch and high Pitch Decay. The project now
fades each voice's feedback contribution across the first semitone and splits
the return gain to keep coherent feedback bounded. These are project stability
choices, not an inferred Fender algorithm or proof of matching its fix. The
near-unison behavior, default-off spillover, values, and topology remain
project-authored. See `LATENCY_AND_QUALITY.md` for isolated desktop timing and
memory; no manufacturer DSP figure is published.

Sources: [Tone Master Pro Model Guide v1.1.100 / Rev. A](https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf)
(printed p. 56); [official firmware history](https://support.fender.com/hc/en-gb/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates)
(v1.3.74 and current v1.8.87).

### Creative effects and pitch processing

#### Large Room as an adjacent ambience role (2026-12-08)

The accessible Tone Master Pro Model Guide v1.1.100 / Rev. A, printed p. 54,
lists **Large Room** with Mix, Pre-Delay, Decay, Damping, Diffuse, Room Size,
High EQ, Low EQ, Dispersion, and Spillover. This is a documented large-room
ambience role, not a Chamber model and not evidence that the algorithms are
interchangeable. The guide gives no bounds/defaults, algorithm topology,
DSP use, or latency for these controls.

#### Large Room High/Low EQ roles (2026-12-11)

The same guide names High EQ and Low EQ for Large Room, but publishes no
numeric ranges/defaults, shelf pivots, filter law, or exact placement. The
current Guide H PDF could not be inspected in the available viewer. The
official firmware history lists v1.8.87 dated 2026-11-23 and does not mention
a Large Room change; this does not establish current behavior or firmware on
an individual unit.

TabletFX maps the two names onto project-authored low- and high-shelf filters
on the wet return of its existing Room Reverb at Reverb ID 28 / display 29.
The project uses ±12 dB bounds, neutral 0 dB defaults, 280 Hz and 5.2 kHz
fixed pivots, and 20 ms linear-gain ramps. These ranges, pivots, filter law,
and wet-only placement are project choices, not Fender settings or evidence
of Fender topology, DSP cost, latency, or sound parity. The direct path stays
bit-exact at Mix 0; Stack retains its project-authored ±8 wet cap. No picker
slot or delay buffer is added. Measured host cost, state bytes, and automated
coverage are in `LATENCY_AND_QUALITY.md` and `IMPLEMENTATION_CHECKLIST.md`.

Fender's firmware history currently lists v1.8.87 dated 2026-11-23; its
release notes describe a Virtual Capo correction and do not mention Large
Room or Chamber. That does not establish unchanged behavior or the firmware
on any particular unit. The newer Model Guide H noted below was not accessible
for a current Large Room control-table check.

The same v1.1.100 / Rev. A guide lists **Large Plate Reverb** on printed p. 54.
Its Balance control blends early and late reflections; Diffuse controls echo
density/reflections. Its other listed controls are Mix, Decay, High Damp, Low
Damp, High Tone, Low Tone, and Spillover. This is an early/late balance within
a plate reverb, not a standalone Early Reflections effect. The guide does not
publish numeric bounds/defaults, DSP use, or latency for these controls. The
guide's applicability to current firmware and the firmware installed on any
specific unit remain unknown.

TabletFX's Chamber Reverb is an independent project-authored ambience
processor. It does not claim Tone Master Pro Large Room settings, DSP, latency,
or sound parity.

Sources: [Tone Master Pro Model Guide v1.1.100 / Rev. A](https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=54) — printed p. 54; [Fender firmware history](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates) — v1.8.87, 2026-11-23.

#### Spring reverb models (2026-12-08)

The accessible English Tone Master Pro Model Guide v1.1.100 / Rev. A lists
`'63 Spring Reverb` with Mixer, Dwell, Tone, and Spillover; `'65 Spring
Reverb` with Reverb, Tone, and Spillover. It separately lists `'63 Spring
Reverb Convolution` and `'65 Spring Reverb Convolution`. The guide states that
presets can use only one convolution reverb at a time, including amp-built-in
convolution. It publishes no numeric bounds/defaults or DSP/latency values for
these entries. Fender's current listed firmware is v1.8.87 dated 2026-11-23;
the installed firmware on any unit is unknown. Do not transfer the convolution
models' controls or instance constraint to the non-convolution spring models.

The guide describes the ’63 Mixer and ’65 Reverb as the reverb/dry balance. The
’63 Dwell sets signal level entering the circuit and affects decay length; both
models list Tone as the amount of treble heard in the reverb and Spillover as
continuing the reverb after bypass. Its control table gives no numeric ranges
or defaults.
Fender's current English Model Guide H is linked in the downloads, but its
revision and spring tables were not readable in this source pass; the firmware
history checked 2026-12-12 lists v1.8.87 and does not mention a spring Tone
change. Installed firmware remains unknown.

TabletFX adds project-authored **Wet Tone** to existing Reverb ID 31: −12…+12
dB, neutral at 0 dB, applied only to the wet return using a one-pole high shelf
with a project-selected 6.5 kHz pivot and 20 ms smoothing. The setting changes
no picker membership, buffer size, or fixed latency. These numeric choices,
filter law, and response are project design, not Fender settings or sound
parity. Callback and memory measurements are in
[`LATENCY_AND_QUALITY.md`](../LATENCY_AND_QUALITY.md); human listening and
physical Tone Master Pro comparison remain open.

These source entries establish distinct spring and convolution roles, but do
not establish a project sound or parameter match. See the [Model
Guide](https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf)
and [firmware history](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates).

#### Tube Bias Tremolo — documented controls and project coverage (2026-12-07)

The accessible English Tone Master Pro Model Guide v1.1.100 / Rev. A, printed p. 33, identifies Tube Bias Tremolo and lists Speed, Tap Division, Intensity, and Level. Speed controls tremolo rate; Tap Division chooses a subdivision of the current tempo; Intensity adjusts depth. The guide does not publish numeric bounds/defaults, waveform, modulation law, DSP cost, latency, or instance limits. The live firmware history currently lists v1.8.87, dated 2026-11-23; its notes do not mention Tube Bias Tremolo. Installed device firmware is unknown.

TabletFX adds a portable project-authored sine-amplitude tremolo at Modulation picker ID 154 / display 155, disabled by default. Project defaults are Speed 4 Hz, Intensity 55%, tempo sync off, quarter-note division at 120 BPM, and Level 0 dB. Tempo Sync/BPM and all ranges, defaults, smoothing, and DSP are local design choices. The native object uses 216 B; active browser/WASM effect state is 180 B and disabled state is 0 B. It adds no fixed latency and allocates nothing during processing. Focused native, local-guitar browser Play/control/memory, Windows MinGW cross-build, and callback benchmark checks pass. This is control-role coverage, not Fender DSP, settings, or sound parity. Manual listening and device timing remain open.

The Windows WASAPI live host now selects the existing project effect with
`--effect tone-master-tube-bias-tremolo`. CLI controls expose project Speed
0.05–20 Hz (4 Hz default), tempo sync (Off), tempo 30–300 BPM (120 BPM), the
supported note divisions (quarter default), Intensity 0–1 (0.55), and Level
−24…+12 dB (0 dB). These settings and bounds are project choices. The route
adds no picker row or active-model entry and makes no Fender settings, DSP, or
sound-parity claim. `make -s test-windows-host` checks defaults, parser limits,
the shared processor callback, and local Guitar-TECHS DI; `make -s
windows-cross-build` builds the MinGW host/test binary. At 48 kHz stereo/128
frames, the effect uses 216 B state and the host processor object is 5,712 B.
The Linux Release callback smoke used 0.0994/0.1189/0.5828% of the 2.667 ms
budget at p95/p99/max, with no misses or allocations and zero added sample
latency. Physical Windows playback and target-device timing remain manual.

Sources: [Tone Master Pro Model Guide, v1.1.100 / Rev. A](https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=35) · [Fender firmware history](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates).

#### Diatonic Harmonizer Pitch range — project-authored extension (2026-12-15)

The exact-model Tone Master Pro Model Guide v1.1.100 / Rev. A, printed p. 67
(PDF p. 69), lists Mix, Pitch, Key, Tone, Scale, Delay, Feedback, Tap
Division, and a Spillover switch for the Diatonic Harmonizer. It describes 22
Pitch options from −1 octave to +2 octaves, 12 Key choices, and nine modal
Scale choices, and says the effect typically works best with single notes.
The guide does not list all 22 Pitch values or publish numeric defaults,
tracking quality, latency, or DSP use. The newer Model Guide H is linked by
Fender but its PDF is inaccessible in this source check, so current table
applicability is unverified. Firmware history checked 2026-12-15 lists
v1.8.87 (2026-11-23); its release notes describe a Virtual Capo correction
and do not mention the Diatonic Harmonizer. Firmware installed on any
individual unit remains unknown.

TabletFX keeps its single project-authored YIN-style monophonic tracked voice
and scale-degree interval control. The browser Pitch control, offline renderer,
and Windows WASAPI live route now permit −7…+14 degrees; the default remains
+2. For a seven-note scale, −7 and +14 produce one octave down and two octaves
up. This project scale-degree range is not a direct mapping to Fender's 22
Pitch choices across every scale: pentatonic and custom scales use different
degree-to-semitone spacing. The project does not claim Fender's settings,
tracker, sound, or DSP parity. The ordinary core constructor still defaults to
the earlier ±7 profile; the extended route is prepared before callbacks.

At 48 kHz stereo, the extended core profile reports 1,026,976 B versus
1,024,664 B for the prior ±7 profile (+2,312 B); active browser/WASM effect
state is 1,022,216 B versus 1,020,012 B before the extension (+2,204 B). No
effect voice or delay buffer was added, and processing remains allocation-free.
The shared STFT shifter still adds 256 samples / 5.333 ms of nominal stream
latency; the 1,024-sample detector plus shifter gives an estimated 1,280
samples / 26.7 ms first-note response before host buffering, above the
provisional 20 ms target. Focused CPU results and test conditions are in
[`LATENCY_AND_QUALITY.md`](../LATENCY_AND_QUALITY.md); they are project
processor measurements, not Fender DSP cost or target-device guarantees.
Human listening, physical Tone Master Pro comparison, firmware confirmation,
and physical Windows playback remain open.

**Source and firmware scope:** The accessible English Tone Master Pro Model Guide identifies its firmware as **v1.1.100**. Fender's product downloads also list a newer English Model Guide; the Fender asset URL identifies it as **Model Guide H**, but the PDF is inaccessible to the current document parser, so its revision and effect tables remain unverified. Do not treat the older v1.1.100 guide as coverage of the newer effects below. Fender's firmware history currently lists **v1.8.87**, dated 23 November 2026. Fender says the Pro Control app and hardware firmware need matching releases to communicate; the live page lists Mac app v1.8.11.10267 and PC app v1.8.11.10280. No accessible newer effect-parameter tables were found in Fender's public materials.

#### Firmware chronology

| Fender firmware | Date in Fender's history | Relevant documented change |
| --- | --- | --- |
| v1.4.71 | 20 November 2024 | Adds Virtual Capo, explicitly categorized as a poly pitch shifter. |
| v1.7.53 | 3 December 2025 | Adds Aethon Polysynth, Cerberus Polysynth, and Wavemorph Polysynth; adds a Synth category in Add/Replace. Fender's accompanying article calls these three polyphonic guitar synthesizers. |
| v1.8.45 | 3 June 2026 | Adds Pitch Sequencer, Prismatic Delay, Cirrostratus Reverb, Cirrostratus Synthverb, and Spectral Reverb. |
| v1.8.58 | 15 July 2026 | Fixes a potential crash involving step effects, explicitly including Pitch Sequencer. This is a stability correction, not a new effect behavior specification. |
| v1.8.85 | 18 November 2026 | Rebuilds Virtual Capo with a new polyphonic pitch-shifting algorithm; details below. |
| v1.8.87 | 23 November 2026 | Fixes Virtual Capo being a semitone off for Pitch settings +1 through +OCT in the preceding public beta. The current history gives no new behavior for the synths, Pitch Sequencer, or newer delay/reverbs. |

Fender's release history records a Cerberus synth editor display issue in the v1.7.53 entry: while editing Active/Inactive footswitch parameters, the current frequency value may not always be shown. Later release notes do not say whether this issue was fixed, so its current status is unknown.

#### Documented identities and behavior

- **Aethon Polysynth, Cerberus Polysynth, Wavemorph Polysynth:** Fender identifies three polyphonic guitar synthesizers. The public material does not describe the individual synth architectures or establish a maximum number of tracked input notes. “Polyphonic” is Fender's product description; oscillator, layer, and input-note counts are not published in the sources below.
- **Pitch Sequencer:** Fender describes sequencing melodies, triggering glitches, gliding between notes, or freezing the sound in time. Its product-picker category is Pitch. The exact English Model Guide checked here identifies firmware v1.1.100 / Rev. A and predates the effect's v1.8.45 introduction; a full-text check found no Pitch Sequencer entry. The live firmware history was rechecked 2026-12-24; v1.8.87 dated 2026-11-23 remains the latest listed firmware. Its release note only fixes a Virtual Capo semitone issue; the earlier v1.8.58 note separately documents a potential crash fix for step effects, including Pitch Sequencer. Neither publishes later Pitch Sequencer controls. The public descriptions do not specify sequence length, pitch range, timing controls, tracking behavior, numeric parameters, latency, or DSP. TabletFX's project-authored Pitch Sequence is categorized at ID 74 and is now selectable through the Windows WASAPI host as `--effect pitch-sequence`, with project-only CLI controls and a safe stopped default. This is project host coverage, not Fender behavior or parameter, algorithm, DSP, or sound parity; implementation measurements are in `LATENCY_AND_QUALITY.md`.
- **Prismatic Delay:** Fender's v1.8.45 feature article identifies it as a Fender-designed pitched delay; the firmware history categorizes it under Delay. The latest listed firmware checked here is v1.8.87 (23 November 2026), whose notes add no Prismatic Delay controls. The official English Model Guide v1.1.100 / Rev. A predates the effect. The checked sources do not specify pitch voices or intervals, input-note tracking/polyphony, pitch placement relative to the feedback path, time/tap controls, feedback, mix, stereo behavior, parameter ranges/defaults, routing or instance limits, DSP, or measured latency. A pitched delay does not by itself imply note tracking. The project-authored Pitch Feedback Delay at ID 55 is a related role, not evidence of Prismatic behavior or parity.
- **Spectral Reverb:** Fender describes it as pitch-shifted and cavernous. No public control map specifies pitch intervals, modulation, decay, or other parameters.
- **Cirrostratus Reverb:** Fender describes a range from intimate rooms to expansive, “infinite skies.” This is a qualitative description, not a published room-size or decay range.
- **Cirrostratus Synthverb:** The official Tone Master Pro Model Guide H (printed p. 103) lists the controls Decay, Synthesis, Mix, Waveform, Cutoff, Attack, Pitch, Modulation, Damping, Gate, High Cut, Low Cut, and Spillover, with short functional descriptions. The guide publishes no numeric ranges/defaults, waveform choices, modulation target/rate, synth input-note tracking/polyphony, DSP, or latency. This confirms a synth-infused reverb control surface, not a separately documented general-purpose synth engine or input-note tracker. Firmware v1.8.45 introduced the model; the current listed firmware is v1.8.87 (2026-11-23), while installed unit firmware is unknown. Fender describes it as a reverb that fuses shimmering synth textures with cavernous space.

#### Virtual Capo is pitch shifting, not synthesis

Fender introduced Virtual Capo in v1.4.71 as a **poly pitch shifter**. In v1.8.85, Fender says it rebuilt the algorithm for cleaner attacks, more natural tone, and low latency across the full **±12-semitone** range; Fender also claims flat frequency response across the guitar range, unity gain, and unchanged CPU use. The update removed its Resolution and Tracking controls. Firmware v1.8.87 then corrected a semitone error for +1 through +OCT in the previous public beta. This is documented pitch shifting of the guitar signal, not a synth voice generator.

#### Limits of the public specification

The linked v1.1.100 Model Guide predates the newer v1.7/v1.8 models. Fender's later official Model Guide H supplies control names and qualitative roles for Cirrostratus Synthverb (printed p. 103), but no numeric values or implementation details. The checked public sources still do not provide numeric ranges/defaults, input-note polyphony/tracking, routing or instance limits, or DSP/latency measurements for the listed newer synths and effects. Fender uses qualitative “best-in-class latency” language for the three polysynths and “low latency” for the later Virtual Capo rebuild, but publishes no measured latency figure for those effects. The notes that a step-effect crash was fixed and that Virtual Capo retains its previous CPU use do not establish effect DSP budgets.

Treat these as confirmed effect identities and limited qualitative behaviors, **not** as enough information to claim parameter-level Tone Master Pro parity. Any implementation built without further Fender documentation should use explicitly project-defined controls and be described as a functional approximation, not a reproduction of Fender's undisclosed parameterization.

#### Fender sources

- [Tone Master Pro product downloads](https://intl.fender.com/products/tone-master-pro) — official download listing for the English Model Guide.
- [Tone Master Pro Model Guide H, English](https://www.fmicassets.com/Damroot/Original/10146/OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf) — official guide; printed p. 103 lists Cirrostratus Synthverb controls and their qualitative roles. Numeric ranges/defaults and synth tracking behavior are not stated.
- [Tone Master Pro Model Guide, English, firmware v1.1.100](https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf) — official guide; its cover states the firmware revision.
- [Tone Master Pro Firmware and Pro Control App Updates](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates) — official version dates, additions, fixes, known issues, current firmware/app versions, and update history.
- [Tone Master Pro v1.7 firmware feature article](https://www.fender.com/articles/parts-and-accessories/tone-master-pros-latest-firmware-update-is-one) — Fender's description of three polyphonic guitar synthesizers and qualitative latency claim.
- [Tone Master Pro v1.8 firmware feature article](https://www.fender.com/articles/instruments/the-latest-tone-master-pro-update-is-here) — Fender's qualitative descriptions of Pitch Sequencer, Prismatic Delay, Spectral Reverb, Cirrostratus Reverb, and Cirrostratus Synthverb.

## Spectral Reverb — source-limited project implementation (2026-12-08)

Fender's firmware history lists Spectral Reverb as a v1.8.45 addition (3 June 2026); the current listed firmware is v1.8.87 (23 November 2026). Fender's v1.8 article calls it pitch-shifted and cavernous. The current official Model Guide H PDF is linked below, but its Spectral Reverb table could not be inspected with the available document reader during this audit. Exact vendor controls, numeric ranges/defaults, topology, routing limits, DSP use, and latency therefore remain unverified. Installed Tone Master Pro firmware is unknown.

TabletFX adds a disabled-by-default, project-authored Spectral Reverb at Reverb picker ID 155 / display row 156. Project controls are Decay 4 s (0.2–12), wet Tone 8.5 kHz (500–20,000 Hz, sample-rate limited), Mix 25%, Spectrum 35%, Pitch +12 semitones (+1…+12), and Spillover On. Its implementation is a plate network feeding a dual-head pitch-delay stage; this is an independent project design, not Fender's topology, parameter mapping, DSP, or sound. At 48 kHz stereo the measured native state is 156,624 B and browser/WASM active state is 156,248 B (disabled state 0 B). Fixed dry latency is zero frames and processing does not allocate. Two 20,000-callback desktop benchmark runs had zero deadline misses; callback-budget percentiles are recorded in `LATENCY_AND_QUALITY.md`. Focused native, local prerecorded-guitar browser/WASM Play, and Windows MinGW cross-build checks pass. Manual listening and Android/Linux/Windows target-device timing remain open.

Sources: [Fender firmware history](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates) · [Fender v1.8 feature article](https://www.fender.com/articles/instruments/the-latest-tone-master-pro-update-is-here) · [Tone Master Pro Model Guide H, English](https://www.fmicassets.com/Damroot/Original/10146/OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf) (control table not readable in this audit).

## Reverse Nebula Reverb — source audit (2026-12-02)

The Tone Master Pro Model Guide v1.1.100 / Rev. A names **Reverse Nebula Reverb** and documents these control roles:

| Control | Documented role |
|---|---|
| Mix | Wet/dry mix. |
| Size | Delay size and decay, described qualitatively from tiny-room to galaxy scale. |
| Diffuse | Density/reflections. |
| Pitch | Cents shift in the feedback pitch-shifter path. |
| Pitch Decay | Feedback regeneration. |
| Response | Number of delays. |
| Mod Rate / Mod Depth | Modulation rate and depth. |
| High Cut / Low Cut | Filtering of the feedback/pitch-shifted signal. |
| Spillover Switch | Enables/disables spillover. |

The official firmware history dates Reverse Nebula's addition to v1.3.74 (2024-06-03). The latest version listed at this check is v1.8.87 (2026-11-23); that entry does not describe a Reverse Nebula change. The user's installed firmware is unknown.

The guide does not publish numeric bounds or defaults for these controls, nor the algorithm topology, DSP budget, effect-specific latency, or instance/routing limits. Treat the control descriptions as a supported role inventory only. Any separate local reverse-reverb implementation must label its ranges, defaults, and signal design as project-authored; this source does not establish Fender DSP, settings, latency, or sound parity.

Sources:

- [Tone Master Pro Model Guide, English, firmware v1.1.100](https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf) — official guide; Reverse Nebula Reverb control descriptions.
- [Tone Master Pro Firmware and Pro Control App Updates](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates) — official firmware history and current listed version.

## Glooper — source audit (2026-12-02)

Fender's firmware history dates the addition of **Glooper (Glitch Looper)** to v1.4.71 (2024-11-20). Checked 2026-12-14, the U.S. history lists v1.8.87 (2026-11-23); installed device firmware remains unknown. Fender describes Glooper qualitatively as making multiple loops at different speeds that can be adjusted, pitch-shifted, frozen, and reversed. The checked manufacturer sources do not publish the number or capacity of loops, model-specific control names, numeric ranges/defaults, algorithm, DSP use, latency, or instance limits. The latest v1.8.87 release note does not mention a Glooper change; that does not verify unchanged behavior or the installed firmware.

TabletFX's project-authored **Two-Lane Glooper-inspired Looper** is categorized at Loop & performance ID 131 / display 132. It has two independent lanes with 2 s capacity per lane; each lane exposes Rate (0.25–4×), Level (0–1), Reverse, Freeze, and Overdub. A shared −12…+12-semitone control now shifts the summed loop return using the existing Eco STFT pitch shifter; zero is the default and bypasses its processing. The setting preserves each lane's playback rate and loop duration, and does not pitch-shift live dry guitar. At 48 kHz stereo, active shift adds 128 samples (2.667 ms) to the wet loop return; the direct dry path remains immediate. The native effect reports 1,786,200 B, including the fixed 1,536,000 B loop buffers and prepared pitch-shifter state, and processing makes no allocations. Playback-rate changes still use linear resampling and therefore also change pitch. These project controls and limits provide related behavior-role coverage, not Fender settings, DSP, algorithm, latency, or sound parity; Fender's exact loop count and capacity remain unknown.

Sources:

- [Tone Master Pro Firmware and Pro Control App Updates](https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates) — v1.4.71 introduction, release dates, and current listed firmware.
- [Tone Master Pro firmware update overview](https://www.fender.com/articles/instruments/tone-master-pro-firmware-update) — Fender's qualitative Glooper description.
