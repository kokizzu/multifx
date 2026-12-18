# Android Oboe live-audio host boundary

This is the Android-specific native callback layer. The Android app still has
to request `RECORD_AUDIO`, select device IDs through Android's device list,
open the input/output pair, and keep the host alive from its foreground audio
service.

## Stream setup

`open_android_oboe_stream_pair()` opens playback first, then opens capture at
the negotiated playback rate, following Oboe's `FullDuplexStream` guidance.
It requests LowLatency/Shared streams, a 128-frame data callback, exact channel
counts, and no Oboe format/channel conversion. Float32 is the default format
preference; PCM16 is tried as fallback for each endpoint (and the preference
can be reversed). The result reports the actual sample rate,
formats, channel counts, device IDs, buffer capacities, and burst sizes.
`AndroidOboeFullDuplex::prepare()` rejects rates/layouts that the current
boundary cannot handle; it will not hide a sample-rate conversion in an effect.
When a device ID was requested, the factory compares it with the opened
stream's actual ID and closes both streams if either route differs. It installs
an Oboe routing callback on both streams. Any later route-change notification
stops the active pair and latches a lock-free reconnect request; the app must
reopen both streams and confirm the selected input/profile again before audio
starts. Route IDs from the callback are not retained or logged.

The control thread configures the shared float processor using the reported
rate and channel counts, calls `prepare()`, then `start_pair()`. Oboe's
`FullDuplexStream` synchronizes input reads to the output callback. Its startup
drain/cushion behavior may intentionally leave the output silent while the two
streams reach stable alignment. That is startup synchronization; the bridge
itself never inserts a silent block between processed frames.

The callback signature also matches
`WasapiPresetGraphProcessor::process_callback`: prepare the preset graph with
the negotiated `AndroidOboeStreamInfo`, then pass that static callback and the
prepared graph as the context. The existing realtime graph switcher can then
keep preset/effect changes at a block boundary and crossfade without restarting
either Oboe stream. This Android callback layer does not construct or own the
graph and cannot guarantee gapless switching if the caller passes a processor
that stops/recreates streams or bypasses the prepared graph handoff.

## Sample path

Capture Float32 is passed directly to the processor. Capture PCM16 is decoded
once into a preallocated float workspace. `WasapiLiveEffectProcessor` or
another compatible callback then processes only interleaved float32 samples,
in chunks no larger than 128 frames. Render Float32 is written directly;
render PCM16 uses one preallocated float workspace and one final saturating
conversion. No effect stage sees PCM16, and no per-effect ADC/DAC conversion
or format conversion exists.

When Oboe returns fewer capture frames than the render callback requests, the
bridge processes the available input and feeds float zero for the missing tail
so the output callback stays fully written and stateful effects advance. It
counts missing and discarded frames. This is observable recovery behavior;
the tests do not claim that an Android device never under-runs.

The audio callback only processes samples and updates lock-free, saturating
32-bit counters, which also avoid hidden mutex-backed 64-bit atomics on 32-bit
ARM. It does not allocate, lock, log, or access files. Scratch buffers are
allocated during `prepare()` and their size is exposed as `workspace_bytes()`.
For the 48 kHz stereo / 128-frame native contract benchmark, the Float32 path
uses no bridge scratch; the PCM16/PCM16 path uses two 128-frame stereo float
buffers (2,048 B). Oboe's own stream/input buffers are additional and must be
measured on the device.

An Oboe error or failed nonblocking input read sets a lock-free reconnect
request. A routing-change notification also invalidates the current pair, and
the callback refuses to start that pair again until the stream factory opens a
fresh one. The app's lifecycle/control thread must stop and reopen both
streams together, confirm the actual route, resolve any profile off callback,
reconfigure the processor using the new negotiated settings, and start the pair
again. A hardware route change can require a stream interruption; the no-gap
effect/preset transition guarantee applies while the same stream remains open.
This library layer does not own Android permissions,
foreground-service notifications, Activity lifecycle, or device-selection UI.

## Local checks and limits

Run the dependency-free native callback contract suite from the repository root:

```sh
make -s test-android-audio-boundary
```

The suite uses a local Oboe API stub to exercise callback setup, format fallback,
output-first stream order, matched rate, partial reads, boundary conversion,
channel edge handling, rejection/closure on an actual-route mismatch, route
change invalidation, reconnect signalling, and allocation-free callbacks.
It does not download Oboe, Android SDK/NDK packages, or build an APK. The root
CMake project includes `cmake/AndroidOboeHost.cmake`; an Android build enables
the host target when it provides an installed Oboe CMake package exporting
`oboe::oboe` or `oboe`. The Android app must still supply its SDK/NDK and wire
permissions, lifecycle, foreground service, and device selection.
Current checkout validation is native Release with GNU C++ 13.3; Oboe/NDK
compile, APK build, USB/headphone routing, disconnect recovery, permissions,
latency, CPU, and sustained manual listening remain device checks.

On the local AMD Ryzen 9 5950X / Linux x86_64 host, GNU C++ 13.3 Release,
2,000 warm-up and 20,000 measured 48 kHz stereo / 128-frame callback calls
used a 2.667 ms deadline. The latest native bridge run reported:

| Endpoint path | Object / scratch | p50 / p95 / p99 / p99.9 / max of callback budget | Deadline misses | Allocations |
| --- | ---: | ---: | ---: | ---: | ---: |
| Float32 in/out | 112 B / 0 B | 0.0068 / 0.0105 / 0.0135 / 0.0184 / 0.8036% | 0/20,000 | 0 |
| PCM16 in/out | 112 B / 2,048 B | 0.0480 / 0.0480 / 0.0896 / 0.2783 / 1.2266% | 0/20,000 | 0 |

These runs contain a tiny two-stage test processor and bridge work only. They
are native host checks, not Android CPU, Oboe buffering, full-chain, or device
latency estimates.

The Oboe class API and full-duplex sequence were checked against Google's
[FullDuplexStream API](https://google.github.io/oboe/classoboe_1_1_full_duplex_stream.html),
[LiveEffect sample](https://github.com/google/oboe/blob/main/samples/LiveEffect/README.md),
and [AudioStreamBuilder API](https://google.github.io/oboe/classoboe_1_1_audio_stream_builder.html)
on 2026-12-16. Oboe dependency version, NDK, minimum Android API, and the target
tablet ABI remain unpinned because the repository has no Android application
project or installed NDK.

## Persistent input-profile identity

The native adapter receives the requested and actual Oboe device IDs, but these
are routing values for the current Android audio session, not durable profile
identities. Android documents `AudioDeviceInfo.getId()` as an internal device
ID. Oboe's `setDeviceId()` requests a stream route using that ID, and the opened
stream exposes its actual ID for verification. `AudioDeviceInfo.getAddress()`
contains device-specific parameters, but the API does not promise that the value
is stable across reconnects or device changes. Do not persist or log those raw
values as calibration keys.

The repository has no Android app to enumerate `AudioManager` devices, confirm a
user-selected input, or provide a locally persisted opaque key. Until that app
layer exists, Android profile lookup remains neutral. A future app must verify
the actual opened input route on every stream start, resolve any user-confirmed
local profile key on the control thread before audio begins, and leave the
profile unapplied when the route is missing or ambiguous. No device-ID lookup,
profile I/O, or identifier logging belongs in the audio callback. The capture
PCM decode, shared Float32 effect chain, and final render encode boundaries
remain unchanged.

Identity limits were checked on 2026-12-18 against Android's
[AudioDeviceInfo API](https://developer.android.com/reference/android/media/AudioDeviceInfo)
and Google's [Oboe AudioStreamBuilder API](https://google.github.io/oboe/classoboe_1_1_audio_stream_builder.html)
and [AudioStream API](https://google.github.io/oboe/classoboe_1_1_audio_stream.html).
The routing callback interface and builder registration are documented by
[Oboe AudioStreamRoutingCallback](https://google.github.io/oboe/classoboe_1_1_audio_stream_routing_callback.html)
and [AudioStreamBuilder::setRoutingCallback](https://google.github.io/oboe/classoboe_1_1_audio_stream_builder.html).
The Oboe version is still unpinned and no Android SDK/NDK build was available;
the native stub test verifies the callback contract, while an Android build and
device route-change exercise remain manual integration checks.
