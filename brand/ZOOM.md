# Zoom

## B1on / B1Xon — source-limited synth and special-effects check (2026-12-25)

The manufacturer’s 25-page **Effect Types and Parameters** PDF is marked
© 2014. Its cover/file does not identify a firmware release; page 2 marks some
entries with `*` as Ver. 1.2 additions. The B1on/B1Xon effect list separates
the B1Xon-only pedal section in its contents. The entries below are from the
shared effect list and this source does not establish the firmware installed
on any unit.

### Synth, pitch, and instrument-like entries

| Exact name | What the source establishes | Listed controls |
| --- | --- | --- |
| Ba Synth | Bass synthesizer that detects input pitch; explicitly monophonic (single-note). Not marked as a Ver. 1.2 addition. | Decay 0–100; Wave Saw / Pulse / PWM; Reso 0–10; Synth 0–100; Dry 0–100; Level 0–150. PWM is described qualitatively as producing a fatter sound; duty, rate, defaults, note range, and latency are not given. |
| StdSyn | “ZOOM original bass synthesizer sound”; the entry does not establish input-note polyphony. | Sense 0–100; Sound 1–4; Tone 0–10; Synth 0–100; Dry 0–100; Level 0–150. |
| SynTlk | Talking/vowel-style synthesizer effect; input-note handling is not stated. | Decay 0–100; Type iA / UE / UA / oA; Tone 0–10; Synth 0–100; Dry 0–100; Level 0–150. |
| V-Syn | Vintage bass synthesizer sound. Marked as a Ver. 1.2 addition; input-note handling is not stated. | Decay 0–100; Sense 0–30; Range −10…+10; Synth 0–100; Dry 0–100; Level 0–150. |
| 4VoiceSyn | Adds harmony components to **single notes** played on bass. Four voices do not imply polyphonic input tracking. Marked as a Ver. 1.2 addition. | Attack 0–10; Mode 1–9; Scale 1 or 2; Synth 0–100; Dry 0–100; Level 0–150. |
| Z-Syn | Bass synthesizer sound described as adding analog-synth fatness; input-note handling is not stated. | Wave Saw / Sqr; Decay 0–100; Tone 0–10; Freq 0–10; Range 0–20; Reso 0–20; Synth 0–100; Dry 0–100; Level 0–150. |
| Z-Organ | Organ simulation; not evidence of an organ sample engine or polyphonic tracking. Marked as a Ver. 1.2 addition. | Upper 0–100 (high-frequency volume); Lower 0–100 (low-frequency volume); Dry 0–100; HPF 0–10; LPF 0–10; Level 0–150. |
| Defret | Moves bass tone toward fretless bass; the source does not describe an acoustic-body simulation. | Sense 0–30; Color 1–10; Level 0–150; Tone 1–50. |
| Ba Octave | Adds a component one octave below the original; note handling is not stated. | Oct 0–100; Dry 0–100; Tone 0–10; Low 0–10; Mid 0–10; Level 0–150. |
| PitchSHFT | General pitch-shift effect; this entry does not establish input-note polyphony. The source prints the Shift choices as “−12–12, 24”; that notation is retained here without inferring a separate interval. | Shift “−12–12, 24”; Tone 0–10; Balance 0–100; Fine −25…+25 cents; Level 0–150. |
| Ba Pitch | Pitch shifter explicitly designed for **single notes** in the bass range. The listed single-note use does not establish its exact tracking range or latency. | Shift “−12–12, 24”; Tone 0–10; Balance 0–100; Fine −25…+25 cents; Level 0–150. |
| HPS | Intelligent pitch shifting according to scale and key; input-note polyphony is not stated. Marked as a Ver. 1.2 addition. | Scale choices printed as −6, −5, −4, −3, −m, m, 3, 4, 5, 6; Key C through B; Mix 0–100; Tone 0–10; Level 0–150. |

### Rhythmic and special entries

| Exact name | What the source establishes | Listed controls |
| --- | --- | --- |
| Step | Stepped-quality special effect; marked as a Ver. 1.2 addition. | Depth 0–100; Rate 0–50; Reso 0–10; Shape 0–10; Level 0–150. |
| SeqFLTR | Sequenced filter, with the PDF describing a Seek-Wah flavor. | Step 2–8; Pattern 1–8; Speed 1–50; Shape 0–10; Reso 0–10; Level 0–150. |
| RndmFLTR | Random-character filter. Marked as a Ver. 1.2 addition. | Speed 1–50; Range 0–100; Reso 0–10; Type HPF / BPF / LPF; Character 2-pole / 4-pole; Balance 0–100; Level 0–150. |
| Slicer | Continuously slices the input rhythmically; the entry lists patterns but does not give note-tracking behavior. | Pattern 1–20; Speed 1–50; Balance 0–100; Threshold 0–50; Level 0–150. |
| BendCho | Input-triggered pitch bending that processes “each note separately,” as the PDF states. Marked as a Ver. 1.2 addition; the exact chord/input polyphony is not stated. | Depth 0–100; Time 0–50; Balance 0–100; Mode Up / Down; Tone 0–10; Level 0–150. |
| MojoRolle | Pick-triggered pitch modulation. Marked as a Ver. 1.2 addition. | Depth 0–100; Speed 0–100; Rise 0–100; Mode Up-Down / Up / Down; Level 0–150. |
| RingMod | Metallic ringing modulation effect. Marked as a Ver. 1.2 addition. | Freq 1–50; Tone 0–10; Balance 0–100; Level 0–150. |
| BitCrush | Lo-fi effect. The `SMPL` range is not converted to a sample rate because the PDF gives no Hz mapping. | Bit 4–16; SMPL 0–50; Balance 0–100; Tone 0–10; Level 0–150. |
| Bomber | Pick-triggered explosive sound effect. | Pattern HndGn / Arm / Bomb / Thndr; Decay 1–100; Balance 0–100; Threshold 0–50; Power 0–30; Tone 0–10; Level 0–150. |

This is a source inventory for selected synth, pitch, instrument-like, and
special effects, not a complete B1on effect inventory or a project
implementation comparison. The PDF does not provide numeric defaults for the
listed entries, Ba Synth PWM duty/rate, pitch-tracking range, processing
latency, DSP use, or a full account of which effects can be combined. A
polyphonic audio output or several generated voices would not, by itself,
establish polyphonic input-note tracking. The exact installed firmware on any
unit is unknown; Ver. 1.2 markers in this PDF apply only to the starred entries.

### Current TabletFX role crosswalk (2026-12-25)

These are role neighbors in the current project, not equivalent algorithms.
The stable numbers are picker effect IDs.

| Zoom entry | Closest project role | Boundary |
| --- | --- | --- |
| Ba Synth, StdSyn, V-Syn, Z-Syn | Mono Guitar Synth ID 52, Synth | Tracked-oscillator role only. ID 52 tracks one guitar note; Ba Synth is documented for one bass note, while the other Zoom entries do not establish input-note polyphony. Its project-authored PWM is not a Zoom setting or sound match. |
| SynTlk | Formant Filter ID 43, Filters & wah | Vowel/filter role only; the filter does not generate the synth voice. Chaining it with a synth does not establish integrated SynTlk behavior. |
| 4VoiceSyn | Three-Voice Tracked Synth ID 78, Synth | Both add harmonies to a tracked note; TabletFX has three voices and a monophonic detector. Four OSC Generator ID 108 is free-running and does not track the input. |
| Z-Organ | Project-authored additive-organ waveform on Mono Guitar Synth ID 52, Synth | Six fixed sine partials at 1×/2×/3×/4×/6×/8× tracked pitch use weights 0.52/0.20/0.12/0.08/0.05/0.03; partials at or above Nyquist are omitted. It remains monophonic and is not a sample engine or a Zoom algorithm/control match. Rotary Speaker ID 33 only adds rotary motion and does not generate the organ tone. |
| Defret | Bass Attack Softener ID 166, Instrument simulation | Project-authored transient-sensitive high-band softening is a limited bass-oriented tone role neighbor. It does not model fretless slides or track pitch. The local browser fixture is guitar DI; a recorded-bass regression and human listening remain unavailable, so bass suitability and any Zoom behavior match are unverified. Acoustic Simulator ID 141 is a separate electric-to-acoustic role. |
| Ba Octave | Octave Divider ID 101, Pitch | Both provide an octave-down component, but their voice generation and controls differ; Ba Octave's note handling is unstated. |
| PitchSHFT, Ba Pitch | Poly Pitch / Pedal Shifter ID 22, Pitch | General pitch/expression-shift role only. Ba Pitch is documented for single bass notes; ID 22 has no distinct mono bass-range mode. |
| HPS | Diatonic Harmonizer ID 50, Pitch | Key/scale harmony role only. TabletFX uses a monophonic tracker; Zoom HPS input-note polyphony is unstated. |
| Step, SeqFLTR | Step Filter ID 36, Filters & wah | Stepped/sequenced-filter role neighbors; patterns, timing, resonance, and controls do not map one-to-one. |
| RndmFLTR | Stereo Filter ID 96, Filters & wah | Related filter-modulation role. The Zoom random behavior and its control ranges are not reproduced by matching names. |
| Slicer | Rhythmic Slicer ID 35, Modulation | Rhythmic-gating role overlap; Zoom's pattern, speed, threshold, and balance controls do not map one-to-one. |
| BendCho, MojoRolle | No exact trigger-driven pitch processor | Vibrato ID 19 and Poly Pitch / Pedal Shifter ID 22 are partial modulation/shift neighbors; neither documents Zoom's per-note or pick-trigger behavior. |
| RingMod, BitCrush | Ring Modulator ID 34, Modulation; Bit Crusher ID 46, Drive & fuzz | Broad algorithm-role overlap only. The Zoom control ranges are not the TabletFX ranges. |
| Bomber | Pick Burst ID 167 / display 168, Special | Project-authored linked-peak pick trigger and filtered-noise one-shot. Zoom's four pattern labels, trigger envelope, waveforms, and exact timing are not published by the effect-list PDF; TabletFX does not reproduce them or claim sound/DSP parity. |
| B1Xon-only BaPDLMnP | Poly Pitch / Pedal Shifter ID 22, Pitch | Both use expression-controlled pitch, but Zoom explicitly specifies monophonic single-note operation; ID 22 does not provide a distinct B1Xon-style mono bass mode. |

### Project scope decisions (2026-12-25)

- **Z-Organ:** project task P1 `SYN-05` adds an opt-in, project-authored
  additive organ-style waveform to Mono Guitar Synth ID 52. Keep the current
  Saw default and the effect's disabled-by-default state. The project chooses
  its partial recipe and levels; the one-note input tracker remains
  monophonic. This is not a sample engine, not a polyphonic-tracking claim,
  and not a reproduction of Zoom's Upper/Lower or filter controls.
- **Defret:** keep as a separate bass-oriented Instrument simulation
  role-neighbor. The source names sensitivity, harmonic content, tone, and
  level but gives no transformation, pitch-glide, or transient model. The
  project-authored Bass Attack Softener at ID 166 compares fast and slow
  envelopes and softens the high band during attacks without pitch tracking;
  it cannot emulate fretless slides and does not claim Zoom DSP or sound
  parity. Its disabled-by-default browser route is verified with prerecorded
  guitar DI for signal routing, controls, reset, and on/off continuity. Native
  preset v11 stage-v1 validation and prepared-graph scene switching pass
  focused tests. Browser scene schema v22, local preset copy, and portable
  share persistence pass; the active Worklet applies base and scene values and
  restores the prior scene. Offline CLI and Windows live-host integration
  remain open. No recorded bass fixture or human listening has been verified,
  so usefulness for bass and correspondence to Defret remain open.
- **Bomber:** the project-authored Pick Burst role neighbor is implemented at
  Special ID 167 / display 168 and remains disabled by default. It triggers a
  centered filtered-noise one-shot from linked mono/stereo input peak. Project
  controls are Threshold −48…−6 dBFS (−24 default), Decay 80…1,200 ms (260 ms),
  Power 0…100% (35%), Tone 300…12,000 Hz (3,000 Hz, with an effective ceiling
  of min(12,000 Hz, 0.45 × sample rate)), Mix 0…100% (20%), and Level
  −24…+12 dB (−6 dB). The trigger rearms after 12 ms below 35% of threshold.
  Its bounded state, browser/native preset persistence, and resource
  measurements are in `EFFECTS_MATRIX.md` and `LATENCY_AND_QUALITY.md`. Zoom's
  HndGn / Arm / Bomb / Thndr labels do not define waveforms, envelopes, or
  timing; the project does not infer or claim those sounds, controls, DSP, or
  parity.

The source does not publish DSP algorithms or sound targets for the unmatched
behaviors. Each implementation needs focused audio tests and its own CPU,
memory, latency, and playback verification.

### Source

- [Zoom B1on / B1Xon Effect Types and Parameters (PDF, © 2014)](https://zoomcorp.com/media/documents/E_B1on_B1Xon_FX-list_100.pdf), printed pp. 3, 6–7, 13, 16–18, 24; checked 2026-12-25.
- [B1on support and firmware page](https://zoomcorp.com/en/us/multi-effects/bass-effects/b1on/b1on-support/), which lists System Version 1.30; the installed firmware on any unit is unknown.
