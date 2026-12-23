# DSP Performance Requirements

This document is the repository's durable implementation and verification
specification for TabletFX. The source-backed flagship comparison lives in
`FLAGSHIP_EFFECT_COMPARISON.md`; `IMPLEMENTATION_CHECKLIST.md` tracks effect
coverage, automated verification, and remaining manual work.

## Product goal and platforms

Build a categorized guitar multi-effects application that implements the useful
effects documented for Melofty Axom Max, Fender Tone Master Pro, Line 6 Helix
Stadium XL, Fractal FM9 Mark II Turbo, HeadRush Prime, and XRecer XR1. Check the
exact model's manuals, product documentation, and firmware notes before mapping
an effect or its controls. Keep documented controls distinct from
project-authored ranges, defaults, algorithms, and sound; retain unknowns when
the manufacturer does not publish them. Use the flagship comparison and
implementation checklist to track coverage without implying a fresh full
catalogue audit.

Also use the public ToneGrid source as a separate feature and architecture
reference, pinned to the exact commit recorded in the README and
`research-state.json`. Audit its complete relevant application scope: source
signal placement, pre-pedal/output/NAM-attached DSP, presets and library,
calibration and device-rate adaptation, PLAY/JAM/LEARN/RECORD, and supporting
onboarding, diagnostics, and update paths. Track verified behavior and each
host's real implementation status; shared DSP is not proof of UI, persistence,
or platform parity. ToneGrid's original code is AGPL-3.0-only, and its model,
IR, lesson, and other bundled content has separate rights. Implement
project-authored features without copying its source or content assets, and do
not claim algorithm, control-mapping, preset, binary, or sound parity without
specific evidence.

Ship the shared C++ DSP core on Android, Linux, and Windows, with a browser/WASM
path for testing categorized effect chains on local prerecorded dry-guitar
audio. Pressing Play must audibly play the processed chain result. Keep native,
browser/WASM, and Windows implementations behaviorally aligned and automate
the checks that can run without physical hardware. Prefer local fixtures and
existing storage for large audio assets; do not download dependencies or
recordings merely to run a local effect check.

Choose C++ or Goose for an effect only after a matched workload comparison at
the relevant production adapter. Favor low callback latency, bounded memory,
safe real-time behavior, and a musically useful default. Record per-effect
callback-budget use, incremental state bytes, fixed latency, allocations,
deadline misses, and native/browser output checks. Human listening, physical
processor comparisons, and timing on target devices remain explicit manual
checks after the automated gates pass.

## Runtime requirements

- Audio processing must use bounded, preallocated buffers and state. No memory
  allocation, file I/O, locks, logging, or UI work may occur in an audio callback.
- Prefer 48 kHz stereo at 128 frames as the reference workload. Its callback
  deadline is 2.667 ms. Preserve the actual host buffer size and sample rate at
  runtime rather than assuming this reference shape.
- Give every effect a safe, musically useful default. Validate parameter ranges
  when a chain is built or changed, outside real-time processing.
- Measure each effect by itself and measure representative combinations. Report
  average, p50, p95, p99, p99.9, maximum, and deadline misses; express average
  and p99 callback time as a percentage of the callback deadline.
- Record effect-owned mutable state bytes separately from shared input/output
  buffers, engine/runtime memory, and UI memory. Do not present state bytes as
  total application memory.
- Prefer the implementation with the lowest stable callback cost and simplest
  safe host integration. Compare languages using the same compiler family,
  optimization level, input, state, and workload before choosing.
- Keep WebAssembly, Linux, Android, and Windows DSP behavior aligned. A Windows
  implementation must be built and tested; a Linux-only result is not evidence
  of Windows support.

## Optional offline source separation

- DeFormer separation is an explicit practice-preparation action, never an
  audio callback operation. Model loading, resampling, windowed inference,
  overlap-add, file access, and temporary-file cleanup stay on a background or
  control path. Playing an isolated stem still uses the existing shared
  Float32 AudioWorklet and endpoint-only format conversion.
- Use only a user-supplied local DeFormer source tree, environment, and regular
  checkpoint file. Do not bundle, auto-install, auto-download, or accept a URL
  as a checkpoint. Bind any optional browser bridge to 127.0.0.1 and send only
  the file the user explicitly chooses.
- DeFormer's published model uses 44.1 kHz stereo and 4-second windows, with
  overlap-add for arbitrary-length audio. Keep each separated stem aligned to
  the original frame count/rate and record the checkpoint hash, selected
  device, source duration, inference and full-processing wall time, process CPU
  seconds and percentage of one CPU core, and peak host/accelerator memory for
  real runs. The reported CPU percentage can exceed 100% when several cores are
  active. Its published H100 evaluation environment is not a
  desktop performance guarantee; if no local runtime/checkpoint is available,
  test the bridge with a stub and leave real inference performance unknown.
- Stem selection and A/B repeat add no processor or conversion between effects.
  Measure their control-path and browser-memory costs separately from DSP;
  retain only the selected decoded stem where practical, and remove temporary
  source/output files when the practice session ends. Source separation is an
  offline preparation operation and reports 0% audio-callback DSP; do not
  compare its background CPU time with the 2.667 ms real-time callback budget.

## Continuous audio and format boundaries

- Perform the interface ADC once at physical capture and DAC once at final
  render. Convert endpoint PCM to Float32 once when capture requires it, keep
  that stream through every effect, and encode the final buffer once when
  render requires it. Never insert ADC/DAC or integer/float conversion between
  effects. Algorithm-specific float interpolation belongs to DSP, not to
  another device-format boundary.
- Preset, scene, effect enable/bypass, and live mode changes must keep the
  existing callback running and produce no silent gap. Prepare replacement
  processors and scratch off-callback, hand off at a block boundary, use the
  existing sample-counted transition, and keep retired state alive until its
  final callback use. No callback allocation, lock, wait, device restart, or
  sample-format conversion is allowed during a switch. Preserve each effect's
  tail policy and measure transition CPU/memory overlap.
- Automated switching checks inspect the samples on the supported route, not
  only a state flag: assert finite audible output for every transition block,
  bounded adjacent-sample steps, callback continuity, and zero callback
  allocations. Verify that native, browser/WASM, Linux, Windows, and Android
  adapters preserve endpoint-only format conversion. Physical ADC/DAC behavior
  and target-device timing remain manual checks.

## Language benchmark checklist

- [x] Add a repeatable Goose-versus-C++ benchmark for drive, one-pole low-pass,
  short feedback delay, and the combined chain.
- [x] Obtain the official Goose v2026.5 compiler into `/tmp` and verify the
  release SHA-256. The pre-existing `goose` executable is a database migration
  tool.
- [x] Run and record the paired benchmark with matching GCC/G++ 13.3.0 builds.
- [x] Set a provisional direction from the benchmark: Goose is a candidate for
  compute-heavy effect kernels; keep C++ as the host and platform-audio layer.
  Do not rewrite effects wholesale. Final per-effect adoption still depends on
  production-adapter and device measurements.
- [x] Measure production callbacks for Stereo Harmonic Tremolo and Sweep Delay
  ID42. Record allocation checks, effect memory, callback percentiles, and
  native/browser parity in `LATENCY_AND_QUALITY.md`; these cover those effects,
  not every effect or the full live chain.
- [x] Add and cross-build a bounded Windows WASAPI live host; `make
  test-windows-host` passes the callback and buffer-conversion checks.
- [ ] Run the Windows host against a real capture/render device and record
  endpoint behavior, latency, xruns, and listening results.

## Goose v2026.5 C ABI feasibility prototype (2026-12-04)

- [x] Generate standalone Goose C and exercise the exported API on a dedicated
  Linux worker thread. Initialization, reset, 1,000 fixed-size processing
  callbacks, state inspection, and shutdown all stay on that owner thread.
- [x] Count `malloc`, `calloc`, and `realloc` calls during those callbacks:
  zero. This checks those C allocation entry points for this fixed filter
  prototype; it is not proof that every possible allocation API is absent.
  The effect-owned filter state is 8 B; host buffers are excluded.
- [x] Compile and run the same generated C with Emscripten 7.0.0 and Node.js
  24.18.0. The 64-callback test passes in a 32 MiB fixed WebAssembly heap; the
  resulting `.wasm` is 25,400 B. This is a Node smoke test, not browser audio
  playback or a production chain integration.
- [x] Cross-compile the generated C and C++ host to a 264,199 B Windows `.exe`
  with MinGW-w64. The executable was not run on Windows and does not provide a
  WASAPI device implementation.
- [ ] Test Goose-generated C on Android arm64 with the NDK and on the physical
  device before adopting Goose as a shipping DSP boundary.
- [x] Compare Goose and C++ through the production Sweep Delay ID42 adapter.
  Static profiles are exact; native lifecycle/reconfiguration differs by at
  most 2.98e-8, and prerecorded local-DI browser/WASM output matches the native
  render within 2.98e-8 maximum absolute error. Goose is used for this kernel;
  see the callback and memory results in `LATENCY_AND_QUALITY.md`.
- [x] **Fresh production adapter comparison (2026-12-05):** at 48 kHz stereo,
  128-frame callbacks (2.667 ms budget), both implementations had zero measured
  allocations. Default profile: C++ mean/p99/max 11.951/18.500/62.252 µs
  (0.448/0.694/2.334% of budget; 769,008 B), Goose wrapper
  9.501/14.230/30.780 µs (0.356/0.534/1.154%; 768,312 B). Maximum-bound
  profile: C++ 11.534/19.801/36.741 µs (0.433/0.743/1.378%; 2,305,008 B),
  Goose 8.930/16.350/43.511 µs (0.335/0.613/1.632%; 2,304,312 B). Goose had
  lower mean and p99 in both profiles; C++ had the lower single maximum in the
  maximum-bound profile. Both stayed below one callback deadline. Native
  lifecycle/reconfiguration parity across 90,441 samples was max absolute
  2.98e-8, RMS 7.53e-10, max 85 ULP. HeadlessChrome 151 local prerecorded-DI
  browser/WASM playback used the Goose kernel and matched the native C++ render
  with max absolute error 2.98e-8 and RMS error 1.06e-9. This favors Goose for
  this effect only; it does not settle Android performance or language choice
  for other effects.
- [ ] Measure further production kernels and Android device cost before making
  a blanket language choice for other effects.

## Reference benchmark scope

`make bootstrap-goose-for-benchmark` retrieves the pinned [official Goose v2026.5 release](https://github.com/aardappel/goose/releases/tag/v2026.5)
to `/tmp` and verifies its SHA-256 before extraction.
`make bench-language-dsp` compiles both benchmark programs locally, uses no
third-party packages, and runs five alternating measurement rounds. The tested
kernels share the same stereo input sequence, 128-frame callback, coefficients,
state transitions, and warm-up count. Both builds use `-O2` with fast-math
disabled.

The benchmark estimates audio-thread use as the time spent processing one
callback divided by 128 / 48,000 seconds. This is a reference CPU-budget measure
for one callback thread, not a measurement of total machine CPU utilization.

## Goose v2026.5 versus C++ — Linux baseline (2026-12-04)

Five alternating Release runs used GCC/G++ 13.3.0, `-O2`, disabled fast-math,
and identical 48 kHz stereo blocks. The no-op timing floor was 22 ns average in
both programs. Percentages include clock-read cost, so they are conservative
upper-bound callback estimates, especially for tiny kernels.

| Workload | Mutable state | Language | Average / p99 / p99.9 | Average / p99 of 2.667 ms | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: |
| Drive | 0 B | C++ | 67 / 90 / 120 ns | 0.0025% / 0.0034% | 0 |
| Drive | 0 B | Goose | 80 / 130 / 200 ns | 0.0030% / 0.0049% | 0 |
| One-pole low-pass | 8 B | C++ | 478 / 520 / 1,080 ns | 0.0179% / 0.0195% | 0 |
| One-pole low-pass | 8 B | Goose | 197 / 210 / 450 ns | 0.0074% / 0.0079% | 0 |
| 64-frame stereo feedback delay | 520 B | C++ | 208 / 280 / 470 ns | 0.0078% / 0.0105% | 0 |
| 64-frame stereo feedback delay | 520 B | Goose | 174 / 270 / 530 ns | 0.0065% / 0.0101% | 0 |
| Drive → filter → delay | 528 B | C++ | 725 / 1,000 / 1,370 ns | 0.0272% / 0.0375% | 0 |
| Drive → filter → delay | 528 B | Goose | 447 / 720 / 1,240 ns | 0.0168% / 0.0270% | 0 |

The no-op timing floor was 22 ns average / 30 ns p99 for both builds, with zero
deadline misses.

Goose used about 38% less average callback time for the combined chain and about
28% less at p99. It was substantially faster for the filter, close to C++ for
the delay, and slower for the small drive kernel. Output checksums matched
between implementations. The standalone Goose binary was 92,624 bytes and the
C++ binary 21,464 bytes; these are file sizes, not resident-memory measurements.

This favors prototyping DSP kernels in Goose, but it does not prove Goose is
the production choice. The benchmark does not measure Windows/WASAPI callbacks,
WebAssembly size/speed, full application RSS, or cross-language wrapper cost.
Those integration measurements remain required before selecting the final
production boundary.

## Fresh paired rerun (2026-12-04)

`make bench-language-dsp` passed again with Goose v2026.5, GCC/G++ 13.3.0,
five alternating runs, `-O2`, fast-math disabled, and checksum comparison for
all five workloads. Each entry below is the median timing across runs, shown as
average / p50 / p95 / p99 / p99.9 / maximum nanoseconds. Callback percentages
use the 2.667 ms deadline; all workloads had zero deadline misses.

| Workload | Language | State | Timing ns (avg / p50 / p95 / p99 / p99.9 / max) | Deadline % (avg / p99) |
| --- | --- | ---: | --- | --- |
| No-op floor | C++ | 0 B | 22 / 20 / 30 / 30 / 30 / 4,480 | 0.0008% / 0.0011% |
| No-op floor | Goose | 0 B | 23 / 20 / 30 / 30 / 40 / 10,000 | 0.0009% / 0.0011% |
| Drive | C++ | 0 B | 67 / 70 / 70 / 80 / 100 / 7,720 | 0.0025% / 0.0030% |
| Drive | Goose | 0 B | 73 / 70 / 100 / 120 / 130 / 7,310 | 0.0027% / 0.0045% |
| One-pole low-pass | C++ | 8 B | 474 / 470 / 480 / 490 / 740 / 22,310 | 0.0178% / 0.0184% |
| One-pole low-pass | Goose | 8 B | 195 / 190 / 200 / 200 / 320 / 10,940 | 0.0073% / 0.0075% |
| 64-frame stereo feedback delay | C++ | 520 B | 213 / 190 / 280 / 290 / 510 / 15,370 | 0.0080% / 0.0109% |
| 64-frame stereo feedback delay | Goose | 520 B | 136 / 120 / 220 / 260 / 320 / 11,250 | 0.0051% / 0.0098% |
| Drive → filter → delay | C++ | 528 B | 684 / 670 / 710 / 810 / 5,070 / 36,241 | 0.0256% / 0.0304% |
| Drive → filter → delay | Goose | 528 B | 388 / 340 / 500 / 570 / 1,010 / 23,220 | 0.0146% / 0.0214% |

In this run Goose reduced the combined-chain average by 43% and p99 by 30%;
it was faster on the filter and delay, while C++ stayed faster on the tiny
drive kernel. The no-op floor was 22 ns C++ and 23 ns Goose average, so small
kernel timings include meaningful clock-read overhead. Binary sizes were
21,464 B C++ and 92,624 B Goose; those are executable file sizes, not RSS.
The checked-in host-bridge prototype separately passed 1,000 native callbacks
with zero `malloc`/`calloc`/`realloc` calls, ran 64 callbacks in Node/WASM with
a fixed 32 MiB heap, and cross-built for Windows. The Windows binary was not
executed, and neither test is a production WASAPI or browser audio-chain
measurement.

- [x] **Fresh Goose-versus-C++ rerun:** matching checksums, equal mutable-state
  sizes, five alternating runs, callback-budget percentiles and deadline
  misses recorded above.
- [x] **Reproducibility rerun (2026-12-05):** `make bench-language-dsp` passed
  with Goose v2026.5 and matching GCC/G++ 13.3.0 builds, five alternating runs,
  `-O2`, fast-math disabled, and matching checksums. Each value is the median of
  five runs; timing is average / p99 / p99.9 nanoseconds, followed by average / p99
  percent of the 2.667 ms callback budget. All workloads had zero deadline misses.

  | Workload | Language | State | Timing ns (avg / p99 / p99.9) | Deadline % (avg / p99) |
  | --- | --- | ---: | ---: | ---: |
  | No-op floor | C++ | 0 B | 22 / 30 / 40 | 0.0008% / 0.0011% |
  | No-op floor | Goose | 0 B | 21 / 30 / 30 | 0.0008% / 0.0011% |
  | Drive | C++ | 0 B | 94 / 150 / 320 | 0.0035% / 0.0056% |
  | Drive | Goose | 0 B | 69 / 100 / 130 | 0.0026% / 0.0038% |
  | One-pole low-pass | C++ | 8 B | 473 / 600 / 960 | 0.0177% / 0.0225% |
  | One-pole low-pass | Goose | 8 B | 188 / 200 / 240 | 0.0071% / 0.0075% |
  | 64-frame stereo feedback delay | C++ | 520 B | 192 / 250 / 350 | 0.0072% / 0.0094% |
  | 64-frame stereo feedback delay | Goose | 520 B | 113 / 190 / 250 | 0.0042% / 0.0071% |
  | Drive → filter → delay | C++ | 528 B | 705 / 1,020 / 1,650 | 0.0264% / 0.0383% |
  | Drive → filter → delay | Goose | 528 B | 337 / 480 / 710 | 0.0126% / 0.0180% |

  Goose's combined-chain average and p99 were about 52% lower in this run. The
  drive result was also faster in this run, unlike the 2026-12-04 run; both drive
  measurements are far below 0.01% of the callback budget and close to the clock
  read floor, so that small-kernel ordering is not a reliable language-selection
  signal. Goose's executable was 92,624 B versus 21,464 B for C++; these are file
  sizes, not resident memory. This is still a Linux microbenchmark, not a Windows,
  Android, or browser/WASM performance comparison.
- [ ] Compare an actual production effect through both language adapters,
  including browser/WASM integration cost, before finalizing per-effect language
  selection.
- [x] **Additional reproducibility rerun (2026-12-05):** `make bench-language-dsp`
  passed with Goose v2026.5 and matching GCC/G++ 13.3.0 builds, five alternating
  runs, `-O2`, fast-math disabled, and matching checksums. Timing is the median
  across runs; each row reports average / p50 / p95 / p99 / p99.9 / maximum ns,
  callback-budget average / p99 percent, and deadline misses. All workloads had
  zero misses.

  | Workload | Language | State | Timing ns (avg / p50 / p95 / p99 / p99.9 / max) | Deadline % (avg / p99) | Misses |
  | --- | --- | ---: | --- | --- | ---: |
  | No-op floor | C++ | 0 B | 30 / 30 / 30 / 40 / 40 / 8,530 | 0.0011% / 0.0015% | 0 |
  | No-op floor | Goose | 0 B | 29 / 30 / 30 / 30 / 40 / 380 | 0.0011% / 0.0011% | 0 |
  | Drive | C++ | 0 B | 95 / 90 / 110 / 120 / 160 / 10,320 | 0.0036% / 0.0045% | 0 |
  | Drive | Goose | 0 B | 102 / 90 / 140 / 170 / 260 / 11,321 | 0.0038% / 0.0064% | 0 |
  | One-pole low-pass | C++ | 8 B | 647 / 630 / 660 / 680 / 1,070 / 21,271 | 0.0243% / 0.0255% | 0 |
  | One-pole low-pass | Goose | 8 B | 262 / 250 / 260 / 280 / 440 / 17,120 | 0.0098% / 0.0105% | 0 |
  | 64-frame stereo feedback delay | C++ | 520 B | 276 / 270 / 330 / 350 / 600 / 19,260 | 0.0104% / 0.0131% | 0 |
  | 64-frame stereo feedback delay | Goose | 520 B | 222 / 240 / 280 / 310 / 390 / 12,840 | 0.0083% / 0.0116% | 0 |
  | Drive → filter → delay | C++ | 528 B | 925 / 900 / 1,020 / 1,090 / 1,420 / 20,951 | 0.0347% / 0.0409% | 0 |
  | Drive → filter → delay | Goose | 528 B | 577 / 580 / 660 / 710 / 1,100 / 12,840 | 0.0216% / 0.0266% | 0 |

  Goose's combined-chain mean was 38% lower and p99 was 35% lower in this run;
  it was also faster on the filter and delay. The tiny drive result varied in
  ordering and is close to the clock-read floor, so it is not a reliable choice
  signal. The Goose executable was 92,624 B versus 21,464 B for C++; these are
  file sizes, not resident memory. This Linux microbenchmark does not establish
  Android, Windows, or browser/WASM performance or predict every production
  effect.
- [x] **Latest reproducibility rerun (2026-12-06):** `make bench-language-dsp`
  passed with Goose v2026.5 and matching GCC/G++ 13.3.0, five alternating
  `-O2` runs, fast-math disabled, and matching checksums. Values below are
  medians across runs; CPU use is average / p99 percent of the 2.667 ms callback
  deadline. Every workload had zero deadline misses.

  | Workload | State | C++ average / p99 | Goose average / p99 |
  | --- | ---: | ---: | ---: |
  | No-op floor | 0 B | 0.0008% / 0.0011% | 0.0009% / 0.0011% |
  | Drive | 0 B | 0.0030% / 0.0045% | 0.0031% / 0.0079% |
  | One-pole low-pass | 8 B | 0.0185% / 0.0195% | 0.0074% / 0.0079% |
  | 64-frame stereo feedback delay | 520 B | 0.0082% / 0.0109% | 0.0053% / 0.0098% |
  | Drive → filter → delay | 528 B | 0.0277% / 0.0353% | 0.0144% / 0.0221% |

  Goose's combined-chain average was 48% lower and p99 was 37% lower in this
  run; filter and delay were also faster. Drive timing remains close to the
  measurement floor. The Goose executable was 92,624 B versus 21,464 B for C++;
  those are file sizes, not resident memory. This is still a Linux microbenchmark
  and does not establish a universal language winner or target-device/WASM cost.
- [x] **Sweep Delay ID42 production Goose kernel:** latest 20,000-callback 48 kHz stereo/128-frame run measured p50/p95/p99/p99.9/max at 0.319/0.394/0.476/0.674/1.087% of the 2.667 ms callback budget at defaults and 0.369/0.497/0.562/0.783/0.803% at maximum bounds. Zero allocations over 128 callbacks; production memory 768,312 B default and 2,304,312 B maximum. Native/static profiles, lifecycle tolerance, local-DI browser playback, and Windows cross-build are recorded in `LATENCY_AND_QUALITY.md`.
- [ ] Run the audio path on Android and Windows devices and complete human listening; no physical-device performance claim yet.

## Cathode-inspired static effect descriptor pilot

- [x] Use Cathode's [architecture](https://github.com/Rikarin/Cathode/blob/master/docs/02-architecture.md) and [testing strategy](https://github.com/Rikarin/Cathode/blob/master/docs/03-testing-strategy.md) as inspiration for stable parameter identities, metadata-driven validation, and per-effect conformance checks. Keep the pilot compile-time and project-native; do not add a dynamic catalog or copy Cathode's architecture wholesale.
- [x] Add a reusable compile-time descriptor type and a Stereo Harmonic Tremolo pilot. It records the stable effect ID, picker category, static parameter metadata and smoothing behavior, channel support, fixed latency, effect-owned state bytes, and callback allocation/locking claims. The audio processing code and UI controls remain unchanged. Automated native tests compare descriptor defaults and bounds with live parameters, check the sample-rate-dependent crossover cap (`min(6000 Hz, 0.45 × sample rate)`), and verify the categorized picker row.
- [x] Make the browser Play/reset replay test deterministic. The worklet now resets at the first non-silent input sample and acknowledges that reset before source scheduling. Three consecutive `make web-test-stereo-harmonic-tremolo` runs captured 48,000 stereo frames with exact replay (`resetReplayMaxError: 0`).
- [x] Extend the compile-time descriptor pilot to the project-authored Fast Hard Gate. Its six controls now expose stable keys, defaults, bounds, units, and smoothing metadata; static assertions bind the descriptor to its stable ID, parameter defaults, fixed state size, zero latency, and no-allocation/no-lock contract. `make test-fast-hard-gate` passed and `make windows-cross-build` compiled the shared core; DSP processing behavior is unchanged.

## Audio-Driven Synth language comparison (2026-12-06)

Five alternating Release runs compared the same per-sample envelope/filter
algorithm in C++20 and Goose v2026.5 on Linux. Both used `-O2`; C++ disabled
fast-math and FP contraction. Each run had 3,000 warm-up and 20,000 measured
48 kHz stereo callbacks of 128 frames (2.667 ms deadline). Table values are
the median across runs and show p50 / p95 / p99 / p99.9 / maximum callback
time as a percentage of that deadline.

| Profile | Language | Effect state | Callback budget % (p50 / p95 / p99 / p99.9 / max) | Deadline misses | Benchmark executable |
| --- | --- | ---: | --- | ---: | ---: |
| Defaults | C++ | 1,128 B | 0.0881 / 0.1103 / 0.1406 / 0.3382 / 1.2323 | 0 / 20,000 | 23,512 B |
| Defaults | Goose | 1,120 B | 0.1013 / 0.1020 / 0.1493 / 0.3285 / 0.9469 | 0 / 20,000 | 88,728 B |
| High resonance and drive | C++ | 1,128 B | 0.0885 / 0.0911 / 0.1403 / 0.3375 / 1.2732 | 0 / 20,000 | 23,512 B |
| High resonance and drive | Goose | 1,120 B | 0.1013 / 0.1016 / 0.1024 / 0.3098 / 0.8824 | 0 / 20,000 | 88,728 B |

C++ had the lower p50 in both profiles. Goose had a lower p99 in the high
resonance/drive profile, while C++ was slightly lower at default; tail ordering
also changed by profile. Output checksums stayed within the benchmark's
2e-5-relative tolerance. These five runs show no stable overall CPU winner.
The C++ benchmark executable was smaller; executable file size is not process
RSS or final application size. Keep the current C++ implementation as the
baseline and measure on target hardware before considering an effect-specific
Goose port. This Linux microbenchmark does not measure Android, Windows device,
or browser/WASM end-to-end cost.

### SYN-01 current C++ effect result

The production Audio-Driven Synth Filter is a project-authored envelope-controlled resonant filter and waveshaper, not a pitch tracker or independent oscillator. Its separately measured C++ implementation used 1,128 B native state, added zero fixed frames of latency, and allocated nothing in processing. Across five 48 kHz stereo/128-frame Release runs on Ryzen 9 5950X, median default callback use was 0.0878/0.0882/0.1324/0.2948/1.0770% of the 2.667 ms deadline (p50/p95/p99/p99.9/max); high resonance/drive was 0.0881/0.0885/0.1313/0.3394/1.3347%. Each profile had zero misses in 20,000 callbacks per run. Active browser/WASM state is 1,120 B. The language comparison above measures a portable microbenchmark, so it should not be read as the production effect's result. Full conditions and platform limits are recorded in `LATENCY_AND_QUALITY.md`.

### Per-effect completion gate

For each new or ported effect, its completion checklist must link to evidence in
`EFFECTS_MATRIX.md`, `LATENCY_AND_QUALITY.md`, and the relevant model/research
record. Validate the stable effect ID/category, safe defaults and parameter
bounds against the live controls; state the processing/allocation contract,
effect-owned memory, fixed latency and any capture/tracking response delay; and
record isolated callback-budget p50/p95/p99/p99.9/maximum plus deadline misses.
Run focused native signal/reset/bounds/allocation checks, the categorized
browser/WASM local-audio Play path and native comparison where supported, and the
Windows shared-core cross-build. Mark the implementation checkbox complete
only after these results are recorded; list unavailable device and listening
checks separately. This applies Cathode's descriptor and conformance discipline
to this project's existing architecture rather than copying its stack.

## Verified matched-mode benchmark example

- [x] **HeadRush Prime BBD Delay Classic/Mod CPU and state comparison
  (2026-12-07):** `make test-prime-bbd-delay` and `make
  bench-prime-bbd-delay` pass. A matched 48 kHz stereo/128-frame run interleaved
  30,000 calls per mode on a Ryzen 9 5950X. Mean/p99 callback use was
  0.032245%/0.067500% for Classic and 0.032207%/0.066000% for Mod; both modes
  used 768,120 B native state, so Mod added 0 B, and both had 0 deadline misses.
  The measured mean and p99 deltas are within desktop timing noise and do not
  establish a CPU winner or HeadRush DSP parity. Manual listening and target-
  device measurements remain open.

## Opt-in Linux/JACK paired session capture

`--session-recordings DIR` taps native planar Float32 input and final processed
output once per JACK callback, after the existing graph finishes. The recorder
reuses the 65,536-frame SPSC ring and worker writer, adds no effect stage or
inter-effect conversion, and is disabled by default. The default 2+2-channel
ring uses 1,048,576 B; total fixed recorder buffers use 1,105,920 B, excluding
the worker stack and runtime metadata. Three Release runs with 2,000 measured
128-frame blocks report median p95 copy time 540 ns (510–590 ns), 0.02025% of
the 2.667 ms callback budget. All runs have zero callback allocations, dropped
frames, and deadline misses. This isolates the ring copy from effect DSP and
does not replace physical JACK endpoint or sustained-device measurements.
*** End of File
