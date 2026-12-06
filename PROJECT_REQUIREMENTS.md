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

## Platforms and playback

- Keep the shared DSP usable by Android, Linux, and Windows hosts.
- Build and test the Windows implementation as well as the Android/Linux paths;
  a MinGW cross-build verifies compilation but does not replace Windows device
  testing.
- Support a browser/WebAssembly test path using existing prerecorded plain
  guitar DI audio. The user must be able to select and play the audio through an
  effect chain and hear or capture the processed result.
- Prefer existing local audio fixtures. Keep large reusable fixtures in their
  established shared location and link them into the test tree where appropriate.

## Real-time DSP and resource use

- Choose safe, musically useful defaults. Effects are disabled by default unless
  the existing host contract requires otherwise.
- Prioritize low and predictable latency. Processing must use bounded,
  preallocated state and perform no allocation, file I/O, locks, logging, or UI
  work in the audio callback.
- Reuse buffers and state where possible. Document any added latency, persistent
  state, delay storage, or browser/WASM memory.
- Measure each effect in isolation and in representative chains. Record callback
  p50, p95, p99, p99.9, maximum, and deadline misses, and report CPU use as a
  percentage of the callback budget. State the CPU, compiler, build mode, sample
  rate, channel count, and frame count. Separate desktop measurements from
  Android/Linux/Windows device results.
- Test allocation-free processing, parameter bounds, reset and bypass behavior,
  finite output, channel handling, callback partitioning, and dry-path latency
  where applicable.
- Compare C++ and Goose on matched representative workloads before choosing a
  language for a production kernel. Keep C++ for host and platform audio work
  where it remains the best fit; do not rewrite effects wholesale based on a
  microbenchmark.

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
