# Fractal Audio Systems

### FM9-family Sweep Delay source revision (2026-12-13)

The currently linked official [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=35) has a November 2026 cover that names FM9; Sweep Delay is on printed p. 34 / PDF p. 35. It describes the block as Stereo Delay plus an LFO-driven stereo filter after the delay outputs, and lists Start Freq, Stop Freq, Resonance, Filter Type (LOWPASS/BANDPASS/HIGHPASS, with BANDPASS default), Sweep Type, Sweep Rate, Sweep Tempo, and Sweep Phase. It does not give sweep-specific numeric bounds/defaults or the block-specific Sweep Type choices.

The current [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/) says its linked Blocks Guide covers Axe-Fx III/FM3, omitting FM9 despite the November 2026 cover. The page lists firmware v12.0 for FM9 Original/Turbo, without separately naming Mark II Turbo. Treat guide applicability to the FM9 Mark II Turbo comparison candidate and its installed firmware as unknown. The prior June 2023 citation is historical. Existing project-authored Sweep Delay ID 42 and its measured Goose implementation are unchanged; these documents do not establish Fractal DSP/settings/sound parity. [FM9 Mark II Turbo product page](https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit) · [project measurements](../LATENCY_AND_QUALITY.md).

### FM9-family Flanger — project-authored Square LFO (2026-12-11)

The November 2026 [Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf), printed p. 49, says Flanger LFO Type selects the modulation waveform. On printed p. 50 it describes LFO High Cut as filtering the LFO to round sharp turns, says 50 Hz is basically unfiltered, warns that Square (along with saw and random) can click or pop without suitable damping, and recommends a lower High Cut at slower LFO rates. Its shared waveform reference on printed p. 111 lists Square and identifies the normal shape as 50% duty; it also cautions that a square LFO with no effective slope produces clicks when it modulates delay time unless damping is used. The guide cover names FM9. The [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/) lists firmware v12.0 for FM9 Original/Turbo and describes its linked guide as covering Axe-Fx III/FM3; it does not name Mark II Turbo separately. Exact applicability to the Mark II Turbo candidate and installed firmware remain unknown.

TabletFX exposes Square as an opt-in choice on its existing project-authored Through-Zero Flanger at Modulation picker ID 81. It uses a fixed project-authored 50% duty cycle; Sine remains the default. Square switches the normalized LFO value between −1 and +1, then uses the existing project one-pole LFO High Cut to soften transitions. The browser hint recommends lowering High Cut below its 50 Hz unfiltered setting. No new picker row, effect memory, delay storage, callback allocation, or fixed latency is added. The fixed duty cycle, waveform mapping, smoothing, ranges, defaults, and signal behavior are project choices, not Fractal settings, DSP, or sound parity.

`make -s test-fractal-tzf-auto` and `make -s web-test-fractal-tzf-auto` pass; the browser test uses local prerecorded Guitar-TECHS stereo DI and verifies a distinct Square capture with High Cut at 2 Hz. The updated focused test path also appears in the complete 168/168 CTest run. Windows host option/callback tests and the MinGW build pass. At 48 kHz stereo/128-frame callbacks on an AMD Ryzen 9 5950X Linux Release build, the Square/2 Hz High Cut profile used 0.191/0.322/0.397/0.725/2.417% of the 2.667 ms callback budget at p50/p95/p99/p99.9/max, with zero misses in 20,000 measured calls. Native effect state is 15,752 B; the browser reports 15,708 B. Existing maximum path delay is 384 frames at the default 8 ms limit or 960 frames at 20 ms; Square adds no fixed latency. These isolated host measurements do not predict device CPU load. Human listening, physical Fractal comparison, exact Mark II Turbo applicability, installed firmware, and sustained device timing remain open.

### FM9-family Flanger LFO Quantize — project-authored (2026-12-14)

The November 2026 [Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=50), printed p. 50, describes Flanger LFO Quantize as turning smooth modulation into flat stages similar to sample-and-hold. It publishes no step range, numeric values, default, phase-bin mapping, DSP use, or latency. The PDF cover and product table name FM9; the current [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/) lists v12.0 for Original/Turbo but not Mark II Turbo separately and describes the linked guide as covering Axe-Fx III/FM3. Exact applicability to the FM9 Mark II Turbo and installed firmware remain unknown.

TabletFX exposes project-authored LFO Quantize on the existing generic Flanger at Modulation picker ID 17. Off is the default; 2–16 phase bins hold each channel's LFO at the phase-bin center until that channel enters another bin. Runtime activation captures the current smooth oscillator phase. One normalizes to Off and values above 16 clamp to 16. The range, phase mapping, held value, and behavior are project choices, not Fractal settings or DSP/sound parity. This adds no picker row, ring buffer, fixed latency, or processing allocation. Native stereo state is 4,880 B (+32 B from 4,848 B); the focused browser reports 4,844 B (+32 B from 4,812 B). Native tests, HeadlessChrome 151 Play/capture on the local prerecorded stereo Guitar-TECHS DI, portable Windows WASAPI parser/processor tests, and the 107-target MinGW cross-build pass. Across three Ryzen 9 5950X Release runs, full-Flanger p95 use ranged 0.108–0.158% of a 2.667 ms callback with Quantize Off, 0.120–0.177% at 2 bins, 0.136–0.206% at 8 bins, and 0.095–0.142% at 16 bins; every profile had zero process allocations and 0/20,000 deadline misses per run. Run-to-run variation means these totals do not establish a stable incremental CPU cost, device guarantee, or Fractal DSP reading. Human listening, physical comparison, exact Mark II Turbo applicability, installed firmware, physical Windows playback, and sustained target-device timing remain open.

Sources checked 2026-12-14: [November 2026 Blocks Guide, printed Flanger p. 50 / PDF p. 50](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=50) · [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).

### FM9-family generic Flanger LFO High Cut — project-authored (2026-12-14)

The November 2026 [Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=50), printed Flanger p. 50, says lowering LFO High Cut filters the LFO waveform and rounds sharp turns; 50 Hz is basically unfiltered. It warns that saw, square, and random shapes can click or pop without damping and says slower LFO rates may need a lower cutoff. The guide gives no minimum, default, filter law, numeric DSP cost, or latency. Its cover names FM9, while the current [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/) describes the linked guide as Axe-Fx III/FM3 material and lists v12.0 for FM9 Original/Turbo without naming Mark II Turbo separately. Exact applicability to the FM9 Mark II Turbo candidate and its installed firmware remain unknown.

TabletFX adds this as a project-authored control to the existing generic Modulation Flanger at picker ID 17. The range is 1–50 Hz; 50 Hz is an exact project bypass and the default. A one-pole smoother uses a precomputed coefficient and two per-channel state values. It filters Sine and the opt-in Square, Triangle, Saw Up/Down, and Random shapes; phase-bin Quantize applies to Sine, Triangle, and both saws, and is bypassed for Square and Random. The control is disabled in static Filter mode. Range, default, exact bypass point, filter law, and channel behavior are project choices, not Fractal settings or DSP/sound parity. No picker row, audio buffer, processing allocation, or fixed latency is added. Before the Square option, native effect state was 4,888 B and focused browser/WASM state 4,860 B.

### FM9-family generic Flanger Square LFO — project-authored (2026-12-14)

The November 2026 [Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf), printed p. 49, says Flanger LFO Type selects the modulation waveform. Printed p. 50 warns that undamped Square (like saw and random) can click or pop when its value jumps and says slower LFO rates may need lower High Cut. The shared waveform reference on printed p. 111 includes Square in its normal 50% duty-cycle form and says a square LFO without effective slope can click when modulating delay time unless damping is used. It does not publish a complete current Flanger type menu, an exact Square implementation, or numeric DSP/latency. The guide cover names FM9, but the current [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/) describes its linked guide as Axe-Fx III/FM3 material and lists v12.0 for FM9 Original/Turbo without separately naming Mark II Turbo. Exact applicability to the Mark II Turbo candidate and its installed firmware remain unknown.

TabletFX adds an opt-in, project-authored fixed-50%-duty Square LFO to the existing generic Modulation Flanger ID 17; Sine remains the default. Square switches normalized modulation between −1 and +1 and reuses the generic Flanger's existing project LFO High Cut smoother. The phase-bin Quantize control is disabled and bypassed for Square because it only changes smooth waveforms. The UI advises lowering High Cut to soften transitions; 50 Hz bypasses the project smoother, so Square may click at that setting. No picker row, delay storage, buffer, or fixed latency is added. Native state is 4,896 B (+8 B) and focused browser/WASM effect state 4,864 B (+4 B) versus the preceding generic Flanger checkpoint; processing allocates nothing. Duty, mapping, defaults, damping, and values are project choices, not Fractal settings, DSP, or sound parity.

`make -s test-fractal-flanger-lfo-square`, `make -s web-test-fractal-flanger-lfo-square`, `make -s test-windows-fractal-flanger-lfo-square`, and `make -s windows-cross-build` pass. HeadlessChrome 151 Play/capture on the existing local prerecorded Guitar-TECHS stereo DI (48 kHz/48,000 frames) distinguishes Square at 2 Hz High Cut from Sine by RMS 0.0039337. Three Ryzen 9 5950X Release runs measured the whole generic Flanger at 48 kHz stereo/128-frame callbacks (2.667 ms budget), with 3,000 warm-ups and 20,000 calls per profile. Median p95/ranges: Sine/50 Hz 0.078% (0.059–0.084%), Square/50 Hz 0.089% (0.057–0.098%), Sine/2 Hz 0.093% (0.065–0.117%), Square/2 Hz 0.066% (0.066–0.094%). The CPU host was busy during these runs; the ranges overlap and do not isolate a stable incremental waveform cost. Every profile had zero callback allocations and zero deadline misses. These are full-Flanger desktop processor-call shares, not a Fractal DSP-meter reading or device estimate. Human listening, physical comparison, Mark II Turbo applicability, installed firmware, physical Windows playback, and sustained target-device timing remain open.

Native/offline CLI tests and HeadlessChrome 151 Play/capture on the existing local prerecorded Guitar-TECHS stereo DI pass at 48 kHz/48,000 frames; the 2 Hz capture differs from the 50 Hz project bypass by RMS 0.0067601. Focused portable Windows WASAPI option/processor tests and all 107 MinGW targets pass. Three Ryzen 9 5950X Release runs at 48 kHz stereo/128 frames (2.667 ms budget) measured full-Flanger p95 callback use at 0.060–0.093% for 50 Hz and 0.065–0.069% for 2 Hz; both ranges overlap, so the runs do not resolve incremental CPU cost. Each profile had zero allocations and 0/20,000 deadline misses per run. These are desktop processor-call measurements, not a device estimate. Human listening, physical Fractal comparison, exact Mark II Turbo applicability, installed firmware, Windows endpoint playback, and sustained target-device timing remain open.

Sources checked 2026-12-14: [November 2026 Blocks Guide, printed Flanger p. 50 / PDF p. 50](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=50) · [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).

### FM9-family generic Flanger Triangle LFO — project-authored (2026-12-14)

The November 2026 [Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=111) lists Triangle in its shared LFO waveform reference (printed p. 111), showing the normal 50% duty form as a symmetrical linear rise and fall. The guide says Flanger LFO Type selects a waveform (printed p. 49) and notes that Triangle's constant slopes can sound square-like when modulating delay time (printed p. 111); this is a timbral description, not waveform equivalence. The Flanger pages do not establish the exact current type menu or Triangle-specific Quantize/High Cut interactions, default, numeric DSP, or latency. The guide cover names FM9, while the current [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/) describes the linked guide as Axe-Fx III/FM3 material and lists v12.0 for Original/Turbo without separately naming Mark II Turbo. Exact applicability to the FM9 Mark II Turbo candidate and installed firmware remain unknown.

TabletFX adds an opt-in, project-authored symmetrical linear Triangle at the existing generic Modulation Flanger ID 17; Sine remains the default and picker membership is unchanged. It reuses the current LFO phase, stereo offset, High Cut smoother, and phase-bin Quantize cache; allowing Quantize on Triangle is a project choice. This adds no processor state, delay storage, audio buffer, processing allocation, or fixed latency; native and focused WASM reports remain 4,896 B and 4,864 B. These controls and waveform behavior are not Fractal settings, DSP, or sound parity.

`make -s test-fractal-flanger-lfo-triangle`, `make -s web-test-fractal-flanger-lfo-triangle`, `make -s test-windows-fractal-flanger-lfo-triangle`, and `make -s windows-cross-build` pass. HeadlessChrome 151 Play/capture uses existing local prerecorded Guitar-TECHS stereo DI at 48 kHz/48,000 frames; the Triangle 2 Hz High Cut output differs from its 50 Hz unfiltered shape by RMS 0.0059865, and 8-step Quantize differs from unquantized Triangle by RMS 0.0011449. Four Ryzen 9 5950X Release runs at 48 kHz stereo/128 frames, with 3,000 warm-ups and 20,000 calls/profile, measured whole-Flanger p95 callback shares: Triangle/50 Hz median 0.073% (0.071–0.171%), Triangle/2 Hz median 0.079% (0.076–0.194%), and Triangle/8-step/2 Hz median 0.085% (0.082–0.229%). Each profile had zero allocations and 0/20,000 deadline misses. The host timing spread is substantial; these measurements do not resolve incremental CPU cost or predict device load. Listening, physical comparison, exact Mark II Turbo applicability, installed firmware, Windows endpoint playback, and sustained target-device timing remain open.

### FM9-family generic Flanger Saw Up/Down LFO — project-authored (2026-12-14)

The November 2026 [Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=111), printed p. 111, lists Saw Up and Saw Down in the shared modulation-waveform reference. It says modulation effects share those waveform types and notes that a delay-modulating LFO's slope determines pitch offset. The Flanger pages say LFO Type selects the waveform (printed p. 49), and LFO High Cut rounds sharp transitions, is basically unfiltered at 50 Hz, and can prevent saw, square, or random waveforms from clicking or popping (printed p. 50). Lower rates may need lower High Cut. The source does not publish the exact current Flanger type menu, numeric DSP, or latency. The guide cover names FM9; the current [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/) describes the linked guide as Axe-Fx III/FM3 material and lists firmware v12.0 for FM9 Original/Turbo without separately naming Mark II Turbo. Exact applicability to the Mark II Turbo candidate and installed firmware remain unknown.

TabletFX adds opt-in project-authored rising Saw Up and falling Saw Down ramps to the existing generic Modulation Flanger ID 17; Sine remains the default and picker membership is unchanged. Both reuse the current phase-cycle accumulator, stereo phase offset, one-pole High Cut smoother, and phase-bin Quantize cache. Quantize remains disabled for Square but is available for Triangle and both saws as a project choice. At 50 Hz the project smoother is bypassed, so a sharp saw wrap can click; lower High Cut values smooth it. No processor state, delay storage, audio buffer, processing allocation, or fixed latency is added. State remains 4,896 B native and 4,864 B focused WASM. Waveform mapping, smoothing, Quantize behavior, controls, and defaults are project-authored, not Fractal settings, DSP, or sound parity.

`make -s test-fractal-flanger-lfo-saw` passes the focused native Flanger test and offline CLI suite. `make -s web-test-fractal-flanger-lfo-saw` passes HeadlessChrome 151 Play/capture on the existing local prerecorded Guitar-TECHS stereo DI (48 kHz/48,000 frames): Sine vs. unfiltered Saw Up RMS difference is 0.0096693; Saw Up at 50 vs. 2 Hz High Cut is 0.0057418; Saw Up vs. Saw Down at 2 Hz is 0.0066645; 8-step Quantize vs. unquantized Saw Up at 2 Hz is 0.0005640. The browser reports 4,864 B effect memory. Focused portable Windows option/parser/processor tests and all 107 MinGW targets pass; this does not verify physical Windows endpoint playback.

Three AMD Ryzen 9 5950X Release runs used 48 kHz stereo, 128-frame callbacks (2.666667 ms budget), 3,000 warm-ups, and 20,000 measured calls/profile/run. Whole-Flanger p95 callback shares, run-to-run ranges, zero process allocations, and zero deadline misses are recorded in `LATENCY_AND_QUALITY.md`. The host was heavily contended (1/5/15-minute load averages ranged 11.21–17.76 / 17.20–19.29 / 17.13–17.76); overlapping and variable profiles do not establish a stable incremental CPU cost or device estimate. Human listening, physical Fractal comparison, exact Mark II Turbo applicability, installed firmware, physical Windows playback, and sustained target-device timing remain open.

Sources checked 2026-12-14: [November 2026 Blocks Guide, printed Flanger pp. 49–50 and shared waveform reference p. 111](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) · [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).

Sources checked 2026-12-14: [November 2026 Blocks Guide, printed Flanger p. 49 and shared waveform reference p. 111](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) · [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).

### FM9-family generic Flanger Random LFO — project-authored (2026-12-14)

The November 2026 [Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=111) lists Random in the shared waveform reference (printed p. 111). The Flanger section says LFO Type selects the waveform (p. 49), warns that Random can click or pop without damping, and describes LFO High Cut as rounding sharp transitions; 50 Hz is basically unfiltered (p. 50). The guide does not define the Random distribution, update cadence, reseeding, exact current Flanger menu, DSP use, or latency. Its cover names FM9, while the current [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/) describes the linked guide as Axe-Fx III/FM3 material and lists v12.0 for Original/Turbo without separately naming Mark II Turbo. Exact applicability to the FM9 Mark II Turbo candidate and installed firmware remain unknown.

TabletFX adds opt-in, project-authored deterministic bipolar sample-and-hold Random modulation to existing generic Modulation Flanger ID 17; Sine remains the default and picker membership is unchanged. A fixed-seed xorshift32 generator advances once per complete normalized LFO cycle, holding one value across the cycle and sharing it across stereo channels; stereo phase is ignored. Reset repeats the same sequence. The existing High Cut smoother rounds cycle transitions; phase-bin Quantize is bypassed and disabled for Random. The 8-byte PRNG/value state raises measured effect memory by 8 B to 4,904 B native and 4,872 B focused WASM. No delay buffer, additional fixed latency, or processing allocation is added. Generator, mapping, seed, cadence, controls, and defaults are project-authored; no Fractal settings, DSP, or sound parity is claimed.

`make -s test-fractal-flanger-lfo-random` passes the focused native and offline CLI tests, including default Sine, deterministic reset, one held value per cycle, next-cycle change, stereo sharing, ignored phase/Quantize, High Cut response, finite output, and zero processing allocations. `make -s web-test-fractal-flanger-lfo-random` passes five HeadlessChrome 151 Play/capture checks on the existing local prerecorded Guitar-TECHS stereo DI at 48 kHz/48,000 frames: Sine/Random RMS difference 0.00750764; 50/2 Hz Random High Cut difference 0.00210306; ignored Quantize and ignored stereo phase differences are both zero. Focused Windows parser/processor tests and all 107 MinGW targets pass; this does not verify physical Windows endpoint playback.

Three AMD Ryzen 9 5950X Release runs used 48 kHz stereo, 128-frame callbacks (2.666667 ms budget), 3,000 warm-ups, and 20,000 measured calls/profile/run. Whole-Flanger p95 callback shares and ranges are in `LATENCY_AND_QUALITY.md`; all Random profiles had zero callback allocations and zero deadline misses. The run-to-run ranges overlap and do not isolate an incremental waveform CPU cost or predict device load. Human listening, physical Fractal comparison, exact Mark II Turbo applicability, installed firmware, physical Windows playback, and sustained target-device timing remain open.

Sources checked 2026-12-14: [November 2026 Blocks Guide, printed Flanger pp. 49–50 and shared waveform reference p. 111](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) · [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).
### FM9-family Rhythm Tap Delay — project-authored (2026-12-11)

The November 2026 [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=104), printed pp. 103–104, describes Rhythm Tap as using the Ten-Tap algorithm with custom inter-tap rhythm. It documents relative tap times in milliseconds or quantized subdivisions, Learn-by-tapping with the ENTER control, final-repeat pattern feedback, and inherited Ten-Tap controls except Delay Time/Tempo, Number of Taps, Shuffle, and Ratio. The Mix page lists Mix, Level, Balance, Bypass, Bypass Mode, Input Gain, and Global Mix; the guide also documents spillover. It gives a shared ±50% Global Mix scope and −80…+20 dB per-tap levels, but no Rhythm Tap-specific Global Mix equation or general delay-control defaults. The guide covers FM9; the [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/) lists v12.0 for FM9 Original/Turbo but does not separately name Mark II Turbo. Exact Mark II Turbo applicability and installed firmware remain unknown.

TabletFX's project-authored `rhythm-tap-delay` is the existing Delay picker slot 75. It implements 1–10 repeats, free or tempo-quantized relative intervals, Learn, final-repeat pattern feedback, per-tap level, decay, stereo spread/pan, Low/High Cut, Mix/Level, and mono. Project defaults include four repeats, 220 ms intervals, 25% wet Mix, and 25% pattern feedback. The native offline CLI, Windows WASAPI live host, and browser/WASM expose and process the stage. Project-authored effect Input Gain has a 0 dB default and a −24…+12 dB range; it scales samples written into delay storage but leaves immediate dry output and the feedback return unchanged. Project-authored Global Mix defaults Off/0 pp and is an effect-local additive offset clamped to ±50 pp; when enabled, `effective Mix = clamp(base Mix + offset pp / 100, 0, 1)`. This is not Fractal's preset/global Effects Mix control, and the guide does not specify the Rhythm Tap-specific combination law. The effective Mix is cached when parameters change, adding no per-sample operation, state, allocation, buffer, ring storage, or fixed latency. Input Gain is also cached, but a non-unity setting multiplies samples written into delay storage.

The common Mix/Level guidance on printed p. 4 says Balance shifts the stereo image and attenuates the opposite side, affecting both wet and dry signal. The Rhythm Tap Mix page lists Balance, but does not specify its numeric range, curve, or mono behavior. An Output mixer example on printed p. 8 shows values from −100 to +100; that separate output-mixer context is not treated as a Rhythm Tap range specification. TabletFX adds a project-authored Balance to the same existing slot: default 0% (center), range −100…+100%, with positive values favoring right and negative values favoring left. The project linearly attenuates only the opposite output channel to silence at the endpoints, after the wet/dry mix; mono is unchanged. The cached gains skip processing at center; noncenter stereo uses two multiplies per frame. No buffer, ring storage, fixed latency, or process allocation is added. These values and law are not Fractal settings or parity. The current browser/WASM vector has 38 values: Input Gain at index 33, Global Mix enable/offset at 34/35, Balance at 36, and Bypass Mode at 37. Measured state is 1,049,256 B native and 1,049,144 B active WASM.

The guide's common Bypass Mode definitions (printed p. 4) say THRU disengages the block and MUTE FX IN mutes effect inputs while the dry path and tails continue; the Rhythm Tap Mix page lists Bypass Mode and says the block supports spillover (printed p. 104), but does not enumerate which modes Rhythm Tap exposes. TabletFX therefore offers these two as project-authored choices. THRU is the default, passes samples unchanged, and clears stored delay state once when bypass begins. MUTE FX IN advances the existing delay with zero new input, passes the project's dry Mix component and Balance, and lets stored repeats decay. The project's Wet Level remains on its wet path, so this is not a claim that Fractal's Level affects the dry path identically. The 1,024-byte stack scratch is bounded to 128 stereo frames; processing makes no heap allocations and adds no delay storage or fixed latency. Native state remains 1,049,256 B; browser/WASM state is 1,049,144 B. On Ryzen 9 5950X Release, 48 kHz stereo/128-frame callbacks, MUTE FX IN measured p50/p95/p99/p99.9/max 0.646/0.869/1.133/1.644/22.206% of the 2.667 ms callback budget in one 10,000-call run; zero deadline misses and allocations were observed. The max is a host timing outlier, not a representative sustained load.

The August 2022 FM9 Owner's Manual v3.x (Original/Turbo) recommends MUTE FX IN for serial delay/reverb block bypass and MUTE IN for parallel effects. Preset spillover is separate: its global Delay/Reverb/Both option is OFF by default and requires the same numbered blocks and compatible settings in both presets. TabletFX has a serial chain and browser effect-mask-only scenes with per-effect 256-frame fades, but no complete preset graph transition or preset/scene tail spillover; parallel MUTE IN is unavailable. The current [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/) lists v12.0 for Original/Turbo, while the guide page describes the guide as Axe-Fx III/FM3 material; exact Mark II Turbo applicability and installed firmware remain unknown. See the focused evidence in `IMPLEMENTATION_CHECKLIST.md`, `LATENCY_AND_QUALITY.md`, and `AUDIO_COMPATIBILITY.md`.

The guide defines Input Gain as the signal fed to the effect processor and says it does not affect dry signal, but publishes no Rhythm Tap range/default. Focused native/CLI, Windows parser/callback, MinGW, browser Play, and performance results are in `IMPLEMENTATION_CHECKLIST.md` and `LATENCY_AND_QUALITY.md`; human listening, physical playback, and target-device timing remain open.

### FM9-family Chromatic Pitch Input Gain — project-authored (2026-12-11)

The November 2026 [Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=87), printed p. 86, lists Input Gain on the Pitch Mix page. Its common Mix-page definition on printed p. 4 says Input Gain changes the signal fed to the effect processor and does not affect dry signal. The guide publishes no Input Gain range or default. It identifies the FM9 family; the [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/) lists v12.0 for Original/Turbo but not Mark II Turbo separately. Exact Mark II Turbo applicability and installed firmware remain unknown.

At existing Pitch picker ID 112, TabletFX adds a project-authored Input Gain range of −24…+12 dB with a neutral 0 dB default. The cached linear gain is applied before the active pitch voices; it leaves the immediate dry path and Dual Chromatic feedback returns unchanged. It does not change the effect's existing 5.333 ms reported wet latency at 48 kHz or allocate in `process()`. Unity bypasses the per-sample gain multiply. These bounds, default, placement, and behavior are project choices, not Fractal settings, DSP, or sound parity. The configuration extends the browser/WASM vector from legacy 44-/45-value payloads to 46 values; Input Gain is index 45 and existing Kill Dry remains index 44. Focused native, local prerecorded-guitar browser/WASM, Windows-host, cross-build, and matched callback checks are recorded in `IMPLEMENTATION_CHECKLIST.md` and `LATENCY_AND_QUALITY.md`.

### FM9-family Chromatic Pitch Balance — project-authored (2026-12-14)

The November 2026 [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=5), printed p. 4 / PDF p. 5, says Balance quiets the opposite output channel and affects both wet and dry signals. The Pitch Mix page (printed p. 86 / PDF p. 87) lists Balance alongside Mix, Level, Bypass, Bypass Mode, Input Gain, Kill Dry, and Global Mix, but supplies no Pitch-specific numeric range, default, curve, or mono behavior. The [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/), checked 2026-12-14, describes the linked guide as Axe-Fx III/FM3 material and lists firmware v12.0 for FM9 Original/Turbo without naming Mark II Turbo separately. Exact FM9 Mark II Turbo guide/firmware applicability and installed firmware remain unknown.

TabletFX adds project-authored Balance to the existing Pitch ID 112 with a centered 0% default and −100…+100% range. Positive values favor right by linearly attenuating left; negative values favor left by attenuating right, reaching silence on the opposite channel at either endpoint. It acts after the current wet/dry sum and leaves mono unchanged. Gains are cached outside the sample loop; center skips the two stereo multiplies. No buffer, added fixed latency, or processing allocation is introduced. The project range, law, default, and mono behavior do not claim Fractal settings, DSP, or sound parity. Balance is appended at browser/WASM parameter index 51; 52-value payloads are current, while earlier shorter payloads retain their existing defaults.

Sources: [November 2026 Blocks Guide, common Balance definition, printed p. 4 / PDF p. 5](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=5); [Pitch Mix page, printed p. 86 / PDF p. 87](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=87); [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).

### FM9-family Chromatic Pitch Block Level — project-authored (2026-12-14)

The November 2026 [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=5), printed p. 4 / PDF p. 5, defines Level as the block's overall output level. The Pitch Mix page (printed p. 86 / PDF p. 87) lists Level with the other shared Pitch Mix controls, but publishes no Pitch-specific numeric range or default. The [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/), checked 2026-12-14, describes the linked guide as Axe-Fx III/FM3 material and lists firmware v12.0 for FM9 Original/Turbo without separately naming Mark II Turbo. Exact Mark II Turbo applicability and installed firmware remain unknown.

TabletFX adds a project-authored −24…+12 dB output trim with a neutral 0 dB default to existing Pitch ID 112. It follows the wet/dry sum and Balance and covers both mono and stereo output. Changes ramp linearly over 5 ms. Unity skips the gain multiply; active output adds one multiply per mono sample or two per stereo frame. It adds no buffer, fixed latency, delay storage, or process-time allocation. Native state is 2,777,784 B (+24 B from the prior Balance checkpoint); active browser/WASM effect memory is 2,759,784 B (+16 B). The existing Balanced shifter retains its reported 5.333 ms wet latency at 48 kHz. Browser/WASM appends Block Level at parameter index 52 while accepting the earlier vector sizes. These bounds, default, ramp, placement, and DSP are project choices, not Fractal settings or parity.

Sources: [November 2026 Blocks Guide, common Level definition, printed p. 4 / PDF p. 5](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=5); [Pitch Mix page, printed p. 86 / PDF p. 87](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=87); [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).

### FM9-family Chromatic Pitch Global Mix — project-authored (2026-12-14)

The November 2026 [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=5), printed p. 4 / PDF p. 5, describes Global Mix as an opt-in switch that makes an effect's Mix subject to a shared ±50% offset from the global Effects Mix setting in SETUP: Global; Pitch is one of the listed blocks. The Pitch Mix page (printed p. 86 / PDF p. 87) lists Global Mix but does not state a Pitch-specific combination equation. The current [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/), checked 2026-12-14, describes the linked guide as covering Axe-Fx III/FM3 and lists firmware v12.0 for FM9 Original/Turbo without naming Mark II Turbo separately. The guide cover itself names FM9. This documentation-scope conflict leaves exact Mark II Turbo applicability and installed firmware unknown.

At existing Pitch ID 112, TabletFX adds a project-authored switch Off by default and a −50…+50 percentage-point offset defaulting to 0. When enabled, the selected effect uses `clamp(base Mix + offset, 0, 1)` for its wet/dry mix and retains its stored base Mix. This is an effect-local control in the current chain; the app has no shared preset/global Effects Mix assignment or general preset persistence. The equation, range/default, and scope are project choices, not Fractal settings, mix law, DSP, or sound parity. Browser/WASM appends the switch and offset as 55-value payload indices 53 and 54 while continuing to accept the legacy shorter vectors. The change adds no audio buffer, delay storage, fixed latency, or processing-time allocation; the Pitch engine's reported 5.333 ms Balanced wet latency at 48 kHz is unchanged. CPU, memory, test evidence, and the source qualification are recorded in `IMPLEMENTATION_CHECKLIST.md` and `LATENCY_AND_QUALITY.md`.

Sources: [November 2026 Blocks Guide, common Global Mix definition and listed Pitch block, printed p. 4 / PDF p. 5](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=5); [Pitch Mix page, printed p. 86 / PDF p. 87](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=87); [FM9 Downloads, guide scope and firmware listing](https://www.fractalaudio.com/fm9-downloads/).

### FM9-family Chromatic Pitch Bypass Mode — project-authored (2026-12-14)

The November 2026 [Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=5), printed p. 4 / PDF p. 5, defines THRU as a disengaged shunt and MUTE FX IN as muting only the effect input while dry signal and tails continue. It says bypass choices vary by block; the Pitch Mix page (printed p. 86 / PDF p. 87) lists Bypass Mode but does not enumerate Pitch's choices. The FM9 Owner's Manual v3.x for Original/Turbo (August 17, 2022), printed p. 59, says Pitch may use MUTE FX IN or a different option such as THRU depending on type and settings, and recommends trying them. This does not establish an exhaustive Pitch menu. The live FM9 Downloads page, checked 2026-12-14, describes the linked Blocks Guide as Axe-Fx III/FM3 material and lists firmware v12.0 for FM9 Original/Turbo, not Mark II Turbo separately. Exact Mark II Turbo applicability and installed firmware remain unknown.

TabletFX adds project-authored THRU and MUTE FX IN choices to existing Pitch ID 112, defaulting to THRU. Bypassed THRU passes samples unchanged and ignores the block controls. MUTE FX IN sends zero new signal to the pitch processor while preserving the project's dry Mix path and already-stored Quad Chromatic Delay tails; Input Gain does not alter the dry path. The project keeps the existing Balanced wet latency of 5.333 ms at 48 kHz and immediate dry path, and adds no delay storage, fixed latency, or processing allocation. The browser/WASM vector appends mode at index 55, accepts prior shorter vectors, and the Windows live host offers startup mode and bypass switches. These are two project implementations of named behaviors, not Fractal menu, DSP, settings, or sound parity. The full CPU table and browser capture evidence are in `LATENCY_AND_QUALITY.md`.

Four sequential AMD Ryzen 9 5950X Release runs used the four-voice Quad Chromatic Delay profile at 48 kHz stereo/128-frame callbacks (2.667 ms budget), with 2,000 warmups and 20,000 measured callbacks per mode. Whole-effect CPU-time p95 was 29.40–30.08% active, 21.86–22.54% for MUTE FX IN, and 0.04% for THRU. One active run had two wall-deadline misses; the other mode/runs had none. Native state remained 2,777,792 B in all modes. These are desktop processor-call shares, not Fractal DSP-meter percentages, and the mode differences do not isolate incremental bypass overhead.

Sources: [November 2026 Blocks Guide, common Bypass Mode definitions, printed p. 4 / PDF p. 5](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=5) · [Pitch Mix page, printed p. 86 / PDF p. 87](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=87) · [FM9 Owner's Manual v3.x, printed p. 59](https://www.fractalaudio.com/downloads/manuals/FM9/FM9-Owners-Manual.pdf#page=64) · [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).

### FM9-family Multi-Delay Low/High Cut slopes — project-authored (2026-12-11)

The November 2026 [Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=66), printed p. 65, lists Low Cut, Low Cut Slope, High Cut, and High Cut Slope on the Multi-Delay EQ page. It says EQ changes the delay sound but not the dry sound and specifies 6–36 dB/octave slopes. It publishes no defaults. The Guide names the FM9 family; the [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/) lists v12.0 for Original/Turbo and does not name Mark II Turbo separately. Exact applicability and installed firmware remain unknown.

TabletFX exposes project-authored Low/High Cut slopes at existing Delay picker ID 72, with 6, 12, 18, 24, 30, and 36 dB/octave choices. Both default to 6 dB/octave, preserving the previous one-pole response exactly; steeper project settings use precomputed Butterworth cascades in the existing wet delay path. These implementation choices do not claim Fractal filter topology, defaults, settings, DSP, or sound parity. They add 320 B of fixed native state (541,472 B total at 48 kHz stereo), no delay storage, no added fixed latency, and no processing-time allocation. Browser/WASM memory, output checks, and matched host CPU profiles are recorded in `IMPLEMENTATION_CHECKLIST.md` and `LATENCY_AND_QUALITY.md`.

### FM9-family Multi-Delay Input Select (2026-12-10)

The November 2026 [Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=6), printed p. 4, defines Input Select as LEFT, RIGHT, or SUM L+R, with SUM as the default. The Multitap Delay Mix page also lists Input Select (printed p. 68). The guide describes stereo input handling but does not specify how an implementation should handle mono input. FM9 Downloads lists firmware v12.0 for Original/Turbo but does not name Mark II Turbo separately; exact applicability and installed firmware remain unknown.

TabletFX adds project-authored Left/Right/Sum L+R selection to the existing Delay picker ID 72. Sum retains the prior half-sum wet excitation. The selector also routes the project's wet Ducker and Diffusor swell detectors; the stereo dry signal remains unchanged, while mono input uses its sole channel for every selection. These routing and mono choices are project behavior, not Fractal settings, routing, DSP, latency, or sound parity. It adds 8 B to the current object's reported 48 kHz stereo state (1,553,200 B total), no delay storage, fixed latency, or `process()` allocation. See `IMPLEMENTATION_CHECKLIST.md` and `LATENCY_AND_QUALITY.md` for tests and host timing.

### FM9-family Multi-Delay wet Ducker (2026-12-10)

The November 2026 [Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=65), printed p. 65, documents Threshold, Attenuation, and Release Time for the Multi-Delay Ducker. Attenuation 0 defeats it; 20 dB is an example, not a default or limit. The diagrams include Ducker for Quad-Tap, Quad-Parallel, and Quad-Series (printed pp. 63–64). The guide does not publish numeric bounds/defaults, detector law, attack behavior, or a precise internal routing position. The FM9 Downloads page lists v12.0 for Original/Turbo but does not name Mark II Turbo separately; exact applicability and installed firmware remain unknown.

TabletFX adds a project-authored wet-output Ducker to the existing Delay picker ID 72, enabled only for Quad-Tap, Quad Parallel, and Quad Series. Project choices are Threshold −90…0 dBFS (−30 dBFS default), Attenuation 0…36 dB (0/off default), and Release 1…5000 ms (250 ms default); the project uses a fixed 5 ms detector/gain attack without exposing an Attack control. Its detector tracks the absolute sample peak of the pre-input-gain mono average. The stage scales audible wet output after the delay feedback writes, leaving the dry path and feedback network unchanged. These are not Fractal settings, routing, DSP, latency, or sound parity. At 48 kHz stereo, complete Multi-Delay state is 540,992 B (+40 B); no extra delay buffer, fixed latency, or process allocation is added. The measured host callback shares and automated checks are in `IMPLEMENTATION_CHECKLIST.md` and `LATENCY_AND_QUALITY.md`.

### FM9-family Multi-Delay Diffusor output filters, spread, and Filter LFO (2026-12-10)

The November 2026 [Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=68), printed pp. 67–68, describes four two-second Diffusors in series, Master Time/Feedback, four Config Time/Tempo pairs (1–2,000 ms), separate L/R output-filter Frequency (100–10,000 Hz) and Q, Master Filter Frequency/Q scalers, Stereo Spread (0 mono, 100 full stereo, negative values reverse sides), a Diffusor LFO, a Filter LFO, and Threshold/Attack/Release controls for an input-envelope swell. It gives no numeric Q bounds, LFO ranges/defaults, or detailed laws for these controls. Its FM9 Downloads page lists v12.0 for Original/Turbo but not Mark II Turbo separately; exact applicability and installed firmware remain unknown.

TabletFX implements only a project-authored subset on existing Delay ID 72: separate left/right output BPF frequency (100–10,000 Hz, 1,000 Hz defaults), Q (0/off–8, zero defaults), Master Frequency scaling (0.25–4×, 1× default), Master Q scaling (0–2×, 1× default), mid/side Stereo Spread (−100…+100%, zero/mono default), and a separate L/R output-filter LFO. The LFO uses the project's ten-waveform set, 0–180° Right Phase Offset (90° default), free Rate 0.05–10 Hz (0.5 Hz default) or project tempo sync (off/quarter default), and 0–1-octave depth (zero/off default). Left is the phase reference; Right uses the selected offset. Its exponential center-frequency sweep uses the same project waveform/tempo machinery as the tap-filter LFO and updates coefficients every eight frames. The LFO only advances when at least one output filter is enabled by nonzero effective Q. These limits, defaults, RBJ constant-peak filter law, phase assignment, and placement after the current four-stage all-pass chain are project choices. At 48 kHz stereo, the complete object-inclusive Multi-Delay state now reports 1,553,200 B, including 1,536,016 B of four mono-derived 2,000 ms delay rings and the separate Comb history. The ring supports the full 2,000 ms on each stage through the 384 kHz project maximum; the delay-ring cap at 384 kHz is 12,288,016 B. The LFO adds no further buffer, fixed latency, or processing allocation. The existing two generic project Time LFOs also modulate the four Diffusor stage reads, but do not claim the guide's dedicated control mapping. Input-envelope swell is implemented as a project-authored, Off-by-default wet send control; see the Diffusor record below. The project supports all four stage times at 2,000 ms simultaneously; its mono-derived all-pass recurrence and stereo output filtering are project choices and do not establish Fractal internal stereo topology or DSP. Exact device behavior and Fractal settings, DSP, and sound parity are not claimed. Measurements and tests are recorded in `IMPLEMENTATION_CHECKLIST.md` and `LATENCY_AND_QUALITY.md`.

The project-authored Diffusor at the existing Delay picker ID 72 now supports
four simultaneous 2,000 ms stage times. Each mono-derived ring is 96,000
frames at 48 kHz; the four rings use 1,536,016 B, and the complete native
effect reports 1,553,200 B including its separate Comb history and object
state. At the project maximum of 384 kHz, the four-ring capacity is capped at
12,288,016 B. Construction allocates the storage; `process()` makes no
allocations and introduces no fixed dry-path latency. The browser reports
1,553,116 B for the active WASM effect. The focused browser test uses the
normal Play button and the existing local Guitar-TECHS DI fixture. The Windows
WASAPI host accepts the project-authored Diffusor topology and four independent
1–2,000 ms line settings. These implementation facts do not establish Fractal
memory, CPU use, internal stereo topology, firmware applicability, DSP, or
sound parity. See `IMPLEMENTATION_CHECKLIST.md` and `LATENCY_AND_QUALITY.md` for
the exact automated results and Linux host-only CPU measurement.

### FM9 Reverb shared controls and spillover (REV-17, 2026-12-08)

The November 2026 [Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf),
printed pp. 93–96, documents Mix, Time (T60), Predelay, Size, Crossover
Frequency, Low Freq Time, High Freq Time, Low Cut, and High Cut for Reverb;
the plate and spring types have different parameter sets. It does not name a
generic Reverb control called Damping. The EQ page's Low/High Cut controls are
filtering, separate from frequency-dependent decay times. Most bounds and
defaults are not published there.

The block also lists Bypass and Bypass Mode, with available modes varying by
block. Reverb supports the separate global Spillover option across preset
changes; global OFF/DELAY/REVERB/BOTH and scene/IA-switch behavior are distinct.
The guide says Echo Density and quality settings affect CPU but gives no
numeric per-Reverb DSP percentage. FM9 downloads v12.0 name FM9 Original/Turbo,
not Mark II Turbo; exact SKU applicability and installed firmware remain
unverified.

### FM9-family Multi-Delay per-tap feedback bandpass filters (2026-12-10)

The November 2026 [Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=67), printed pp. 64–66, documents four per-tap bandpass filters inside the Multi-Delay feedback loop. Frequency and Q are independently controlled for taps 1–4; Master Filter Frequency and Master Filter Q scale them. The guide says its constant-power filter raises gain as Q increases, warns this can cause runaway feedback, and says minimum Master Q disables the filters. The Filter LFO uses the same control family and four-tap phase distribution as the delay-time LFO. Quad Tap Band is explicitly the exception: its bandpass filters are outside the feedback loop.

TabletFX implements project-authored second-order constant-peak BPFs on feedback returns at the existing Delay picker ID 72. Master Q defaults to zero, preserving the previous sound exactly. Project ranges are 100–10,000 Hz per tap, Q 0.5–8 per tap, Master Frequency 0.25–4×, and Master Q 0–2×; these ranges and defaults are not published Fractal values. The implementation deliberately does not copy the guide's constant-power gain behavior. Quad Tap Band keeps its BPF on the audible output path; the Diffusor does not expose these per-tap controls.

The project-authored Filter LFO uses the existing ten waveform shapes and tempo-division menu. Tap 2 Phase is 0–180° (90° default); the four offsets are 0°, Phase, 180°, and Phase+180°. Free Rate is 0.05–10 Hz (0.5 Hz default), with tempo sync off by default. Depth is 0–1 octave (0/off default), modulating frequency exponentially around each tap's static center. The guide does not publish numeric LFO bounds/defaults, so these are project choices. Coefficients update every eight frames using the existing constant-peak filter; this does not emulate Fractal's constant-power filter or claim its settings, DSP, or sound.

### FM9-family Multi-Delay per-tap Comb filters (2026-12-10)

The November 2026 [Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=67), printed p. 66, documents four Comb filters, one per delay line, only for Quad Parallel and Quad Series. It names per-line Comb Filter Time and Feedback, a Comb Type selector with FEEDBACK (ringing/metallic) and FEEDFORWARD (hollow/notched), and Master Comb Time/Depth scaling. The guide says the Master Comb Depth default is 0%, so it must be raised to hear the effect. It does not publish numeric limits, per-line defaults, equations, or exact placement in the outer delay routing.

TabletFX adds project-authored Feedback and Feedforward recurrences to the existing Delay picker ID 72, only in Quad Parallel/Series. Per-line Comb Time is 0.25–5 ms (2 ms default); Master Time is 0.25–4× (1×); per-line Feedback is −100…+100% (50%); effective local recurrence gain is capped at ±0.9; Master Depth is 0–100% (0/off default). The separate preallocated history has a 20 ms-per-tap cap; at 48 kHz it uses 15,376 B and at 384 kHz 122,896 B. The output stage follows the project BPF/Ring Mod path and precedes tap Level/Pan; it does not feed the outer Multi-Delay feedback network. These bounds, recurrence equations, placement, defaults, and memory behavior are project choices, not Fractal settings or parity. Exact FM9 Mark II Turbo applicability and installed firmware remain unknown.

The guide names FM9 in its family coverage, but the FM9 Downloads firmware listing does not name Mark II Turbo separately. Exact applicability to this revision and installed firmware are unknown. No Fractal settings, DSP, or sound parity is claimed. Verification and measured CPU/memory are recorded in `IMPLEMENTATION_CHECKLIST.md` and `LATENCY_AND_QUALITY.md`.

### FM9-family Four-band Resonator Mix-page controls (2026-12-10)

The November 2026 [Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=93), printed p. 92, describes the Resonator as four parallel feedback delays with four corresponding band-pass filters and lists its Mix page as Mix, Level, Balance, Bypass, Bypass Mode, Input Gain, and Global Mix. The common Mix/Level definitions on printed p. 4 say Level sets overall block output, Balance makes the opposite side quieter and affects both wet and dry, and Global Mix lets a block's Mix be subject to a shared ±50% Effects Mix offset. The guide does not publish Resonator-specific Level or Balance bounds, the Balance law, or the exact Resonator Global Mix equation. FM9 Downloads currently lists v12.0 for Original/Turbo without naming Mark II Turbo; exact applicability and installed firmware remain unknown.

TabletFX implements the Mix-page controls on the existing Four-band Resonator at picker ID 49. Project Output Level defaults to 0 dB with −24…+12 dB bounds; project stereo Balance defaults centered with a −100…+100% linear opposite-side attenuation law and is ignored for mono; project Global Mix is Off by default and stores a −50…+50 percentage-point offset (0 default), applied as `clamp(base Mix + offset, 0, 1)`. These bounds, law, defaults, and offset formula are project choices. The project control is per-effect; it does not implement a shared preset/global Effects Mix assignment. No Fractal settings, DSP, routing, or sound parity is claimed. The full vector is 40 values and retains legacy 35-/36-value browser/WASM inputs. At 48 kHz stereo state is 31,184 B (+40 B versus the prior 31,144 B measurement), with no new audio buffer, fixed latency, or process allocation. Focused tests and benchmark results are in `IMPLEMENTATION_CHECKLIST.md` and `LATENCY_AND_QUALITY.md`.

The Windows live host now exposes this existing project bypass control with startup options `--four-band-resonator-enabled on|off` and `--four-band-resonator-bypass-mode thru|mute`. It defaults to enabled with THRU selected. Native WASAPI-processor tests exercise both bypass outputs; the MinGW cross-build compiles the Windows CLI. Physical Windows endpoint playback was not run. A local Linux Release callback sample at 48 kHz stereo/128 frames measured active/THRU/MUTE p95 at 0.5329/0.0184/0.0188% of the 2.667 ms budget. The effect owns 31,184 B and the wrapper object is 5,048 B in this build; the bypass option adds no audio buffer or fixed latency. This is not Fractal device parity or Windows-device performance.

## FM9-family Delay block time ceiling (2026-12-12)

The November 2026 [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=4), printed p. 3, describes the Delay block as offering up to 16 seconds and lists two FM9 Delay instances in its product comparison. The guide's introduction names FM9, but Fractal's [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/) describes its recommended Blocks Guide as covering Axe-Fx III/FM3 and lists firmware v12.0 for FM9 Original/Turbo, without naming Mark II Turbo separately. The general block maximum does not establish that every Delay type or a particular firmware exposes the same range. Exact FM9 Mark II Turbo applicability and installed firmware remain unknown.

TabletFX now extends its existing standard Delay at picker ID 21 from a 2,000 ms to a project-authored 16,000 ms maximum. The 350 ms default, Delay category, picker ID, and active model count are unchanged. At 48 kHz stereo, the delay ring grows from 768,008 B to 6,144,008 B (+5,376,000 B); native effect state is 6,144,832 B and active browser/WASM effect memory is 6,144,648 B. The longer ring adds no fixed latency and processing allocates nothing.

On the AMD Ryzen 9 5950X Linux Release build at 48 kHz stereo / 128-frame callbacks, one 20,000-call benchmark run measured default-time p50/p95/p99/p99.9/max as 0.278/0.315/0.460/1.281/14.417% of the 2.667 ms callback budget with the 16-second capacity, and 0.278/0.294/0.332/0.775/2.646% at the full 16,000 ms setting. Both profiles had zero deadline misses and zero process allocations. The single-run maximum includes host scheduling variation; the p95 results do not establish a stable capacity-related CPU delta. Browser Play/capture with the existing local prerecorded Guitar-TECHS stereo DI reports 94,893,116 B whole-chain memory and 100,663,296 B allocated WASM memory, below the 128 MiB configured ceiling. Native exact-frame, Windows processor, offline CLI, browser/WASM, and MinGW checks pass. See [`LATENCY_AND_QUALITY.md`](../LATENCY_AND_QUALITY.md) for test details and the complete benchmark table.

The November guide's general FM9-family ceiling motivated this bounded project extension only. It does not establish that every Fractal Delay algorithm or the FM9 Mark II Turbo exposes 16 seconds. Exact model/firmware applicability and installed firmware remain unknown; no Fractal algorithm, setting, DSP, or sound parity is claimed. Human listening, physical device comparison, physical Windows playback, and sustained Android/Linux/Windows device timing remain manual.

## FM9 Mark II Turbo

### Lower-octave ambience and Reverb pitch voices (REV-10, 2026-12-08)

The November 2026 Blocks Guide documents a two-voice pitch shifter inside the
standard Reverb block: Pitch Mix, Voice 1/2 Shift, Voice Balance, Splice Time,
Pitch Feedback, Pitch Direction, Pitch Position (Input/Matrix/Feedback), Pitch
Modulation, and Pitch High Cut (200 Hz–20 kHz). It does not publish the shift
bounds for those Reverb voices, so the reviewed source does not establish that
the Reverb block reaches a particular interval such as −12 semitones. Pitch
High Cut is a high-frequency tone control, not downward transposition. The
separate Pitch block's documented chromatic/Octave Divider ranges must not be
transferred to this Reverb shifter.

The guide names FM9, but the live [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/)
lists v12.0 for Original/Turbo without naming Mark II Turbo; installed firmware
and exact-SKU applicability remain unresolved. The August 2022 v3.x FM9
Owner's Manual places Reverb on a dedicated CPU area but gives no comparable
per-effect DSP percentage or pitch-shifter latency. No numeric CPU estimate or
latency is available for this Reverb feature.

Sources: [November 2026 Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf),
printed pp. 93–96; [FM9 Downloads](https://www.fractalaudio.com/fm9-downloads/);
[FM9 Owner's Manual v3.x](https://www.fractalaudio.com/downloads/manuals/FM9/FM9-Owners-Manual.pdf).

### Reverb early-reflection branch and controls (2026-12-08)

The November 2026 Fractal Audio Blocks Guide names FM9 on its cover and lists
two Reverb blocks in the FM9 column of its product table (printed pp. 1–3).
Its Reverb diagram (p. 93) shows Early Reflections and Reverb Tail as parallel
branches inside the Reverb block, not as a separate effect block. The Advanced
page documents Early Level, Late Level, Early Diffusion, Early Diffusion Time,
Early Decay, Late Input Mix, and Mic Spacing for early-reflection level,
character, routing, and stereo width (pp. 94–95). Plate types omit the early
reflection controls; spring types have their own parameters.

The guide describes Economy/Normal/High/Ultra-High as qualitative reverb
quality-versus-CPU choices and says Echo Density affects CPU. It gives no
numeric DSP percentage or algorithm latency. Although the PDF names FM9, the
[FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/) describes
the guide as covering Axe-Fx III/FM3 and lists firmware v12.0 (2026-07-07) for
FM9 Original/Turbo, not FM9 Mark II Turbo by name. Exact applicability to this
revision and installed firmware remain unresolved; do not infer them from the
family guide.

Source: [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) — November 2026, printed pp. 1–3, 93–95; [FM9 Downloads](https://www.fractalaudio.com/fm9-downloads/) — checked 2026-12-08.

### Chorus Phase Reverse (2026-12-11)

The November 2026 [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=26), printed p. 26, says Chorus Phase Reverse can invert the left, right, or both effect channels. It does not specify a default or exact signal-path placement. The [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/) currently lists firmware v12.0 for FM9 Original and FM9 Turbo and describes the guide as covering Axe-Fx III/FM3; the guide cover also names FM9 but does not separately name the Mark II Turbo revision. Exact applicability to that comparison candidate and its installed firmware remain unknown.

TabletFX adds project-authored None/Left/Right/Both choices to the existing Modulation Chorus at picker ID 16 (display 17). None is the default. The selected polarity is applied to the corresponding wet channel before the existing wet/dry mix; Right has no effect on mono input. This routing and default are project choices, not a verified Fractal default or exact routing match. The control adds no picker row, delay storage, fixed path latency, or processing allocation. Native tests cover each stereo channel mapping, dry-only identity, mono behavior, invalid values, and allocation-free processing. Browser/WASM Play on existing local prerecorded guitar DI confirms all four settings reach the processor. The Windows WASAPI host exposes `--effect chorus --chorus-phase-reverse none|left|right|both`; `make -s test-windows-host` verifies option parsing, wrong-effect rejection, callback wet-channel behavior, and zero callback allocations, and the MinGW cross-build passes. Physical Windows endpoint playback remains untested. The control performs only a per-sample sign selection, and the measured desktop callback cost is recorded in `LATENCY_AND_QUALITY.md`. No Fractal DSP, setting, or sound parity is claimed.

### Chorus LFO Phase — project-authored stereo separation (2026-12-15)

The November 2026 [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=26), printed p. 26, says Chorus LFO Phase adjusts the phase differential between left and right voices. Its LFO appendix, printed p. 111, describes 0° as in-phase and 180° as phase-opposite, permits interim angles, and says Phase has no effect on Random. The project Chorus currently offers a sine LFO only, so Random behavior is not applicable. The source is family-level; the exact FM9 Mark II Turbo applicability and installed firmware remain unverified, as recorded above.

The existing Modulation Chorus ID 16 adds a project-authored 0–180° slider with 180° default, preserving the legacy opposite-phase stereo setting. For multi-voice Chorus, the right-channel phase offset is applied before each voice's phase-spread offset; mono ignores this control. Changes use the existing parameter-smoothing time. Trigonometric values are prepared off the audio callback, and the callback uses a complex rotation during an active phase ramp/intermediate phase; endpoint values use exact sign/identity paths. This adds no picker row, delay line, audio buffer, fixed latency, or process allocation. The implementation is not a claim of Fractal parameter defaults, exact voice routing, algorithm, DSP cost, or sound parity. Automated native, browser/WASM, offline CLI, and Windows checks plus measured CPU/state costs are recorded in the implementation checklist and latency report. Human listening, physical comparison, exact model/firmware applicability, physical Windows playback, and sustained target-device timing remain open.

### Chorus Right Delay Width — project-authored control (2026-12-15)

The November 2026 [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=26), printed p. 26, describes Chorus Width as reducing the right delay from the selected Delay Time toward 1 ms over 0–100%. It gives no default or interpolation curve. The family guide and FM9 downloads do not establish exact Mark II Turbo applicability or installed firmware.

TabletFX adds project-authored 0–100% Right Delay Width to the existing Modulation Chorus ID 16, default 0%. The project maps it linearly toward a 1 ms right-channel base delay and retains the existing LFO modulation; mono ignores it. The zero default follows the legacy delay path exactly. This is not a Fractal curve/default or sound-parity claim. The native reported state is 34,912 B and browser/WASM effect memory is 34,884 B at 48 kHz stereo. The control adds no delay storage, buffer, fixed latency, or process allocation. Native, browser/WASM local-guitar playback, Windows host, and benchmark checks pass; manual listening, exact model/firmware applicability, hardware playback, and target-device timing remain open.

## Fractal FM9-family Chorus and Flanger LFO1 Sync — project shared phase source (2026-12-12)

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

### Chamber and large-space Reverb types (2026-12-08)

The November 2026 Fractal Audio Blocks Guide, printed pp. 93–95, names
Chamber among the Reverb type families. The shared Reverb documentation covers
Time, Predelay, Size, frequency-dependent decay, diffusion, and early/late
paths, but the checked guide does not give a Chamber-specific algorithm or
control table, numeric Chamber defaults/ranges, CPU percentage, or latency.
Do not treat those shared controls as evidence of Chamber-only parameters.

The guide cover names FM9, but the live [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/)
describes guide coverage as Axe-Fx III/FM3 and lists v12.0 for FM9 Original and
Turbo, without naming Mark II Turbo separately. Exact compatibility with the
FM9 Mark II Turbo and its installed firmware remain unverified.

TabletFX now has a separate project-authored Chamber Reverb at Reverb picker
ID 156. Its four-line feedback-delay network, early taps, controls, ranges,
defaults, state, and performance are project choices; no Fractal topology,
settings, DSP, latency, or sound parity is claimed. See
`IMPLEMENTATION_CHECKLIST.md` and `LATENCY_AND_QUALITY.md` for verification.

Sources: [November 2026 Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) — printed pp. 93–95; [FM9 Downloads](https://www.fractalaudio.com/fm9-downloads/) — checked 2026-12-08.

### Reverb pitch shifter and reverse-granule direction (2026-12-08)

The November 2026 Fractal Audio Blocks Guide, printed pp. 93–96, describes
Reverb types grouped as Chamber, Cloud, Echo, Hall, Huge, Plate, Room, SFX, and
Spring. The standard Reverb block includes an integrated pitch shifter with
Pitch Mix; Voice 1/2 Shift; Voice Balance; Splice Time; Pitch Feedback; Pitch
Direction; Pitch Position (Input, Matrix, or Feedback); Pitch Modulation; and
Pitch High Cut (200 Hz–20 kHz). Direction reverses the shifted audio granules:
FOR/REV plays Voice 1 forward and Voice 2 reversed, while REV/FOR swaps those
directions. This describes reverse snippets within a reverb algorithm, not a
standalone effect that reverses the entire wet phrase. The guide gives no
numeric ranges/defaults for most of these controls. It warns that Matrix or
Feedback placement can become unstable when Pitch Mix and Pitch Feedback are
too high, and recommends keeping Pitch Feedback low or at zero in those
positions. Spring types have no pitch or modulation controls.

The guide cover names FM9, but the live [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/)
lists firmware v12.0 (2026-07-07) for FM9 Original and FM9 Turbo without naming
the Mark II Turbo separately. The [product page](https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit)
confirms the exact Mark II Turbo model and describes 10%+ more processing power
than the original; neither page confirms this guide's firmware applicability
to that exact SKU or the installed device firmware. The August 2022 FM9 v3.x
Owner's Manual says Reverb runs on a dedicated CPU area, so ordinary changes
may barely affect the main CPU meter; extreme settings can strain that area
without showing on that meter. It provides no numerical DSP percentage or
algorithm latency for these controls.

TabletFX already has separate project-authored Reverb processors: Reverse
Reverb at picker ID 144 / display 145 and Nonlinear Reverb at ID 135 / display
136. They cover the broad reverse and nonlinear roles but do not reproduce
Fractal's integrated pitch-granule path, and no duplicate processor was added.
Their measured state, callback-budget CPU, and zero-latency/zero-allocation
results are recorded in `LATENCY_AND_QUALITY.md`. No Fractal DSP, settings,
latency, or sound parity is claimed.

Sources: [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) — November 2026, printed pp. 93–96; [FM9 Downloads](https://www.fractalaudio.com/fm9-downloads/) — firmware v12.0 compatibility checked 2026-12-08; [FM9 Owner's Manual](https://www.fractalaudio.com/downloads/manuals/FM9/FM9-Owners-Manual.pdf) — August 2022, firmware 3.x, printed pp. 48–49, Original/Turbo; [FM9 Mark II Turbo product page](https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit).

### Spring-tank voicings (2026-12-08)

The November 2026 Blocks Guide, printed pp. 93–96, gives Spring types their
own Basic-page Time, Tone, Dwell, Predelay, Size, and Number of Springs
controls. The Spring Parameters section distinguishes `PARALLEL` from
`SERIES-PARALLEL`; the latter adds Scattering, which controls how quickly
spring echoes build into a dense wash. It also documents Diffusion and
Diffusion Time, Number Of Springs as spring density, Spring Tone, Spring Drive,
and Drip. These pages publish no numeric control bounds/defaults or
model-specific latency/DSP figures, and state that Spring types omit pitch and
modulation controls.

TabletFX's existing Spring Reverb remains a project-authored dispersive
feedback-delay network. It now offers project-defined 1–3-line count,
Parallel/Series-parallel routing, and 0–100% scattering (35% default), with
20 ms parameter smoothing and no added delay storage. These choices cover the
documented broad count/topology roles, but the project's cross-coupled lines,
controls, ranges, defaults, CPU and sound are not a Fractal spring tank or
parameter match. The effect adds no fixed dry latency or process allocation.

The November guide cover/introduction names FM9, but the live [FM9 Downloads
page](https://www.fractalaudio.com/fm9-downloads/) describes the guide's scope
as Axe-Fx III/FM3 and lists firmware v12.0 for FM9 Original/Turbo, without
naming Mark II Turbo. The installed firmware and exact applicability to that
SKU remain unknown.

[Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) — November 2026, printed pp. 93–96; [FM9 Downloads](https://www.fractalaudio.com/fm9-downloads/) — checked 2026-12-08.

### Plex Verb and granular ambience (2026-12-08)

The November 2026 Blocks Guide, printed pp. 87–90, describes Plex Delay as a
feedback matrix where each delay line feeds itself and the others. It can make
distinct echoes or smooth reverb-like textures. Its core types are Plex Delay
(no pitch effects), Plex Detune (eight pitch shifters, ±50 cents per voice),
Plex Shift (±24 semitones per voice plus per-voice detune), Plex Verb (large,
spacious reverb), and Shimmer Verb. Plex Verb adds Reverb Size and Decay Time;
Shimmer Verb adds Shimmer Intensity (0–10) and forward/reverse Direction. The
guide lists 40 additional variants, including **Granular Echoes**, but gives no
variant-specific algorithm description or control table. Do not transfer Plex
Detune's Granule Length or Plex Shift's pitch controls to that variant.

Common controls include Number of Delays (1–8), Decay Time, Diffusion,
Low/High Cut, Pre-Delay, Stack/Hold, per-line time/tempo, level and pan,
stereo spread, wet filter/LFO, envelope follower, ducker, modulation, and
spillover. Except where expressly stated above, this guide does not publish
numeric ranges/defaults for these parameters. Its product comparison table
lists up to one Plex Delay and two Reverb blocks for FM9. The FM9 Owner's Manual
says Plex Delay line count affects CPU; Reverb and Delay use dedicated CPU
areas that may still strain at extreme settings without appearing on the main
meter. No numerical device DSP percentage or algorithm latency is published.

The checked guide contains no text entry for “Spectral Reverb”; that does not
establish absence from every firmware. The FM9 Downloads page's guide summary
names Axe-Fx III/FM3 and its v12.0 listing names FM9 Original/Turbo, not Mark II
Turbo separately. The guide cover and introduction do name FM9. The exact Mark
II Turbo product page describes 10%+ more processing power than the original,
but does not resolve guide/firmware applicability to that SKU or installed
firmware.

TabletFX already separates related roles: project-authored Plex Verb at Reverb
ID 129; Spectral Reverb at Reverb ID 155 is a plate plus dual-head pitch delay,
not FFT spectral processing; Grain Delay at Delay ID 54; and Crystal Echoes at
Pitch ID 138. These are category-role coverage, not Fractal algorithms,
parameters, DSP, latency, or sound parity. No duplicate processor or picker
row was justified.

Sources: [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) — November 2026, printed pp. 3 and 87–90; [FM9 Downloads](https://www.fractalaudio.com/fm9-downloads/) — checked 2026-12-08; [FM9 Owner's Manual](https://www.fractalaudio.com/downloads/manuals/FM9/FM9-Owners-Manual.pdf) — August 2022, firmware 3.x, printed pp. 48–49; [FM9 Mark II Turbo product page](https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit) — checked 2026-12-08.

### Reverb Stack/Hold and Gated Tail (2026-12-08)

The November 2026 Fractal Audio Blocks Guide, printed pp. 94–95, documents
Stack/Hold as a Reverb control. HOLD defeats new input and lets the current tail
continue indefinitely; STACK retains the tail while leaving input open so new
material can be layered. The same guide describes a separate Gate/Expander
block on printed p. 52, with Threshold, Attenuation, Attack, Release, Hold, and
Sidechain Source controls. It does not say that this block gates a Reverb
return.

The guide describes Megatap on printed pp. 56–58 as a 4-second delay with 64
taps on FM9/FM3 and a Type page offering “20+” settings, but does not list
those type names. The [Fractal Audio Wiki Megatap page](https://wiki.fractalaudio.com/wiki/index.php?title=Megatap_Delay_block)
lists “Gated Reverb” as a Megatap type; that is secondary evidence, not a
manufacturer manual or proof of exact FM9 Mark II Turbo firmware behavior.
Accordingly, the project’s Gated option is a generic wet-only gate on its Room
Reverb and does not emulate the Fractal Megatap type or its topology.

The guide cover and introduction name FM9, while the [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/)
describes the Blocks Guide as covering Axe-Fx III/FM3 and lists firmware v12.0
dated 2026-07-07 for FM9 Original and FM9 Turbo without naming Mark II Turbo.
Exact Mark II Turbo applicability and installed hardware firmware remain
unknown.

TabletFX adds project-authored Off (default), Hold, Stack, and Gated options to
the existing Room Reverb at Reverb picker ID 28. Hold flushes pending predelay
and blocks new wet excitation. Stack keeps input open and uses an internal
project-authored ±8 wet-state cap, which may color unusually loud input. Gated
uses pre-reverb dry audio as its linked detector and attenuates only the wet
return; it uses project defaults of −36 dB threshold, −96 dB closed attenuation,
3 dB hysteresis, 0.5 ms attack, 80 ms hold, and 20 ms release. Both modes reuse
the existing reverb delay storage, preserve the immediate dry path, add no
fixed latency, and allocate nothing in `process()`. The embedded gate adds
104 B to the reported 48 kHz stereo instance compared with the previous
measurement. Project controls and DSP do not claim Fractal settings, topology,
DSP, or sound parity.

Focused native tests cover gated early-wet passage, late-tail attenuation,
immediate dry preservation, reset, and zero allocation in addition to Hold and
Stack behavior. HeadlessChrome 151 browser/WASM Play on the local prerecorded
Guitar-TECHS DI verifies the categorized Reverb row, Hold/Stack differences,
and Gated closed-tail attenuation. The Windows MinGW shared-core/offline-renderer
cross-build passes; native Windows audio playback remains untested. CPU,
memory, and callback-budget figures are in `LATENCY_AND_QUALITY.md`. Human
listening, hardware comparison, exact Mark II Turbo applicability, installed
firmware, and target-device timing remain open.

Sources: [Fractal Audio Systems Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) — November 2026, printed pp. 52, 56–58, and 94–95; [FM9 Downloads](https://www.fractalaudio.com/fm9-downloads/), checked 2026-12-08; [Fractal Audio Wiki — Megatap Delay](https://wiki.fractalaudio.com/wiki/index.php?title=Megatap_Delay_block), checked 2026-12-08 (secondary source).

### Reverb frequency-dependent decay — project-authored Room mapping (2026-12-11)

The November 2026 Blocks Guide, printed p. 94, describes the Reverb block as
multiband and names **Crossover Frequency**, **Low Freq Time**, and
**High Freq Time** for separate low/high decay behavior. It gives a room with
curtains as an example of shortening high-frequency decay. For Spring types,
the Basic page instead shows Time, Tone, Dwell, Predelay, Size, and Number of
Springs. The guide does not publish numeric ranges, defaults, or processing
cost for these three controls. Exact FM9 Mark II Turbo applicability and
installed firmware remain unknown.

TabletFX maps those roles onto the existing project-authored Schroeder-style
Room Reverb at Reverb ID 28. The mode is Off by default; it applies a one-pole
low/high split to the already damped comb feedback and weights the bands with
separate T60 feedback gains. Project values are 80 Hz to
min(8 kHz, 0.4 × sample rate) for crossover (500 Hz default) and 0.15–8 s for
each band time (both default to 0.8 s). A 20 ms ramp smooths control changes;
equal band times reconstruct the prior damped feedback response. Enabling the
mode seeds both band times from the existing Decay value. These ranges,
defaults, topology, DSP, and sound are project-authored and do not claim
Fractal settings, algorithm, latency, DSP, or sound parity.

Sources: [Fractal Audio Systems Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) — November 2026 cover, printed p. 94; checked 2026-12-11. The guide identifies the control roles and Spring Basic-page controls but publishes no numeric bounds/defaults or DSP cost.

### Synth — Bypass Mode (2026-12-07)

The November 2026 Fractal Audio Blocks Guide, printed pp. 4 and 102, lists
Bypass and Bypass Mode on the Synth block's Mix page. The common page describes
the mode roles and cautions that available choices vary by block; it does not
identify the Synth block's exact mode list or default. The guide is FM9-family
evidence, but the [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/)
describes the guide as covering Axe-Fx III/FM3 and lists firmware v12.0 for FM9
Original/Turbo, not Mark II Turbo by name. Mark II Turbo applicability and
installed firmware remain unknown.

TabletFX extends its existing project-authored Three-Voice Tracked Synth at
picker ID 78 with two bypass choices: **THRU** (default) preserves the input
unchanged while bypassed, and **MUTE** silences the output while bypassed. This
is a project-authored subset, not a claim that the Fractal Synth exposes those
exact choices. The THRU handler returns without touching samples; MUTE fills
the supplied block with zeroes. The active Synth processing path is unchanged;
the bypass control adds no delay buffer, fixed latency, or processing
allocation. Its behavior does not establish Fractal settings, DSP, or sound
parity.

The native test covers THRU identity, MUTE silence, invalid-channel pass
through, invalid-mode fallback, and no allocation. Browser/WASM Play on local
prerecorded Guitar-TECHS DI confirms THRU against the disabled dry path (maximum
absolute difference 2.824e-13) and exact silence in MUTE. The Windows
MinGW shared-core/offline-renderer cross-build passes; Windows device playback
is not verified. See `LATENCY_AND_QUALITY.md` for current full-Synth CPU and
memory measurements and the remaining firmware/device limits.

Source: [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) — November 2026, printed pp. 4 and 102; checked 2026-12-07.

### Three-oscillator Synth comparison and project verification (2026-12-08)

The November 2026 Blocks Guide, printed p. 102, describes a **three-oscillator
monophonic** Synth. It tracks single-note playing; three voices do not mean
three-note input polyphony. A shared Tracking Mode selects GUITAR or BASS
range, with BASS tracking one octave lower to about F♯0. Each voice has Type
(Sine, Triangle, Square, Sawtooth, Random, White Noise, Pink Noise, Off), Track
(Off, Envelope Only, Pitch + Envelope, Quantize), Frequency, Shift, Tune
(±50 cents), Duty Cycle (Triangle/Square only), Pan, low-pass Filter
Frequency/Q, Attack, and its own Level. The block also exposes Mix, Level,
Balance, Bypass, Bypass Mode, and
Global Mix. The guide says setting a voice Off helps conserve CPU. Most numeric
bounds/defaults, detector quality and latency, and DSP cost are not published.

The [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/), checked
2026-12-08, lists v12.0 for FM9 Original and FM9 Turbo but does not name Mark II
Turbo. Its brief Blocks Guide description says Axe-Fx III/FM3, while the current
PDF itself names FM9. This supports an FM9-family comparison; it does not
confirm exact Mark II Turbo firmware applicability or the installed device
firmware. The [exact-model product page](https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit)
names FM9 Mark II Turbo but does not resolve that firmware caveat.

TabletFX's existing Three-Voice Tracked Synth is a project-authored comparison
at Pitch ID 78. It shares one monophonic detector across three independently
configured oscillators and provides the documented control roles, including a
Guitar/Bass detector-range selector. Detector design, project bounds/defaults,
mix law, and DSP are independent choices; no Fractal settings, algorithm, or
sound parity is claimed. On deterministic F♯0 input, the project's first
reported estimate at 21.333 ms is inaccurate, its first estimate within 2%
arrives at 96 ms, and its voice settles within 1% at 117.333 ms. These are
project tracking-response measurements, not Fractal or end-to-end latency; the
project adds zero fixed audio-path frames.

On 2026-12-08, focused native CTest, HeadlessChrome 151 browser/WASM Play on the
local prerecorded 48 kHz stereo Guitar-TECHS DI, and the Windows MinGW
shared-core/offline-renderer cross-build passed. The browser exercised three
voices, Bass tracking, Mix/Level/Global Mix/Balance, and THRU/MUTE bypass. The
project state is 1,030,400 B (`sizeof` 534,360 B) and `process()` allocates
nothing. Two Release benchmark runs on Ryzen 9 5950X at 48 kHz stereo/128 frames
measured default three-voice Mix p95 at 18.34% and 18.42%, p99 at 22.22% and
21.68%, and p99.9 at 28.34% and 27.70% of the 2.667 ms callback budget, with no
misses in either 20,000-callback run. Secondary profiles varied more and
included deadline misses; see the full run notes in `LATENCY_AND_QUALITY.md`.
These are isolated desktop processor-call figures, not Fractal DSP estimates or
Android/Linux/Windows device guarantees. Listening, real-bass response, physical
FM9 comparison, installed firmware, and native Windows audio remain open.

**Detector-demand optimization (2026-12-09):** The project now runs its shared
Guitar/Bass pitch detector only while a non-Off voice uses Pitch + Envelope or
Quantize tracking. Manual-frequency and Envelope-only voices do not need the
detector. When tracking demand changes, only detector history is cleared; the
existing shifter, dry-delay, filter, and generated-audio state remain separate.
The diagnostic detected frequency reports 0 Hz while no voice requires pitch
tracking and starts with a fresh analysis window when tracking is enabled. This
is a project performance choice, not a Fractal control or algorithm. In a
matched 48 kHz stereo/128-frame Ryzen 9 5950X Release benchmark, the all-voices-
Off profile fell from 10.7658/14.2924/19.3408/23.0200/36.5564% to
0.0338/0.0585/0.0750/0.2070/2.2485% p50/p95/p99/p99.9/max of the 2.667 ms
callback budget. Active-profile checksums matched the baseline; every final
profile had zero processing allocations and deadline misses. Reported native
state increased by 8 B to 1,030,408 B. No new buffer or fixed sample-path
latency was added. Desktop timing is not target-device performance.

**Windows WASAPI live-host route (2026-12-14):** Existing project Pitch ID 78
can now be selected with `--effect fractal-three-voice-synth`. Startup options
cover the project Guitar/Bass range, all three voices' waveform/tracking and
numeric controls, output Level, Mix, Balance, Global Mix, and bypass state/mode;
startup reports the chosen tracking mode, Mix, bypass state/mode, and effect
memory. The route creates and configures the existing Synth before callback
processing, retains its 96 kHz ceiling, and adds no picker row, DSP stage,
effect-state bytes, fixed audio-path frames, or callback allocations. The
focused 48 kHz stereo Guitar-TECHS DI test reports 1,030,632 B through the
current effect-memory accessor. Four Linux Release runs of the whole active
processor measured p50/p95/p99/p99.9/maximum ranges of
11.4460–12.1998/15.6597–16.4551/17.6724–27.4511/21.7532–41.1971/43.7630–90.5113%
of the 2.6667 ms callback budget. All had 0/20,000 deadline misses and zero
callback allocations. The related deterministic F♯0 core benchmark reports
14.7169% p95 and 17.3806% p99. These are desktop processor measurements, not an
incremental route-cost comparison, Fractal DSP, or device guarantee. Focused
CTest and the MinGW Windows host/test build pass; physical Windows endpoint
playback remains unverified. The source/control and firmware applicability
qualifications above remain unchanged.

### Dual / Quad Chromatic — Pitch

The November 2026 Fractal Audio Blocks Guide, pp. 76–79, describes Dual
Chromatic, Quad Chromatic, and Quad Chromatic Delay as fixed mono- or
polyphonic pitch shifting. The PDF cover and introduction explicitly name
FM9, so these are direct FM9-family controls, not only Axe-Fx III/FM3
cross-family evidence. The short description on the [FM9 Downloads
page](https://www.fractalaudio.com/fm9-downloads/) still describes the guide as
covering Axe-Fx III and FM3, but the current PDF itself includes FM9. The guide
does not separately identify the Mark II Turbo revision or its firmware. The
Downloads page lists firmware v12.0 (2026-07-07) for FM9 Original and FM9
Turbo, without naming Mark II Turbo; installed hardware firmware is unknown.

The Guide lists these controls and distinctions:

| Control or type | Documented behavior |
| --- | --- |
| Shift / Detune / Delay | Per-voice Shift ±24 semitones, Detune ±50 cents, and Delay 0–2,000 ms. |
| Level / Pan | Per-voice output level and pan; no numeric bounds or defaults are published. |
| Dual Chromatic | Two voices. Feedback is cross-coupled before the shifters, so repeats can continue moving in pitch. |
| Quad Chromatic | Four voices with no feedback. |
| Quad Chromatic Delay | Four voices with per-voice feedback after the shifters; repeats retain their shifted pitch and do not cross over between voices. |
| Input Mode | Mono sums inputs before processing. Stereo routes L to voices 1/3 and R to voices 2/4 for Quad types; Dual routes L/R to voices 1/2. |
| LFO | Shared Rate, Tempo, and Depth modulate detune. The Guide describes 90-degree phase offsets among voices. |
| Master and Mix | Master Level, Pan, Feedback, Pitch, Delay, and Mix. |
| Common Pitch Mix / Level | Mix, Level, Balance, Bypass, Bypass Mode, Input Gain, Kill Dry, and Global Mix (printed p. 86). |
| Detector Source | Block In or physical Input 1/2/3/4 supplies pitch information. Block In can follow delay/effect tails and Pitch-block feedback; a physical input is independent of preceding preset effects. Detune and Crystal types do not use the detector. |
| Pitch Tracking | Chromatic types can optimize shifting for single NOTES or CHORDS; the guide gives no algorithm, quality, or latency measurements. |
| Formant Correction | ON/OFF for Chromatic, Diatonic, Arpeggiator, and Custom Shifter; intended to retain natural guitar/cab resonances during larger shifts. |
| Formant Shift | ±12 semitones for the resonances without changing pitch; works together with Formant Correction. |

**Pitch-control applicability audit (2026-12-06):** the current Blocks Guide PDF
names FM9 in its introduction and says some features vary by product, while the
live FM9 Downloads page describes the guide as covering Axe-Fx III/FM3 only.
Firmware v12.0 is listed for FM9 Original/Turbo, not Mark II Turbo by name. The
exact Mark II Turbo controls and installed firmware therefore remain unverified.
The guide does not provide tracking or formant algorithms, defaults (except
Formant Shift's ±12-semitone span), DSP cost, or latency for these controls.

**Notes/Chords tracking audit:** The Guide describes this as a tracking mode for
the Chromatic pitch shifter on printed p. 77 (PDF p. 78); it does not specify
the detector algorithm or numeric mode latency. TabletFX Pitch ID 112 applies
fixed shifts without input-note detection. The project’s monophonic trackers
at Synth ID 78 and Diatonic Harmonizer ID 115 do not expose a chord-optimized
mode. No current
project effect directly maps to the Fractal Notes/Chords setting. A future
implementation needs a separate project-authored design. Exact FM9 Mark II
Turbo applicability and installed firmware remain unknown; no Fractal DSP,
tracking-quality, or sound parity is claimed.

**Tracking and Detector Source recheck (2026-12-14):** The November 2026 Blocks Guide, printed p. 77 / PDF p. 78, says Chromatic Pitch types can optimize for single NOTES or CHORDS, but publishes no detector algorithm, mode default, quality, or latency. Its separate **Tracking** splice-length control is for Whammy and Virtual Capo. Detector Source is Block In or Input 1/2/3/4; Block In analyzes the Pitch block input and can include effect tails and Pitch feedback, while a numbered input is an independent physical-input tap unaffected by other preset effects. The Input/Output page, printed p. 5 / PDF p. 6, maps each numbered Input block to its corresponding physical input. Detune and Crystal do not use Detector Source.

The current FM9 Downloads page, checked 2026-12-14, still describes the linked guide as Axe-Fx III/FM3 material and lists firmware v12.0 (2026-07-07) for FM9 Original/Turbo without separately naming Mark II Turbo; its linked FM9 Owner's Manual is v3.x dated 2022-08-17. Installed firmware and Mark II Turbo applicability remain unknown. Code review confirms Pitch ID 112 performs fixed shifts without input-note tracking and does not receive an independently selectable physical Input 1–4 detector bus. No selector or NOTES/CHORDS control is added: without the underlying tracker and input routing, either would misrepresent behavior. This remains an explicit implementation gap, not a negative feature claim.

Sources: [November 2026 Blocks Guide, Detector Source and Pitch Tracking, printed p. 77 / PDF p. 78](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=78); [Input/Output page, printed p. 5 / PDF p. 6](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=7); [FM9 Downloads and firmware, checked 2026-12-14](https://www.fractalaudio.com/fm9-downloads/).

The Blocks Guide documents these controls for the FM9 family, but does not
publish their algorithms, tracking quality, latency, DSP use, or simultaneous
availability. It does not separately state whether the FM9 Mark II Turbo or
its installed firmware changes any of these controls.

### TabletFX project implementation

TabletFX keeps one **Fractal Chromatic Pitch · project-authored** row at Pitch
picker ID 112 / display 113, disabled by default. It does not add a second
picker row or claim Fractal settings, DSP, topology, or sound parity. The
project implements a bounded fixed-shift, dual-tap crossfade shifter with two
or four parallel voices, per-voice Shift, Detune, Delay, Level, Pan, and
Dual-only feedback. Shared controls provide Mono Sum or Stereo Split input,
LFO rate/tempo/depth, Master Level/Pan/Feedback/Pitch/Delay, and Mix. All
project ranges and defaults are authored for this implementation; they are not
copied Fractal defaults.

The project voice ranges are Shift ±24 semitones, Detune ±50 cents, Delay
0–2,000 ms, Level −60 to +12 dB, and Pan −100 to +100%. Dual feedback is
project-limited to 0–0.9 and is ignored in Quad mode. Shared project ranges are
Mix 0–100%, Master Level −60 to +12 dB, LFO Rate 0.05–10 Hz, LFO Tempo
20–300 BPM, tempo division 0–16 beats, LFO Depth 0–50 cents, Master Pan and
Pitch scales −2 to +2, and Master Feedback and Delay scales 0–2. The browser
panel starts in Quad / Mono Sum with 35% Mix, 0 dB Master Level, 0.5 Hz free
LFO, 120 BPM, zero LFO depth, and unity Master scales. The project voice
starting shifts are +7/−12/0/0 semitones; the last two are quieter voices in
the four-voice UI default.

The project-authored Kill Dry control is Off by default. When enabled it
removes only the direct-input contribution while preserving the existing
Mix-scaled pitch voices; live switching applies a 5 ms dry-path ramp. This is
not a Fractal mix law or settings claim.

**Pitch Low Cut / High Cut audit (2026-12-09):** the November 2026 Blocks
Guide, printed p. 86, says the Pitch block's Low Cut and High Cut affect the
wet signal only and roll off lows or highs gently at 6 dB. It does not publish
cutoff ranges, defaults, filter topology, latency, or DSP use. The FM9 Downloads
page describes the Guide as covering Axe-Fx III/FM3 although the PDF cover
names FM9; the page lists firmware v12.0 for FM9 Original/Turbo, not Mark II
Turbo by name. Exact Mark II Turbo applicability and installed firmware remain
unverified.

The existing project-authored Pitch ID 112 now adds wet-only Low Cut and High
Cut controls, both defaulting Off (0 Hz). Project cutoffs span 0–20 kHz; the
browser exposes 0–2 kHz for Low Cut and 0–20 kHz for High Cut. Nonzero values
use project-authored first-order filters after the summed pitch voices and
feedback capture, before wet/dry Mix. They add no buffer or fixed latency; the
48 kHz STFT pitch engine still reports 5.333 ms wet algorithmic latency, while
dry remains immediate. The implementation does not claim Fractal filter
topology, parameter defaults/ranges, settings, DSP, or sound parity.

**Pitch Mix Kill Dry audit (2026-12-09):** the November 2026 Blocks Guide's
common Mix/Level section, printed p. 4, defines Kill Dry as removing the dry
signal while other settings continue to work; its printed p. 86 Pitch Mix
page lists Kill Dry alongside Mix, Level, Balance, Bypass, Bypass Mode, Input
Gain, and Global Mix. No numeric default, DSP cost, or effect-specific
implementation detail is given. The PDF cover names FM9, while the live FM9
Downloads page still describes Axe-Fx III/FM3 scope; v12.0 lists FM9 Original
and FM9 Turbo, not Mark II Turbo by name. Exact Mark II Turbo applicability and
installed firmware remain unknown.

Existing project-authored Pitch ID 112 now adds Kill Dry Off by default. When
enabled it suppresses only the immediate direct-input contribution; the
existing project Mix scaling on generated pitch voices remains active. A
project-authored 5 ms linear dry-path ramp applies only when this toggle
changes, to reduce clicks; ordinary Mix changes remain immediate. It adds no
buffer, fixed latency, processor history, or processing allocation. The
setting reuses existing pitch state and is not a Fractal parameter default,
mix-law, DSP, or sound-parity claim.

**Pitch Formant Correction / Shift audit (2026-12-09):** the November 2026
Blocks Guide, printed pp. 77–78, lists Formant Correction On/Off for Chromatic,
Diatonic, Arpeggiator, and Custom Shifter, plus Formant Shift from −12 to +12
semitones without changing pitch; Shift works together with Correction. The
Guide does not state the controls' defaults, algorithm, DSP use, or latency.
The FM9 Downloads page describes the Guide as covering Axe-Fx III/FM3 even
though the PDF names FM9; the page lists v12.0 firmware for FM9 Original/Turbo,
not Mark II Turbo by name. Exact Mark II Turbo availability and installed
firmware remain unknown.

Project Pitch ID 112 now exposes a project-authored Formant Correction toggle
(Off default) and Formant Shift (0-semitone default, −12…+12). Shift is inactive
while Correction is Off. The controls reuse the existing `PolyPitchShifter`
spectral-envelope path on every active pitch voice; they add no buffer, fixed
latency, or process allocation and add 8 B to reported native and browser
effect state. Project tests establish independence from musical pitch
transposition, not tracking-note changes or Fractal algorithm behavior. This
implementation does not claim Fractal controls, defaults, DSP, settings, or
sound parity. The separate Custom Shifter at ID 146 also has project-authored
formant-envelope controls; neither implementation establishes the other's
hardware behavior.

**Pitch per-voice Mix (project-authored; 2026-12-13):** the November 2026
Blocks Guide's Pitch Mix page names Mix but does not publish a per-voice blend
law, smoothing time, or numeric default. The project adds a 0–100% wet control
to each active Pitch ID 112 voice, with 100% default to preserve the existing
shifted-voice output. Changes ramp sample-by-sample over 5 ms against the
shifter's existing latency-aligned dry path. The control adds no audio buffer,
fixed latency, or processing allocation. It does not claim Fractal mix law,
settings, DSP, or sound parity. Exact FM9 Mark II Turbo applicability and
installed firmware remain unknown.

The matched Release benchmark for Formant Correction used `std::clock()`
process CPU time and counted deadline misses separately with wall time. It
observed 1–3 wall misses per 20,000 callbacks in Correction-On Quad profiles;
one neutral-Shift Quad process-CPU maximum was 102.825% of a callback budget.
No cause is assigned to these misses, and the Quad Correction-On profiles are
not shown deadline-safe. Code inspection traces the added work to the existing
per-channel/per-voice cepstral envelope calculation. No low-risk optimization
isolated to Pitch ID 112 was justified without changing the shared shifter
behavior used by other effects, so the control remains Off by default. Full
percentiles and paired deltas are recorded in `LATENCY_AND_QUALITY.md`.

Pitch ID 112 still does **not** implement the Guide's Detector Source or Pitch
Tracking controls. The browser/native chain has no independently selectable
physical detector-input bus, and ID 112 performs fixed shifting without
input-note detection, so those documented choices are not exposed as cosmetic
controls. The existing
`FractalChromaticHarmonizer` implements Quad Chromatic Delay's feedback-after-
shift topology, with a separate post-shift feedback path per voice. The new
`FractalChromaticPitch` implementation adds Dual mode's cross-coupled
pre-shifter feedback path. Native tests exercise both project-authored feedback
behaviors. They do not establish Fractal DSP, settings, tracking quality, or
sound parity. Input-note tracking quality remains unverified.

### Verification and performance

- `make test-fractal-chromatic-pitch` passed focused native tests for parameter
  bounds, mono/stereo routing, shifted read age, reset, finite output,
  callback-partition consistency, feedback behavior, and zero process-time
  allocations.
- `make web-test-fractal-chromatic-pitch` passed browser/WASM Play with the
  existing prerecorded stereo Guitar-TECHS DI. It checked the Pitch ID 112
  row, disabled default, control mapping, and changed output from Play captures;
  two wet-filter Play captures differ from bypass (RMS differences 0.024450
  and 0.045712; capture alignment varies, so this is not a fidelity measure).
- `make test-windows-host` passed parser and stereo processing coverage for
  Low/High Cut with zero callback allocations. `make windows-cross-build`
  compiled the MinGW Windows live host. Physical Windows playback remains
  untested.
- Formant follow-up (`make test-fractal-chromatic-pitch`) verifies Off/0 project
  defaults, ±12-semitone clamping, pitch/formant independence, all-active-voice
  control propagation, finite output, unchanged fixed latency/state, and zero
  processing allocations. The HeadlessChrome browser test completed six local
  Guitar-TECHS DI Play captures; Correction at 0 Shift changed output by RMS
  0.04159796 and Correction at +12 changed it by RMS 0.00263903 from the
  corrected neutral capture. These are capture-change checks, not fidelity
  measures. WASAPI host parser/processor tests and the MinGW live-host build
  passed for the new controls; physical Windows playback remains untested.
- Kill Dry follow-up passed `make test-fractal-chromatic-pitch`, the seven-capture
  local Guitar-TECHS DI browser/WASM Play test, `make test-windows-host`,
  `make windows-cross-build`, and full `make test` (13 fixture-safety tests,
  6 descriptor tests, and 167/167 CTests including the offline CLI route). The
  measured browser Kill Dry difference RMS is 0.03311294 with wet RMS
  0.02279350. CPU shares, paired deltas, memory, latency, and callback misses
  are recorded in `LATENCY_AND_QUALITY.md`; no Fractal DSP or sound parity is
  claimed.
- Formant benchmark details are in `LATENCY_AND_QUALITY.md`. Correction Off
  retains the existing pitch-block workload, while the new correction path adds
  about 11.9–13.3 percentage points p95 in Dual and 20.9–22.5 points in Quad
  modes on the measured desktop. Quad Correction On had 1–3 wall deadline
  misses in 20,000 callbacks per profile; this cost is project CPU, not Fractal
  DSP use, and needs target-device timing.
- `make bench-fractal-chromatic-pitch` measured 48 kHz stereo, 128-frame
  callbacks, and a 2.667 ms callback budget. Across 20,000 callbacks, Dual
  p50/p95/p99/p99.9/max was 6.08/6.72/10.46/23.42/78.27 µs
  (0.23/0.25/0.39/0.88/2.94% of budget); Quad was
  8.47/8.59/14.11/19.23/209.01 µs
  (0.32/0.32/0.53/0.72/7.84%). These are desktop callback measurements, not a
  target-device performance guarantee.
- Native state was 776,096 B; browser telemetry reported 776,068 B for effect
  ID 112. Both use the same per-effect definition—`sizeof(*this)` plus the
  processor-owned history buffer, excluding caller buffers, allocator
  metadata, and backend/runtime overhead. The 28 B difference is consistent
  with native 64-bit and WASM32 object layouts, rather than different measured
  scopes. The object size and history capacity were not separately logged, so
  that attribution is an ABI-based inference.
- The direct dry path is immediate. At 48 kHz, wet reads age from 0.021 to
  20.021 ms before the optional per-voice delay. These are read ages, not
  end-to-end latency; crossfade phase affects the wet read position.

Sources:

- [Fractal Audio Systems Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) — November 2026, pp. 76–79; checked 2026-12-06. The PDF cover and introduction include FM9; the Downloads page's short description still says Axe-Fx III/FM3.
- [FM9 Downloads and firmware compatibility](https://www.fractalaudio.com/fm9-downloads/) — live page checked 2026-12-02; v12.0 listing is for FM9 Original/Turbo, not Mark II Turbo.

## FM9 Mark II Turbo — Formant Bypass Mode control role (2026-12-02)

The November 2026 Blocks Guide, printed pp. 4 and 51, lists Bypass and Bypass
Mode for the Formant block. The Guide says available bypass modes vary by block,
but does not enumerate the Formant block's options. Its common definitions say
MUTE silences wet and dry output, while THRU disengages the block as a shunt.
These are Fractal Audio's general mode meanings, not proof that Formant exposes
both choices on FM9 Mark II Turbo or the user's installed firmware.

TabletFX adds a project-authored Mute/Thru subset to its existing Formant Filter,
defaulting to Thru. Mute clears output only while the effect is bypassed. This
does not add a picker row, audio latency, a sample buffer, or a callback-time
allocation. The browser/WASM processor state is 668 B, 4 B above the previous
Formant Control LFO build. The Mute fill's isolated CPU cost is not separately
benchmarked; no Fractal bypass-option, DSP, settings, or sound parity is claimed.

Native tests cover exact dry preservation in Thru, exact silence in Mute,
unsupported-channel safety, and no callback allocation. The focused browser/WASM
Play check used the existing local prerecorded Guitar-TECHS stereo DI at 48 kHz
for 48,000 frames and confirmed audible Thru output and silent Mute output.
Windows MinGW verification is recorded with the checkpoint. Physical-device
behavior, exact Mark II Turbo firmware applicability, installed firmware, and
human listening remain open.

Sources:

- [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) — November 2026, printed pp. 4 and 51.
- [FM9 Owner's Manual](https://www.fractalaudio.com/downloads/manuals/FM9/FM9-Owners-Manual.pdf) — v3.x, 2022-08-17, for FM9 Original/Turbo; exact Mark II Turbo applicability unknown.
- [FM9 Downloads](https://www.fractalaudio.com/fm9-downloads/) — checked 2026-12-02; lists v12.0 for FM9 Original/Turbo, not Mark II Turbo separately.

## FM9 Mark II Turbo — Barber Pole Phaser and Custom Shifter source audit (2026-12-02)

### Barber Pole Phaser

The November 2026 Fractal Blocks Guide describes Barber Pole as a Phaser type intended to give a Shepard-like continuously rising or falling sweep. The Barber Pole-specific controls include **Sweep Direction** (up/down) and **Filter Q**. Common Phaser controls include Rate/Tempo, Depth, Feedback, Manual, Order, feedback point, minimum/maximum sweep frequencies, LFO shape/phase/quantization, Mix, Level, and Bypass. The checked guide does not publish numeric bounds or defaults for these Barber Pole controls, nor algorithm topology, DSP use, latency, or instance limits. A generic Phaser entry is related function coverage but does not establish this specific sweep behavior.

The Windows WASAPI host now exposes the existing project effect as
`--effect barber-pole-phaser` with project-authored startup controls; it adds no
picker row. Its 344 B native state is reused with zero added dry-path frames.
Focused parser/callback tests include local Guitar-TECHS DI playback matching
the shared implementation, and the MinGW live-host build passes. Physical
Windows endpoint playback remains untested. Host callback CPU and memory
results are recorded in `LATENCY_AND_QUALITY.md`; no Fractal DSP, settings, or
sound parity is claimed.

### Custom Shifter — project-authored Pitch effect

The November 2026 Fractal Audio Blocks Guide, printed p. 76, describes Custom
Shifter as the Dual Diatonic type with custom scales: two independently scaled
voices. The Guide names Key, Glide Time (p. 80), per-voice Detune and Delay,
Level, and Pan; it gives Detune as ±50 cents and Delay as 0–2,000 ms. The common
Pitch-block Mix and Level roles are described on p. 86. This type has no
documented Feedback or LFO control. Apart from the stated Detune and Delay
limits, the checked guide does not publish numeric bounds/defaults for these
controls.

The FM9 Owner's Manual v3.x, §13, printed pp. 93–94, documents 32 global custom
scales. Each has twelve chromatic-note entries spanning ±24 semitones; the
entries default to zero shift. This is a mapping of incoming pitch classes,
not evidence of polyphonic note tracking. The sources do not establish tracking
accuracy, first-note response, or the number of simultaneous input notes.

TabletFX implements a disabled-by-default project-authored effect at Pitch
picker ID 146 / display 147. It reuses the existing monophonic pitch detector
and pitch shifter, with two independent editable twelve-note maps. The maps are
shown C through B and use A as the Key reference; the map editor is a project UX
choice, not Fractal's 32-slot global storage behavior. Project map range is
±24 semitones per entry. Project defaults are Key A, zero Glide, 35% Mix, 0 dB
common Level, voice maps of all 0 and all +12 semitones, 0 cents Detune, zero
Delay, −9 dB voice Level, and centered Pan. Project bounds are Key C–B, Glide
0–500 ms, Mix 0–100%, common/voice Level −60…+12 dB, Detune ±50 cents, Delay
0–2,000 ms, and Pan ±100%. The numeric Glide, Mix, Level, Pan, and map-editor
choices are project-authored wherever the Guide does not publish limits or
defaults. It does not claim Fractal DSP, settings, input-note polyphony,
tracking quality, latency, or sound parity.

Dry audio has zero fixed path latency. At 48 kHz, a 220 Hz test tone reached a
confirmed detector note after 640 samples (13.33 ms); this is first-note
tracking response, separate from fixed audio latency and dependent on input
pitch. Wet pitch history reads 1–960 samples behind at 48 kHz, separately from
the optional per-voice delay. Processing allocates nothing in the audio
callback. Two configured 2 s delay rings add 768,016 B; the browser configures
them in the worklet control-message path, outside rendering.

### Model and firmware applicability

The current product listing names the **FM9 Mark II Turbo**. The November 2026 Blocks Guide is family-level and its published scope does not explicitly establish Mark II Turbo firmware behavior. The FM9 downloads page lists firmware v12.0 dated 2026-07-07 as compatible with FM9 Original and FM9 Turbo, but does not name Mark II Turbo. Installed hardware firmware is unknown; do not treat the listed v12.0 compatibility as confirmation for that SKU.

Sources:

- [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) — November 2026; Barber Pole Phaser pp. 73–75, Custom Shifter/Dual Diatonic identity p. 76, Glide Time p. 80, and Pitch-block Mix/Level p. 86.
- [FM9 Owner's Manual](https://www.fractalaudio.com/downloads/manuals/FM9/FM9-Owners-Manual.pdf) — §13, printed pp. 93–94; 32 custom scales and twelve-note mappings.
- [FM9 Downloads and firmware compatibility](https://www.fractalaudio.com/fm9-downloads/) — firmware v12.0 compatibility and date.
- [FM9 Mark II Turbo product page](https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit) — exact currently listed model name.

## FM9 Mark II Turbo — Gate/Expander source audit (DYN-03, 2026-12-09)

The November 2026 [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf), printed p. 52, lists four Gate/Expander types: Classic Expander, Classic Gate, Modern Expander, and Modern Gate. The documented controls include Threshold; Ratio for expanders versus Attenuation for gates; Attack and Release; Knee Type on Modern Expander; Hold on gate types; Sidechain Source; Peak/RMS detection for expanders; and detector-only Low Cut and High Cut. It publishes no numeric bounds/defaults, DSP cost, latency, or instance limit. The guide is family-level evidence and does not establish the exact FM9 Mark II Turbo firmware behavior. The FM9 downloads page describes the guide as covering Axe-Fx III/FM3; firmware v12.0 lists FM9 Original/Turbo but not Mark II Turbo separately. Installed firmware is unknown.

TabletFX adds **Gate / Expander · project-authored** at Dynamics picker ID 158 / display row 159, disabled by default. Its four mode choices cover the documented control roles; project defaults select Modern Expander, Threshold −45 dB, Ratio 2:1, Attenuation −72 dB, Attack 2 ms, Release 100 ms, Hold 20 ms, Knee 6 dB, RMS detection, linked L+R, and detector cuts at 20 Hz / 20 kHz. Project bounds are Threshold −90…0 dB, Ratio 1…10:1, Attenuation −96…0 dB, Attack 0.05…500 ms, Release 1…1,000 ms, Hold 0…500 ms, Knee 0…24 dB, Low Cut 20…2,000 Hz, and High Cut 1,000…20,000 Hz. These are local choices, not Fractal values. The existing Sidechain Left/Right choices select channels from the current mono/stereo block.

An additional **project-authored External Right** source is available in browser and Windows routes. It requires one synchronized stereo input: Left is the mono program, Right is the mono detector, and the processed program is duplicated to stereo. Block Input remains the default, and the existing in-block Left/Right selection remains available when using Block Input. External Right uses the same detector type, detector filtering, envelope, and gain logic, while retaining separate filter state for the independent source. It does not implement a Fractal source selector or Line 6's separate hardware bus routing. No manufacturer model, parameter, DSP, algorithm, or sound parity is claimed.

The **2026-12-09 Block Input baseline** used 144 B native / 124 B active WASM state and had zero fixed latency or `process()` allocations. Its two original benchmark runs (0.1230% and 0.1196% p95) remain historical. The 2026-12-12 External Right route adds 16 B of detector-filter state: 160 B native / 140 B active WASM. It adds no fixed latency, processing allocations, or audio buffers. `make test-gate-expander`, `make web-test-gate-expander`, `make test-windows-host`, and `make windows-cross-build` pass; browser Play/capture uses the existing local Guitar-TECHS DI and the full 173-CTest suite passes. The new route's CPU and memory measurements are recorded in `LATENCY_AND_QUALITY.md`; they are software callback-budget shares, not whole-app CPU or Fractal DSP use. Human listening, device timing, exact Mark II Turbo applicability, and installed firmware remain open. No Fractal algorithm, settings, DSP, or sound parity is claimed.

Sources checked 2026-12-09:

- [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) — November 2026, printed p. 52.
- [FM9 Downloads and firmware compatibility](https://www.fractalaudio.com/fm9-downloads/) — family/model wording and v12.0 applicability.
- [FM9 Mark II Turbo product page](https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit) — exact model name.

## FM9 Mark II Turbo — adaptive mains-noise reduction source audit (DYN-04, 2026-12-09)

The November 2026 [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf), printed p. 6, says the Input Gate's **Intelligent** and **Noise Reducer** types use smart filtering to improve performance and reduce AC hum and buzz. It directs users to set the global AC Line Frequency to 50 Hz or 60 Hz. Shared Input Gate controls include Threshold, Ratio, Attack, Release, and Output Level. The checked page does not describe either filtering algorithm, numeric Noise Reducer-specific ranges/defaults, gate-open behavior, fixed latency, DSP cost, or instance limits.

The evidence is family-level. Fractal's [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/) says the Blocks Guide covers Axe-Fx III/FM3 and lists firmware v12.0 for FM9 Original/Turbo, without naming Mark II Turbo separately. Exact applicability to Mark II Turbo and installed firmware remain unknown.

TabletFX adds **Adaptive Mains Hum Reducer · project-authored** in Dynamics at picker ID 159 / display row 160, disabled by default. Its project algorithm adapts eight sine/cosine components at harmonics of selected 50/60 Hz mains. It learns only while the smoothed linked peak stays below the project threshold for the selected quiet hold; its coefficients then stop adapting while louder material is present. Defaults: 50 Hz, 75% reduction strength, −36 dBFS learning threshold, 250 ms quiet hold. Project ranges are 0–100%, −72…−12 dBFS, and 50…2,000 ms. This is a lightweight coherent-hum canceller, not Fractal filtering or a gate; guitar partials near mains harmonics can be attenuated, especially during the learning period.

The processor uses fixed-size state, adds no audio buffer or fixed dry latency, and does not allocate in `process()`. Native tests cover 50/60 Hz hum, stereo, reset, finite output, parameter bounds, and guitar-like tail retention; browser/WASM Play uses the existing prerecorded guitar DI with an injected quiet hum; the Windows WASAPI host exposes the same parameters. Measured native/WASM state and callback-budget percentages are recorded in `LATENCY_AND_QUALITY.md`. Human listening, physical Windows playback, target-device timing, exact Mark II applicability, and installed firmware remain open. No Fractal algorithm, settings, DSP, or sound parity is claimed.

Sources checked 2026-12-09:

- [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) — November 2026, printed p. 6.
- [FM9 Downloads and firmware compatibility](https://www.fractalaudio.com/fm9-downloads/) — guide scope and v12.0 applicability.
- [FM9 Mark II Turbo product page](https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit) — exact model name; does not establish Mark II firmware applicability.

## FM9 Mark II Turbo — Crystal Echoes source audit (2026-12-02)

The November 2026 Fractal Audio Blocks Guide, printed p. 84, describes **Crystal Echoes** as two parallel crystal-shifter voices with separate delay and feedback paths. The input is divided into granules that can be crossfaded, shifted, detuned, and played forward or in reverse; delay feedback wraps around each crystal-shifter path. Documented controls include per-voice Shift, Detune, Delay, Splice Time and Splice Tempo; Feedback Type (**Dual**, **Both**, or **Ping-Pong**); Direction; Diffusion and Diffusion Time; and Crossfade Time. The guide describes control roles but publishes no Crystal-specific numeric ranges/defaults, DSP budget, latency, tracking/polyphony limit, or routing/instance limit. Do not copy numeric limits from adjacent Fractal pitch types. Granule generation and stereo channels do not establish polyphonic input-note tracking.

The guide's applicability to the exact FM9 Mark II Turbo remains unconfirmed. The FM9 Downloads page describes the Blocks Guide as covering Axe-Fx III/FM3 and lists firmware v12.0 for FM9 Original/Turbo, without naming Mark II Turbo. The exact product page names FM9 Mark II Turbo; installed firmware is unknown.

TabletFX's **Crystal Echoes · project-authored** effect is categorized at Pitch picker ID 138 / display 139 and disabled by default. Its two project voices default to +12/+7 semitones, 0 cents detune, 350/525 ms delay, 80 ms splice time, 0.28/0.24 feedback, 0.55 level, and −0.65/+0.65 pan. Local global defaults are 20 ms crossfade, zero diffusion, 8 ms diffusion time, 30% mix, unity output, forward direction, and 120 BPM; all project ranges/defaults are separate from vendor settings. It is role coverage, not Fractal algorithm, settings, DSP, latency, tracking, or sound parity.

Focused native tests and local prerecorded Guitar-TECHS DI browser/WASM Play passed. The browser run processed 144,000 frames at 48 kHz stereo, including a 2 s post-input tail; Pitch category and active effect memory of 2,139,744 B were reported. Native state is 2,139,832 B. On an AMD Ryzen 9 5950X Release build, 48 kHz stereo/128-frame callbacks (2.6667 ms budget), the default profile measured p50/p95/p99/p99.9/max callback-budget shares of 0.3019/0.3761/0.4879/0.7950/20.9293%; the maximum profile measured 0.4320/0.5393/0.6563/0.8423/3.2817%. Both maxima were below one callback budget; these are desktop timings, not target-device predictions. Tests establish no process allocation and no added fixed dry-path latency. Wet grains look back through bounded source history (up to 120 ms at 48 kHz); this is not dry-path latency and is separate from the user-set delay. Windows MinGW cross-build passed. Human listening, device comparison, target-device timing, exact Mark II Turbo applicability, and installed firmware remain open.

Sources:

- [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) — November 2026, Crystal Echoes, printed p. 84; checked 2026-12-02.
- [FM9 Downloads and firmware compatibility](https://www.fractalaudio.com/fm9-downloads/) — live page checked 2026-12-02; guide scope and v12.0 listing.
- [FM9 Mark II Turbo product page](https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit) — exact currently listed model name.

## FM9 Mark II Turbo — Plex Detune source audit (2026-12-03)

The November 2026 [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf), printed pp. 87–90, treats Plex Delay, Plex Detune, and Plex Shift as separate types. Plex Delay has no pitch effects. Plex Detune adds eight pitch-shifter voices with per-voice **Pitch Detune 1–8** (±50 cents), a **Master Detune** scale, and **Granule Length**; shorter granules sound grainier and longer granules smoother. Plex Shift separately adds per-voice pitch shift (±24 semitones), its own detune, Master Pitch/Detune, and Forward/Reverse direction. The guide publishes no numeric Granule Length bounds/default, DSP budget, latency, or input-note tracking/polyphony limit. Eight generated voices do not establish eight-note guitar tracking.

The guide is a family-level Blocks Guide for Axe-Fx III/FM9/FM3 and does not name the FM9 Mark II Turbo revision separately. The [FM9 downloads page](https://www.fractalaudio.com/fm9-downloads/), checked 2026-12-03, lists firmware v12.0 for FM9 Original and FM9 Turbo but not Mark II Turbo separately; installed hardware firmware is unknown. Treat exact Mark II Turbo applicability as unverified.

TabletFX now offers **Plex Detune · project-authored** as a mode within its existing Delay picker ID 76; no picker row or active inventory count is added. The mode fixes all semitone shifts at zero, provides eight per-line detune controls (project bounds ±50 cents, default values −2/+2/−4/+4/−6/+6/−8/+8 cents), Master Detune (project 0–200%, default 100%), and project Granule Length (1–20 ms, default 5.333 ms; the 256 KiB pitch-history cap may narrow the maximum at higher sample rates). These project values and granular DSP are not Fractal settings or algorithm parity. The mode uses the existing bounded granular history, adds no fixed dry-path latency, and allocates no memory or buffers in the audio processing callback.

`make test` passes native Detune-only behavior, granule-length differentiation, bounds, and zero-process-allocation coverage. `make web-test-fractal-plex-detune` passes HeadlessChrome 151 playback through the browser/WASM Play path using local prerecorded guitar DI: 25-cent detune changes output, Granule Length changes output, and Shift remains separately selectable. `make windows-cross-build` passes the Windows MinGW core/offline-renderer build. On an AMD Ryzen 9 5950X Release build at 48 kHz stereo/128-frame callbacks (2.6667 ms deadline), the isolated Detune processor uses 1,312,400 B and measured p95 callback-budget use of 0.3968/0.9934/1.8139% at one/four/eight voices, with zero deadline misses in 20,000 callbacks per profile. These are desktop processor-call measurements, not whole-chain, Windows runtime, or tablet performance. Human listening, target-device timing, installed firmware, exact Mark II Turbo applicability, and direct hardware comparison remain open. No Fractal DSP, latency, tracking, preset, or sound parity is claimed.

Sources:

- [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) — cover dated November 2026; Plex Delay/Detune/Shift, printed pp. 87–90; checked 2026-12-03.
- [FM9 Downloads and firmware compatibility](https://www.fractalaudio.com/fm9-downloads/) — firmware v12.0 compatibility listing checked 2026-12-03.
- [FM9 Mark II Turbo product page](https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit) — exact currently listed model name.

## FM9-family Plex Delay time-LFO role coverage (2026-12-11)

The November 2026 Fractal Audio Blocks Guide, printed p. 90, lists LFO Rate, Depth, and Tempo sync for Plex Delay and describes the modulation as adding a chorus-like effect. It does not publish the waveform, numeric ranges/defaults, precise routing, or DSP cost. The official FM9 downloads page lists firmware v12.0 (2026-07-07) for FM9 Original and Turbo but does not name Mark II Turbo separately. Applicability to that exact revision and installed firmware remain unknown.

TabletFX adds a project-authored sine delay-time LFO to the existing Plex Matrix Delay at Delay picker ID 76. It is Off with 0 ms depth by default. Project rate is 0.05–10 Hz (0.50 Hz default), depth 0–8 ms (0 default), and 14 tempo divisions are available when sync is enabled; these ranges, defaults, waveform, routing, same-phase behavior across active lines, and 5 ms depth ramp are local design choices. The LFO advances one phase per sample and performs one sine calculation per active frame; modulated lines use bounded fractional delay reads. At zero depth or when disabled, the existing integer read path remains. No new delay ring or fixed latency is added, and processing allocates no memory.

The focused native test covers Off/zero-depth identity, bounds, output change, tempo sync, deterministic reset, fixed memory, and zero processing allocations. Offline CLI tests confirm a changed render (RMS difference 0.025117 for the tempo-synced 4 ms profile). HeadlessChrome 151 Play on local prerecorded stereo Guitar-TECHS DI reports a 0.00041004 free-rate and 0.00039355 quarter-note/120-BPM output-difference RMS; active WASM Plex processor state is 1,312,392 B. The Windows live-host parser/callback test and MinGW cross-build cover the new controls. Desktop CPU percentiles and the exact callback-budget scope are in `LATENCY_AND_QUALITY.md`. These checks establish project routing, not Fractal settings, algorithm, DSP, or sound parity.

Sources:

- [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) — November 2026 edition; Plex Delay, printed p. 90; checked 2026-12-11.
- [FM9 downloads and firmware](https://www.fractalaudio.com/fm9-downloads/) — v12.0 Original/Turbo listing checked 2026-12-11; Mark II Turbo not separately named.
- [FM9 Mark II Turbo product page](https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit) — exact product revision.

## FM9-family Plex Delay bypass-mode role coverage (2026-12-11)

The November 2026 [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf), printed p. 90, lists Plex Delay Mix-page controls including Bypass, Bypass Mode, and spillover. It does not publish Plex-specific Bypass Mode choices or a default. The [FM9 downloads page](https://www.fractalaudio.com/fm9-downloads/) lists firmware v12.0 for FM9 Original/Turbo, not Mark II Turbo separately; exact applicability to the comparison candidate and its installed firmware remain unknown.

TabletFX exposes project-authored THRU and MUTE FX IN choices on the existing Delay picker ID 76; MUTE FX IN remains the default. THRU returns the incoming block unchanged. MUTE FX IN feeds zero into the existing delay state and combines its tail with dry input under the existing project Mix/Level/Balance law. This does not establish Fractal's Plex choices, setting, processing, tail behavior, or sound parity. No picker row, active inventory item, delay ring, or persistent processor state was added. The mode adds no fixed dry latency or processing allocation; the existing fixed tail scratch array is 1,024 B (not a measurement of total compiler stack use).

`make -s test-plex-delay-bypass-metrics`, `make -s test-windows-host`, `make -s web-test-fractal-plex-detune`, and `make -s windows-cross-build` pass. HeadlessChrome 151 Play on local prerecorded Guitar-TECHS DI verifies the default MUTE FX IN route and explicit THRU route; the latter is sample-identical at Mix 0% and 50%, while MUTE FX IN preserves dry Mix scaling and a decaying tail. Active browser/WASM Plex state is 1,312,392 B. Three Linux Release benchmark runs at 48 kHz stereo, 64- and 128-frame callbacks, and 10,000 timed calls/profile measured zero deadline misses. The detailed per-mode percentiles are recorded in `LATENCY_AND_QUALITY.md`; they are processor-call wall time as a share of a desktop callback budget, not Fractal DSP or target-device load.

The Windows live host accepts `--plex-delay-bypass-mode thru|mute-fx-in` only with `--effect plex-delay`; omission keeps MUTE FX IN. Parser/processor tests and the MinGW Windows cross-build pass, but physical Windows playback remains untested. Human listening, exact Mark II Turbo/firmware applicability, and sustained target-device timing remain open.

Sources checked 2026-12-11:

- [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) — November 2026 cover; Plex Delay Mix page printed p. 90; lists Bypass, Bypass Mode, and spillover, without Plex-specific choices/defaults.
- [FM9 downloads and firmware](https://www.fractalaudio.com/fm9-downloads/) — v12.0 listing for Original/Turbo; does not separately establish Mark II Turbo applicability.
- [FM9 Mark II Turbo product page](https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit) — exact comparison candidate.

## FM9-family Formant Control expression source (2026-12-12)

The November 2026 Fractal Audio Blocks Guide, printed p. 51, says Formant
Control can be assigned to an LFO, expression pedal, or another modifier source.
It places Start at the counterclockwise endpoint, Mid at 12 o'clock, and End at
the fully clockwise endpoint. The Guide publishes no Formant-specific control
range/default, scaling law, smoothing, latency, or DSP cost. Its family-level
scope includes FM9, but the official FM9 Downloads page lists v12.0 for FM9
Original/Turbo without separately naming Mark II Turbo; the comparison unit's
installed firmware is unknown.

TabletFX keeps Manual as the default and now adds a project-authored **Expression · software input** source to
the existing Formant Filter (Filters & wah, picker ID 43). A normalized slider
maps 0.0/heel to Control 0% and 1.0/toe to Control 100%; a software input change
uses the existing 10 ms smoothing. The browser/WASM path updates coefficients
on control changes, so it adds no expression-specific per-sample calculation,
audio buffer, or fixed latency. The offline CLI supports an explicit source and
static position; Windows WASAPI exposes the same static startup selection.
There is no physical expression-pedal or MIDI input route, and this project
mapping is not Fractal modifier assignment or DSP/settings/sound parity.

Native, offline-CLI, browser/WASM Play with local prerecorded Guitar-TECHS DI,
Windows host tests, and MinGW cross-build cover the path. Effect state and
callback-budget measurements are recorded in `LATENCY_AND_QUALITY.md`; they are
project processor measurements, not Fractal DSP or target-device performance.
Human listening, physical controller input, exact Mark II Turbo applicability,
installed firmware, and sustained target-device timing remain open.

Source checked 2026-12-12:

- [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) — November 2026, Formant Control, printed p. 51.
- [FM9 Downloads and firmware compatibility](https://www.fractalaudio.com/fm9-downloads/) — v12.0 listing for FM9 Original/Turbo; Mark II Turbo is not named separately.

### FM9-family Stereo Filter All-Pass Order (2026-12-14)

The November 2026 [Fractal Audio Systems Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=46), printed p. 45 / PDF p. 46, lists All-Pass in the Stereo Filter block and documents Order from 1 to 12 stages. The guide says All-Pass replaces Gain with Feedback and that LFO is available. It does not publish the All-Pass equation, stage topology, parameter default, DSP percentage, or latency. The PDF cover names FM9, but Fractal's [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/) describes the linked guide as covering Axe-Fx III/FM3 and lists v12.0 for FM9 Original/Turbo without a separate Mark II Turbo entry. Exact Mark II Turbo applicability and installed firmware remain unknown.

TabletFX maps the documented stage count to a separate project-authored **All-Pass Cascade** choice inside the existing Filters & wah Stereo Filter at picker ID 96; it adds no effect row. The cascade uses 1–12 repeated second-order digital biquad all-pass sections, with a one-stage default. The existing delay-based All-Pass remains available and unchanged. The guide names an All-Pass Feedback control but does not define its law or topology. TabletFX now exposes a separate project-authored coefficient from −0.95 to +0.95 (zero default), feeding the previous cascade output back into its input. This is a chosen one-sample recursive topology, not a Fractal mapping; the existing delay/comb `feedback` parameter remains unchanged. Frequency/Q mapping, recurrence, numeric controls, and sound are project-authored, not Fractal DSP/settings/sound parity.

The guide also says LFO is available for All-Pass but does not specify the modulation target, waveform, rate, sweep law, numeric range, default, or DSP cost. TabletFX now enables an optional LFO on this project cascade. It defaults Off and reuses the existing project LFO controls: free rate 0.05–20 Hz (0.5 Hz default), six project waveforms (Sine default), and the project's duty/step-quantization controls. The selected cutoff moves logarithmically from Frequency (1,000 Hz default) to Modulation Frequency (4,000 Hz default); coefficients refresh on the existing 16-frame schedule. The endpoint scale, LFO waveform mapping, bounds, defaults, and sweep law are project choices, not Fractal settings or parity.

The fixed Stereo Filter state is 39,264 B at 48 kHz stereo: 288 B above the previously recorded 38,968 B from the fixed 12-section arrays, then +8 B for two feedback-history floats. Selecting stages, LFO, or feedback magnitude adds no variable state; no extra delay ring or callback allocation is used, and the feedback loop adds no fixed signal-path latency. On a Ryzen 9 5950X Release build with 48 kHz stereo/128-frame callbacks, 20,000 measured calls per profile used 0.1864% p95 at one static stage, 0.4320% at twelve static stages, 0.2104% at one stage with LFO, and 0.4511% at twelve stages with LFO. At matched 250 Hz–5 kHz controls, feedback 0.65 used 0.1830% / 0.4271% p95 for one/twelve stages, compared with 0.1860% / 0.4313% at feedback zero; all measured profiles had 0/20,000 deadline misses. Tail percentiles vary with host scheduling; these are isolated project processor-call measurements, not Fractal DSP percentages or device guarantees. Native, HeadlessChrome local Guitar-TECHS DI Play/capture, portable Windows parser/callback tests, and the MinGW cross-build verify the feature paths. Human listening, exact Mark II Turbo applicability, installed firmware, physical output, and sustained target-device timing remain open.

Sources: [November 2026 Blocks Guide, printed p. 45 / PDF p. 46](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=46); [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/); [FM9 Mark II Turbo product page](https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit).

### FM9-family Diatonic Pitch Quantize role coverage (2026-12-14)

The November 2026 [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=78), printed p. 77 / PDF p. 78, names Diatonic Pitch Quantize and distinguishes Smooth, which follows bends and vibrato, from Stepped, which snaps the generated harmony to the nearest note. The guide does not specify the tracking algorithm, quality, latency, or DSP use. It describes the Diatonic shifter as monophonic; voice count does not establish input-note polyphony.

TabletFX maps those two roles at the existing Pitch ID 115. Smooth is the default and preserves existing output. Stepped counter-shifts the detected fractional semitone offset for generated non-unison harmony voices; direct input and unison voices are unchanged. The mode reuses the existing monophonic tracker and shifter and adds no detector, buffer, or fixed latency. This mapping is project-authored and does not claim Fractal settings, DSP, tracking, or sound parity. Exact FM9 Mark II Turbo guide/firmware applicability and installed firmware remain unknown: the [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/), checked 2026-12-14, describes the linked guide as Axe-Fx III/FM3 material and lists v12.0 for FM9 Original/Turbo without naming Mark II Turbo separately.

Sources: [November 2026 Blocks Guide, printed p. 77 / PDF p. 78](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=78); [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).

### FM9-family Filter LFO Quantize bridge (2026-12-14)

The November 2026 [Fractal Audio Systems Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=46), printed p. 45 / PDF p. 46, says LFO Quantize creates stepped effects similar to sample-and-hold and that the LFO is available for standard Filter types, All-Pass, and Ladder Filter. It does not specify a quantizer range, default, phase-bin mapping, DSP percentage, or latency. The PDF identifies FM9 in its cover and product table; the current [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/) lists v12.0 for FM9 Original/Turbo but not Mark II Turbo separately, and describes the linked guide as Axe-Fx III/FM3 material. Exact applicability to the Mark II Turbo and installed firmware remain unknown.

TabletFX keeps its existing Stereo Filter at Filters & wah picker ID 96 and its existing project-authored LFO Quantize control: Off by default, with 2–32 steps. The core maps a normalized LFO phase to one of steps−1 intervals; these values and this mapping are project choices, not Fractal settings. The WebAssembly setter had clamped the UI payload at 16 even though the UI and native core accept 32. Its maximum is now 32, so 17–32 are delivered without changing picker membership or the default. This adds no processor state, fixed latency, or callback allocation; no Fractal DSP or sound parity is claimed.

Native tests cover sine-LFO values 2, 8, 17, and 32. HeadlessChrome 151 Play/capture using the existing local Guitar-TECHS stereo DI proves 17 and 32 reach the 38-value Worklet configuration and produce distinct output from 16 steps. The portable Windows option accepts 0 and 2–32, rejects 1 and 33, defaults to Off, and matches the shared core exactly with zero callback allocations. A one-run Ryzen 9 5950X Release benchmark records 0.2910% p95 callback-budget use with smooth modulation and 0.3075–0.3236% for 2–32 steps; every profile had 0/20,000 deadline misses. Percentile variation does not establish a stable incremental CPU cost. See LATENCY_AND_QUALITY.md for details.

Sources: [November 2026 Blocks Guide, printed p. 45 / PDF p. 46](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=46); [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/), checked 2026-12-14.

### FM9-family Random Filter LFO — Stereo Filter ID 96 (2026-12-15)

The November 2026 [Fractal Audio Systems Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=46), printed p. 45 / PDF p. 46, says the Filter LFO's Type selects its waveform and that LFO Quantize creates stepped motion similar to sample-and-hold. Its shared [LFO waveform reference](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=112), printed p. 111 / PDF p. 112, lists Random and says phase has no effect on that waveform. The guide does not specify Random's distribution or cadence for a Filter, quantizer range/default/mapping, DSP use, or latency. The live [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/) describes the linked guide as Axe-Fx III/FM3 material and lists v12.0 for FM9 Original/Turbo without separately naming Mark II Turbo. Exact Mark II Turbo applicability and installed firmware remain unknown.

TabletFX uses project-authored deterministic per-cycle Random cutoff modulation in the existing Filters & wah Stereo Filter at picker ID 96. The effect remains disabled by default; Sine remains the LFO-shape default. Project Quantize remains Off by default and accepts 2–32 steps using the existing phase-to-step mapping. The Random cycle sequence is deterministic across identical resets. This adds no picker item, processor buffer, fixed latency, or processing allocation; measured state remains 39,264 B at 48 kHz stereo. The guide's qualitative role is evidence, not a claim that this distribution, cadence, quantization, settings, DSP, or sound matches Fractal.

Sources: [November 2026 Blocks Guide, Filter LFO pp. 45–46](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=46); [shared waveform reference, printed p. 111](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=112); [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/), checked 2026-12-15.

### FM9-family Filter LFO waveform coverage — project-authored implementation (2026-12-15)

The November 2026 [Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=46), printed p. 45 / PDF p. 46, says the Filter LFO Type selects its shape and documents Rate, Duty, Tempo, Quantize, Frequency, and Mod Freq roles. It says this Filter LFO is available for standard Filter types, All-Pass, and Ladder Filter; Auto-Wah has its own LFO controls. The shared waveform chart (printed p. 111 / PDF p. 112) names Sine, Triangle, Square, Saw Up, Saw Down, Random, Log, Exponential (Exp), Trapezoid, and Astable. It states that Astable does not use Duty and instead has its own Astable Beta control. Low Astable settings are described as similar to Triangle and high settings as resembling a half-lazy Square. The guide does not publish numeric Beta bounds/default or waveform equations for this Filter use.

TabletFX now exposes project-authored Log, Exponential, Trapezoid, and Astable choices on the existing Filters & wah Stereo Filter at ID 96, without adding a picker row. Log is a rising logarithmic contour; Exponential is a falling exponential contour; Trapezoid uses fixed 20% rise/fall ramps with Duty distributing the remaining low/high holds; Astable Beta 0 is triangle-like and Beta 1 uses quarter-cycle holds around a smooth rise. Beta is a local 0–1 control with 0 default; the LFO and Sine shape defaults remain unchanged. These selected curves, numeric bounds, and defaults are project choices, not reverse-engineered Fractal behavior. Native implementation is commit `f3271f42`; browser/WASM delivery is commit `5a51411d`. The focused Windows test passes its four callback comparisons exactly with stable 39,272 B state and zero callback allocations. `make -s windows-cross-build` passes all 125/125 MinGW targets, including the live host and focused test; this verifies compilation, not playback on a physical Windows endpoint. No Fractal DSP or sound parity is claimed.

The current [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/), checked 2026-12-15, describes its recommended Blocks Guide as covering Axe-Fx III and FM3 and lists firmware v12.0 dated 2026-07-07 as compatible with FM9 Original and Turbo; the page does not name Mark II Turbo. The guide's own November 2026 cover does name FM9. Exact Mark II Turbo applicability and installed firmware remain unknown. See `LATENCY_AND_QUALITY.md` for the preliminary processor benchmark; its callback-time maxima are noisy and do not establish incremental CPU cost.

### FM9-family Multi-Delay Drive stage — project-authored Echo Drive (2026-12-15)

The November 2026 [Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=63), PDF p. 63 / printed p. 62, labels a Drive stage in the Quad-Tap signal-flow diagram after Input Gain/Envelope/summing and before EQ, Diffusion, and the Delay Line. That page describes the stage as drive processing but provides no numeric range/default, transfer curve, DSP cost, or latency, and does not establish the same stage on every Multitap type. The guide cover names FM9; the current [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/) lists v12.0 for Original/Turbo without separately naming Mark II Turbo. Exact Mark II Turbo applicability and installed firmware remain unknown.

TabletFX adds project-authored Echo Drive to the existing Delay-category Multi-Delay at ID 72; it creates no picker row or active-model membership. It is Off by default with a stored 6 dB amount and a project-only 0–24 dB range. A bounded rational soft clip processes only the wet return after feedback history is written, so the dry signal and stored repeats remain unchanged. Enable/amount changes ramp over 256 frames. This location and curve differ from the guide's Quad-Tap diagram and do not claim Fractal settings, topology, DSP, latency, or sound parity. At 48 kHz stereo, the full Multi-Delay state is 1,553,232 B, +32 B from the prior layout; no delay memory, fixed latency, or processing allocation is added. Native, offline CLI, browser/WASM, Windows callback, and MinGW checks are recorded in `IMPLEMENTATION_CHECKLIST.md`; preliminary callback measurements are in `LATENCY_AND_QUALITY.md`.

Sources checked 2026-12-15: [November 2026 Blocks Guide, Multitap Delay](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=63); [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).

### FM9-family Multi-Delay Mix — project-authored Kill Dry (2026-12-15)

The November 2026 [Blocks Guide common Mix/Level guidance](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=5), printed p. 4 / PDF p. 5, defines Kill Dry as removing the direct signal while leaving the effect output active for parallel wet/dry routing. The [Multi-Delay Mix page](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=69), printed p. 68 / PDF p. 69, lists Kill Dry On/Off. The guide does not publish its default or a numeric control law. Its cover names FM9, but the current [FM9 Downloads page](https://www.fractalaudio.com/fm9-downloads/) lists firmware v12.0 for Original/Turbo without separately naming Mark II Turbo; exact applicability and installed firmware remain unknown.

TabletFX adds a project-authored Kill Dry checkbox to the existing Delay-category Multi-Delay at ID 72; it creates no effect row or active-model membership. It defaults Off. On removes only the direct input contribution while preserving the project's configured wet Mix scaling; toggles use a 256-frame linear ramp (5.333 ms at 48 kHz) with no fixed latency, delay storage, or processing allocation. The existing Multi-Delay object grows by 24 B to 1,553,256 B at 48 kHz stereo; enabling Kill Dry adds no further memory. Because TabletFX currently uses a fixed serial chain, wet-only settings can be silent between echoes or at Mix 0. These are project choices and do not claim Fractal mix law, routing, DSP, settings, or sound parity. The sample stream remains float32 from the single host-input conversion through all effects to the single final output conversion; Kill Dry adds no sample-format boundary. Automated tests, callback-budget measurements, and remaining hardware checks are recorded in `IMPLEMENTATION_CHECKLIST.md` and `LATENCY_AND_QUALITY.md`.

Sources checked 2026-12-15: [November 2026 Blocks Guide, common Mix/Level](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=5); [November 2026 Blocks Guide, Multi-Delay Mix](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=69); [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).
