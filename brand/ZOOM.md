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
| Z-Organ | Organ simulation; not evidence of an organ sample engine or polyphonic tracking. Marked as a Ver. 1.2 addition. | Upper 0–100; Lower 0–100; Dry 0–100; HPF 0–10; LPF 0–10; Level 0–150. |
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

### Source

- [Zoom B1on / B1Xon Effect Types and Parameters (PDF, © 2014)](https://zoomcorp.com/media/documents/E_B1on_B1Xon_FX-list_100.pdf), printed pp. 3, 6–7, 13, 16–17; checked 2026-12-25.
