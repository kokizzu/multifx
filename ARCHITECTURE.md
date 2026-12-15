# Architecture decision record 0001 — shared native application

**Status:** proposed; platform/API and licensing validation required before the first shipping build.

## Decision direction

Use a headless C++20 DSP/audio graph as the shared product core, CMake for reproducible builds, and Qt 6 Quick/QML for the editor. Implement Android audio with Oboe, Linux audio with a JACK-compatible backend (including PipeWire JACK), and Windows audio with WASAPI. Keep platform audio adapters behind one backend interface; keep preset and processor formats platform-independent. The Linux, Windows, and Android builds must share the same effect IDs and serialized parameter meanings.

The Windows backend is an explicit user requirement added to the Android/Linux scope in `GOAL.md`; it is not optional or inferred from cross-platform C++ alone.

## Channel-layout conversion

The shared DSP core provides a stateless mono/stereo converter for 1- and 2-channel interleaved float audio. Mono-to-stereo duplicates each sample; stereo-to-mono defaults to arithmetic average `(L + R) / 2`, with an explicit equal-power option `(L + R) / sqrt(2)`. Equal-power can exceed full scale and does not clip or normalize. Same-layout conversion preserves samples. The converter does not resample, spatialize, or accept layouts above stereo. It performs no allocation or persistent-state work, permits exact-start in-place conversion, and rejects partial buffer overlap. The offline WAV renderer exposes output layout and summing policy; the browser/WASM module compiles and self-checks the same code.

## Parallel routing utility (UTL-05)

The shared core provides `split_to_parallel` and `ParallelMixer` primitives for mono/stereo float blocks. Split copies the source into two preallocated caller buffers; the mixer sums dry audio and two branches with independent gains, stereo balance, and per-branch phase inversion. The default is dry-only. Gain/balance/polarity changes ramp over 10 ms unless configured otherwise. Processing is stateless, allocation-free, and adds no algorithmic latency; the mixer object occupies 112 B. Buffer/layout errors are rejected and documented exact-start aliasing is supported. Native CTest, the WASM startup self-check, and a Windows cross-build exercise it. This does not yet mean the preset graph/editor or live scheduler can create parallel routes; those remain separate integration work. Linux 48 kHz/128-frame stereo p50/p95 is 0.0019/0.0023% of the block deadline for splitting and 0.0064/0.0071% for mixing.

## Prepared graph handoff

`include/tabletfx/audio/realtime_effect_graph_switcher.hpp` provides a shared-core graph handoff primitive. The control thread prepares a replacement `RealtimeEffectChain` and submits its pointer; the audio callback adopts it at the next block boundary and linearly crossfades for 256 frames. Each effect consumes and produces interleaved float32. The interface ADC samples the analog input; WASAPI decodes the endpoint's PCM samples to float once before the first effect, then encodes the final float block once after the last effect for the interface DAC. Browser audio already arrives as float. No PCM/float conversion occurs between effects. The output block doubles as the replacement graph's work buffer; outside the overlap, only the active graph runs in place. During the overlap, the old graph uses one audio block and each graph uses its own dry scratch. At 128-frame stereo, those three additional workspaces use 3,072 B; the switcher object is 120 B on the measured 64-bit build after adding tail-policy state. Exact in-place input/output is supported, while partial overlap is rejected. The callback adds no fixed latency and performs no allocation, lock, construction, destruction, or PCM conversion. The old graph is published to the control thread only after its final callback use. Workspace copies are float memory movement, not conversions.

Tail handling is opt-in through `GraphTailPolicy::drain(maximum_frames, quiet_frames, threshold)`; cut remains the default. A drain cap must reserve 256 frames to ramp old-tail audio in and 256 frames to ramp it back to zero. After the crossfade, the old graph receives zero input and its output is mixed additively into the active graph. It is reclaimed after the configured maximum (with the final 256-frame fade-out) or a full quiet window below the configured threshold. This only preserves tails actually emitted when that old graph processes zeros. Free-running effects may drain to the cap, and additive tail mixing can exceed full scale, so real presets need headroom or a final limiter and effect-specific tail tests. The callback reuses the same preallocated workspaces.

The native Release benchmark uses GNU 13.3.0 on an AMD Ryzen 9 5950X at 48 kHz stereo / 128 frames (2.667 ms deadline), with eight lightweight gain stages per graph, 2,000 warm-up and 20,000 measured callbacks. A single run reported steady p50/p95/p99/p99.9/max 0.0075/0.01575/0.01875/0.02325/0.268125%, crossfade 0.01875/0.01875/0.029625/0.039/0.276%, and tail-drain 0.022125/0.042375/0.04725/0.051375/1.73591% of the callback budget, with 0/20,000 deadline misses in all three profiles. The drain profile processes the old eight-gain graph for up to 512 frames; it measures wrapper/second-graph work, not delay or reverb DSP. The toy case has two 664 B chain objects, 256 B combined processor state, 120 B switcher state, and 3,072 B additional workspaces. Host load sampled at 16:30 was 10.04/10.47/10.49. These loaded-host measurements are preliminary and are not representative pedal-chain performance or a stable CPU estimate; profile full effects on target devices before setting a preset budget.

This primitive still does not connect to a complete preset editor, saved graph format, WASAPI/Android/Linux scheduler, or browser graph handoff. The browser audition page has eight local effect-mask scene slots: a validated enabled/bypassed array is sent in one message to the existing fixed chain, and its current per-effect transitions start on the next block. The slots store no parameters, routes, assets, or scene overrides, and do not use this graph switcher. The fixed chain already uses 120,848,384 B of 128 MiB WASM memory, so duplicating it is not a viable transition design; active-only graph allocation is needed first. The generic native tail policy and its automated tests are not yet integrated with application presets, platform audio callbacks, or representative delay/reverb implementations. PRE-01/PRE-06/PRE-08 remain open until complete persistence, platform integration, real-effect tail coverage, and target-device CPU/memory checks are complete.

## Browser/WASM test target

Add a browser test application that reuses the C++ DSP processors compiled to WebAssembly, rather than maintaining a second set of effect algorithms. Use a Web Audio `AudioWorklet` to feed fixed-size blocks into the selected effect chain and send its processed output to the browser's audio destination. Load a user's local guitar audio file in the page; do not upload it. The Play button is a user gesture that starts/resumes audio and must play the processed chain result, not the dry input. Provide stop/rewind and dry/wet comparison controls.

Prepare the WASM module, effect state, and bounded buffers before playback. The render callback must not allocate, block, log, access files, or rebuild the graph. Add browser automation that loads a local prerecorded test WAV, activates the chain, presses Play, captures the output, verifies non-silent processed audio, and compares deterministic WASM output with the native offline C++ renderer within a documented numeric tolerance. Report the browser/version, sample rate, render block/callback deadline, CPU percentage for each processor and the whole chain, and memory use. Browser playback and benchmarks do not prove native Oboe, JACK/PipeWire, or WASAPI device support or live round-trip latency.

The browser/WASM test page uses the same C++ DSP chain in an AudioWorklet; its build, headless audio comparison, memory figures, and timer-resolution limitation are recorded in `AUDIO_COMPATIBILITY.md` and `IMPLEMENTATION_CHECKLIST.md`. The implementation is an audition/test page, not a full graph editor. Manual audible-output verification remains open.

Before the worklet reports ready, it prepares the 31 currently identified
optional effects that otherwise allocate on first activation. The current
HeadlessChrome 151 result uses 12,974,696 B of class-reported lazy effect state
and 120,848,384 B of 134,217,728 B WASM linear memory. This is a deliberate
startup memory cost to keep later effect enables from allocating in the
rendering path. The browser continuity test checks the first prepared
Spectral Reverb switch for stable memory and no worklet restart; add any future
lazy effect to the measured preparation set and regression.

## Windows WASAPI backend status

An initial event-driven shared-mode WASAPI backend now lives in `include/tabletfx/audio/wasapi_backend.hpp` and `src/audio/wasapi_backend.cpp`. It opens the default capture/render endpoints, accepts supported PCM 8/16/24/32-bit or float32 mix formats, converts into bounded float32 scratch buffers, splits endpoint events into prepared blocks, and exposes startup errors and capture underrun/overrun counters. The processing callback performs no repository-owned allocation or lock operations.

Format conversion occurs at the host edges: captured PCM is decoded to float32 once into the input ring; the live processor passes float32 through the shared effect chain; its channel mapper runs only at chain entry/exit if the endpoint layouts differ; and the final float32 samples are encoded for the render endpoint once. The Windows adapter currently copies samples through preallocated float buffers even when channel layouts match; these are block-buffer copies, not PCM/float conversions. Effects receive the shared float sample span, and only an explicitly reduced wet/dry mix takes a per-stage dry snapshot. Effects do not perform ADC/DAC or device-format conversion. The ADC and DAC themselves are in the audio interface. Browser audio already supplies float samples. Android/Linux live adapters are still future work and must follow this same single-boundary-conversion design.

Some algorithms perform interpolation, resampling, or decimation on float data for their own signal processing, such as pitch shifting, variable-rate looper playback, or a reduced-rate detector branch. Cabinet IR rate adaptation happens while the IR is loaded. These are effect-specific DSP operations, not repeated PCM/device-format conversions; keep them inside the effect or setup path and do not add a generic converter between serial stages. Host sample-rate adaptation is a separate boundary concern, and the current WASAPI backend rejects mismatched capture/render rates instead of resampling.

`make windows-cross-build` cross-compiles the shared DSP/offline CLI and a WASAPI object-lifecycle smoke executable with MinGW-w64. This does not run the executable or establish Windows runtime support. The initial backend requires equal capture/render sample rates and currently has no device selection, resampling, exclusive mode, GUI integration, or hardware latency measurement; keep those checks open in `AUDIO_COMPATIBILITY.md`.

## Alternatives considered

1. Reuse selected Amp Rack host concepts or effect source. Advantage: existing Android guitar-host work; risk: mixed per-file licenses, prebuilt-only processors, existing host lifecycle choices, and incomplete integration.
2. Adapt its Alana desktop counterpart. Advantage: desktop editor precedent; risk: does not supply one shared portable audio core or Android lifecycle.
3. Build a new shared core and integrate individually audited open-source DSP. Advantage: explicit real-time contract, cross-platform presets, and shared processor identity; cost: more engineering and source/license review.

## Selection criteria and constraints

- Demonstrable full-duplex audio on each supported host.
- No allocation, lock, wait, I/O, logging, GUI work, or graph rebuild in the audio callback.
- Bounded CPU, memory, queues, latency, graph size, and imported data.
- Prepared graph swaps with safe deferred reclamation and a known-good fallback.
- Correct licenses for the actual linked files and transitive dependencies.
- Per-processor callback cost reported as percentage of the callback time budget; whole-chain load measured separately.
- No Android Linux plugin binaries or Windows VST DLLs presented as portable processors.

## Validation gates

Before accepting this ADR: verify Qt release support for all three targets; Android Qt/Oboe lifecycle and 4 GB physical RAM; Linux JACK/PipeWire routing; Windows WASAPI endpoint/format negotiation; package sizes; build baseline; licenses; and whether native UI and backend APIs can be tested in the available environment. Record actual versions in `RESEARCH.md`. Revise this decision only with evidence.

## External effects-loop routing status

The current browser/WASM audition path has a single input and output and limits the chain to one or two channels. The initial Windows WASAPI backend uses the default capture and render endpoints; it has no endpoint selection or independent hardware send/return routes. Android/Linux full-duplex host routing is still future work. A hardware FX Loop block must wait until a host can route an external send and return at a selected point in the chain, with bounded buffers and device-format handling. A pass-through DSP block would not provide that capability.
