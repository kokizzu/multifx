# HeadRush

### Prime reverb controls and two tail scopes (REV-17, 2026-12-08)

The current [Prime downloads page](https://www.headrushfx.com/downloads.html)
lists User Guide v5.2, but its model-specific reverb control table could not
be read in this audit. The inspectable official [v4.1.0 guide](https://cdn.inmusicbrands.com/Software/SGEE/HeadRush%20Prime%20-%20User%20Guide%20-%20v4.1.0.pdf)
documents one Eleven Reverb example (Decay 65%, Tone 85%, Pre-Delay 39 ms,
Mix 55%, Tails Off/On); these are screen examples, not published defaults or
bounds. C-Verb names Reverb File, High Pass, Low Pass, Wet in dB, and Tails;
it is limited to one instance per rig and its IR length is up to 10 seconds.
Do not convert C-Verb Wet into percentage Mix or copy controls to other Prime
reverbs.

Prime distinguishes the per-effect Tails switch for block bypass from the
rig-level Tail control for rig changes. The guide says rig spillover does not
work with FX Loop in use or USB Audio enabled. v5.2.0 firmware notes (October
2026) do not report a reverb-control change; installed firmware remains
unknown. Current catalogues list seven Prime reverb models, but the reviewed
sources do not establish a control matrix for each.

## Prime

### Rig Width — project-authored global output control (2026-12-14)

The inspectable official [Prime User Guide v4.1.0](https://cdn.inmusicbrands.com/Software/SGEE/HeadRush%20Prime%20-%20User%20Guide%20-%20v4.1.0.pdf#page=19), §4.3.3 (printed p. 20), says Rig Width affects stereo signals only, with 0% producing mono and 100% using the full stereo field; mono signals are unaffected. It does not state the complete numeric bounds or intermediate response curve. Its §4.4.2 `Out (Guitar/Vocal)` description (printed p. 27) places Rig Width among output settings; it does not establish headphone or alternate-output coverage. The [current Downloads page](https://www.headrushfx.com/downloads) lists the v5.2 guide and firmware; the accessible v5.2.0 update notes do not revisit Rig Width, so unchanged v5.2 behavior is not established. Installed Prime firmware, DSP cost, and latency are unknown.

TabletFX adds a project-authored global output-width control outside the effect picker. Its project range is 0–100%: 0% sums stereo to mono, 100% is an exact no-op, and intermediate values linearly scale the mid/side signal. The browser and Windows WASAPI selected-effect host expose it; Windows accepts startup-only `--prime-rig-width 0..100`. Mono input is unchanged. This implementation adds 4 B of width state, no audio buffer, no processing allocation, and zero fixed sample latency. Its range and linear mapping between the manual's stated endpoints are project choices, not Prime settings or sound parity. The available local Guitar-TECHS test file is dual-mono, so browser playback verifies the mono endpoint but cannot demonstrate width changes on a stereo guitar recording; synthetic native/WASM tests cover the width math. See the [measurements](../LATENCY_AND_QUALITY.md).

### Advanced Block Edit Block Mix — project-authored control (2026-12-13)

The official [Prime Downloads page](https://www.headrushfx.com/downloads.html) currently lists the v5.2
firmware updater, release notes, and User Guide. The cumulative [v5.2.0
notes](https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf), dated October 2026, record that v5.0.0 added Block Mix
to Advanced Block Edit for blending a block's input and output signals. The
v5.1.0 history adds Phase Invert to address phase cancellation when using
Block Mix. The v5.2-specific change list does not revisit Block Mix; the
historical entry does not confirm unchanged behavior on a particular unit.
The notes do not publish numeric bounds, default, blend law, processing
placement, bypass/tail behavior, DSP cost, or latency. The compared Prime's
installed firmware is unknown.

TabletFX adds a project-authored linear wet/dry control to existing enabled
signal-chain stages: 0–100% processed signal, default 100%. At 0%, the effect
still processes so its state advances; bypass continues through the existing
bypass/tail path. The browser groups existing targets by effect category and
does not add picker rows. The final Output Level and Peak Limiter master stages
are excluded. Windows WASAPI exposes a startup-only `--block-mix-percent`
option for its selected effect. The enabled stage's original input uses
caller-owned scratch; the browser reuses its existing audio work/output
buffers. No vendor numeric, transition, algorithm, DSP, or sound parity is
claimed. See the [implementation measurements](../LATENCY_AND_QUALITY.md).


### Prime Looper Quantize Changes — project-authored mapping (2026-12-12)

HeadRush's [current downloads page](https://www.headrushfx.com/downloads.html) lists the Prime v5.2 User
Guide and firmware updater (checked 2026-12-12). The current v5.2 guide PDF was
not readable in this source pass. The inspectable official [Prime User Guide
v4.1.0](https://cdn.inmusicbrands.com/Software/SGEE/HeadRush%20Prime%20-%20User%20Guide%20-%20v4.1.0.pdf), §§4.14–4.14.1, documents 1/2 Speed and 2X Speed,
Global Tempo Sync and Global Tempo, including MIDI tempo receive when enabled
in Global Settings. The cumulative [v5.2.0 firmware notes](https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf),
released October 2026, retain the feature history and identify Quantize Changes
as introduced in v4.0.0: with Looper Global Tempo Sync enabled, Speed Change
applies on the next measure downbeat. The listed current version does not show
the compared unit's installed firmware.

TabletFX adds two independent project-authored options to the existing Phrase
Looper (picker ID 60): **Speed Tempo Sync** and **Quantize Changes**, both Off
by default. When both are enabled during active playback or overdubbing, a
request to toggle the existing full/half-speed mode is queued for the next
4/4 bar boundary on a local sample-frame clock. Its phase begins at the
looper's first processed frame; BPM uses the existing 40–300 BPM range and
120 BPM default. Record-start/stop grid quantization remains independent.
Changes while stopped are immediate; turning either option off or stopping
flushes a queued request. This implements only full ↔ half speed; there is no
2× Speed setting. The application has no shared song-position or MIDI-clock
input, and this mapping does not claim Prime timing, control, DSP, or sound
parity. The project adds 16 B of fixed state, no sample storage, no callback
allocation, and no fixed audio latency.


### Prime Looper 2× Speed — project-authored addition (2026-12-14)

HeadRush's [current downloads page](https://www.headrushfx.com/downloads.html) lists the Prime v5.2 User
Guide and firmware updater (checked 2026-12-14). The official v5.2 guide PDF is
listed but its feature pages were not readable in this source pass. The
inspectable official [Prime User Guide v4.1.0](https://cdn.inmusicbrands.com/Software/SGEE/HeadRush%20Prime%20-%20User%20Guide%20-%20v4.1.0.pdf), §4.14 (printed
p. 47 / PDF p. 46), documents the 1/2 Speed and 2X Speed controls. The
cumulative [v5.2.0 firmware notes](https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf), released October 2026,
retain the v4.0.0 Quantize Changes entry: with Looper Global Tempo Sync enabled,
Speed Change applies at the next measure downbeat. The current guide and notes
do not establish that the compared device runs v5.2 or that all behavior is
unchanged; installed firmware remains unknown.

TabletFX adds project-authored 2× playback speed to the existing Phrase Looper
(picker ID 60), with Normal as the default and Half Time, Normal, and 2× modes
mutually exclusive. Half Time keeps the existing project interpretation of
capturing every other input frame and playing at half speed. The new 2× mode
records every input frame normally, then advances two stored frames per output
frame; it is playback-only and does not preserve pitch. With both existing
Speed Tempo Sync and Quantize Changes enabled, active requests between any of
the three modes queue to the next local 4/4 measure; stopped changes apply
immediately. The local scheduler uses project BPM (40–300, 120 default) and
has no shared song-position or MIDI-clock input. It does not claim Prime timing,
settings, DSP, or sound parity.

Native and browser speed changes reuse the existing fixed loop buffers. Native
maximum-loop state is 3,072,336 B and active WASM state is 3,072,248 B in both
Normal and 2× modes. The change adds no sample storage, fixed algorithmic
latency, or process-time allocation. On Ryzen 9 5950X Release at 48 kHz stereo
with 128-frame callbacks, 30,000-call p95 use is 0.108375% at 1× and 0.105000%
at 2× (0/30,000 deadline misses in either profile); these are desktop
processor timings, not HeadRush DSP or target-device measurements.


### BBD Delay and Windows host route (2026-12-12)

The current Prime product page describes BBD Delay as inspired by the EHX
Deluxe Memory Man. Prime firmware v5.1 introduced Classic/Mod, and cumulative
v5.2.0 notes describe the two modes qualitatively without publishing numeric
control bounds/defaults, a feedback mapping, circuit topology, or DSP details.
The checked official sources do not establish the installed firmware or the
effect's exact algorithm. [Prime product page](https://www.headrushfx.com/products/prime/)
· [v5.2.0 firmware notes](https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf)
· [Prime downloads](https://www.headrushfx.com/downloads), checked 2026-12-12.

TabletFX's separate project-authored BBD Delay is at picker ID 147 / display
148 in Delay; it is not generic Delay ID 21's BBD mode. Its project defaults
are Classic, 350 ms, Feedback 0.35, and Mix 0.25, with ranges 1–2,000 ms and
0–1 for Feedback and Mix. Mod uses wet amplitude = Mix and dry gain
`sqrt(1-Mix²)`; the target gains ramp over 5 ms. Those are local design choices,
not Prime settings or proof of its level matching.

Windows WASAPI exposes the existing effect as `--effect prime-bbd-delay` with
startup-only controls. At 48 kHz stereo, native/WASM effect state is
768,152/768,104 B and fixed dry latency is zero. The Windows-host regression
matches the shared DSP on local 48,000-frame Guitar-TECHS DI with zero callback
allocations. A 20,000-callback Linux Release profile uses p50/p95/p99/p99.9/max
of 0.0551/0.0566/0.0574/0.3109/0.5516% of the 2.6667 ms callback budget; the
paired p95 increment over the limiter-only baseline is 0.0334%, with zero
deadline misses. The processor object is 5,976 B. These measurements describe
TabletFX's host path, not HeadRush DSP or Windows endpoint timing. Physical
Windows playback, human listening, device firmware, and target-device timing
remain unverified; no HeadRush/EHX settings, DSP, circuit, or sound parity is
claimed.

### Compressor-category gain-reduction meter (2026-12-11)

Official Prime firmware notes v5.1.0 (August 2026) add a Gain Reduction Meter
to effects in the **Compressor** category. The cumulative v5.2.0 notes
(October 2026) retain that feature. The notes do not specify its scale,
refresh rate, hold/decay behavior, makeup-gain reference, or algorithm, and do
not enumerate the category's compressor algorithms. The current Downloads page
lists the v5.2 User Guide and firmware; the firmware installed on the compared
Prime is unknown.

TabletFX adds a project-authored applied-attenuation readout to its five
existing Dynamics compressor rows: Pedal Compressor ID 5, Compressor ID 6,
Optical Compressor ID 23, FET Compressor ID 24, and three-band Compressor ID
45. The first four show current smoothed gain reduction excluding makeup gain;
the three-band row shows the greatest current reduction among unmuted bands,
excluding per-band and output levels. Disabled compressors report 0 dB. These
rows are existing project effects; this is category-level UI inspiration, not a
one-to-one Prime algorithm mapping or a claim about HeadRush's meter scale or
response.

Sources: [Prime v5.1.0 release notes](https://cdn.inmusicbrands.com/Software/SGEE/51/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.1.0.pdf),
[Prime v5.2.0 cumulative release notes](https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf),
and the [HeadRush Downloads page](https://www.headrushfx.com/downloads), checked
2026-12-11.

### Vocal Harmony synchronized root-guide route (2026-12-12)

HeadRush's current [Prime downloads page](https://www.headrushfx.com/downloads.html)
lists the v5.2 User Guide and firmware updater. The October 2026 v5.2.0
release notes say Vocal Harmony received improved pitch tracking and sound
quality in v5.0.0; v5.2.0 has no Vocal Harmony-specific change. The v5.2 guide
is listed, but its model-specific Vocal Harmony table could not be inspected
in this audit. Installed firmware is unknown.

The [guitar-control setup article](https://support.headrushfx.com/en/support/solutions/articles/69000839530-headrush-prime-controlling-the-vocal-harmony-effect-with-your-guitar)
says to select Auto-Src Guitar, set each voice to Auto mode, and choose among
Lowest, Lower, Low, Unison, High, Higher, or Highest. The [control overview](https://inmusicsupport.freshdesk.com/en/support/solutions/articles/69000855449-headrush-setup-and-troubleshooting-the-vocal-harmony-effect),
updated 2025-09-25, names Lead Level, Harmony Level, Humanize, Auto-Src, Scale
Key/Type, Octave Split, Delay Sync, Stereo, EQ, and four voice pages with
On/Off, Mode, Pitch, Level, Pan, Gender, Delay, and Smooth. Neither article
publishes numeric ranges/defaults, tracking latency, exact intervals, input-note
polyphony, DSP use, or algorithm details. The [signal-path guide](https://support.headrushfx.com/en/support/solutions/articles/69000834956-headrush-prime-what-are-the-new-signal-paths-for-rigs-)
describes separate guitar and vocal inputs for its guitar-and-vocal path.

TabletFX now exposes a project-authored guide-input mode on its existing
Diatonic Harmonizer (Pitch picker index 115). It consumes one synchronized
stereo stream: left is the vocal program, duplicated for stereo processing;
right is a monophonic guitar/root-note guide. With Learn enabled, the guide
selects the scale key while pitch tracking and harmony generation remain on
the vocal program. The normal program-input/manual-key mode remains the
default. Browser playback requires a stereo file or stream; Windows requires
one stereo WASAPI capture endpoint. It does not accept separately clocked
devices or identify chords from the guitar guide. This is functional
project-authored vocal-harmony coverage, not HeadRush's algorithm, settings,
four-voice control surface, tracking quality, or sound parity. Prime's exact
tracking/polyphony, control ranges/defaults, DSP use, and latency remain
unverified; installed firmware is unknown.

Native and browser/WASM processing reuse the harmonizer's existing tracker
scratch buffers. Windows reuses its preallocated 512-byte detector scratch;
the browser reuses the chain's existing 32,768-byte scratch region. The guide
adds a 4,096-sample history ring. See `LATENCY_AND_QUALITY.md` for measured
state, callback load, response bounds, and automated verification. These are
TabletFX measurements and do not characterize Prime hardware.

### Shimmer reverb direction and parameters (REV-10, 2026-12-08)

The Prime product catalogue lists **SHIMMER** in the Reverb family. The
reviewed current v5.2 source set does not expose a Shimmer-specific parameter
table, pitch direction, interval, defaults, or numeric ranges. Separate Prime
Pitch entries such as Drop and Octaves do not establish what Shimmer itself
does. Do not infer octave-down support from the name or assign controls from a
sibling HeadRush model. Exact installed firmware is unknown; no Prime-specific
DSP percentage or Shimmer latency figure was found.

Sources: [Prime product page](https://www.headrushfx.com/products/prime/)
and [HeadRush Downloads](https://www.headrushfx.com/downloads), checked
2026-12-08. The v5.2 guide is listed there; Shimmer-specific settings were not
verified in the reviewed materials.

### Acoustic Sim controls audit (2026-12-07)

- [x] The current Prime model catalogue lists **Acoustic Sim** and labels it
  “Inspired by Boss® Acoustic Simulator.” **Acoustic Pre** is a separate
  HeadRush Original model. The catalogue provides no Acoustic Sim control
  table, parameter names, numeric bounds, or defaults.
- [x] HeadRush Downloads currently lists Prime firmware 5.2 and the v5.2 User
  Guide. The v5.2 PDF endpoint was inaccessible through the research reader in
  this audit. The previously readable Prime v5.0.0 guide did not provide an
  Acoustic Sim-specific parameter table. Exact current Prime controls,
  firmware applicability, DSP cost, latency, and instance limits therefore
  remain unverified; do not infer BOSS controls from the inspiration label.
- [x] TabletFX already has a default-disabled, project-authored Acoustic
  Simulator at Instrument simulation ID 141 / display 142. Its body/character,
  resonance, attack/upper-harmonic, Mix, and Level controls are project choices.
  The source audit finds no additional control mapping that can be implemented
  safely from the published Prime evidence; no DSP or sound parity is claimed.
- [ ] Inspect an accessible official v5.2 guide copy or verify the installed
  Prime controls. Human listening, device comparison, and target-device timing
  remain manual.

Sources:

- [Current HeadRush Prime model catalogue](https://www.headrushfx.com/products/prime/)
- [Current HeadRush downloads, including Prime v5.2](https://www.headrushfx.com/downloads.html)
- [HeadRush Prime User Guide v5.0.0](https://cdn.inmusicbrands.com/Software/SGEE/5/HeadRush%20Prime%20-%20User%20Guide%20-%20v5.0.0.pdf)

### Drum Machine Count-In, Accent, and Fill Select controls

Prime User Guide v5.0.0 §4.11.3 (printed p. 46) documents an ON/OFF
**Count-In** setting: ON starts Drum Machine playback with a one-bar count-in;
OFF starts playback immediately. The guide also describes Auto-Tempo as resetting
tempo to a style's factory default when styles change, or retaining the previous
tempo when Auto-Tempo is off.

The same page documents four Accent controls. **Select** chooses the sound to
play when the Accent footswitch is pressed (the text gives kick, crash, and open
hi-hat as examples). **One-Shot ON** lets the selected sound finish after the
footswitch is released; **OFF** stops it on release. **Quantize** synchronizes
the sound to the current tempo, and **Volume** adjusts each accent. The pictured
`Kick & C1`, One-Shot ON, Quantize ON, and 100% Volume values are screen examples,
not published defaults. The guide does not provide a complete Select list,
numeric ranges/defaults, quantize grid, or trigger boundary. HeadRush's downloads
page lists the v5.2 guide and firmware; the v5.2 notes do not mention a Drum
Machine change, which does not establish that v5.0 controls persisted unchanged.
Installed firmware is unknown.

TabletFX's project-authored Drum Machine at Loop & performance ID 127 has both
**Start pattern** and **Count-In + Start (1 bar)** actions. It also has separate
**Accent Select**, **One-Shot**, **Quantize**, and **Accent Volume** controls.
Its Accent Select offers the project's synthesized Kick, Snare, Hi-hat, Tom,
and Crash voices; these are not Prime's Select list or BFD kit samples.
One-Shot defaults on, Quantize defaults off for immediate response, and Accent
Volume defaults to 100%; all are project defaults, not Prime settings. The
project's Quantize interpretation is the next quarter-note beat while its
pattern is running, and immediate playback while stopped. Accent Volume is
separate from the existing overall drum-kit Volume.

The project's One-Shot Off release uses a 2 ms linear output fade to avoid a
click; this duration is a local design choice. Assistive-technology click
activation holds the accent for at least 60 ms because it has no separate
pointer-up or key-up event. Native and WASM regressions verify both release
modes, accessible activation, volume scaling, and the browser control-to-audio
path. At the Accent checkpoint it owned 49,560 B natively and reported 49,536 B
in WASM; disabled memory was 0 B. The added accent control state had no
processing allocation or fixed latency. The later Fill Select checkpoint adds
8 B native and 16 B active WASM state, for current totals of 49,568 B and
49,552 B; disabled state remains 0 B, with no new processing allocation or
fixed latency. Human listening, installed firmware confirmation,
physical-device comparison, and target-system checks remain open.

Count-In uses the project's synthesized kick/hat voices, then begins its own
pattern; it adds no sample buffer or fixed audio latency. Prime User Guide
v5.0.0 §4.11.3 (printed pp. 46–47) also documents **Fill Select** choices:
`Rnd-Rob` plays available fills in list order, `Random` chooses a fill at
random, and numbered choices such as `1/4` and `1/2` choose a specific fill.
The enable boxes select which fills are available to Random and Round Robin.
The pictured interface has eight slots with four enabled; this is a screen
example, not evidence of a universal factory fill count, enabled set, or
default. The current HeadRush downloads page lists a v5.2 guide and firmware;
the v5.2.0 notes do not describe a Fill Select change, which does not establish
that v5.0 controls are unchanged on every v5.2 unit. Installed firmware is
unknown.

TabletFX's separate project-authored generator offers four original fill
variations, Fixed / Round-robin / Random selection, and an enabled-fill mask.
Its project defaults are Fixed Fill 1 with all four authored fills enabled; an
empty mask falls back to the selected fixed fill. Auto Fill uses the same
selection mode. The number, sounds, defaults, mask fallback, and transition
behavior are project choices, not copies of Prime fills or settings. TabletFX
does not use Prime/BFD samples or factory patterns and does not claim Prime
algorithm, DSP, settings, or sound parity. Pattern-transition / Next Pattern
behavior remains outside this fill-selection implementation. Human listening,
installed firmware confirmation, physical-device comparison, and target-system
checks remain open; automated test and performance results are recorded in the
implementation checklist and latency report.

Sources:

- [Prime User Guide v5.0.0 (PDF)](https://cdn.inmusicbrands.com/Software/SGEE/5/HeadRush%20Prime%20-%20User%20Guide%20-%20v5.0.0.pdf)
- [Prime firmware update notes v5.2.0](https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf)
- [Current HeadRush downloads (v5.2 guide listed)](https://www.headrushfx.com/downloads)
- [HeadRush Drum Machine setup and troubleshooting](https://support.headrushfx.com/en/support/solutions/articles/69000875010-headrush-fx-drum-machine-setup-and-troubleshooting)

### Next Pattern modes and Outro (2026-12-10)

Prime User Guide v5.0.0 §4.11.3 (printed pp. 46–47) documents the **Bridge**,
**Fill**, and **Fill Hold** Next Pattern modes. Bridge uses a short press for a
fill that stays on the current pattern; holding through the bar boundary enters
the Bridge transition, and release advances to the next pattern. Fill uses a
short press for a fill that advances, while holding through the current bar
keeps the current pattern. Fill Hold uses a short press for a fill that stays,
while holding through the current bar advances. A double press requests the
Outro and stops playback in any mode. The guide does not define TabletFX's
project Parts, generated fills, Outro content, timing implementation, or
numeric defaults. The current Downloads page lists the v5.2 guide and firmware;
the cumulative v5.2 notes do not identify a Next Pattern change, which does not
prove control continuity. Installed firmware is unknown.

TabletFX implements these gestures in the existing project-authored Drum
Machine at Loop & performance ID 127. Bridge is the project default. Its Parts,
fills, and Outro are original synthesized content, not Prime patterns or BFD
assets. The legacy Fill-button path keeps its existing behavior. Native tests
cover press/release/hold transitions, mode-independent Outro, stopped presses,
reset, no processing allocation, and canceled-tap Round-robin/Random state.
HeadlessChrome Play on the existing prerecorded stereo Guitar-TECHS DI checks
Part transition, long-hold and pointer-cancel continuation, and Outro stop/tail.
The browser verifies the gestures and Outro signal separately; exact canceled
selection-state preservation is covered by deterministic native tests. These
checks establish project behavior only, not Prime DSP, settings, or sound
parity. Automated performance and remaining manual/device checks are recorded
in `IMPLEMENTATION_CHECKLIST.md` and `LATENCY_AND_QUALITY.md`.

Sources:

- [Prime User Guide v5.0.0, §4.11.3](https://cdn.inmusicbrands.com/Software/SGEE/5/HeadRush%20Prime%20-%20User%20Guide%20-%20v5.0.0.pdf)
- [Prime firmware update notes v5.2.0](https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf)
- [Current HeadRush Downloads](https://www.headrushfx.com/downloads)

### Drum Machine hold-to-mute (2026-12-15)

Prime User Guide v5.0.0 §4.11.2 (printed p. 45) says to hold the **MUTE**
footswitch to temporarily mute the Drum Machine output; Stop is a separate
action. The current HeadRush Drum Machine support article identifies MIDI CC
#46 as **Drum Machine - Mute**. The official Downloads page lists the v5.2
guide and update notes, but the current guide's relevant body text was not
verifiable in the accessible copy, and the cumulative v5.2 notes do not define
mute release timing or interactions with Count-In, Fill, or Next Pattern.
Installed Prime firmware is unknown. These sources establish a hold-style
mute action and a MIDI control number, not the precise release edge or routing
scope of the hardware output.

TabletFX adds a project-authored momentary **Mute drums (hold)** control to the
existing Drum Machine at Loop & performance ID 127. It suppresses generated
drum voices while leaving the incoming guitar signal and pattern progression
running, then unmutes on release. Browser pointer cancellation/lost capture,
focus loss, keyboard Space/Enter, and assistive-technology click activation
release the control safely. The Windows live host uses hold M to mute; Space
remains the accent trigger. This is not a new picker effect and does not claim Prime
mute timing, DSP, settings, or sound parity. Automated signal-path and resource
checks are recorded in `IMPLEMENTATION_CHECKLIST.md` and
`LATENCY_AND_QUALITY.md`; physical Prime/Windows playback and listening remain
manual.

Sources:

- [Prime User Guide v5.0.0, §4.11.2 (PDF)](https://cdn.inmusicbrands.com/Software/SGEE/5/HeadRush%20Prime%20-%20User%20Guide%20-%20v5.0.0.pdf)
- [HeadRush Drum Machine setup and troubleshooting](https://support.headrushfx.com/en/support/solutions/articles/69000875010-headrush-fx-drum-machine-setup-and-troubleshooting)
- [HeadRush Prime downloads and v5.2 materials](https://www.headrushfx.com/downloads.html)

### Eleven Reverb

The official Prime effect list includes **Eleven Reverb**. The Prime User Guide v5.0.0 names these controls: **Decay**, **Tone**, **Pre-Delay**, **Mix**, and **Tails**. Values visible in the guide are screen examples; they do not establish parameter bounds or defaults. No numeric ranges or defaults were verified for these controls.

The official downloads page lists a Prime User Guide v5.2. The exact v5.2.0 PDF was downloaded and text-extracted on 2026-12-04 (87 pages; 11,709,295 bytes; SHA-256 `9f64092228bc99eac206e9dea25ba4c8c9d6c20b9dd5f1af26636c43cdc57a4e`). Printed pp. 22–30 give generic block-editing guidance, not an Eleven Reverb control table. The extracted guide therefore does not establish v5.2 control continuity; installed Prime firmware remains unknown.

TabletFX has a project-authored Hall-engine wrapper at picker ID 143 / display 144 in **Reverb**, disabled by default. Its project defaults are Decay 3.0 s, Tone 0.55, Pre-Delay 20 ms, Mix 0.25, and Tails on; these values and all bounds are implementation choices, not values copied from the Prime screen. Native tests, local prerecorded Guitar-TECHS DI browser/WASM Play, Windows MinGW cross-build, and desktop CPU/memory measurements pass. This is control-role coverage only; it does not claim HeadRush's Eleven Reverb algorithm, DSP, topology, settings, or sound parity. Human listening, physical-device comparison, target-device performance, installed firmware, and v5.2 control continuity remain unverified.

Sources:

- [HeadRush Prime product page and model list](https://www.headrushfx.com/products/prime/)
- [HeadRush Prime User Guide v5.0.0 (PDF)](https://cdn.inmusicbrands.com/Software/SGEE/5/HeadRush%20Prime%20-%20User%20Guide%20-%20v5.0.0.pdf)
- [HeadRush Prime User Guide v5.2.0 (PDF)](https://cdn.inmusicbrands.com/Software/SGEE/52/HeadRush%20Prime%20-%20User%20Guide%20-%20v5.2.0.pdf)
- [HeadRush downloads (v5.2 guide listed)](https://www.headrushfx.com/downloads)

### Splicer — Rhythmic FX

HeadRush Prime firmware v4.0.0 added **Splicer** to the new Rhythmic FX
category. The current Prime product page lists it as a HeadRush Original. The
current downloads page lists Prime firmware 5.2 and its v5.2 user guide. The
exact v5.2.0 guide was text-extracted on 2026-12-04; a full-text search found no
occurrence of “Splicer” or the other new model names below.

The extracted v5.2.0 guide's printed pp. 22–30 cover only general block editing
and common parameter categories; the guide contains no Splicer-specific entry or
effect table. Its processing behavior, controls, ranges/defaults, DSP cost, and
block or placement limits remain undocumented in the checked official sources.
These details are unknown; the model listing alone does not establish how the
effect sounds or works.

Sources:

- [HeadRush Prime firmware update notes v4.1.1 (includes the v4.0.0 changelog)](https://cdn.inmusicbrands.com/Software/SGEE/FW/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v4.1.1.pdf)
- [HeadRush Prime User Guide v4.0.0 (PDF)](https://cdn.inmusicbrands.com/HeadRush/FW/4/Finalized%20User%20Guides/HeadRush%20Prime%20-%20User%20Guide%20-%20v4.0.0.pdf)
- [Current HeadRush Prime product page and FX list](https://www.headrushfx.com/prime)
- [Current HeadRush downloads](https://www.headrushfx.com/downloads)

### Synth, rhythmic, and reverb model scope

HeadRush's Prime firmware v3.2.0 notes, dated for release on 2024-08-08, add
Hybrid Synth, Electric Piano, and DB-33 Organ as HeadRush Original blocks in
the Synth category. The same notes say that each block has an on-device
contextual information dialog, but they do not publish the dialog contents.
Prime firmware v4.0.0, released in November 2024, adds Spring Guru to Reverb,
Kill Seq and Splicer to Rhythmic FX, and Arpeggiator controls to those three
synth blocks. The exact v5.2.0 User Guide was text-extracted on 2026-12-04; its
pp. 22–30 give generic block-editing instructions, and full-text search found no
occurrence of these model names. The current v5.2.0 update notes, released in
October 2026, record NAM A2 changes and general fixes/performance improvements;
they do not record changes to these effects. The installed firmware on a
particular Prime is unknown.

The official Prime catalogue calls Spring Guru, Kill Seq, Splicer, Hybrid
Synth, Electric Piano, and DB-33 Organ HeadRush Originals. Across the checked
official release notes, guide text, and catalogue, their model-specific
algorithms, control names, ranges, defaults, DSP costs, and block limits remain
undocumented. The v4.0.0 note confirms Arpeggiator controls exist on the three
synth blocks but gives no arpeggiator pattern, note-order, rate, gate, trigger,
or control details. These records establish model names and categories, not
implementation behavior or project parity.

The current Prime catalogue also lists `SPRING REVERB`, described as inspired
by Fender Spring Reverb, and `Spring Guru`, a HeadRush Original. HeadRush
Downloads lists Prime firmware and a User Guide v5.2. The checked public
catalogue confirms the two names and the inspiration label; no per-model
spring parameter table, numeric bounds/defaults, DSP cost, or latency figure
was verified in the current guide materials. Firmware v4.0 introduced Spring
Guru; a particular unit's installed firmware is unknown. Do not treat the
inspiration label or the separate Spring Guru name as evidence of algorithm,
control, or sound parity.

Sources: [Prime model catalogue](https://www.headrushfx.com/prime) — checked 2026-12-08; [HeadRush Downloads](https://www.headrushfx.com/downloads) — Prime v5.2 guide/firmware listing.

### Named pitch models

The current Prime catalogue lists these pitch models and inspirations:

- **Up Tune** — HeadRush Original.
- **Chord Wham** — inspired by DigiTech Whammy (Polyphonic).
- **Drop Tune** — inspired by DigiTech Drop.
- **Harm** — inspired by DigiTech Whammy (Harmony).
- **Octaves** — inspired by BOSS OC-2 Octave.
- **Octaves Up** and **Smart Harm** — HeadRush Originals.
- **Wham** — inspired by DigiTech Whammy (Classic).

The catalogue labels the Pitch category as “7” while presenting eight model
cards. Treat that count as inconsistent. Its inspiration labels do not
establish the models' control sets, note-tracking/polyphonic behavior, latency,
or simultaneous availability, and do not justify transferring a reference
pedal's specifications.

Prime firmware v5.0.0 (December 2025) adds Up Tune to Pitch FX and says Drop
Tune received improved tracking, sound quality, and additional interval
settings; it does not name the intervals or give ranges/defaults. Firmware
v5.0.1 (December 2025) adds a Drop Tune **Mode** control: **Legacy** uses the
pre-v5.0.0 algorithm, while **Refined** uses the v5.0.0 algorithm described as
improving tracking speed and overall tonal quality. The notes give no default
for Mode or interval bounds. The cumulative v5.2.0 PDF includes historical
release sections: its v5.2.0-specific section (printed pp. 3–4) covers NAM A2
support and fixes, with no new Up Tune or Drop Tune controls or behavior; its
historical v5.0.0 section (printed pp. 5–6) records Up Tune's addition and Drop
Tune improvements. For the other named pitch models, the checked official
documents provide names and inspirations only.

**Freshness check (2026-12-10):** HeadRush's current Prime product page lists
Up Tune as inspired by a HeadRush Original and publishes no parameter table;
Downloads lists Prime firmware v5.2.0 and the v5.2 User Guide. The v5.2.0
specific changelog section identifies October 2026 as its release date and
covers NAM A2 support/fixes, with no new Up Tune or Drop Tune controls or
behavior. The cumulative PDF's historical v5.0.0 section does record Up Tune's
introduction and Drop Tune improvements. The v5.2.0 guide's direct PDF remains
inaccessible to the current reader; the copy text-extracted on 2026-12-04
contains generic editing guidance on printed pp. 22–30 and no model-specific Up
Tune table. Exact Up Tune intervals/range, defaults, mix, input-note handling,
polyphony, latency, DSP, and restrictions remain unknown. Existing project
transposition is broad functional coverage only; no separate Up Tune row or
guessed Prime algorithm is justified by these sources.

**Freshness check (2026-12-13):** The official [Prime product page](https://www.headrushfx.com/products/prime/)
and [Downloads page](https://www.headrushfx.com/downloads) were rechecked. The Up Tune model card
still labels it “HeadRush Original” and publishes no parameter table; Downloads
lists the v5.2.0 updater, notes, and User Guide. The official [v5.2.0 notes](https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf)
identify October 2026 as the release and limit the current-version section to
NAM A2 enhancements, fixes, and general improvements; they do not announce an
Up Tune change. Their historical v5.0.0 section records Up Tune's addition.
The [v5.2.0 guide](https://cdn.inmusicbrands.com/Software/SGEE/52/HeadRush%20Prime%20-%20User%20Guide%20-%20v5.2.0.pdf) remains listed, but its direct PDF was not
readable in this source reader. The local text extraction checked 2026-12-04
contains generic editing guidance on printed pp. 22–30 and no Up Tune table.
Exact Up Tune intervals/range, defaults, Mix, input-note handling/polyphony,
latency, DSP, and restrictions remain unknown. Existing project pitch shifting
is broad functional coverage only; these sources do not justify a separate
implementation or a Prime parity claim.

**Freshness check (2026-12-24):** the current official [Prime Downloads page](https://www.headrushfx.com/downloads)
still lists firmware v5.2 and the v5.2 User Guide; the official [v5.2.0
release notes](https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf)
identify October 2026 and limit current-version changes to NAM A2 enhancements,
fixes, and general improvements. The [current Prime product catalogue](https://www.headrushfx.com/products/prime/)
still lists Up Tune as a HeadRush Original and provides no parameter table. The
listed [v5.2 User Guide](https://cdn.inmusicbrands.com/Software/SGEE/52/HeadRush%20Prime%20-%20User%20Guide%20-%20v5.2.0.pdf)
could not be opened by this source reader, so its contents remain unverified.
No new Up Tune controls, ranges, defaults, input-note handling, polyphony,
latency, or DSP information is available; the existing documentation-limited
conclusion stands.

Sources:

- [Prime and Core firmware v3.2.0 announcement (release planned 2024-08-08)](https://support.headrushfx.com/en/support/solutions/articles/69000858120-headrush-prime-and-core-what-s-new-in-firmware-v3-2-)
- [Prime firmware v4.0.0 update notes (released November 2024)](https://cdn.inmusicbrands.com/HeadRush/FW/4/Finalized%20Update%20Guide%20and%20Change%20Notes%20PDFs/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v4.0.0.pdf)
- [Prime User Guide v4.0.0](https://cdn.inmusicbrands.com/HeadRush/FW/4/Finalized%20User%20Guides/HeadRush%20Prime%20-%20User%20Guide%20-%20v4.0.0.pdf)
- [Prime firmware v5.0.0 update notes (December 2025)](https://cdn.inmusicbrands.com/Software/SGEE/5/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.0.0.pdf)
- [Prime firmware v5.0.1 update notes (December 2025)](https://cdn.inmusicbrands.com/Software/SGEE/501/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.0.1.pdf)
- [Prime firmware v5.2.0 update notes (October 2026)](https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf)

## Reverb: C-Verb

HeadRush added C-Verb, its convolution reverb IR loader, in Prime firmware
4.1.0, with more than 50 factory reverb IR files. The current Prime model
catalogue still lists C Verb in its Reverb category. The v5.2.0 firmware notes
(October 2026) list NAM A2 enhancements and fixes, but no C-Verb-specific
change. The v5.2.0 guide was text-extracted; printed pp. 22–30 provide generic
block-editing guidance, not a C-Verb-specific table. The detailed control
evidence below is from the v5.0.0 guide.

The v5.0.0 guide §4.4.2 (printed p. 25) documents `Preset`, `Reverb File`,
`High Pass`, `Low Pass`, `Wet`, and `Tails`. It accepts WAV, AIF, and OPUS
reverb IR files. Only one C-Verb can be loaded per rig; a multichannel IR uses
its first two channels; supported IRs are at most 10 seconds; and CPU use varies
with IR length. The screenshot's Chamber values are examples, not documented
defaults. The guide publishes no numeric control ranges, filter topology, or
convolution implementation details.

### Existing project coverage and remaining differences

TabletFX already has a project-authored convolution reverb at Reverb ID 58. It
overlaps C-Verb's documented High Pass and Low Pass roles and exposes project-
defined wet filters, Wet Level, Mix, and per-block Tails. TabletFX's Tails On
keeps its stored wet tail audible during block bypass; the v5.0.0 Prime guide
names `Tails` but does not describe its behavior. The guide also does not define
whether its `Wet` control corresponds to a separate wet level, dry/wet Mix, or
both, so these are role overlaps rather than control equivalence.

The Prime v5.0.0 guide's one-C-Verb-per-rig limit applies to Prime; it does not
establish a matching TabletFX chain limit. TabletFX accepts supported local WAV
and uncompressed AIFF/AIF IRs with one to eight source channels and uses
the first two for stereo output. AIFF accepts signed PCM 8/16/24/32-bit and is
capped at 10 seconds; compressed AIFF-C remains unsupported; bounded single-stream
Ogg Opus is available only in browser/WASM (mapping family 0 or 1, one to eight
channels, at most 8 MiB and 10 seconds). Native/offline and Windows live Opus
decoding remain unsupported. The native The native
AIFF reader streams in 4,096-frame blocks and retains only selected output
channels; the browser also creates only the selected one/two-channel
AudioBuffer. Neither path performs cross-channel matrix convolution. Mono
IRs feed both output channels, while stereo kernels remain independent. Its
480,000-frame ceiling is 10 seconds at 48 kHz. An earlier project prototype used
1,024-frame partitions, adding 21.33 ms of algorithmic latency, and its
79.43% p95 / 108.17% p99.9 callback measurements are historical. The current
nonuniform overlap-add engine uses a direct 128-frame head, 128-frame middle
partitions, and 4,096-frame tail partitions; measured fixed algorithmic latency
is 0 frames. The latest maximum-length stereo run on a Ryzen 9 5950X measured
4.7405% p50 / 13.1122% p95 / 59.1417% p99 / 80.4326% p99.9 / 90.7184% maximum
of a 2.667 ms callback. That recorded maximum was below one callback budget in
the tested run; glitch-free target-device playback is not guaranteed. Prime's
guide only says CPU use varies with IR length; it gives no comparable latency
or CPU measurement. TabletFX has no Prime factory IR assets or cross-rig
spillover, and makes no HeadRush DSP, algorithm, or sound-parity claim.

Windows live WASAPI coverage is separately limited to WAV and uncompressed AIFF/AIF IRs up to two seconds and endpoint rates up to 48 kHz. The unrestricted 10-second stereo profile used 15,888,856 B and missed the 2.666667 ms deadline twice in 20,000 calls, so the shorter live cap is project-specific. The dense supported two-second stereo profile uses 3,565,080 B. Four repeated Linux Release runs had zero deadline misses and zero callback allocations (p95 2.9408–3.3439%; maximum 66.5268–83.5459%). These processor-call results do not guarantee Windows endpoint timing; host tests and MinGW build pass, while physical endpoint playback and listening remain manual.

Sources:

- [Prime model catalogue](https://www.headrushfx.com/products/prime/)
- [Prime firmware v4.1.0 update notes](https://cdn.inmusicbrands.com/Software/SGEE/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v4.1.0.pdf)
- [Prime firmware v5.2.0 update notes](https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf)
- [Prime User Guide v5.0.0](https://cdn.inmusicbrands.com/Software/SGEE/5/HeadRush%20Prime%20-%20User%20Guide%20-%20v5.0.0.pdf)
- [Prime User Guide v5.2.0](https://cdn.inmusicbrands.com/Software/SGEE/52/HeadRush%20Prime%20-%20User%20Guide%20-%20v5.2.0.pdf)
- [Current HeadRush Prime product page and model list](https://www.headrushfx.com/prime)
- [Current HeadRush downloads, including the v5.2 guide](https://www.headrushfx.com/downloads)
