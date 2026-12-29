# TabletFX

An offline guitar multi-effects DSP project targeting Android, Linux, and Windows, with a browser/WASM guitar-audio test page. The shared C++20 core runs in the offline renderer and browser AudioWorklet. Windows has a WASAPI live-audio backend and console preset host with offline typed parameter edits, stage removal/reordering, and configured asset-free stage insertion from another preset through safe Save As. Inserted stages receive a new stable ID, use a zero-based position, start bypassed, and preserve target scene/controller references; donor scenes/controllers and external assets are not copied. Linux has a JACK/PipeWire-compatible CLI host for saved preset graphs with preset loading, initial scene selection/listing, typed offline base/scene parameter edits, stage removal/reordering, and configured asset-free stage insertion through safe Save As. The host also accepts stdin base/scene/bypass commands; prerecorded-guitar checks pass, while live server/device routing remains untested. Android now has an Oboe full-duplex callback adapter and an opt-in paired session-recording decorator that writes aligned WAVs, a v2 take manifest, and a v1 project without per-effect conversion; recorder storage is allocated only when recording starts. Native stub tests drive the actual prepared preset graph through its callback, cover a no-gap scene switch and Float32/PCM16 boundaries, and report zero callback allocations. Float32 needs 0 B boundary workspace; PCM16 needs 2,048 B. These are host-stub checks, not Android-device measurements. App permissions, lifecycle, device selection, SDK/NDK build, APK integration, real-device routing, and measured device performance remain open.

In **Rig & effects → Current rig**, numbers follow the current audio path. Hover over a name for its catalog ID. Focus a block name and use **← / →** to follow signal order. **Home / End** jump to the first or last block. **Enter** opens controls and **Esc** returns to the block. **Tab** reaches its bypass button.

While browsing the categorized effect catalog, a compact sticky **Current rig** summary keeps the enabled-block count and numbered signal order visible beside category/search results. Enabling or bypassing a catalog row updates the summary without clearing the filters. Catalog toggles use each effect's built-in position; they do not add or reorder blocks.

The browser's local preset editor persists base and scene edits for each supported NAM stage by stable stage ID, including enable state, stage-v2 Full/Lite quality, input compensation, schema-supported Tone Tilt, normalization, and Amp EQ. Exact model SHA-256 bindings remain attached through save and reopen; model bytes stay in the separate local library. Browser stage order can move supported built-in stages within each existing Worklet pass; stages cannot cross the pipeline/extra pass boundary, and NAM stages remain last. Reordered presets must be applied while playback is stopped. The Worklet uses off-callback `Uint16Array` schedules (360 B payload at the current 168-effect layout, plus JS object metadata); no DSP stage, audio buffer, or fixed latency is added. Callback CPU delta from schedule reads is unmeasured.

The Windows WASAPI backend decodes each captured PCM block into the shared Float32 callback graph and encodes the returned graph block once into the endpoint render format; effect stages do not convert between PCM and Float32. `make -s test-wasapi-pcm-boundary` covers PCM8/16/24/32 and Float32 encoding/decoding, a single callback through the shared Float32 block, malformed block rejection, and zero allocations. This portable test exercises the codec helpers used by WASAPI, but it does not instantiate COM endpoints or measure physical Windows device timing.

Drive & fuzz also includes **Lightspeed · project-authored**, a light overdrive using bounded soft clipping, tone tilt, and output gain. It follows the control roles in the Greer Lightspeed manual and the Tone Master Pro v1.8.85 firmware rebrand; controls, numeric values, and DSP are project choices, with no Greer/Fender algorithm or sound-parity claim. Its disabled-by-default native, browser/WASM, and Windows-host paths are covered by automated tests; desktop callback-budget and state measurements are in `LATENCY_AND_QUALITY.md`.

Drive & fuzz also includes **Grunt Boost · project-authored**, a single-control boost inspired by Fender's Tone Master Pro update description. Fender documents up to +20 dB and low-end tightening, but not the control law, filter curve, DSP, or latency. TabletFX uses 0 dB as the neutral default, is disabled in the chain by default, and applies a project-selected high-pass that reaches 120 Hz at +20 dB; this is not Fender DSP or sound parity. The shared C++ path has zero fixed latency and no processing allocations. In five alternating benchmark runs, C++ was 20 ns slower at 0 dB p95 and 290 ns faster at 20 dB p95 than the Goose reference; neither measured profile missed a callback deadline. C++ remains the production path, and the Goose reference stays in an opt-in benchmark. Full desktop measurements are in `LATENCY_AND_QUALITY.md`.

Drive & fuzz also includes **Treble Booster · project-authored** at ID 161, disabled by default. It uses a one-pole high-pass plus linear boost, with a 500 Hz / +6 dB default, 104 B native state, 96 B active WASM state, and zero fixed latency or processing allocations. The XR1 V1.1.0 list and HeadRush Prime product page name the effect and cite Rangemaster inspiration but publish no comparable controls or DSP; TabletFX makes no circuit or sound-parity claim. In a matched five-run desktop benchmark, C++ p95 is 0.032625% of a 2.667 ms callback budget at defaults and maximum project gain. Full C++/Goose measurements and limits are in `LATENCY_AND_QUALITY.md`.

Drive & fuzz also includes disabled-by-default **Reel Distorted · project-authored** (ID 164) and **Brit Viceroy · project-authored drive** (ID 165). Reel Distorted provides saturation/tape-colour control roles; Brit Viceroy provides Gain, diode choice, three-band EQ, tone-affecting Volume, and tone-neutral Level roles. Their algorithms, ranges, defaults, and DSP are project-authored and make no manufacturer circuit or sound-parity claim. Detailed measurements and switching checks are in `LATENCY_AND_QUALITY.md`.

The categorized Reverb picker includes a project-authored pitched-reflection reverb inspired by the Fender Tone Master Pro Spectral Reverb. Its controls and DSP are project choices; no Fender algorithm, settings, latency, or sound parity is claimed.

The categorized Delay picker includes a project-authored Filtered Delay with free millisecond timing or tempo sync at 20–300 BPM, including 1/32 and 1/64 divisions. The timing mode does not change the existing repeat Low/High Cut processing or direct dry path; these controls are project-authored and do not claim Axom Max model/DSP parity.

The Reverb picker includes project-authored Cloud Reverb, Shimmer Reverb, Celestial-style dual-pitch feedback reverb, and user-IR Convolution Reverb. Cloud exposes Mix, Tone, Decay, Diffuse, High/Low Damp, Rate, Depth, and bypass Spillover controls; its ranges, defaults, and DSP are project-authored, with no Fender algorithm parity claim. The Celestial-style stage follows the control names in Fender Tone Master Pro Model Guide v1.1.100, but its numeric bounds/defaults, plate network, two pitch returns, and bypass spillover behavior are independently authored; it does not emulate Fender DSP. Fender's guide publishes no Celestial bounds or DSP details. The convolver accepts local WAV and uncompressed AIFF/AIF IRs with one to eight source channels and uses the first two for stereo output, up to 480,000 target-rate frames (10 s at 48 kHz); AIFF supports signed PCM 8/16/24/32-bit. In browsers, it also accepts single-stream Ogg Opus using mapping family 0 or 1, with one to eight channels, an 8 MiB compressed-file bound checked before reading the full file, and duration/channel checks before decoding. Chained/multiplexed streams, other mapping families, and over-10-second files are rejected; Opus is lossy, so WAV/AIF is preferred for IR fidelity. Multichannel files use the first two stored channels without surround downmix; mapping-family-1 Opus follows its specified speaker order, so those channels may not be a conventional left/right pair. Native/offline import remains WAV/AIFF only and rejects Opus; no decoder dependency is bundled. Its nonuniform convolution uses a direct 128-frame head, 128-frame middle partitions through frame 4,096, and 4,096-frame tail partitions accumulated across 32 128-frame slices; this removes fixed algorithmic latency while keeping preparation outside `process()`. Project-authored wet high-pass, wet low-pass, Wet Level, Mix, and per-block Tails controls remain. Tails On keeps the convolution tail audible when the block is bypassed. Compressed AIFF-C, Prime IR assets, and cross-rig spillover are not implemented. The maximum-length stereo processor owns 15,888,856 B and measured 4.7405/13.1122/59.1417/80.4326/90.7184% p50/p95/p99/p99.9/max of a 2.667 ms callback on Ryzen 9 5950X; the measured maximum remained below one callback budget. These are desktop processor-call measurements, not a real-time guarantee. No IR assets are bundled and no commercial algorithm is emulated.

Windows live-host Convolution Reverb accepts local WAV or uncompressed AIFF/AIF IRs up to 2 seconds and endpoint rates up to 48 kHz. Its browser-only Ogg Opus route is not available in the Windows host. The bound is intentionally shorter than the 10-second offline/browser limit after a maximum-length live-processor trial exceeded the callback budget; see `LATENCY_AND_QUALITY.md` for repeated measurements. The host is cross-compiled and its processor/parser are automated-tested, but physical Windows endpoint playback remains unverified.

The effect picker is grouped by type. Dynamics includes a project-authored three-band compressor with Low/Mid and Mid/High crossovers, 12/24 dB-per-octave slope, and separate Threshold, Ratio, Knee, Attack, Release, Level, Peak/RMS Detector, and Mute controls for each band. These are TabletFX controls; the implementation does not claim to clone a manufacturer's compressor. Drive & fuzz also includes a project-authored Bit Crusher with signed 2…24-bit quantization, per-channel sample hold (divisor 1…128), and wet mix. It intentionally aliases and has no selectable anti-alias filter; Fractal settings or DSP parity are not claimed.

Drive & fuzz also contains a project-authored Dual-Engine Distortion with separate Gain and Tone for engines A/B, Blend or Series routing, optional Bass Boost, and Level. The controls follow the concepts documented for Fender Tone Master Pro Pugilist Distortion, but its Model Guide v1.1.100 provides no numeric bounds/defaults or DSP details; TabletFX values and processing are independent, with no Fender parity claim.

Drive & fuzz also contains a project-authored Three-Stage Distortion informed by Line 6 Helix Stadium Mercator Dist control labels: Drive, Drive 2, Bass, Mid, Treble, Bright 1, Bright 2, and Level. Its three soft-clipping stages, tone shaping, bright boosts, ranges, and defaults are TabletFX choices; Line 6 publishes no numeric bounds or DSP topology for Mercator, and this is not a Line 6 model or sound match.

The separate Amp / preamp category contains a project-authored Porta Preamp inspired by the Line 6 Helix Stadium PortaBox 424 control labels: Gain 1, Gain 2, Bass, Treble, and Level. Line 6's v1.4 notes do not publish numerical ranges, defaults, or DSP details. TabletFX uses project ranges and defaults, two smoothed soft-clipping gain stages, and fixed bass/treble shelves; this is not an amp model, and it makes no Line 6 DSP or sound-parity claim.

Pitch includes a project-authored 16-step Pitch Sequence with per-step semitone shifts and Pitch, Glitch, or Freeze modes. Controls include 1–16 active steps, Run, free 20–2,000 ms or 30–300 BPM tempo timing, glide, glitch depth/interval, freeze-window length, Mix, and Level. Fender documents Pitch Sequencer as a Tone Master Pro effect in firmware v1.8.45 and describes pitch sequences, glides, glitches, and freeze-like behavior, but does not publish this model's controls, ranges, or DSP. TabletFX transposes incoming audio polyphonically without note detection or scale quantization; its Glitch mode adds deterministic random pitch offsets and Freeze repeats a short sampled loop, not a spectral freeze. Its values and processing are project-authored, with no Fender parity claim.

Pitch also includes a project-authored Twelve-String Doubler with an immediate dry path and a short, modulated unison-like partner voice. It is not note-aware string/course emulation and does not create the octave strings used on a conventional twelve-string guitar. Line 6 lists a Stadium 12 String effect but does not publish its controls, numeric ranges, or DSP cost in the checked live manual; the TabletFX ranges and sound are project-authored, with no Line 6 parity claim.
Modulation includes a project-authored Vibe processor using Rate, Depth, Trem, one/two Stages, stereo Spread, and Level, following the control names in Line 6 Helix Stadium's Essex Vibe release notes. The release notes do not publish numeric ranges, defaults, or DSP topology; TabletFX controls and all-pass/amplitude-modulation processing are project choices, with no Line 6 parity claim.

Vocal FX includes a project-authored split-band De-Esser with Detector Frequency, Q, Threshold, Maximum Reduction, Attack, and Release. HeadRush Prime's current official model list names a De-Esser, but does not expose its controls or ranges in the available source text; these TabletFX parameters and DSP do not claim HeadRush parity. A deterministic synthetic voiced-plus-fricative fixture checks the project default's high-band reduction and fundamental retention; an isolated callback benchmark records CPU, state, allocations, and fixed latency. The local-guitar browser smoke verifies the browser/WASM path, not recorded-voice intelligibility, listening quality, or device behavior.

The browser effect picker filters by category and name. Under Modulation it includes project-authored Auto-Pan (Rate, Depth, square/sine/triangle Type, optional tempo and Tap Division), Harmonic Tremolo (Rate, Depth, crossover, waveform, free/tempo sync, stereo band alternation, and smoothing), Rotary Speaker (with separate low/high mic-spacing controls, rate/tempo, slow/fast acceleration, rotor/drum depth and level, drive, stereo spread, balance, input selection, mix, output level, and a project-authored Tone control (0 dB default, −12…+12 dB, 2.5 kHz high shelf on the wet signal, 10 ms ramp), a classic project-authored Ring Modulator (frequency, multiplier, high cut, and mix), and a project-authored Rhythmic Slicer with a 16-step level pattern, tempo divisions or free rate, depth, transition shape, attack/release, and phase. Auto-Pan follows the control names listed for Fender Tone Master Pro Orbit Stereo Panner, but the guide gives no ranges/defaults and TabletFX's values and DSP are project-authored; no Fender parity is claimed. Under Filter it includes a project-authored Step Filter with low/band/high-pass and notch modes, a 16-step cutoff pattern, tempo/free rate, cutoff range, resonance, depth, transition shape, smoothing, mix, and phase; a four-band Formant Filter that retains a generic A/E/I/O/U sweep and adds Start/Middle/End vowel choices, manual Control, Resonance, Mix, Level, and Balance based on the roles documented in the November 2026 Fractal Blocks Guide; and an eight-mode Harmonic Resonator with root frequency, decay, brightness, and wet mix. Formant profiles/ranges are project-authored; no branded DSP or settings parity is claimed.

Under Delay, the categorized picker includes project-authored Auto-Swell, Reverse, Ducking, Modulated, Filtered, Resonant, and Swept Filter Delays. Auto-Swell Delay exposes Time, Feedback, Mix, free/tempo-synced time and Tap Division, Swell, Mod, Tone, Sense, Slow/Normal/Fast Taper, Dry, and Spillover. These are project-authored controls and ranges; Fender's Tone Master Pro Model Guide v1.1.100 names these controls but publishes no numeric ranges or full signal topology, so no Fender DSP/control parity is claimed. Reverse Delay exposes free or tempo-synced Time (20–300 BPM, 12 divisions), Feedback, Mix, Crossfade, repeat Low/High Cut, Forward Level, Run, Trigger Restart, and block-bypass Spillover. These are project controls and ranges; spillover covers block bypass, not preset/scene transitions. Ducking Delay exposes Time, Feedback, Mix, Threshold, Attenuation, and Release, with a stereo-linked input peak detector lowering only the repeats while playing above threshold. Modulated Delay adds Time, Feedback, Mix, LFO Rate and Depth, Sine/Triangle/Random/Triggered Ramp modes, stereo spread, and a trigger threshold. Filtered Delay exposes Time, Feedback, Mix, Low Cut, and High Cut; its project-authored one-pole filters shape repeats in the feedback path while the direct signal stays unchanged. Resonant Delay exposes Time 350 ms, Feedback 0.35, Center 800 Hz, Resonance Q 2, and Mix 0.25; its project-authored band-pass biquad filters delayed repeats before output and feedback. These are not HeadRush Prime RESO DELAY parameters or DSP parity. These controls and ranges do not emulate documented Sweep Delay, Step Filter Delay, Sweep Echo, or RESO DELAY algorithms. The picker also offers a project-authored Swept Filter Delay: Time 350 ms (1–2,000 ms), Feedback 0.25 (0–0.95), Mix 0.25 (0–1), Start/Stop 250/6,000 Hz, Resonance Q 1.2, Rate 0.5 Hz, Sine/Triangle/Square waveform, and 90° stereo phase; project bounds are detailed in the comparison and matrix. A fixed band-pass biquad sweeps the delayed wet output, with an immediate dry path; there is no filter-type selector or tempo sync, and this does not claim vendor parity.

Standard Delay ID 21 also has a project-authored Stereo Wet Width control: 0–200% (100% default), scaling only the wet stereo side signal with a 10 ms ramp; mono and dry signal are unchanged. Saved native Delay v1 presets retain neutral width, while v2 stores the explicit control. This is related generic coverage, not an XRecer parameter or parity claim.

The Delay picker also includes a project-authored Ten-Tap Delay with 1–10 repeats, interval/tempo, decay, shuffle, stereo spread/ratio, pan shape, tone cuts, and per-tap level controls. The documented per-tap bounds are −80 to +20 dB; other controls, bounds, defaults, and buffer capacity are project choices. A separate project-authored Rhythm Tap Delay adds free or quantized relative intervals, tap learning, final-repeat pattern feedback, and effect-input gain (−24 to +12 dB, 0 dB default; dry path unchanged). Its opt-in Global Mix is an effect-local ±50 percentage-point offset (Off/0 pp by default), applied as `clamp(base Mix + offset pp / 100, 0, 1)`; it is not a shared preset/global output control. Project Balance defaults to center and spans −100…+100%; the project law attenuates the opposite stereo output channel after the wet/dry mix and leaves mono unchanged. Bypass defaults to project-authored THRU (pass unchanged and clear the stored delay once); project-authored MUTE FX IN passes the dry Mix component while advancing zero-input delay processing so repeats decay. The November 2026 Fractal guide lists Rhythm Tap Bypass Mode and block spillover but does not enumerate its exact mode choices. The August 2022 FM9 manual recommends MUTE FX IN for serial time effects and MUTE IN for parallel effects; preset spillover uses a separate global setting and matching block slots/settings. TabletFX's chain is serial. Browser effect-mask scenes change stage enabled state between blocks; the shared EffectSwitchTransition applies a 256-frame output correction, not a wet/dry crossfade, but complete preset graph transitions, preset/scene tail spillover, and parallel MUTE IN are not implemented. Project Wet Level remains wet-only in bypass. These project choices do not claim Fractal settings or DSP parity.

The categorized Delay picker also includes a project-authored 1–64-tap Megatap Delay: last-tap time/count, Time Alpha and randomization, amplitude/pan shapes and randomization, stereo spread, predelay, feedback/feedback tap, tone cuts, input diffusion/LFO, envelope swell, input selection/gain, Mix, and wet Level. The Fractal Blocks Guide documents a four-second 64-tap FM9-family line and these control concepts, but most bounds/defaults and the DSP are not specified; TabletFX's 1 MiB ring, ranges and algorithms are project-authored. FM9 v12.0 is listed for Original/Turbo without separate Mk II Turbo wording, so exact applicability remains qualified. No Fractal DSP, parameter, or sound parity is claimed.
The Delay picker also includes a project-authored four-line Multi-Delay with six topologies: Quad Parallel-like cyclic feedback, Quad Series-like cumulative taps, a four-stage all-pass Diffusor-like chain, Quad-Tap-like independent lines, Quad Tap Band-like output filtering, and Quad Tape-like motor-speed echoes. The tape control uses project-selected 0.8–1.2× bounds and interpolated/slewed read heads; the November 2026 Fractal guide documents 1.000 as normal speed but publishes no Quad Tape numeric range. Each mono-derived stage line supports up to 2,000 ms. At 48 kHz the ring uses 1,536,016 B and the complete effect reports 1,553,200 B; at 384 kHz the four delay rings are capped at 12,288,016 B. The eight-line Plex Matrix Delay also exposes selected wet Filter/LFO controls, envelope-controlled send, a ducker, and Stereo Spread informed by the FM9-family Plex documentation. Both effects use project-authored DSP and bounds; this is not Fractal DSP, control, or sound parity. Input diffusion, other Multi-Delay/Plex processing pages, and spillover remain partial.


Loop & performance also includes a project-authored Shuffling Looper with sliced sequence playback, shuffle/pitch/reverse/repeat probabilities, smoothing, sequence drift, filters, and two pitch intervals. Its four-second recording limit and control bounds are project choices; its separate browser transport does not copy Helix Stadium's single-switch timing or claim sound/control parity.

Loop & performance also includes a disabled-by-default, sample-free Drum Machine inspired by the timing controls documented in the HeadRush Prime v5.0.0 guide. TabletFX uses four original patterns, a project BPM map (120/100/110/80 BPM), and a generated fill every 1–16 bars (default 4); it does not use Prime/BFD content or claim Prime settings, DSP, or sound parity. Details and measured CPU/memory are in [`FLAGSHIP_EFFECT_COMPARISON.md`](FLAGSHIP_EFFECT_COMPARISON.md), [`IMPLEMENTATION_CHECKLIST.md`](IMPLEMENTATION_CHECKLIST.md), and [`LATENCY_AND_QUALITY.md`](LATENCY_AND_QUALITY.md).

Rhythmic Slicer, Step Filter, and both looper controls, test evidence, CPU/memory measurements, and manufacturer comparisons are recorded in [`EFFECTS_MATRIX.md`](EFFECTS_MATRIX.md), [`IMPLEMENTATION_CHECKLIST.md`](IMPLEMENTATION_CHECKLIST.md), and [`FLAGSHIP_EFFECT_COMPARISON.md`](FLAGSHIP_EFFECT_COMPARISON.md). Browser Play runs the same C++ processors through WebAssembly/AudioWorklet.

Selected Dynamics processors now support project-authored external detector routing: Studio Compressor, Noise Gate, Fast Hard Gate, Gate/Expander, and Pedal Compressor can use a synchronized stereo input with Left as mono program audio and Right as detector, while retaining Block Input as the default. The browser exposes this route in its categorized picker controls; the Windows WASAPI host requires stereo capture. This channel convention does not provide independent hardware-bus selection or claim manufacturer routing or DSP parity. See [`FLAGSHIP_EFFECT_COMPARISON.md`](FLAGSHIP_EFFECT_COMPARISON.md) and [`LATENCY_AND_QUALITY.md`](LATENCY_AND_QUALITY.md).

Project status: the Linux offline core implements smoothed input/output gain, an expression volume pedal, high-pass, low-pass, a hysteresis-and-hold Noise Gate, a project-authored Auto Swell and Auto-Swell Delay, a four-control pedal compressor, a studio compressor, pedal wah, envelope/touch wah, a transparent clean boost, low-gain transparent-style and mid-focused soft-clipping overdrives, high-gain distortion with pre/post filtering, rounded fuzz, Soft Drive, Bit Crusher, tremolo, chorus, flanger with signed feedback polarity, a selectable 4/6/8-stage phaser, vibrato, project-authored Room, Hall, Plate, and Spring Reverbs, free-time and tempo-synced Digital Delay with Slapback, warm BBD-style coloration, and project-authored Tape Echo saturation/wow/flutter, stereo ping-pong routing, independent A/B delay lines, a four-tap pattern with per-tap time, level, and pan, a categorized project-authored Ten-Tap Delay with individual levels, and selectable 1×–4× multi-head routing. The processor set also includes optical/FET-style compressors, guitar/bass graphic EQs, and low-shelf/high-shelf/tilt EQ. Automated DSP/CLI tests, per-effect and full-chain CPU/memory benchmarks, and a prerecorded-guitar regression path are available. The browser test page loads a local audio file, exposes a categorized effect picker including Dynamics and Reverb, a ±12-semitone pitch control, expression position/taper/endpoints, per-block bypass, global bypass, input mute, panic mute, input/output peak and RMS meters with clip indicators, Room Reverb size/decay/predelay/damping/mix/level, Hall Reverb decay/predelay/damping/low-cut/diffuse/size/wet-EQ/low-frequency-tail-dispersion/late-mod-depth/mix/level, Plate Reverb decay/wet-predelay/damping/diffusion/early-late balance/mix/level controls, Spring Reverb decay/wet-predelay/damping/dwell/mix/level controls, Auto Swell and Auto-Swell Delay controls, gate/boost/overdrive/high-gain distortion/round-fuzz/expression-wah/touch-wah/tremolo/chorus/flanger/phaser/vibrato/tempo-sync, dual-delay, multi-tap, BBD, Tape Echo, multi-head, optical/FET compressor, guitar/bass graphic EQ, and shelf/tilt EQ controls, and output protection; shared C++ DSP runs through WebAssembly/AudioWorklet, and pressing Play outputs the processed chain for local audio. Run `make web-serve` and open `http://127.0.0.1:8000/web/` to select a local guitar recording, adjust the chain, and press Play; audio stays on this machine. Automated Play capture is compared with the native renderer. Manual audible-output/listening verification remains open. Chrome 151's worklet exposes only a 1 ms timer in this environment, so the browser's live per-effect CPU percentages are coarse. The Windows WASAPI backend has an automated portable processor path, Windows cross-build, and console host; it is not integrated into the browser application UI or tested on Windows hardware. Linux JACK/PipeWire has a CLI preset host with saved-preset loading, initial scene selection/listing, stdin base/scene/bypass controls, and automated local-guitar checks; running-server routing and physical audio behavior remain open. Android has a native Oboe callback adapter with route-mismatch and route-change recovery tests; Android app, SDK, and device integration remain open. The native application UI and hardware configurations remain unverified.
Linux JACK offline graph edits include typed base/scene parameter changes, repeatable stage removal, and repeatable `--move-stage STAGE-ID POSITION`. For example, `tabletfx_linux_jack_host --preset input.preset.json --move-stage stage.delay 0 --save-as reordered.preset.json` writes a new sibling preset with the delay at zero-based final position 0, preserves the input file and stable scene/controller references, and exits before JACK startup. Repeated moves apply in command order. Movement runs separately from stage removal and typed parameter edits. Linux JACK NAM library commands can also list and import user-provided models and assign an exact model hash to a saved preset stage through a separate Save As file. The tested graph uses Float32 through one preallocated host-channel mapping at entry and one at exit; effects do not convert through ADC/DAC individually. Its local-guitar switching test checks all 60 transition callback blocks for audible output. Measured whole-route CPU and memory, plus the single observed steady deadline miss, are recorded in IMPLEMENTATION_CHECKLIST.md.

The Windows console preset host accepts repeatable `--remove-stage STAGE-ID`, `--move-stage STAGE-ID POSITION`, and `--insert-stage SOURCE-PRESET STAGE-ID NEW-STAGE-ID POSITION` with exactly one target `--preset` and explicit `--save-as`. Move/insert positions are zero-based final positions applied in command order; stable scene/controller references remain attached to target stage IDs. Insertion copies only the selected asset-free donor stage's effect/version/base settings, gives it a new ID, and starts it bypassed. Donor scenes and controller assignments are not imported, while target assets, scenes, controller records, and source files remain unchanged. NAM, Cabinet IR, typed asset parameters, and other donor asset references are rejected until an asset-aware editor can preserve exact hashes. The host validates the edited base graph and every target scene before Save As, using a temporary controller-free copy for audio-graph validation; live WinMM dispatch preserves the saved assignments. These offline graph commands exit before WASAPI starts, adding 0% callback DSP, 0 B callback audio memory, no conversion, and no playback latency; temporary validation graph memory and CPU/RSS remain unmeasured. An unrelated existing Save As destination follows the shared atomic preset behavior: its previous bytes are retained in a uniquely named `.bak` sibling before replacement. Stage insertion, movement, removal, and typed parameter editing run separately.

From **Current rig**, choose **Browse effects** to filter by category and name beside the results. Press Enter in search to focus the first available match, Space to toggle it and Esc on the checkbox to return to search. **Back to rig** keeps the filters. Check **Only blocks supported by Save rig** to narrow the list to preset-capable blocks. **Clear filters** restores all categories and effects without changing the live rig. Some settings are still excluded, so review the save preview.

Select a block in **Current rig** to edit it in place. **Back to rig** returns its controls to **All effect controls** below the catalog. In **Source**, expand **Tuner and pre-pedal pitch** below the playback controls for tuning, transpose and octave controls. Its heading shows whether tuner mute or pitch processing is active. Escape closes the panel without changing the sound. **Turn off tuner mute** clears only the tuner mute. Panic mute stays independent.

During playback, **Block DSP** shows the selected effect’s average and peak share of the browser audio deadline and its reported state size. It uses the same rolling window as **Audio load** (up to 512 callbacks), which can include bypass time immediately after enabling a block. A coarse timer can miss short operations. “Below timer resolution” means the window had no measurable peak. Use the native benchmarks for precise comparisons.

Use **Preview change** during playback to see the candidate’s block cost alongside the whole audio callback before choosing **Keep change** or **Cancel preview**. The whole callback includes the candidate. Both readings start fresh after the audio engine acknowledges the preview, so they cannot establish the peak cost of the switch itself.

Play one string at a time. The tuner needle moves left for flat and right for sharp across ±50 cents. Aim for the green center band (less than 5 cents either way). The signed reading and direction also work without color.

Bit Crusher saves bit depth, sample-rate divisor and wet mix. Defaults are 16 bits, ÷1 and 100% wet. Try 8 bits, ÷4 and 65% wet for audible aliasing.

Harmonic Resonator saves root frequency, decay, brightness and wet mix. Start at 110 Hz, 1.2 seconds, 55% brightness and 50% wet. Native preset loading rejects a root whose eighth harmonic exceeds 45% of the sample rate. Lower the root or use a higher sample rate.

Auto Swell saves threshold, attack, release, hysteresis, taper, volume and detector. Use Block input for ordinary guitar. For External right, load synchronized stereo audio with guitar on the left and the trigger on the right. Both outputs carry the processed guitar.

Rotary Speaker saves all four pages. Speed starts at Slow with a 6 Hz free rate and a 0.12× slow multiplier. Turn on Tempo sync to use BPM and beats per rotation. Your free rate stays saved when its control is disabled.

Ring Modulator saves the carrier type, fallback frequency, multiplier, high cut, mix, pitch tracking and range. Start with Classic at 440 Hz. For single notes, choose Guitar or Bass and turn tracking on. Turn it off to edit the saved frequency. SSB Up and Down delay wet and dry by 31 samples.

Rhythmic Slicer saves all 16 levels, tempo sync, BPM, division, free rate, depth, transition shape, attack, release and start phase. At full depth, alternating 100% and 0% steps give a pronounced chop. Reduce depth to keep some guitar between pulses.

Step Filter saves timing, response, cutoff range, resonance, depth, shape, smoothing, mix, phase and all 16 cutoff positions. The browser now retains the native default Q of 0.707. Crossing the cutoffs moves the other edge. The upper edge uses 10 Hz steps.

Reverse Delay saves both manual and synced timing, feedback, mix, crossfade, repeat filters, forward level, Run and spillover. Trigger restart acts once. Spillover applies to block bypass. Keep some dry signal in the mix if you want to hear the guitar immediately while the first reverse snippet fills.

Ducking Delay saves manual and synced timing, feedback, mix, detector settings, repeat filters, modulation and spillover. Short delay times can limit modulation depth. The preset keeps your requested depth so it returns when there is room. Repeat low cut starts at 20 Hz above Off.

Modulated Delay saves time, feedback, mix, rate, depth, waveform, stereo spread and trigger threshold. Switch to Triggered ramp to see the saved threshold. Near either end of the time range the editor shows the available depth and keeps your requested value.

Filtered Delay remembers your manual time while tempo sync is active. Save rig also keeps the division, tempo, feedback, mix and both repeat filters. The filters shape the audio fed back into the delay. The dry guitar stays unfiltered.

Sweep Delay saves the echo time separately from the filter speed. To sweep downward, set Start higher than Stop. Tempo sync follows the selected division and retains the free rate for when you turn sync off.

Formant Filter saves the vowel sweep, three-vowel morph, manual position, LFO and software expression settings. Thru passes dry audio on bypass. Mute silences the bypassed block. Loading a preset without Formant Filter resets it to Thru.

Dimension Chorus saves Version C or D, mode, mix and level. Choose a paired button such as 3+4 directly. Each pair is a single selection.

Triple-Double Chorus saves Classic or Wide, the Manual switch, all six manual values and Output. A scene can activate Manual without losing the stored depths. Choose Stereo spread for different left and right signals or Mono sum for matching channels.

Four-band Resonator saves both manual band frequencies and chord tuning. Change Mode in a scene to switch between them. THRU passes dry audio when bypassed. MUTE silences it until you enable the block or load a rig without it.

Diatonic Harmonizer saves the key, scale, interval, tone, mix, voice delay and 4–8 ascending custom offsets. Built-in scales keep the stored custom notes. Free delay and tempo settings also survive switching. Synced repeats cap at 600 ms. Play single notes. When enabling during playback, the dry guitar bridges pitch-shifter startup.

Pitch Arpeggiator remembers all 16 scale-degree shifts, including hidden banks. A scene can extend a four-step pattern to 16 without re-entering the notes. Use −90 dBFS for manual Run or raise the threshold for automatic triggering. When stopped or waiting, you hear the unshifted voice centered. Amplitude and pan shapes apply while the pattern runs. Pattern edits restart from step one.

Note Generator stores up to three voices, including inactive settings. Check the output level before applying a preset with this block. When enabled it replaces guitar with a continuous tone even on silent input.

Grain Delay saves all seven settings. With short delays and high upward pitch shifts, Texture displays the shorter grain length the engine can play. Lower Pitch or increase Time to restore the saved size.

Pitch Feedback Delay saves Time (40–6000 ms), Feedback, Mix and Pitch per repeat. For descending echoes try −4.5 semitones with 50% feedback. The third echo is down 13.5 semitones at a quarter of the first echo's nominal gain.

Feedback Generator presets retain Dry level even with Dry Kill on. Play one clean note to trigger sustain. Leave Dry Kill off to hear the guitar while the tracker acquires the note. With Dry Kill on and Generated level at zero the block is silent.

Shimmer Reverb saves all ten settings including Tails on bypass. Set both Shimmer intensity and Pitch return to zero for plate alone. The hidden pitch and filter settings return when you raise those controls.

**Convolution Reverb** saves Mix, Level, high-pass, low-pass and tails. A local rig remembers the IR by SHA-256 without embedding its bytes or original filename. Stop playback and load the identical file before reopening that rig. For a rig saved without an IR, use **Clear IR** first. Playback stays dry without an IR. Portable sharing requires an IR-free rig. Native preset loading expects a matching WAV at the asset path (`convolution.wav` for browser captures). Use PCM 16/24/32 or float32 WAV, 1–8 channels, 8–192 kHz, up to 16 MiB, 10 seconds and 480,000 resampled frames. Other browser formats need conversion before saving a compatible rig.

**Phrase Looper presets** remember direction, speed, overdub and layer levels, playback level, both filters, trigger threshold and five local timing controls. Stop the loop before browser recall. Auto Record stays off until you arm it manually. A stopped take stays in the current browser processor. Recordings, transport commands, slot choices and pending edits stay out of the preset. A new native graph starts empty. Native hosts can call `PresetGraphRuntime::phrase_transport` between audio blocks on a stable graph.

**Stereo Enhancer** keeps all four modes’ settings when saving a rig. Switch modes in a scene without re-entering hidden controls. Modern remembers the requested cutoffs even when the effective band needs a 20 Hz minimum separation. In ADT Spread, a negative offset delays the left side. Browser playback uses a stereo processor even for mono files. Native mono buffers pass through.

**Resonant Delay** stores Time, Feedback, Resonant center, Resonance Q and Mix. Set Feedback to zero for one filtered echo. At 100% Mix the first echo arrives after the selected delay with no immediate dry signal. The effective center frequency is capped at 45% of the sample rate.

**Harmonic Tremolo** remembers the free rate alongside tempo and division. A scene can switch between them and change **Swap bands on right**. At 96 BPM, 1/8 gives 3.2 Hz. The 1963 6G4A profile uses a project-specific 1.25× split multiplier. Stereo Harmonic Tremolo is a separate effect.

**Auto-Swell Delay** saves manual time alongside tempo and tap division. Switch a scene to milliseconds to recover the manual value. Enable **Dry signal follows swell** to soften the direct attack even at zero Mix. Enable **Spillover on bypass** to let repeats decay.

**Shuffling Looper presets** save 15 controls. Stop the loop and finish any one-switch gesture before browser recall. The current browser processor keeps the stopped take and capture capacity. Set Playback to zero in a scene to mute the loop while keeping live guitar. Presets exclude recordings and transport commands. Each new native graph starts empty. Hosts can call `PresetGraphRuntime::shuffle_transport` between audio blocks on a stable graph.

**Ten-Tap Delay** remembers all ten levels even when a scene uses fewer taps. Select Free milliseconds to recover the stored manual interval. Global Mix adds its offset in percentage points without replacing the saved Mix.

**Auto-Pan** saves the free rate and tempo division together. Switch off Tap division sync in a scene to recover the free rate. At full depth the stereo average moves between channels. Set Depth to zero to preserve the original stereo image.

**Megatap Delay** saves the feedback tap with the tap count. When increasing the count in a scene, you can select any of the new taps for feedback. When reducing it, keep the feedback tap within the new count. The amber marker identifies the selected tap. If its amplitude is zero, choose another tap or change the amplitude shape.

**De-Esser** saves detector frequency and Q, threshold, maximum reduction, attack and release. Set maximum reduction to zero in a scene to compare with dry audio. The readout explains when reduction starts and reaches its cap. It does not measure live gain reduction.

**Dual-Engine Distortion** remembers both gain and tone pairs, Bass Boost, level, mode and blend. A Series scene sends A into B. Returning to Blend restores the saved percentage of B.

**Vibe** remembers Free Hz and Tempo note settings independently. The tempo is local to this block. Set Depth to zero to hear tremolo alone, then raise it to recover the saved stage count.

**Multi-Delay** saves all four lines, including settings hidden by the selected route. Series shows cumulative times. Tape scales spacing by Master Time and Motor Speed. Update older readers before sharing these 128-control presets.

**Porta Preamp** saves both gains, Bass, Treble and Level. To keep the drive character while reducing output, save a scene with a lower Level. The gain sum excludes EQ and saturation, so compare with bypass.

**Pitch Sequence** remembers all 16 step shifts and modes even when the loop is shorter. Scenes can change the step count, Run and timing. Freeze saves its window setting and captures audio from playback. Run off holds unison with the pitch delay. Bypass removes the effect.

**Rhythm Tap Delay** saves the learned intervals and levels of all ten taps, including inactive ones. Recall stops Learn and restores the saved units. Free timing uses milliseconds and quantized timing uses 1–16 divisions per interval. The arrival grid shows when the delay buffer limits a repeat.

Save rig supports 78 effect types in up to 18 slots. Plex Matrix Delay saves all 104 controls, including dormant line settings, and can restore nine scene overrides before returning to the base preset. Three-band parametric EQ keeps each band's frequency, gain and Q through save, share and recall. It starts bypassed with flat gain. Preset scenes can override EQ settings independently of the local drive shortcut. Bypassed blocks still occupy slots. Vibrato saves Rate, Depth and Wet mix. Zero depth keeps a fixed 2 ms wet delay. Use 0% Wet mix for dry audio. AM Ring Mod preserves Rate, Depth, Mix and Level. Treble Booster preserves Cutoff, Boost, Level, Mix and smoothing. Mice Distortion keeps Distortion, Filter, Volume, Mix and smoothing. Enter Distortion and Filter as percentages. When sharing, place both Mice Distortion and Treble Booster after main-pass blocks such as Clean Boost. Earlier readers may reject these presets. Above 18 blocks, choose a block and press **Leave out** until the counter reaches 18. **Restore** puts a block back. Expand **Included in signal order** to review the copy, then tick **Save without these items**. Your live rig stays unchanged.

Static Notch Filter saves center frequency, Q and wet mix. Start at 1000 Hz, Q 4 and 100% wet. Raise Q to narrow the cut, or set wet mix to 0% for dry audio. Native recall rejects frequencies above 40% of the host sample rate.

Five-band parametric EQ saves each band's frequency, gain, Q, shape, cut slope and enable state. It also saves Solo. Turn Solo off before saving if you want the full EQ on recall. Solo auditions the selected frequency and Q even when that band is bypassed.

Bass graphic EQ saves the four- or seven-band layout and all seven gain slots (±12 dB in 0.5 dB steps). The second slot controls 250 Hz in four-band mode and 80 Hz in seven-band mode. Slots 5–7 stay silent in four-band mode and return with their saved values in seven-band mode. Native playback requires at least 16 kHz.

Pedal wah saves Position, Minimum and Maximum frequency, Resonance Q and Output level. Position is stored from 0 to 1 and displayed as 0–100%. Recall sets a static position. Envelope wah has its own input-driven controls.

High-pass and Low-pass each save one cutoff in whole Hz (20–21,600 Hz at 48 kHz). Swap them within the filter pair. Both stay before Noise Gate and the pitch tracker. Native recall rejects cutoffs above 45% of the host sample rate.

Noise Gate saves Threshold, Closed attenuation, Hysteresis, Attack, Hold, Release and detector source. In portable rigs it follows any input filters to preserve the pitch tracking input. External right needs stereo and gates the left channel into both outputs. This block is independent of the global input gate.

Pedal, Optical and FET compressor presets save the detector source. Block input uses the signal at that stage. External right needs stereo audio. The right input drives gain reduction and the left feeds both output channels. Load a stereo file before recalling that routing in the browser. Optical also saves RMS window and program release. Its effective program release cannot fall below Release. Pedal stores Sensitivity, Sustain and Attack as fractions, and Level in dB.

Tremolo saves timing, waveform, depth, ducking and phase. Turn on Reset phase on engage to start each re-engagement at the saved angle. In the browser, editing an already active Tremolo leaves the oscillator running. Native scene graphs start fresh. Square uses Duty Cycle and retains Shape and LFO Clip for the other waves.

Phaser saves free rate, tap division, tempo, stereo spread, sweep limits, feedback, stage count and mix settings. Equal sweep limits hold one frequency even with tempo sync active. A 40% wet mix with Global Mix enabled and a +15 percentage point offset gives 55% wet.

Flanger presets keep both the moving sweep and static Filter controls. Filter uses Tone position and Color, ignoring tempo and Global Mix. Switch back to Flanger to recover the saved division. Square and Random retain the step count for other waveforms.

Chorus saves its timing, voices, delay sweep, tone, stereo controls and mix. Free and quarter-note modes leave the chain clock alone. Recalling Shared LFO1 changes the rate of every linked browser block. Native preset graphs use the saved speed with a local oscillator, so phase can differ.

The browser's supported native-preset subset has a category-grouped picker for adding built-in stages at their canonical browser positions with native defaults, initially bypassed, plus stable-ID stage removal while a preset is open for review. It can swap exactly two final NAM stages in the loaded copy while preserving each stage's exact model hash and scene settings; Apply still requires each newly positioned model to match its slot. Removal clears the stage's scene overrides, controller assignments, and unused asset references; local NAM library files remain untouched. The loaded-copy editor can assign `expression.1` through `expression.64` to Clean Boost or Grunt Boost gain with bounded linear ranges and optional inversion. Assignments survive local IndexedDB save/reopen and become active only after Apply; their transient MIDI values do not overwrite the saved base gain. Unsupported parameters remain rejected, and portable share and diagnostic outputs omit the assignments. These edits do not change audio until Apply, and Save as new local copy stores the edited graph without overwriting an existing saved preset. Built-in stages can move earlier or later within their existing Worklet pass; cross-pass moves are rejected, NAM stages remain final, and a changed order applies only while playback is stopped.

Start with [`GOAL.md`](GOAL.md), [`IMPLEMENTATION_CHECKLIST.md`](IMPLEMENTATION_CHECKLIST.md), [`FLAGSHIP_EFFECT_COMPARISON.md`](FLAGSHIP_EFFECT_COMPARISON.md), and [`ARCHITECTURE.md`](ARCHITECTURE.md). Run `make doctor` to inspect locally available toolchains. Run `make audio-fixtures-plan` to review the licensed prerecorded test audio and the selected external volume; `make audio-fixtures-fetch` downloads and verifies it outside the repository, then creates the ignored `testdata/reference_audio` symlink. Set `MULTIFX_AUDIO_DATA` to override automatic volume selection.

**Keep a browser take.** Press Stop on the looper, then **Slots → Save Slot** before restarting the main player. Main Play resets the live loop. After restarting, use **Load Slot** and press Play on the looper. Save rig does not store loop audio.

Phrase Looper includes eight project-authored local WAV slots in browser IndexedDB and a host-side storage API. The browser and Windows live-host paths can save or load one stopped base loop and stage up to four saved-file accompaniment layers, each capped at 192,000 frames (four seconds at 48 kHz). Browser base-slot loading and layer staging copy at most 1,024 samples per AudioWorklet callback without a second full-size decoded-sample buffer. A maximum stereo base load uses 3,072,044 B of transferred WAV plus WASM scratch over 375 callbacks (997.855 ms in HeadlessChrome 151); the latest run measured 37.5% of the full callback budget. Its 1 ms timer fallback is coarse, so glitch-free physical playback remains a manual check. Phrase Looper also has a project-authored Doubler Level (−50…0 dB, 0 dB default) that scales the stored loop mix before each new overdub; it does not change live monitoring or claim XR1 DSP/firmware parity. During overdubbing, Double can also arm project-authored long-take extension: appended passes repeat the pre-overdub loop, and a mid-extension stop keeps only captured frames. It reuses the fixed buffers and adds no sample storage or fixed latency. The XR1 V1.1.0 manual also documents stopped Double as repeating the loop to double its length. TabletFX's project-authored Phrase Looper ID 60 now stages this operation in bounded callbacks: at maximum stereo capacity it copies no more than 65,536 B per callback for 24 callbacks, keeps transport stopped, and makes the original undoable on completion without growing sample storage or adding fixed latency. Simple Looper applicability and installed firmware are unknown.

This is not XR1 Loop File compatibility, its four-minute limit, or preset-linked storage.

The XR1 V1.1.0 manual also documents Double during first-pass recording. TabletFX's project-authored Phrase Looper control saves the take, stages its undo snapshot in bounded callbacks, then begins overdubbing; at maximum stereo capacity staging takes up to 64 ms on 48 kHz/128-frame callbacks, without adding fixed audio latency or sample storage.

See [`brand/XRECER.md`](brand/XRECER.md) and [`FLAGSHIP_EFFECT_COMPARISON.md`](FLAGSHIP_EFFECT_COMPARISON.md) for current limits and measurements.

## Optional DeFormer instrument-isolation practice

The browser player can use a local DeFormer checkout to split a selected song
into its 12 instrument-family stems. Separation is opt-in and runs on a local
background service; it adds **0% audio-callback DSP**. Pick a stem such as
electric guitar to load and play it through the existing effect chain, then
mark A and B during playback, stop, and enable the gapless practice loop.

Use a Python environment where you have already installed the dependencies
required by your own DeFormer checkout and supplied a model checkpoint:

```sh
make web-serve-deformer \
  PYTHON=python3 \
  DEFORMER_ROOT=/absolute/path/to/DeFormer \
  DEFORMER_CHECKPOINT=/absolute/path/to/deformer_s.pt \
  DEFORMER_DEVICE=auto
```

On Windows, pass the Python launcher through `PYTHON="py -3"` if that is how
the selected environment is invoked. Open the printed `127.0.0.1` URL. The
service accepts WAV, FLAC, OGG, AIFF, and AIF files up to 128 MiB and 60 seconds
of decoded audio. It binds only to loopback, does not fetch code, dependencies,
or weights, and deletes its temporary source and stem files when the session is
cleared, replaced, or the server exits. A normal `make web-serve` does not start
this service.

DeFormer's code and checkpoints use CC-BY-NC 4.0. This feature requires your
own local checkout, environment, and checkpoint. The UI reports checkpoint
SHA-256, selected device, model-load and inference/full-processing times,
process CPU time as a percentage of one CPU core, and peak host/accelerator
memory where available. These are offline resource measurements, not a
real-time DSP budget or a guarantee of desktop speed. No model is bundled or
downloaded. The automated test uses a stub, so real-model quality, speed, and
memory remain manual checks on the target computer.

## DSP and architecture inspiration

These projects are references for effect design, real-time safety, testing, and UI organization. TabletFX implementations remain independently authored; no source code, presets, graphics, or other assets are copied from them.

- [Rikarin/cathode](https://github.com/Rikarin/cathode) — a desktop and browser-controlled guitar processor. Its [architecture](https://github.com/Rikarin/cathode/blob/master/docs/02-architecture.md) and [testing strategy](https://github.com/Rikarin/cathode/blob/master/docs/03-testing-strategy.md) are useful references for typed effect blocks, stable parameter metadata, UI-to-DSP wiring, and integration tests.
- [PitchLab](https://github.com/NicolasGoeddel/PitchLab/blob/6d219387a2499a0f5f5de43887a642064f833b57/docs/CONTROLS.md) inspired the **Fixed stack** selector in **Pitch → Fractal Chromatic → Setup**. Octaves adds −12/+12 semitones. Major and Minor add a low octave, third (+4 or +3), fifth and high octave. Keep some dry signal for the original note. These intervals stay fixed as you play. Use Diatonic Harmony for key-dependent intervals. Selecting a stack replaces the active voice settings with stereo positions, equal levels (1/N), fully wet voices and zero detune, delay and feedback. It resets master pitch scale and LFO depth while preserving block Mix and quality. Edit a voice to return to Custom. This uses Multifx DSP and includes no PitchLab plugin code or assets (upstream AGPLv3).

- [kokizzu/openrig-fx](https://github.com/kokizzu/openrig-fx) — a fork of [Siryu6/openrig-fx](https://github.com/Siryu6/openrig-fx), licensed GPL-3.0-or-later. Its [OR Echo](https://github.com/kokizzu/openrig-fx/tree/main/plugins/echo) documents digital, tape, and BBD voicings, feedback-loop filters, wow/flutter, click-free time changes, and bypass trails; [OR Drop](https://github.com/kokizzu/openrig-fx/tree/main/plugins/drop) is a time-domain pitch-drop design, and [OR Splinter](https://github.com/kokizzu/openrig-fx/tree/main/plugins/splinter) covers tempo-locked glitch and tape-stop behavior. The [test crate](https://github.com/kokizzu/openrig-fx/tree/main/crates/orx-test) provides golden-audio checks, real-time allocation traps, conformance tests, and benchmarks. It is a Rust LV2/JACK reference for Linux, not a Windows host implementation.
- [kokizzu/golem-fx](https://github.com/kokizzu/golem-fx) — a fork of [Goldoralf/golem-fx](https://github.com/Goldoralf/golem-fx), licensed GPL-3.0-or-later. Its host-independent Rust processors include [pitch](https://github.com/kokizzu/golem-fx/tree/main/gfx-pitch), [polyphonic synth](https://github.com/kokizzu/golem-fx/tree/main/gfx-polysynth), [organ](https://github.com/kokizzu/golem-fx/tree/main/gfx-organ), [formant](https://github.com/kokizzu/golem-fx/tree/main/gfx-formant), [acoustic simulation](https://github.com/kokizzu/golem-fx/tree/main/gfx-acoustic), [delay](https://github.com/kokizzu/golem-fx/tree/main/gfx-delay), and [glitch](https://github.com/kokizzu/golem-fx/tree/main/gfx-glitch). Its shared [DSP crate](https://github.com/kokizzu/golem-fx/tree/main/gfx-dsp) and [benchmark tool](https://github.com/kokizzu/golem-fx/tree/main/gfx-bench) are useful references for host-independent processing, deterministic reset, sample-rate/block-size checks, and CPU/latency measurement. Its VST3 project targets Linux, Windows, and macOS; these Rust algorithms are references, not code or sound-parity claims for TabletFX.
- [kokizzu/golem](https://github.com/kokizzu/golem) — the stage-rack application is a useful host-architecture reference for typed effect blocks and live preset/scene behavior. Its [block catalogue doctrine](https://github.com/kokizzu/golem/blob/main/docs/blocks-doctrine.md) describes block modeling; its [live-engine notes](https://github.com/kokizzu/golem/blob/main/docs/live-engine.md) distinguish preset rebuilds from scene changes that update existing tracks. Golem uses REAPER as its audio engine, so this is an application workflow reference rather than portable DSP code.
- [gbenselum/tonegrid-source](https://github.com/gbenselum/tonegrid-source/tree/d1c6c58d9d4c36f3e6686228d0570c43df66004e) — audited source snapshot for a desktop guitar pedalboard/NAM application. Its 13 slots contain nine named NAM capture models plus Auto Wah, Studio Comp, Graphic EQ, and Clean Boost. Its separate mono PitchEngine offers Off/Transpose/Octaver. ToneGrid's `OutputDspNodes` includes separate reverb and ADT-style Stereo Spread nodes; Tone Tilt is instead a per-NAM-pedal filter applied after each NAM capture, not an output node. Modulation, delay, Amp EQ, and static metadata-based Amp Normalization have separate source-side controls/processing paths. ToneGrid also contains device-rate adaptation, `NAM_ENABLE_A2_FAST` support, a flexible pedal graph, optional VST3 hosting, a TONE3000 model-library path, guitar calibration/compensation, preset/library flows, and a general recording module. The pinned [UserPedalLibrary.h](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/UserPedalLibrary.h) also defines the personal per-slot NAM pedal-capture library: content-hash identity, 48 kHz mono validation, calibration/provenance sidecars, asynchronous index refresh, atomic pack imports, and safe handling of changed, missing, or deleted captures. Its README describes PLAY/JAM/LEARN/RECORD app modules. ToneGrid's pinned README lists Windows x64 and macOS Apple Silicon distributions and Linux build support without a validated Linux release, while cautioning that the public snapshot may not match its distributed binaries or later ToneBank editorial changes. Multifx currently targets browser/WASM, Windows, Android, and Linux; it has no native macOS app or host target. The full source-to-project crosswalk below tracks those separately from existing generic effect families; no source or asset parity is implied. The named ToneGrid captures are not reproduced by generic Multifx drive/fuzz processors. Multifx now exposes per-NAM Tone Tilt through native preset v7, the supported browser native-v2–v12 importer, and Windows saved-preset editing; native v1–v6 migrate that value to neutral. Native preset schema v11/effect v2 stores all 38 typed MBC controls; earlier native schemas keep their versioned migrations, and v10 gains 33 missing fields from processor defaults. This is a Multifx control, not a ToneGrid feature. The serial Tone Tilt remains a separate effect. The project-authored Stereo Spread is likewise a separate output route from the serial ADT picker; adding Dattorro in Reverb brings the picker to 163 rows. [PitchEngine](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Effects/Pitch/PitchEngine.h) · [NAM pedal placement](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Effects/Pedalboard/PedalBoard.h) · [Tone Tilt](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Effects/Pedalboard/ToneTilt.h) · [Stereo Spread](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Effects/StereoSpread/StereoSpreadProcessor.h) · [output DSP parameters](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/OutputDspParameters.h) · [output DSP nodes](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/OutputDspNodes.h).

  The native content-addressed multi-model NAM pack API is exposed through
  import, verified list, and `--nam-pack-assign PACK_ID SHA256 STAGE_ID` commands
  in the Windows and Linux hosts. Assignment scans and rechecks the exact pack
  member, then writes a new preset with `--save-as` while preserving the source
  preset, model bytes, and declared provenance. Import requires the user to
  declare origin, license, and attribution for each model. Pack assignment is a
  control-path operation: it adds 0% audio-callback DSP, no callback buffer or
  PCM conversion, and no fixed latency. Graphical native library selection,
  durable calibration editing, and Android app integration remain open.

  A repeatable control-path benchmark uses only the repository-local
  665,758-byte NAM Core A2 fixture on a Ryzen 9 5950X Linux host. For 1/2/8
  metadata-varied fixture models, median import times are
  38.047/68.640/290.674 ms and complete-scan times are
  17.741/35.582/141.129 ms. 1 ms sampled process RSS peaks are 9.04/9.05/9.09
  MB; maximum sampled growth is 3.79/3.37/3.33 MB for import and
  0.045/0.045/0.053 MB for complete scans. The figures include
  process/runtime baseline and brief peaks can fall between samples.
  These results do not measure a maximum-quota pack, diverse model shapes,
  Windows performance, or physical-device behavior. The Linux benchmark smoke
  and Windows MinGW/Wine smoke pass.
- [kokizzu/music_analyzer_obs_plugin](https://github.com/kokizzu/music_analyzer_obs_plugin) — an original audio-analysis project rather than an effects processor. Its fixed ring buffer, worker-thread analysis, reusable render buffer, and stale-window dropping are useful patterns for keeping real-time callbacks bounded.

ToneGrid's original application code is AGPL-3.0-only. Its README and licensing scope also offer original ToneGrid-generated illustrations and the specifically confirmed partner-contributed presets under AGPL-3.0-only, to the extent applicable rights are held. NAM captures, IRs, lesson media, partner logos, and other third-party material retain separate terms. The Tone Tilt file has no separate permissive license notice. ToneGrid's Stereo Spread and Amp Normalization processors include MIT notices for TONE3000-adapted components; this project implements the selected DSP independently and copies no code or assets. NAM capture models are not bundled or assumed redistributable. See ToneGrid's [licensing scope](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/LICENSING.md), [content terms](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/CONTENT.md), and [TONE3000 adaptation notice](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Resources/Licenses/TONE3000-ADAPTATION.md). The GPL/AGPL-licensed projects above are references; future direct code reuse requires a license-compatibility review before implementation or distribution.

The pinned ToneGrid Record module has two guitar tracks but records one pending take at a time: `RecordController` selects one active/editable track before recording, and `RecordSession` stores the pending take's track separately. `RecordSessionStore` persists per-track timeline segments, gain/mute, backing reference, one pending-take record, and an opaque `toneSnapshot` string; the checked source does not define a complete portable tone-graph schema for that string. Multifx's browser recorder pre-arms one local project/lane and captures paired dry/processed audio; saving or attaching the take remains an explicit post-stop action. The browser session store persists the validated project, paired take files, per-take start-tone sidecar, and backing WAV references; the explicit Apply action restores the supported scene subset through the existing transition path. NAM/IR assets, input calibration, controller bindings, and effects without a browser scene serializer remain omitted, so this is not full graph reconstruction. Windows WASAPI records paired dry/processed PCM16 WAVs through the fixed callback ring and worker, then writes a schema-version 2 take manifest (`tone_snapshot: null`) and a schema-version 1 Guitar 1 session project. Linux/JACK now has opt-in paired recording through `--session-recordings DIR`; it starts after the audio routes connect, captures native planar input and processed output at the JACK route rate (8–192 kHz), and finalizes on Ctrl+C or host shutdown. It uses the same 65,536-frame bounded ring and worker, with a 300-second take cap, and writes the same manifest/project formats. In three Release runs the planar copy's median p95 was 540 ns (510–590 ns; 0.02025% of a 128-frame/48 kHz deadline), with zero callback allocations, dropped frames, or deadline misses. Default recorder storage is 1,048,576 B for the ring and 1,105,920 B total fixed buffers, excluding the worker stack and runtime metadata. The tap adds no effect stage or per-effect ADC/DAC conversion. Physical JACK routing, full tone-graph restoration, and Android session recording remain open. See the pinned [RecordController.cpp](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Modules/Record/RecordController.cpp), [RecordSession.h](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Modules/Record/Model/RecordSession.h), and [OfflineGuitarRenderer.h](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Modules/Record/Audio/OfflineGuitarRenderer.h).

At the pinned ToneGrid revision, Stereo Spread is disabled by default; its
stored offset, wobble, and crossover defaults are 15 ms, 25%, and 130 Hz, with
ranges of ±24 ms, 0–100%, and 32.5–520 Hz. Multifx independently uses those
same numeric values and limits as project-authored settings. ToneGrid also
publishes a 300 ms smoothed, normalized left/right output-correlation meter
(−1…+1; silence and idle report +1). Multifx now shows its own final-output-bus
correlation estimate in the browser meter and exposes it through the native
graph APIs. This diagnostic is not a mono-compatibility guarantee and adds no
effect row or per-effect sample conversion. See ToneGrid's pinned
[output parameters](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/OutputDspParameters.h)
and [correlation implementation](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Effects/StereoSpread/StereoSpreadDeck.h).

The ToneGrid-style Off/Transpose/Octaver PitchEngine is implemented as a separate pre-pedal float stage after input gating; it does not add an effect-picker row or claim ToneGrid pitch-tracking or sound parity. Off is immediate and adds no latency. The active Eco pitch path reports 128 samples (2.67 ms at 48 kHz), uses 315,728 B in the standalone 128-frame native test, and ramps into or out of the wet path without silent blocks. The WASM chain reports 504,316 B of PitchEngine state. Automated browser testing uses the local prerecorded stereo guitar DI and verifies effect and saved on/off-scene switching without restarting the audio worklet. A portable Android Float32 callback contract test now routes the Android bridge into the prepared graph, switches a Clean Boost scene over 256 frames, and checks no silent blocks, zero callback allocations, 0 B bridge workspace, 4,720 B graph memory, and maximum adjacent-sample change 0.000390321. On the Ryzen 9 5950X native test host at 48 kHz stereo/128 frames, p50/p95/p99/p99.9/max are 200/250/260/490/25,920 ns (0.0075/0.009375/0.00975/0.018375/0.972% of the 2.667 ms callback budget), with zero deadline misses. This is a native contract measurement, not Android device timing. The Linux JACK CLI now loads saved preset graphs before JACK activation, lists or selects an initial scene, and accepts stdin base, scene, and stage-bypass commands. It prepares graph changes on the control thread, uses a 256-frame crossfade and bounded eight-second delay-tail drain, and keeps the active graph running when a request is rejected. The bridge preallocates its interleaving workspace before callbacks, makes no callback allocations, and leaves PCM/device conversion at the JACK/server boundary; its internal graph remains float32 with no per-effect ADC/DAC conversion. The portable local Guitar-TECHS callback test reports p50/p95/p99/p99.9/max 310/330/370/500/930 ns (0.01162/0.01238/0.01388/0.01875/0.03488% of the 2.667 ms deadline), 0/2,000 misses, no silent transition blocks, zero callback allocations, transition input/output RMS 0.04822770/0.16002680, 8,192 B workspace, and 22,213 B known route memory. Automated coverage is portable local-DI testing only: no interactive live CLI session, JACK/PipeWire server, or physical device route was tested. Windows now offers a user NAM library CLI with list/import, exact-hash assignment to an explicit stage using a new Save As preset, and n-key prepared graph cycling; model listings include read-only Missing/Partial/Complete/Invalid input/output dBu metadata. The shared native preset graph can process up to four active NAM engines per resolved scene (five or more are rejected before replacing playback) while retaining nine assignable model slots. This control path adds no effect DSP or per-effect conversion. The local A2 NAM route benchmark at 48 kHz stereo/128 frames reports 7.011188% p95 callback-budget use, 14.249250% maximum, zero misses, and 388,204 B known route memory on Ryzen 9 5950X; this is whole-route steady playback and excludes internal NAM activation/history, while transition-overlap CPU is not isolated. The Windows MinGW cross-build and native NAM/preset tests pass; the Wine CLI smoke now passes import, list, exact-hash assignment, Save As, and rollback under Wine. Linux/JACK model-library list/import and exact-hash saved-stage assignment are implemented with automated callback coverage; Android still has no app/SDK/device integration, and physical Windows audio, JACK/PipeWire routing, controlled quiet-host timing, and listening remain open.

### Four-operator FM for guitar

In **Synth → Mono Guitar Synth → Voice → Waveform**, try **FM Keys** for
a sharper attack on hard picks, **FM Bass** for low single-note lines or
**FM Bell** with a longer release. Mix blends the guitar back in. Track
sets the gate and envelope. Arp sequences semitone offsets. Start with
one clean note at a time. The block still starts disabled with Saw selected.

The pinned [asd.4op source at
8f3c7685bc32448a1cac9dcce8ea8880fd32ba60](https://github.com/asd-303/asd.4op/tree/8f3c7685bc32448a1cac9dcce8ea8880fd32ba60)
is a standalone four-operator keyboard/MIDI instrument, not a guitar-audio
effect. Its README describes twelve operator routings, per-operator feedback,
drawn harmonics, per-operator envelopes, filters and LFO, and pitch envelopes.
The source is licensed GPL-3.0-or-later ([license at the pinned
revision](https://github.com/asd-303/asd.4op/blob/8f3c7685bc32448a1cac9dcce8ea8880fd32ba60/LICENSE)).
Multifx uses it as a feature reference only; no source, presets, or UI assets
are copied. Multifx's existing FM Keys, FM Bass and FM Bell are independent,
fixed phase-modulation patches driven by guitar pitch and level. They cover
three routings and share one note envelope. The existing tracker is monophonic:
it can miss or octave-misread chords, distorted input, noisy attacks, and fast
note changes. It does not inherit the standalone instrument's keyboard/MIDI
expression, polyphony, feedback matrix, or patch compatibility. Native offline
and Windows hosts accept
`--mono-guitar-synth-waveform fm-keys`, `fm-bass` or `fm-bell` with the synth
enabled. New Mono Guitar Synth state v3 adds **Four-op FM** as waveform 9,
inside this same Synth block. It has twelve project-authored fixed operator
routings, an FM index, four operator frequency ratios and levels, and four
self-feedback controls. Defaults are Routing 1, ratios 1:2:3:4, levels
100/75/50/25%, index 1, and zero feedback. The controls have bounded ranges:
ratios 0.25–8, levels 0–100%, index 0–4, and feedback 0–75%. The new FM mode
uses fixed per-instance state and the existing single-note tracker and common
note envelope; it does not add per-operator envelopes, a spectrum editor,
filters, LFO, keyboard/MIDI, chord tracking, imported patches, or ASD.4OP
algorithm parity. State setup and the 256-frame graph transition stay outside
the sample loop; the effect adds zero fixed audio latency and performs no
per-effect ADC/DAC or integer/float conversion. Existing Saw and FM Keys/Bass/
Bell settings retain their numbers, and preset v1/v2 data stays readable.
Older readers must be updated before sharing v3 FM presets.

The focused browser Play test used a local 48 kHz stereo Guitar-TECHS DI and
checked the 44-value v3 worklet message, audible arpeggiated output, and FM
Routing 12 playback. The FM output measured −11.4 dBFS RMS. The browser's
WASM effect-state query reported 1,022,628 B (998.7 KiB), 3.589% average and
37.500% peak of the observed callback budget; this short HeadlessChrome run is
not a sustained device measurement. Exact native `memory_bytes()` was
1,027,400 B. On a Ryzen 9 5950X
Release build, an isolated 48 kHz stereo/128-frame benchmark (2.667 ms budget,
20,000 measured callbacks after 3,000 warm-ups) measured FM Routing 12 at
2.3280% mean CPU, 4.1625/4.6500/5.4000/8.0250/21.1125% p50/p95/p99/p99.9/max,
and the Routing 12↔5 256-frame reconfiguration case at 2.6353% mean and
4.1625/5.8500/7.4625/10.2750/21.4125%. Both reported zero CPU deadline misses
and zero process allocations. The 21.33 ms note response is the existing
1,024-sample pitch-analysis span, not added effect latency. These desktop and
browser measurements are not device timing guarantees. Keep human listening,
physical processor comparison, and sustained Android/Linux/Windows device
timing open.

### PitchLab 1.1.0 comparison

The [control guide](https://github.com/NicolasGoeddel/PitchLab/blob/6d219387a2499a0f5f5de43887a642064f833b57/docs/CONTROLS.md) and [parameter table](https://github.com/NicolasGoeddel/PitchLab/blob/6d219387a2499a0f5f5de43887a642064f833b57/docs/PARAMETERS.md) describe the upstream plug-in. The browser uses independent controls in effect 112. These differences matter when building a vocal or guitar rig.

| Area | PitchLab | Multifx browser and limits |
| --- | --- | --- |
| Harmony | Free by default. Fixed Stack accepts eight integer offsets from −24 to +24, with −25 reserved for Off. The first starts at zero and the rest off. Fill cycles enabled slots up to 1–16 voices, default 8. | Dual or Quad. Independent half-semitone shifts within ±24, fine adjustment within ±50 cents. No slot cycling. Zero level has a 0.001 linear floor at the WASM bridge, so it cannot represent Off. |
| Gain and width | Auto AGC by default, with 1/N and 1/√N alternatives. Spread starts at 35%. | Stack level defaults to Headroom (50% each in Dual, 25% in Quad). Equal power uses 1/√N rounded to the voice slider step (71% or 50%). Both precede pan and Mix. Per-voice pan and master pan scale remain editable. Equal power can raise coherent peaks, especially with repeated intervals. No automatic loudness matching. |
| Engines and formants | PSOLA by default, plus phase vocoder, pitch-synchronous FFT, WSOLA and multi-resolution FFT. Preserve, Flatten or Off with optional lookahead. | Eco, Balanced and High Quality are STFT profiles. Chromatic offers cepstral envelope correction and shift. The upstream parameter table lists Classic and Cepstrum LPC, so optional neural model availability remains unverified. |
| Performance controls | Scale, audio sidechain, MIDI Mono, Poly and Chord. MIDI/MPE and CLAP note output. | Diatonic Learn can use a separate mono guide to choose the scale root. Chromatic shifts remain relative to input. Controller mappings do not provide a MIDI choir or audio-to-note output. |
| Voice character and capture | Timing, drift, scoop, breath, grit, transient bypass, held audio with note envelopes and pitch displays. | Fixed delay, detune and shared LFO give manual variation. Separate looper freeze controls do not provide voice triggering. Automatic humanization, transient routing and per-voice analysis remain gaps. |

#### Current upstream source recheck (2026-12-29)

I rechecked [PitchLab main at commit `05274f3a3cc2142c1f303c22641d783a3d1db79b`](https://github.com/NicolasGoeddel/PitchLab/tree/05274f3a3cc2142c1f303c22641d783a3d1db79b). Its `VERSION` file says `1.1.0`, its license is AGPL-3.0, and its README lists five pitch engines (Phase Vocoder, PSOLA, Pitch-Sync FFT, WSOLA, and Multi-Res FFT), seven pitch modes (Free, Sidechain, MIDI Mono/Poly, Scale, MIDI Chord, and Fixed Stack), and a voice pool up to 16. The pinned [controls guide](https://github.com/NicolasGoeddel/PitchLab/blob/05274f3a3cc2142c1f303c22641d783a3d1db79b/docs/CONTROLS.md), [parameter table](https://github.com/NicolasGoeddel/PitchLab/blob/05274f3a3cc2142c1f303c22641d783a3d1db79b/docs/PARAMETERS.md), and [signal-path notes](https://github.com/NicolasGoeddel/PitchLab/blob/05274f3a3cc2142c1f303c22641d783a3d1db79b/docs/SIGNAL_PATHS.md) were also checked. Their contents match the previously reviewed 1.1.0 snapshot at commit `4e05ef20f0e190fc077310ff33bc519a6453cdbd`; the new upstream commits add release-validation documentation, not another pitch algorithm or mode.

Multifx already has project-authored Fixed Stack presets, Chromatic and Diatonic modes, and four prepared Chromatic voices. It does not implement PitchLab's five selectable engines, its complete MIDI/sidechain mode set, or its 16-voice pool and MIDI/CLAP output. The Fixed Stack controls remain a reference-driven Multifx feature, not imported plugin code. PitchLab source or assets are not copied, and this source refresh makes no plugin-parity or target-performance claim. The detailed comparison above keeps its earlier pinned evidence and measured limits.

At 48 kHz a 128-frame callback has 2.67 ms to finish. Balanced delays wet audio by 256 frames (5.33 ms) before optional voice delays. The short Quad run in UI-14c122a used 37.40% average and 75% peak with 2,759,792 bytes reported for the effect. Earlier trials exceeded a deadline. Do not extrapolate this to sixteen voices or a device guarantee. UI-14c122d reproduced a silent block at 100% wet and fixed it by keeping shared shifters running through Dual/Quad changes. Leaving voices discard old delay data. Replayed guitar DI stayed audible across all three stack changes. This checks for silent blocks only.

The browser now reserves 224 bytes per chain for Chromatic settings outside the effect memory figure. Live edits reuse this transfer area. The browser reserves all four voices and their delay storage up front. Changing quality requires stopping playback for profile setup. A later short run reached 112.5% peak, so sustained timing remains open.

## TRI-DRIVE-inspired project-authored drive voices

The existing ThreeBandDrive keeps its clean Low band and offers project-authored
Mid voices (Soft, Tube, Grind, Fuzz) and High voices (Soft, Tube, Fizz). Soft
with both drive controls at zero remains the neutral default. The 1x setting is
the lowest-latency path. Optional 4x processing uses prepared 17-tap halfband
filters on Mid/High, delays Low and the block-Mix dry leg to align all bands, and
adds 12 frames (0.25 ms at 48 kHz). Quality changes crossfade over 10 ms.
Browser/WASM and Windows WASAPI expose the controls. Native preset schema v1
preserves all 23 ordinary base controls; browser scene schema v18 and native-v11
preset/share flows also save and restore them. Base preset records require all
typed values; partial scene overrides are merged and revalidated, including the
100 Hz crossover separation. Older scenes without this effect remain loadable.
HeadlessChrome tests cover save, share, import, reload, invalid-input rollback,
and switching without an AudioWorklet restart. Persistence adds 0% DSP callback
work, no audio buffer, fixed latency, or endpoint conversion; browser callback
CPU remains unmeasured. The existing effect tests report 8,368 B active browser
state. A separate 48 kHz stereo/128-frame native benchmark run measured p95
callback use of 0.2659% for default Soft/Soft, 2.4267% for 4x Fuzz/Fizz, 4.0955%
for the 512-tap Mid+High FIR, and 7.0794% for 4x plus FIR and seven-band post-EQ;
all four profiles used 8,544 B state, with zero callback allocations and zero
misses in 20,000 callbacks. The optional 4x route adds 12 frames (0.25 ms at
48 kHz); the 1x route adds no fixed latency. The native FIR API aligns Low,
block-Mix dry, and bypass using group delay estimated at 180 Hz and rounded to
the nearest frame; phase variation away from that reference remains
uncompensated. User-facing IR import, prepared live replacement, persisted FIR
settings, Linux/Android live-host routes, and physical playback remain open.
This independent effect
does not copy ToneGrid code/assets or claim ToneGrid DSP or sound parity.

## ToneGrid application workflow coverage

The ToneGrid source is an explicit adoption target for every project-feasible
feature and workflow, not only a list of effects to borrow. Its pinned full-tree
crosswalk tracks effect algorithms and their signal positions, preset/model
libraries, calibration and device-rate handling, tuner/MIDI, diagnostics,
onboarding, updates, and PLAY/JAM/LEARN/RECORD host coverage. Existing generic
effects do not close a ToneGrid source item without an item-level comparison;
the AGPL source and separately licensed captures, presets, models, and media
remain outside this implementation.

The native `PresetDocument` API now supports transactional insertion of a
validated stage at any position in its ordered 18-stage graph and transactional
stage removal. Removal clears only scene overrides and controller assignments
that target the removed stage; document-level asset references and all other
stage IDs remain intact. Prepared insertion and removal graph-handoff
regressions verify audible output through the 256-frame transition with no
callback allocations. These are core graph-editing primitives; full
native/browser authoring interfaces and arbitrary cross-host effect support
remain open.

The 2026-12-22 `git ls-remote` check confirms that `gbenselum/tonegrid-source`
main still resolves to pinned commit `d1c6c58d9d4c36f3e6686228d0570c43df66004e`.
That repository's README names `tonegrid/tonegrid-source` as the source home,
but the named GitHub repository URL returned 404 during the same check. The
relationship is unverified, so the supplied repository remains a pinned
feature-reference snapshot rather than independently confirmed canonical
source. Multifx adopts project-feasible behavior through independent
implementations; no ToneGrid code, vendor tree, workflow, or content asset is
copied.

The browser production NAM path now routes the bounded two-slot WasmChain API
through slot-indexed AudioWorklet load, compensation, Tone Tilt, and
enable/bypass messages. The visible browser panel now exposes two independent
model slots with Full/Lite, enable/bypass, input-compensation, and Tone Tilt
controls; its load table reports the combined slot memory and enabled count.
Local Guitar-TECHS testing with the same A2 capture in both slots verifies
independent state, third-slot rejection, 256-frame audible transitions, and a
117,560 B combined model-memory lower bound. The 1 ms browser timer quantizes
callback timing and does not establish a precise deadline. Distinct local
capture files are not available for this pair. The browser library can assign a
verified local model to either selected stage of a saved one- or two-NAM preset,
preserving the other stage and the original record. ToneGrid's broader graph
still has more slots and placement options than this browser route.

The standalone browser RECORD editor now previews the exact already-rendered
processed WAV Blob offered for download. It does not open live guitar input,
rebuild the saved effect graph, or render the chain again. The browser and OS
own WAV decoding and endpoint playback; their decoder memory and playback
latency have not been measured. This closes one RECORD slice, not full ToneGrid
recording parity.

Linux/JACK and the Windows WASAPI preset host have partial native control-path
counterparts for editing existing effect parameters: `--set-stage-parameter`
changes a base value and `--set-scene-parameter` changes one scene override.
Both require explicit `--save-as`, preserve the source, and write beside it so
relative assets remain valid. The hosts parse according to the saved
number/boolean/choice type, reject asset edits and invalid values, and prepare
each affected graph at 48 kHz to validate it before writing. Neither command
starts live audio or processes a callback; this adds 0% callback DSP, no
endpoint or inter-effect conversion, and no live switch latency. These are
command-line editing routes, not graphical editors or full ToneGrid preset/host
parity. Temporary graph-validation memory and control-path CPU/RSS are
unmeasured; browser/WASM parameter-edit parity remains open.

The unmerged `feature/bassv1` TRI-COMP has a phase-aligned dry/wet Mix (default
100% wet, 12 ms ramp), ±24 dB input/output trims and per-band levels, and no
final limiter or sample clamp; output can exceed full scale and its peak meter
does not protect it. Its Clean, Dist2, and Dist3 band modes add distinct even- or
odd-harmonic processing without oversampling. Bass Rack shows pre/post 2048
point spectra at 30 Hz, band handles, and gain-reduction meters. Its audio/UI
float FIFO has no producer/consumer snapshot or slot-ownership protocol, so the
branch's FIFO is not copied as a real-time transport. Multifx now has an
independently authored Bass Rack spectrum view in the existing Dynamics
Multiband Compressor panel: it snapshots the shared Float32 signal immediately
before and after MBC, places fixed-size records in a bounded race-free shared
ring, and performs the 2048-frame FFT and canvas drawing in a worker. Capture
stops while the panel is collapsed, stale windows are discarded, and the view
adds no effect row, processing stage, fixed audio latency, or callback
allocation. Multifx has an independently authored bank of eight complete MBC
snapshots. The browser picker applies and saves all 38 values; Windows preset
host key `b` cycles the active base or scene profile and retains materialized
values for the host's Save As command. The Windows profile identity compares
numeric JSON values with a 1e-7 tolerance and keeps booleans and choices exact.
The host uses the existing prepared 256-frame graph handoff, preserves stage
bypass, and updates no other stage. Profiles add no effect row or steady-state
DSP stage, retained MBC DSP state, sample buffer, or endpoint conversion. The old and
prepared graphs overlap temporarily during a switch; profile-specific overlap
memory and CPU are not measured. Existing full-MBC callback measurements
remain the baseline, not an isolated profile-picker cost. These are not
ToneGrid's macro presets or DSP parity, and no ToneGrid code or parameter
tuples were copied. The unmerged branch's comments, validators, and UI also
disagree on some parameter bounds. These are source facts from
[`TriCompProcessor.h`](https://github.com/gbenselum/tonegrid-source/blob/a148f8d77df108d98e5be14ebc354c0a29e05820/Source/Effects/TriComp/TriCompProcessor.h),
[`SpectrumFifo.h`](https://github.com/gbenselum/tonegrid-source/blob/a148f8d77df108d98e5be14ebc354c0a29e05820/Source/Effects/Multiband/SpectrumFifo.h),
and [`BassRackView.h`](https://github.com/gbenselum/tonegrid-source/blob/a148f8d77df108d98e5be14ebc354c0a29e05820/Source/Modules/Play/UI/BassRackView.h),
not implementation instructions or claims of parity.

The Linux/JACK saved-preset host lists project profile IDs with
`mbc-profiles`; its live command `mbc-profile <STAGE-ID> <PROFILE-ID>` applies
all 38 typed values to an explicit MBC stage in the active base or scene
through the existing prepared graph transition, preserving stage bypass and
unrelated stage/scene state. For persistence, the offline command-line form
`--mbc-profile STAGE-ID PROFILE-ID --save-as PATH` applies the profile to the
base or an explicit `--scene` and writes a new sibling preset. It preserves the
source file and existing relative asset references, refuses an occupied target,
and exits without opening JACK. The profile adds no steady-state DSP work or
retained MBC state; profile-only CPU and temporary old/new graph overlap memory
remain unmeasured. No per-effect ADC/DAC or PCM conversion is performed. This
is a project-authored control path, not ToneGrid profile or saved-state parity.

The existing Dynamics Multiband Compressor has an independently authored
0–100% phase-aligned Mix control, defaulting to 100% wet with a 12 ms live
ramp. Its dry signal sums the existing aligned crossover bands, so it adds no
delay buffer or fixed latency. Each Low/Mid/High band also has a project-authored
Clean, Dist2, or Dist3 mode; Clean is the default, and the mode change crossfades
over 8 ms. Dist2 and Dist3 are bounded even/odd-harmonic shapers, not analog
models; Dist2 includes a 5 Hz DC blocker. These modes are not oversampled and
make no ToneGrid DSP/sound-parity claim.

Native preset schema v11 uses MBC stage effect version 2 and persists all 38
typed controls. Native v1–v10 retain their versioned migrations; v10 gains 33
fields from the existing processor defaults. Browser scene schema v18 stores
the full MBC state and preserves each older slot's source schema so the v14–v17
partial shapes remain valid. Browser v1–v14 keep the historical 100%-wet Mix
default, and v1–v15 keep Clean harmonic modes. Strict native and browser
importers validate ranges, choices, booleans, and the 10 Hz crossover gap before
changing active state. The browser maps its RMS/Peak dropdown values to the
opposite native enum order at both initial Worklet setup and live updates.
Local prerecorded-guitar tests cover all 38 fields, legacy migration, invalid
shape rejection, stable memory, no silent transition blocks, and no AudioWorklet
restart. State remains 2,528 B native / 2,496 B browser/WASM. The persistence
change adds 0% DSP callback work, no buffer, and no fixed latency; the separate
whole-MBC benchmark reports p95 use of 0.4609% Clean, 0.4170% Dist2, 0.4144%
Dist3, and 0.4586% while switching, with zero processing allocations or
deadline misses. Those noisy timings do not establish incremental mode cost.
Endpoint audio is converted once at each end: one capture decode, shared
Float32 processing, and one final output encode.

Multifx does not need a second MBC-specific ceiling control: its separate final
stereo-linked Peak Limiter (picker index 95 / display row 96) follows Output
level. Browser/WASM starts at −1 dBFS with an 80 ms release and exposes project
controls from −24 to 0 dBFS and 5 to 500 ms; the Windows live processor uses a
fixed −1 dBFS / 80 ms safety stage, and offline rendering offers an optional
limiter. The limiter has zero lookahead and fixed algorithmic latency, but it
only limits sample peaks, can be bypassed, and is not a true-peak guarantee.
The Windows processor's existing limiter baseline measured 0.0244% of a 2.6667 ms
callback at p95 with zero callback allocations or deadline misses on a Ryzen 9
5950X Linux test host; this is not a Windows-device measurement (see
`LATENCY_AND_QUALITY.md`). This verifies browser/WASM and Windows live paths;
Android and Linux JACK live output protection remain unverified and are tracked
with those host integrations.

The same unmerged branch's TRI-DRIVE has selectable Tube, Grind, Fuzz, Fizz,
and NAM characters, 4x oversampling for Mid/High, a Mid+High cabinet path, an
optional custom 512-tap mono FIR, pre-drive band filters, Mid presence, seven
post-EQ bands, per-band levels/mute/solo, and Blend. The project ThreeBandDrive
now has independently authored selectable modes and optional 4x processing in
native, browser/WASM, and Windows paths. Its bounded custom FIR accepts 1–512
finite mono taps in [-16, 16], defaults off, and filters only the shaped
Mid+High sum. The native API aligns Low, block-Mix dry, and bypass at a rounded
180 Hz group-delay reference; this does not correct arbitrary
frequency-dependent phase. The browser can import a local mono PCM16/24/32 or
float32 WAV up to 1 MiB at the exact audio sample rate. It does not normalize,
trim, or resample. Import while playing stages the coefficients; the current
chain stays unchanged, and the next Play after Stop prepares a fresh WASM chain
with the FIR. The import remains session-only until the user explicitly
attaches it to a loaded schema-v11 preset containing one ThreeBandDrive v2
stage and saves a local copy. Clear drops the unsaved attachment and restores
the loaded stage's original FIR and scene enable state. Portable preset shares
preserve the saved copy. The native setter also requires stopped processing.
Native preset stage version 2 stores up to 512 float taps plus their exact
source sample rate; scene overrides can enable or disable the stored FIR, and
v1 stages remain loadable. Graph preparation rejects sample-rate mismatches and
invalid DSP alignment before playback. Coefficients and alignment state are
prepared off the audio callback, which remains allocation-free. Windows and
Linux preset-host CLIs author v2 stages with repeatable
`--set-stage-cabinet-fir STAGE-ID WAV on|off` plus explicit `--save-as`; imports
accept mono PCM/float32 WAV at 48 kHz with 1–512 taps and do not normalize or
resample. This is an offline preset edit, not live replacement. Android has no
app integration. The 23 ordinary ThreeBandDrive base controls, including the
seven-band post-EQ, persist in native preset v1, browser scene v18, and browser
native-v11 preset/share flows. Browser schema-v11 preset copies and portable
preset shares also preserve the ThreeBandDrive v2 FIR after explicit WAV
attachment; browser scene-share packages remain a separate format.
ToneGrid does
not publish a measured end-to-end latency for these
branch paths. Its source compensates
Low/dry against the oversampled Mid stage, but cabinet/IR delay and phase are
not aligned to the clean Low band, and NAM bypasses the oversampler. Filter
preparation and some mode switches occur abruptly in the source. Multifx's
separate 4x path prepares coefficients off-callback, crossfades quality over
10 ms, and aligns Low/Mid/High and block-Mix dry audio; this is not ToneGrid DSP
or sound parity. Cabinet/IR latency and phase must be measured before adding
that path. See the pinned
[`TriDriveProcessor.h`](https://github.com/gbenselum/tonegrid-source/blob/a148f8d77df108d98e5be14ebc354c0a29e05820/Source/Effects/TriDrive/TriDriveProcessor.h),
[`Saturators.h`](https://github.com/gbenselum/tonegrid-source/blob/a148f8d77df108d98e5be14ebc354c0a29e05820/Source/Effects/Multiband/Saturators.h),
and [`ThreeBandSplitter.h`](https://github.com/gbenselum/tonegrid-source/blob/a148f8d77df108d98e5be14ebc354c0a29e05820/Source/Effects/Multiband/ThreeBandSplitter.h).

The TRI-DRIVE bounds audit against that exact branch commit found that its
parameter comments, `valid()` gate, runtime crossover clamps, and visible
controls are not interchangeable. `valid()` accepts low/mid crossover ranges
of 40–600 / 400–7000 Hz with only `midHigh > lowMid`; the splitter later clamps
to 30–min(800, 0.45×sample-rate) / max(1.25×lowMid, 300)–min(8000,
0.45×sample-rate). The UI exposes the narrower low/mid ranges 60–min(500,
0.78×midHigh) / max(600, 1.28×lowMid)–6000 Hz. It also exposes Low LPF
80–500 Hz and High HPF 500–5000 Hz, while validation accepts 60–600 and
400–6000 Hz respectively. Input/output trims are ±24 dB, blend is 0–100%,
Low compression and Mid/High drive are 0–10, band levels are ±24 dB, Mid
presence is ±6 dB, and each of the seven post-EQ bands is ±12 dB. The high-band
validator accepts Fuzz, but its selector offers only Tube, Grind, Fizz, and NAM.
For project controls, use the visible UI subset and crossover separation,
validate finite values at the boundary, and retain disabled-by-default neutral
passthrough; the source's 0 drive value still processes through its nonlinear
stage. These are source-bound findings and safe project ranges, not a claim of
ToneGrid DSP or sound parity. See the pinned [parameter validator](https://github.com/gbenselum/tonegrid-source/blob/a148f8d77df108d98e5be14ebc354c0a29e05820/Source/Effects/TriDrive/TriDriveProcessor.h),
[runtime setter](https://github.com/gbenselum/tonegrid-source/blob/a148f8d77df108d98e5be14ebc354c0a29e05820/Source/Effects/Pedalboard/PedalBoard.h),
[splitter clamps](https://github.com/gbenselum/tonegrid-source/blob/a148f8d77df108d98e5be14ebc354c0a29e05820/Source/Effects/Multiband/ThreeBandSplitter.h),
and [UI bounds](https://github.com/gbenselum/tonegrid-source/blob/a148f8d77df108d98e5be14ebc354c0a29e05820/Source/Modules/Play/UI/BassRackView.h).

The unmerged `feature/bassv1` TRI-DRIVE now has an independently authored
partial core and a Windows WASAPI live-host route. The host prepares the
processor before capture, keeps the shared Float32 graph, and uses the existing
256-frame effect transition for bypass/re-enable. The project now also offers
optional, independently authored 4x Mid/High processing with 12-frame aligned
latency and a 10 ms quality crossfade, plus a native fixed-capacity custom FIR
core with rounded 180 Hz reference group-delay alignment for Low, block-Mix
dry, and bypass. A project-authored seven-band post-EQ is now available with a
flat default in native, browser/WASM, and Windows startup controls; it adds no
fixed latency or callback allocation. User-facing IR import, prepared live
replacement, persisted FIR settings, full-band phase correction, and
Linux/Android controls remain open. The separate Bass
Rack spectrum panel does not
implement TRI-DRIVE or the branch's eight macro presets and serialization. The
categorized browser/WASM picker also exposes
ID 163 and verifies neutral passthrough plus live on/off continuity on the same
AudioWorklet using local Guitar-TECHS DI; its per-effect callback CPU is
unmeasured in HeadlessChrome. Linux live-host integration, saved preset state,
and physical Windows playback remain open; see
`IMPLEMENTATION_CHECKLIST.md` and `LATENCY_AND_QUALITY.md`.

The Windows WASAPI and Linux JACK preset hosts load the per-user calibration
store automatically when their identity requirements are met. Windows uses
`%LOCALAPPDATA%\Multifx\input-calibration.json`; Linux uses
`$XDG_CONFIG_HOME/multifx/input-calibration.json`, falling back to
`$HOME/.config/multifx/input-calibration.json`. Supply
`--input-calibration-profile FILE` to override the path. Linux only applies the
default store in saved-preset mode with one explicitly selected capture port
per channel; JACK port names are session keys, not durable device identities.
Missing or unreadable profiles remain neutral. The Windows WASAPI and Linux
JACK preset hosts can also create or update a machine-local NAM calibration
profile from a recorded known reference tone. Supply
`--input-calibration-profile FILE`, `--calibration-reference-recording WAV`, and
`--calibration-reference-dbu DBU`; `--calibration-tone-hz` defaults to 1000 Hz
and `--calibration-reference-source` defaults to `manual`. The WAV must have
been recorded through the same selected input and gain setting as the known
analog reference. Windows binds the profile to the actual opened capture
endpoint. Linux requires explicit capture-port names and maps WAV channels in
that order; those names are session keys, not persistent hardware identities.
Windows uses recording channel 0 by default and accepts
`--calibration-recording-channel INDEX` to select another channel in the WAV.
The tools do not capture a live reference or validate physical hardware, and
Android profile creation and durable Android/Linux device identity remain open.

The offline reference-tone analyzer is available through
`make -s test-input-calibration-measurement`. It measures one selected channel
from recorded Float32 audio using an O(1)-scratch least-squares sine fit and
reports frequency, fundamental RMS dBFS, residual ratio, peak, and frame count.
It rejects clipped, noisy/distorted, unstable, too-short, or mistuned recordings
before the result can be used. This control-thread calculation adds 0% audio
callback DSP, no audio-chain state or buffer, and no endpoint conversion.
Windows and Linux commands bind its result to the selected host route and save
it off callback; live endpoint measurement, persistent Linux hardware identity,
and Android app integration are still open.

The default-off post-chain routes now include modulation, delay, Room/Plate/Large and Spring reverb, and a separate ADT-style Stereo Spread route in native preset schema v6. Browser scene schemas v16–v18 preserve Spread, and the browser imports/shares native v6 presets. Local Guitar-TECHS playback verifies on/off scene switching with bounded 256-frame transitions, audible output difference, stable prepared memory, and no worklet restart. The worklet timer is millisecond-resolution in HeadlessChrome, so browser Spread CPU is reported unavailable there; native CPU, state memory, prepared-transition memory, tail budget, and remaining platform work are recorded in [`LATENCY_AND_QUALITY.md`](LATENCY_AND_QUALITY.md). Per-NAM Tone Tilt is implemented as a NAM postprocessor, with a 20 ms ramp and no extra graph stage or audio buffer; Android full-graph integration remains open. Stereo Spread reuses this project's independently authored ADT processor; its numeric settings are project choices and do not claim ToneGrid DSP or sound parity. No ToneGrid source or assets were copied.

Browser NAM quality selection now offers Full by default and Lite for compatible slimmable A2 files. Changing quality reloads the selected local model only while playback is stopped and starts it bypassed. Browser native preset NAM stage v2 binds Full/Lite to the exact file SHA-256; legacy stage v1 defaults to Full, and mismatched model/quality choices reject before preset mutation. HeadlessChrome 151 verified exact-hash selection and preset application with local Guitar-TECHS stereo DI, finite audible playback, active-playback rejection, and 256-frame transitions with no silent blocks or Worklet replacement. Chain/WASM/model lower-bound memory was 103,965,664 / 120,848,384 / 58,780 B in both modes, with no added chain-sized audio buffer. The Worklet timer is too coarse to compare browser Full/Lite CPU; native measurements are in [`LATENCY_AND_QUALITY.md`](LATENCY_AND_QUALITY.md). The same endpoint conversions and shared Float32 path remain in use, with no per-effect PCM conversion.

The browser uses one prepared 163-slot WASM chain for its eight local effect scenes. Scene schema v3 persists the enabled/bypassed mask, Clean Boost gain, and Grunt Boost `gain_db` keyed by stable effect ID; legacy v1/v2 scenes remain readable without fabricated Grunt Boost values. A single worklet message validates and applies supported state to the existing chain. On local prerecorded 48 kHz stereo Guitar-TECHS DI, HeadlessChrome verifies saved +6 dB Clean Boost and +12 dB Grunt Boost scenes during playback, malformed-value rejection without mutation and audible output change; the 256-frame output-correction window stays within adjacent-sample thresholds without restarting the worklet (not a wet/dry crossfade), and unchanged chain/WASM memory (102,694,180 B / 120,848,384 B). The browser also imports a strict native preset-v2 subset for Clean Boost, Grunt Boost, and Standard Delay, including scenes, with one message to this same chain and no rebuild. Its local-DI regression rejects out-of-range Grunt parameters without changing the preset, saved scene, UI, worklet, or effect mask; a live +12 dB Grunt scene is audible in the measured 256-frame output-correction window (not a wet/dry crossfade). Grunt state (56 B), chain (102,694,180 B), and WASM memory (120,848,384 B) remain unchanged. This adds no effect DSP stage or sample buffer; control-message CPU is not separately benchmarked. Other effect parameters, routing, assets, and full graph persistence remain open for this incremental slice.

ToneGrid's [README](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/README.md) also describes PLAY, JAM, LEARN, and RECORD modules, local presets, guitar calibration, and recording/export tools. Multifx currently has browser Play/capture checks with local guitar audio, offline WAV rendering, effect/looper-specific recording/export, and browser effect-mask scenes. A native preset graph-runtime core supports up to 13 version-1 serial stages from Clean Boost, Grunt Boost, Compressor, Delay, Dattorro Reverb, Envelope Wah, and Guitar Graphic EQ, with up to nine NAM model slots and up to four active NAM engines per resolved base or scene; scenes with five or more active engines reject before replacing playback. The runtime applies supported scene overrides and switches prepared graphs through the existing 256-frame crossfade. Grunt Boost adds only its existing 64 B processor state and accepts `gain_db` from 0–20 dB (default 0 dB); focused tests cover scene values, invalid-input rejection, zero callback allocations, and gapless output. Existing isolated measurements are 410 ns p95 at 0 dB and 570 ns at +20 dB (0.0154% / 0.0214% of a 2.667 ms callback budget), not whole-graph or device CPU. This stage stays inside the existing float32 path and adds no device conversion or sample buffer; it does not claim Fender DSP or sound parity. The native runtime rejects unsupported stages, parameters, layouts, assets, tempo sync, and quality settings, and rejects controller assignments outside Clean Boost and Grunt Boost `gain_db`, while leaving the active graph running. Delay tail-drain requests account for the outgoing enabled delay path and a full feedback-repeat interval, and reject maximum frame bounds too short to cover the first scheduled echo, the quiet window, and the final tail ramp; the caller's maximum remains the explicit cutoff. The portable WASAPI callback adapter keeps dry float32 passthrough during graph preparation, maps channels only at graph entry/exit when layouts differ, and uses direct buffers when they match. Native tests cover gapless preset/effect on/off transitions and zero callback allocations; a local prerecorded-guitar benchmark measures the stereo adapter at 0.1084% p95 of a 2.667 ms callback budget. A Windows console host now loads up to 16 local versioned presets, starts on an optional scene, switches preset/scene/bypass, edits supported numeric and enumerated parameters, and reorders supported stages using the same prepared 256-frame handoff and bounded delay-tail policy. The editor exposes the existing Envelope Wah numeric ranges and its graph-runtime direction, filter-mode, and nine voice choices, as well as Dattorro mode and Graphic EQ layout/mode choices. Base edits update the preset; scene edits remain scene-specific. Failed validation or graph preparation leaves the active document unchanged. MinGW links its C++ runtime statically; Wine smoke tests cover CLI/help and input errors, not physical WASAPI playback. `--save-as` plus `w` writes the accepted document to a separate versioned file without overwriting loaded sources. The Windows native graph host accepts CleanBoost, Grunt Boost, Standard Delay, Dattorro Reverb, Envelope Wah, Studio Compressor, and Guitar Graphic EQ with their supported parameters; other stages remain fail-closed. The browser’s strict v2 importer accepts the supported Clean Boost, Grunt Boost, Delay, Dattorro, Envelope Wah, Studio Compressor, and Guitar Graphic EQ subsets in its fixed order, with validation before mutation. HeadlessChrome local-DI tests verify fail-closed parameter handling, audible Grunt output, a 256-frame fade with no silent gap or worklet restart, and unchanged 56 B Grunt state / 102,694,180 B chain / 120,848,384 B WASM memory. Unsupported stages, assets, controllers, routing, tempo sync, and quality settings are rejected, and browser-only Delay extras are not encoded. Full browser graph editing, arbitrary stage/parameter support, browser/WASM NAM asset routing, and broader effect support remain open. Per-model NAM input compensation is stored as a per-model native v3 stage parameter with scene overrides; the Windows preset host now edits and saves those values with Save As. Browser/WASM exposes a live −24…+24 dB control and reads base/scene compensation values from validated native preset files. Live changes ramp over 256 samples within the existing float32 NAM input path. The browser uses no extra sample buffer or conversion; stable neutral gain retains the copy-only path, while non-neutral gain adds one multiply per mono input sample. HeadlessChrome coverage reports whole-NAM callback use with a coarse 1 ms timer, so incremental compensation CPU is not isolated. Saving these NAM values through the browser-local preset library and Windows saved-preset WASAPI now consumes exact-match local endpoint profiles. Windows and Linux can create profiles offline from a recorded reference WAV and known analog level; live electrical measurement, Android profile creation, and durable Android/Linux identity remain open. ToneGrid's DeviceRateProcessor converts at the device boundary; Multifx's WASAPI path likewise keeps its effect graph at 48 kHz, decodes endpoint PCM once at capture, resamples only at mismatched boundaries, and encodes once at render.

For ToneGrid's RECORD module, the browser now saves frame-aligned dry DI and
final processed WAVs from the same AudioWorklet clock. One bounded ring and
overflow counter serve both tracks; conversion and file assembly run in a
background worker. The browser also trims a selected inclusive-start/exclusive-
end frame range from both WAVs, writes fresh PCM16 headers, and keeps the
original full-length downloads. The existing local Guitar-TECHS stereo DI
regression verifies matching 48 kHz / 48,128-frame originals and a shared
9,625–38,502 range with 28,877 frames per trimmed file; both samples match the
same source interval exactly. The 1,048,612 B capture ring, effect-chain memory,
WASM memory, and Worklet identity remain unchanged. Range slicing creates no
PCM sample array; it creates 88 B of transient WAV header bytes for the pair,
plus browser-managed Blob metadata/storage. Trimming runs on the UI control path,
not the AudioWorklet; its CPU time and browser Blob backing-store behavior are
not separately measured. Worker chunk-copy/PCM encoding and WAV assembly remain
outside the callback. The standalone browser editor validates one four-file
take, creates and reopens bounded local projects, autosaves half-open range
erases on Guitar 1, Guitar 2, or an attached v2 backing lane, and prepares a
downloadable stereo PCM16 WAV mix for the selected range. It mixes every
non-empty lane with saved gain/mute, checks the stored revision before and
after rendering, and uses at most 65,536 B of transient sample workspace in
4,096-frame blocks. Its lane waveforms use attached processed/backing PCM16
WAVs, draw min/max peaks from viewport-visible frame ranges in at most
16,384-frame chunks, and provide anchored zoom, bounded pan/fit, pointer range
selection, and numeric frame entry. The peak envelope uses at most 24,576 B
per lane at 2,048 columns; three 2,048 × 72 canvas surfaces require about
1.69 MiB of pixel storage before browser overhead. A Linux Node v24.18
synthetic five-minute, 48 kHz stereo scan took 129.648 ms median wall and
129.668 ms median process CPU across three runs. This is a helper-scan benchmark;
browser Blob I/O, canvas memory, and Windows performance remain unmeasured.
The scan is outside the audio callback, adds 0% callback DSP, 0 B callback
audio memory, and no endpoint conversions. One Linux Node v24.18 synthetic
60-second, 48 kHz mix took
170.253 ms wall / 203.604 ms process CPU; process RSS was 91,029,504 B before
and 110,002,176 B after render, with 108,568 KiB whole-script peak including
fixture setup. This single offline benchmark is not a browser Blob-heap or
Windows measurement. Export adds 0% callback DSP, 0 B callback audio memory,
no endpoint conversion, and no live latency. Complete tone-graph restore,
simultaneous multitrack capture, broader formats, native Windows/Android/Linux
session workflows, and physical checks remain open; this does not claim
ToneGrid source or file-format parity.

The main browser recorder can also pre-arm a new or same-rate existing local
project and Guitar 1 or Guitar 2 before capture. It can record the currently
playing file or request microphone access only after Record is clicked, with
browser echo cancellation, noise suppression, and automatic gain control
disabled. Live microphone input uses the existing AudioWorklet Float32 chain;
the same bounded ring stores dry input before effects and processed output
after effects, then publishes the aligned pair together. The stopped take
retains its frozen project/lane target, while creating or attaching the complete
bundle remains an explicit post-capture action. A fake-device HeadlessChrome
151 regression using the local Guitar-TECHS DI records 13,312 frames at 48 kHz
with 2 dry and 2 processed channels, 1,048,612 B of ring, and zero dropped
frames. All 89 aligned blocks with dry RMS above 0.01 also have processed RMS
above 0.0001, including the Clean Boost toggle windows; the microphone track
stops, the Worklet and chain/WASM memory stay stable, and a denied permission
request preserves the populated project. A two-click regression confirms one
permission request and resets the start state after denial. The matched Linux
Node v24.18 helper benchmark measures 1.156 µs per processed-only block and
2.394 µs per paired block, respectively 0.043355% and 0.089779% of the 2.667 ms
budget; this does not measure browser callback or hardware CPU. No effect DSP
stage, WASM memory, endpoint conversion, or per-effect conversion is added.

On 2026-12-17, prerecorded-guitar regressions switched two full 13-stage graphs and bypassed/re-enabled a Dattorro stage through the native runtime, portable WASAPI graph adapter, and Linux JACK Float32 bridge. Each path stayed finite and audible on active input blocks, kept adjacent sample changes below the 0.75 test bound, allocated nothing in callbacks, and reclaimed retired graphs off callback. The 256-frame handoff benchmark measured 4.43486% p95 steady CPU, 6.26419% during crossfade, and 6.30278% during tail drain against a 2.667 ms callback budget; each graph reports 475,294 B, with 953,892 B peak overlap including workspaces. One steady callback in 100,000 exceeded the budget during a loaded-host run; fade and drain had no misses. Endpoint PCM conversion remains at capture/render boundaries around the shared Float32 effect path. Physical Windows/Linux device behavior remains manual.

The separate browser NAM A2 feasibility probe builds a bounded Emscripten Dedicated Worker module (20,799 B JavaScript, 830,179 B WASM; 16 MiB initial and 128 MiB maximum WASM memory). On the local A2 example and prerecorded Guitar-TECHS DI, the 48 kHz stereo/128-frame processing loop uses 19.69% p95 and 34.50% maximum of a 2.667 ms block budget, including input copy into WASM but excluding Worker scheduling and audio-output transfer. The tested model held WASM linear memory at 16,777,216 B. This is not production AudioWorklet playback, live device routing, or gapless model switching; those remain open. The test path processes float32 blocks and adds no ADC/DAC conversion.

The pinned ToneGrid `LevelCalibration.h` defines its reference as the analog dBu represented by 0 dBFS at the instrument ADC; its `NamAmp.h` applies model-specific input correction before inference. Multifx's local profile store derives that full-scale reference as known analog dBu minus measured input dBFS, only for an exact endpoint/input key. `ModelRuntimeOptions` can pass the reference to a NAM model, which applies `reference dBu - input_level_dbu` in the existing mono Float32 input copy and composes it with the separate user listening compensation. Missing profiles or model metadata stay at unity; this adds no per-effect PCM conversion or sample buffer. This control-thread/runtime API is not yet connected to selected device identities or a live calibration wizard. The WASAPI endpoint still decodes PCM once into the shared Float32 chain and encodes once at final output; no global capture gain is inferred from ToneGrid's per-model calibration. ToneGrid's `outputGain` helper is not applied by the pinned `NamAmp.h` playback path, so Multifx does not invent an output calibration stage.

### Windows saved-preset NAM asset roots

The Windows console preset host now derives a canonical asset root from each loaded preset file and passes the matching root during initial graph preparation and every preset/scene transition. The prepared graph runtime continues to confine relative model paths to that root and verify the exact file SHA-256. A Windows `--save-as` destination for an asset-bearing preset must stay in the same root until an explicit asset-copy/package flow exists; asset-free presets may still be saved elsewhere. Native tests use the repository-local A2 example model and prerecorded Guitar-TECHS stereo guitar DI to verify startup loading, rootless-request rejection without changing the active preset, a finite audible 256-frame preset handoff with no silent 128-frame block, and zero callback allocations. `make -s test-windows-preset-host-support`, `make -s test-wasapi-preset-graph-processor`, and `make -s windows-cross-build` pass. This path adds no DSP callback work (0% incremental callback budget) or audio buffers; it keeps the existing single endpoint PCM decode, shared Float32 graph, and final output PCM encode. The extra asset-root paths are control-side metadata. Physical Windows playback remains open; browser/WASM loading uses an explicit local-file selection and exact hash check described below.

### Browser native-preset NAM binding

The strict native v2–v12 browser importer now accepts one final `nam-amp` stage
with a safe relative asset record and exact lowercase SHA-256. Applying the
preset requires the user to separately select and load that exact local file
while playback is stopped; the importer never opens the path, downloads a model,
or loads one from the preset. NAM scenes can switch the already-loaded stage on
or off through the existing 256-frame worklet transition. Base presets and
scene overrides can also carry bounded per-model input compensation, metadata
normalization, and Amp EQ. Normalization and Amp EQ remain neutral/off by
default and update through a 25 ms fade between two fixed postprocessor banks;
input compensation retains its separate 256-sample ramp. The importer still
rejects extra assets, non-final NAM stages, mismatched hashes, and controller
assignments outside the validated Clean Boost/Grunt Boost gain subset.
NAM stage version 2 additionally carries `model_quality` and the lowercase
SHA-256 of the exact model file. Full remains the default; Lite requires a
compatible slimmable A2 model and a stopped-playback reload. Legacy stage v1
defaults to Full. Browser IndexedDB preserves the setting with its exact-hash
model reference; portable shares continue to omit NAM stages and assets.
Diagnostic summaries expose only that a NAM asset is present; paths, hashes,
provenance, and private IDs are omitted. The preset/share package still does not
embed or transport model bytes.

### Browser-local NAM model packs

The browser preset library can import a bounded local pack of up to nine NAM
files per operation, at most 16 MiB each and 64 MiB selected in total. A
separate bounded Web Worker inspects each file; import requires an explicit
48 kHz rate and a recognized architecture and stores exact-file SHA-256
identity. One IndexedDB transaction writes all unique model blobs, their index,
and the pack manifest, so a rejected file or quota error leaves the library
unchanged. The library caps stored models at nine unique files / 64 MiB and
pack manifests at 32. It deduplicates identical files and removes model bytes
only after the last pack and saved-preset reference is deleted. Model bytes
stay local and out of portable preset shares; filenames are not retained.

Selecting a stored model and explicitly loading it verifies its exact hash and
uses the existing stopped-playback NAM load path, which starts bypassed. The
metadata check does not guarantee runtime support; the existing load result is
still authoritative. `make -s web-test-preset-library` passes HeadlessChrome
reload, exact-hash, deduplication, rollback, quota, cleanup, and explicit-load
checks with zero network calls, device requests, or AudioContext creations.
Its small three-file synthetic fixture (267 selected bytes, 178 unique stored
bytes) imported in 62.110 ms in the latest run; this is control-path wall time,
not a large-model throughput or CPU benchmark. The feature adds 0% audio
callback DSP, no audio buffer, and no endpoint conversion. Peak browser heap/RSS,
large-pack import performance, portable per-slot assignment, and native,
Windows, Linux, and Android library UI parity remain unmeasured or open.

`make -s web-test-nam-model-worklet-current` passes HeadlessChrome 151 using the
local prerecorded 48 kHz stereo Guitar-TECHS DI and repository-local A2 model:
NAM preset enable, scene bypass/re-enable, and replacing it with a preset that
has no NAM stage all use the 256-frame transition with zero silent blocks, zero
non-finite samples, and no Worklet restart. Chain/WASM/model-lower-bound memory
stays at 103,727,000 / 120,848,384 / 57,892 B, with no additional chain-sized
audio buffer. The coarse 1 ms Worklet timer reports 37.5% p95, 75% p99, and
150% maximum of a 2.667 ms callback budget in this run; this maximum is a coarse
outlier and does not prove or disprove a device deadline. Preset control adds no
per-sample DSP; enabling NAM runs the existing model stage. The importer does
not persist or restore asset bytes; local sidecar save/restore remains an
explicit separate library action.

### Browser-local NAM metadata inspector

The browser chain page links to a separate [local NAM metadata inspector](web/nam_inspector.html). It reads a user-selected file in a dedicated Web Worker and an isolated WebAssembly module capped at 32 MiB only after the user selects **Inspect selected file**; files larger than 16 MiB are rejected before reading. The bounded parser reports the exact-file SHA-256, NAM version, architecture label, sample rate, weight count, and descriptive metadata while keeping unknown architectures unknown. It also reports Missing, Partial, Complete, or Invalid for embedded NAM input/output dBu metadata using the project's inclusive −60 to +60 dBu automatic-calibration policy; this is not a NAM format requirement and does not calibrate the audio interface. A missing sample rate is explicitly labeled as the format's assumed 48 kHz value. An optional `weights_hash` is displayed as a claim; a recognized encoding is not recomputed or verified against the model weights. Model bytes are neither uploaded nor persisted, and this page creates no audio context and cannot load or change the AudioWorklet chain. This setup-only inspector adds 0% DSP callback CPU and 0 audio-buffer bytes; parsing CPU, transient DOM cost, and total browser-process peak memory are not profiled, and the 32 MiB figure covers only WebAssembly linear memory. `make -s test-nam-model-inspector` passes the native parser and status checks; `make -s web-test-nam-inspector` builds the module and passes HeadlessChrome local file-selection, bounds, parsing, hash, metadata escaping, assumed-rate/unknown-architecture, all four calibration metadata states, and no-network/audio/storage checks. Browser NAM playback, model compatibility, and no-gap model-graph loading remain open.

### ToneGrid Studio Compressor bank

The existing Dynamics Studio Compressor (effect ID 6) now has eight editable, project-authored comparison voices based on the pinned ToneGrid `PedalPresets.h` tuples: Gentle, Picking, Funk, Country, Sustain, Parallel, Humbuckers, and Fast control. Each fills threshold, ratio, attack, release, wet mix, and makeup controls; the source does not specify knee values, so the project keeps its existing 6 dB knee. Custom remains selected by default, with the prior compressor values and full-wet behavior preserved. Choosing a voice changes parameters on the same effect and does not add a processor or picker row. Browser scene schema v6 saves these parameters and migrates schema v5 scenes without inventing compressor values; native version-2 presets and the Windows preset host accept the same bounded parameter set. The comparison values are not a claim of ToneGrid DSP or sound parity. The source tree is pinned at [`d1c6c58d9d4c36f3e6686228d0570c43df66004e`](https://github.com/gbenselum/tonegrid-source/tree/d1c6c58d9d4c36f3e6686228d0570c43df66004e); ToneGrid code, bundled captures, and third-party assets remain outside this implementation.

HeadlessChrome Play/capture and native graph tests use the local Guitar-TECHS stereo DI. They cover editable preset values, saved-state round trips/migration, rejection before mutation, audible 256-frame graph/scene handoff, no silent blocks, no worklet restart, stable effect/chain/WASM memory, and zero callback allocations. The portable Windows processor and MinGW host build pass; physical Windows playback remains untested. The compressor stays in the existing Float32 chain, with PCM conversion only at the endpoint boundaries.

### ToneGrid Graphic EQ bank

Existing Guitar Graphic EQ ID 25 now includes eight editable comparison curves using ToneGrid's pinned seven-band frequency centers and source-derived gain vectors: Flat, Mid push, Tight rhythm, Warm lead, Scoop, Bright clean, Tame bite, and Hollowbody. The pinned GraphicEqProcessor.h uses fixed-frequency constant-Q peaking sections; its RBJ coefficient is Q≈1.414. The project keeps Flat as the existing zero-gain default, retains Custom editing and existing layouts/shelves, and uses a project-authored 256-frame old/new filter-path crossfade for runtime control changes. ToneGrid's 20 ms smoothing cadence and DSP are not adopted. Numeric vector provenance is recorded; the source licensing file does not separately classify this preset subset. No processing implementation or preset file was copied.

HeadlessChrome 151 on local prerecorded Guitar-TECHS stereo DI verifies all eight selector values, manual edit-to-Custom, schema-v7 scene and native-v2 preset persistence, and audible no-gap 256-frame effect and scene changes without an AudioWorklet restart. Native, WASAPI/Windows, Android endpoint-contract, Linux JACK, and MinGW checks pass. The effect owns 848 B native / 832 B browser state (including the second filter path), has zero fixed latency, and allocates nothing while processing. On Ryzen 9 5950X Release at 48 kHz stereo/128 frames, a 2,000-warm-up/5,000-measured run reports p50/p95/p99/p99.9/max as 0.1433/0.1440/0.2861/0.7489/1.3827% for seven-band Mid push, 0.2340/0.3353/0.4358/1.3388/5.5029% for ten-band Variable-Q shelves, and 0.4579/0.5843/0.7947/1.3718/3.7254% for the first half of a parameter transition. These are isolated processor timings on this desktop, not whole-chain or target-device costs; physical listening and device playback remain open.

### ToneGrid Clean Boost gain bank

The existing Clean Boost ID 9 now has gain-value choices for the pinned ToneGrid entries: +1, +2, +3, +4, +6, +8, +10, and +12 dB. The source gives no preset names and recommends its first +1 dB entry. Multifx keeps its neutral 0 dB default, existing effect enable state, continuous 0–24 dB slider, and 10 ms gain ramp. Selecting a value updates the same `gain_db` parameter; existing scene and native-v2 preset formats continue storing that value, with no schema migration or picker row. Manual values outside the comparison set select Custom. The pinned licensing file does not separately classify these numeric vectors; no source code or preset file is copied, and no DSP or sound parity is claimed.

The HeadlessChrome regression on local prerecorded Guitar-TECHS stereo DI selects all eight values through the UI, verifies the audio-worklet parameter barrier, confirms a manual +5.5 dB edit returns to Custom, and exercises saved scene and native-v2 restore without silent blocks or an AudioWorklet restart. Clean Boost remains 48 B native / 36 B browser state before and after the selector changes, with no added buffer or fixed latency. The existing stage's latest Linux p50/p95 is 0.0060/0.0064% of a 2.667 ms callback in `EFFECTS_MATRIX.md`; the comparison bank adds 0% DSP work per audio block.

### JAM guide and LEARN scope

The project-authored JAM scale/fretboard guide is implemented in [`600744c1bfa3f368f32946affc1cf77faa4992d0`](https://github.com/kokizzu/multifx/commit/600744c1bfa3f368f32946affc1cf77faa4992d0). It starts at C Major in standard six-string tuning, offers 12 chromatic keys and seven scales, supports standard six- or seven-string layouts, and marks scale tones and roots from the open string through fret 24. This adopts only the scale/key/fretboard portion of ToneGrid's official [Manual v1.1.62, section 12 “JAM”](https://www.tonegrid.net/documentation/); the manual separately describes filtering and playing backing tracks by style, key, and tempo, player volume, and track-suggested key/scale. The separate browser-local player supports user-selected audio, metadata filtering, loop/A-B playback, and explicit metadata-based key/scale suggestions. Its project-authored version-1 JSON catalogue stores up to 2,000 user entries within 512 KiB in browser storage; search renders at most 100 entries at once, with explicit pagination. Import merges entries by stable ID, export contains metadata only, and each audio file must be chosen manually after metadata import. Filename hints do not reopen files, and optional HTTPS references remain inert text. No remote audio, remote catalogue, or ToneGrid content is downloaded or bundled; automatic key analysis and full JAM parity remain open.

`make -s web-test-jam-fretboard` passes its HeadlessChrome browser regression: default and changed selectors, key/scale pitch mapping, six/seven-string rows, root markers, accessible labels/caption, and 175 fret cells. The UI-only test creates no audio context and adds no DSP processor, sample buffer, or audio state; incremental DSP load is 0%. In this run it rendered 325 DOM nodes, with 30 explicit renders measuring 0.715 ms median and 1.170 ms p95; Chrome's `performance.memory` snapshot was 635,922 B before and after (0 B delta). These are one desktop-browser run and a whole-page heap snapshot, not device or persistent-memory guarantees. Manual phone, tablet, and screen-reader checks remain open.

ToneGrid's [Manual v1.1.62, section 13 “LEARN”](https://www.tonegrid.net/documentation/) describes Guitar Club song/artist lesson search, lesson parts, video controls, saved lessons, and a matching ToneBank sound. Section 6 documents the separate ToneBank song/artist presets. The audit is complete; the bounded LEARN notebook is implemented as a browser-local feature for user-entered song/artist labels, optional external lesson URLs, parts/timestamps, personal notes, and self-reported progress. No catalog or lesson search, video embedding/downloading, ToneBank preset data, licensed lesson/media content, account, or network sync is in scope. ToneGrid application code is AGPL-3.0-only, and third-party lesson/video/ToneBank content has separate terms; Multifx copies no ToneGrid code or assets. See the pinned [ToneGrid source README](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/README.md), [licensing scope](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/LICENSING.md), and [content scope](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/CONTENT.md). The public source snapshot is pinned at `d1c6c58d9d4c36f3e6686228d0570c43df66004e`; it is separate evidence from the versioned online manual.

### ToneGrid source-to-project crosswalk

At the pinned ToneGrid source revision, the reverb type is Room, Plate, Large, or Spring. The shared controls allow Time 0.2–10 s, Pre-delay 0–100 ms, Color 0–100%, and Mix 0–100%; defaults are Room, 1.5 s, 12 ms, 40%, 15%, and disabled. ToneGrid describes Time as an approximate musical target, not measured RT60. Room, Plate, and Large use the shared Dattorro core; Spring uses its separate tank. Large is described as a wider, deeper space with a longer atmospheric tail. Its type-specific core settings alter decay scaling, damping/cutoff, and diffusion; at Large the requested decay is scaled to 1.2×. See the pinned [parameter definitions](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Effects/Reverb/ReverbParameters.h), [control help](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Effects/Reverb/ReverbControls.h), [Dattorro configuration](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Effects/Reverb/DattorroReverbCore.h), and [processor routing](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Effects/Reverb/ReverbProcessor.cpp).

Multifx already covers broad Room, Hall, Plate, and Spring roles, so this audit does not add duplicate generic reverb entries. ToneGrid Room, Plate, and Large share a Dattorro topology that differs from Hall Reverb ID 29 and Room Reverb ID 28 Small/Large. The independently authored C++ Dattorro core is now available as a native version-1 preset-graph stage with typed Room/Plate/Large modes and scene overrides; the Windows preset host and Linux JACK host use off-callback graph preparation, a 256-frame handoff, and a bounded outgoing-tail policy. The maximum drain accounts for serial Delay repeats, summed Dattorro decay/predelay (Large scales by 1.2), a quiet window, and the final ramp, while allowing a quiet reverb to retire before its full decay bound. Native graph tests verify audible no-gap handoff, exact short-bound rejection, tail retention, and zero callback allocations; `make -s test-preset-graph-runtime`, `make -s test-linux-jack-host` (7/7), `make -s test-windows-preset-host`, and `make -s test-wasapi-preset-graph-processor` (1/1) pass. The generic Android audio-boundary contract also passes 8 cases; it does not claim a Dattorro Android app/device route. On a Ryzen 9 5950X at 48 kHz stereo/128 frames, the standalone core's p95 uses 1.11–1.39% of the 2.667 ms callback budget across Room/Plate/Large, with 0/20,000 deadline misses, zero callback allocations, and 165,296 B reported state. The dry path has zero fixed latency; the default 12 ms wet predelay produces a measured first wet sample at frame 1,005 (20.938 ms). These desktop measurements are not target-device performance or parity claims. The browser/WASM picker exposes Dattorro under Reverb; its 165,004 B state is prewarmed with the other 31 lazy optional effects in 8 ms before playback. HeadlessChrome 151 Play/capture on local 48 kHz Guitar-TECHS stereo DI verified 256-frame bypass/re-enable ramps: four 128-frame blocks at each boundary remained audible, adjacent steps stayed below 0.05, and state, chain, and WASM memory did not grow during switches. Browser scene schema v4 and strict native-v2 presets now persist the supported Dattorro modes and parameters; full graph editing and external asset/controller routes remain open. A repeat 48 kHz stereo native run reports 1.08–1.19% p95 callback use while active and 1.51–3.14% after the 12-second bypass tail decay, with zero allocations or deadline misses; these are desktop processor-call measurements, not target-device guarantees. The browser reported 1.17% average DSP use, while its 1 ms worklet timer produced a 37.5% peak outlier; treat that live CPU reading as coarse. Jon Dattorro's [1997 AES paper](https://aes.org/publications/elibrary/elibrary-page/?id=10160) is the primary topology reference; ToneGrid's pinned [parameters](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Effects/Reverb/ReverbParameters.h), [core configuration](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Effects/Reverb/DattorroReverbCore.h), and [routing](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Effects/Reverb/ReverbProcessor.cpp) are separate behavior evidence. This project copies no ToneGrid implementation, code, or assets.

### ToneGrid pedal-slot crosswalk

The public `gbenselum/tonegrid-source` `main` branch was rechecked through the
GitHub API on 2026-12-24 and still resolves to
`d1c6c58d9d4c36f3e6686228d0570c43df66004e`,
the revision pinned in this crosswalk. It covers the source's pedal slots,
output-DSP families, preset/library and calibration paths, and PLAY/JAM/LEARN/
RECORD and release workflows. Coverage below distinguishes available algorithms
from their source-specific routing and persistence; it does not claim full
application parity or reuse ToneGrid code or assets.

A fresh `git ls-remote` check on 2026-12-25 returned the same `main` SHA, so the
existing crosswalk remains pinned to current `main`. This freshness check found
no upstream change that calls for another standalone effect implementation; it
does not repeat the full source audit or establish DSP, preset, routing, or sound
parity.

This is the pinned source's fixed audio/UI order, with its separate persistent IDs shown explicitly. The nine NAM rows identify separately licensed capture assets, not nine ordinary DSP algorithms; generic Multifx drive/fuzz effects do not recreate or bundle those captures. The four source-authored algorithmic banks each contain eight entries. Auto Wah, Studio Comp, Graphic EQ, and Clean Boost comparison banks are implemented. Exact source-derived comparison values and provenance are in research-state.json; they do not establish DSP or behavior parity. Source evidence: [PedalDefinitions.h](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Effects/Pedalboard/PedalDefinitions.h), [PedalPresets.h](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Effects/Pedalboard/PedalPresets.h), [GraphicEqProcessor.h](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Effects/GraphicEq/GraphicEqProcessor.h), and the pinned capture catalog and credits.

| Audio order | Persistent ID | ToneGrid slot (source engine alias) | Multifx crosswalk |
| ---: | ---: | --- | --- |
| 1 | 7 | Classic Fuzz | Generic Drive & fuzz covers a broad fuzz role; this named NAM capture remains a separate, unbundled asset. |
| 2 | 8 | Treble Boost | Project-authored Treble Booster ID 161 covers the broad role; it is not this NAM capture. |
| 3 | 9 | Auto Wah | Envelope Wah ID 8 now has eight project-authored selectable voices (Classic funk, Soft soul, Fast quack, Wide sweep, Dark vowel, Reverse funk, Single coils, and Humbuckers), with its existing Custom default preserved. Sensitivity/range/decay follow the pinned comparison data; Q, blend, heel frequency, attack, and filter behavior are project choices. Native, browser/WASM scenes and native-v2 import, and Windows preset-host changes are covered by no-gap tests. This does not claim ToneGrid DSP or sound parity. |
| 4 | 0 | Studio Comp (`COMP`) | Studio Compressor (`DYN-06`) covers a broad compressor role; exact preset and behavior parity is unverified. |
| 5 | 4 | Transparent OD (`TIMMY`) | Generic overdrive families cover broad drive use; the named capture is separate. |
| 6 | 2 | Horse OD (`CENTURA`) | Generic overdrive families cover broad drive use; the named capture is separate. |
| 7 | 1 | 808 OD (`TS9`) | Generic overdrive families cover broad drive use; the named capture is separate. |
| 8 | 10 | Blues OD | Generic overdrive families cover broad drive use; the named capture is separate. |
| 9 | 11 | Filter Dist | Generic distortion/filter families cover broad use; the named capture is separate. |
| 10 | 3 | Orange Dist (`DS-1`) | Generic distortion families cover broad use; the named capture is separate. |
| 11 | 5 | Vintage Fuzz (`BIG MUFF`) | Generic Drive & fuzz covers a broad fuzz role; the named capture is separate. |
| 12 | 12 | Graphic EQ | Guitar Graphic EQ ID 25 offers the eight documented curves as project-authored comparison presets, using the pinned seven-band centers and source-derived gain vectors. Its fixed-frequency constant-Q sections imply Q≈1.414; this does not claim ToneGrid DSP or sound parity. |
| 13 | 6 | Clean Boost (`BOOST`) | Existing Clean Boost ID 9 now offers a project-authored comparison selector for the source's unlabeled +1/+2/+3/+4/+6/+8/+10/+12 dB entries while retaining the neutral 0 dB default and continuous 0…+24 dB control. This does not claim DSP or sound parity. |

The Auto Wah voice bank reuses Envelope Wah ID 8 and adds no picker row or instrument membership. The project preserves the existing Custom values and applies named voices to its existing filter without resetting envelope/filter history. Its schema-v5 browser scenes accept and validate the new typed state; schema-v4 scenes migrate without inventing Wah settings. Native preset-graph, WASAPI adapter, and HeadlessChrome tests cover a 256-frame scene/preset transition while prerecorded guitar remains audible. See the benchmark, memory, and Float32 boundary evidence in [`LATENCY_AND_QUALITY.md`](LATENCY_AND_QUALITY.md) and the pinned source record in `research-state.json`.

### ToneGrid output-DSP crosswalk

`OutputDspParameters.h`, `OutputDspState.h`, and `OutputDspNodes.h` describe a distinct output-settings path. These rows are tracked separately from the 13 pedal slots and from the PLAY/JAM/LEARN/RECORD application workflows.

| ToneGrid DSP family | Multifx status |
| --- | --- |
| Mono PitchEngine: Off / Transpose / Octaver | Implemented as the separate pre-pedal float stage after input gating; it is not an in-chain pitch block or a tracking/sound-parity claim. |
| Modulation: Chorus / Tremolo / Phaser / Flanger | Native preset schema v6 and browser scene schema v15 store a separate default-off post-chain modulation choice with per-type normalized Rate, Depth, and Level settings. It reuses the existing processors and leaves the in-chain picker/defaults unchanged. HeadlessChrome local Guitar-TECHS tests verify 256-frame live scene and native-v4 preset changes with no silent blocks, no worklet restart, and stable prepared memory. |
| Delay | Native preset schema v6 and browser scene schema v15 store a separate default-off post-chain digital delay, initialized to 320 ms/25%/18% within 1–2,000 ms, 0–95% feedback, and 0–100% mix bounds. It uses a dedicated 2-second stereo buffer, distinct from the in-chain picker Delay, and participates in tail-aware graph switching. Browser scene schema v18 saves in-chain Standard Delay and Tone Tilt plus complete MBC state; v1–v17 scenes remain readable, and source markers preserve the older v14–v17 MBC shapes. Browser/WASM controls and native-v2 through v11 imports apply live to the existing worklet with 256-frame transitions. |
| Room / Plate / Large / Spring reverb | Broad Room/Hall/Plate/Spring roles exist. The independent Dattorro Room/Plate/Large processor has a distinct default-off post-chain route in native preset schema v6 and browser scene schema v15, alongside the existing serial preset stage. Windows WASAPI and Linux JACK use off-callback graph preparation; browser/WASM prepares the processor before playback. All use the shared Float32 path and tested 256-frame transitions. Older native and browser schemas preserve prior settings; Spring is a distinct tank route persisted in v5/v12 and retained in v13, and rejected by earlier schemas. |
| Model-attached Amp EQ | Published as an independent NAM model-attached stage, now exposed in the strict browser preset/scene importer for an explicitly loaded exact-hash model; it remains separate from the general effect-picker EQ. |
| Tone Tilt | ToneGrid's filter is a per-pedal setting applied after each NAM capture. Multifx has an independently authored Tone Tilt effect in the Equalizer row (fixed 1 kHz pivot, 0 dB neutral default, ±6 dB gain); native preset graphs and the supported browser native-v2–v12 importer persist `gain_db`; browser scene/share schema v18 preserves the serial effect value in scenes. Native preset v7 stores the per-NAM `tone_tilt_gain_db` value (0 dB default, ±6 dB); v1–v6 migrate it to 0 dB. The supported browser native-v2–v12 importer resolves base and scene overrides for the live NAM AudioWorklet, and the Windows saved-preset host exposes the same value. Each postprocessor bank uses 648 B; live setting changes reserve 1,296 B total per NAM model (648 B incremental), add no fixed latency or processing allocation, and leaves the existing serial Tone Tilt separate; physical playback remains unverified. The separate serial processor reports 128 B native state and zero fixed latency; physical audio playback remains unverified. No source-code or DSP parity is claimed. |
| ADT Stereo Spread | ToneGrid implements Stereo Spread as a separate output node. Multifx maps its independently authored ADT processor to a separate native preset v6 and browser scene schema v15 route, disabled by default and stereo-only. Local Guitar-TECHS browser/WASM tests cover native-v6 import, audible on/off output, bounded 256-frame transitions, and stable chain/WASM memory. Windows WASAPI and Linux JACK use the shared native graph; Android's Float32 boundary stub is covered, but full Android graph integration remains open. Browser CPU is unavailable under HeadlessChrome's millisecond worklet timer; native p95 is 0.36154% of the 2.667 ms desktop callback budget. The numeric settings are project-authored; no source code, DSP, or sound parity is claimed. |
| Static Amp Normalization | Published as metadata-based static gain, not compression or limiting; the browser preset/scene path stores bounded trim and enable state for the explicitly loaded NAM model. |
| Separate post-chain output-DSP path | ToneGrid keeps output processing separate from its 13 serial pedal slots. Multifx native preset v11 and browser scene schema v18 persist separate modulation, delay, Dattorro Room/Plate/Large, Spring, and Stereo Spread routes plus the complete versioned 38-field MBC state. The browser imports and shares the supported asset-free native v6–v10 output settings; model-bound NAM stages remain local and are not included in shares. Windows WASAPI and Linux JACK use the prepared tail-aware graph; Android's Float32 boundary contract is tested, but the full graph is not integrated there yet. Tone Tilt is not an output route: ToneGrid applies its per-pedal filter after each NAM capture, while Multifx now applies the per-NAM setting in the existing NAM postprocessor; its serial Tone Tilt row remains separate. Browser/WASM now applies model-attached Amp EQ and normalization without an added graph slot or audio buffer. Full saved-graph and library parity across Windows, Android, Linux, native, and browser remains open. |

The pinned source references are [`EffectsParameters.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/EffectsParameters.h), [`PitchEngine.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Effects/Pitch/PitchEngine.h), [`OutputDspParameters.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/OutputDspParameters.h), [`OutputDspState.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/OutputDspState.h), [`OutputDspNodes.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/OutputDspNodes.h), and the separate [1997 Dattorro AES paper](https://aes.org/publications/elibrary/elibrary-page/?id=10160). ToneGrid application code is AGPL-3.0-only; third-party NAM capture files keep separate licenses. Multifx copies no ToneGrid code or assets.

The complete pinned tree also contains a separate tuner engine/UI, a TONEX VST3 amp-source path with guarded amp replacement, online update checks, sanitized diagnostic reports, first-run onboarding, and preset sharing by user-sent email draft. Those components are now in the crosswalk below. The ToneGrid tuner comparison is complete; Multifx keeps its lower-memory UTL-09 design, with real guitar/chord/noise tracking still unverified. Optional VST3 remains disabled behind the published trust/build gates. No ToneGrid email addresses, remote catalog, preset/media assets, or plugin binaries are adopted.

### Source-wide adoption checklist

This inventory was checked against public `main` at `d1c6c58d9d4c36f3e6686228d0570c43df66004e` (tree `805ded65b61b76758a352598e5baf7a9a2d0cf5f`). It maps source workflows to current Multifx status; it does not claim binary, DSP, or sound parity. Source placement is explicit: Tone Tilt is per NAM pedal, Stereo Spread is a separate output node, and Mono PitchEngine is pre-pedal.

Input-profile identity remains a separate integration gap. Checked Android APIs expose an internal route ID and device-specific address parameters but do not promise a durable profile identity. Generic JACK port names and UUIDs are session/object-scoped; PipeWire serials are optional, and the JACK compatibility mapping does not expose the device object. See `docs/android-oboe-host.md` and `docs/linux-jack-host.md`; until an Android app-side mapping or PipeWire-native provider can validate a user-confirmed local key, ambiguous routes remain uncalibrated.

Public ToneGrid refs were rechecked on 2026-12-24: `main` remains at `d1c6c58d9d4c36f3e6686228d0570c43df66004e` (tree `805ded65b61b76758a352598e5baf7a9a2d0cf5f`). The `feature/bassv1` head `a148f8d77df108d98e5be14ebc354c0a29e05820` is three commits ahead and unmerged/not shipped on main; it adds Guitar/Bass mode, Bass Rack, TRI-COMP/TRI-DRIVE, three-band splitter/dynamics, preset serialization, and tests. Its [TRI-COMP source](https://github.com/gbenselum/tonegrid-source/blob/a148f8d77df108d98e5be14ebc354c0a29e05820/Source/Effects/TriComp/TriCompProcessor.h) exposes a cross-band link amount, harmonic modes, and an optional 80 Hz low-band audio high-pass. Multifx now has an independently authored 0–100% cross-band gain-reduction link and separate default-off 80 Hz, two-pole Butterworth high-pass on the processed Low-band audio in the existing Dynamics Multiband Compressor; filter changes crossfade over 8 ms, detectors are unchanged, and the control adds no buffer or fixed latency. The ToneGrid source comment calls its filter Butterworth, but the inspected code uses two cascaded one-pole sections; Multifx's filter is independently designed and does not claim ToneGrid DSP or sound parity. Multifx has independently authored Clean Dist2 and Dist3 modes per band; ToneGrid DSP and sound parity remain unverified. The Bass Rack spectrum analyzer is implemented; its macro presets and saved-preset parity remain open. The separate `feature/multiband_compressor` head `d37e80a8acfa8de8151a287241f48f205c21da70` remains one commit ahead of main. GitHub's 2026-12-24 comparison shows four added files, all documentation or mockup images; the Low-End Sculptor spec is marked draft/not implemented. Its proposed `LOW SC HPF` is an off-by-default second-order 80 Hz Butterworth filter on the Low-band detector, not program audio. That draft proposal is not a ToneGrid main feature and differs from Multifx's existing low-band audio high-pass. No control was added from this branch in the current source-parity audit. Branch-only content remains separate from pinned-main claims. The separate project-authored peak maximizer is not documented by ToneGrid TRI-COMP and is not claimed as code, DSP, or sound parity. See the [bassv1 diff](https://github.com/gbenselum/tonegrid-source/compare/d1c6c58d9d4c36f3e6686228d0570c43df66004e...a148f8d77df108d98e5be14ebc354c0a29e05820), the [Low-End Sculptor proposal](https://github.com/gbenselum/tonegrid-source/blob/feature/multiband_compressor/docs/feature-requests/lowend-sculptor/multiband-compressor-spec.md), and the [multiband-compressor diff](https://github.com/gbenselum/tonegrid-source/compare/d1c6c58d9d4c36f3e6686228d0570c43df66004e...d37e80a8acfa8de8151a287241f48f205c21da70).

The project first published a partial, independently authored three-band drive core in `include/tabletfx/effects/three_band_drive.hpp` and `src/effects/three_band_drive.cpp`; later additions are described above. That original base-rate-only result is historical: the current processor also has selectable project-authored voices, optional aligned 4x Mid/High processing, a bounded custom FIR with session-only local WAV import in the browser/WASM path, and a flat-default seven-band post-EQ with browser/WASM and Windows controls. The 23 ordinary base controls remain compatible with native preset v1, browser scene v18, and the browser's native-v11 preset/share flow. Native ThreeBandDrive stage effect version 2 additionally persists up to 512 custom FIR taps and their exact sample rate; browser schema-v11 preset copies and portable preset shares preserve the FIR after explicit local WAV attachment and save. The browser scene-share package is separate and still does not carry this FIR state. The native FIR API aligns Low, block-Mix dry, and bypass at a rounded 180 Hz group-delay reference; it does not provide full-band phase correction, and fractional-sample alignment is not implemented. Active-chain live replacement, Android app integration, and physical playback remain open. No ToneGrid code/assets or DSP/sound parity are claimed.

Public main was rechecked on 2026-12-22 and still equals the pinned `d1c6c58d9d4c36f3e6686228d0570c43df66004e` (tree `805ded65b61b76758a352598e5baf7a9a2d0cf5f`); the additional exact files listed below were read at that revision. The `feature/bassv1` and `feature/multiband_compressor` refs were last rechecked on 2026-12-24 and remain explicitly separate from shipped main behavior: `feature/bassv1` is three commits ahead and adds Guitar/Bass mode, a Bass Rack view, TRI-COMP and TRI-DRIVE, three-band splitter/dynamics code, preset serialization, and tests; `feature/multiband_compressor` is one commit ahead and adds only a draft feature request/spec and two mockup images, not an implemented compressor. Its draft proposes an off-by-default 80 Hz second-order Butterworth HPF in the Low-band detector. These branch-only snapshots are excluded from pinned-main parity claims. Separate checklist and research items track comparison and any independently authored follow-up; they are not main-branch features. See the [bassv1 diff](https://github.com/gbenselum/tonegrid-source/compare/d1c6c58d9d4c36f3e6686228d0570c43df66004e...a148f8d77df108d98e5be14ebc354c0a29e05820) and [multiband-compressor diff](https://github.com/gbenselum/tonegrid-source/compare/d1c6c58d9d4c36f3e6686228d0570c43df66004e...d37e80a8acfa8de8151a287241f48f205c21da70).

| ToneGrid area | Source behavior | Multifx status and remaining work |
| --- | --- | --- |
| PLAY pedalboard and DSP | Thirteen-slot pedalboard, named NAM capture identities, ordinary pedals, output effects, and scenes. | Multifx has an 18-stage native chain and independently implemented effect families, pre-pedal Off/Transpose/Octaver, serial Tone Tilt/ADT effects, and native preset v11 and browser scene v18 persist modulation, delay, Dattorro, Spring, separate Stereo Spread settings, and the 23 ordinary ThreeBandDrive controls. Native ThreeBandDrive stage v2 stores a rate-bound custom FIR; browser schema-v11 saved preset copies and portable preset shares preserve it after explicit local WAV attachment and save, while browser scene shares remain on their separate format. Per-NAM Tone Tilt is implemented and persisted on native NAM stages (preset v7); the browser's supported native-v2–v12 importer resolves its supported preset/scene subset live, while the serial Tone Tilt remains a separate effect. Stereo Spread remains a separate output node and route from the serial ADT effect. The supported native-v2–v12 importer applies its subset live on the existing AudioWorklet with tested 256-frame transitions. Android full-graph integration remains open, as do full browser graph editing and cross-platform preset/scene parity. |
| Reverb modes | Room, Plate, and Large share the ToneGrid Dattorro core; Spring uses a separate tank. Large changes decay, damping/cutoff, and diffusion within that core. | The independent Dattorro processor has a separate output route in native schema v6 and browser scene schema v15, alongside the separate Spring route. Older native and browser schemas preserve prior settings and reject unsupported Spring. Native runtime and HeadlessChrome tests cover typed settings, bounded tail draining, and 256-frame transitions; Windows WASAPI and Linux JACK use the prepared graph. Full browser graph editing remains open. Hall ID 29 and Room ID 28 remain separate algorithms. |
| MIDI and controller behavior | The pinned [MidiController.h](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/MidiController.h) maps Program Change to a preset slot and a CC rising edge at value ≥64 to pedal-bypass toggle; bindings are global in `midi.xml`. It does not map continuous CC values to parameters or assign controllers to scenes. | The host-neutral fixed-capacity core supports 128 preset slots, 64 pedal targets, and 64 continuous controller sources. PC and CC bindings are channel-specific; pedal CC toggles on a ≥64 rising edge, while expression targets forward all values 0–127 to saved `expression.1`–`expression.64` assignments as normalized 0–1 positions. Version-2 binding documents preserve version-1 preset/pedal reads, validate CRC/bounds, and leave the active map unchanged on error; the maximum document is 2,064 B with 3,072 B sort scratch. File reads are bounded to 2,065 B and writes use same-directory atomic replacement. The 255-event SPSC queue reports overflow; pedal toggles require a new release/press, while expression targets accept the first fresh post-overflow value. The controller object is 4,800 B, including the 1,152 B queue. MIDI parsing and value publication run outside the audio callback and add no audio workspace. Windows WinMM Learn (`u`, then source slot 1–64) and Linux JACK (`midi learn expression <0-63>`) persist global CC mappings and feed the shared graph setter; existing prepared preset/effect handoffs remain in use. Browser Web MIDI supports explicit input selection, local CC-toggle Learn, channel-specific Program Change recall, and global continuous Learn for Clean Boost and Grunt Boost gain plus `expression.1`–`expression.64` preset sources. Direct gains default to 0 dB and Learn itself does not move a parameter. Global bindings are bounded and stored separately without device IDs; expression sources route only to supported assignments in the applied preset. Assignments survive local save/reopen and are omitted from portable shares and diagnostic summaries. No per-sample DSP or audio workspace is added; browser/device event-to-sound latency is unmeasured. Arbitrary graph-parameter assignment remains open. Android MIDI integration and physical endpoint verification remain open. |
| Preset and library workflows | Local preset/library handling, sharing, and format migration. | Native preset v11 stores per-NAM Tone Tilt on NAM stages and the complete 38-field MBC state, and the v6 output modulation/delay/Dattorro/Spring/Stereo Spread settings at preset and scene level; v1–v6 migrate Tone Tilt to 0 dB and v1–v7 migrate Peak Maximize Off and v1–v8 migrate MBC Mix to 100% wet. The Windows host loads up to 16 files, can load the complete saved v11 38-field Multiband Compressor state, and its in-place editor supports Clean Boost, project-authored Grunt Boost, Standard Delay, Tone Tilt, and serial Dattorro Reverb modes; the separate output routes run through the prepared graph. The Linux JACK CLI loads supported saved preset graphs including the full v11 MBC state before activation, lists/selects an initial scene, and accepts base/scene/stage-bypass plus live MBC profile commands. Its offline `--mbc-profile STAGE-ID PROFILE-ID --save-as PATH` route writes a sibling preset, can target a selected scene, preserves the source and relative assets, and exits before JACK startup; live server/device routing remains untested. Stage bypass, supported numeric parameter edits including Tone Tilt gain, and reordering preserve base/scene state and commit only after the graph handoff succeeds; accepted Windows edits can be saved to a separate versioned file with `--save-as` and `w`. Browser scene schema v18 persists the enabled mask, supported effect parameters including Standard Delay and Tone Tilt, complete 38-field MBC state for current overrides, and separate output modulation/delay/Dattorro/Spring/Stereo Spread routes across eight slots; older v1–v17 scenes remain readable with their versioned migrations. The strict native-v2–v12 importer applies its supported subset live, and the native-v6 Spread import/share regression passes on local guitar. The v1 local scene-share package wraps schema-v18 settings with an exact effect-slot dependency map and built-in parameter references; preview and explicit review are required, scene titles are screened for private text, and import checks compatibility before passing canonical settings to the existing validator. It includes no external assets and adds no DSP callback work. The browser-local IndexedDB library stores up to 16 validated browser-supported native v2–v12 presets, capped at 1 MiB each, with explicit review and Apply; v11 complete MBC values, v7 model-bound Tone Tilt values, and exact model hashes survive local save/reopen while model bytes remain a separately stored opt-in attachment. A separate opt-in local attachment stores up to nine user-supplied NAM files (16 MiB each / 64 MiB total) by exact SHA-256, with no original filename/path and no model bytes in preset or share JSON. Restore is explicit, requires guitar audio and stopped playback, and starts the model bypassed. The attachment workflow adds no DSP callback work, audio buffers, or PCM conversions. This HeadlessChrome 151 run stores and restores the 665,758 B local A2 model in 46.915/64.575 ms wall time, including browser control, IndexedDB/hash work, and model loading rather than DSP callback time; peak temporary JavaScript heap/RSS remains unmeasured. Browser per-callback Spread CPU is unavailable with the HeadlessChrome millisecond worklet timer, so this is not reported as 0%. Browser Save now captures validated post-import base and active-scene edits into a new local copy without changing the source; exact-hash references and provenance stay intact, and model bytes remain opt-in. Full graph editing, cross-pass stage ordering, arbitrary stage parameters, controller assignments beyond the two gain targets, live NAM model replacement, and native Windows/Android/Linux library parity remain open. |
| Cabinet IR recommendations and lock | ToneGrid keeps Cabinet selection, exact model/IR hashes, and automatic-change lock state with its NAM workflow. | Native `CabinetIrRecommendationStore` holds up to 64 exact lowercase NAM SHA-256 to Cabinet IR SHA-256 mappings and a lock in an 8,208 B fixed object. Atomic JSON is bounded to 16 KiB; 64 entries serialize to 12,595 B. Windows and Linux hosts now persist per-user mappings and lock state, and apply exact-hash matches from a fresh complete Cabinet scan during startup, NAM, preset, scene, and MIDI Program Change transitions. Windows `c` remembers the current pair and `l` toggles the lock; Linux accepts `cabinet remember <NAM-STAGE-ID>` and `cabinet lock on|off`. Manual Cabinet selection remains available while locked. Each matched IR is attached to the candidate before one existing prepared graph handoff; failure keeps the active graph unchanged. The control path adds 0% callback DSP, no audio buffer, endpoint/inter-effect conversion, or latency. Graphical picker/state flows, Android app integration, and physical Windows/Linux playback/listening remain open. |
| Per-slot user NAM pedal library | The pinned [UserPedalLibrary.h](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/UserPedalLibrary.h) provides a personal library of NAM pedal captures, content-hash identity, 48 kHz mono validation, calibration/provenance sidecars, asynchronous index refresh, atomic pack import, and safe handling of changed, missing, or deleted captures. | Multifx has a native content-addressed NAM library with nine slot directories, 32 MiB per-model, 128 published-or-staged entries, and 512 MiB across models, sidecars, and staged bytes. Off-callback import/refresh/resolve enforce explicit 48 kHz and the supported mono A2 runtime, keep bounded label/provenance metadata, and recheck exact model hashes; native and MinGW tests pass with 0% DSP callback work. A per-library OS lock serializes cooperating imports; contention, unsafe lock paths, and unknown entries fail closed. Concurrent direct filesystem edits remain outside that lock. Native inspection classifies embedded dBu metadata as Missing, Partial, Complete, or Invalid; the ±60 dBu automatic-calibration bound is project policy, invalid levels stay neutral, and machine-local interface profiles remain outside model sidecars. A separate native pack API imports, scans, and resolves content-addressed multi-model packs. Pack members require explicit 48 kHz and the supported mono A2 runtime, and the whole pack appears only after one no-replace directory rename. Packs share the 128-entry/512 MiB library quota, including staged bytes; corrupt members hide the full pack. Native Windows/Linux host CLIs now list packs and Save As exact-hash members into existing NAM stages; a native graphical picker is still absent. A Linux local-A2 control-path benchmark is recorded in IMPLEMENTATION_CHECKLIST.md. The browser independently imports bounded packs transactionally into IndexedDB (up to nine unique models / 64 MiB, exact SHA-256, explicit 48 kHz and recognized-architecture validation) and can explicitly load a selected stored model stopped and bypassed. Browser pack tests cover rollback, quota, deduplication, reference cleanup, reload, and no network/device/audio startup; import adds 0% audio-callback DSP and no audio buffer or endpoint conversion. Browser exact-hash copy assignment is implemented in the browser preset library; Windows/Linux CLI assignment also exists. Android app support, graphical library parity, model-attached calibration editing, live model replacement, and broader NAM coverage remain open. No ToneGrid code or capture assets were copied. |
| Exact-hash NAM metadata editing | ToneGrid’s pinned `UserPedalLibrary` keeps per-slot capture identity and sidecar metadata; embedded input/output dBu remains NAM document metadata. | The native library now has synchronous and asynchronous control-thread APIs to edit a user-owned label and declared origin/license/attribution for an exact slot and whole-file SHA-256. The API rechecks model bytes and the sidecar under the library lock, validates a staged sidecar, and atomically replaces only `metadata.json`; stale/missing models and invalid inputs preserve the previous metadata. It does not edit embedded calibration values or model bytes and does not verify a license claim. Focused native tests pass and a MinGW target builds the complete NAM library test executable. Windows/Linux now expose offline `--update-nam-model-metadata` and `--nam-edit-metadata` commands by exact slot/hash. They update only user sidecar label/provenance; an empty provenance field clears that declaration. Linux 4/4 library CLI tests and the Windows MinGW/Wine smoke pass. Native graphical selection, Android, model-attached calibration editing, and physical checks remain open. |
| Native Cabinet IR library scan | The pinned [CabinetFolders.h](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Content/Cabinets/CabinetFolders.h) and [CabinetBrowser.h](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Content/Cabinets/CabinetBrowser.h) show user/factory collections, indexing, refresh, and preset association as work separate from realtime DSP. | Multifx has a project-authored native user/factory WAV scanner with limits of 8 directory levels, 16,384 entries, 4,096 WAV files, 128 accepted assets, 512 MiB aggregate WAV data, and 16 MiB per file. It hashes the exact decoded bytes with SHA-256, records validated audio metadata and deterministic snapshots, and reads optional `.provenance` sidecars (4 KiB total; 512-byte UTF-8 fields) as unknown/partial/complete without inferring licenses. A bounded versioned JSON index persists metadata and marks cached entries stale until a fresh off-callback scan verifies current bytes; failed scans/writes preserve the last-good state. A selected item from a fresh scan can be copied under the preset asset root as `cabinet-ir/<sha256>.wav` and attached transactionally to exactly one existing Cabinet IR slot. The helper updates the base and every scene override reference together, preserves other stage/scene settings, and rejects missing or ambiguous slots, invalid `ir` parameters, stale snapshots, changed bytes, ID collisions, and asset-capacity exhaustion without changing the document. Preset JSON round-trip and prepared-graph playback use the same exact-hash reference. This adds 0% audio-callback DSP, effect state, audio buffers, or fixed latency; file hashing and packaging stay on the control thread. The scanner/index/package and attachment API are covered by native tests and a Windows MinGW compile. The browser now supports local exact NAM SHA-256 recommendations, lock/bypass persistence, and selection/restore. Browser-local recommendations, lock/bypass, Windows WASAPI, and Linux JACK command-line list/startup-selection/live-switch routes are implemented. Native and desktop graphical picker/state flows, Android app integration, asset-bearing live-host playback and physical listening remain open. The Linux prerecorded-Guitar-TECHS Cabinet handoff retains its named scene and reports 492,192 B settled, 963,020 B prepared overlap, and 492,644 B after reclaim. Three Linux Release runs with generated local IRs measured callback wall-time p95 at 0.021-0.038% of the 2.667 ms budget bypassed, 2.312-2.673% active, and 4.332-5.615% during prepared overlap; active-minus-bypass was 2.274-2.650 percentage points. All three runs had zero callback allocations and deadline misses; repeated handoffs stayed finite/audible with a maximum adjacent-sample step of 0.11088387. These wall-clock ranges include scheduling and are host-specific, not direct portable DSP CPU. Recommendation lookup adds 0% callback DSP. No ToneGrid code or assets were copied. |
| NAM and cabinet library | NAM A2 Fast processing and named model/cabinet collections. | A bounded user-supplied NAM runtime, in-memory loader, inspector, model-attached output processing, Windows launch-time route, and Windows/Linux JACK saved-preset graph routes exist. Both saved-preset hosts resolve models under each preset's canonical asset root; the shared runtime confines paths and verifies SHA-256. Browser/WASM loads an explicit local file (16 MiB cap) into the production AudioWorklet for supported A2 shapes, checks the model/hash/rate, displays exact-file SHA-256, and starts bypassed. The browser-local preset library offers a separate opt-in IndexedDB NAM attachment (up to nine unique user-supplied models / 64 MiB total, 16 MiB per model): it stores bytes by exact SHA-256, keeps only hash/size metadata with the local preset, and excludes original filenames/paths from storage and portable preset/share JSON. Restore re-verifies the hash and requires a selected guitar file and stopped playback; the loaded model starts bypassed. Loading/replacement requires stopped playback; live enable/bypass uses a 256-frame transition and keeps model state warm, so bypass continues to use normal inference CPU. A repeated HeadlessChrome 151 main-thread test for the production NAM C API (48 kHz stereo / 128 frames; 2.667 ms budget) reports 0.580 ms p50 (21.75%), 1.005 ms p95 (37.69%), and 5.940 ms max (222.75%); this max exceeds one block budget, and the test does not prove AudioWorklet scheduling deadlines. The AudioWorklet's 1 ms fallback gives coarse per-block values, so it also does not establish deadline safety. The model memory lower bound is 57,892 B, chain memory rises 57,908 B, WASM memory remains 120,848,384 B, and no additional chain-sized audio buffer is allocated. The attachment workflow adds 0% DSP callback load, no audio buffers, and no PCM conversions. A HeadlessChrome 151 run stores and restores the 665,758 B local A2 model in 46.915/64.575 ms wall time, including control, IndexedDB/hash work, and model loading; peak temporary JavaScript heap/RSS remains unmeasured. Native storage now has nine bounded content-addressed slots; a native API rechecks a fresh model and transactionally binds exact bytes to an explicit saved NAM stage and its scene references. It adds no callback DSP, buffer, conversion, or fixed latency and uses the existing prepared graph handoff. Browser-local packs store up to nine unique model blobs / 64 MiB under exact hashes and are inspected off callback before one IndexedDB transaction; files and portable preset shares remain separate, and import adds 0% callback DSP, no audio buffer, and no endpoint conversion. The browser regression verifies rollback, quota, deduplication, reference-aware deletion, reload, and explicit load. Browser supports exact-hash copy assignment for one final NAM stage, and Windows/Linux CLI assignment is also available. Full cross-host graph/scene support, per-user calibration/provenance sidecars, live model replacement, and graphical library parity including Android remain open. Windows asset-bearing Save As is restricted to the current root until an asset-copy flow exists. Generic IR paths are separate; no ToneGrid captures, Factory NAM/WAV files, or IR library are bundled. |
| Calibration and device rate | Input calibration/compensation and device-boundary rate adaptation. | Per-model NAM compensation persists in native v3 stage and scene values, and the Windows preset host can edit and save them. Windows saved-preset WASAPI can also load a machine-local calibration profile and match it to the actual opened capture endpoint plus channel 0; unmatched or unavailable identity stays neutral, and the opaque endpoint ID is not logged. Recorded-reference profile creation is now available in the Windows and Linux preset hosts; live measurement, Android profile creation, and durable Android/Linux identity remain open. WASAPI and Linux JACK keep a fixed 48 kHz graph and adapt mismatched device rates only at capture/input and final render/output boundaries; Linux JACK supports 8–192 kHz and bypasses conversion at 48 kHz. Linux has a prepared-preset-graph callback bridge and a live CLI with preset loading, initial scene selection, and stdin base/scene/bypass controls; real JACK/PipeWire server/device routing remains untested. Android has a portable Oboe callback boundary, but app/SDK/device integration remains open. |
| Global input stage and output peak | The pinned [`InputStage.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/InputStage.h) has input gain −12…+12 dB (0 default, 20 ms smoothing), gate Off by default, and threshold −80…−20 dB (−62 default). It measures peak after gain and before gating; its envelope detector uses 2 ms attack / 20 ms release, a 30 ms hold, a close threshold 6 dB below opening, and 80 ms gate release. [`OutputPeak.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/OutputPeak.h) atomically retains the maximum final-output peak across channels until consumed/reset; its documented route includes tuner mute and recorder playback and does not add gain or limiting. | The shared native preset graph now exposes user-global pre-chain input and post-chain output dB controls, independent of preset/scene replacement: 0 dB defaults, project range −24…+12 dB, and 10 ms smoothing. This is a project utility range, not ToneGrid InputStage parity. The Linux/JACK runtime and Windows WASAPI wrapper can call the API; Linux/JACK exposes user-global gain, gate, and held-meter commands, and Windows/WASAPI exposes startup gain/gate options, a gate toggle, and consumed input/final-output peak readings. Both native hosts persist settings in an OS-local global-audio.json file. Browser controls persist separately from effect scenes and measure after tuner mute and the complete output route. Android app integration remains open. The gate adds no callback allocation or sample workspace; the route adds no per-effect conversion or fixed latency. Across four Ryzen 9 5950X Linux Release repetitions with local Guitar-TECHS DI at 48 kHz stereo/128 frames, the empty-graph gain-only p95 ranged 0.002625–0.0045% at unity and 0.0172875–0.036% at input −6/output +6 dB (+0.0146625–0.0315 percentage points), with 0/20,000 wall-time misses each. Across five repetitions, the 13-stage whole-route p95 ranged 2.68133–4.78061% at unity and 2.94195–4.51624% with gains; its latest run had 2 and 1 callbacks over the 2.667 ms wall-time budget respectively, consistent with occasional scheduler delay rather than measured audio underruns. Gain changes alter effect workload, so the full-route difference is not the marginal gain-only cost. The global controls and final-output meters are implemented in browser, Linux/JACK, and Windows/WASAPI; Android app integration and physical endpoint/listening checks remain open. The local portable WASAPI test (Linux Release, 48 kHz stereo/128 frames) measured empty-graph p95 at 0.022125% gate-off and 0.037875% gate-on, a +0.01575 percentage-point difference with zero misses; this is not physical Windows timing. HeadlessChrome 151 covers local Guitar-TECHS gate/tuner/meter behavior, but browser DSP CPU is unmeasured. |
| RECORD | [AudioTimeline.h](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Core/AudioTimeline.h), [RecordSession.h](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Modules/Record/Model/RecordSession.h), and [RecordView.h](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Modules/Record/UI/RecordView.h): timeline takes, editing, session/tone snapshots, offline render and exports. | The browser records a bounded, frame-aligned dry-DI and processed-output WAV pair from one AudioWorklet clock and worker; both tracks share the same overflow cut. A sample-accurate half-open frame range can be exported from both WAVs while preserving the full takes. Browser session-document v2 also provides a dedicated backing lane and an offline mixer for up to two guitar lanes plus backing audio. The local IndexedDB API persists validated session documents, paired take files/tone snapshots, and referenced backing WAVs; `saveIfUnchanged` atomically rejects stale writes. The standalone `web/session_project_editor.html` validates one four-file take bundle, creates a project on Guitar 1, lists/reopens projects, and autosaves half-open frame-range erases on Guitar 1, Guitar 2, or an attached v2 backing lane. The standalone editor draws attached PCM16 waveforms in bounded 16,384-frame chunks and supports anchored zoom, bounded pan/fit, half-open pointer selection, and numeric frame entry; the main paired recorder now pre-arms a project/lane and captures file or microphone input; take save/attach remains an explicit post-stop action. Prepare WAV export renders the selected half-open range from every non-empty guitar and backing lane with stored gain/mute settings as a downloadable stereo PCM16 WAV; it uses 4,096-frame blocks, at most 65,536 B transient workspace, and a five-minute limit. Export runs offline and adds 0% callback DSP, 0 B callback audio memory, and no endpoint conversion. The initial five-minute benchmark measured 764.731 ms render wall / 841.704 ms process CPU and 271,864 KiB peak RSS; three repeat runs measured 747.033 ms median wall (695.981–779.230), 815.776 ms median process CPU (770.191–846.244), and 271,056 KiB median peak RSS (270,796–272,312). All used Linux Node v24.18 synthetic PCM16; browser-managed output Blob peak remains unmeasured. Stale edits require reload and are not merged. `make -s test-session-project-editor` passes 5 waveform and 5 editor checks, `make -s web-test-session-project-editor` passes 48/48 real-IndexedDB/browser checks, and session edit/document/backing/mix/render/store suites pass 10/7+11/6/5/6. The editor adds 0% callback DSP, 0 B callback audio memory, and 0 endpoint conversions. Full tone-graph reconstruction, simultaneous multitrack capture, broader formats, Windows/Android/Linux session workflows, and actual OS file-picker/device testing remain open. |
| JAM and LEARN | JAM scale/key fretboard guide and the wider JAM backing-track and LEARN lesson workflows. | The independently authored JAM guide includes a browser-local player for user-selected files, with user-entered style/key/scale/BPM metadata, filters, independent volume, whole-track loop, A/B repeat, and an explicit key/scale suggestion action. A bounded version-1 JSON catalogue persists only user-authored metadata (2,000 entries and 512 KiB maximum); import merges by stable ID, export excludes audio, and file attachment remains an explicit local selection. HTTPS references are inert text. The catalogue shows at most 100 rows at once and supports local search/pagination. It does not upload audio, analyze track key, transpose, time-stretch, fetch remote audio/catalogues, or copy ToneGrid catalog/media. HeadlessChrome verifies local WAV playback, filtering, suggestions, loops, cleanup, safe rendering, import/export, explicit attachment, bounds, pagination, zero fetches, zero AudioContext creation, and zero guitar-DSP callback/buffer changes. Browser decoder and physical output costs are not benchmarked. LEARN has a bounded browser-local notebook for user-entered song/artist, optional external lesson URL, parts/timestamps, notes, progress/favorites, and preset labels, with search and validated import/export/delete. HTTP(S) links open only after an explicit click; import never opens links. There is no licensed lesson/video/ToneBank content, account, or network sync. Manual phone/tablet and screen-reader checks remain open. ToneGrid Manual v1.1.62 is a behavior reference; no ToneGrid content is copied or redistributed. This does not claim full product or content parity. |
| Tuner | YIN pitch analysis consumes a fixed FIFO on a worker thread; the popup displays a smoothed note/cents gauge, assumes A4=440 Hz, and opens with app output muted. It asks the player to play one string. | Multifx UTL-09 keeps fixed-storage YIN-style analysis in bounded audio-block work, supports A4 400–480 Hz and passthrough, and offers an optional 10 ms mute ramp after the limiter. The exact synthetic 50 Hz lower boundary is tested. It uses 10,400 B and prior Linux Release runs measured p95 0.436–0.501% and max 0.863–0.941% of a 2.667 ms callback. No worker queue, thread, or audio buffer is added. Neither implementation has verified chord/noisy-guitar accuracy; keep those hardware/listening checks open. No ToneGrid code is copied. |
| TONEX amp source and replacement | A known-path/name-filtered stereo TONEX VST3 source plus state rollback and graph replacement that retains the previous amp on failure. | The app-specific VST3 path is not implemented; VST3 hosting remains optional and disabled behind the SDK, supported compiler, trust, crash-recovery, and resource-limit gates below. No TONEX plugin is bundled or automatically downloaded. |
| Online updates and ToneBank | Periodic app-version and remote ToneBank checks, with bounded response sizes and version/library compatibility checks. | No online updater or ToneBank client is enabled. Any future version notice or user-requested bank import needs an independently reviewed trust/integrity flow, explicit user control, privacy/retention decisions, and content-license checks; do not mirror or bundle ToneBank data. |
| Diagnostics, onboarding, and preset sharing | A first-run audio/calibration guide; a redacted diagnostic email draft/copy flow; and a preset-suggestion email draft containing rig settings and capture references, not capture binaries. | The browser has a first-run local-audio guide with keyboard focus handling and an explicit local “Don’t show this again” preference; it does not change audio/device state or add DSP callback work. DAT-06 browser diagnostics produce a versioned JSON preview and require explicit review and download. Device, effect, and validated browser-supported native v2–v12 preset summaries are opt-in and off by default. Preset summaries omit raw names/IDs, assets/controllers, paths, and arbitrary text; the summary is capped at 32 KiB, while reports cap effect controls at 128 and the whole file at 64 KiB. Reports use coarse OS/browser/audio-runtime fields, redact secrets/private paths, exclude calibration, recordings, model bytes, and full user-agent/device IDs, and never send network or request device access (0% DSP callback load). Automated HeadlessChrome tests cover consent, redaction, summary validation, size limits, invalidation, reviewed download, and audio/network isolation. Linux JACK preset sessions now accept an explicit `diagnostics` control command that prints bounded local JSON from the control thread. It includes sample rate, buffer, channel count, configured stage count, graph/workspace/callback memory, xruns, callback status, routing status, pending-switch status, and JACK's server-wide CPU load (all JACK clients, not the Multifx graph alone); it omits client/port/preset/scene/stage names and IDs and does no audio-callback work. `make -s test-linux-jack-host` covers command parsing and report privacy/bounds; an interactive JACK-server report has not been exercised. Windows WASAPI reports now use an explicit F12-triggered, bounded numeric-only snapshot in the live host; Android app integration remains open. Local scene sharing now uses a separately versioned, reviewed JSON package and a dependency-checked import; it does not send email or copy ToneGrid branding/recipient data. Reviewed portable preset-share v1 preserves the asset/controller-free browser-supported native v2–v12 subset in the browser and offline Windows/Linux host commands. Native import/export validates effect dependencies, sanitizes preset/stage/scene names and IDs, caps files at 1 MiB, rejects unsupported effects/assets/controllers, and runs without opening an audio endpoint. These control-path commands add 0% callback DSP, 0 B callback audio memory, and no endpoint/inter-effect conversions. NAM stages, per-NAM Tone Tilt, external assets, and controller assignments remain local-only; Android app-side integration and full graphical preset-library parity remain open. |
| MP3 session export | [`Mp3Encoder.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Core/Mp3Encoder.h) runs a separately supplied LAME executable as a child process, requests constant 256 kbit/s, encodes an existing WAV into a temporary sibling, checks the result with an audio reader, handles cancellation, and atomically publishes only a valid output. The pinned implementation does not bundle the encoder. | The optional native offline route is `make export-mp3 MP3_INPUT=... MP3_OUTPUT=... MP3_ENCODER=...`. It accepts an existing mono/stereo PCM16 WAV up to five minutes and 64 MiB, requires an absolute user-selected executable path (a `.exe` on Windows), uses `shell=False`, requests CBR 256 kbit/s, validates a complete MP3 frame stream, and publishes beside the destination without replacing an existing file. Encoder errors, cancellation, and invalid output preserve the WAV and clean staging files. `make -s test-mp3-export` passes eight tests including paths with spaces and the Windows no-hardlink fallback route. The Linux run passed; native Windows execution remains a manual smoke check. No encoder is fetched or bundled. Export runs after rendering and adds 0% callback DSP, 0 B callback audio storage, and no endpoint conversion; encoder process CPU and Windows runtime behavior are not measured here. |
| Backing-video reference and sync | Pinned [`VideoContent.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Shared/Media/VideoContent.h), [`VideoPlayer.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Shared/Media/VideoPlayer.h), [`YouTubeReference.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Modules/Record/YouTube/YouTubeReference.h), and [`YouTubeBridgeScript.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Modules/Record/YouTube/YouTubeBridgeScript.h) validate HTTPS YouTube hostnames, embed a user-supplied video URL, report position/state, and coordinate play, pause, seek, fullscreen, and drift correction. The bridge requests correction after three observations beyond 150 ms, with a 2 s cooldown. This is remote playback, not local media download. | YouTube embedding and sync are explicitly deferred. The current YouTube Developer Policies require an API client to look up each embedded video's Made-for-Kids status before embedding, then apply the required child-privacy behavior. The documented public `videos.list` lookup requires credentials for an API Project; the embedded player also shares basic data with YouTube when loaded. This repository has no Multifx-owned YouTube API Project/credential, privacy-policy acceptance flow, or Made-for-Kids handling. It therefore adds no YouTube iframe, API request, URL persistence, or remote media behavior. Existing local backing WAV storage and offline mixing remain audio-only and unchanged. Reconsider only after project-owned credentials, user-facing privacy/terms and consent handling, Made-for-Kids lookup/response rules, and the current YouTube API requirements are in place. See [YouTube Developer Policies](https://developers.google.com/youtube/terms/developer-policies), the [Made-for-Kids status guide](https://developers.google.com/youtube/data/guides/made_for_kids_status), and [`videos.list`](https://developers.google.com/youtube/data/reference/rest/v3/videos/list). |
| Localization packs | Pinned [`Language.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Shared/Localization/Language.h), [`Language.cpp`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Shared/Localization/Language.cpp), and [`LanguageUI.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Shared/Localization/LanguageUI.h) load shipped JSON packs plus editable user overrides, persist locale selection, fall back to the system language, and retain the last valid pack after a malformed edit. Locale IDs are bounded ASCII alphanumeric/hyphen values and pack names have a length limit. UI bindings cover labels, buttons, tooltips, placeholders, and menu items without triggering edit/audio callbacks. | Multifx ships project-authored English and Indonesian JSON packs for setup, the top bar, audio-file/playback controls, processor search/categories, signal controls, scenes, pedal skins, the local preset/NAM library, and static MIDI controls. It now localizes 83 visible descriptor-backed effect parameter labels and supported choice labels, scene and recording/import/apply statuses, and the standalone session editor's labels, validation/status text, and accessibility names. Locale changes update UI text on the main thread while preserving effect values, audio state, project identity, edit ranges, and saved session data. Imports remain bounded to 16 KiB each and 64 KiB total; up to eight user packs are supported, missing user messages fall back to English, and rejected imports retain the last valid pack. `make -s test-localization` passes 16 unit tests; `make -s web-test-onboarding` passes HeadlessChrome parameter, status, and locale-switch checks; `make -s test-session-project-editor` passes 7 editor and 5 waveform tests; `make -s web-test-session-project-editor` passes 54 browser checks. These UI changes add 0% callback DSP, 0 B callback audio memory, no endpoint conversion, and no effect latency. Post-chain output controls, Prime Rig Width, static Advanced Block Edit controls, and the NAM model panel including live model status are localized in both packs. The browser also localizes the audio source and playback controls with known status states, all 17 Advanced Block Edit target categories, and preset import/share/library help. Share status follows live locale changes. Locale switches preserve input nodes, selections, current parameter values, and generated share JSON. Native/platform localization remains separate. No ToneGrid code, translation strings, or assets are copied. |
| User pedal skins | [`PedalAssetSkin.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Modules/Play/UI/PedalAssetSkin.h) maps skin metadata and control/LED rectangles to a resizable pedal face. [`PedalSkinFiles.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Modules/Play/UI/PedalSkinFiles.h) searches configured user and bundled folders, checks PNG dimensions, and falls back when a file is missing or invalid. The pinned source contains bundled/generated skin assets with separate provenance. | The browser UI accepts user-selected PNGs and stores up to 16 skins / 8 MiB in IndexedDB (1 MiB per file, 512 × 512 pixels per image). A browser-local editor saves a normalized faceplate rectangle, up to 12 control centers/diameters, and an LED position/diameter beside each skin; a preview and small effect-row thumbnail draw that geometry over the user image. Geometry fields must be finite, in range, and fit their faceplate; legacy skin records without geometry use the safe default. Applying a valid layout does not require re-uploading the PNG, while invalid image or geometry replacements leave the last-good skin in place. Stable effect IDs still select the matching categorized effect row; its background and thumbnail use the user image. Decorative markers are not mapped to effect parameters and do not alter presets or DSP. Explicit removal restores the ordinary CSS row. The maximum decoded pixel payload remains 16 MiB across 16 skins, before browser overhead. `make -s test-pedal-skins web-test-pedal-skins` passes six Node tests and the HeadlessChrome real-IndexedDB import/edit/reload/reject/clear flow with zero AudioContext or audio-node creation and no nonlocal asset requests. This UI-only route adds 0% callback DSP, 0 B callback audio memory, no endpoint conversion, and no effect latency. Bundled artwork, native host UI, and human visual/accessibility review remain outside this browser slice. |
| Audio Insert seam | [`AudioInsert.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Core/AudioInsert.h) is a small host-facing contract with enabled state, device-start/stop notifications, and input/output buffer callbacks. Its comment places insertion at the device boundary before input trim and after guitar DSP; the interface alone does not establish a complete plugin host or security boundary. | **Explicitly deferred.** Multifx has no VST3 SDK, plugin bridge, or plugin-host build target, and its existing host paths do not provide process isolation or plugin crash recovery. A future insert must pass the documented supported-compiler/license gates, explicit trust and consent, bounded CPU/memory, crash isolation, realtime callback tests, and no-gap transition tests. A worker-process IPC route may add latency/jitter that must be measured; it cannot be presumed callback-safe. Any implementation must pass the shared Float32 stream and retain one endpoint conversion, with plugin setup/state restore off callback. Do not copy the AGPL interface implementation. |
| Build, installer, signing and publication operations | The pinned source repository includes [BUILDING.md](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/BUILDING.md), [Windows installer notes](https://github.com/gbenselum/tonegrid-source/tree/d1c6c58d9d4c36f3e6686228d0570c43df66004e/installer/windows), [PREPARATION-VALIDATION.md](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/PREPARATION-VALIDATION.md), [CODE_SIGNING_POLICY.md](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/CODE_SIGNING_POLICY.md), [SECURITY.md](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/SECURITY.md), and third-party license/source manifests ([index](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/THIRD-PARTY-LICENSE-INDEX.json), [preparation](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/SOURCE-PREPARATION.json), [publication status](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/PUBLICATION-STATUS.json)). | These are repository release practices, not pedalboard features. Multifx retains its own build, license, security, and release policies; do not import ToneGrid installer/signing configuration, release metadata, or `.github` workflows. GitHub Actions changes remain out of scope. |
| VST3 and TONE3000 | Optional plugin hosting and a remote model-library path. | The read-only audit is complete; neither integration is enabled. SDK/runtime trust, licensing, user consent, creator rights, branding, and retention gates remain open below. |

### Browser recording-start tone snapshot apply

New browser recordings include the rig order, all five drive settings,
Mono Guitar Synth (including FM and the arpeggiator), Bass Attack Softener
and Pick Burst in the tone JSON. Import leaves the live rig alone until
you choose **Apply supported start tone**. Earlier snapshots lack some
of these settings. Update older readers before importing new bundles
because strict readers may reject the added `rig_order` and `drives`
fields. This describes the starting scene only. Later knob movements
are audible in the processed WAV.

An imported four-file take bundle can expose **Apply supported start tone** only
when its recording-start sidecar validates against the exact current browser
effect-catalog ID, version, slot count, scene schema, and strict supported-field
allowlist. Applying requires an explicit click and reuses the existing scene
transition path. A mismatch leaves the active route unchanged; compatible apply
does not restore NAM/Cabinet assets, interface calibration, or controller
bindings and does not promise a full re-render of the take. HeadlessChrome 151
on local Guitar-TECHS stereo DI verifies the same Worklet stays active and
capture continues; recorded RMS changes from 0.194666 to 0.041494 after apply.
No DSP stage, WASM bytes, or PCM conversions are added inside the effect chain.
The apply button and its static restore-limits hint have project-authored
English and Indonesian translations, verified by `make -s web-test-onboarding`.
Dynamic recording/apply status messages remain in the broader localization work.

### Importing a browser language pack

Use **Audio setup & language** in the top bar to select English or Indonesian,
or import a project-authored JSON pack. A user pack may contain any subset of
the currently bound keys; missing messages use English. Custom locale IDs cannot
replace `en` or `id`. The importer stores validated packs only in this browser.
It does not load a URL or contact a translation service.

```json
{
  "version": 1,
  "locale": "fr",
  "name": "Français",
  "messages": {
    "app.openAudioSetup": "Configuration audio et langue",
    "onboarding.title": "Essayez un effet sur un enregistrement de guitare"
  }
}
```

Each file is limited to 16 KiB, the browser stores at most eight user packs and
64 KiB total, locale names are limited to 48 characters, and message text is
limited to 320 characters per key. Unknown keys and malformed JSON are rejected.
The current translation surface covers the setup guide, its top-bar entry, the
file chooser, and the processed-playback button; other processor and preset UI
strings remain English while their bindings are added and verified.

### Cabinet library and NAM A2 quality gaps

The pinned ToneGrid cabinet path is a separate, content-addressed library and
selection workflow, not just an IR decoder. `CabinetProcessor.h` validates
WAVs off the audio callback (up to 16 MiB, mono/stereo, 8–192 kHz, and two
seconds), rejects non-finite or silent responses, and normalizes response
energy over 80–8,000 Hz. `CabinetState.h` binds a safe relative file path to
SHA-256 and stores lock/bypass state; `CabinetFolders.h` and `CabinetBrowser.h`
scan the user/factory libraries, validate provenance metadata, and support
refresh, capture recommendations, and fail-closed handling for changed or
missing files. Cabinet-head capture handling also has a separate output
bypass preference. These are source behaviors, not instructions to ingest
ToneGrid cabinet assets.

Multifx's Cabinet IR picker ID 100 now has two distinct import contracts. The
XR1 compatibility loader still accepts only mono PCM24 at 48 kHz with exactly
2,048 frames. A separate project-authored browser/WASM WAV import and native
library-loader API accept mono/stereo PCM16, PCM24, PCM32, or IEEE Float32 at
8–192 kHz, up to two seconds and 16 MiB encoded; they reject non-finite,
out-of-bound, or silent audio and normalize mean response energy over
80–8,000 Hz. Preparation and resampling happen before audio processing, a
failed replacement preserves the prior response, and the browser displays the
source file's SHA-256. The shared direct-head/nonuniform convolver adds zero
algorithmic latency and continues through the existing Float32 chain. The
browser now also has a separate opt-in IndexedDB library, bounded to 16 IRs,
64 MiB total, and 16 MiB per file. It stores the original bytes under whole-file
SHA-256, a sanitized basename, WAV metadata, and an optional user-entered
source/license note; it stores no filesystem path. Duplicate imports preserve
the original entry metadata, refresh verifies both the hash and WAV shape, and
corrupt assets fail closed. The selected hash is saved for browser reload. A
storage test verifies exact bytes and a restore request after a real reload; a
production browser test loads the selected hash and plays local Guitar-TECHS
audio, confirms bypass is unchanged, and confirms that replacement during
playback is rejected without stopping playback or changing the active IR.
Loading a different IR still requires playback to be stopped; this does not
claim a gapless live IR replacement. The browser library adds no DSP operation,
callback state or buffer, format conversion, or algorithmic latency. It remains
separate from preset asset references. The native user/factory scanner,
persistent metadata index, safe relative paths and symlink checks, exact-hash
preset packaging/association, and Windows/Linux CLI listing and startup
selection are implemented. The native library is not a graphical cross-host
workflow. The generated-WAV benchmark `make -s bench-cabinet-ir-library`
measures these control paths off the audio callback. On one Linux Ryzen 9
5950X Release host, warm-cache average scan/hash/decode time for 1/8/32/128
entries at 256 KiB each is 0.965/7.369/28.575/115.707 ms; index refresh is
2.479/18.080/30.732/118.135 ms, and cached index load is
0.029/0.070/0.260/0.943 ms. The 128-entry case scans 32 MiB. A generated
16 MiB WAV with 2 seconds of 192 kHz stereo Float32 audio averages 58.369 ms
for scan, 97.947 ms for refresh, and 0.029 ms for cached load; exact-hash
package creation/reuse averages 171.347/143.070 ms. One-millisecond sampled
process RSS peaks at 39,108,608 B, including runtime/allocator state; brief
peaks can be missed. The 512 MiB aggregate cap and physical Windows performance
were not measured. MinGW plus Wine smoke passes. These control paths add 0%
audio-callback DSP and no audio buffer, endpoint conversion, or fixed latency.
Native graphical pickers, Android app integration, physical playback, and
human listening remain open.

ToneGrid's `NamQuality.h` stores a version-1 Lite preference and calls
`SetSlimmableSize(0.0)` for Lite or `SetSlimmableSize(1.0)` for Full on the
model-control thread before publication/prewarm. The choice applies only when
the loaded model implements `nam::SlimmableModel`; A1 and other non-slimmable
models are unchanged. Multifx now has a project-authored equivalent in the
native NAM runtime: Full remains the default, and a Lite choice is applied only
to a compatible A2 `SlimmableModel` before prewarm. Native preset NAM stage v2
persists Full/Lite against the exact model `AssetRef` SHA-256 and rejects a
mismatched model identity. A1 and non-slimmable A2 models retain their existing
behavior. A paired Ryzen 9 5950X Release run on the local Guitar-TECHS DI at
48 kHz/128 frames measured Full at 5.1125% p50 / 5.9721% p95 / 7.8981% max and
Lite at 1.0140% / 1.0658% / 3.3886%, with no deadline misses. Both report the
  same 56,068 B weight payload and 59,116 B memory lower bound; no model-memory
  saving is claimed, and process RSS includes NAM Core/runtime overhead. The
  browser/WASM exposes independent Full/Lite choices for both local model slots
  and preserves each choice with its exact-hash stage through saved-preset and
  scene restore. HeadlessChrome local-DI tests verify that round trip. Full
  graph/library parity and Android app integration remain open.

Evidence is pinned to ToneGrid `main` at
[`d1c6c58d9d4c36f3e6686228d0570c43df66004e`](https://github.com/gbenselum/tonegrid-source/commit/d1c6c58d9d4c36f3e6686228d0570c43df66004e):
[`CabinetProcessor.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/CabinetProcessor.h),
[`CabinetState.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/CabinetState.h),
[`CabinetFolders.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Content/Cabinets/CabinetFolders.h),
[`CabinetBrowser.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Content/Cabinets/CabinetBrowser.h),
[`CabinetHost.inl`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/App/CabinetHost.inl),
[`NamQuality.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/NamQuality.h),
[`NamAmp.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/NamAmp.h), and
[`PresetLoadingHost.inl`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/App/PresetLoadingHost.inl).
No ToneGrid code or bundled assets were copied.

#### Tuner comparison

At 48 kHz, ToneGrid decimates to 24 kHz and analyzes 2,048 samples (85.3 ms); its 32,768-float FIFO alone is 131,072 B, with another 16,384 B for its worker ring/window arrays and 16,384 B of local YIN scratch, excluding thread/FIFO/object overhead. The worker polls every 25 ms and the UI refreshes at 60 Hz; no source end-to-end latency or CPU benchmark is published. ToneGrid uses a −55 dBFS level gate and requires 0.7 confidence for display; A4 is fixed at 440 Hz and opening the tuner mutes this app's output with a 5 ms ramp.

UTL-09 analyzes a 1,024-sample window at 12 kHz (also 85.3 ms at 48 kHz), spreads at most 16,384 YIN difference pairs across each audio block, and publishes via lock-free atomics. It gates at RMS 0.0003 (about −70.5 dBFS) and confidence 0.60, supports A4 400–480 Hz, and defaults to audible output with optional 10 ms mute/unmute after the limiter. Its browser controls do not persist beyond the current page session. A synthetic 440 Hz browser test reports a 122.8 ms UI update; this is not a guitar/noise latency measurement. Native coverage now includes the exact 50 Hz lower bound and the local EGFxSet open-G3 recording; the latter produced 58 distinct estimates, with the last at 196.868 Hz and confidence 0.957. This validates an isolated note, not chords or noisy-guitar tracking. Two prior Linux Release profiles report p95 0.436–0.501% and maximum 0.863–0.941% of a 2.667 ms callback, with 10,400 B state and no process-time allocation. The 50 Hz regression initially measured 49.999866 Hz and was rejected by a strict bound; a 0.01 Hz numeric-boundary tolerance now admits the exact lower-limit tone without adding state or buffers. ToneGrid source evidence is pinned to [`TunerEngine.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/TunerEngine.h), [`TunerControls.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/TunerControls.h), and [`TunerDisplay.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/TunerDisplay.h). The worker-thread design is not adopted: current callback work stays below 1% in measured runs with substantially smaller fixed storage.

Additional pinned-source references: [TunerEngine.h](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/TunerEngine.h), [TunerControls.h](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/TunerControls.h), [TonexAmpSource.h](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/TonexAmpSource.h), [AmpReplacement.h](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/AmpReplacement.h), [OnlineUpdates.h](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/OnlineUpdates.h), [DiagnosticReport.h](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/DiagnosticReport.h), [BetaWelcome.h](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/BetaWelcome.h), and [PresetShare.h](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Content/Presets/PresetShare.h).

ToneGrid's original application code is AGPL-3.0-only, while dependencies and content retain their own notices and terms. Source documentation separately scopes model captures, cabinet IRs, lesson media, logos, thumbnails, profiles, and recordings. Multifx uses the source as a behavior reference and implements its DSP/workflows independently; it imports no ToneGrid code or assets. See the pinned [licensing scope](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/LICENSING.md) and [content scope](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/CONTENT.md).

### Optional VST3 and TONE3000 integrations — audited, disabled

This read-only audit was checked against the official [Steinberg VST3 SDK README](https://github.com/steinbergmedia/vst3sdk/blob/master/README.md), [SDK MIT license](https://github.com/steinbergmedia/vst3sdk/blob/master/LICENSE.txt), [TONE3000 API documentation](https://www.tone3000.com/api), [API Terms of Service](https://www.tone3000.com/api/terms), and [Tone Sharing Guidelines](https://www.tone3000.com/guides/tone-sharing-guidelines) on 2026-12-16. No SDK, dependency, plugin, or model was downloaded. ToneGrid application code is AGPL-3.0-only; this project copies no ToneGrid code or assets.

- **VST3:** The current SDK README identifies the 3.8.x line and MIT terms; redistributions must retain the SDK copyright and permission notices. Before enabling a host, pin the reviewed SDK and audit every wrapper/dependency notice. The official SDK currently lists Linux Ubuntu 24.04 LTS x86_64 with GCC 13.3 or later, and native Windows compiler support including Windows 11 with MSVC 2022 or MSVC 2026 (Windows 8.1/10 lists MSVC 2019 or 2022). A native supported-MSVC Windows host/build/test is a release gate; MinGW/Wine checks alone do not satisfy it. Treat third-party plugins as arbitrary native code: define a trust model and isolated execution/resource limits before loading untrusted plugins. Hosting remains optional and disabled.
- **TONE3000:** An integration needs a developer account and publishable `client_id`; the API supports user OAuth 2.0 with PKCE and Select/Load flows. The publishable ID can be shipped in clients, but the API secret is server-only and must never be embedded in browser, mobile, or firmware builds. Only an authenticated user's explicitly requested individual model may be downloaded. Do not scrape, bulk-download, mirror, cache the catalog, preload or bundle content, or rehost/redistribute models. Preserve creator attribution, metadata, and each creator's license. Keep TONE3000 branding and attribution visible, link to TONE3000, and follow its design and cross-promotion requirements; a commercial product requires a commercial agreement.
- The API license is limited and revocable. Remove user data when the user revokes access or requests deletion. The reviewed terms do not settle how long an individually requested model may be retained for offline playback after later account/API revocation; get clarification before promising offline retention. The API exposes audio-upload/embedding endpoints, but browsing and model download do not need audio uploads: any future audio upload must be a separate, explicit user opt-in with clear disclosure, and remain off by default.

### No-gap host status and remaining work

The Linux JACK preset-graph bridge now dry-throughs a valid planar Float32 callback that exceeds its prepared workspace, records the larger requested capacity, and lets the control thread rebuild the workspace. It makes no callback allocation and keeps the stereo workspace at 2,048 B; invalid or null required planes still clear available outputs and report callback failure. The regression passes `make -s test-linux-jack-preset-graph` (1/1) and `make -s test-linux-jack-host` (7/7). The fix is published as `f0369f307266978c1a5f0dbba25b737aa8f097f1` on `origin/main`. These are portable callback tests; a running JACK/PipeWire server and physical route were not tested.

Browser/WASM effect toggles update the stage enabled bit immediately; the existing `EffectSwitchTransition` applies a 256-frame output correction, which is not an old/new wet/dry crossfade. The focused HeadlessChrome 151/local Guitar-TECHS test verifies high-pass toggles, the first lazy Spectral Reverb switch, scene enable/bypass, and preset-parameter restore at a 256-frame observation, without restarting the worklet and within its adjacent-sample thresholds (`src/web/wasm_chain.cpp`, `include/tabletfx/audio/effect_switch_transition.hpp`, `web/audio-worklet.js`; `make -s web-test-effect-switch-continuity-cached`). This test does not establish full graph/preset replacement; prepared browser graph replacement and cross-platform no-gap validation remain open. No browser effect-toggle defect was established by this audit.

The Windows WASAPI and Android PCM bridges keep the effect graph float32 and convert only at the endpoint boundaries: one PCM decode at capture and one final PCM encode at render, with no per-effect conversion. The Windows and Android checks are portable callback/bridge coverage, not physical endpoint playback.

The browser has a bounded, local-only paired recorder. It captures dry Float32 AudioWorklet input and final processed output on the same 65,536-frame ring and exports two frame-aligned PCM16 WAVs through a worker. At 48 kHz stereo the ring is 1,048,612 B and the five-minute WAV pair is at most 115,200,088 B. HeadlessChrome 151 and the local Guitar-TECHS stereo DI verify both exports against the live Worklet input/output, matching 48,128-frame WAVs, zero drops, no worklet restart, and unchanged chain/WASM memory. One run measured 6.32 ms for worker chunk-copy/PCM encoding and 3.63 ms for final WAV assembly, separate from callback time. A matched Node V8 helper benchmark measured 0.039159% processed-only and 0.077441% paired of a 2.667 ms callback budget; these are helper timings, not browser/device callback or DSP percentages. This adds no effect DSP stage or conversion between effects. The published edit core can delete and punch timeline ranges off callback but does not persist or expose edits in the UI. User-facing editing/autosave, saved tone/session snapshots, full multitrack capture, broader formats, and equivalent Windows/Android/Linux recording remain open. Browser session-document v2 separately provides an offline backing lane and mixer.

## Preset-bound Cabinet IR assets

The shared native preset graph accepts a project-authored `cabinet-ir` stage
bound to an exact `impulse_response` asset. It confines relative paths beneath
the preset asset root, rejects traversal and symlink/reparse paths, caps WAV
files at 16 MiB, verifies SHA-256 over the same bytes it decodes, and prepares
the existing Cabinet IR processor before callback handoff. Mono/stereo PCM16,
PCM24, PCM32, and Float32 WAVs from 8–192 kHz up to two seconds are accepted.
The graph transition keeps audio running; the regression test checks audible
output and zero callback allocations through enable/bypass. This adds no new DSP
algorithm or ADC/DAC/PCM conversion. The existing 2,048-frame mono Cabinet IR
measurement is 2.03–2.39% p95 of a 2.667 ms callback budget, with 467,704 B
processor state and zero algorithmic latency; graph-transition overlap has not
been measured separately. This is preset asset restore, not a native searchable
user/factory library. The Windows preset host can now scan configured user and
factory directories, list validated collection-relative entries without
starting audio, attach a chosen entry during preset startup, and cycle through
entries with `i` while audio is running. The host takes a fresh scan at startup;
each attachment rechecks the source path and exact bytes before the existing
256-frame prepared graph handoff. Press `w` to save the active preset and attached asset in its
existing asset root when a same-root `--save-as FILE` is configured. This is a
terminal/control-key route, not a Windows file dialog. Linux/JACK selection,
startup loading, and live switching are implemented. Physical endpoint timing/playback and
Android app integration remain open; no graphical desktop picker is available.

The native library package API accepts only a complete fresh scan (cached index
entries must be refreshed first). It rechecks the selected source's safe path,
exact WAV bytes/hash, audio metadata, and bounded UTF-8 provenance, then writes
`cabinet-ir/<sha256>.wav` with a same-directory temporary and atomic replacement.
An existing content-addressed file is reused only when its bytes match exactly;
corrupt or linked destinations are rejected unchanged. The returned preset
`AssetRef` validates and loads through the shared Cabinet IR graph. Automated
coverage runs packaging through preset validation, asset loading, and the
existing 256-frame audible scene/bypass switch. Packaging runs off callback and
adds 0% audio-callback DSP, no audio state, buffer, conversion, or fixed latency;
its control-thread CPU/RSS remain unmeasured; prepared-graph overlap results
are recorded below. The Windows route accepts `--cabinet-ir-library-user DIR` and/or
`--cabinet-ir-library-factory DIR`; `--list-cabinet-irs` prints the exact
collection-relative path and SHA-256, while
`--cabinet-ir-select user|factory RELATIVE_PATH` selects an initial entry.
During playback, `i` cycles the startup scan entries and prepares the new preset
graph on the control thread before the sample-counted handoff. Each attachment
rechecks the exact source bytes. A failed scan, stale source, or preset
without a Cabinet IR slot leaves the active graph unchanged. The route adds no
new DSP stage or endpoint conversion; it uses the existing Cabinet IR stage,
whose 2,048-frame mono benchmark is 2.03–2.39% p95 of the 2.667 ms budget with
467,704 B processor state. Portable asset-bearing host regressions use a
generated exact-hash IR and prerecorded Guitar-TECHS DI. The Windows/WASAPI
processor test measures 0.02100% p95 bypassed and 2.53845% active callback
budget, with 474,070 B active and 476,387 B prepared-overlap graph memory. The
Linux/JACK processor test measures 0.02550% bypassed, 2.25341% active, and
4.25636% during prepared overlap, with 492,264 B settled and 963,116 B prepared
overlap graph memory. Both report zero callback allocations and deadline
misses. These are single-run host callback wall-time measurements, not general
CPU percentages or physical endpoint results; the Windows test is not device
playback and the Linux test does not start a JACK server. Physical Windows/Linux
playback and listening, native/desktop graphical picker flows, and Android app
integration remain open. Browser recommendations/lock/bypass and native
packaging are separate capabilities.

The pinned NAM Core v0.6.2 backend now runs user-supplied A2-shaped mono WaveNet and SlimmableContainer models through a separate native float32 `NamAmpModel` stage. It verifies an optional architecture-aware `weights_hash`, requires a matching model/host rate, and constructs, resets, and prewarms off the audio callback. Each process call uses preallocated 128-frame mono scratch, reads the left input for stereo hosts, and duplicates the mono result; bypass advances model state while leaving dry audio unchanged. Native tests use the Core A2 example model and the locally mounted Guitar-TECHS stereo DI. No ToneGrid capture is bundled or assumed redistributable. On a Ryzen 9 5950X, a 5,000-block 48 kHz / 128-frame run reported 5.0818/5.8108/6.9924/8.9298/18.8202% of the 2.6667 ms callback budget at p50/p95/p99/p99.9/max, with zero deadline misses. Host load averages bracketed the run at 3.97/5.34/6.43 and 4.36/5.28/6.36, so this remains a preliminary desktop result. Scratch is 1,024 B and the model-weight payload lower bound is 56,068 B; the process RSS rose 3,358,720 B after model load, which also includes Core/runtime overhead and is not a per-model exact allocation. The native runtime has a Windows WASAPI launch-time route (`--effect nam-amp --nam-model PATH`) and saved-preset routes in Windows and Linux JACK; each host resolves the canonical parent directory of the selected preset file as its asset root, while the shared runtime enforces confinement and SHA-256. Windows asset-bearing Save As stays in that root until an asset-copy flow exists. These command-line hosts do not add a shared picker or library. Browser/WASM now supports explicit local A2 loading and exact-hash-bound model settings; the selected model must be loaded separately while playback is stopped and is never embedded in a shared preset. Persisted full-graph and library parity, complete cross-host preset switching, real-server/device routing, and Android Oboe integration remain open. The host prepares the user-supplied model off the callback, passes float32 dry audio while preparation completes, and transitions into the model over 256 frames. WASAPI decodes endpoint PCM once at capture and encodes float output once at final render; every effect between those boundaries uses float32, with channel mapping also float-only. Press B to bypass or re-enable; bypass keeps the recurrent model running so re-enable has warm state and does not save model CPU. The local Guitar-TECHS DI route test verifies sample-rate rejection, startup passthrough, boundary continuity, effect toggles, and zero callback allocations. The earlier route checkpoint measured p50/p95/p99/p99.9/max callback-budget use of 5.1767/6.4333/9.0449/31.9640/53.7615%, with 0/5,000 misses. Its model lower bound was 58,180 B; its known route lower bound was 387,148 B and process RSS rose 3,031,040 B during preparation. NAM Core activation/history and allocator overhead are not exposed by the lower-bound count. The route adds zero algorithmic latency; endpoint buffering and physical playback latency were not measured.

Its native model path also supports optional, independently authored pre-inference input compensation from −24 to +24 dB (0 dB default), based on the semantics in the pinned [ToneGrid compensation source](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/NamInputCompensation.h). Windows exposes the value as `--nam-input-compensation-db`; native preset v3 stores its base value and scene overrides, and the Windows preset host can edit them and write the result with Save As. Browser/WASM now has a live control and accepts bounded base and scene values from the validated native preset importer. It ramps a changed gain over 256 float32 input samples, uses lock-free 32-bit control atomics, allocates no audio buffer, and leaves bypass exact. Stable 0 dB retains a copy-only input path; non-neutral compensation multiplies the existing mono NAM input sample. This is a per-model listening trim, not dBu interface calibration, global Input Trim, or post-model normalization. Follow-up 5,000-block native Release runs on a Ryzen 9 5950X reported p50/p95/p99/p99.9/max of 5.7628/6.4824/10.1425/10.7351/10.9571% at 0 dB and 5.7392/6.6497/8.3743/9.9160/10.5734% at +6 dB, with 0/5,000 misses each. The current model-memory lower bound is 58,204 B (56,068 B weights, 1,024 B scratch, and wrapper/control state); separate runs and unrecorded host load do not isolate incremental compensation CPU. One HeadlessChrome 151 local-DI +9 dB run reports 37.5% p50/p95/p99/max callback-budget use and 0.06947 output RMS difference from neutral; its coarse 1 ms timer measures the whole NAM stage, not isolated multiplier cost. The Windows saved-preset host additionally accepts `--input-calibration-profile FILE`, loads the bounded local profile store before starting audio, and passes a calibrated reference only when the opened WASAPI capture endpoint and `wasapi/capture/channel-0` both match. Missing profile or endpoint identity stays neutral. Profile lookup and model preparation happen off callback; correction reuses the existing NAM Float32 input multiply and graph transitions retain the 256-frame no-gap handoff. The adjacent reference-tone options can create or update profiles from a local recorded WAV and known analog level; they do not capture a live reference or verify physical Windows hardware. Linux JACK has a parallel `--input-calibration-profile FILE` option, but it resolves profile keys only for explicitly selected capture-port names. JACK port names are session routing labels, not persistent hardware IDs; automatic routing stays neutral, and stereo calibration requires both exact channel profiles to share one reference level. Android identity, electrical measurement, and hardware playback remain open. Local library persistence of NAM compensation, Android/Linux endpoint identity, model headroom, and target-device timing remain open.

A fresh portable WASAPI route benchmark on the same Ryzen 9 5950X, local A2/Guitar-TECHS fixture, 48 kHz stereo, and 128-frame blocks reports 4.826738/6.481650/8.927475/10.505513/12.489375% of the 2.6667 ms callback budget at p50/p95/p99/p99.9/max, with 0/5,000 misses. Route preparation took 15.224 ms; the processor object is 11,368 B, the NAM model lower bound is 58,204 B, and the known route lower bound is 387,188 B. Process RSS rose 3,035,136 B during preparation, which includes Core/runtime overhead and is not per-model memory. Host-load metadata was not captured. These are whole-route preliminary timings, not the incremental compensation cost or target-device performance; no physical Windows endpoint was used.

The model-attached normalization target is −18 LUFS with ±12 dB automatic correction and ±24 dB trim; it is static gain, not compression or limiting. Each browser NAM slot has an independent normalization enable and trim, Off/0 dB by default, with a −24…+24 dB user range and 0.1 dB slider steps. Saved native preset schemas v7 through v11 retain the selected values and scenes by NAM stage identity; the normal browser file-import path validates and restores them. The exact-hash model metadata inspector separately shows a valid `metadata.Tonegrid_Normalization` version 1 `trim_db` value as read-only evidence. It never applies that value to the user's controls. The model EQ includes 150/425/1,800 Hz bass/mid/treble, optional low/high cuts, low-mid and presence bands, and a depth shelf using bounds audited from the pinned [ToneGrid Amp EQ parameter table](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Effects/AmpEq/AmpEqParameters.h) and [processor](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Effects/AmpEq/AmpEqProcessor.h). Neutral defaults add no fixed algorithmic latency. Live updates reserve two 648 B processor banks per model (1,296 B total, 648 B incremental); only the two-bank crossfade runs both processors. On the local Guitar-TECHS stereo DI, HeadlessChrome verifies independent two-slot base/scene values, 25 ms normalization fades, no silent audible blocks, no Worklet restart, and unchanged chain/WASM/model memory of 104,024,740 / 120,848,384 / 117,560 B before and after the settings changes. Its 1 ms timer fallback reports 37.5% p50/p95 and a 37.5–75% maximum across test runs for the whole two-slot browser callback; these quantized readings do not isolate normalization CPU or prove device deadlines. The native normalization+eight-filter EQ stage measured p95 0.0799% of a 2.667 ms deadline, 0/5,000 post-stage misses, and zero processing allocations in one desktop run under elevated load; a quiet-host repeat remains due. MinGW compiles the stage and Windows live-host model route. Browser NAM routing and direct post-processing controls are implemented, while full graph editing, distinct-model playback, Android integration, and target-device timing remain open.

Calibration remains a separate input-side path. A valid model `input_level_dbu` is used only when the host supplies an exact matched interface reference; missing or unmatched reference data leaves the correction neutral. `output_level_dbu` is inspection/status metadata only: it does not set post-model gain or convert the app's dBFS meter readings to physical dBu. There is no calibrated output-level mapping or live electrical output measurement in this project.

The metadata-only inspector remains a separate import step: it caps and validates the file and records the exact file SHA-256, but does not itself load or execute weights. In addition to descriptive and dBu fields, it reports only a finite version-1 `metadata.Tonegrid_Normalization.trim_db` within the inclusive −24…+24 dB range; missing, unsupported, malformed, and out-of-range values stay non-applicable. This is read-only metadata and is not copied to the per-slot normalizer. The [NAM `.nam` format documentation](https://neural-amp-modeler.readthedocs.io/en/latest/model-file.html) defines the format; the importer explicitly assumes 48 kHz when `sample_rate` is absent and supplies that default to Core. The parser contract is checked against the pinned [`NamAmpLibrary.h`](https://github.com/gbenselum/tonegrid-source/blob/d1c6c58d9d4c36f3e6686228d0570c43df66004e/Source/Content/Amps/NamAmpLibrary.h). `make -s test-nam-model-inspector` and `make -s web-test-nam-inspector` pass the native parser and real browser-file-selection path, including supported, missing, unsupported, malformed, and out-of-range trim metadata; the worker creates no audio context, requests no device, performs no network access, and does not persist model bytes. The inspector's 16 MiB file bound and 32 MiB WASM maximum remain in force. Multifx has a limited browser RECORD workflow, a JAM scale/key guide and user-file backing-track player, and a local LEARN notebook. It does not reproduce ToneGrid’s complete multi-track recording editor, backing/video synchronization, lesson/ToneBank catalogs and content, VST3 hosting, or TONE3000 access. The VST3/TONE3000 read-only audit is complete; both optional integrations remain disabled behind the gates above; local user-supplied models take priority. This application-level crosswalk is separate from the DSP feature map above; matching effect families does not establish whole-application parity. Before configuring the project from a fresh clone, initialize the NAM dependency with `git submodule update --init --recursive third_party/NeuralAmpModelerCore`.

The browser also has a bounded offline session-document v2 and mixer. A separate
backing lane references up to eight explicitly supplied local WAV files, with
per-lane gain and mute plus sample-aligned, non-overlapping timeline segments;
the original v1 guitar-session document remains readable. Each source is capped
at 128 MiB and five minutes, with a 512 MiB aggregate reference limit. The
offline mixer handles the two guitar lanes and backing lane in 4,096-frame
chunks with at most 65,536 B of transient sample workspace and a five-minute
export limit. A muted or zero-gain backing lane is not read and does not reduce
guitar headroom. This API adds 0% live callback DSP, no callback audio buffers,
and no endpoint conversion. A separate browser-local IndexedDB store saves and
reopens the validated v1/v2 document, every paired take manifest/WAV/tone
snapshot, and each referenced backing WAV in one bounded project record. It
allows 16 projects with a 1 GiB aggregate stored-asset limit; project and
index updates share one atomic transaction, so invalid saves leave prior data
intact. Headless Chrome verifies real IndexedDB save/reopen and rejection behavior;
the browser's own quota can be lower than the project cap, and failed writes
retain the previous project record.
Validation reads only 44-byte WAV headers, at most 2,816 B concurrently across
32 takes; no PCM audio is decoded or copied. Storage work adds 0% callback DSP,
no callback buffers, and no endpoint conversion. The standalone
`web/session_project_editor.html` now creates a project from one validated take
quartet, lists/reopens browser-local projects, and autosaves frame-range erases
on guitar or attached backing lanes using compare-and-save. It can import a
second validated take and punch its first frames into a half-open range on
Guitar 1 or Guitar 2; the new take attachments and document save together, and
unreferenced take attachments are pruned when a range is erased. The browser
regression verifies exact processed WAV samples after a punch and rejects the
Backing lane for a guitar-take punch. The editor does not merge stale edits or
reconstruct a complete tone graph; it is separate from the Windows and
Linux/JACK native live-capture routes. Android session recording remains open.
The actual OS file picker remains a manual check.

# Current implementation note

The Modulation picker now includes a project-authored **Manual Through-Zero Flanger** with editable minimum/maximum delay, manual crossing position, feedback, phase reversal, mix, and smoothing controls. The browser Play path processes local audio through it. This implementation currently covers manual mode only; it is not a Fractal firmware or DSP match, and automatic/LFO through-zero modes remain unimplemented.

## Browser local preset library

The browser can save the validated supported native v2–v12 preset subset to its local IndexedDB library. It stores at most 16 entries of up to 1 MiB each, loads only small metadata records at startup, and reads one preset document when the user opens it. Reopening passes the JSON back through the existing bounded importer; choosing a scene and applying it remain separate explicit actions. The library accepts up to two trailing NAM stages when each references a model by exact SHA-256; each saved reference is bound to its stable stage ID. Native-v7 per-NAM Tone Tilt values and base/scene overrides survive save and reopen. Model bytes remain separate: attaching them is opt-in, uses the bounded browser-local sidecar, and explicit stopped-playback restore verifies all attached hashes before loading either slot. Other external assets, controllers, and network data are excluded. Portable shares support only asset/controller-free graphs and do not transfer NAM stages, model files, or per-NAM values. This is a browser-local library, not cross-device sync or native-host library parity.

For a saved preset with one or two supported NAM stages, choose a target slot and the library creates a separate preset copy bound to another model already stored in IndexedDB. Assignment uses exact SHA-256 references, verifies every existing attachment and the selected model before writing, reuses stored bytes, preserves the other stage and the source preset, and requires user-entered origin, license, and attribution. It resets model-specific base/scene compensation, normalization, Tone Tilt, Amp EQ, and NAM v2 Full/Lite quality identity only on the selected stage. HeadlessChrome regression covers slot-two assignment after reload, stale-byte rejection before mutation, unchanged slot-one hash/provenance, and source-copy preservation. Copy creation does not switch active audio; explicit restore rechecks the hashes, requires stopped playback, and starts each model bypassed. No new callback DSP, audio buffers, or PCM/endpoint conversion are added. The operation uses the existing saved-preset bound; small-fixture storage timings remain control-path measurements, not DSP measurements. Native graphical library UI and Android app integration remain open; distinct-model playback is not verified because only one supported local capture is available.

The same browser library can add a NAM stage to a separate copy of a saved supported preset when it has graph and NAM-slot capacity. The new stage uses a unique stable ID, starts bypassed, and binds to a model already stored locally by exact SHA-256; the copy requires user-entered origin, license, and attribution. Existing stages, scene bindings, and model attachments remain intact, and removing the source pack does not remove bytes still referenced by the copy. Creating or reopening the copy does not change active audio. Apply continues to reject a missing or mismatched model before changing audio. HeadlessChrome verifies exact-hash insertion, scene/source preservation, save and reopen, attachment retention, cleanup, and fail-closed Apply. This editing path adds 0% callback DSP, 0 B callback audio memory, no PCM conversion, and no playback latency.

Windows preset-host `--import-nam-model` and Linux JACK `--nam-import` also require nonempty user-declared `--nam-origin`, `--nam-license`, and `--nam-attribution` values. The native library stores these bounded fields in the exact-hash sidecar, both `--list-nam-models` outputs show the stored fields (or `missing` when an API-created record has none), and exact-hash saved-stage assignment carries them into preset asset provenance. Reimporting the exact same model hash can fill empty sidecar provenance fields; existing nonempty declarations and the original label are preserved, and the model bytes are not rewritten. The sidecar update is staged and atomically replaces only `metadata.json` after rechecking the existing record. These user declarations are not independently verified license claims. Import, listing, and assignment run on the control path and add 0% audio-callback DSP, no audio buffer, no endpoint conversion, and no switching latency. The existing Windows/Linux command-line assignment is not a graphical library browser; those UI flows remain open.

The library adds no DSP callback work, effect stage, audio buffer, or PCM conversion; open and delete do not change audio, and Apply uses the existing 256-frame path. Focused HeadlessChrome runs observed local-save times around 10.65–10.80 ms and reopen-through-importer times around 10.29–10.52 ms; these are UI/storage measurements, not audio CPU. The regression verifies persistence after reload, the 16-entry and 1 MiB bounds, explicit apply, blank-name and unsupported-asset rejection, zero network/device/AudioContext calls, and exact-hash NAM sidecar handling. This independently authored workflow uses no ToneGrid code or assets.

The native graph accepts up to 18 stages and scene overrides. Older readers capped at 13 reject larger presets. Transparent Overdrive, Mid-focused Overdrive, High Gain Distortion, Round Fuzz and Soft Drive use version 1 stages. The graph validates both the saved controls and the resulting scene before switching. High Gain requires a pre-high cut at least 1.5 times the pre-low cut. The stage limit alone does not guarantee CPU headroom.

Portable shares preserve reordered blocks within each processing pass. Native sharing accepts the 18 browser effect IDs once each, with the main pipeline before the extra stages. Mono Guitar Synth v1/v2 and Bass Attack Softener require preset schema 11 or later. Pick Burst requires schema 12. Three-Band Drive v2 shares include the embedded cabinet filter (up to 512 taps and its source sample rate) even when bypassed. The preview shows the tap count and rate. Review this data before distributing a preset. External assets, original WAV filenames and controller mappings stay out of the share. Use `make test-linux-browser-preset-share` to check browser export, Linux import and re-export, and browser decoding without opening a JACK device.

## Nine NAM slots in the native 18-stage preset graph

The native preset graph supports up to nine NAM stage slots within its 18-stage limit. The original 13-stage fixture uses nine model slots and four pedals. Each resolved base preset or scene may enable up to four NAM inference engines. The active-engine ceiling leaves headroom for graph crossfades, which process both prepared graphs concurrently; scenes with five or more enabled engines reject before active playback changes. Bypassed NAM slots use a small no-op stage: their model weights are not loaded and they do not spend inference CPU. Enabled models run serially through the shared Float32 chain. Scene transitions retain audio and allocate nothing in the callback.

The automated graph fixture references the repository-local A2 example in every slot, so it verifies bounded slot/scene routing but not nine distinct capture models. The matched local-DI benchmark measures one active NAM plus the four enabled pedal slots at 6.76744% p95 with one NAM slot and 7.62060% with nine; all 100,000 steady callbacks in each case meet the measured deadline. Those profiles compare disabled-slot overhead and are not simultaneous multi-model measurements. A 256-frame scene crossfade uses 14.95170% p95 across 200 callbacks and peaks at 20.34960%, with zero measured misses; the temporary active/pending graph pair reports 126,092 B, excluding allocator metadata and NAM Core activation/history storage. Model preparation measures 14.4157/17.9301/19.206 ms p50/p95/max on the control thread, while the old graph continues processing. New simultaneous-engine measurements, the four-engine runtime bound, and browser/WASM limits are recorded in [LATENCY_AND_QUALITY.md](LATENCY_AND_QUALITY.md#tonegrid-inspired-bounded-multi-active-nam-scenes-2026-12-21). PCM is decoded once at the host input boundary, effects share the same Float32 stream, and final PCM encoding happens once at output; no effect inserts a software ADC/DAC or sample-format conversion.

## Paired browser DI recording

The local browser recorder exports raw AudioWorklet input and final processed output as frame-aligned PCM16 WAV files from one shared bounded Float32 ring. It also exports a privacy-safe JSON snapshot of supported browser tone settings captured when recording starts; the JSON and both WAV filenames share one take ID. Later tone edits do not change the snapshot. It omits scene names, model/IR assets, device identities, and controller bindings, and does not describe the full native graph. A small take manifest binds those local files to the same take ID and audio metadata. After reopening the browser, Import take files accepts exactly the manifest, both WAVs, and the tone JSON; it checks safe basenames, bounded metadata, overflow status, and canonical PCM16 headers before restoring range-export controls. Rejected imports leave the visible take untouched. Restore retains the original File/Blob references; it does not upload, decode sample data, resample, run the effect chain, or promise arbitrary offline re-rendering. The main recorder also lets the user create a local session project from a validated take or append the full take bundle to Guitar 1 or Guitar 2 in a selected project. It requires a matching sample rate and reloads the stored project to verify the take; saving is an explicit post-capture action. HeadlessChrome with local Guitar-TECHS stereo DI verifies reject-before-mutation, range export, project creation, lane attachment, reload, and cleanup, while retaining the same Worklet, chain/WASM memory, and audio route. This adds no DSP stage, WASM bytes, or conversion between effects; the OS file-picker interaction remains manual. See PROJECT_REQUIREMENTS.md and LATENCY_AND_QUALITY.md for recorder limits and remaining ToneGrid RECORD work.
