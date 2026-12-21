# Linux JACK live audio host

The Linux command-line host uses the JACK client API and works through a JACK
server or a PipeWire JACK compatibility server. It reuses the portable
`WasapiLiveEffectProcessor`; the effect code itself does not depend on WASAPI.
The host can run one selected effect with `--effect`, or load a supported saved
preset graph with `--preset`. Preset mode can start at a saved scene, and the
terminal accepts live `base`, `scene <ID>`, and `bypass <STAGE-ID> on|off`
commands. The host validates and prepares graph changes away from the audio
callback, then uses the prepared 256-frame handoff; rejected requests leave the
active graph running. The preset runtime rejects unsupported stages and
settings rather than silently ignoring them.

## Build and run

The JACK development headers and client library must already be installed.
Configure/build in the separate ignored `build/linux-jack-host` directory:

```sh
make build-linux-jack-host
make test-linux-jack-host
```

The host never starts JACK or changes system audio settings. When using
PipeWire's JACK compatibility client, prefix it with `pw-jack`:

```sh
pw-jack build/linux-jack-host/tabletfx_linux_jack_host --list-ports
pw-jack build/linux-jack-host/tabletfx_linux_jack_host \
  --effect mice-distortion --channels 1
```

The host registers `Multifx:input_1` and `Multifx:output_1` for the default
mono guitar path. It auto-connects the first physical audio capture and
playback ports when JACK reports them. Otherwise, connect ports in a patchbay
or pass exact names from `--list-ports`:

```sh
pw-jack build/linux-jack-host/tabletfx_linux_jack_host \
  --effect mice-distortion --capture-port 'device:capture_1' \
  --playback-port 'device:playback_1'
```

To load a saved graph, select its optional initial scene by ID:

```sh
pw-jack build/linux-jack-host/tabletfx_linux_jack_host \
  --preset ./preset.json --scene SCENE_ID
```

Replace `SCENE_ID` with an ID printed by `--list-scenes`.

`--list-scenes` validates and lists the preset's scene IDs without opening a
JACK client. In preset mode, type `base`, `scene <ID>`, or
`bypass <STAGE-ID> on|off` and press Enter to request a live graph change.
Changes are prepared on the control thread. The active graph continues to run
if a request is invalid or cannot be prepared.

The saved-preset host loads local NAM input reference profiles from
`$XDG_CONFIG_HOME/multifx/input-calibration.json`, falling back to
`$HOME/.config/multifx/input-calibration.json`. Use
`--input-calibration-profile FILE` to override that path. Default loading
requires one explicit `--capture-port` per input channel and an exact profile
match for every selected port. JACK port names are session routing keys, not
persistent device identities. Missing matches and unequal stereo channel
references stay neutral. Missing or unreadable profile stores are neutral and
are never silently replaced.

To create or update profiles from a known reference recording, add the WAV and
its known analog reference level:

```sh
pw-jack build/linux-jack-host/tabletfx_linux_jack_host \
  --preset ./preset.json --channels 2 \
  --capture-port 'device:capture_1' \
  --capture-port 'device:capture_2' \
  --input-calibration-profile ./input-calibration.json \
  --calibration-reference-recording ./known-1k-tone.wav \
  --calibration-reference-dbu -18 \
  --calibration-tone-hz 1000 \
  --calibration-reference-source manual
```

The WAV must contain one recorded channel for each selected capture port in the
same order, recorded through those inputs at the same gain setting. Profile
measurement is control-thread work; invalid channel data rejects the complete
update. A later exact session-key match is required before NAM calibration can
activate. A JACK port name does not prove persistent hardware identity.

For stereo, use `--channels 2` and repeat each explicit port option once.
`--manual-routing` registers the ports but leaves connections to a patchbay or
`jack_connect`. A missing route is fail-silent; the main thread reports route
loss and resumes processing after the connections return. If the JACK server
stops, the client retries the connection. A sample-rate or quantum change
silences the callback while the host rebuilds the effect and buffers outside
the audio callback.

## Audio and callback boundaries

JACK delivers planar float32 at the server's one active sample rate. The bridge
copies the selected mono or stereo planes into the processor's interleaved
float32 workspace once at input and copies the result back to JACK's output
planes once at output. This is layout adaptation only: channels and sample rate
stay the same, and the DSP chain remains float32 from its first stage through
its final stage. There is no PCM conversion, generic channel remapping, or
device-rate conversion between effects. The JACK server or its hardware backend
owns any physical-interface PCM conversion at the device boundary.

All workspaces and effect state are prepared before activation. The JACK
callback only reads JACK buffers, copies float samples, runs processor blocks
of at most 128 frames, and writes output. It does not allocate, lock, log, or
perform file/network I/O. Variable callback lengths up to the prepared
capacity are split into bounded processor blocks. If a callback exceeds the
capacity, it writes silence and asks the control thread to reprepare; capacities
above 32,768 frames are rejected.

The host reports the actual server sample rate and quantum, selected effect,
registered port names, workspace bytes, processor object bytes, selected
effect state when the processor exposes it, and JACK xrun count. The automated
test reports the Mice Distortion bridge's p50/p95 time as a percentage of the
48 kHz / 128-frame callback deadline, using local prerecorded Guitar-TECHS DI
audio. That is a software callback measurement, not a complete chain budget or
a hardware round-trip latency measurement.

Repeated Release runs on an AMD Ryzen 9 5950X with GCC 13.3 measured 1.560–2.871 µs
p50 and 1.660–3.080 µs p95 per stereo 128-frame callback: 0.05850–0.10766%
p50 and 0.06225–0.11550% p95 of the 2.667 ms deadline. The measured path
included the Mice Distortion processor, shared output limiter, and
planar/interleaved copies. Both runs made zero callback allocations. The
prepared 512-frame stereo test workspace was 8,192 B, the shared processor
object was 11,360 B, and Mice Distortion state was 104 B. The run-to-run range
is a reference point, not a target-device budget.

The effect-only and saved-preset modes have automated local prerecorded-guitar
coverage, including preset/scene/bypass transitions. Real JACK/PipeWire server
routing, physical input/output, server restart, device removal/reconnect,
profile matching on actual hardware, and measured hardware round-trip latency
still need a manual audio-interface check. The CLI does not provide arbitrary
graph editing or save edited presets.

## Persistent input-profile identity

Explicit JACK capture-port names are session routing keys only. JACK documents
that port names may change and that a JACK UUID identifies an object only for
that object's lifetime. JACK metadata is optional key/value data attached to
JACK objects; it does not create or guarantee a persistent hardware identity.
The current host therefore does not persist a physical interface identity from
a JACK port name or UUID.

PipeWire can expose device properties such as `device.serial` when available,
along with vendor and product properties. However, PipeWire's documented JACK
compatibility mapping exposes a device as `N/A`; JACK clients see nodes as
clients and ports as ports. The generic JACK API path used here cannot reliably
map a selected capture port back to those PipeWire device properties. A future
PipeWire-native identity provider could resolve and validate a locally
user-confirmed device key on the control thread. When running against JACK
without such a provider, or when a property is absent, shared, changed, or
ambiguous, calibration must remain neutral. Do not persist or log raw serials
or other hardware identifiers.

These identity limits were checked on 2026-12-18 against the JACK
[metadata guide](https://jackaudio.org/metadata/) and
[port API](https://jackaudio.org/api/group__PortFunctions.html), plus the
PipeWire [device properties](https://docs.pipewire.org/page_man_pipewire-props_7.html)
and [JACK object mapping](https://docs.pipewire.org/page_objects_design.html).
This audit does not add a new audio backend, callback lookup, buffer, sample
conversion, or ADC/DAC stage; the existing single host input/output boundary
and Float32 effect path remain unchanged.

## Global levels, gate, and meters

Global input trim, output level, input gate, and held peak readings sit outside
the replaceable preset/scene graph. Defaults are 0 dB input/output, gate Off,
and a −62 dBFS threshold. Project gain bounds are −24…+12 dB; threshold bounds
are −80…−20 dBFS. The gate processes the trimmed input before the graph, with
6 dB hysteresis, 2 ms attack, 20 ms detector release, 30 ms hold, and 80 ms
close release. It uses fixed state and does not allocate or add a sample buffer
in the JACK callback.

Startup options are `--input-gain-db -24..12`, `--output-gain-db -24..12`,
`--input-gate on|off`, and `--input-gate-threshold-db -80..-20`. Live stdin
commands are `input-gain <dB>`, `output-gain <dB>`, `gate on|off`,
`gate threshold <dB>`, and `meter`. The input meter is post-trim and pre-gate;
the output peak follows the complete graph and global output level. `meter`
consumes and resets each held peak reading.

Settings are saved per user in
`$XDG_CONFIG_HOME/multifx/global-audio.json`, falling back to
`$HOME/.config/multifx/global-audio.json`. Invalid files use neutral defaults
and are left untouched. These controls remain active when presets or scenes
change. The live JACK/PipeWire device route and human listening still require
physical verification.
