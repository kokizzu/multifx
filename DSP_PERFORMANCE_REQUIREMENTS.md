# DSP Performance Requirements

This document records the implementation and verification rules for TabletFX
audio effects. The full product scope is tracked in
`/tmp/TabletFX_Full_Goal_Prompt.md`.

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

## Language benchmark checklist

- [x] Add a repeatable Goose-versus-C++ benchmark for drive, one-pole low-pass,
  short feedback delay, and the combined chain.
- [x] Obtain the official Goose v2026.5 compiler into `/tmp` and verify the
  release SHA-256. The pre-existing `goose` executable is a database migration
  tool.
- [x] Run and record the paired benchmark with matching GCC/G++ 13.3.0 builds.
- [ ] Decide the production DSP language using measured performance and the
  actual WASAPI/WebAssembly integration constraints.
- [ ] Verify production callbacks are allocation-free and report per-effect
  state bytes and callback-budget usage.
- [ ] Implement and verify the Windows audio path, including the real device
  flow and buffer handling.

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
- [ ] Compare Goose and C++ through a real effect adapter and browser/native
  chain, then decide the production DSP language. The microbenchmark and this
  ABI smoke test alone do not settle that decision.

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

This favors prototyping DSP kernels in Goose, but it does not yet prove Goose is
the production choice. The benchmark does not measure Windows/WASAPI callbacks,
WebAssembly size/speed, full application RSS, or cross-language wrapper cost.
Those integration measurements remain required before selecting the final
production boundary.
- [x] **Sweep Delay ID42 production Goose kernel:** latest 20,000-callback 48 kHz stereo/128-frame run measured p50/p95/p99/p99.9/max at 0.319/0.394/0.476/0.674/1.087% of the 2.667 ms callback budget at defaults and 0.369/0.497/0.562/0.783/0.803% at maximum bounds. Zero allocations over 128 callbacks; production memory 768,312 B default and 2,304,312 B maximum. Native/static profiles, lifecycle tolerance, local-DI browser playback, and Windows cross-build are recorded in `LATENCY_AND_QUALITY.md`.
- [ ] Run the audio path on Android and Windows devices and complete human listening; no physical-device performance claim yet.
