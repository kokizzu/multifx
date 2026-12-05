# Fractal Audio Systems

## FM9 Mark II Turbo

### Dual / Quad Chromatic — Pitch

The November 2026 Fractal Audio Blocks Guide, pp. 76–79, describes Dual
Chromatic, Quad Chromatic, and Quad Chromatic Delay as fixed mono- or
polyphonic pitch shifting. The Guide's own description on the [FM9 Downloads
page](https://www.fractalaudio.com/fm9-downloads/) says it covers blocks on the
Axe-Fx III and FM3. Treat its Chromatic controls as cross-family evidence;
they do not confirm the control surface or algorithm availability on FM9, and
specifically do not establish FM9 Mark II Turbo applicability. The current
FM9 Downloads page lists firmware v12.0 (2026-07-07) as compatible with FM9
Original and FM9 Turbo, but does not list Mark II Turbo by name. Installed
hardware firmware is unknown.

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
| Detector Source | Block In or an input source supplies pitch information for the shifter. |
| Pitch Tracking | Chromatic types can optimize shifting for single notes or chords. |
| Formant Correction | Available for Chromatic types; intended to retain natural resonances during larger shifts. |

**Notes/Chords tracking audit:** The Guide describes this as a tracking mode for
the Chromatic pitch shifter; it does not specify the detector algorithm or
numeric mode latency. TabletFX Pitch ID 112 applies fixed shifts without
input-note detection. The project’s monophonic trackers at Synth ID 78 and
Diatonic Harmonizer ID 115 do not expose a chord-optimized mode. No current
project effect directly maps to the Fractal Notes/Chords setting. A future
implementation needs a separate project-authored design. Exact FM9 Mark II
Turbo applicability and installed firmware remain unknown; no Fractal DSP,
tracking-quality, or sound parity is claimed.
These are Guide descriptions for its documented product scope. They do not
verify the corresponding settings, tracking quality, latency, DSP use, or
simultaneous availability on an FM9 Mark II Turbo.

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

The project does **not** implement the Guide's Detector Source or Pitch
Tracking choices, or Formant Correction. The existing
`FractalChromaticHarmonizer` implements Quad Chromatic Delay's feedback-after-
shift topology, with a separate post-shift feedback path per voice. The new
`FractalChromaticPitch` implementation adds Dual mode's cross-coupled
pre-shifter feedback path. Native tests exercise both project-authored feedback
behaviors. They do not establish Fractal DSP, settings, tracking quality, or
sound parity. Formant behavior and tracking quality remain unverified.

### Verification and performance

- `make test-fractal-chromatic-pitch` passed focused native tests for parameter
  bounds, mono/stereo routing, shifted read age, reset, finite output,
  callback-partition consistency, feedback behavior, and zero process-time
  allocations.
- `make web-test-fractal-chromatic-pitch` passed browser/WASM Play with the
  existing prerecorded stereo Guitar-TECHS DI. It checked the Pitch ID 112
  row, disabled default, control mapping, and changed output from Play captures.
- `make windows-cross-build` passed the MinGW shared-core/offline-renderer
  build. Native Windows UI and audio-device runtime were not tested.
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

- [Fractal Audio Systems Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) — November 2026, pp. 76–79; checked 2026-12-02. The guide's FM9 download-page description scopes it to Axe-Fx III/FM3.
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

- [Fractal Audio Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf) — November 2026; Barber Pole Phaser pp. 73–75 and Custom Shifter pp. 76–77, 84–85.
- [FM9 Owner's Manual](https://www.fractalaudio.com/downloads/manuals/FM9/FM9-Owners-Manual.pdf) — §13, printed pp. 93–94; 32 custom scales and twelve-note mappings.
- [FM9 Downloads and firmware compatibility](https://www.fractalaudio.com/fm9-downloads/) — firmware v12.0 compatibility and date.
- [FM9 Mark II Turbo product page](https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit) — exact currently listed model name.
