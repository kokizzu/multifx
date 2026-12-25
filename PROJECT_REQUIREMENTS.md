# TabletFX Project Requirements

This file records the durable scope and acceptance criteria for the flagship
effects implementation. Detailed audio-runtime measurements belong in
`DSP_PERFORMANCE_REQUIREMENTS.md` and `LATENCY_AND_QUALITY.md`; per-effect
completion and manual-test status belong in `IMPLEMENTATION_CHECKLIST.md`.

## Scope

Build a categorized, low-latency multi-effects processor informed by the
documented capabilities of these flagship units:

- Melofty AXOM MAX
- Fender Tone Master Pro
- Line 6 Helix Stadium XL
- Fractal FM9 Mark II Turbo
- HeadRush Prime
- XRecer XR1

Use exact-model manufacturer manuals, current model lists, official product
pages, firmware notes, and software documentation. Record the source revision
and firmware applicability for each claim. Distinguish documented controls and
behavior from project-authored choices. Preserve unresolved ranges, defaults,
latency, algorithm behavior, and model applicability as unknown. Do not claim
vendor DSP, control, preset, or sound parity without evidence.

Implement useful, independently documented effects in their proper picker
categories. Reuse the existing effect architecture and stable IDs where possible.
The browser picker must show the same effect categories as the native catalog.
Keep parameter labels, units, defaults, bounds, smoothing, channel behavior,
latency, and memory reporting aligned across the interface and DSP.

## Flagship UI and flow fidelity

Flagship UI/UX similarity is a product requirement, not only a generic
usability review. Recreate useful layouts and interaction flows from the exact
models named above. The primary references are Melofty AXOM MAX, Fender Tone
Master Pro, Line 6 Helix Stadium XL, Fractal FM9 Mark II Turbo, HeadRush Prime,
and XRecer XR1. Include the previously named HX Effects and BOSS GT-1000CORE
where their actual interfaces provide relevant evidence. Also retain the
previously named Neural DSP Quad Cortex, appropriate Zoom modelers, and
Morningstar controllers as supplemental display/footswitch references. Resolve
the exact Zoom and Morningstar models before making model-specific claims;
Morningstar is a controller reference, not an effect engine. Build a crosswalk
that records each pattern, exact model, manual/app/firmware revision, source
evidence, and its project implementation status. Treat seller photographs as
appearance evidence only; do not infer undocumented interaction behavior.

The crosswalk and browser review must cover preset/setlist navigation, the
signal-chain view, categorized effect discovery, block add/edit/reorder/bypass
and replacement, parameter editing, scenes/snapshots, individual footswitch
display/label/state and assignment where documented, perform/live state
feedback, save/copy/undo/import/export, audio input/output setup, and
responsive tablet/desktop/phone use. Preserve recognizable flagship
workflow patterns where evidence supports them, while using project-owned
branding and assets. Keep every visible control connected to real state and
make active, saved, bypassed, unavailable, and measured/unmeasured states clear.

Finish the browser/WASM interface first, including its local-audio Play path,
before designing graphical Linux and Windows flows and then the Android app
UI. A Linux or Windows command-line host is not a completed graphical UI, and
the current Android Oboe callback layer is not an Android app. Review each
flow against the evidence crosswalk and an explicit revision checklist. Keep
screenshots and video outside Git. For each review cycle, add the literal
`-revied` suffix to the exact evidence file under review; after revising and
validating that flow, delete only that reviewed file, update its checkbox, and
capture fresh evidence for the next flow. Never copy manufacturer artwork or
brand marks.

## Mono Guitar Synth saved state

- Native preset schema v11 accepts Mono Guitar Synth effect versions 1 and 2
  with the complete 30-control typed state: waveform (`sine`, `triangle`,
  `sawtooth`, `square`, project-authored `pwm`, and, in v2 only,
  project-authored `organ`), blend/level/gate/envelope/portamento,
  arpeggiator enable/count/division/tempo/gate/release, and all 16 semitone
  steps. Version 1 continues to reject the v2-only organ choice. Named scene
  overrides may change those same typed fields and must validate the merged
  base-plus-scene values before a graph is prepared.
- Browser scene storage advances from v20 to v21 and retains v20 import
  compatibility. A v20 scene accepts only the original five waveform choices;
  v21 adds `organ`. Existing v19 and older scenes have no Mono Guitar Synth
  snapshot; load them without inventing old synth settings. Newly captured
  scenes store the complete 30-control snapshot and round-trip it through
  local storage and portable scene export/import.
- Browser preset schema v11 supports the same v1 and v2 stages and scene
  overrides. Saved local copies, diagnostics, and reviewed portable shares
  preserve all 30 controls; Apply sends validated values through the existing
  prepared Worklet transition. Keep the normal project defaults when an older
  preset has no synth stage.
- When live configuration changes, blend from the previous processed signal to
  the new synth state over 256 audio frames. Keep this transition in the
  existing processor: add no audio buffer, fixed latency, or callback
  allocation. The transition state adds 32 B to the synth. Verify saved-scene
  Apply and return on local prerecorded guitar with no silent blocks and a
  bounded adjacent-sample step; record CPU as measured or unknown.
- Keep the synth and its arpeggiator disabled by default. PWM is the
  project-authored value at waveform index 4; it does not establish vendor
  parameter parity. Additive organ is the project-authored waveform value 5:
  six sine partials at 1×/2×/3×/4×/6×/8× tracked pitch, with weights
  0.52/0.20/0.12/0.08/0.05/0.03. Omit each partial at or above Nyquist. A
  shared read-only 512-float lookup table adds no per-instance buffer or
  process allocation; the selected waveform adds no fixed audio latency. Keep
  Saw and effect-disabled defaults. This is not a sample-based organ, does not
  alter the monophonic tracker, and makes no Zoom Z-Organ engine, controls,
  tracking, or sound-parity claim. Measure the active organ processor against
  Saw on the same callback workload before publishing CPU percentages. The
  existing detector's response window and tracking limitations stay explicit.

## Platforms and playback

- Keep the shared DSP usable by Android, Linux, and Windows hosts.
- Build and test the Windows implementation as well as the Android/Linux paths;
  a MinGW cross-build verifies compilation but does not replace Windows device
  testing.
- Support a browser/WebAssembly test path using existing prerecorded plain
  guitar DI audio. The user must be able to select and play the audio through an
  effect chain and hear or capture the processed result.
- Add an optional browser practice workflow for local source separation. It
  must accept a user-selected local audio file, separate the 12 DeFormer
  instrument-family stems, let the user isolate a stem such as electric guitar,
  and play it through the existing shared Float32 AudioWorklet chain. Add
  playhead-marked A/B loop points that repeat on the same audio source without
  stopping/recreating the Worklet or inserting a silent block. Full-file play
  remains the default, and all marker/loop state resets when a new source file
  is selected.
- DeFormer is opt-in and must remain outside the audio callback. Do not bundle
  its source, dependencies, or weights, and do not install or download them
  automatically. Require an explicit user-provided local DeFormer checkout and
  checkpoint; reject remote checkpoint URLs. Any uploaded audio goes only to a
  loopback service bound to 127.0.0.1, with bounded input size/duration,
  safe temporary output files, and explicit cleanup. When the local runtime is
  unavailable, show that separation is unavailable while keeping local file
  playback and A/B looping usable. DeFormer's code and model weights are
  CC-BY-NC 4.0, so do not redistribute them as part of TabletFX; see the
  [official repository](https://github.com/facebookresearch/DeFormer) and
  [checkpoint/model card](https://huggingface.co/facebook/DeFormer).
- Keep only the currently selected stem decoded in the browser where practical.
  Separation output must preserve source sample rate, channel layout, frame
  count, and alignment so A/B points refer to the same audio positions on every
  stem. DeFormer expects stereo, so expand mono input for inference and restore
  the separated stems to mono afterward. Report model-load, inference, and
  full-processing wall time, process CPU seconds/percentage of one CPU core,
  and peak host/accelerator memory for an actual locally supplied model; do not
  infer device performance from the published model size or training
  environment. The offline separation path adds 0% audio-callback DSP.
- Browser NAM import is an explicit local-file action, capped at 16 MiB and
  limited to the runtime's validated A2 model shapes and sample rate. Verify
  the model's supported architecture and any claimed `weights_hash`; show the
  exact selected-file SHA-256 for provenance. Load or replace only while
  playback is stopped, begin bypassed, and process in place in the existing
  Float32 chain after pedal stages and before output DSP. Enabling/bypassing
  uses the existing 256-frame transition. The current bypass path keeps the
  recurrent model state warm and therefore continues to incur normal inference
  CPU. Do not add a chain-sized buffer or per-effect PCM conversion. Browser
  saved browser presets may contain at most two trailing NAM stages. Bind each
  stage by stable stage ID to its exact-hash model asset and its own Full/Lite,
  enable, input-compensation, Tone Tilt, normalization, and Amp EQ values.
  The browser's loaded-copy editor captures supported per-stage NAM changes in
  the preset base and named scenes by stable stage ID, then preserves those
  values and exact asset hashes through local IndexedDB save and reopen. This
  edit and persistence path adds 0% audio-callback DSP, 0 B callback audio
  memory, no endpoint/inter-effect conversion, and no playback latency; an
  explicit Apply remains on the existing prepared Worklet transition path.
  Supported built-in stage order is editable only within the existing pipeline
  and extra-effect passes; cross-pass moves are rejected and NAM stages stay
  final. A changed order applies while playback is stopped. The Worklet builds
  bounded `Uint16Array` schedules off the audio callback and uses them in the
  existing shared Float32 chain; the default order remains unchanged. This adds
  no DSP stage, audio buffer, or fixed latency. The schedule payload is 360 B
  at the current 168-effect layout, plus JavaScript object metadata. The
  callback CPU delta from indexed schedule reads is unmeasured.
  From a verified model already in the browser-local library, the editor can
  also add a new bypassed NAM stage to a separate saved-preset copy when the
  graph and two-slot limits allow it. Require exact SHA-256, user-entered
  provenance, and a unique stable stage ID; preserve existing stages, scene
  bindings, and attachments. Reject missing or mismatched models before Apply
  changes audio. This copy-edit path adds no callback DSP, callback audio
  memory, PCM conversion, or playback latency.
  Deduplicate identical local model bytes by hash and keep those bytes in the
  local library rather than shared preset JSON. Restore or prewarm models only
  while playback is stopped. Apply preset and scene changes at a Worklet
  callback boundary with the existing 256-frame transitions; keep audio
  continuous without a silent block or processor restart. Preserve single-NAM
  and older saved-preset compatibility.
- Browser native-preset controller editing is restricted to one linear
  assignment per exact Clean Boost or project-authored Grunt Boost `gain_db`
  stage ID. Each assignment has a stable document ID, a source ID from
  `expression.1` through `expression.64`, finite min/max values aligned to the
  target's 0–24 dB / 0.5 dB or 0–20 dB / 0.1 dB range, and an optional
  inversion flag. Validate imported assignments before state changes; reject
  unknown sources, parameters, effects, ranges, curves, duplicate targets, and
  malformed records. The loaded-copy editor must preserve assignments through
  local IndexedDB save/reopen, and removing a target stage must remove only its
  assignments. A global Web MIDI source binding is separate from the preset
  assignment. Apply activates the assignment; incoming normalized CC values
  use the existing gain input handlers, and transient controller positions
  must not silently replace saved base/scene values. Portable share and
  diagnostic output omit assignments. This UI/control path adds no audio
  callback DSP, callback audio memory, PCM conversion, or playback latency;
  MIDI event-to-sound latency remains unmeasured. Arbitrary effect-parameter
  controller assignment and other-platform GUI parity remain open.
- Keep model-attached static normalization and Amp EQ distinct from serial
  effect-picker stages. Their defaults are neutral/off; browser preset/scene
  values apply only to a separately selected local NAM file whose exact hash
  matches. Prepare the inactive fixed processor bank on the control thread,
  then crossfade the old and new output settings for 25 ms without reloading
  the model. Steady processing runs one bank; the live-transition reservation
  is 1,296 B per model with no extra audio buffer, callback allocation, fixed
  latency, or per-effect PCM conversion. Reject unsupported fields and bounds
  before mutating preset state; keep complete host and saved-graph parity open
  until each platform path is independently tested.
- Electrical interface calibration is a separate control-thread profile, keyed
  by the exact endpoint/input identity. Derive the analog dBu represented by
  ADC full scale from the known analog reference dBu minus the measured input
  dBFS, then pass that value to each supported NAM stage. Use the model's
  `input_level_dbu` metadata to calculate a per-model pre-inference correction
  in the existing Float32 input copy; keep it separate from user listening
  compensation and static output normalization. Missing profile or metadata
  means unity. Do not apply this per-model calibration as a global capture gain
  or add another conversion, effect pass, or audio buffer. The Windows saved-
  preset host loads `%LOCALAPPDATA%/Multifx/input-calibration.json` by default
  and accepts `--input-calibration-profile FILE` as a path override. It matches
  the profile against the opened WASAPI endpoint and channel-0 input key;
  missing or mismatched identity is neutral. Linux JACK loads
  `$XDG_CONFIG_HOME/multifx/input-calibration.json` by default, falling back to
  `$HOME/.config/multifx/input-calibration.json`, and accepts the same path
  override. It uses the store only in saved-preset mode with one explicitly
  selected capture-port name per channel and exact per-channel keys; automatic
  routing, missing channels, or unequal stereo reference levels remain neutral.
  JACK port names are routing labels, not
  persistent hardware IDs, so this is an explicit session binding rather than
  durable device identity. Windows and Linux now support profile creation from
  a recorded reference WAV with a known analog level. Android device identity,
  app-side profile creation, and durable platform route mapping remain required
  host integration.
- The offline reference-tone analyzer is a control-thread helper. It measures
  one selected channel from recorded Float32 audio, fits the fundamental after
  removing DC, and rejects recordings shorter than 250 ms or 20 cycles, tones
  more than 1.5% from the requested frequency, signal-to-residual ratio below
  30 dB, sample peaks at or above 0.999, four-window level spread over 0.5 dB,
  non-finite input, and levels below -80 dBFS. It must never run in an audio
  callback. Windows and Linux preset hosts create or update machine-local
  profiles from a reference WAV and known analog dBu level. Windows binds the
  profile to the actual opened WASAPI endpoint and channel-0 key. Linux requires
  an explicit capture-port name per channel and binds WAV channels in that
  order; names remain session routing keys, not persistent device identities.
  Both hosts preserve other profiles and save atomically outside the callback.
  The WAV must have been recorded through the same selected input and gain
  setting. Invalid or unidentified measurements do not create or replace a
  profile, and unequal stereo references remain neutral. Android still lacks
  app-side profile creation and persistent route mapping. Offline profile
  creation does not measure a live endpoint or replace physical verification.
- Report NAM memory and CPU as bytes and percentages of the actual callback
  budget. HeadlessChrome's current AudioWorklet timer has a 1 ms fallback, so
  its per-block timing is coarse; separate direct DSP-call timing from Worklet
  scheduling and do not treat the fallback as a deadline guarantee.
- Prefer existing local audio fixtures. Keep large reusable fixtures in their
  established shared location and link them into the test tree where appropriate.

## Audio I/O conversion boundaries

- Keep one canonical floating-point sample stream through the effect chain.
  Each effect reads and writes the in-memory samples; it must not emulate an
  ADC or DAC or repeatedly convert the stream to a device format.
- The audio interface performs analog-to-digital conversion once at capture and
  digital-to-analog conversion once at render. In software, convert a device's
  supported PCM samples to the chain's float format once at input, then convert
  the final float output to the render endpoint format once immediately before
  output. Device sample-rate adaptation, when a host needs it, belongs at the
  host boundary and happens once per direction. WASAPI runs the graph at 48 kHz
  and resamples only mismatched capture/render rates at those boundaries; the
  48 kHz equal-rate path bypasses both converter FIFOs.
- Effect-specific interpolation, resampling, or detector decimation may be part
  of an algorithm such as pitch shifting, variable-rate loop playback, or a
  reduced-rate detector path. These operations use float DSP state; they are not
  device-format conversion and must not add an ADC/DAC or generic conversion
  stage between effects. Resample imported assets such as cabinet IRs during
  loading/setup, not on every audio callback.
- Do channel-layout conversion at most once when entering and once when leaving
  the chain if endpoint layouts differ. This is a software channel mapping, not
  another ADC/DAC conversion. Do not insert such conversions between effects.
- Preallocated float-buffer copies at a host boundary or for an explicitly
  requested wet/dry mix are memory movement, not sample-format conversion. Keep
  the 100% wet path in place and avoid per-stage dry snapshots unless the mix
  needs them.
- The current Windows path decodes capture PCM into the float ring, passes float
  blocks through the shared chain, converts the processor's channel layout at
  its input/output boundaries when needed, then encodes the final float block
  for the render endpoint. The browser test path already uses floating-point
  samples. Linux JACK/PipeWire receives planar float32 at the server rate and
  keeps the graph at 48 kHz. For server rates from 8–192 kHz, the Linux host
  converts once at graph input and once after the final effect only when a
  boundary rate differs from 48 kHz; equal-rate processing bypasses both
  adapters. JACK/server still owns physical-interface ADC/DAC and PCM format.
  The Android Oboe callback adapter decodes PCM16 once at capture when needed,
  passes only float32 through the shared processor, and encodes once at final
  render when needed. Native Oboe-stub tests also pass the prepared preset-graph
  callback through the full-duplex adapter and exercise a 256-frame scene
  handoff without callback allocations. Matching Float32 endpoints need 0 B of
  boundary workspace; stereo PCM16 input/output use 2,048 B of preallocated
  boundary scratch. This verifies the portable host contract, not Android app
  lifecycle, SDK/NDK integration, device routing, hardware performance, or
  physical playback.
- The WASAPI preset-graph adapter uses the same callback boundary: dry float32
  passthrough remains active during control-thread graph preparation, and the
  prepared graph switches over 256 frames without a silent block or callback
  allocation. Matching layouts use the endpoint float buffers directly; a
  preallocated mono/stereo map is used only on a side whose layout differs.
  Effects never perform PCM conversion, software ADC/DAC, or channel remapping
  between stages. Keep the actual ADC at audio capture and DAC at render.
- The Windows console host must load local versioned preset JSON, select a
  starting scene, switch among loaded presets/scenes, and toggle an effect
  without stopping or recreating the audio stream. Build and crossfade graphs
  off callback, preserve the supported outgoing delay tail, and reclaim the old
  graph on the control thread. The current host accepts up to 16 files and the
  runtime supports CleanBoost, project-authored Grunt Boost, and Standard
  Delay; stage toggles are session-only and are not saved. The browser imports
  the same strict three-stage subset. Full preset workflows and full effect
  coverage remain open. Wine CLI tests do not replace a physical Windows
  WASAPI playback check.
- Validate every preset, scene, or effect-toggle handoff as a callback-boundary
  swap: prepare all replacement DSP and workspaces off callback, render both
  graphs through a bounded sample-counted crossfade, preserve the required old
  tail, and reclaim the retired graph on the control thread. The live path must
  remain audible during preparation and on rejected requests.

## ToneGrid source adoption scope

- Treat the public `gbenselum/tonegrid-source` tree at the pinned revision in
  `README.md` and `research-state.json` as an additional feature and placement
  reference alongside the six flagship pedal manuals. Reconcile the full source
  inventory, not only its effect names: pedalboard topology, pre-pedal and
  post-chain processing, NAM-attached processing, device-rate/input calibration,
  preset/library flows, PLAY/JAM/LEARN/RECORD workflows, and onboarding,
  diagnostics, and update behavior.
- The 2026-12-21 GitHub API recheck resolves that repository's `main` to
  `d1c6c58d9d4c36f3e6686228d0570c43df66004e`, the existing pin. Its README
  names `tonegrid/tonegrid-source` as the source home, while that GitHub
  repository URL returned 404 during the same check. The relationship between
  the supplied `gbenselum` repository and the claimed source home is therefore
  unverified; record this as a provenance/authorization distinction, not as
  evidence of misconduct. Use the pinned tree as a behavior reference while
  keeping the application code, vendor trees, workflows, and Resources content
  out of Multifx unless their rights and compatibility are independently
  established.
- Verify each source feature in its exact file/revision and record its actual
  parameter controls, signal position, firmware/platform assumptions, and
  unsupported or unknown behavior. Track each implementation by host and keep
  browser/WASM, Windows, Android, and Linux gaps visible; shared native DSP does
  not by itself prove every host exposes or persists the feature.
- Browser user skins are UI-only and keyed to stable effect IDs, not preset
  state. Accept project-independent, user-selected PNGs only after checking the
  file size, PNG signature, dimensions, and browser decoder result. Bound each
  image to 1 MiB and 512 × 512 pixels, the IndexedDB library to 16 images and
  8 MiB, and decode/store everything outside the audio callback. Use a
  deterministic CSS fallback and retain the last valid skin after rejected
  imports. Current skins cover effect-picker row backgrounds only; do not claim
  ToneGrid control/LED geometry, include remote or ToneGrid artwork, or add
  per-effect/per-preset state. Browser localization covers processor
  category/search controls, signal controls, scenes, pedal-skin setup, local
  preset/NAM library, static MIDI controls, 77 descriptor-backed effect
  parameters and choices, dynamic scene/recording statuses, the standalone
  session editor, post-chain output controls, Prime Rig Width, static Advanced
  Block Edit controls, and the NAM model panel with its live model status.
  The browser also localizes audio-source and playback controls/statuses, all
  17 Advanced Block Edit target categories, and preset import/share/library
  help. Native/platform localization and human visual/accessibility review
  remain open. Keep untranslated text in English and do not claim full parity.
- Treat ToneGrid's `AudioInsert.h` as a host boundary contract, not as a plugin
  host. Keep Audio Insert deferred until a supported and licensed plugin SDK,
  explicit trust/consent flow, bounded resource and realtime behavior,
  process/crash isolation, and validated no-gap handoff design are available.
  Preserve the shared Float32 graph and endpoint-only sample conversion; measure
  any IPC/worker latency instead of assuming it is safe.
- Keep global route processing outside replaceable preset/scene graphs. The
  shared preset graph now accepts separate pre-chain input and post-chain output
  dB targets, both defaulting to unity and ramping over 10 ms; these project
  controls do not enter a preset or add a stage. Apply them to the existing
  Float32 samples with no additional sample buffer, PCM conversion, or fixed
  latency. Linux/JACK and Windows/WASAPI expose saved global trim/output/gate
  controls and final input/output peak readings; the browser exposes controls
  persisted separately from effect scenes. Native gain/gate settings are stored
  per user, while peak readings are transient. Android app integration remains
  open. The project gate defaults Off, follows global input trim, and has a
  −62 dBFS threshold default within −80…−20 dBFS, 6 dB hysteresis, 2 ms attack,
  20 ms detector release, 30 ms hold, and 80 ms close release. Input peak is
  measured post-trim and pre-gate. Final output peak is measured after the
  complete host route, including browser tuner mute and looper output where
  present; do not claim recorder-playback coverage unless a host routes it
  through this meter. Do not count the project's existing per-NAM compensation,
  in-chain effect gain, or calibration profile as global input trim.
- Keep the browser's validated native-v2–v11 importer, local IndexedDB library,
  and portable share bounds aligned. Local storage may preserve up to two
  exact-hash NAM references bound by stable stage IDs and their per-model
  values, including the v2 Full/Lite choice bound to each exact model hash;
  model bytes stay in the separate opt-in sidecar. Legacy NAM stage v1 defaults
  to Full. Saving, restoring, and assigning a library model to one selected
  stage in a one- or two-stage preset are supported, with preflight before
  mutation and preservation of the other stage and source preset. Portable
  shares remain asset/controller-free and do not carry NAM stages or per-NAM
  values. This is a supported subset, not full graph editing or cross-host
  library parity.
- Browser ThreeBandDrive v2 FIR import remains session-only until the user
  explicitly attaches a local mono WAV to exactly one loaded schema-v11 preset
  with one ThreeBandDrive effect-v2 stage. Enforce the existing 1 MiB, 1–512
  finite-tap, and exact AudioContext-rate bounds before changing the preset edit;
  do not normalize, trim, resample, upload, or mutate the loaded source. Keep
  active playback and its current Worklet unchanged while attaching. Clear must
  discard the unsaved attachment and restore the loaded stage's original taps,
  base bypass, and scene enable values. The existing local-copy Save and
  portable preset-share APIs must preserve the validated FIR data. This control
  path adds 0% callback DSP and 0 fixed playback frames; browser callback CPU
  remains unmeasured when the Worklet timer is too coarse.
- Keep custom-FIR alignment qualified: current native alignment estimates group
  delay at 180 Hz and rounds to an integer frame. It does not guarantee
  frequency-independent phase alignment, and it cannot exactly represent a
  fractional-sample reference delay. Before changing this low-latency path,
  define a passband and phase-error bound, cover general/asymmetric IRs and deep
  response nulls, and measure added CPU, state, and latency. Physical playback
  and human listening remain manual.
- The native personal NAM model library now has nine per-slot collections,
  exact whole-file SHA-256 identities, and hard bounds of 32 MiB per model, 128
  total published-or-staged entries, and 512 MiB across models, sidecars, and
  staged bytes. Its bounded sidecar stores a display label and
  provenance; refresh re-inspects model metadata from the NAM document. A
  control-thread API can atomically update only the user-owned label and declared
  origin/license/attribution for one existing slot plus exact whole-file
  SHA-256. It re-resolves the model and sidecar under the library lock, validates
  staged metadata, and atomically replaces only `metadata.json`; stale or missing
  models, invalid fields, or failed writes preserve the prior sidecar. The model
  bytes and embedded NAM calibration metadata are never rewritten. Windows and
  Linux host CLIs expose offline exact-slot/hash edits with
  `--update-nam-model-metadata` and `--nam-edit-metadata`, respectively. They
  change only the user label and declared origin/license/attribution sidecar;
  empty provenance values can clear a declaration. Both commands run before
  opening an audio stream and reject playback or other library operations.
  A worker wrapper is available, while a graphical edit surface is not.
  Import, refresh, metadata edit, and exact slot/hash resolution require a
  control/worker thread, with asynchronous wrappers for import, refresh, and
  metadata edit. Import and resolution require
  an explicit 48 kHz rate and the currently supported mono NAM Core A2 runtime;
  changed, missing, malformed, or linked files found during validation fail
  closed. Imports hold an exclusive per-library OS lock across cooperating
  API writers; contention, an unsafe lock path, or an unknown slot entry rejects
  import without mutation. The lock does not protect against a same-user process
  that directly edits or replaces library files during scans or resolution, so
  callers must serialize external filesystem edits. A separate native
  multi-model pack API stores manifests under `.packs/<content-id>` and model
  files by exact SHA-256. Pack import validates each explicit 48 kHz model
  against the supported mono NAM Core A2 runtime, then publishes the complete
  directory with one no-replace rename. Pack scans expose only whole validated
  packs; an invalid member hides that pack, while traversal failure preserves
  the last-good snapshot. Published and staged slot/pack models share the
  128-entry/512 MiB quota. Windows and Linux host CLIs expose explicit
  multi-source pack import, verified pack listing, and exact-hash pack-member
  assignment into one explicit saved NAM stage. Assignment scans a complete
  pack snapshot, re-resolves the selected pack/hash, preserves declared
  provenance and exact bytes, and writes a new preset with Save As without
  replacing its source. Both CLIs require user-declared origin, license, and
  attribution for each imported entry. Native graphical library selection is
  not implemented. These storage, assignment, and metadata-edit operations add 0%
  audio-callback DSP, no callback buffer or PCM conversion, and no fixed
  latency. Interface-profile editing, Windows/Linux graphical workflows,
  Android app integration, and wider host-library parity remain open. The
  repeatable `bench-nam-model-library-pack` control-path run uses only the
  repository-local 665,758-byte NAM Core A2 fixture on a Ryzen 9 5950X Linux
  host. Across 1/2/8 metadata-varied fixture models, median pack import times
  are 38.047/68.640/290.674 ms and complete-scan times are
  17.741/35.582/141.129 ms. Its 1 ms sampled process RSS peaks are
  9.04/9.05/9.09 MB; maximum observed growth above the operation baseline was
  3.79/3.37/3.33 MB for import and 0.045/0.045/0.053 MB for complete scans.
  These include process/runtime baseline and can miss sub-millisecond peaks.
  This is not a maximum-quota pack, cross-model-shape, Windows performance, or
  physical-device measurement. Operations stay off the audio callback and add
  0% callback DSP.
- Linux/JACK supports typed offline edits to existing numeric, boolean, or
  choice parameters in either the preset base or one named scene through
  `--set-stage-parameter` / `--set-scene-parameter` plus explicit `--save-as`.
  Asset parameters use their dedicated library commands; the generic editor
  cannot create new parameters. It preserves the source and writes a new file
  beside it so relative asset references remain valid. Before writing, the
  host applies edits transactionally and builds each affected graph at 48 kHz
  with one temporary prepared graph at a time. Invalid type/value, missing
  stage/scene/parameter, unsupported graph, or unsafe/existing destination
  leaves the source and destination unchanged. This is an offline CLI route,
  not a graphical editor or Windows/browser parity claim. It starts no JACK
  stream and calls no audio processor: 0% callback DSP, zero endpoint or
  inter-effect conversions, and no audible latency. Temporary graph memory and
  control-path CPU/RSS have not been measured.
- Linux/JACK also supports repeatable offline
  `--insert-stage SOURCE-PRESET STAGE-ID NEW-STAGE-ID POSITION` with explicit
  `--save-as`. It copies one asset-free stage's effect ID, version, and base
  parameters, gives it a new stable ID, and inserts it at the requested
  zero-based position in a bypassed state. It does not import source scenes or
  source controllers and it does not copy external assets; the target's
  existing assets, scenes, and controller records
  remain unchanged. NAM and Cabinet IR stages, typed asset parameters, and
  parameters that refer to source-document assets are rejected until their
  exact-hash assets can be copied and verified safely. The host validates the
  resulting base graph and each target scene before writing. The shared native
  graph runtime has a control-thread API for linear Clean Boost gain
  assignments over 0…24 dB and Grunt Boost gain assignments over 0…20 dB, but
  this offline host does not expose a controller input route. Validation uses
  a temporary copy without controller assignments; the saved target records
  remain intact and schema-validated. The offline operation adds 0% callback
  DSP, 0 B callback audio memory, no conversion, and no playback latency. Temporary
  graph memory and control-path CPU/RSS are unmeasured.
- The Windows console preset host also supports repeatable offline
  `--insert-stage SOURCE-PRESET STAGE-ID NEW-STAGE-ID POSITION` with exactly
  one target `--preset` and explicit `--save-as`. It copies an asset-free
  source stage's effect ID, version, and base parameters to a new stable ID,
  inserts at a zero-based position, and starts the copy bypassed. Donor scenes
  and controllers are not imported; the target's asset declarations, scenes,
  controller records, and input file remain unchanged. NAM, Cabinet IR, typed
  asset parameters, and source-stage values that refer to donor assets are
  rejected because exact-hash asset transfer is not implemented. The host
  validates the candidate base graph and each target scene before writing,
  using a temporary controller-free copy while preserving the saved target
  controller records. Save As protects both the target and every donor preset;
  unrelated preexisting destinations keep the atomic writer's byte-for-byte
  backup. The command exits before WASAPI starts: 0% callback DSP, 0 B
  callback audio memory, no conversion, and no playback latency. Temporary
  validation graph memory and control-path CPU/RSS are unmeasured.
- The browser-local Cabinet IR library may store up to 64 user recommendations
  keyed by the complete NAM model SHA-256 and the exact indexed IR SHA-256. A
  persisted lock suppresses automatic recommendation changes; persisted bypass
  state controls the existing effect toggle. These preferences are browser-local
  and stay out of portable preset/share files. The recommendation and bypass UI
  must continue through the existing sample-counted effect transition without
  replacing the audio graph or converting samples between effect stages.
- The native Cabinet IR recommendation core now stores up to 64 exact lowercase
  NAM SHA-256 to Cabinet IR SHA-256 mappings and a lock in a fixed 8,208 B
  machine-local store. Version 1 JSON is bounded to 16 KiB and saved by atomic
  replacement to a host-selected local path; no mapping or lock is embedded in
  portable preset/share documents. A complete noncached scan is required to add
  or resolve a mapping. Lock suppresses automatic resolution while manual
  selection can still update the map. The host must pass the selected entry
  through the existing exact-byte packaging and prepared-graph handoff before
  active preset mutation. Native tests serialize 64 entries to 12,595 B; these
  control-path operations add 0% callback DSP, audio buffers, or latency. Windows
  WASAPI and Linux JACK now persist exact-hash recommendations and a global lock
  in separate per-user files. They apply a match only after a fresh complete
  Cabinet scan and when the configured NAM stage has one valid exact model hash.
  Startup, NAM, preset/base/scene, and MIDI Program Change changes attach a match
  to the candidate before one existing prepared graph handoff; a failed attach
  leaves active audio unchanged. Windows exposes `c` to remember the active
  pair, `l` to toggle the lock, and `--cabinet-ir-recommendations FILE`; Linux
  exposes `cabinet remember <NAM-STAGE-ID>`, `cabinet lock on|off`, and
  `--cabinet-ir-recommendations-file FILE`. Manual Cabinet selection remains
  available while locked. The preference lookup and attachment add 0% callback
  DSP, no extra audio buffer, ADC/DAC operation, inter-effect conversion, or
  switching latency; the existing shared Float32 route still converts only at
  its device boundaries. Automated host, store, attachment, and graph regressions
  pass, while end-to-end asset-bearing live-host playback, graphical controls,
  Android integration, and physical listening remain open.
- Native preset association accepts only a complete fresh Cabinet IR library
  scan, packages the exact-hash WAV beneath that preset's asset root, and
  updates the one existing Cabinet IR stage plus its scene overrides as one
  validated document change. Missing/ambiguous stages, malformed references,
  stale or changed assets, and hash-ID collisions leave the preset untouched.
  This is a control-thread library operation and adds 0% callback DSP, state,
  buffers, conversion, or fixed latency; host pickers and live-device checks
  remain separate work. The Windows WASAPI preset host supports explicit user
  and factory roots, read-only listing, and initial selection by collection plus
  safe relative path. Its `i` control cycles the fresh startup snapshot and
  prepares exact-hash packaging and the next graph off the callback before the
  existing sample-counted handoff. Stale bytes or a preset without one Cabinet
  slot preserve the active graph. The route adds no effect or conversion; the
  existing Cabinet processor remains in the shared Float32 chain. Windows
  filesystem runtime and physical endpoint behavior are not verified by the
  cross-build. The Linux JACK preset host lists a fresh scan without opening
  JACK, accepts startup selection by collection plus safe relative path, and
  supports `cabinet next` while retaining the active named scene through the
  existing prepared graph handoff. A local prerecorded-guitar graph regression
  reports 492,192 B settled, 963,020 B prepared overlap, and 492,644 B after
  reclaim. Three Linux Release runs on an AMD Ryzen 9 5950X used existing local
  prerecorded Guitar-TECHS DI at 48 kHz stereo / 128 frames with two generated
  mono IRs. Callback wall-time p95 ranged from 0.021-0.038% of the 2.667 ms
  budget with Cabinet bypassed, 2.312-2.673% active, and 4.332-5.615% during
  prepared overlap; active-minus-bypass ranged from 2.274-2.650 percentage
  points. Each run measured 2,000 steady callbacks per state and 64 alternating
  prepared IR transitions (two callbacks each), with zero deadline misses or
  callback allocations. Output remained finite and audible; the largest
  adjacent-sample step across repeated transitions was 0.11088387. These are
  host-specific callback wall-time measurements, not portable processor-cycle
  figures; scheduler effects remain in the timing. Selection/recommendation
  controls add 0% callback DSP and no audio buffer or endpoint/inter-effect
  conversion. Native and desktop graphical picker/state flows, Android full-app
  integration, asset-bearing live-host playback, and physical listening remain
  open.
- `make -s bench-cabinet-ir-library` measures the native scan/hash/decode,
  persistent-index refresh/load, and content-addressed package control paths
  with generated valid local WAV files. On one Linux Ryzen 9 5950X Release
  host, warm-cache average scan time for 1/8/32/128 entries at 256 KiB each is
  0.965/7.369/28.575/115.707 ms; index refresh is
  2.479/18.080/30.732/118.135 ms, and cached index load is
  0.029/0.070/0.260/0.943 ms. The 128-entry case totals 32 MiB. A generated
  maximum-size 16 MiB WAV with 2 s of 192 kHz stereo Float32 audio averages
  58.369 ms scan, 97.947 ms refresh, and 0.029 ms cached load; exact-hash
  package create/reuse averages 171.347/143.070 ms. One-millisecond sampled
  process RSS peaks at 39,108,608 B, including the process/runtime allocator
  baseline. The 512 MiB aggregate scan cap, cold storage, independent-run
  medians, and physical Windows performance are not measured. MinGW plus Wine
  smoke passes. All operations stay off callback and add 0% callback DSP, no
  audio buffer, fixed latency, or endpoint/inter-effect conversion.
- Implement project-authored algorithms and UI/workflows using the project’s
  own code, tests, defaults, and performance measurements. ToneGrid's original
  code is AGPL-3.0-only, and its bundled NAM captures, IRs, lesson media, logos,
  and other third-party content have separate terms. Do not copy source or
  content assets into Multifx or make them runtime dependencies. Do not claim
  DSP, control-mapping, preset, binary, or sound parity from a name or feature
  resemblance.
- Keep licensed catalogs, partner/Factory model files, music/lesson media, and
  remote account services outside this port unless their rights and data flows
  are separately verified. Use only local test fixtures for automated audio
  validation.

## Global MIDI command core

Keep MIDI event handling out of the audio callback. A platform-neutral single-
producer/single-consumer queue may pass validated channel messages to a
serialized host control thread, which emits commands for prepared preset/effect
handoffs. The fixed-capacity core supports up to 128 preset-slot targets, 64
stable pedal targets, and 64 continuous controller-source targets; all MIDI
bindings are channel-specific. A CC pedal binding toggles only on a low-to-high
edge at value 64 or greater. An expression-source binding forwards every CC
value from 0 through 127 to the matching saved `expression.1` through
`expression.64` controller assignment, normalized by dividing by 127. After
queue overflow, stale queued CC values are ignored; pedal toggles require a
fresh release followed by a press, while an expression source accepts its first
fresh post-overflow value. MIDI Learn must produce a candidate binding; the
host persists it before committing the active map, and failed persistence must
leave the old binding active. A bounded, platform-neutral version-2 binary
binding-document codec provides canonical ordering, CRC-32 validation, strict
capacity/range checks, and fail-closed decode that leaves the active map
untouched. Version-1 preset/pedal documents remain readable and reject newer
target kinds. The fixed document is at most 2,064 bytes; encoding/decoding has
no dynamic allocation. The host must perform durable file I/O and atomic
replacement off callback, then publish the candidate map only after the save
succeeds. The browser now has explicit
Web MIDI input selection and a global CC Learn/toggle UI. It requests access
only after a user click with SysEx disabled, keeps at most 64 channel/CC to
effect bindings in browser-local storage, and does not persist device IDs or
put bindings in portable preset/share documents. A valid CC value crossing
from below 64 to 64 or above clicks the existing effect checkbox; release
rearms that source. The event path uses one fixed 2,048-byte edge table and a
bounded 64-entry lookup, outside per-sample processing. Access denial, malformed
stored data, assignment conflicts, and failed storage writes preserve the
previous active binding map. Browser Web MIDI also supports channel-specific
Program Change Learn and recall for up to 16 saved local preset IDs. Its
separate version-1 browser-local document is limited to 16 mappings / 4 KiB;
duplicate preset targets and channel/program sources are rejected, and device
IDs are not persisted. Recall reopens and validates the IndexedDB record, then
uses the existing prepared preset-apply route. A NAM attachment is never
loaded automatically; the existing exact-model hash checks must pass for an
attached model binding, or audio remains unchanged. Synthetic browser tests
cover Learn, persistence, channel-specific recall, invalid storage, removal,
and duplicate concurrent recall. Browser continuous CC Learn exposes two
direct gain controls: Clean Boost (0–24 dB, 0.5 dB step) and project-authored
Grunt Boost (0–20 dB, 0.1 dB step), both neutral at 0 dB, plus stable
`expression.1` through `expression.64` sources for assignments in the
currently applied browser preset. Global bindings use a separate bounded
version-1 browser-local document and do not persist device identity. Learning
a source does not move a parameter; direct targets use the existing input
handler, while expression sources route only to matching saved preset
assignments. Assignments remain in the local preset and are excluded from
portable shares and diagnostic summaries. This is not arbitrary browser
assignment to every graph parameter. Dispatch adds no per-sample DSP or audio
workspace; browser/device event-to-sound latency is unmeasured. The Windows
WASAPI preset host accepts
explicit WinMM device selection (`--list-midi-inputs`, `--midi-input INDEX`),
loads a bounded global binding file at startup, and supports transactional
Learn for preset, stage-position, and expression-source targets plus explicit
reload while Learn is idle. Press `u`, enter a source slot from 1 through 64,
then send a CC to bind it to `expression.N`. Program Change recalls a preset
slot in `--preset` argument order; Control Change toggles a zero-based position
in the active preset's stage order, so moving a stage changes that binding's
meaning. Continuous CC values update matching saved controller assignments on
the serialized control thread through the existing graph setter. Events enter
the fixed MIDI queue from the WinMM input callback; parsing and graph updates
stay outside the audio callback.
Linux JACK now accepts an explicitly named MIDI output source with
`--list-midi-ports` and `--midi-input-port NAME`. It reads a bounded global
binding file at startup, using `$XDG_CONFIG_HOME/multifx/midi-bindings.bin`
or `$HOME/.config/multifx/midi-bindings.bin`, with `--midi-binding-file FILE`
as an override. Repeatable `--midi-preset-slot SLOT FILE` entries map
Program Change slots to validated preset documents. Live `midi learn`,
`midi clear`, and `midi bindings` commands operate on the serialized control
thread; PC recalls a configured slot, CC toggles a zero-based stage position,
and continuous CC values update the matching saved `expression.N` source.
Use `midi learn expression <0-63>` and `midi clear expression <0-63>`; IDs map
to one-based `expression.1` through `expression.64`. Reordering stages changes
the pedal target.
The JACK process callback reads no more than 256 MIDI events and only
validates/enqueues supported short messages. If a block exceeds that cap, it
cancels Learn and disables CC toggles until restart while leaving PC recall
available. The control loop polls every 10 ms while MIDI is enabled; this
dispatch interval and event-to-sound latency have not been measured. Android
native integration remains open because this checkout has no app-side host
shell. MIDI parsing and controller publication add no work in the audio
callback, audio buffers, sample conversions, or change to the one endpoint
decode/shared Float32 chain/final endpoint encode rule. Each
browser effect toggle continues through the existing sample-counted no-gap
transition; hosts must use the prepared handoff and keep the audio callback or
device running. Preserve the single input decode, shared Float32 effects path,
and single final output encode required above.

## Real-time DSP and resource use

- Choose safe, musically useful defaults. Effects are disabled by default unless
  the existing host contract requires otherwise.
- Prioritize low and predictable latency. Processing must use bounded,
  preallocated state and perform no allocation, file I/O, locks, logging, or UI
  work in the audio callback.
- Reuse buffers and state where possible. Document any added latency, persistent
  state, delay storage, or browser/WASM memory.
- Keep the fixed-capacity real-time effect chain able to represent 13 stages for
  the audited ToneGrid board size. Configure and retain stage processors off the
  callback; this capacity requirement does not by itself provide NAM capture
  slots, model loading, or saved preset graphs.
- Measure each effect in isolation and in representative chains. Record callback
  p50, p95, p99, p99.9, maximum, and deadline misses, and report CPU use as a
  percentage of the callback budget. State the CPU, compiler, build mode, sample
  rate, channel count, and frame count. Separate desktop measurements from
  Android/Linux/Windows device results.
- Test allocation-free processing, parameter bounds, reset and bypass behavior,
  finite output, channel handling, callback partitioning, and dry-path latency
  where applicable.
- Keep playback continuous while effects are switched on/off or a preset/scene is
  changed. Effect toggles must use a short, sample-counted transition that avoids
  an abrupt click and never inserts a silent buffer, stops/recreates the audio
  callback, or allocates, locks, logs, constructs, or destroys DSP state in the
  callback. Provide any transition scratch before playback begins. Preserve
  each effect's documented tail/spillover behavior across bypass. Preset/scene
  changes must prepare the replacement graph off the callback path, hand it off
  at a block boundary, and crossfade old/new outputs with preallocated buffers;
  retain the old graph until the callback has finished using it. Measure the
  temporary CPU and memory overlap. The application-wide preset transition
  requirement remains open while full graph load/switch support is incomplete
  across hosts; the existing native, browser, and Windows subsets do not close
  that broader requirement.
- Compare C++ and Goose on matched representative workloads before choosing a
  language for a production kernel. Keep C++ for host and platform audio work
  where it remains the best fit; do not rewrite effects wholesale based on a
  microbenchmark.

The shared native `RealtimeEffectChain` and browser/WASM chain smooth effect
and output-stage toggles over 256 audio frames by correcting the wet/output
difference; dry input remains immediate, bypass dispatch keeps effect-specific
tail behavior, and no delay or fixed latency is added. The browser keeps a
stereo processor for mono input so toggling the mono Enhancer does not rebuild
the AudioWorklet. Automated local-guitar playback checks cover timed High-pass
switching, a live Enhancer toggle, the first prepared Spectral Reverb
activation, and the existing Stereo Tape Echo/C-Verb paths. The worklet
prepares the 31 currently identified optional effect states that allocate on
first activation before it reports ready. In HeadlessChrome 151 this retains
12,974,696 B of class-reported lazy effect state; total reported chain state is
102,692,472 B, and WASM linear memory is 120,848,384 B of a 134,217,728 B
maximum (20,185,088 B growth, with 13,369,344 B remaining). Preparation takes
8 ms using the worklet's millisecond-resolution timer fallback, so that
duration is coarse and is not a DSP callback-cost measurement. The browser
regression verifies all known lazy states exist before playback, and the first
Spectral Reverb toggle does not grow memory or restart the worklet. Add every
future lazy effect to the preparation list and memory-cap test. This work does
not cover A/B route crossfades or full preset/scene switching.

The browser audition page provides eight local effect scene slots. Schema v3
stores the enabled/bypassed mask, Clean Boost gain (0–24 dB in 0.5 dB steps),
and the Grunt Boost `gain_db` parameter keyed by the stable effect ID
`grunt-boost-project-authored` (0–20 dB in 0.1 dB steps). Schema v2 Clean Boost
scenes and v1 mask-only scenes remain readable without inventing Grunt Boost
values. Loading validates the supported parameter map and whole mask before
mutating state, then sends one message to the existing worklet. The worklet
applies changes between render calls and the existing 256-frame per-effect
transitions begin on the next audio block. It reuses the prepared chain and does
not duplicate a graph. HeadlessChrome 151 with the local 48 kHz stereo
Guitar-TECHS DI verifies live scene enable/bypass, Clean Boost +6 dB, and Grunt
Boost +12 dB restore: transitions remain non-silent and within the existing
adjacent-sample limit, the worklet is not restarted, the processed guitar
changes audibly, and reported chain / WASM memory remains 102,694,180 B /
120,848,384 B. Both boosts use their existing 10 ms gain ramps. This adds no DSP
stage or sample buffer; incremental message-path CPU and arbitrary effect-tail
behavior are not measured. Scenes still do not store other effect parameters,
routing, tempo, controller state, assets, or NAM, and are not complete native
Windows/Android/Linux presets. Keep PRE-01/PRE-06/PRE-08 open until full
preset/scene paths and prepared graph handoffs are integrated and verified on
each supported host.

## Session recording and export

The browser records both the AudioWorklet input (dry DI) and final processed
output on the same frame clock. Each 65,536-frame ring frame stores dry input
channels followed by processed output channels; both streams share one producer,
consumer, write counter, capture counter, and overflow boundary. A background
worker drains bounded chunks and creates two local PCM16 WAV downloads. The audio
callback only copies Float32 samples and updates atomics; it does not wait,
allocate a status object, post seal/overflow messages, or convert samples between
effects. Overflow seals both tracks at the first missing frame, reports the
dropped count, and exports the identical contiguous prefix. Nothing is uploaded.
The worker reports PCM chunk-copy/encoding and final Blob assembly time as
worker CPU time, separate from the audio callback.

At Record start, capture the browser scene's currently supported effect mask,
output-DSP settings, clean-boost value, and serialized per-effect parameters.
Keep that snapshot immutable for the take even if the user changes the tone
while recording. Export it as a local JSON sidecar whose UUID is also present
in both WAV filenames. Include the take's sample rate, channel counts, exact
frame count, and dropped-frame count. Fail closed to the explicitly supported
scene fields: omit scene names, model and impulse-response assets, device and
controller identities, calibration profiles, and parameters that have no
browser scene serializer. This sidecar is a useful recording-start reference,
not a restorable full graph or persistent multitrack session. Serialize on the
browser control path and finalize after recording; do not add work to the
AudioWorklet callback, DSP chain, ring, or sample-conversion path.

After capture, let the user export a shared half-open frame range `[start,end)`
from both WAVs. Validate each source header and its own channel count, require
`0 <= start < end <= capturedFrames`, preserve the original full-length takes,
and write fresh PCM16 headers for the selected frame count. Range slicing and
header work stay on the control/UI path, outside the AudioWorklet; it adds no
callback sample storage, DSP stage, or conversion in the live chain. The trim
operation applies the same frame bounds to both takes and validates each WAV's
own mono/stereo channel layout; the current browser capture UI produces matching
dry/output channel counts.

Provide a small local take manifest so a browser take can be restored after a
reopen when the user selects the manifest, dry WAV, processed WAV, and tone
snapshot together. Accept exactly those four files and validate bounded JSON,
safe basenames without paths, canonical PCM16 RIFF/WAV headers, matching take
UUID/timestamp, sample rate, frame count, channel counts, dropped-frame state,
and the descriptive recording-start tone metadata before changing the visible
take. Reject invalid imports without replacing current download links or range
controls. Retain the selected local File/Blob objects and restore paired range
export. Inspect only WAV metadata; do not decode/copy sample data, upload,
resample, or re-render the chain. The snapshot does not recreate the full graph
or guarantee arbitrary offline rendering. Keep import work outside the live
audio callback and do not add a DSP stage, effect-chain memory, buffer, or
format conversion.

At 48 kHz stereo, the paired shared ring is 1,048,612 B; mono input/output is
524,324 B. Each five-minute stereo WAV is at most 57,600,044 B, or 115,200,088 B
for the pair. HeadlessChrome 151 tests use the local prerecorded Guitar-TECHS
stereo DI and decode both WAVs. They verify identical frame counts and sample
rates, agreement with the actual Worklet input and final output within PCM16
quantization, zero drops, stable worklet identity, and unchanged effect-chain and
WASM memory. One run captured 48,128 frames, with each WAV 192,556 B and maximum
dry-input quantization error 0.00000562. The matched Node v24.18 Linux V8 helper
benchmark (20,000 stereo 128-frame blocks) measured 0.038476% of the 2.667 ms
callback budget for processed-only ring copying and 0.079358% for paired copying,
an observed 0.040882 percentage-point increment. This is average helper time,
not a browser callback, device CPU, or DSP percentage measurement.
The same browser run measured 6.32 ms of worker chunk-copy/PCM encoding and
3.63 ms of WAV Blob finalization, outside the audio callback. A repeat matched
Node helper run measured 0.039159% processed-only and 0.077441% paired copying,
with zero drops; this remains a helper benchmark rather than browser callback
or device CPU.

The recorder adds no effect DSP stage, WASM memory, fixed audio latency, or
in-chain format conversion. Existing endpoint paths decode input once, keep all
effects in Float32, and encode final output once; physical ADC/DAC conversions
are at the audio interface endpoints. A separate HeadlessChrome local-guitar
regression verifies 256-frame effect/preset transitions stay audible without
silent blocks or Worklet restart. The browser now supports non-destructive
sample-aligned range trim/export for the captured pair. The browser can restore
a local take bundle from its four selected files. A separate IndexedDB store
persists validated v1/v2 session documents, take files and tone snapshots, and
referenced backing WAVs. The standalone `web/session_project_editor.html` page
validates one take quartet, creates a project on Guitar 1, lists and reopens
local projects, and erases a half-open integer-frame range on Guitar 1, Guitar
2, or an attached v2 backing lane. It can also import a separately validated
take and punch its first frames over a selected Guitar 1 or Guitar 2 range. The
new take's four files and the changed document save together; take attachments
no longer referenced by the document are removed from that project's
attachment set. A guitar take cannot be punched onto backing. Erase and punch
autosave with atomic compare-and-save; a stale revision stays intact and the
editor asks the user to reload. The standalone page draws attached processed or
backing PCM16 waveforms by scanning only the visible frame ranges in bounded
16,384-frame chunks. Anchored zoom, bounded pan/fit, pointer selection, and
numeric frame entry all map to half-open sample ranges. At 2,048 columns the
peak envelope uses at most 24,576 B per lane, and three 2,048 × 72 canvases use
about 1.69 MiB of pixel storage before browser overhead. Waveform work adds 0%
callback DSP, 0 B callback audio memory, and no endpoint conversion. The main
paired-recorder UI can create a local project from a validated take or append
its manifest, dry WAV, processed WAV, and tone snapshot to Guitar 1 or Guitar 2
in a selected local project. It requires a matching sample rate and reloads the
saved project to verify the complete bundle and lane segment. Before capture,
the main recorder can freeze a destination of a new local project or a selected
same-rate project and one guitar lane. It accepts the playing-file route or a
live microphone route; the browser requests microphone permission only after
Record is clicked and disables echo cancellation, noise suppression, and
automatic gain control for that request. The selected route and destination
stay fixed while arming and recording. The microphone feeds the existing
AudioWorklet chain as WebAudio Float32 input. The Worklet copies dry input into
the existing paired ring before effect processing, copies final processed
output after the chain, and publishes both streams together on the same frame
clock. PCM16 encoding remains in the background worker. On stop, the browser
stops the microphone track and retains the frozen destination with the take;
creating or attaching the take bundle remains an explicit post-capture action.
Permission denial leaves the existing project list and audio route unchanged.
This does not start simultaneous multitrack recording. IndexedDB project files
remain local to this browser profile. Complete tone-graph reconstruction,
simultaneous multitrack capture, broader formats, Windows/Android/Linux session
routes, and actual OS file-picker/device testing remain open. Capture adds no
effect DSP stage, WASM memory, or endpoint/inter-effect PCM conversion. The
matched Linux Node v24.18 V8 ring-helper run measures 1.156 µs/block for the
processed-only copy and 2.394 µs/block for the paired dry/processed copy at
48 kHz stereo/128 frames (0.043355% and 0.089779% of a 2.667 ms budget); this
is not browser callback or hardware timing. The immutable
`web/session_project_edit.mjs` core deletes a bounded half-open frame interval
or punch-replaces a range on one validated guitar lane or the v2 backing lane.
Backing punches use an already attached local WAV; edits verify take and source
references, preserve left/right split offsets, retain both guitar lanes and
backing gain/mute, and prune backing-source references no longer used. Pruning a
document reference does not delete its stored WAV blob. The core revalidates the
result through the existing v1/v2 document builders. Ten focused edit tests and
18 existing document/backing tests pass. These document-only operations do not
touch audio; they add 0% callback DSP, no audio buffer or PCM conversion, and no
latency. Store writes can use `saveIfUnchanged` with the previously loaded
`updatedAt`; the timestamp comparison and project/index replacement run in one
IndexedDB readwrite transaction. A stale or missing revision is rejected
without changing the latest project. Successful revisions advance the timestamp
by at least one millisecond. Existing store limits remain 16 projects, 1 GiB
per project, and 1 GiB aggregate. Compare-and-save follows the same validated
full-project storage path as ordinary save; the concurrency check does not
decode or process samples. It adds 0% callback DSP, 0 B callback audio memory,
and 0 endpoint conversions. The editor now autosaves range erases; a stale
multi-window revision requires an explicit reload and is not merged.
The browser has a separate offline renderer for one selected guitar timeline
track and half-open frame range from validated processed PCM16 take files. It
preserves stereo bytes, duplicates mono to stereo, fills timeline gaps with
silence, and limits a render to five minutes using 4,096-frame copy blocks. Its
combined source/destination sample workspace is at most 32,768 B per block,
excluding retained output chunks and the final Blob backing store. At 48 kHz
stereo the output Blob can hold 57,600,044 B; browser peak memory and offline
render throughput are not measured. This runs off-callback and adds 0% callback
DSP; it does not run the effect chain, resample, or touch the AudioWorklet
callback. The standalone editor now exposes Prepare WAV export for a selected
half-open range. It renders all non-empty Guitar 1/Guitar 2 lanes and the
attached v2 backing lane with saved mute/gain settings into a downloadable
stereo PCM16 WAV. Before and after rendering, it checks that the stored project
revision still matches the loaded revision; stale or missing projects do not
produce a download. Export does not change project state or restore the saved
tone graph. The mixer applies per-track gain to processed PCM16 takes, defaults
to unity for one active lane or equal headroom across active lanes, clips
safely, and reports clipped samples. The backing lane also applies its saved
gain and mute. Mixing uses 4,096-frame blocks with at most 65,536 B of source,
accumulator, and output sample workspace; the five-minute output cap reaches
57,600,044 B at 48 kHz stereo or 230,400,044 B at 192 kHz stereo. Rendering
stays after capture and adds 0% live callback DSP, callback audio memory,
endpoint conversion, or live latency. Browser-managed
output Blob peak memory remains unmeasured; one synthetic Linux Node export benchmark is recorded below. A separate browser-local IndexedDB API now stores
and reopens validated v1/v2 documents, take manifests and paired WAVs, their
per-take tone snapshots, and referenced backing WAVs. The API caps storage at
16 projects and 1 GiB aggregate, commits project and index together, validates
WAV headers without reading PCM samples, and adds 0% callback DSP, no callback
buffer, and no endpoint conversion. Browser quota may be lower than the project
cap, and failed writes retain the prior record. The editor uses this API for
local project persistence and range-edit autosave and renders exports outside
the callback; it does not reconstruct a complete tone graph. Native Windows
WASAPI and Linux/JACK use separate host workflows. Android now exposes an
opt-in `AndroidSessionRecordingProcessor` callback decorator over the shared
Float32 graph; it writes the same paired WAV, v2 take manifest, and v1 project
format, allocates the recorder ring only when recording starts, and adds no
inter-effect format conversion. A native Oboe-stub test verifies aligned files
and callback behavior, but no Android app, NDK/APK build, permission/lifecycle
integration, or physical-device check exists. A one-run Linux x64 Node v24.18
synthetic 60-second, 48 kHz stereo two-guitar-plus-mono-backing export took
170.253 ms wall and 203.604 ms process CPU (0.339% of the audio duration);
process RSS rose from 91,029,504 B to 110,002,176 B, and `/usr/bin/time -v`
reported a 108,568 KiB whole-script peak including fixture setup. CPU sums
worker threads and may exceed wall time. This does not measure browser-managed
Blob heap, a physical browser, or Windows performance.
The Windows console host records aligned dry-input and processed-output WAV
pairs through a separate native host path. Linux/JACK can opt in with
`--session-recordings DIR`; capture starts after both route directions connect,
uses planar Float32 input and processed output at 8–192 kHz, and writes the same
paired PCM16 WAVs, v2 take manifest, and v1 Guitar 1 project. All three native
host paths use bounded paired capture and a background worker; physical WASAPI
and JACK endpoints remain manual checks, and Android application integration
remains open.

On Windows, F9 toggles recording under `multifx-recordings/`. The host copies
Float32 capture immediately before graph processing and processed Float32 output
immediately after it, through one bounded SPSC ring. A worker writes exclusive,
no-overwrite PCM16 WAV files; both tracks stop at the same first missing frame
on ring overflow. The recorder tap adds no allocation, lock, wait, log, or file
I/O to the callback. Tests confirm recording leaves processed samples
unchanged and that the captured input/output frames remain aligned. The fixed
recorder buffers use 1,105,920 B by default (including a 1,048,576 B ring);
five minutes of 48 kHz stereo PCM16 takes up to 115,200,088 B for the pair.
Physical endpoint timing, storage performance, and sustained recording remain
device checks.

## Verification and publication

For each independent effect checkpoint:

1. Verify the manufacturer evidence and document the limitation of each source.
2. Implement the DSP with a focused automated native regression test.
3. Add the effect to the correct picker category and test browser/WASM playback
   with prerecorded guitar audio.
4. Build the Windows implementation and run its applicable automated tests.
5. Benchmark CPU percentage, deadline misses, memory, allocations, and latency;
   update the result in the same checkpoint.
6. Update the comparison, implementation checklist, and research state. Mark an
   automated checkbox complete only after its check passes.
7. Review and commit only that validated checkpoint, then push it to the existing
   upstream primary branch (`main`). Never create a task branch or GitHub Actions
   workflow, and never include unrelated staged, unstaged, or untracked work.

Physical listening, firmware confirmation, comparison against owned hardware,
and sustained timing on real Android/Linux/Windows devices remain manual checks.
The goal is complete when all in-scope automated and source-evidence work is
done and only those manual checks remain.

Switching regressions must schedule toggles at known sample/block positions and
assert continuous non-silent output, bounded adjacent-sample changes, transition
endpoints, tail behavior, and zero callback allocations across multiple block
sizes. Preset/scene switching tests must also prove the audio callback continues
without a stop/restart and that the old graph remains valid through the fade.
