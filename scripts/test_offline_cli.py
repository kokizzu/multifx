#!/usr/bin/env python3
"""Exercise the real offline render CLI with a deterministic local WAV fixture."""

from __future__ import annotations

import argparse
import math
from pathlib import Path
import struct
import subprocess
import tempfile
import wave


def write_pcm16_channels(path: Path, sample_rate: int, channels: int, samples: list[int]) -> None:
    payload = struct.pack("<" + "h" * len(samples), *samples)
    block_align = channels * 2
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF", 36 + len(payload), b"WAVE", b"fmt ", 16,
        1, channels, sample_rate, sample_rate * block_align, block_align, 16,
        b"data", len(payload),
    )
    path.write_bytes(header + payload)


def write_aiff_pcm16_channels(path: Path, channels: int, samples: list[int],
                              *, frame_count: int | None = None,
                              form_type: bytes = b"AIFF") -> None:
    if len(form_type) != 4:
        raise ValueError("AIFF form type must be four bytes")
    frames = len(samples) // channels if frame_count is None else frame_count
    common = struct.pack(">HIH", channels, frames, 16) + bytes.fromhex(
        "400ebb80000000000000",
    )
    sound = struct.pack(">II", 0, 0) + struct.pack(">" + "h" * len(samples), *samples)
    chunks = b"COMM" + struct.pack(">I", len(common)) + common
    chunks += b"SSND" + struct.pack(">I", len(sound)) + sound
    body = form_type + chunks
    path.write_bytes(b"FORM" + struct.pack(">I", len(body)) + body)


def write_pcm16(path: Path, sample_rate: int, samples: list[int]) -> None:
    write_pcm16_channels(path, sample_rate, 1, samples)


def check_bass_attack_softener(executable: Path) -> None:
    sample_rate = 48000
    frames = 5760
    samples = []
    for frame in range(frames):
        time_seconds = frame / sample_rate
        low = 12000.0 * math.sin(2.0 * math.pi * 65.0 * time_seconds)
        within_pluck = frame % 2400 < 360
        transient = (
            6000.0 * math.sin(2.0 * math.pi * 5200.0 * time_seconds)
            if within_pluck else 0.0
        )
        samples.append(round(low + transient))

    with tempfile.TemporaryDirectory(prefix="tabletfx-bass-attack-softener-cli-test-") as directory:
        root = Path(directory)
        source = root / "bass-like-input.wav"
        dry_output = root / "dry-output.wav"
        default_output = root / "default-output.wav"
        endpoint_output = root / "endpoint-output.wav"
        zero_mix_output = root / "zero-mix-output.wav"
        write_pcm16(source, sample_rate, samples)
        dry_result = subprocess.run(
            [str(executable), "render", str(source), str(dry_output)],
            capture_output=True, text=True, check=True,
        )
        if "processors=0" not in dry_result.stdout:
            raise AssertionError(f"Bass Attack Softener must default to bypass: {dry_result.stdout}")

        default_result = subprocess.run(
            [str(executable), "render", str(source), str(default_output),
             "--bass-attack-softener"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in default_result.stdout:
            raise AssertionError(f"Bass Attack Softener CLI did not enable the effect: {default_result.stdout}")

        endpoint_result = subprocess.run(
            [
                str(executable), "render", str(source), str(endpoint_output),
                "--bass-attack-softener-sensitivity", "4",
                "--bass-attack-softener-softening", "1",
                "--bass-attack-softener-tone-hz", "18000",
                "--bass-attack-softener-mix", "1",
                "--bass-attack-softener-level-db", "12",
                "--bass-attack-softener-smoothing-ms", "0",
            ],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in endpoint_result.stdout:
            raise AssertionError(f"Bass Attack Softener controls did not enable one processor: {endpoint_result.stdout}")

        zero_mix_result = subprocess.run(
            [
                str(executable), "render", str(source), str(zero_mix_output),
                "--bass-attack-softener-sensitivity", "0.25",
                "--bass-attack-softener-softening", "0",
                "--bass-attack-softener-tone-hz", "800",
                "--bass-attack-softener-mix", "0",
                "--bass-attack-softener-level-db", "-24",
                "--bass-attack-softener-smoothing-ms", "100",
            ],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in zero_mix_result.stdout:
            raise AssertionError(f"Bass Attack Softener lower endpoints did not enable one processor: {zero_mix_result.stdout}")

        def read_float_samples(path: Path) -> tuple[float, ...]:
            data = path.read_bytes()
            if len(data) < 44:
                raise AssertionError(f"Bass Attack Softener output is truncated: {path.name}")
            header = struct.unpack("<4sI4s4sIHHIIHH4sI", data[:44])
            if header[5:8] != (3, 1, sample_rate) or header[10] != 32:
                raise AssertionError(f"Unexpected Bass Attack Softener WAV format: {header}")
            if len(data[44:]) != frames * 4:
                raise AssertionError(f"Bass Attack Softener changed frame count: {path.name}")
            return struct.unpack("<" + "f" * frames, data[44:])

        dry_values = read_float_samples(dry_output)
        default_values = read_float_samples(default_output)
        endpoint_values = read_float_samples(endpoint_output)
        zero_mix_values = read_float_samples(zero_mix_output)
        if not all(math.isfinite(value) for value in (*default_values, *endpoint_values)):
            raise AssertionError("Bass Attack Softener produced non-finite CLI output")
        if max(abs(a - b) for a, b in zip(dry_values, default_values, strict=True)) < 1.0e-5:
            raise AssertionError("Bass Attack Softener default settings did not process the input")
        if max(abs(a - b) for a, b in zip(dry_values, endpoint_values, strict=True)) < 1.0e-5:
            raise AssertionError("Bass Attack Softener endpoint controls did not process the input")
        if max(abs(a - b) for a, b in zip(dry_values, zero_mix_values, strict=True)) > 1.0e-7:
            raise AssertionError("Bass Attack Softener zero Mix did not preserve the dry signal")

        for option, invalid in (
            ("--bass-attack-softener-sensitivity", "4.01"),
            ("--bass-attack-softener-softening", "-0.01"),
            ("--bass-attack-softener-tone-hz", "799"),
            ("--bass-attack-softener-mix", "1.01"),
            ("--bass-attack-softener-level-db", "12.1"),
            ("--bass-attack-softener-smoothing-ms", "100.1"),
        ):
            rejected = subprocess.run(
                [str(executable), "render", str(source), str(root / "rejected.wav"),
                 option, invalid],
                capture_output=True, text=True, check=False,
            )
            if rejected.returncode == 0 or "within" not in rejected.stderr:
                raise AssertionError(
                    f"Bass Attack Softener CLI did not reject {option}={invalid}: "
                    f"status={rejected.returncode}, stderr={rejected.stderr}"
                )
        print("Bass Attack Softener offline CLI passed: default bypass, enabled settings, all six endpoint pairs, zero-Mix dry identity, and out-of-range rejection")


def check_pick_burst(executable: Path) -> None:
    sample_rate = 48000
    frames = 9600
    samples = [0] * frames
    samples[240] = 22000
    samples[4800] = -20000

    with tempfile.TemporaryDirectory(prefix="tabletfx-pick-burst-cli-test-") as directory:
        root = Path(directory)
        source = root / "pick-input.wav"
        dry_output = root / "dry-output.wav"
        enabled_output = root / "enabled-output.wav"
        endpoint_output = root / "endpoint-output.wav"
        zero_mix_output = root / "zero-mix-output.wav"
        write_pcm16(source, sample_rate, samples)

        dry_result = subprocess.run(
            [str(executable), "render", str(source), str(dry_output)],
            capture_output=True, text=True, check=True,
        )
        if "processors=0" not in dry_result.stdout:
            raise AssertionError(f"Pick Burst must default to bypass: {dry_result.stdout}")

        enabled_result = subprocess.run(
            [str(executable), "render", str(source), str(enabled_output), "--pick-burst"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in enabled_result.stdout:
            raise AssertionError(f"Pick Burst CLI did not enable one processor: {enabled_result.stdout}")

        endpoint_result = subprocess.run(
            [
                str(executable), "render", str(source), str(endpoint_output),
                "--pick-burst-threshold-db", "-48",
                "--pick-burst-decay-ms", "1200",
                "--pick-burst-power", "1",
                "--pick-burst-tone-hz", "12000",
                "--pick-burst-mix", "1",
                "--pick-burst-level-db", "12",
            ],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in endpoint_result.stdout:
            raise AssertionError(f"Pick Burst controls did not enable one processor: {endpoint_result.stdout}")

        zero_mix_result = subprocess.run(
            [
                str(executable), "render", str(source), str(zero_mix_output),
                "--pick-burst-threshold-db", "-6",
                "--pick-burst-decay-ms", "80",
                "--pick-burst-power", "0",
                "--pick-burst-tone-hz", "300",
                "--pick-burst-mix", "0",
                "--pick-burst-level-db", "-24",
            ],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in zero_mix_result.stdout:
            raise AssertionError(f"Pick Burst lower endpoints did not enable one processor: {zero_mix_result.stdout}")

        def read_float_samples(path: Path) -> tuple[float, ...]:
            data = path.read_bytes()
            if len(data) < 44:
                raise AssertionError(f"Pick Burst output is truncated: {path.name}")
            header = struct.unpack("<4sI4s4sIHHIIHH4sI", data[:44])
            if header[5:8] != (3, 1, sample_rate) or header[10] != 32:
                raise AssertionError(f"Unexpected Pick Burst WAV format: {header}")
            if len(data[44:]) != frames * 4:
                raise AssertionError(f"Pick Burst changed frame count: {path.name}")
            return struct.unpack("<" + "f" * frames, data[44:])

        dry_values = read_float_samples(dry_output)
        enabled_values = read_float_samples(enabled_output)
        endpoint_values = read_float_samples(endpoint_output)
        zero_mix_values = read_float_samples(zero_mix_output)
        if not all(math.isfinite(value) for value in (*enabled_values, *endpoint_values)):
            raise AssertionError("Pick Burst produced non-finite CLI output")
        if max(abs(a - b) for a, b in zip(dry_values, enabled_values, strict=True)) < 1.0e-5:
            raise AssertionError("Pick Burst did not generate output for the pick transients")
        if max(abs(a - b) for a, b in zip(dry_values, endpoint_values, strict=True)) < 1.0e-5:
            raise AssertionError("Pick Burst endpoint controls did not generate output")
        if max(abs(a - b) for a, b in zip(dry_values, zero_mix_values, strict=True)) > 1.0e-7:
            raise AssertionError("Pick Burst zero Mix did not preserve the dry signal")

        for option, invalid in (
            ("--pick-burst-threshold-db", "-48.1"),
            ("--pick-burst-decay-ms", "79.9"),
            ("--pick-burst-power", "1.01"),
            ("--pick-burst-tone-hz", "299"),
            ("--pick-burst-mix", "1.01"),
            ("--pick-burst-level-db", "12.1"),
        ):
            rejected = subprocess.run(
                [str(executable), "render", str(source), str(root / "rejected.wav"),
                 option, invalid],
                capture_output=True, text=True, check=False,
            )
            if rejected.returncode == 0 or "within" not in rejected.stderr:
                raise AssertionError(
                    f"Pick Burst CLI did not reject {option}={invalid}: "
                    f"status={rejected.returncode}, stderr={rejected.stderr}"
                )
        print("Pick Burst offline CLI passed: default bypass, triggered burst, all six endpoint pairs, zero-Mix dry identity, and out-of-range rejection")


def write_pcm24(path: Path, sample_rate: int, payload: bytes) -> None:
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF", 36 + len(payload), b"WAVE", b"fmt ", 16,
        1, 1, sample_rate, sample_rate * 3, 3, 24, b"data", len(payload),
    )
    path.write_bytes(header + payload)


def check_render(executable: Path) -> None:
    sample_rate = 48000
    input_samples = [-32768, -16384, 0, 16384, 32767]
    gain = 10.0 ** (-6.0 / 20.0)
    with tempfile.TemporaryDirectory(prefix="tabletfx-cli-test-") as directory:
        root = Path(directory)
        source = root / "input.wav"
        output = root / "output.wav"
        write_pcm16(source, sample_rate, input_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output), "--gain-db", "-6"],
            capture_output=True,
            text=True,
            check=True,
        )
        if "frames=5" not in result.stdout or "processors=1" not in result.stdout:
            raise AssertionError(f"Unexpected render summary: {result.stdout}")
        shimmer_output = root / "shimmer-output.wav"
        shimmer_result = subprocess.run(
            [
                str(executable), "render", str(source), str(shimmer_output),
                "--shimmer-reverb", "--shimmer-reverb-decay-seconds", "3.4",
                "--shimmer-reverb-damping-hz", "7200",
                "--shimmer-reverb-diffusion", "0.72",
                "--shimmer-reverb-feedback", "0.35",
                "--shimmer-reverb-high-pass-hz", "120",
                "--shimmer-reverb-pitch-semitones", "7",
                "--shimmer-reverb-intensity", "0.65",
                "--shimmer-reverb-mix", "0.3",
                "--shimmer-reverb-level-db", "-3",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        if "frames=5" not in shimmer_result.stdout or "processors=1" not in shimmer_result.stdout:
            raise AssertionError(f"Shimmer Reverb CLI was not enabled: {shimmer_result.stdout}")
        shimmer_data = shimmer_output.read_bytes()
        if len(shimmer_data) != 44 + len(input_samples) * 4:
            raise AssertionError(f"Unexpected Shimmer Reverb WAV size: {len(shimmer_data)}")
        data = output.read_bytes()
        if len(data) != 44 + len(input_samples) * 4:
            raise AssertionError(f"Unexpected output WAV size: {len(data)}")
        header = struct.unpack("<4sI4s4sIHHIIHH4sI", data[:44])
        if header[5:8] != (3, 1, sample_rate) or header[10] != 32:
            raise AssertionError(f"Unexpected output WAV format: {header}")
        values = struct.unpack("<" + "f" * len(input_samples), data[44:])
        for index, (actual, source_sample) in enumerate(zip(values, input_samples, strict=True)):
            expected = source_sample / 32768.0 * gain
            if not math.isfinite(actual) or abs(actual - expected) > 1.0e-5:
                raise AssertionError(f"Sample {index}: expected {expected}, got {actual}")


def check_convolution_reverb(executable: Path) -> None:
    sample_rate = 48000
    partition_frames = 1024
    input_samples = [32767] + [0] * partition_frames
    ir_samples = [16384, 8192, 0, 0]
    with tempfile.TemporaryDirectory(prefix="tabletfx-convolution-reverb-cli-test-") as directory:
        root = Path(directory)
        source = root / "input.wav"
        impulse = root / "user-ir.wav"
        output = root / "convolution.wav"
        write_pcm16(source, sample_rate, input_samples)
        write_pcm16(impulse, sample_rate, ir_samples)
        result = subprocess.run(
            [
                str(executable), "render", str(source), str(output),
                "--convolution-ir", str(impulse),
                "--convolution-reverb-mix", "1",
                "--convolution-reverb-high-pass-hz", "0",
                "--convolution-reverb-low-pass-hz", "0",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Convolution Reverb CLI did not load one processor: {result.stdout}")
        values = struct.unpack("<" + "f" * len(input_samples), output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in values):
            raise AssertionError("Convolution Reverb produced non-finite output")
        expected = (32767 / 32768.0) * (16384 / 32768.0)
        if abs(values[0] - expected) > 1.0e-4:
            raise AssertionError(
                f"Unexpected zero-latency convolution impulse output: {values[0]} vs {expected}"
            )
        expected_second = (32767 / 32768.0) * (8192 / 32768.0)
        if abs(values[1] - expected_second) > 1.0e-4:
            raise AssertionError(
                f"Unexpected convolution response tail: {values[1]} vs {expected_second}"
            )
        if max(abs(value) for value in values[2:]) > 2.0e-5:
            raise AssertionError("Convolution Reverb produced samples beyond the supplied IR")

        stereo_source = root / "stereo-input.wav"
        multichannel_impulse = root / "multichannel-user-ir.wav"
        multichannel_output = root / "multichannel-convolution.wav"
        write_pcm16_channels(stereo_source, sample_rate, 2,
                             [32767, 16384] + [0, 0] * partition_frames)
        write_pcm16_channels(multichannel_impulse, sample_rate, 3,
                             [16384, 8192, 32767, 8192, 4096, -32768, 0, 0, 32767])
        multichannel_result = subprocess.run(
            [
                str(executable), "render", str(stereo_source), str(multichannel_output),
                "--convolution-ir", str(multichannel_impulse),
                "--convolution-reverb-mix", "1",
                "--convolution-reverb-high-pass-hz", "0",
                "--convolution-reverb-low-pass-hz", "0",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        if "processors=1" not in multichannel_result.stdout:
            raise AssertionError(
                f"Convolution Reverb CLI did not load the multichannel IR: {multichannel_result.stdout}"
            )
        multichannel_bytes = multichannel_output.read_bytes()[44:]
        multichannel_values = struct.unpack(
            "<" + "f" * (len(multichannel_bytes) // 4), multichannel_bytes,
        )
        expected_first_frame = (
            32767 / 32768 * 16384 / 32768,
            16384 / 32768 * 8192 / 32768,
        )
        if (abs(multichannel_values[0] - expected_first_frame[0]) > 1.0e-4 or
                abs(multichannel_values[1] - expected_first_frame[1]) > 1.0e-4):
            raise AssertionError(
                "Offline Convolution Reverb must use only the first two of three IR channels; "
                f"expected {expected_first_frame}, got {multichannel_values[:2]}"
            )

        aiff_impulse = root / "multichannel-user-ir.aif"
        aiff_output = root / "aiff-convolution.wav"
        write_aiff_pcm16_channels(
            aiff_impulse, 8,
            [16384, 8192, 32767, -32768, 12000, -12000, 8000, -8000,
             8192, 4096, -32768, 32767, -10000, 10000, -6000, 6000],
        )
        aiff_result = subprocess.run(
            [
                str(executable), "render", str(stereo_source), str(aiff_output),
                "--convolution-ir", str(aiff_impulse),
                "--convolution-reverb-mix", "1",
                "--convolution-reverb-high-pass-hz", "0",
                "--convolution-reverb-low-pass-hz", "0",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        if "processors=1" not in aiff_result.stdout:
            raise AssertionError(f"Convolution Reverb CLI did not load AIFF: {aiff_result.stdout}")
        aiff_bytes = aiff_output.read_bytes()[44:]
        aiff_values = struct.unpack("<" + "f" * (len(aiff_bytes) // 4), aiff_bytes)
        if (abs(aiff_values[0] - expected_first_frame[0]) > 1.0e-4 or
                abs(aiff_values[1] - expected_first_frame[1]) > 1.0e-4):
            raise AssertionError(
                "Offline Convolution Reverb must read uncompressed AIFF and use its first two channels; "
                f"expected {expected_first_frame}, got {aiff_values[:2]}"
            )

        compressed_aiff = root / "compressed-user-ir.aifc"
        write_aiff_pcm16_channels(
            compressed_aiff, 1, [16384], form_type=b"AIFC",
        )
        compressed_result = subprocess.run(
            [
                str(executable), "render", str(stereo_source), str(root / "aifc-output.wav"),
                "--convolution-ir", str(compressed_aiff),
            ],
            capture_output=True,
            text=True,
        )
        if compressed_result.returncode == 0:
            raise AssertionError("Compressed AIFF-C must not be accepted as supported AIFF")
        if "Compressed AIFF-C" not in compressed_result.stderr:
            raise AssertionError(f"Unexpected compressed AIFF-C rejection: {compressed_result.stderr}")

        oversized_aiff = root / "oversized-user-ir.aif"
        write_aiff_pcm16_channels(
            oversized_aiff, 1, [16384], frame_count=480001,
        )
        oversized_result = subprocess.run(
            [
                str(executable), "render", str(stereo_source), str(root / "oversized-output.wav"),
                "--convolution-ir", str(oversized_aiff),
            ],
            capture_output=True,
            text=True,
        )
        if oversized_result.returncode == 0:
            raise AssertionError("AIFF IRs above the explicit 10-second bound must be rejected")
        if "10-second import limit" not in oversized_result.stderr:
            raise AssertionError(f"Unexpected oversized AIFF rejection: {oversized_result.stderr}")
        opus_ir = (Path(__file__).resolve().parents[1] / "testdata" /
                   "convolution_ir_opus" / "mono-pulse.opus")
        if not opus_ir.is_file():
            raise AssertionError(f"Missing committed Ogg Opus regression fixture: {opus_ir}")
        opus_result = subprocess.run(
            [
                str(executable), "render", str(stereo_source), str(root / "opus-output.wav"),
                "--convolution-ir", str(opus_ir),
            ],
            capture_output=True,
            text=True,
        )
        if opus_result.returncode == 0:
            raise AssertionError("Native/offline Convolution Reverb must not claim Ogg Opus support.")
        if "currently browser-only" not in opus_result.stderr:
            raise AssertionError(f"Unexpected native Ogg Opus rejection: {opus_result.stderr}")
    print("Convolution Reverb CLI passed: 3-channel WAV and 8-channel uncompressed AIFF select the first two stereo channels; AIFF-C, over-10-second AIFF, and native Ogg Opus are rejected explicitly")


def check_room_reverb(executable: Path) -> None:
    sample_rate = 8000
    frame_count = 4096
    impulse = [26214] + [0] * (frame_count - 1)
    guitar_like = [
        round(11000 * math.exp(-frame / 1400.0) * (
            math.sin(2.0 * math.pi * 110.0 * frame / sample_rate)
            + 0.32 * math.sin(2.0 * math.pi * 220.0 * frame / sample_rate)
            + 0.16 * math.sin(2.0 * math.pi * 330.0 * frame / sample_rate)
        ))
        for frame in range(frame_count)
    ]
    parameters = [
        "--room-size", "large",
        "--room-size-percent", "75",
        "--room-decay-s", "1.6",
        "--room-pre-delay-ms", "3",
        "--room-damping-hz", "1200",
        "--room-mix", "1",
        "--room-level-db", "-3",
    ]

    with tempfile.TemporaryDirectory(prefix="tabletfx-room-reverb-cli-test-") as directory:
        root = Path(directory)
        for label, source_samples in (("impulse", impulse), ("guitar", guitar_like)):
            source = root / f"{label}.wav"
            dry_output = root / f"{label}-dry.wav"
            wet_output = root / f"{label}-room.wav"
            write_pcm16(source, sample_rate, source_samples)

            subprocess.run(
                [str(executable), "render", str(source), str(dry_output)],
                capture_output=True, text=True, check=True,
            )
            result = subprocess.run(
                [str(executable), "render", str(source), str(wet_output), *parameters],
                capture_output=True, text=True, check=True,
            )
            if "processors=1" not in result.stdout:
                raise AssertionError(f"Room reverb parameters did not enable one processor: {result.stdout}")

            dry_data = dry_output.read_bytes()
            wet_data = wet_output.read_bytes()
            dry = struct.unpack("<" + "f" * frame_count, dry_data[44:])
            wet = struct.unpack("<" + "f" * frame_count, wet_data[44:])
            if not all(math.isfinite(value) for value in wet):
                raise AssertionError(f"Room reverb produced non-finite {label} audio")
            difference = max(abs(a - b) for a, b in zip(dry, wet, strict=True))
            if difference < 1.0e-3:
                raise AssertionError(f"Room reverb did not change {label} audio")
            if label == "impulse" and not any(abs(value) > 1.0e-5 for value in wet[100:]):
                raise AssertionError("Room reverb impulse response did not produce an audible tail")

        switch_output = root / "room-switch.wav"
        switch_result = subprocess.run(
            [str(executable), "render", str(root / "impulse.wav"), str(switch_output),
             "--room-reverb"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in switch_result.stdout:
            raise AssertionError(f"--room-reverb did not enable one processor: {switch_result.stdout}")
        switch_values = struct.unpack("<" + "f" * frame_count, switch_output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in switch_values):
            raise AssertionError("Room reverb enable switch produced non-finite audio")
        dry_values = struct.unpack("<" + "f" * frame_count, (root / "impulse-dry.wav").read_bytes()[44:])
        if max(abs(a - b) for a, b in zip(dry_values, switch_values, strict=True)) < 1.0e-3:
            raise AssertionError("--room-reverb did not change rendered impulse audio")

        scaled_outputs = []
        for scale in ("50", "75", "100"):
            output = root / f"room-size-{scale}.wav"
            result = subprocess.run(
                [str(executable), "render", str(root / "impulse.wav"), str(output),
                 "--room-reverb", "--room-size-percent", scale],
                capture_output=True, text=True, check=True,
            )
            if "processors=1" not in result.stdout:
                raise AssertionError(f"Room Size scale {scale}% did not enable one processor: {result.stdout}")
            samples = struct.unpack("<" + "f" * frame_count, output.read_bytes()[44:])
            if not all(math.isfinite(value) for value in samples):
                raise AssertionError(f"Room Size scale {scale}% produced non-finite output")
            scaled_outputs.append(samples)
        for left_index, right_index, label in ((0, 1, "50/75"), (1, 2, "75/100")):
            difference = max(abs(a - b) for a, b in zip(
                scaled_outputs[left_index], scaled_outputs[right_index], strict=True))
            if difference < 1.0e-5:
                raise AssertionError(f"Room Size scales {label}% did not produce distinct output")


def check_hall_reverb(executable: Path) -> None:
    sample_rate = 8000
    frame_count = 4096
    impulse = [26214] + [0] * (frame_count - 1)
    with tempfile.TemporaryDirectory(prefix="tabletfx-hall-reverb-cli-test-") as directory:
        root = Path(directory)
        source = root / "impulse.wav"
        dry_output = root / "impulse-dry.wav"
        wet_output = root / "impulse-hall.wav"
        write_pcm16(source, sample_rate, impulse)
        subprocess.run(
            [str(executable), "render", str(source), str(dry_output)],
            capture_output=True, text=True, check=True,
        )
        result = subprocess.run(
            [str(executable), "render", str(source), str(wet_output), "--hall-reverb",
             "--hall-decay-s", "4", "--hall-pre-delay-ms", "2",
             "--hall-damping-hz", "2200", "--hall-low-cut-hz", "80",
             "--hall-mix", "1", "--hall-level-db", "-3"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Hall reverb controls did not enable one processor: {result.stdout}")
        dry = struct.unpack("<" + "f" * frame_count, dry_output.read_bytes()[44:])
        wet = struct.unpack("<" + "f" * frame_count, wet_output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in wet):
            raise AssertionError("Hall reverb produced non-finite output")
        if max(abs(a - b) for a, b in zip(dry, wet, strict=True)) < 1.0e-3:
            raise AssertionError("Hall reverb parameters did not change the rendered impulse")
        if not any(abs(value) > 1.0e-5 for value in wet[100:]):
            raise AssertionError("Hall reverb impulse response did not produce an audible tail")


def check_plate_reverb(executable: Path) -> None:
    sample_rate = 8000
    frame_count = 4096
    impulse = [26214] + [0] * (frame_count - 1)
    with tempfile.TemporaryDirectory(prefix="tabletfx-plate-reverb-cli-test-") as directory:
        root = Path(directory)
        source = root / "impulse.wav"
        dry_output = root / "impulse-dry.wav"
        wet_output = root / "impulse-plate.wav"
        write_pcm16(source, sample_rate, impulse)
        subprocess.run(
            [str(executable), "render", str(source), str(dry_output)],
            capture_output=True, text=True, check=True,
        )
        result = subprocess.run(
            [str(executable), "render", str(source), str(wet_output), "--plate-reverb",
             "--plate-decay-s", "4", "--plate-pre-delay-ms", "2",
             "--plate-damping-hz", "2200", "--plate-diffusion", "0.7",
             "--plate-balance", "0.8", "--plate-mix", "1", "--plate-level-db", "-3",
             "--plate-low-tone-db", "-6", "--plate-high-tone-db", "4",
             "--plate-low-damp-db", "-6"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Plate reverb controls did not enable one processor: {result.stdout}")
        dry = struct.unpack("<" + "f" * frame_count, dry_output.read_bytes()[44:])
        wet = struct.unpack("<" + "f" * frame_count, wet_output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in wet):
            raise AssertionError("Plate reverb produced non-finite output")
        if max(abs(a - b) for a, b in zip(dry, wet, strict=True)) < 1.0e-3:
            raise AssertionError("Plate reverb parameters did not change the rendered impulse")
        if not any(abs(value) > 1.0e-5 for value in wet[100:]):
            raise AssertionError("Plate reverb impulse response did not produce an audible tail")


def check_spring_reverb(executable: Path) -> None:
    sample_rate = 8000
    frame_count = 4096
    impulse = [26214] + [0] * (frame_count - 1)
    with tempfile.TemporaryDirectory(prefix="tabletfx-spring-reverb-cli-test-") as directory:
        root = Path(directory)
        source = root / "impulse.wav"
        dry_output = root / "impulse-dry.wav"
        wet_output = root / "impulse-spring.wav"
        write_pcm16(source, sample_rate, impulse)
        subprocess.run(
            [str(executable), "render", str(source), str(dry_output)],
            capture_output=True, text=True, check=True,
        )
        result = subprocess.run(
            [str(executable), "render", str(source), str(wet_output), "--spring-reverb",
             "--spring-decay-s", "4", "--spring-pre-delay-ms", "2",
             "--spring-damping-hz", "2200", "--spring-dwell", "0.7",
             "--spring-mix", "1", "--spring-level-db", "-3",
             "--spring-count", "2", "--spring-topology", "series-parallel",
             "--spring-scattering", "0.9"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Spring reverb controls did not enable one processor: {result.stdout}")
        dry = struct.unpack("<" + "f" * frame_count, dry_output.read_bytes()[44:])
        wet = struct.unpack("<" + "f" * frame_count, wet_output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in wet):
            raise AssertionError("Spring reverb produced non-finite output")
        if max(abs(a - b) for a, b in zip(dry, wet, strict=True)) < 1.0e-3:
            raise AssertionError("Spring reverb parameters did not change the rendered impulse")
        if not any(abs(value) > 1.0e-5 for value in wet[100:]):
            raise AssertionError("Spring reverb impulse response did not produce an audible tail")


def check_auto_swell(executable: Path) -> None:
    sample_rate = 8000
    frames_below_threshold = 128
    frames_above_threshold = 4096
    frames_release = 4096
    source_samples = (
        [655] * frames_below_threshold
        + [16384] * frames_above_threshold
        + [0] * frames_release
    )
    with tempfile.TemporaryDirectory(prefix="tabletfx-auto-swell-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar-onset.wav"
        output = root / "guitar-swell.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output), "--auto-swell",
             "--auto-swell-threshold-db", "-30", "--auto-swell-attack-ms", "100",
             "--auto-swell-release-ms", "100", "--auto-swell-hysteresis-db", "6",
             "--auto-swell-taper", "linear", "--auto-swell-volume", "0.8"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Auto Swell controls did not enable one processor: {result.stdout}")
        values = struct.unpack("<" + "f" * len(source_samples), output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in values):
            raise AssertionError("Auto Swell produced non-finite output")
        onset = values[frames_below_threshold]
        peak = max(abs(value) for value in values[
            frames_below_threshold:frames_below_threshold + frames_above_threshold])
        tail = values[-1]
        if abs(values[0]) > 1.0e-8 or not 0.0 < abs(onset) < 0.05:
            raise AssertionError("Auto Swell did not suppress sub-threshold input and the note onset")
        if not 0.38 <= peak <= 0.41:
            raise AssertionError(f"Auto Swell attack/volume controls produced unexpected peak {peak}")
        if abs(tail) > 1.0e-6:
            raise AssertionError(f"Auto Swell did not return to silence after release: {tail}")


def check_rotary_speaker(executable: Path) -> None:
    sample_rate = 8000
    source_samples = [
        round(10000 * math.sin(2.0 * math.pi * 440.0 * frame / sample_rate) +
              5000 * math.sin(2.0 * math.pi * 3100.0 * frame / sample_rate))
        for frame in range(2400)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-rotary-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar.wav"
        output = root / "rotary.wav"
        neutral_output = root / "rotary-neutral.wav"
        write_pcm16(source, sample_rate, source_samples)
        render_options = [
            "--rotary-speaker", "--rotary-rate-hz", "2.5",
            "--rotary-tempo-sync", "on", "--rotary-tempo-bpm", "90",
            "--rotary-beats-per-rotation", "0.5", "--rotary-speed", "fast",
            "--rotary-slow-speed-multiplier", "0.2", "--rotary-drive", "0.15",
            "--rotary-tone-db", "7.5",
            "--rotary-hi-depth", "0.8", "--rotary-high-level", "0.9",
            "--rotary-low-depth", "0.6", "--rotary-rotor-length", "0.6",
            "--rotary-low-rate-multi", "0.7", "--rotary-low-time-constant-ms", "700",
            "--rotary-hi-time-constant-ms", "400",
            "--rotary-low-mic-spacing", "0.65",
            "--rotary-high-mic-spacing", "0.8",
            "--rotary-mic-distance", "0.3", "--rotary-stereo-spread", "1.2",
            "--rotary-mix", "0.85", "--rotary-level", "0.95",
            "--rotary-balance", "0.1", "--rotary-input-select", "stereo",
        ]
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             *render_options],
            capture_output=True, text=True, check=True,
        )
        neutral_options = list(render_options)
        neutral_options[neutral_options.index("--rotary-tone-db") + 1] = "0"
        subprocess.run(
            [str(executable), "render", str(source), str(neutral_output),
             *neutral_options],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Rotary controls did not enable one processor: {result.stdout}")
        values = struct.unpack("<" + "f" * len(source_samples), output.read_bytes()[44:])
        neutral_values = struct.unpack(
            "<" + "f" * len(source_samples), neutral_output.read_bytes()[44:]
        )
        if not all(math.isfinite(value) for value in values):
            raise AssertionError("Rotary Speaker produced non-finite output")
        source_float = [value / 32768.0 for value in source_samples]
        if max(abs(value) for value in values) < 0.05:
            raise AssertionError("Rotary Speaker unexpectedly silenced the test tone")
        if max(abs(actual - expected) for actual, expected in zip(values, source_float, strict=True)) < 0.02:
            raise AssertionError("Rotary controls did not change the test tone")
        tone_difference = math.sqrt(sum(
            (actual - neutral) ** 2
            for actual, neutral in zip(values, neutral_values, strict=True)
        ) / len(values))
        if tone_difference < 0.01:
            raise AssertionError(
                f"Rotary Tone CLI option did not change high-frequency guitar audio: {tone_difference}"
            )


def check_ring_modulator(executable: Path) -> None:
    sample_rate = 8000
    source_samples = [
        round(12000 * math.sin(2.0 * math.pi * 440.0 * frame / sample_rate))
        for frame in range(2400)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-ring-mod-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar.wav"
        output = root / "ring-mod.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output), "--ring-mod",
             "--ring-mod-frequency-hz", "700", "--ring-mod-multiplier", "1.5",
             "--ring-mod-high-cut-hz", "3000", "--ring-mod-mix", "0.75"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Ring Mod controls did not enable one processor: {result.stdout}")
        values = struct.unpack("<" + "f" * len(source_samples), output.read_bytes()[44:])
        source_float = [value / 32768.0 for value in source_samples]
        if not all(math.isfinite(value) for value in values):
            raise AssertionError("Ring Mod produced non-finite output")
        if max(abs(actual - original) for actual, original in
               zip(values, source_float, strict=True)) < 0.05:
            raise AssertionError("Ring Mod controls did not modulate the test tone")

        ssb_outputs = {}
        for mode in ("ssb-upper", "ssb-lower"):
            ssb_output = root / f"ring-mod-{mode}.wav"
            ssb_result = subprocess.run(
                [str(executable), "render", str(source), str(ssb_output),
                 "--ring-mod-type", mode, "--ring-mod-frequency-hz", "700",
                 "--ring-mod-multiplier", "1.5", "--ring-mod-high-cut-hz", "3000",
                 "--ring-mod-mix", "0.75"],
                capture_output=True, text=True, check=True,
            )
            if "processors=1" not in ssb_result.stdout:
                raise AssertionError(
                    f"Ring Mod {mode} did not enable one processor: {ssb_result.stdout}")
            rendered = struct.unpack(
                "<" + "f" * len(source_samples), ssb_output.read_bytes()[44:])
            if not all(math.isfinite(value) for value in rendered):
                raise AssertionError(f"Ring Mod {mode} produced non-finite output")
            if max(abs(actual - original) for actual, original in
                   zip(rendered, source_float, strict=True)) < 0.05:
                raise AssertionError(f"Ring Mod {mode} did not modulate the test tone")
            ssb_outputs[mode] = rendered

        if max(abs(upper - lower) for upper, lower in
               zip(ssb_outputs["ssb-upper"], ssb_outputs["ssb-lower"], strict=True)) < 0.05:
            raise AssertionError("Ring Mod SSB Upper and SSB Lower produced the same output")

        invalid_type = subprocess.run(
            [str(executable), "render", str(source), str(root / "ring-mod-invalid.wav"),
             "--ring-mod-type", "tracking"],
            capture_output=True, text=True, check=False,
        )
        if invalid_type.returncode == 0 or "Ring Modulator type must be" not in invalid_type.stderr:
            raise AssertionError("Ring Mod accepted an unknown type")


def check_tape_echo(executable: Path) -> None:
    sample_rate = 8000
    source_samples = [
        round(9000 * math.sin(2.0 * math.pi * 330.0 * frame / sample_rate))
        for frame in range(sample_rate * 2)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-tape-echo-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar.wav"
        output = root / "tape-echo.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--tape-echo", "--tape-echo-time-mode", "tempo-sync",
             "--tape-echo-tap-division", "eighth",
             "--tape-echo-tempo-bpm", "120", "--tape-echo-feedback", "0.55",
             "--tape-echo-mix", "0.65", "--tape-echo-record-level", "0.45",
             "--tape-echo-bias", "0.55", "--tape-echo-noise", "0.1",
             "--tape-echo-wow-flutter", "0.6", "--tape-echo-spillover", "on"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Tape Echo controls did not enable one processor: {result.stdout}")
        values = struct.unpack("<" + "f" * len(source_samples), output.read_bytes()[44:])
        source_float = [value / 32768.0 for value in source_samples]
        if not all(math.isfinite(value) for value in values):
            raise AssertionError("Tape Echo produced non-finite output")
        if max(abs(actual - original) for actual, original in
               zip(values, source_float, strict=True)) < 0.02:
            raise AssertionError("Tape Echo controls did not change the test signal")

        invalid_spillover = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid.wav"),
             "--tape-echo-spillover", "sometimes"],
            capture_output=True, text=True, check=False,
        )
        if (invalid_spillover.returncode == 0 or
                "Tape Echo spillover must be on or off" not in invalid_spillover.stderr):
            raise AssertionError("Tape Echo accepted an unknown spillover state")

        stereo_frames = 4004
        stereo_source = root / "stereo-impulse.wav"
        stereo_samples = [16384, 8192] + [0] * (stereo_frames * 2 - 2)
        write_pcm16_channels(stereo_source, sample_rate, 2, stereo_samples)

        def render_stereo(label: str, *parameters: str) -> tuple[float, ...]:
            stereo_output = root / f"stereo-{label}.wav"
            stereo_result = subprocess.run(
                [str(executable), "render", str(stereo_source), str(stereo_output),
                 "--tape-echo", *parameters,
                 "--tape-echo-feedback", "0", "--tape-echo-mix", "1",
                 "--tape-echo-record-level", "0", "--tape-echo-bias", "0",
                 "--tape-echo-noise", "0", "--tape-echo-wow-flutter", "0"],
                capture_output=True, text=True, check=True,
            )
            if "processors=1" not in stereo_result.stdout:
                raise AssertionError(
                    f"Stereo Tape Echo controls did not enable one processor: {stereo_result.stdout}")
            data = stereo_output.read_bytes()
            header = struct.unpack("<4sI4s4sIHHIIHH4sI", data[:44])
            if header[6] != 2 or header[10] != 32:
                raise AssertionError(f"Stereo Tape Echo output is not stereo float WAV: {header}")
            values = struct.unpack("<" + "f" * ((len(data) - 44) // 4), data[44:])
            if len(values) != stereo_frames * 2 or not all(math.isfinite(value) for value in values):
                raise AssertionError("Stereo Tape Echo produced invalid output samples")
            return values

        free_values = render_stereo(
            "free-times", "--tape-echo-time-mode", "milliseconds",
            "--tape-echo-time-left-ms", "10", "--tape-echo-time-right-ms", "20")
        if not free_values[80 * 2] > 0.35 or abs(free_values[80 * 2 + 1]) > 1.0e-6:
            raise AssertionError("Tape Echo did not render the independent 10 ms left delay")
        if abs(free_values[160 * 2]) > 1.0e-6 or not free_values[160 * 2 + 1] > 0.17:
            raise AssertionError("Tape Echo did not render the independent 20 ms right delay")

        division_values = render_stereo(
            "tempo-divisions", "--tape-echo-time-mode", "tempo-sync",
            "--tape-echo-tempo-bpm", "120",
            "--tape-echo-tap-division-left", "eighth",
            "--tape-echo-tap-division-right", "quarter")
        if not division_values[2000 * 2] > 0.35 or abs(division_values[2000 * 2 + 1]) > 1.0e-6:
            raise AssertionError("Tape Echo did not render the left eighth-note division at 120 BPM")
        if abs(division_values[4000 * 2]) > 1.0e-6 or not division_values[4000 * 2 + 1] > 0.17:
            raise AssertionError("Tape Echo did not render the right quarter-note division at 120 BPM")


def check_octave_fuzz(executable: Path) -> None:
    sample_rate = 8000
    source_samples = [
        round(9000 * math.sin(2.0 * math.pi * 220.0 * frame / sample_rate))
        for frame in range(sample_rate)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-octave-fuzz-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar.wav"
        output = root / "octave-fuzz.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--octave-fuzz", "--octave-fuzz-boost", "0.7",
             "--octave-fuzz-volume", "0.8", "--octave-fuzz-octave-switch", "on"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Octave Fuzz controls did not enable one processor: {result.stdout}")
        values = struct.unpack("<" + "f" * len(source_samples), output.read_bytes()[44:])
        source_float = [value / 32768.0 for value in source_samples]
        if not all(math.isfinite(value) for value in values):
            raise AssertionError("Octave Fuzz produced non-finite output")
        if max(abs(actual - original) for actual, original in
               zip(values, source_float, strict=True)) < 0.02:
            raise AssertionError("Octave Fuzz controls did not change the test signal")

        invalid_switch = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid.wav"),
             "--octave-fuzz-octave-switch", "sometimes"],
            capture_output=True, text=True, check=False,
        )
        if (invalid_switch.returncode == 0 or
                "Octave Fuzz switch must be on or off" not in invalid_switch.stderr):
            raise AssertionError("Octave Fuzz accepted an unknown Octave Switch state")


def check_octave_divider(executable: Path) -> None:
    sample_rate = 48000
    frame_count = sample_rate
    source_samples = [
        round(8192 * math.sin(2.0 * math.pi * 220.0 * frame / sample_rate))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-octave-divider-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar.wav"
        output = root / "octave-divider.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--octave-divider", "--octave-divider-input-gain", "1",
             "--octave-divider-voice1-level", "1",
             "--octave-divider-voice1-pan", "-1",
             "--octave-divider-voice2-level", "0",
             "--octave-divider-voice2-pan", "1",
             "--octave-divider-mix", "1",
             "--octave-divider-output-level", "1"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(
                f"Octave Divider controls did not enable one processor: {result.stdout}"
            )
        values = struct.unpack("<" + "f" * frame_count, output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in values):
            raise AssertionError("Octave Divider produced non-finite output")
        # Ignore initial gate acquisition and count the generated voice's
        # positive crossings. A 220 Hz input should divide to about 110 Hz.
        positive_crossings = sum(
            previous <= 0.0 < current
            for previous, current in zip(values[2400:-1], values[2401:], strict=True)
        )
        measured_hz = positive_crossings * sample_rate / (frame_count - 2400)
        if abs(measured_hz - 110.0) > 3.0:
            raise AssertionError(
                f"Octave Divider did not divide the 220 Hz input by two: "
                f"{measured_hz:.2f} Hz from {positive_crossings} crossings"
            )


def check_double_take(executable: Path) -> None:
    sample_rate = 48000
    frame_count = sample_rate // 5
    source_samples = [0] * frame_count
    source_samples[0] = 16384
    with tempfile.TemporaryDirectory(prefix="tabletfx-double-take-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar.wav"
        output = root / "double-take.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--double-take", "--double-take-doubles", "1",
             "--double-take-slop", "0", "--double-take-sensitivity", "0.55",
             "--double-take-dry-level", "0", "--double-take-wet-level", "1",
             "--double-take-source", "mono"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Double Take controls did not enable one processor: {result.stdout}")
        values = struct.unpack("<" + "f" * frame_count, output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in values):
            raise AssertionError("Double Take produced non-finite output")
        first_output = next(
            (index for index, value in enumerate(values) if abs(value) > 1.0e-5),
            None,
        )
        expected_delay = round(0.007 * sample_rate)
        if first_output != expected_delay or abs(values[first_output] - 0.5) > 1.0e-4:
            raise AssertionError(
                f"Double Take wet-only impulse should emerge at {expected_delay} frames; "
                f"first output was {first_output} at {values[first_output] if first_output is not None else 'silence'}"
            )

        invalid_source = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid.wav"),
             "--double-take-source", "center"],
            capture_output=True, text=True, check=False,
        )
        if (invalid_source.returncode == 0 or
                "Double Take source must be mono, true-stereo, left, or right" not in invalid_source.stderr):
            raise AssertionError("Double Take accepted an unknown Source option")


def check_eq5_graphic(executable: Path) -> None:
    sample_rate = 48000
    frame_count = sample_rate
    source_samples = [
        round(4000 * math.sin(2.0 * math.pi * 750.0 * frame / sample_rate))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-eq5-graphic-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar.wav"
        output = root / "eq5-graphic.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--eq5-graphic", "--eq5-band-3-db", "6",
             "--eq5-overall-gain-db", "0"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"EQ5 Graphic options did not enable one processor: {result.stdout}")
        output_samples = struct.unpack("<" + "f" * frame_count, output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in output_samples):
            raise AssertionError("EQ5 Graphic produced non-finite output")
        input_rms = math.sqrt(sum(value * value for value in source_samples[frame_count // 2:]) /
                              (frame_count // 2)) / 32768.0
        output_rms = math.sqrt(sum(value * value for value in output_samples[frame_count // 2:]) /
                               (frame_count // 2))
        if not input_rms * 1.85 < output_rms < input_rms * 2.15:
            raise AssertionError(
                f"EQ5 Graphic did not boost its 750 Hz band center by approximately 6 dB: "
                f"input RMS {input_rms:.6f}, output RMS {output_rms:.6f}"
            )


def check_optical_tremolo(executable: Path) -> None:
    sample_rate = 48000
    frame_count = sample_rate
    source_samples = [
        round(4000 * math.sin(2.0 * math.pi * 440.0 * frame / sample_rate))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(
        prefix="tabletfx-optical-tremolo-cli-test-"
    ) as directory:
        root = Path(directory)
        source = root / "guitar.wav"
        output = root / "optical-tremolo.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--optical-tremolo", "--optical-tremolo-variant", "optical-2",
             "--optical-tremolo-rate-hz", "2", "--optical-tremolo-depth", "0.9",
             "--optical-tremolo-lfo", "triangle", "--optical-tremolo-mix", "1"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(
                f"Optical Tremolo options did not enable one processor: {result.stdout}")
        output_bytes = output.read_bytes()
        output_samples = struct.unpack("<" + "f" * frame_count,
                                       output_bytes[44:44 + frame_count * 4])
        if not all(math.isfinite(value) for value in output_samples):
            raise AssertionError("Optical Tremolo produced non-finite output")
        input_samples = [value / 32768.0 for value in source_samples]
        difference = max(abs(before - after)
                         for before, after in zip(input_samples, output_samples))
        if difference < 0.01:
            raise AssertionError("Optical Tremolo CLI smoke did not change the guitar signal")


def check_fractal_bias_trem(executable: Path) -> None:
    sample_rate = 48000
    frame_count = sample_rate
    source_samples = [
        round(4000 * math.sin(2.0 * math.pi * 440.0 * frame / sample_rate))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(
        prefix="tabletfx-fractal-bias-trem-cli-test-"
    ) as directory:
        root = Path(directory)
        source = root / "guitar.wav"
        output = root / "bias-trem.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--fractal-bias-trem", "--fractal-bias-trem-rate-hz", "2",
             "--fractal-bias-trem-depth", "0.9",
             "--fractal-bias-trem-waveform", "triangle",
             "--fractal-bias-trem-bias-drive", "0.5",
             "--fractal-bias-trem-mix", "1"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(
                f"Bias Trem options did not enable one processor: {result.stdout}")
        output_bytes = output.read_bytes()
        output_samples = struct.unpack("<" + "f" * frame_count,
                                       output_bytes[44:44 + frame_count * 4])
        if not all(math.isfinite(value) for value in output_samples):
            raise AssertionError("Bias Trem produced non-finite output")
        input_samples = [value / 32768.0 for value in source_samples]
        difference = max(abs(before - after)
                         for before, after in zip(input_samples, output_samples))
        if difference < 0.01:
            raise AssertionError("Bias Trem CLI smoke did not change the guitar signal")


def check_vibratone(executable: Path) -> None:
    sample_rate = 48000
    frame_count = sample_rate
    source_samples = [
        round(4000 * math.sin(2.0 * math.pi * 440.0 * frame / sample_rate))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-vibratone-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar.wav"
        output = root / "vibratone.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output), "--vibratone"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(
                f"Vibratone options did not enable one processor: {result.stdout}")
        output_bytes = output.read_bytes()
        output_samples = struct.unpack("<" + "f" * frame_count,
                                       output_bytes[44:44 + frame_count * 4])
        if not all(math.isfinite(value) for value in output_samples):
            raise AssertionError("Vibratone produced non-finite output")
        input_samples = [value / 32768.0 for value in source_samples]
        difference = max(abs(before - after)
                         for before, after in zip(input_samples, output_samples))
        if difference < 0.01:
            raise AssertionError("Vibratone CLI smoke did not change the guitar signal")


def check_stereo_crossover(executable: Path) -> None:
    sample_rate = 48000
    frame_count = 4096
    stereo_samples: list[int] = []
    for frame in range(frame_count):
        phase = 2.0 * math.pi * frame / sample_rate
        left = 0.24 * math.sin(phase * 180.0) + 0.18 * math.sin(phase * 1400.0)
        right = 0.20 * math.sin(phase * 220.0) + 0.15 * math.sin(phase * 1200.0)
        stereo_samples.extend((round(left * 32767), round(right * 32767)))
    with tempfile.TemporaryDirectory(
        prefix="tabletfx-stereo-crossover-cli-test-"
    ) as directory:
        root = Path(directory)
        source = root / "stereo-guitar.wav"
        output = root / "stereo-crossover.wav"
        write_pcm16_channels(source, sample_rate, 2, stereo_samples)
        result = subprocess.run(
            [
                str(executable), "render", str(source), str(output),
                "--stereo-crossover",
                "--stereo-crossover-frequency-hz", "500",
                "--stereo-crossover-frequency-multiplier", "x10",
                "--stereo-crossover-low-level-left-db", "-18",
                "--stereo-crossover-low-level-right-db", "-12",
                "--stereo-crossover-high-level-left-db", "6",
                "--stereo-crossover-high-level-right-db", "3",
                "--stereo-crossover-low-pan-left", "-1",
                "--stereo-crossover-high-pan-left", "-0.5",
                "--stereo-crossover-low-pan-right", "0.5",
                "--stereo-crossover-high-pan-right", "1",
                "--stereo-crossover-level-db", "-1",
                "--stereo-crossover-balance", "0.15",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(
                f"Stereo Crossover CLI did not enable one processor: {result.stdout}")
        rendered_bytes = output.read_bytes()[44:]
        values = struct.unpack("<" + "f" * (frame_count * 2), rendered_bytes)
        source_values = [value / 32768.0 for value in stereo_samples]
        if not all(math.isfinite(value) for value in values):
            raise AssertionError("Stereo Crossover CLI emitted non-finite audio")
        if max(abs(actual - original) for actual, original in
               zip(values, source_values, strict=True)) < 0.02:
            raise AssertionError("Stereo Crossover controls did not change the test signal")

        invalid_multiplier = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid.wav"),
             "--stereo-crossover-frequency-multiplier", "x100"],
            capture_output=True,
            text=True,
            check=False,
        )
        if (invalid_multiplier.returncode == 0 or
                "Stereo Crossover multiplier must be x1 or x10" not in
                invalid_multiplier.stderr):
            raise AssertionError("Stereo Crossover accepted an unsupported frequency multiplier")


def check_rhythmic_slicer(executable: Path) -> None:
    sample_rate = 8000
    source_samples = [
        round(12000 * math.sin(2.0 * math.pi * 440.0 * frame / sample_rate))
        for frame in range(8000)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-rhythmic-slicer-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar.wav"
        output = root / "sliced.wav"
        write_pcm16(source, sample_rate, source_samples)
        pattern = "1,0," + ",".join(["1", "0"] * 7)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--rhythmic-slicer", "--rhythmic-slicer-tempo-sync", "on",
             "--rhythmic-slicer-tempo-bpm", "120",
             "--rhythmic-slicer-division", "sixteenth",
             "--rhythmic-slicer-depth", "1", "--rhythmic-slicer-shape", "0",
             "--rhythmic-slicer-attack-ms", "0", "--rhythmic-slicer-release-ms", "0",
             "--rhythmic-slicer-phase", "0", "--rhythmic-slicer-steps", pattern],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Rhythmic Slicer controls did not enable one processor: {result.stdout}")
        values = struct.unpack("<" + "f" * len(source_samples), output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in values):
            raise AssertionError("Rhythmic Slicer produced non-finite output")
        first_step = values[100:900]
        second_step = values[1100:1900]
        if max(abs(value) for value in first_step) < 0.25:
            raise AssertionError("Rhythmic Slicer did not pass the on-step audio")
        if max(abs(value) for value in second_step) > 1.0e-6:
            raise AssertionError("Rhythmic Slicer did not mute the off-step audio")


def check_step_filter(executable: Path) -> None:
    sample_rate = 8000
    source_samples = [
        round(12000 * math.sin(2.0 * math.pi * 440.0 * frame / sample_rate))
        for frame in range(sample_rate)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-step-filter-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar.wav"
        output = root / "filtered.wav"
        write_pcm16(source, sample_rate, source_samples)
        pattern = "0,1," + ",".join(["0", "1"] * 7)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--step-filter", "--step-filter-mode", "lowpass",
             "--step-filter-tempo-sync", "on", "--step-filter-tempo-bpm", "120",
             "--step-filter-division", "sixteenth", "--step-filter-depth", "1",
             "--step-filter-min-cutoff-hz", "100",
             "--step-filter-max-cutoff-hz", "2000",
             "--step-filter-resonance-q", "0.707", "--step-filter-shape", "0",
             "--step-filter-smoothing-ms", "0", "--step-filter-mix", "1",
             "--step-filter-phase", "0", "--step-filter-steps", pattern],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Step Filter options did not enable one processor: {result.stdout}")
        values = struct.unpack("<" + "f" * len(source_samples), output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in values):
            raise AssertionError("Step Filter produced non-finite output")
        low_step_rms = math.sqrt(sum(value * value for value in values[100:900]) / 800)
        high_step_rms = math.sqrt(sum(value * value for value in values[1100:1900]) / 800)
        if high_step_rms < low_step_rms * 2.0:
            raise AssertionError(
                f"Step Filter did not sweep the cutoff: low={low_step_rms} high={high_step_rms}"
            )


def check_notch_filter(executable: Path) -> None:
    sample_rate = 48000
    source_samples = [
        round(12000 * math.sin(2.0 * math.pi * 1000.0 * frame / sample_rate))
        for frame in range(sample_rate)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-notch-filter-cli-test-") as directory:
        root = Path(directory)
        source = root / "tone.wav"
        wet_output = root / "notched.wav"
        dry_output = root / "dry.wav"
        write_pcm16(source, sample_rate, source_samples)
        common = ["--notch-filter", "--notch-filter-frequency-hz", "1000",
                  "--notch-filter-q", "4"]
        wet_result = subprocess.run(
            [str(executable), "render", str(source), str(wet_output),
             *common, "--notch-filter-mix", "1"],
            capture_output=True, text=True, check=True,
        )
        dry_result = subprocess.run(
            [str(executable), "render", str(source), str(dry_output),
             *common, "--notch-filter-mix", "0"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in wet_result.stdout or "processors=1" not in dry_result.stdout:
            raise AssertionError("Notch Filter CLI controls did not enable one processor")
        wet = struct.unpack("<" + "f" * len(source_samples), wet_output.read_bytes()[44:])
        dry = struct.unpack("<" + "f" * len(source_samples), dry_output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in wet):
            raise AssertionError("Notch Filter produced non-finite output")
        wet_rms = math.sqrt(sum(value * value for value in wet[12000:]) / (len(wet) - 12000))
        dry_rms = math.sqrt(sum(value * value for value in dry[12000:]) / (len(dry) - 12000))
        if wet_rms >= 0.01 or abs(dry_rms - 12000 / 32768 / math.sqrt(2)) > 0.002:
            raise AssertionError(f"Notch Filter response or dry mix is wrong: wet={wet_rms} dry={dry_rms}")


def check_reverse_delay(executable: Path) -> None:
    sample_rate = 48000
    source_samples = [((frame * 713) % 20000) - 10000 for frame in range(96)]
    with tempfile.TemporaryDirectory(prefix="tabletfx-reverse-delay-cli-test-") as directory:
        root = Path(directory)
        source = root / "sequence.wav"
        wet_output = root / "reversed.wav"
        muted_output = root / "muted.wav"
        sync_source = root / "sync-sequence.wav"
        sync_output = root / "sync-reversed.wav"
        write_pcm16(source, sample_rate, source_samples)
        sync_source_samples = [((frame * 997) % 24000) - 12000 for frame in range(4800)]
        write_pcm16(sync_source, sample_rate, sync_source_samples)
        options = ["--reverse-delay", "--reverse-delay-time-ms", "1",
                   "--reverse-delay-feedback", "0", "--reverse-delay-mix", "1",
                   "--reverse-delay-crossfade-ms", "0",
                   "--reverse-delay-time-mode", "milliseconds",
                   "--reverse-delay-tempo-bpm", "120",
                   "--reverse-delay-division", "quarter",
                   "--reverse-delay-low-cut-hz", "0",
                   "--reverse-delay-high-cut-hz", "0",
                   "--reverse-delay-forward-level", "0",
                   "--reverse-delay-spillover", "off"]
        wet_result = subprocess.run(
            [str(executable), "render", str(source), str(wet_output), *options],
            capture_output=True, text=True, check=True,
        )
        muted_result = subprocess.run(
            [str(executable), "render", str(source), str(muted_output), *options,
             "--reverse-delay-run", "off"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in wet_result.stdout or "processors=1" not in muted_result.stdout:
            raise AssertionError("Reverse Delay CLI controls did not enable one processor")
        wet = struct.unpack("<" + "f" * len(source_samples), wet_output.read_bytes()[44:])
        muted = struct.unpack("<" + "f" * len(source_samples), muted_output.read_bytes()[44:])
        expected = [sample / 32768.0 for sample in reversed(source_samples[:48])]
        if any(abs(value) > 1e-6 for value in wet[:48]):
            raise AssertionError("Reverse Delay must wait for the first captured snippet")
        if any(abs(actual - target) > 1 / 32768 for actual, target in zip(wet[48:96], expected)):
            raise AssertionError("Reverse Delay did not play its captured segment backward")
        if any(abs(value) > 1e-6 for value in muted):
            raise AssertionError("Reverse Delay Run off must mute wet-only output")
        sync_result = subprocess.run(
            [str(executable), "render", str(sync_source), str(sync_output),
             "--reverse-delay", "--reverse-delay-time-ms", "1",
             "--reverse-delay-time-mode", "tempo-sync",
             "--reverse-delay-tempo-bpm", "300",
             "--reverse-delay-division", "sixteenth-triplet",
             "--reverse-delay-feedback", "0", "--reverse-delay-mix", "1",
             "--reverse-delay-crossfade-ms", "0"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in sync_result.stdout:
            raise AssertionError("Tempo-synced Reverse Delay did not enable one processor")
        synced = struct.unpack(
            "<" + "f" * len(sync_source_samples), sync_output.read_bytes()[44:],
        )
        sync_delay_frames = 1600
        if any(abs(value) > 1e-6 for value in synced[:sync_delay_frames]):
            raise AssertionError("Tempo-synced Reverse Delay started before its division")
        expected_sync = [sample / 32768.0
                         for sample in reversed(sync_source_samples[:sync_delay_frames])]
        if any(abs(actual - target) > 1 / 32768
               for actual, target in zip(
                   synced[sync_delay_frames:sync_delay_frames * 2], expected_sync)):
            raise AssertionError("Reverse Delay tempo division did not set the capture window")


def check_ducking_delay(executable: Path) -> None:
    sample_rate = 48000
    delay_frames = 96
    source_samples = [0] * 384
    source_samples[0] = 26214
    source_samples[delay_frames] = 26214
    with tempfile.TemporaryDirectory(prefix="tabletfx-ducking-delay-cli-test-") as directory:
        root = Path(directory)
        source = root / "sequence.wav"
        output = root / "ducked.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--ducking-delay", "--ducking-delay-time-ms", "2",
             "--ducking-delay-feedback", "0.95", "--ducking-delay-mix", "1",
             "--ducking-delay-threshold-db", "-6",
             "--ducking-delay-attenuation-db", "24",
             "--ducking-delay-release-ms", "2"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError("Ducking Delay CLI controls did not enable one processor")
        rendered = struct.unpack("<" + "f" * len(source_samples), output.read_bytes()[44:])
        if rendered[delay_frames] >= 0.2:
            raise AssertionError("a loud input above threshold must duck the simultaneous wet repeat")
        if rendered[delay_frames * 3] <= rendered[delay_frames] * 2.0:
            raise AssertionError("the delayed signal must recover after the input falls below threshold")


def check_pitch_shifter(executable: Path) -> None:
    sample_rate = 48000
    frame_count = sample_rate
    source_samples = [
        round(10000 * math.sin(2.0 * math.pi * 220.0 * frame / sample_rate))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-pitch-cli-test-") as directory:
        root = Path(directory)
        source = root / "tone.wav"
        output = root / "shifted.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--pitch-semitones", "7"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Pitch option did not instantiate one processor: {result.stdout}")
        data = output.read_bytes()
        header = struct.unpack("<4sI4s4sIHHIIHH4sI", data[:44])
        if header[5:8] != (3, 1, sample_rate) or header[10] != 32:
            raise AssertionError(f"Pitch render has unexpected WAV format: {header}")
        samples = struct.unpack("<" + "f" * ((len(data) - 44) // 4), data[44:])
        start = 18000
        length = 12000

        def amplitude_at(frequency: float) -> float:
            cosine = 0.0
            sine = 0.0
            window_sum = 0.0
            for offset in range(length):
                window = 0.5 - 0.5 * math.cos(2.0 * math.pi * offset / (length - 1))
                angle = 2.0 * math.pi * frequency * offset / sample_rate
                value = samples[start + offset] * window
                cosine += value * math.cos(angle)
                sine += value * math.sin(angle)
                window_sum += window
            return 2.0 * math.hypot(cosine, sine) / window_sum

        expected = 220.0 * 2.0 ** (7.0 / 12.0)
        candidates = [expected * 0.94 + index * 0.5 for index in range(49)]
        frequency = max(candidates, key=amplitude_at)
        amplitude = amplitude_at(frequency)
        cents = 1200.0 * math.log2(frequency / expected)
        if abs(cents) > 40.0 or amplitude < 0.03:
            raise AssertionError(
                f"CLI pitch result {frequency:.2f} Hz ({cents:.1f} cents), amplitude {amplitude:.3f}"
            )


def check_pre_pedal_pitch(executable: Path) -> None:
    sample_rate = 48000
    frame_count = sample_rate * 2
    source_samples = [
        round(12000 * (
            math.sin(2.0 * math.pi * 220.0 * frame / sample_rate)
            + 0.28 * math.sin(2.0 * math.pi * 440.0 * frame / sample_rate)
            + 0.12 * math.sin(2.0 * math.pi * 660.0 * frame / sample_rate)
        ))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-pre-pedal-pitch-cli-test-") as directory:
        root = Path(directory)
        source = root / "deterministic-guitar.wav"
        off_output = root / "off.wav"
        explicit_off_output = root / "explicit-off.wav"
        transpose_output = root / "transpose.wav"
        octaver_output = root / "octaver.wav"
        write_pcm16(source, sample_rate, source_samples)

        off_result = subprocess.run(
            [str(executable), "render", str(source), str(off_output)],
            capture_output=True, text=True, check=True,
        )
        explicit_off_result = subprocess.run(
            [str(executable), "render", str(source), str(explicit_off_output),
             "--pre-pedal-pitch-mode", "off"],
            capture_output=True, text=True, check=True,
        )
        if ("processors=0" not in off_result.stdout or
                "pre_pedal_pitch=off" not in off_result.stdout or
                "pre_pedal_pitch=off" not in explicit_off_result.stdout):
            raise AssertionError(
                "Pre-pedal PitchEngine must default to Off without adding a pedal processor"
            )
        off_data = off_output.read_bytes()
        explicit_off_data = explicit_off_output.read_bytes()
        off_values = struct.unpack(
            "<" + "f" * ((len(off_data) - 44) // 4), off_data[44:]
        )
        explicit_off_values = struct.unpack(
            "<" + "f" * ((len(explicit_off_data) - 44) // 4),
            explicit_off_data[44:],
        )
        expected_off = tuple(value / 32768.0 for value in source_samples)
        if (len(off_values) != frame_count or
                any(abs(actual - expected) > 1.0e-7
                    for actual, expected in zip(off_values, expected_off, strict=True)) or
                explicit_off_values != off_values):
            raise AssertionError(
                "Pre-pedal PitchEngine Off must be bit-exact with the existing float render path"
            )

        transpose_result = subprocess.run(
            [str(executable), "render", str(source), str(transpose_output),
             "--pre-pedal-pitch-mode", "transpose",
             "--pre-pedal-pitch-semitones", "12"],
            capture_output=True, text=True, check=True,
        )
        if ("processors=0" not in transpose_result.stdout or
                "pre_pedal_pitch=transpose" not in transpose_result.stdout):
            raise AssertionError(
                f"Pre-pedal transpose should remain outside the pedal chain: {transpose_result.stdout}"
            )
        transpose_data = transpose_output.read_bytes()
        transpose_values = struct.unpack(
            "<" + "f" * ((len(transpose_data) - 44) // 4), transpose_data[44:]
        )

        analysis_start = sample_rate // 2
        analysis_length = sample_rate // 4

        def amplitude_at(frequency: float) -> float:
            cosine = 0.0
            sine = 0.0
            window_sum = 0.0
            for offset in range(analysis_length):
                window = 0.5 - 0.5 * math.cos(
                    2.0 * math.pi * offset / (analysis_length - 1)
                )
                angle = 2.0 * math.pi * frequency * offset / sample_rate
                sample = transpose_values[analysis_start + offset] * window
                cosine += sample * math.cos(angle)
                sine += sample * math.sin(angle)
                window_sum += window
            return 2.0 * math.hypot(cosine, sine) / window_sum

        expected_frequency = 440.0
        candidates = [expected_frequency - 10.0 + index * 0.5 for index in range(41)]
        detected_frequency = max(candidates, key=amplitude_at)
        if (abs(detected_frequency - expected_frequency) > 8.0 or
                amplitude_at(detected_frequency) < 0.04):
            raise AssertionError(
                "Pre-pedal +12 transpose did not produce a stable 440 Hz guitar tone: "
                f"{detected_frequency:.2f} Hz, amplitude {amplitude_at(detected_frequency):.3f}"
            )

        block_rms = []
        for offset in range(0, len(transpose_values), 256):
            block = transpose_values[offset:offset + 256]
            if len(block) == 256:
                block_rms.append(math.sqrt(sum(value * value for value in block) / len(block)))
        if not block_rms or min(block_rms) < 0.02:
            raise AssertionError(
                "Pre-pedal transpose warm-up or transition produced a silent guitar block"
            )

        octaver_result = subprocess.run(
            [str(executable), "render", str(source), str(octaver_output),
             "--pre-pedal-pitch-mode", "octaver"],
            capture_output=True, text=True, check=True,
        )
        if "pre_pedal_pitch=octaver" not in octaver_result.stdout:
            raise AssertionError(f"Octaver mode was not reported: {octaver_result.stdout}")
        octaver_data = octaver_output.read_bytes()
        octaver_values = struct.unpack(
            "<" + "f" * ((len(octaver_data) - 44) // 4), octaver_data[44:]
        )
        if (len(octaver_values) != frame_count or
                math.sqrt(sum(value * value for value in octaver_values) / frame_count) < 0.05 or
                math.sqrt(sum((a - b) ** 2 for a, b in
                              zip(octaver_values, off_values, strict=True)) / frame_count) < 0.01):
            raise AssertionError("Pre-pedal Octaver produced silent or unchanged audio")

        invalid_level = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid-level.wav"),
             "--pre-pedal-pitch-down-percent", "101"],
            capture_output=True, text=True, check=False,
        )
        if (invalid_level.returncode == 0 or
                "voice levels 0..100 percent" not in invalid_level.stderr):
            raise AssertionError(
                "Pre-pedal pitch CLI should reject voice levels outside 0..100 percent"
            )
        invalid_semitones = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid-semitones.wav"),
             "--pre-pedal-pitch-mode", "transpose",
             "--pre-pedal-pitch-semitones", "25"],
            capture_output=True, text=True, check=False,
        )
        if (invalid_semitones.returncode == 0 or
                "semitones must be -24..24" not in invalid_semitones.stderr):
            raise AssertionError(
                "Pre-pedal pitch CLI should reject semitone offsets outside -24..24"
            )

        prerecorded_fixture = (
            Path(__file__).resolve().parents[1] / "testdata" / "reference_audio"
            / "guitar-techs-p3-music" / "P3_music" / "audio" / "directinput"
            / "directinput_01.wav"
        )
        if prerecorded_fixture.is_file():
            recorded_input = root / "prerecorded-guitar.wav"
            recorded_output = root / "prerecorded-guitar-transpose.wav"
            with wave.open(str(prerecorded_fixture), "rb") as recording:
                if (recording.getnchannels() != 2 or recording.getsampwidth() != 3 or
                        recording.getframerate() != sample_rate):
                    raise AssertionError(
                        "Local Guitar-TECHS DI fixture must be stereo 24-bit PCM at 48 kHz"
                    )
                recorded_bytes = recording.readframes(sample_rate)
            if len(recorded_bytes) != sample_rate * 6:
                raise AssertionError("Local Guitar-TECHS DI fixture is shorter than one second")
            recorded_pcm16 = []
            for frame in range(sample_rate):
                byte_offset = frame * 6
                for channel_offset in (0, 3):
                    sample_24 = int.from_bytes(
                        recorded_bytes[byte_offset + channel_offset:
                                       byte_offset + channel_offset + 3],
                        "little", signed=True,
                    )
                    recorded_pcm16.append(max(
                        -32768, min(32767, round(sample_24 / 256.0))
                    ))
            write_pcm16_channels(
                recorded_input, sample_rate, 2, recorded_pcm16,
            )
            recorded_result = subprocess.run(
                [str(executable), "render", str(recorded_input), str(recorded_output),
                 "--pre-pedal-pitch-mode", "transpose",
                 "--pre-pedal-pitch-semitones", "7"],
                capture_output=True, text=True, check=True,
            )
            if "pre_pedal_pitch=transpose" not in recorded_result.stdout:
                raise AssertionError(
                    "Pre-pedal PitchEngine did not process the prerecorded DI fixture"
                )
            recorded_values = struct.unpack(
                "<" + "f" * (sample_rate * 2), recorded_output.read_bytes()[44:]
            )
            source_values = tuple(value / 32768.0 for value in recorded_pcm16)
            source_rms = math.sqrt(
                sum(value * value for value in source_values) / len(source_values)
            )
            output_rms = math.sqrt(
                sum(value * value for value in recorded_values) / len(recorded_values)
            )
            difference_rms = math.sqrt(
                sum((actual - expected) ** 2 for actual, expected in
                    zip(recorded_values, source_values, strict=True)) /
                len(recorded_values)
            )
            if source_rms < 0.005 or output_rms < 0.005 or difference_rms < 0.002:
                raise AssertionError(
                    "Pre-pedal transpose failed on the local Guitar-TECHS DI clip: "
                    f"source RMS {source_rms:.4f}, output RMS {output_rms:.4f}, "
                    f"difference RMS {difference_rms:.4f}"
                )


def check_chorus(executable: Path) -> None:
    sample_rate = 8000
    source_samples = [32767] + [0] * 79
    with tempfile.TemporaryDirectory(prefix="tabletfx-chorus-cli-test-") as directory:
        root = Path(directory)
        source = root / "impulse.wav"
        output = root / "chorus.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--chorus-rate-hz", "0.8", "--chorus-delay-ms", "8",
             "--chorus-depth-ms", "0", "--chorus-mix", "1"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Chorus options did not instantiate one processor: {result.stdout}")
        data = output.read_bytes()
        samples = struct.unpack("<80f", data[44:44 + 80 * 4])
        expected = 32767 / 32768.0
        if abs(samples[0]) > 1.0e-7 or abs(samples[64] - expected) > 1.0e-6:
            raise AssertionError(
                f"Chorus impulse should be delayed 64 frames at 8 kHz; got frame 0={samples[0]}, frame 64={samples[64]}"
            )


def check_chorus_tempo_sync(executable: Path) -> None:
    sample_rate = 8000
    frame_count = 8000
    source_samples = [
        round(12000 * math.sin(2.0 * math.pi * 220.0 * frame / sample_rate))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-chorus-tempo-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar-dry.wav"
        write_pcm16(source, sample_rate, source_samples)

        def render(path: Path, *, sync: bool, bpm: int) -> tuple[float, ...]:
            result = subprocess.run(
                [str(executable), "render", str(source), str(path),
                 "--chorus-rate-hz", "0.8", "--chorus-depth-ms", "6",
                 "--chorus-mix", "0.7", "--chorus-tempo-sync",
                 "on" if sync else "off", "--chorus-tempo-bpm", str(bpm)],
                capture_output=True, text=True, check=True,
            )
            if "processors=1" not in result.stdout:
                raise AssertionError("Chorus tempo options did not instantiate one processor")
            data = path.read_bytes()
            return struct.unpack("<" + "f" * frame_count,
                                 data[44:44 + frame_count * 4])

        free = render(root / "free.wav", sync=False, bpm=120)
        quarter_120 = render(root / "quarter-120.wav", sync=True, bpm=120)
        quarter_60 = render(root / "quarter-60.wav", sync=True, bpm=60)

        def rms_difference(left: tuple[float, ...], right: tuple[float, ...]) -> float:
            squared = sum((a - b) * (a - b) for a, b in zip(left, right))
            return math.sqrt(squared / len(left))

        if rms_difference(free, quarter_120) < 0.001:
            raise AssertionError("Chorus quarter-note 120 BPM did not differ from free 0.8 Hz")
        if rms_difference(quarter_120, quarter_60) < 0.001:
            raise AssertionError("Chorus quarter-note 120 and 60 BPM produced identical output")

        for arguments, expected in (
            (["--chorus-tempo-sync"], "Missing value for --chorus-tempo-sync"),
            (["--chorus-tempo-sync", "sometimes"],
             "Chorus tempo sync must be on or off"),
        ):
            invalid = subprocess.run(
                [str(executable), "render", str(source), str(root / "invalid.wav"),
                 *arguments], capture_output=True, text=True, check=False,
            )
            if invalid.returncode == 0 or expected not in invalid.stderr:
                raise AssertionError(f"Chorus tempo parser did not reject {arguments}")


def check_chorus_voice_count(executable: Path) -> None:
    sample_rate = 8000
    frame_count = 8000
    source_samples = [
        round(12000 * math.sin(2.0 * math.pi * 220.0 * frame / sample_rate))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-chorus-voices-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar-dry.wav"
        write_pcm16(source, sample_rate, source_samples)

        def render(path: Path, voice_arguments: list[str]) -> tuple[float, ...]:
            result = subprocess.run(
                [str(executable), "render", str(source), str(path),
                 "--chorus-delay-ms", "8", "--chorus-depth-ms", "6",
                 "--chorus-mix", "0.7", *voice_arguments],
                capture_output=True, text=True, check=True,
            )
            if "processors=1" not in result.stdout:
                raise AssertionError("Chorus voice-count options did not instantiate one processor")
            data = path.read_bytes()
            return struct.unpack("<" + "f" * frame_count,
                                 data[44:44 + frame_count * 4])

        implicit_one = render(root / "implicit-one.wav", [])
        explicit_one = render(root / "explicit-one.wav", ["--chorus-voices", "1"])
        four_voices = render(root / "four-voices.wav", ["--chorus-voices", "4"])
        if implicit_one != explicit_one:
            raise AssertionError("Chorus voice-count default changed from one-voice output")

        def rms_difference(left: tuple[float, ...], right: tuple[float, ...]) -> float:
            squared = sum((a - b) * (a - b) for a, b in zip(left, right))
            return math.sqrt(squared / len(left))

        if rms_difference(explicit_one, four_voices) < 0.001:
            raise AssertionError("Chorus four-voice CLI output did not differ from one voice")

        for value in ("0", "9", "2.5"):
            invalid = subprocess.run(
                [str(executable), "render", str(source), str(root / "invalid.wav"),
                 "--chorus-voices", value],
                capture_output=True, text=True, check=False,
            )
            if (invalid.returncode == 0 or
                    "Chorus voices must be an integer from 1 to 8" not in invalid.stderr):
                raise AssertionError(f"Chorus CLI accepted invalid voice count {value}")

        missing = subprocess.run(
            [str(executable), "render", str(source), str(root / "missing.wav"),
             "--chorus-voices"],
            capture_output=True, text=True, check=False,
        )
        if missing.returncode == 0 or "Missing value for --chorus-voices" not in missing.stderr:
            raise AssertionError("Chorus CLI accepted a missing voice count")


def check_chorus_lfo_phase(executable: Path) -> None:
    sample_rate = 8000
    frame_count = 8000
    source_samples = []
    for frame in range(frame_count):
        sample = round(12000 * math.sin(
            2.0 * math.pi * 220.0 * frame / sample_rate
        ))
        source_samples.extend((sample, sample))
    with tempfile.TemporaryDirectory(
        prefix="tabletfx-chorus-lfo-phase-cli-test-"
    ) as directory:
        root = Path(directory)
        source = root / "guitar-dry.wav"
        write_pcm16_channels(source, sample_rate, 2, source_samples)

        def render(name: str, phase_degrees: str) -> tuple[float, ...]:
            output = root / f"{name}.wav"
            result = subprocess.run(
                [str(executable), "render", str(source), str(output),
                 "--chorus-minimum-delay-ms", "8",
                 "--chorus-delay-range-ms", "14", "--chorus-mix", "1",
                 "--chorus-lfo-phase-degrees", phase_degrees],
                capture_output=True, text=True, check=True,
            )
            if "processors=1" not in result.stdout:
                raise AssertionError("Chorus phase did not instantiate one processor")
            data = output.read_bytes()
            sample_count = frame_count * 2
            return struct.unpack("<" + "f" * sample_count,
                                 data[44:44 + sample_count * 4])

        default = render("default", "180")
        aligned = render("aligned", "0")
        if default == aligned:
            raise AssertionError("Chorus phase option did not change the rendered audio")

        for value, expected_error in (
            ("-1", "Chorus LFO phase must be between 0 and 180 degrees"),
            ("181", "Chorus LFO phase must be between 0 and 180 degrees"),
            ("nan", "Invalid numeric argument for --chorus-lfo-phase-degrees"),
        ):
            invalid = subprocess.run(
                [str(executable), "render", str(source), str(root / "invalid.wav"),
                 "--chorus-lfo-phase-degrees", value],
                capture_output=True, text=True, check=False,
            )
            if invalid.returncode == 0 or expected_error not in invalid.stderr:
                raise AssertionError(f"Chorus CLI accepted invalid LFO phase {value}")

        missing = subprocess.run(
            [str(executable), "render", str(source), str(root / "missing.wav"),
             "--chorus-lfo-phase-degrees"],
            capture_output=True, text=True, check=False,
        )
        if missing.returncode == 0 or "Missing value for --chorus-lfo-phase-degrees" not in missing.stderr:
            raise AssertionError("Chorus CLI accepted a missing LFO phase")


def check_chorus_delay_range(executable: Path) -> None:
    sample_rate = 8000
    frame_count = 8000
    source_samples = [
        round(12000 * math.sin(2.0 * math.pi * 220.0 * frame / sample_rate))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(
        prefix="tabletfx-chorus-delay-range-cli-test-"
    ) as directory:
        root = Path(directory)
        source = root / "guitar-dry.wav"
        write_pcm16(source, sample_rate, source_samples)

        def render(name: str, parameters: list[str]) -> tuple[float, ...]:
            output = root / f"{name}.wav"
            result = subprocess.run(
                [str(executable), "render", str(source), str(output),
                 "--chorus-rate-hz", "0.8", "--chorus-mix", "0.7",
                 *parameters],
                capture_output=True, text=True, check=True,
            )
            if "processors=1" not in result.stdout:
                raise AssertionError("Chorus delay-range options did not instantiate one processor")
            data = output.read_bytes()
            return struct.unpack("<" + "f" * frame_count,
                                 data[44:44 + frame_count * 4])

        legacy_default = render("legacy-default", [
            "--chorus-delay-ms", "15", "--chorus-depth-ms", "7",
        ])
        canonical_default = render("canonical-default", [
            "--chorus-minimum-delay-ms", "8", "--chorus-delay-range-ms", "14",
        ])
        if legacy_default != canonical_default:
            raise AssertionError(
                "Legacy 15/7 defaults did not preserve the 8/14 minimum/range samples")

        legacy_custom = render("legacy-custom", [
            "--chorus-delay-ms", "12", "--chorus-depth-ms", "5",
        ])
        canonical_custom = render("canonical-custom", [
            "--chorus-minimum-delay-ms", "7", "--chorus-delay-range-ms", "10",
        ])
        if legacy_custom != canonical_custom:
            raise AssertionError(
                "Legacy center/depth CLI flags did not map to equivalent minimum/range")

        minimum = render("minimum", [
            "--chorus-minimum-delay-ms", "0.1", "--chorus-delay-range-ms", "1",
        ])
        maximum = render("maximum", [
            "--chorus-minimum-delay-ms", "50", "--chorus-delay-range-ms", "40",
        ])
        if not all(math.isfinite(sample) for sample in (*minimum, *maximum)):
            raise AssertionError("Chorus delay-range CLI emitted non-finite audio")
        difference = math.sqrt(sum((a - b) ** 2 for a, b in zip(
            minimum, maximum, strict=True)) / frame_count)
        if difference < 0.001:
            raise AssertionError("Chorus minimum/maximum range settings did not change output")


def check_dimension_chorus(executable: Path) -> None:
    sample_rate = 8000
    source_samples = [
        round(9000 * math.sin(2.0 * math.pi * 330.0 * frame / sample_rate))
        for frame in range(256)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-dimension-chorus-cli-test-") as directory:
        root = Path(directory)
        source = root / "sine.wav"
        output = root / "dimension-chorus.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--dimension-chorus", "--dimension-chorus-version", "D",
             "--dimension-chorus-mode", "3+4", "--dimension-chorus-mix", "0.65",
             "--dimension-chorus-level-db", "-3"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError("Dimension Chorus options did not instantiate one processor")
        rendered = struct.unpack("<256f", output.read_bytes()[44:44 + 256 * 4])
        if not all(math.isfinite(sample) for sample in rendered) or max(map(abs, rendered)) < 0.1:
            raise AssertionError("Dimension Chorus returned invalid or silent audio")

        for selector, value in (("--dimension-chorus-version", "W"),
                                ("--dimension-chorus-mode", "2+4+1")):
            invalid = subprocess.run(
                [str(executable), "render", str(source), str(root / "invalid.wav"),
                 selector, value],
                capture_output=True, text=True, check=False,
            )
            if invalid.returncode == 0:
                raise AssertionError(f"Dimension Chorus accepted invalid {selector} {value}")


def check_triple_double_chorus(executable: Path) -> None:
    sample_rate = 48000
    source_samples = [
        round(10000 * math.sin(2.0 * math.pi * 220.0 * frame / sample_rate))
        for frame in range(2048)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-triple-double-chorus-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar-like.wav"
        output = root / "triple-double-chorus.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--triple-double-chorus", "--triple-double-chorus-preset-switch", "off",
             "--triple-double-chorus-manual-switch", "on",
             "--triple-double-chorus-rate-hz", "1.25",
             "--triple-double-chorus-left-depth-ms", "10",
             "--triple-double-chorus-center-depth-ms", "6",
             "--triple-double-chorus-right-depth-ms", "14",
             "--triple-double-chorus-feedback", "-0.2",
             "--triple-double-chorus-sparkle", "0.65",
             "--triple-double-chorus-stereo-switch", "on"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError("Triple-Double Chorus options did not instantiate one processor")
        rendered = struct.unpack("<2048f", output.read_bytes()[44:44 + 2048 * 4])
        if not all(math.isfinite(sample) for sample in rendered) or max(map(abs, rendered)) < 0.1:
            raise AssertionError("Triple-Double Chorus returned invalid or silent audio")

        invalid = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid.wav"),
             "--triple-double-chorus-stereo-switch", "sometimes"],
            capture_output=True, text=True, check=False,
        )
        if invalid.returncode == 0:
            raise AssertionError("Triple-Double Chorus accepted an invalid switch value")


def check_four_band_resonator(executable: Path) -> None:
    sample_rate = 48000
    source_samples = [
        round(10000 * math.sin(2.0 * math.pi * 220.0 * frame / sample_rate))
        for frame in range(4096)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-four-band-resonator-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar-like.wav"
        output = root / "four-band-resonator.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--four-band-resonator-mode", "chord",
             "--four-band-resonator-chord", "dominant7",
             "--four-band-resonator-frequency-hz", "220",
             "--four-band-resonator-feedback", "0.65,0.55,0.45,0.35",
             "--four-band-resonator-q", "2,2.5,3,3.5",
             "--four-band-resonator-filter-locations", "pre,post,pre,post",
             "--four-band-resonator-input-mode", "mono",
             "--four-band-resonator-input-gain-db", "6",
             "--four-band-resonator-output-level-db", "3",
             "--four-band-resonator-balance-percent", "-25",
             "--four-band-resonator-global-mix", "on",
             "--four-band-resonator-global-mix-offset-pp", "10"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError("Four-band resonator options did not instantiate one processor")
        rendered = struct.unpack("<4096f", output.read_bytes()[44:44 + 4096 * 4])
        if not all(math.isfinite(sample) for sample in rendered) or max(map(abs, rendered)) < 0.01:
            raise AssertionError("Four-band resonator returned invalid or silent audio")

        invalid = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid.wav"),
             "--four-band-resonator-frequencies-hz", "110,220"],
            capture_output=True, text=True, check=False,
        )
        if invalid.returncode == 0:
            raise AssertionError("Four-band resonator accepted an incomplete frequency list")

        invalid_mix = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid-mix.wav"),
             "--four-band-resonator-global-mix", "sometimes"],
            capture_output=True, text=True, check=False,
        )
        if invalid_mix.returncode == 0:
            raise AssertionError("Four-band resonator accepted an invalid Global Mix switch")


def check_diatonic_harmonizer(executable: Path) -> None:
    sample_rate = 48000
    source_samples = [
        round(10000 * math.sin(2.0 * math.pi * 220.0 * frame / sample_rate))
        for frame in range(8192)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-diatonic-harmonizer-cli-test-") as directory:
        root = Path(directory)
        source = root / "single-note.wav"
        output = root / "harmonized.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--diatonic-harmonizer-mix", "1",
             "--diatonic-harmonizer-interval", "14",
             "--diatonic-harmonizer-key", "0",
             "--diatonic-harmonizer-scale", "major",
             "--diatonic-harmonizer-tone-hz", "8000",
             "--diatonic-harmonizer-delay-ms", "0",
             "--diatonic-harmonizer-feedback", "0",
             "--diatonic-harmonizer-tap-division", "free",
             "--diatonic-harmonizer-tempo-bpm", "120"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError("Diatonic Harmonizer options did not instantiate one processor")
        rendered = struct.unpack("<8192f", output.read_bytes()[44:44 + 8192 * 4])
        if not all(math.isfinite(sample) for sample in rendered) or max(map(abs, rendered)) < 0.01:
            raise AssertionError("Diatonic Harmonizer returned invalid or silent audio")

        custom_output = root / "custom-harmonized.wav"
        custom = subprocess.run(
            [str(executable), "render", str(source), str(custom_output),
             "--diatonic-harmonizer-mix", "1",
             "--diatonic-harmonizer-interval", "2",
             "--diatonic-harmonizer-key", "0",
             "--diatonic-harmonizer-scale", "custom",
             "--diatonic-harmonizer-custom-scale-count", "4",
             "--diatonic-harmonizer-custom-scale-notes", "0,2,5,7,0,0,0,0",
             "--diatonic-harmonizer-tone-hz", "8000",
             "--diatonic-harmonizer-delay-ms", "0",
             "--diatonic-harmonizer-feedback", "0",
             "--diatonic-harmonizer-tap-division", "free",
             "--diatonic-harmonizer-tempo-bpm", "120"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in custom.stdout:
            raise AssertionError("Custom Diatonic scale did not instantiate one processor")
        custom_samples = struct.unpack(
            "<8192f", custom_output.read_bytes()[44:44 + 8192 * 4]
        )
        if not all(math.isfinite(sample) for sample in custom_samples) or max(map(abs, custom_samples)) < 0.01:
            raise AssertionError("Custom Diatonic scale returned invalid or silent audio")
        if math.sqrt(sum((left - right) ** 2 for left, right in zip(rendered, custom_samples)) / len(rendered)) < 1e-5:
            raise AssertionError("Custom Diatonic scale did not change the harmonized output")

        invalid = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid.wav"),
             "--diatonic-harmonizer-scale", "not-a-scale"],
            capture_output=True, text=True, check=False,
        )
        if invalid.returncode == 0:
            raise AssertionError("Diatonic Harmonizer accepted an unknown scale")

        for interval in ("-8", "15", "2.5"):
            invalid_interval = subprocess.run(
                [str(executable), "render", str(source),
                 str(root / f"invalid-interval-{interval}.wav"),
                 "--diatonic-harmonizer-interval", interval],
                capture_output=True, text=True, check=False,
            )
            if invalid_interval.returncode == 0:
                raise AssertionError(
                    f"Diatonic Harmonizer accepted invalid interval {interval}"
                )


def check_fractal_diatonic_harmonizer(executable: Path) -> None:
    sample_rate = 48000
    frame_count = 24000
    source_samples = []
    for frame in range(frame_count):
        time_seconds = frame / sample_rate
        attack = min(1.0, frame / 180.0)
        decay = math.exp(-time_seconds / 0.55)
        fundamental_phase = 2.0 * math.pi * 220.0 * time_seconds
        pick_transient = 0.15 * math.sin(
            2.0 * math.pi * 3300.0 * time_seconds
        ) * math.exp(-frame / 120.0)
        guitar_like = (
            0.50 * math.sin(fundamental_phase)
            + 0.25 * math.sin(2.0 * fundamental_phase)
            + 0.12 * math.sin(3.0 * fundamental_phase)
            + 0.06 * math.sin(4.0 * fundamental_phase)
            + pick_transient
        )
        source_samples.append(round(22000 * attack * decay * guitar_like))

    with tempfile.TemporaryDirectory(
        prefix="tabletfx-fractal-diatonic-harmonizer-cli-test-"
    ) as directory:
        root = Path(directory)
        source = root / "deterministic-guitar-pluck.wav"
        dry_output = root / "dry.wav"
        wet_output = root / "harmonized.wav"
        write_pcm16(source, sample_rate, source_samples)

        dry_result = subprocess.run(
            [str(executable), "render", str(source), str(dry_output)],
            capture_output=True, text=True, check=True,
        )
        result = subprocess.run(
            [str(executable), "render", str(source), str(wet_output),
             "--fractal-diatonic-harmonizer"],
            capture_output=True, text=True, check=True,
        )
        if "processors=0" not in dry_result.stdout:
            raise AssertionError("Dry reference unexpectedly instantiated an effect")
        if "processors=1" not in result.stdout:
            raise AssertionError(
                "Fractal Diatonic Harmonizer switch did not instantiate one processor"
            )

        dry = struct.unpack(
            f"<{frame_count}f", dry_output.read_bytes()[44:44 + frame_count * 4]
        )
        rendered = struct.unpack(
            f"<{frame_count}f", wet_output.read_bytes()[44:44 + frame_count * 4]
        )
        if not all(math.isfinite(value) for value in rendered):
            raise AssertionError("Fractal Diatonic Harmonizer produced non-finite audio")
        if max(map(abs, rendered)) < 0.01:
            raise AssertionError("Fractal Diatonic Harmonizer produced silent audio")
        difference_rms = math.sqrt(
            sum((wet - dry_sample) ** 2
                for wet, dry_sample in zip(rendered, dry, strict=True))
            / frame_count
        )
        if difference_rms < 1.0e-3:
            raise AssertionError(
                "Fractal Diatonic Harmonizer defaults did not change the rendered guitar signal"
            )


def check_fractal_chromatic_pitch(executable: Path) -> None:
    sample_rate = 48000
    frame_count = 24000
    source_samples = []
    for frame in range(frame_count):
        time_seconds = frame / sample_rate
        attack = min(1.0, frame / 180.0)
        decay = math.exp(-time_seconds / 0.55)
        phase = 2.0 * math.pi * 220.0 * time_seconds
        pick_transient = 0.15 * math.sin(
            2.0 * math.pi * 3300.0 * time_seconds
        ) * math.exp(-frame / 120.0)
        guitar_like = (
            0.50 * math.sin(phase)
            + 0.25 * math.sin(2.0 * phase)
            + 0.12 * math.sin(3.0 * phase)
            + 0.06 * math.sin(4.0 * phase)
            + pick_transient
        )
        source_samples.append(round(22000 * attack * decay * guitar_like))

    with tempfile.TemporaryDirectory(
        prefix="tabletfx-fractal-chromatic-pitch-cli-test-"
    ) as directory:
        root = Path(directory)
        source = root / "deterministic-guitar-pluck.wav"
        dry_output = root / "dry.wav"
        write_pcm16(source, sample_rate, source_samples)
        dry_result = subprocess.run(
            [str(executable), "render", str(source), str(dry_output)],
            capture_output=True, text=True, check=True,
        )
        if "processors=0" not in dry_result.stdout:
            raise AssertionError("Dry reference unexpectedly instantiated an effect")
        dry = struct.unpack(
            f"<{frame_count}f", dry_output.read_bytes()[44:44 + frame_count * 4]
        )

        configurations = (
            ("default", ["--fractal-chromatic-pitch"]),
            ("kill-dry", ["--fractal-chromatic-pitch-kill-dry"]),
            ("dual", ["--fractal-chromatic-pitch-mode", "dual"]),
            ("quad", ["--fractal-chromatic-pitch-mode", "quad"]),
            ("quad-delay", ["--fractal-chromatic-pitch-mode", "quad-delay"]),
        )
        rendered_by_name = {}
        for name, flags in configurations:
            output = root / f"{name}.wav"
            result = subprocess.run(
                [str(executable), "render", str(source), str(output), *flags],
                capture_output=True, text=True, check=True,
            )
            if "processors=1" not in result.stdout:
                raise AssertionError(
                    f"Fractal Chromatic Pitch {name} option did not instantiate one processor"
                )
            rendered = struct.unpack(
                f"<{frame_count}f", output.read_bytes()[44:44 + frame_count * 4]
            )
            rendered_by_name[name] = rendered
            if not all(math.isfinite(value) for value in rendered):
                raise AssertionError(
                    f"Fractal Chromatic Pitch {name} mode produced non-finite audio"
                )
            if max(map(abs, rendered)) < 0.01:
                raise AssertionError(
                    f"Fractal Chromatic Pitch {name} mode produced silent audio"
                )
            difference_rms = math.sqrt(
                sum((wet - dry_sample) ** 2
                    for wet, dry_sample in zip(rendered, dry, strict=True))
                / frame_count
            )
            if difference_rms < 1.0e-3:
                raise AssertionError(
                    f"Fractal Chromatic Pitch {name} mode did not change the rendered guitar signal"
                )

        default_render = rendered_by_name["default"]
        kill_dry_render = rendered_by_name["kill-dry"]
        mix = 0.35
        direct_error_rms = math.sqrt(
            sum(
                ((normal - killed) - ((1.0 - mix) * original)) ** 2
                for normal, killed, original in zip(
                    default_render, kill_dry_render, dry, strict=True
                )
            ) / frame_count
        )
        wet_rms = math.sqrt(
            sum(value * value for value in kill_dry_render) / frame_count
        )
        if direct_error_rms > 1.0e-5 or wet_rms < 1.0e-3:
            raise AssertionError(
                "Fractal Chromatic Pitch Kill Dry must remove only the direct "
                f"signal and preserve wet output (error RMS {direct_error_rms}, "
                f"wet RMS {wet_rms})"
            )

        invalid = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid.wav"),
             "--fractal-chromatic-pitch-mode", "not-a-mode"],
            capture_output=True, text=True, check=False,
        )
        if invalid.returncode == 0:
            raise AssertionError("Fractal Chromatic Pitch accepted an unknown mode")


def check_pitch_arpeggiator(executable: Path) -> None:
    sample_rate = 48000
    frame_count = 32768
    source_samples = [
        round(10000 * math.sin(2.0 * math.pi * 220.0 * frame / sample_rate))
        for frame in range(frame_count)
    ]
    shifts = "0,7," + ",".join(["0"] * 14)
    with tempfile.TemporaryDirectory(prefix="tabletfx-pitch-arpeggiator-cli-test-") as directory:
        root = Path(directory)
        source = root / "single-note.wav"
        output = root / "arpeggiated.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--pitch-arpeggiator", "--pitch-arpeggiator-mix", "1",
             "--pitch-arpeggiator-run", "off",
             "--pitch-arpeggiator-trigger-threshold-dbfs", "-20",
             "--pitch-arpeggiator-steps", "2", "--pitch-arpeggiator-repeats", "0",
             "--pitch-arpeggiator-division", "free", "--pitch-arpeggiator-step-ms", "100",
             "--pitch-arpeggiator-key", "0", "--pitch-arpeggiator-scale", "major",
             "--pitch-arpeggiator-shifts", shifts,
             "--pitch-arpeggiator-amplitude-shape", "ramp-up",
             "--pitch-arpeggiator-amplitude-alpha", "0.25",
             "--pitch-arpeggiator-pan-shape", "ping-pong",
             "--pitch-arpeggiator-pan-alpha", "0.5"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError("Pitch Arpeggiator options did not instantiate one processor")
        rendered = struct.unpack(f"<{frame_count}f", output.read_bytes()[44:])
        dry = [sample / 32768.0 for sample in source_samples]
        if not all(math.isfinite(sample) for sample in rendered) or \
                max(abs(a - b) for a, b in zip(dry, rendered, strict=True)) < 0.05:
            raise AssertionError("Pitch Arpeggiator did not render a finite pitch/level pattern")

        invalid = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid.wav"),
             "--pitch-arpeggiator-division", "not-a-division"],
            capture_output=True, text=True, check=False,
        )
        if invalid.returncode == 0:
            raise AssertionError("Pitch Arpeggiator accepted an unknown step division")


def check_mono_guitar_synth(executable: Path) -> None:
    sample_rate = 48000
    frame_count = 32768
    source_samples = [
        round(10000 * math.sin(2.0 * math.pi * 220.0 * frame / sample_rate))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-mono-guitar-synth-cli-test-") as directory:
        root = Path(directory)
        source = root / "single-note.wav"
        disabled_output = root / "disabled.wav"
        output = root / "synth.wav"
        pwm_output = root / "pwm-synth.wav"
        organ_output = root / "organ-synth.wav"
        arpeggiated_output = root / "arpeggiated-synth.wav"
        write_pcm16(source, sample_rate, source_samples)

        # Controls alone do not enable the optional synth stage.
        disabled = subprocess.run(
            [str(executable), "render", str(source), str(disabled_output),
             "--mono-guitar-synth-waveform", "square"],
            capture_output=True, text=True, check=True,
        )
        if "processors=0" not in disabled.stdout:
            raise AssertionError("Mono Guitar Synth must remain disabled without its enable flag")
        dry = struct.unpack(f"<{frame_count}f", disabled_output.read_bytes()[44:])
        expected_dry = [sample / 32768.0 for sample in source_samples]
        if any(abs(actual - expected) > 1.0e-6
               for actual, expected in zip(dry, expected_dry, strict=True)):
            raise AssertionError("Disabled Mono Guitar Synth changed the dry render")

        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--mono-guitar-synth", "--mono-guitar-synth-waveform", "sine",
             "--mono-guitar-synth-mix", "1", "--mono-guitar-synth-level", "0.8",
             "--mono-guitar-synth-gate-threshold-db", "-50",
             "--mono-guitar-synth-attack-ms", "0",
             "--mono-guitar-synth-release-ms", "100",
             "--mono-guitar-synth-portamento-ms", "0"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Mono Guitar Synth controls did not instantiate one processor: {result.stdout}")
        rendered = struct.unpack(f"<{frame_count}f", output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in rendered):
            raise AssertionError("Mono Guitar Synth produced non-finite output")

        # Ignore pitch acquisition and attack; measure stable positive crossings.
        first = 4096
        last = 24576
        crossings: list[float] = []
        for frame in range(first + 1, last):
            before = rendered[frame - 1]
            after = rendered[frame]
            if before <= 0.0 < after:
                fraction = -before / (after - before)
                crossings.append(frame - 1 + fraction)
        if len(crossings) < 2:
            raise AssertionError("Mono Guitar Synth produced too few stable note cycles")
        measured_hz = (len(crossings) - 1) * sample_rate / (crossings[-1] - crossings[0])
        if abs(measured_hz - 220.0) > 4.0:
            raise AssertionError(f"Mono Guitar Synth should track 220 Hz, measured {measured_hz:.2f} Hz")
        stable = rendered[first:last]
        rms = math.sqrt(sum(value * value for value in stable) / len(stable))
        if not 0.45 < rms < 0.68:
            raise AssertionError(f"Mono Guitar Synth mix/level controls produced RMS {rms:.4f}")

        pwm_result = subprocess.run(
            [str(executable), "render", str(source), str(pwm_output),
             "--mono-guitar-synth", "--mono-guitar-synth-waveform", "pwm",
             "--mono-guitar-synth-mix", "1", "--mono-guitar-synth-level", "0.8",
             "--mono-guitar-synth-gate-threshold-db", "-50",
             "--mono-guitar-synth-attack-ms", "0",
             "--mono-guitar-synth-release-ms", "100",
             "--mono-guitar-synth-portamento-ms", "0"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in pwm_result.stdout:
            raise AssertionError("Mono Guitar Synth PWM did not enable one processor")
        pwm_samples = struct.unpack(
            f"<{frame_count}f", pwm_output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in pwm_samples):
            raise AssertionError("Mono Guitar Synth PWM produced non-finite output")
        pwm_difference = sum(
            (actual - prior) ** 2
            for actual, prior in zip(pwm_samples, rendered, strict=True))
        if pwm_difference <= 1.0e-2:
            raise AssertionError("Mono Guitar Synth PWM did not produce a distinct render")

        organ_result = subprocess.run(
            [str(executable), "render", str(source), str(organ_output),
             "--mono-guitar-synth", "--mono-guitar-synth-waveform", "organ",
             "--mono-guitar-synth-mix", "1", "--mono-guitar-synth-level", "0.8",
             "--mono-guitar-synth-gate-threshold-db", "-50",
             "--mono-guitar-synth-attack-ms", "0",
             "--mono-guitar-synth-release-ms", "100",
             "--mono-guitar-synth-portamento-ms", "0"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in organ_result.stdout:
            raise AssertionError("Mono Guitar Synth additive organ did not enable one processor")
        organ_samples = struct.unpack(
            f"<{frame_count}f", organ_output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in organ_samples):
            raise AssertionError("Mono Guitar Synth additive organ produced non-finite output")
        organ_difference = sum(
            (actual - prior) ** 2
            for actual, prior in zip(organ_samples, rendered, strict=True))
        if organ_difference <= 1.0e-2:
            raise AssertionError("Mono Guitar Synth additive organ did not produce a distinct render")

        voices = [organ_samples]
        for waveform in ("fm-keys", "fm-bass", "fm-bell"):
            destination = organ_output.with_name(waveform + ".wav")
            options = list(organ_result.args)
            options[3] = str(destination)
            options[options.index("organ")] = waveform
            subprocess.run(options, capture_output=True, text=True, check=True)
            samples = struct.unpack(f"<{frame_count}f", destination.read_bytes()[44:])
            if not all(map(math.isfinite, samples)) or max(map(abs, samples)) < 0.01 or samples in voices:
                raise AssertionError(f"Invalid or duplicate {waveform} render")
            voices.append(samples)

        fm_four_operator_output = organ_output.with_name("fm-four-operator.wav")
        fm_four_operator_options = list(organ_result.args)
        fm_four_operator_options[fm_four_operator_options.index("organ")] = \
            "fm-four-operator"
        fm_four_operator_options.extend([
            "--mono-guitar-synth-fm-algorithm", "12",
            "--mono-guitar-synth-fm-index", "1.5",
            "--mono-guitar-synth-fm-op1-ratio", "1",
            "--mono-guitar-synth-fm-op2-ratio", "2.5",
            "--mono-guitar-synth-fm-op3-level", "0.6",
            "--mono-guitar-synth-fm-op4-feedback", "0.4",
        ])
        fm_four_operator_options[3] = str(fm_four_operator_output)
        fm_four_operator_result = subprocess.run(
            fm_four_operator_options, capture_output=True, text=True, check=True)
        if "processors=1" not in fm_four_operator_result.stdout:
            raise AssertionError("Four-operator FM did not enable one processor")
        fm_four_operator_samples = struct.unpack(
            f"<{frame_count}f", fm_four_operator_output.read_bytes()[44:])
        if not all(map(math.isfinite, fm_four_operator_samples)) or \
                max(map(abs, fm_four_operator_samples)) < 0.01 or \
                fm_four_operator_samples in voices:
            raise AssertionError("Invalid or duplicate four-operator FM render")

        arpeggiated = subprocess.run(
            [str(executable), "render", str(source), str(arpeggiated_output),
             "--mono-guitar-synth", "--mono-guitar-synth-waveform", "sine",
             "--mono-guitar-synth-mix", "1", "--mono-guitar-synth-level", "0.8",
             "--mono-guitar-synth-gate-threshold-db", "-50",
             "--mono-guitar-synth-attack-ms", "0",
             "--mono-guitar-synth-release-ms", "100",
             "--mono-guitar-synth-portamento-ms", "0",
             "--mono-guitar-synth-arpeggiator", "on",
             "--mono-guitar-synth-arpeggiator-steps", "2",
             "--mono-guitar-synth-arpeggiator-division", "free",
             "--mono-guitar-synth-arpeggiator-free-step-ms", "250",
             "--mono-guitar-synth-arpeggiator-gate-percent", "100",
             "--mono-guitar-synth-arpeggiator-shifts",
             "0,12,7,5,0,0,0,0,0,0,0,0,0,0,0,0"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in arpeggiated.stdout:
            raise AssertionError("Mono Guitar Synth arpeggiator did not enable one processor")
        arpeggiated_samples = struct.unpack(
            f"<{frame_count}f", arpeggiated_output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in arpeggiated_samples):
            raise AssertionError("Mono Guitar Synth arpeggiator produced non-finite output")
        for start, end, expected_hz in ((4096, 10000, 220.0),
                                        (15000, 24000, 440.0)):
            crossings = []
            for frame in range(start + 1, end):
                before = arpeggiated_samples[frame - 1]
                after = arpeggiated_samples[frame]
                if before <= 0.0 < after:
                    fraction = -before / (after - before)
                    crossings.append(frame - 1 + fraction)
            if len(crossings) < 2:
                raise AssertionError("Mono Guitar Synth arpeggiator produced too few note cycles")
            measured_hz = (len(crossings) - 1) * sample_rate / (
                crossings[-1] - crossings[0])
            if abs(measured_hz - expected_hz) > 5.0:
                raise AssertionError(
                    f"Mono Guitar Synth arpeggiator expected {expected_hz:.0f} Hz, "
                    f"measured {measured_hz:.2f} Hz")

        invalid = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid.wav"),
             "--mono-guitar-synth", "--mono-guitar-synth-waveform", "noise"],
            capture_output=True, text=True, check=False,
        )
        if invalid.returncode == 0 or "waveform must be" not in invalid.stderr:
            raise AssertionError("Mono Guitar Synth accepted an unknown waveform")


def check_pitch_feedback_delay(executable: Path) -> None:
    sample_rate = 48000
    frame_count = 32768
    source_samples = [
        round(10000 * math.sin(2.0 * math.pi * 220.0 * frame / sample_rate))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-pitch-feedback-delay-cli-test-") as directory:
        root = Path(directory)
        source = root / "single-note.wav"
        output = root / "pitch-feedback-delay.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--pitch-feedback-delay", "--pitch-feedback-delay-time-ms", "40",
             "--pitch-feedback-delay-feedback", "0.45",
             "--pitch-feedback-delay-mix", "0.75",
             "--pitch-feedback-delay-pitch-semitones", "7"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(
                f"Pitch Feedback Delay controls did not instantiate one processor: {result.stdout}"
            )
        rendered = struct.unpack(f"<{frame_count}f", output.read_bytes()[44:])
        dry = [sample / 32768.0 for sample in source_samples]
        if not all(math.isfinite(sample) for sample in rendered):
            raise AssertionError("Pitch Feedback Delay produced non-finite output")
        if max(abs(a - b) for a, b in zip(dry, rendered, strict=True)) < 0.05:
            raise AssertionError("Pitch Feedback Delay controls did not change rendered guitar audio")

        invalid = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid.wav"),
             "--pitch-feedback-delay-unknown", "1"],
            capture_output=True, text=True, check=False,
        )
        if invalid.returncode == 0:
            raise AssertionError("Pitch Feedback Delay accepted an unknown control")


def check_feedback_generator(executable: Path) -> None:
    sample_rate = 48000
    frame_count = 32768
    source_samples = [
        round(10000 * math.sin(2.0 * math.pi * 220.0 * frame / sample_rate))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-feedback-generator-cli-test-") as directory:
        root = Path(directory)
        source = root / "single-note.wav"
        output = root / "feedback-generator.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--feedback-generator", "--feedback-generator-type", "octave-up",
             "--feedback-generator-gain", "0.65",
             "--feedback-generator-attack-ms", "10",
             "--feedback-generator-release-ms", "300",
             "--feedback-generator-dry-kill", "on",
             "--feedback-generator-dry-level", "0",
             "--feedback-generator-silence-threshold-db", "-72"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(
                f"Feedback Generator controls did not instantiate one processor: {result.stdout}"
            )
        rendered = struct.unpack(f"<{frame_count}f", output.read_bytes()[44:])
        if not all(math.isfinite(sample) for sample in rendered):
            raise AssertionError("Feedback Generator produced non-finite output")
        if max(abs(sample) for sample in rendered) < 1.0e-3:
            raise AssertionError("Feedback Generator did not produce a tracked tone")
        if max(abs(sample) for sample in rendered) > 1.0:
            raise AssertionError("Feedback Generator exceeded its documented output ceiling")

        invalid = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid.wav"),
             "--feedback-generator-type", "random"],
            capture_output=True, text=True, check=False,
        )
        if invalid.returncode == 0:
            raise AssertionError("Feedback Generator accepted an unsupported pitch mode")


def check_feedbacker(executable: Path) -> None:
    sample_rate = 48000
    frame_count = 32768
    source_samples = [
        round(10000 * math.sin(2.0 * math.pi * 220.0 * frame / sample_rate))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-feedbacker-cli-test-") as directory:
        root = Path(directory)
        source = root / "single-note.wav"
        output = root / "feedbacker.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--feedbacker", "--feedbacker-type", "octave-up",
             "--feedbacker-gain", "0.65", "--feedbacker-attack-ms", "0",
             "--feedbacker-release-ms", "300", "--feedbacker-dry-kill", "on",
             "--feedbacker-dry-level", "0", "--feedbacker-silence-threshold-db", "-72",
             "--feedbacker-onset-threshold-db", "-50",
             "--feedbacker-offset-threshold-db", "36", "--feedbacker-trails", "off"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Feedbacker options did not instantiate one processor: {result.stdout}")
        rendered = struct.unpack(f"<{frame_count}f", output.read_bytes()[44:])
        if not all(math.isfinite(sample) for sample in rendered):
            raise AssertionError("Feedbacker produced non-finite output")
        if max(abs(sample) for sample in rendered) < 1.0e-3:
            raise AssertionError("Feedbacker did not generate a tracked tone")
        if max(abs(sample) for sample in rendered) > 1.0:
            raise AssertionError("Feedbacker exceeded its output ceiling")
        crossings = sum(
            rendered[index - 1] < 0.0 <= rendered[index]
            for index in range(6000, 28000)
        )
        detected_hz = crossings * sample_rate / (28000 - 6000)
        if abs(detected_hz - 440.0) > 15.0:
            raise AssertionError(f"Feedbacker octave-up pitch was {detected_hz:.2f} Hz, expected 440 Hz")

        invalid = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid.wav"),
             "--feedbacker-type", "random"],
            capture_output=True, text=True, check=False,
        )
        if invalid.returncode == 0:
            raise AssertionError("Feedbacker accepted an unsupported pitch mode")
        print("Feedbacker CLI passed: octave-up pitch, bounded finite output, and invalid-mode rejection")


def check_grain_delay(executable: Path) -> None:
    sample_rate = 8000
    frame_count = 4096
    source_samples = [
        round(12000 * math.sin(2.0 * math.pi * 440.0 * frame / sample_rate))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-grain-delay-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar-tone.wav"
        output = root / "grain-delay.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--grain-delay-time-ms", "40", "--grain-delay-feedback", "0.2",
             "--grain-delay-mix", "1", "--grain-delay-grain-size-ms", "80",
             "--grain-delay-overlap", "2", "--grain-delay-pitch-semitones", "12",
             "--grain-delay-spray-ms", "10"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError("Grain Delay controls did not instantiate one processor")
        rendered = struct.unpack(f"<{frame_count}f", output.read_bytes()[44:])
        if not all(math.isfinite(sample) for sample in rendered):
            raise AssertionError("Grain Delay returned non-finite output")
        dry = [sample / 32768.0 for sample in source_samples]
        if max(abs(a - b) for a, b in zip(dry, rendered, strict=True)) < 0.05:
            raise AssertionError("Grain Delay controls did not change rendered guitar audio")


def check_plex_delay(executable: Path) -> None:
    sample_rate = 8000
    frame_count = 4096
    source_samples = [
        round(12000 * math.sin(2.0 * math.pi * 220.0 * frame / sample_rate))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-plex-delay-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar-tone.wav"
        baseline_output = root / "plex-delay-time-lfo-off.wav"
        modulated_output = root / "plex-delay-time-lfo-on.wav"
        write_pcm16(source, sample_rate, source_samples)
        common_options = [
             "--plex-delay", "--plex-delay-lines", "4",
             "--plex-delay-input-select", "right",
             "--plex-delay-decay-seconds", "2.5",
             "--plex-delay-diffusion", "0.7",
              "--plex-delay-input-diffusion-mix", "0.65",
              "--plex-delay-input-diffusion-time-ms", "17",
              "--plex-delay-kill-dry", "1",
             "--plex-delay-pre-delay-ms", "5",
             "--plex-delay-low-cut-hz", "80",
             "--plex-delay-high-cut-hz", "6000",
              "--plex-delay-mix", "0.5", "--plex-delay-level-db", "-2",
              "--plex-delay-wet-filter-type", "peaking",
              "--plex-delay-filter-frequency-hz", "1200",
              "--plex-delay-filter-q", "1.5",
              "--plex-delay-filter-gain-db", "3",
              "--plex-delay-filter-lfo-enabled", "1",
              "--plex-delay-filter-lfo-type", "triangle",
              "--plex-delay-filter-lfo-rate-hz", "1.5",
              "--plex-delay-filter-mod-frequency-hz", "3500",
              "--plex-delay-envelope-enabled", "1",
              "--plex-delay-envelope-threshold-db", "-60",
              "--plex-delay-envelope-attack-ms", "25",
              "--plex-delay-envelope-release-ms", "80",
              "--plex-delay-ducker-attenuation-db", "3",
              "--plex-delay-ducker-threshold-db", "-24",
              "--plex-delay-ducker-release-ms", "150",
              "--plex-delay-stereo-spread", "1.2",
              "--plex-delay-time-lfo-enabled", "0",
              "--plex-delay-time-lfo-rate-hz", "1",
              "--plex-delay-time-lfo-depth-ms", "0",
              "--plex-delay-time-lfo-tempo-sync", "0",
              "--plex-delay-time-lfo-division", "quarter",
              "--plex-delay-tempo-bpm", "120",
        ]
        baseline_result = subprocess.run(
            [str(executable), "render", str(source), str(baseline_output), *common_options],
            capture_output=True, text=True, check=True,
        )
        modulated_result = subprocess.run(
            [str(executable), "render", str(source), str(modulated_output),
             *common_options,
             "--plex-delay-time-lfo-enabled", "1",
             "--plex-delay-time-lfo-depth-ms", "4",
             "--plex-delay-time-lfo-tempo-sync", "1"],
            capture_output=True, text=True, check=True,
        )
        if ("processors=1" not in baseline_result.stdout or
                "processors=1" not in modulated_result.stdout):
            raise AssertionError("Plex Delay controls did not instantiate one processor")
        baseline = struct.unpack(
            f"<{frame_count}f", baseline_output.read_bytes()[44:])
        rendered = struct.unpack(
            f"<{frame_count}f", modulated_output.read_bytes()[44:])
        if not all(math.isfinite(sample) for sample in rendered):
            raise AssertionError("Plex Delay returned non-finite output")
        dry = [sample / 32768.0 for sample in source_samples]
        if max(abs(a - b) for a, b in zip(dry, rendered, strict=True)) < 0.05:
            raise AssertionError("Plex Delay controls did not change rendered guitar audio")
        time_lfo_difference = math.sqrt(
            sum((a - b) ** 2 for a, b in zip(rendered, baseline, strict=True)) /
            frame_count
        )
        if time_lfo_difference < 1.0e-4:
            raise AssertionError(
                "Plex Delay time LFO tempo-sync options did not change the rendered output"
            )
        print(
            "Plex Delay offline CLI time-LFO Off/On passed: "
            f"tempo-synced 4 ms depth RMS difference {time_lfo_difference:.6f}"
        )


def check_celestial_reverb(executable: Path) -> None:
    sample_rate = 8000
    frame_count = 4096
    source_samples = [
        round(12000 * math.sin(2.0 * math.pi * 220.0 * frame / sample_rate))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-celestial-reverb-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar-tone.wav"
        output = root / "celestial-reverb.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--celestial-reverb", "--celestial-reverb-mix", "0.7",
             "--celestial-reverb-decay-seconds", "2.5",
             "--celestial-reverb-pitch-1-semitones", "12",
             "--celestial-reverb-pitch-2-semitones", "7",
             "--celestial-reverb-pitch-decay-seconds", "2.0",
             "--celestial-reverb-high-cut-hz", "3000",
             "--celestial-reverb-blend", "0.8",
             "--celestial-reverb-spillover", "on"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError("Celestial Reverb controls did not instantiate one processor")
        rendered = struct.unpack(f"<{frame_count}f", output.read_bytes()[44:])
        if not all(math.isfinite(sample) for sample in rendered):
            raise AssertionError("Celestial Reverb returned non-finite output")
        dry = [sample / 32768.0 for sample in source_samples]
        if max(abs(a - b) for a, b in zip(dry, rendered, strict=True)) < 0.02:
            raise AssertionError("Celestial Reverb controls did not change rendered guitar audio")


def check_cloud_reverb(executable: Path) -> None:
    sample_rate = 8000
    frame_count = 4096
    source_samples = [
        round(12000 * math.sin(2.0 * math.pi * 220.0 * frame / sample_rate))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-cloud-reverb-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar-tone.wav"
        output = root / "cloud-reverb.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--cloud-reverb", "--cloud-reverb-mix", "0.7",
             "--cloud-reverb-tone", "0.65",
             "--cloud-reverb-decay-seconds", "7",
             "--cloud-reverb-diffusion", "0.8",
             "--cloud-reverb-high-damp-hz", "3000",
             "--cloud-reverb-low-damp-hz", "120",
             "--cloud-reverb-modulation-rate-hz", "0.7",
             "--cloud-reverb-modulation-depth", "0.3",
             "--cloud-reverb-spillover", "on"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError("Cloud Reverb controls did not instantiate one processor")
        rendered = struct.unpack(f"<{frame_count}f", output.read_bytes()[44:])
        if not all(math.isfinite(sample) for sample in rendered):
            raise AssertionError("Cloud Reverb returned non-finite output")
        dry = [sample / 32768.0 for sample in source_samples]
        if max(abs(a - b) for a, b in zip(dry, rendered, strict=True)) < 0.02:
            raise AssertionError("Cloud Reverb controls did not change rendered guitar audio")


def check_three_stage_distortion(executable: Path) -> None:
    sample_rate = 8000
    frame_count = 4096
    source_samples = [
        round(12000 * math.sin(2.0 * math.pi * 220.0 * frame / sample_rate))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-three-stage-distortion-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar-tone.wav"
        output = root / "three-stage-distortion.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--three-stage-distortion", "--three-stage-distortion-drive", "0.65",
             "--three-stage-distortion-drive-2", "0.72",
             "--three-stage-distortion-bass-db", "2",
             "--three-stage-distortion-mid-db", "-1.5",
             "--three-stage-distortion-treble-db", "1",
             "--three-stage-distortion-bright-1", "on",
             "--three-stage-distortion-bright-2", "on",
             "--three-stage-distortion-level-db", "-3"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError("Three-Stage Distortion did not instantiate one processor")
        rendered = struct.unpack(f"<{frame_count}f", output.read_bytes()[44:])
        if not all(math.isfinite(sample) for sample in rendered):
            raise AssertionError("Three-Stage Distortion returned non-finite output")
        dry = [sample / 32768.0 for sample in source_samples]
        if max(abs(a - b) for a, b in zip(dry, rendered, strict=True)) < 0.02:
            raise AssertionError("Three-Stage Distortion controls did not change rendered guitar audio")


def check_flanger(executable: Path) -> None:
    sample_rate = 8000
    source_samples = [32767] + [0] * 159
    with tempfile.TemporaryDirectory(prefix="tabletfx-flanger-cli-test-") as directory:
        root = Path(directory)
        source = root / "impulse.wav"
        output = root / "flanger.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--flanger-rate-hz", "0.25", "--flanger-delay-ms", "8",
             "--flanger-depth-ms", "0", "--flanger-feedback", "0.5",
             "--flanger-feedback-polarity", "negative", "--flanger-mix", "1",
             "--flanger-right-phase-degrees", "180"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Flanger options did not instantiate one processor: {result.stdout}")
        data = output.read_bytes()
        samples = struct.unpack("<160f", data[44:44 + 160 * 4])
        expected = 32767 / 32768.0
        if abs(samples[64] - expected) > 1.0e-6 or abs(samples[128] + expected * 0.5) > 1.0e-6:
            raise AssertionError(
                f"Flanger CLI should render negative feedback at frames 64/128; got {samples[64]}/{samples[128]}"
            )

        filter_zero = root / "filter-color-zero.wav"
        filter_color = root / "filter-color-high.wav"
        filter_common = [
            "--flanger-mode", "filter", "--flanger-rate-hz", "0.05",
            "--flanger-mix", "1",
        ]
        for destination, color in ((filter_zero, "0"), (filter_color, "0.7")):
            result = subprocess.run(
                [str(executable), "render", str(source), str(destination),
                 *filter_common, "--flanger-color", color],
                capture_output=True, text=True, check=True,
            )
            if "processors=1" not in result.stdout:
                raise AssertionError(f"Flanger Filter mode did not create one processor: {result.stdout}")
        filter_zero_samples = struct.unpack(
            "<160f", filter_zero.read_bytes()[44:44 + 160 * 4]
        )
        filter_color_samples = struct.unpack(
            "<160f", filter_color.read_bytes()[44:44 + 160 * 4]
        )
        color_difference = math.sqrt(sum(
            (left - right) ** 2
            for left, right in zip(filter_zero_samples, filter_color_samples, strict=True)
        ) / len(filter_zero_samples))
        if color_difference < 1e-4:
            raise AssertionError("Flanger Filter Color did not change its rendered output")

        invalid_mode = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid-mode.wav"),
             "--flanger-mode", "adaptive"],
            capture_output=True, text=True, check=False,
        )
        if (invalid_mode.returncode == 0 or
                "Flanger mode must be flanger or filter" not in invalid_mode.stderr):
            raise AssertionError("Flanger accepted an unsupported mode")

        stereo_source = root / "stereo-guitar.wav"
        phase_zero_output = root / "phase-zero.wav"
        phase_opposite_output = root / "phase-opposite.wav"
        stereo_samples = [
            round(12000 * math.sin(2.0 * math.pi * 220.0 * frame / sample_rate))
            for frame in range(4000) for _ in range(2)
        ]
        write_pcm16_channels(stereo_source, sample_rate, 2, stereo_samples)

        def render_phase(output_path: Path, phase_degrees: int) -> tuple[float, ...]:
            subprocess.run(
                [str(executable), "render", str(stereo_source), str(output_path),
                 "--flanger-rate-hz", "1", "--flanger-delay-ms", "4",
                 "--flanger-depth-ms", "2", "--flanger-feedback", "0",
                 "--flanger-mix", "1", "--flanger-right-phase-degrees",
                 str(phase_degrees)],
                capture_output=True, text=True, check=True,
            )
            payload = output_path.read_bytes()[44:]
            return struct.unpack("<" + "f" * (len(payload) // 4), payload)

        phase_zero = render_phase(phase_zero_output, 0)
        phase_opposite = render_phase(phase_opposite_output, 180)
        difference_rms = math.sqrt(sum(
            (left - right) ** 2 for left, right in zip(phase_zero, phase_opposite, strict=True)
        ) / len(phase_zero))
        if difference_rms < 1e-4:
            raise AssertionError(
                f"Flanger right-channel phase option did not change stereo output: RMS {difference_rms}"
            )

        def render_lfo(output_path: Path, waveform: str, high_cut_hz: str) -> tuple[float, ...]:
            subprocess.run(
                [str(executable), "render", str(stereo_source), str(output_path),
                 "--flanger-rate-hz", "4", "--flanger-delay-ms", "3",
                 "--flanger-depth-ms", "1.2", "--flanger-feedback", "0",
                 "--flanger-mix", "1", "--flanger-lfo-waveform", waveform,
                 "--flanger-lfo-high-cut-hz", high_cut_hz],
                capture_output=True, text=True, check=True,
            )
            payload = output_path.read_bytes()[44:]
            return struct.unpack("<" + "f" * (len(payload) // 4), payload)

        sine_lfo = render_lfo(root / "sine-lfo.wav", "sine", "50")
        saw_up = render_lfo(root / "saw-up.wav", "saw-up", "2")
        saw_up_unfiltered = render_lfo(root / "saw-up-unfiltered.wav", "saw-up", "50")
        saw_down = render_lfo(root / "saw-down.wav", "saw-down", "2")
        def rms(left: tuple[float, ...], right: tuple[float, ...]) -> float:
            return math.sqrt(sum(
                (a - b) ** 2 for a, b in zip(left, right, strict=True)
            ) / len(left))
        if (rms(sine_lfo, saw_up) < 1e-4 or
                rms(saw_up, saw_down) < 1e-5 or
                rms(saw_up_unfiltered, saw_up) < 1e-5):
            raise AssertionError("Flanger saw-up/down options or High Cut did not change stereo output")

        random_source = root / "random-flanger-source.wav"
        random_source_samples = [
            round(11000 * math.sin(2.0 * math.pi * 120.0 * frame / sample_rate))
            if channel == 0 else
            round(9000 * math.sin(2.0 * math.pi * 120.0 * frame / sample_rate + 0.37)
                  + 1500 * math.sin(2.0 * math.pi * 240.0 * frame / sample_rate))
            for frame in range(sample_rate) for channel in range(2)
        ]
        write_pcm16_channels(random_source, sample_rate, 2, random_source_samples)

        def render_random_lfo(output_path: Path, *, waveform: str,
                              high_cut_hz: str = "50", phase_degrees: str = "180",
                              quantize_steps: str = "0") -> tuple[float, ...]:
            subprocess.run(
                [str(executable), "render", str(random_source), str(output_path),
                 "--flanger-rate-hz", "4", "--flanger-delay-ms", "3",
                 "--flanger-depth-ms", "1.2", "--flanger-feedback", "0",
                 "--flanger-mix", "1", "--flanger-lfo-waveform", waveform,
                 "--flanger-lfo-high-cut-hz", high_cut_hz,
                 "--flanger-right-phase-degrees", phase_degrees,
                 "--flanger-lfo-quantize-steps", quantize_steps],
                capture_output=True, text=True, check=True,
            )
            payload = output_path.read_bytes()[44:]
            return struct.unpack("<" + "f" * (len(payload) // 4), payload)

        random_sine = render_random_lfo(root / "random-sine.wav", waveform="sine")
        random_unfiltered = render_random_lfo(root / "random-unfiltered.wav", waveform="random")
        random_high_cut = render_random_lfo(
            root / "random-high-cut.wav", waveform="random", high_cut_hz="2")
        random_phase_zero = render_random_lfo(
            root / "random-phase-zero.wav", waveform="random", phase_degrees="0")
        random_quantized = render_random_lfo(
            root / "random-quantized.wav", waveform="random", quantize_steps="8")
        random_repeat = render_random_lfo(root / "random-repeat.wav", waveform="random")
        if (rms(random_sine, random_unfiltered) < 1e-4 or
                rms(random_unfiltered, random_high_cut) < 1e-5 or
                random_unfiltered != random_phase_zero or
                random_unfiltered != random_quantized or
                random_unfiltered != random_repeat):
            raise AssertionError(
                "Random Flanger LFO must differ from Sine, respond to High Cut, "
                "ignore phase/Quantize, and repeat deterministically"
            )

        def render_tempo(output_path: Path, *, sync: bool, bpm: int,
                         division: str = "quarter") -> tuple[float, ...]:
            subprocess.run(
                [str(executable), "render", str(stereo_source), str(output_path),
                 "--flanger-rate-hz", "2" if not sync else "0.25",
                 "--flanger-tempo-sync", "on" if sync else "off",
                 "--flanger-tempo-bpm", str(bpm),
                 "--flanger-tap-division", division,
                 "--flanger-delay-ms", "4", "--flanger-depth-ms", "2",
                 "--flanger-feedback", "0", "--flanger-mix", "1"],
                capture_output=True, text=True, check=True,
            )
            payload = output_path.read_bytes()[44:]
            return struct.unpack("<" + "f" * (len(payload) // 4), payload)

        free_two_hz = render_tempo(root / "free-two-hz.wav", sync=False, bpm=120)
        quarter_120 = render_tempo(root / "quarter-120.wav", sync=True, bpm=120)
        quarter_60 = render_tempo(root / "quarter-60.wav", sync=True, bpm=60)
        matching_error = max(abs(a - b) for a, b in
                             zip(free_two_hz, quarter_120, strict=True))
        tempo_change_rms = math.sqrt(sum(
            (a - b) ** 2 for a, b in zip(quarter_60, quarter_120, strict=True)
        ) / len(quarter_120))
        if matching_error > 1e-7 or tempo_change_rms < 1e-4:
            raise AssertionError(
                f"Flanger Tap Division tempo sync is inconsistent: same-rate max {matching_error}, "
                f"tempo-change RMS {tempo_change_rms}"
            )

        missing_sync_value = subprocess.run(
            [str(executable), "render", str(stereo_source), str(root / "missing-sync-value.wav"),
             "--flanger-tempo-sync"],
            capture_output=True, text=True, check=False,
        )
        if (missing_sync_value.returncode == 0 or
                "Missing value for --flanger-tempo-sync" not in missing_sync_value.stderr):
            raise AssertionError("Flanger tempo-sync accepted a missing on/off value")

        invalid_division = subprocess.run(
            [str(executable), "render", str(stereo_source), str(root / "bad-division.wav"),
             "--flanger-tap-division", "not-a-division"],
            capture_output=True, text=True, check=False,
        )
        if (invalid_division.returncode == 0 or
                "Unsupported delay division" not in invalid_division.stderr):
            raise AssertionError("Flanger accepted an invalid Tap Division")


def check_manual_thru_zero_flanger(executable: Path) -> None:
    sample_rate = 8000
    source_samples = [32767] + [0] * 95
    shared_options = [
        "--manual-thru-zero-flanger-minimum-time-ms", "2",
        "--manual-thru-zero-flanger-maximum-time-ms", "6",
        "--manual-thru-zero-flanger-dry-delay-position", "0.5",
        "--manual-thru-zero-flanger-feedback-percent", "0",
        "--manual-thru-zero-flanger-mix", "0.5",
        "--manual-thru-zero-flanger-smoothing-ms", "0",
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-manual-tzf-cli-test-") as directory:
        root = Path(directory)
        source = root / "impulse.wav"
        write_pcm16(source, sample_rate, source_samples)

        def render(label: str, options: list[str]) -> tuple[float, ...]:
            output = root / f"{label}.wav"
            result = subprocess.run(
                [str(executable), "render", str(source), str(output), *options],
                capture_output=True, text=True, check=True,
            )
            if "processors=1" not in result.stdout:
                raise AssertionError(
                    f"Manual through-zero flanger options did not add one processor: {result.stdout}"
                )
            data = output.read_bytes()
            return struct.unpack("<96f", data[44:44 + 96 * 4])

        wet_leads = render("wet-leads", [
            "--manual-thru-zero-flanger", *shared_options,
            "--manual-thru-zero-flanger-manual", "0",
            "--manual-thru-zero-flanger-phase-reverse", "both",
        ])
        expected = 32767 / 32768.0
        if abs(wet_leads[16] + expected * 0.5) > 1.0e-6 or \
                abs(wet_leads[32] - expected * 0.5) > 1.0e-6:
            raise AssertionError(
                "Manual through-zero CLI should expose wet-before-dry taps at frames 16/32; "
                f"got {wet_leads[16]}/{wet_leads[32]}"
            )

        wet_trails = render("wet-trails", [
            *shared_options,
            "--manual-thru-zero-flanger-manual", "10",
            "--manual-thru-zero-flanger-phase-reverse", "both",
        ])
        if abs(wet_trails[32] - expected * 0.5) > 1.0e-6 or \
                abs(wet_trails[48] + expected * 0.5) > 1.0e-6:
            raise AssertionError(
                "Manual through-zero CLI should expose dry-before-wet taps at frames 32/48; "
                f"got {wet_trails[32]}/{wet_trails[48]}"
            )

        cancelled = render("cancelled", [
            *shared_options,
            "--manual-thru-zero-flanger-manual", "5",
            "--manual-thru-zero-flanger-phase-reverse", "both",
        ])
        reinforced = render("reinforced", [
            *shared_options,
            "--manual-thru-zero-flanger-manual", "5",
            "--manual-thru-zero-flanger-phase-reverse", "none",
        ])
        if abs(cancelled[32]) > 1.0e-6 or abs(reinforced[32] - expected) > 1.0e-6:
            raise AssertionError(
                "Manual through-zero CLI phase reversal should cancel or reinforce matched taps; "
                f"got {cancelled[32]}/{reinforced[32]}"
            )

        auto = render("auto", [
            *shared_options,
            "--manual-thru-zero-flanger-mode", "auto",
            "--manual-thru-zero-flanger-lfo-rate-hz", "0.05",
            "--manual-thru-zero-flanger-lfo-depth", "10",
            "--manual-thru-zero-flanger-lfo-waveform", "triangle",
            "--manual-thru-zero-flanger-lfo-phase-degrees", "0",
            "--manual-thru-zero-flanger-phase-reverse", "both",
        ])
        if abs(auto[16] + expected * 0.5) > 0.005 or \
                abs(auto[32] - expected * 0.5) > 1.0e-6:
            raise AssertionError(
                "Auto through-zero CLI should sweep wet before the delayed dry tap; "
                f"got {auto[16]}/{auto[32]}"
            )

        tempo_synced = render("tempo-synced-quarter", [
            *shared_options,
            "--manual-thru-zero-flanger-mode", "auto",
            "--manual-thru-zero-flanger-lfo-rate-hz", "0.25",
            "--manual-thru-zero-flanger-tempo-sync", "on",
            "--manual-thru-zero-flanger-tempo-bpm", "120",
            "--manual-thru-zero-flanger-tap-division", "quarter",
        ])
        free_two_hz = render("free-2hz", [
            *shared_options,
            "--manual-thru-zero-flanger-mode", "auto",
            "--manual-thru-zero-flanger-lfo-rate-hz", "2",
            "--manual-thru-zero-flanger-tempo-sync", "off",
            "--manual-thru-zero-flanger-tempo-bpm", "120",
            "--manual-thru-zero-flanger-tap-division", "quarter",
        ])
        tempo_difference = max(
            abs(left - right) for left, right in zip(tempo_synced, free_two_hz)
        )
        if tempo_difference > 1.0e-6:
            raise AssertionError(
                "120 BPM quarter-note sync must match the free 2 Hz LFO; "
                f"maximum difference was {tempo_difference}"
            )

        normal = render("normal", [
            *shared_options,
            "--manual-thru-zero-flanger-mode", "off",
            "--manual-thru-zero-flanger-phase-reverse", "both",
        ])
        if abs(normal[0] - expected * 0.5) > 1.0e-6 or \
                abs(normal[16]) > 1.0e-6:
            raise AssertionError(
                "Off through-zero CLI should keep the dry path immediate; "
                f"got {normal[0]}/{normal[16]}"
            )

        invalid_phase = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid.wav"),
             "--manual-thru-zero-flanger-phase-reverse", "diagonal"],
            capture_output=True, text=True, check=False,
        )
        if invalid_phase.returncode == 0 or "phase reverse must be" not in invalid_phase.stderr:
            raise AssertionError(
                "Manual through-zero CLI accepted an invalid phase-reverse mode"
            )

        invalid_mode = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid-mode.wav"),
             "--manual-thru-zero-flanger-mode", "adaptive"],
            capture_output=True, text=True, check=False,
        )
        if invalid_mode.returncode == 0 or "mode must be off, auto, or manual" not in invalid_mode.stderr:
            raise AssertionError("Manual through-zero CLI accepted an invalid mode")

        invalid_sync = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid-sync.wav"),
             "--manual-thru-zero-flanger-tempo-sync", "sometimes"],
            capture_output=True, text=True, check=False,
        )
        if invalid_sync.returncode == 0 or "tempo sync must be on or off" not in invalid_sync.stderr:
            raise AssertionError("Manual through-zero CLI accepted an invalid tempo-sync mode")


def check_delay_time_modes(executable: Path) -> None:
    sample_rate = 8000
    source_samples = [32767] + [0] * 2049
    with tempfile.TemporaryDirectory(prefix="tabletfx-delay-cli-test-") as directory:
        root = Path(directory)
        source = root / "impulse.wav"
        write_pcm16(source, sample_rate, source_samples)
        cases = (
            ("free", ["--delay-ms", "8"], 64),
            ("tempo", ["--delay-sync-bpm", "120", "--delay-division", "eighth"], 2000),
        )
        for label, time_args, expected_frame in cases:
            output = root / f"{label}.wav"
            result = subprocess.run(
                [str(executable), "render", str(source), str(output), *time_args,
                 "--delay-feedback", "0", "--delay-mix", "1"],
                capture_output=True, text=True, check=True,
            )
            if "processors=1" not in result.stdout:
                raise AssertionError(f"{label} delay option did not instantiate one processor: {result.stdout}")
            data = output.read_bytes()
            samples = struct.unpack("<2050f", data[44:44 + 2050 * 4])
            expected = 32767 / 32768.0
            if abs(samples[0]) > 1.0e-7 or abs(samples[expected_frame] - expected) > 1.0e-6:
                raise AssertionError(
                    f"{label} delay impulse should appear at frame {expected_frame}; got {samples[expected_frame]}"
                )

        slapback_output = root / "slapback.wav"
        result = subprocess.run(
            [str(executable), "render", str(source), str(slapback_output),
             "--delay-preset", "slapback"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"slapback preset did not instantiate one processor: {result.stdout}")
        data = slapback_output.read_bytes()
        samples = struct.unpack("<2050f", data[44:44 + 2050 * 4])
        input_peak = 32767 / 32768.0
        expected = (input_peak * 0.75, input_peak * 0.25, input_peak * 0.03)
        actual = (samples[0], samples[880], samples[1760])
        if any(abs(got - want) > 1.0e-6 for got, want in zip(actual, expected)):
            raise AssertionError(
                "slapback preset should use 110 ms, 12% feedback, and 25% wet; "
                f"got dry/first echo/second echo {actual}, expected {expected}"
            )


def check_bbd_style_delay(executable: Path) -> None:
    sample_rate = 48000
    source_samples = [0] * 700
    source_samples[480] = 32767
    with tempfile.TemporaryDirectory(prefix="tabletfx-bbd-delay-cli-test-") as directory:
        root = Path(directory)
        source = root / "warmed-impulse.wav"
        output = root / "bbd-delay.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--delay-preset", "bbd", "--delay-ms", "1",
             "--delay-feedback", "0", "--delay-mix", "1", "--delay-bbd"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"BBD-style delay did not instantiate one processor: {result.stdout}")
        data = output.read_bytes()
        samples = struct.unpack("<700f", data[44:44 + 700 * 4])
        first_echo = samples[528]
        next_echo_sample = samples[529]
        if abs(samples[527]) > 1.0e-7:
            raise AssertionError("BBD-style delay moved its first echo before the selected delay time")
        if not 0.40 < first_echo < 0.46:
            raise AssertionError(f"BBD-style first echo was not bandwidth-limited: {first_echo}")
        if not 0.20 < next_echo_sample < first_echo:
            raise AssertionError("BBD-style first echo did not have a decaying filtered tail")
        if not all(math.isfinite(sample) for sample in samples):
            raise AssertionError("BBD-style delay produced a non-finite sample")


def check_tape_echo_delay(executable: Path) -> None:
    sample_rate = 48000
    source_samples = [0] * 700
    source_samples[480] = 32767
    with tempfile.TemporaryDirectory(prefix="tabletfx-tape-delay-cli-test-") as directory:
        root = Path(directory)
        source = root / "warmed-impulse.wav"
        output = root / "tape-delay.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--delay-preset", "tape", "--delay-ms", "1",
             "--delay-feedback", "0", "--delay-mix", "1", "--delay-tape",
             "--delay-tape-saturation", "0.45", "--delay-tape-wow-depth-ms", "0",
             "--delay-tape-flutter-depth-ms", "0"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Tape delay did not instantiate one processor: {result.stdout}")
        data = output.read_bytes()
        samples = struct.unpack("<700f", data[44:44 + 700 * 4])
        if abs(samples[527]) > 1.0e-7:
            raise AssertionError("Tape delay moved its first echo before the selected delay time")
        if not 0.76 < samples[528] < 0.79:
            raise AssertionError(f"Tape saturation control produced an unexpected echo: {samples[528]}")
        if not all(math.isfinite(sample) for sample in samples):
            raise AssertionError("Tape delay produced a non-finite sample")


def check_ping_pong_delay(executable: Path) -> None:
    sample_rate = 8000
    frames = 80
    source_samples = [32767, 0] + [0] * (frames * 2 - 2)
    with tempfile.TemporaryDirectory(prefix="tabletfx-ping-pong-cli-test-") as directory:
        root = Path(directory)
        source = root / "stereo-impulse.wav"
        output = root / "stereo-ping-pong.wav"
        write_pcm16_channels(source, sample_rate, 2, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output), "--delay-ms", "4",
             "--delay-ping-pong", "--delay-feedback", "0.5", "--delay-mix", "1"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"ping-pong CLI did not instantiate one delay: {result.stdout}")
        data = output.read_bytes()
        samples = struct.unpack("<" + "f" * (frames * 2), data[44:44 + frames * 8])
        peak = 32767 / 32768.0
        expected = ((0, 0.0), (32 * 2 + 1, peak), (64 * 2, peak * 0.5))
        for index, value in expected:
            if abs(samples[index] - value) > 1.0e-6:
                raise AssertionError(
                    f"ping-pong echo mismatch at interleaved sample {index}: "
                    f"got {samples[index]}, expected {value}"
                )
        if abs(samples[32 * 2]) > 1.0e-7 or abs(samples[64 * 2 + 1]) > 1.0e-7:
            raise AssertionError("ping-pong echoes did not alternate between stereo channels")


def check_independent_dual_delay(executable: Path) -> None:
    sample_rate = 8000
    frames = 110
    source_samples = [0] * (frames * 2)
    source_samples[0] = 32767
    source_samples[3] = 16384
    with tempfile.TemporaryDirectory(prefix="tabletfx-dual-delay-cli-test-") as directory:
        root = Path(directory)
        source = root / "stereo-impulses.wav"
        output = root / "dual-delay.wav"
        write_pcm16_channels(source, sample_rate, 2, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--delay-dual-a-ms", "4", "--delay-dual-a-feedback", "0.5",
             "--delay-dual-a-mix", "1", "--delay-dual-b-ms", "6",
             "--delay-dual-b-feedback", "0.25", "--delay-dual-b-mix", "1"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"dual delay CLI did not instantiate one delay: {result.stdout}")
        data = output.read_bytes()
        samples = struct.unpack("<" + "f" * (frames * 2), data[44:44 + frames * 8])
        peak = 32767 / 32768.0
        expected = (
            (32 * 2, peak),
            (49 * 2 + 1, 0.5),
            (64 * 2, peak * 0.5),
            (97 * 2 + 1, 0.125),
        )
        for index, value in expected:
            if abs(samples[index] - value) > 1.0e-6:
                raise AssertionError(
                    f"independent dual delay mismatch at sample {index}: "
                    f"got {samples[index]}, expected {value}"
                )
        if abs(samples[32 * 2 + 1]) > 1.0e-7 or abs(samples[49 * 2]) > 1.0e-7:
            raise AssertionError("independent dual delay leaked echoes between channels")


def check_multitap_delay(executable: Path) -> None:
    sample_rate = 8000
    frames = 96
    source_samples = [0] * (frames * 2)
    source_samples[0] = 32767
    with tempfile.TemporaryDirectory(prefix="tabletfx-multitap-delay-cli-test-") as directory:
        root = Path(directory)
        source = root / "stereo-impulse.wav"
        output = root / "multitap-delay.wav"
        write_pcm16_channels(source, sample_rate, 2, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--delay-feedback", "0", "--delay-mix", "1",
             "--delay-tap", "4", "1", "-1",
             "--delay-tap", "6", "0.5", "1",
             "--delay-tap", "8", "0", "0",
             "--delay-tap", "10", "0", "0", "--delay-multitap"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"multi-tap delay CLI did not instantiate one delay: {result.stdout}")
        data = output.read_bytes()
        samples = struct.unpack("<" + "f" * (frames * 2), data[44:44 + frames * 8])
        peak = 32767 / 32768.0
        if abs(samples[32 * 2] - peak * 0.5) > 1.0e-6 or abs(samples[32 * 2 + 1]) > 1.0e-7:
            raise AssertionError("hard-left first tap has the wrong time, level, or pan")
        if abs(samples[48 * 2]) > 1.0e-7 or abs(samples[48 * 2 + 1] - peak * 0.25) > 1.0e-6:
            raise AssertionError("hard-right second tap has the wrong time, level, or pan")


def check_multi_delay_echo_drive(executable: Path) -> None:
    sample_rate = 8000
    frame_count = 8000
    source_samples = [
        round(16000 * math.sin(2.0 * math.pi * 440.0 * frame / sample_rate))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-multi-delay-echo-drive-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar-tone.wav"
        write_pcm16(source, sample_rate, source_samples)

        def render(path: Path, enabled: str, drive_db: str = "24") -> tuple[float, ...]:
            result = subprocess.run(
                [str(executable), "render", str(source), str(path),
                 "--multi-delay", "--multi-delay-echo-drive", enabled,
                 "--multi-delay-echo-drive-db", drive_db],
                capture_output=True, text=True, check=False,
            )
            if result.returncode != 0:
                raise AssertionError(
                    f"Multi-Delay Echo Drive CLI render failed: {result.stderr}"
                )
            if "processors=1" not in result.stdout:
                raise AssertionError(
                    f"Multi-Delay Echo Drive did not instantiate one stage: {result.stdout}"
                )
            data = path.read_bytes()
            return struct.unpack("<" + "f" * frame_count, data[44:])

        off = render(root / "echo-drive-off.wav", "off")
        on = render(root / "echo-drive-on.wav", "on")
        if abs(off[0] - on[0]) > 1e-7:
            raise AssertionError("Echo Drive changed the immediate dry sample")
        difference_squares = sum((actual - reference) ** 2
                                 for actual, reference in zip(on, off, strict=True))
        difference_rms = math.sqrt(difference_squares / frame_count)
        if difference_rms < 1e-5 or max(abs(sample) for sample in on) < 0.05:
            raise AssertionError(
                f"Echo Drive did not affect audible rendered repeats: RMS difference {difference_rms}"
            )

        invalid = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid.wav"),
             "--multi-delay-echo-drive-db", "24.1"],
            capture_output=True, text=True, check=False,
        )
        if invalid.returncode == 0 or "0..24" not in invalid.stderr:
            raise AssertionError("Multi-Delay Echo Drive CLI accepted an amount above 24 dB")


def check_multi_delay_kill_dry(executable: Path) -> None:
    sample_rate = 8000
    frame_count = 8000
    source_samples = [
        round(16000 * math.sin(2.0 * math.pi * 440.0 * frame / sample_rate))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-multi-delay-kill-dry-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar-tone.wav"
        write_pcm16(source, sample_rate, source_samples)

        def render(path: Path, enabled: str) -> tuple[float, ...]:
            result = subprocess.run(
                [str(executable), "render", str(source), str(path),
                 "--multi-delay", "--multi-delay-kill-dry", enabled],
                capture_output=True, text=True, check=False,
            )
            if result.returncode != 0:
                raise AssertionError(
                    f"Multi-Delay Kill Dry CLI render failed: {result.stderr}"
                )
            if "processors=1" not in result.stdout:
                raise AssertionError(
                    f"Multi-Delay Kill Dry did not instantiate one stage: {result.stdout}"
                )
            data = path.read_bytes()
            return struct.unpack("<" + "f" * frame_count, data[44:])

        off = render(root / "kill-dry-off.wav", "off")
        on = render(root / "kill-dry-on.wav", "on")
        before_first_echo = range(1000, 1900)
        dry_rms = math.sqrt(sum(off[index] ** 2 for index in before_first_echo) /
                            len(before_first_echo))
        wet_only_pre_echo_rms = math.sqrt(
            sum(on[index] ** 2 for index in before_first_echo) /
            len(before_first_echo)
        )
        wet_after_echo = range(2200, 3000)
        wet_only_echo_rms = math.sqrt(
            sum(on[index] ** 2 for index in wet_after_echo) / len(wet_after_echo)
        )
        if dry_rms < 0.05 or wet_only_pre_echo_rms > 1e-7 or wet_only_echo_rms < 1e-4:
            raise AssertionError(
                "Kill Dry must suppress the direct path before the first echo "
                f"and retain wet echoes (dry={dry_rms}, pre-echo={wet_only_pre_echo_rms}, "
                f"echo={wet_only_echo_rms})"
            )

        invalid = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid.wav"),
             "--multi-delay-kill-dry", "maybe"],
            capture_output=True, text=True, check=False,
        )
        if invalid.returncode == 0 or "must be on or off" not in invalid.stderr:
            raise AssertionError("Multi-Delay Kill Dry CLI accepted an invalid value")


def check_tape_heads_delay(executable: Path) -> None:
    sample_rate = 8000
    frames = 40
    source_samples = [0] * (frames * 2)
    source_samples[0] = 32767
    with tempfile.TemporaryDirectory(prefix="tabletfx-tape-heads-cli-test-") as directory:
        root = Path(directory)
        source = root / "stereo-impulse.wav"
        output = root / "tape-heads.wav"
        write_pcm16_channels(source, sample_rate, 2, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--delay-head-spacing-ms", "1", "--delay-heads", "1,2",
             "--delay-feedback", "0", "--delay-mix", "1"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"tape-head delay CLI did not instantiate one delay: {result.stdout}")
        data = output.read_bytes()
        samples = struct.unpack("<" + "f" * (frames * 2), data[44:44 + frames * 8])
        if abs(samples[8 * 2]) <= abs(samples[8 * 2 + 1]):
            raise AssertionError("first tape head was not placed left of the second channel")
        if abs(samples[16 * 2]) >= abs(samples[16 * 2 + 1]):
            raise AssertionError("second tape head was not placed right of the first channel")
        if any(abs(sample) > 1.0e-7 for sample in samples[24 * 2:]):
            raise AssertionError("unselected third/fourth tape heads produced echoes")


def check_phaser(executable: Path) -> None:
    sample_rate = 48000
    source_samples = [32767] + [0] * 1023
    with tempfile.TemporaryDirectory(prefix="tabletfx-phaser-cli-test-") as directory:
        root = Path(directory)
        source = root / "impulse.wav"
        output = root / "phaser.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--phaser-rate-hz", "0.5", "--phaser-min-hz", "250",
             "--phaser-max-hz", "1600", "--phaser-feedback", "0.2",
             "--phaser-stages", "8", "--phaser-mix", "0.5"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Phaser options did not instantiate one processor: {result.stdout}")
        data = output.read_bytes()
        samples = struct.unpack("<1024f", data[44:44 + 1024 * 4])
        if not all(math.isfinite(sample) for sample in samples):
            raise AssertionError("Phaser CLI produced a non-finite sample")
        if not 0.1 < samples[0] < 0.99:
            raise AssertionError(f"Phaser CLI did not apply the selected wet chain: {samples[0]}")

        guitar_source = root / "guitar.wav"
        frame_count = 48000
        write_pcm16(
            guitar_source, sample_rate,
            [round(10000 * math.sin(2.0 * math.pi * 440.0 * frame / sample_rate))
             for frame in range(frame_count)],
        )

        def render_tempo(path: Path, *, sync: bool, bpm: int) -> tuple[float, ...]:
            options = ["--phaser-rate-hz", "2" if not sync else "0.5",
                       "--phaser-min-hz", "250", "--phaser-max-hz", "1600",
                       "--phaser-feedback", "0", "--phaser-stages", "4",
                       "--phaser-mix", "1", "--phaser-tempo-sync",
                       "on" if sync else "off", "--phaser-tempo-bpm", str(bpm),
                       "--phaser-tap-division", "quarter"]
            subprocess.run([str(executable), "render", str(guitar_source), str(path),
                            *options], capture_output=True, text=True, check=True)
            data = path.read_bytes()
            return struct.unpack("<" + "f" * frame_count,
                                 data[44:44 + frame_count * 4])

        free_two_hz = render_tempo(root / "phaser-free.wav", sync=False, bpm=120)
        quarter_120 = render_tempo(root / "phaser-quarter-120.wav", sync=True, bpm=120)
        quarter_60 = render_tempo(root / "phaser-quarter-60.wav", sync=True, bpm=60)
        same_rate_error = max(abs(a - b) for a, b in
                              zip(free_two_hz, quarter_120, strict=True))
        tempo_change_rms = math.sqrt(sum(
            (a - b) ** 2 for a, b in zip(quarter_60, quarter_120, strict=True)
        ) / frame_count)
        if same_rate_error > 1.0e-7 or tempo_change_rms < 1.0e-4:
            raise AssertionError(
                f"Phaser Tap Division mapping failed: same-rate max {same_rate_error}, "
                f"tempo-change RMS {tempo_change_rms}"
            )

        missing_sync_value = subprocess.run(
            [str(executable), "render", str(source), str(root / "missing-sync.wav"),
             "--phaser-tempo-sync"], capture_output=True, text=True, check=False,
        )
        if (missing_sync_value.returncode == 0 or
                "Missing value for --phaser-tempo-sync" not in missing_sync_value.stderr):
            raise AssertionError("Phaser tempo-sync accepted a missing on/off value")

        invalid_division = subprocess.run(
            [str(executable), "render", str(source), str(root / "bad-division.wav"),
             "--phaser-tap-division", "not-a-division"],
            capture_output=True, text=True, check=False,
        )
        if (invalid_division.returncode == 0 or
                "Unsupported delay division" not in invalid_division.stderr):
            raise AssertionError("Phaser accepted an invalid Tap Division")


def check_tremolo_lfo_clip(executable: Path) -> None:
    sample_rate = 48000
    frame_count = sample_rate
    source_samples = [16384] * frame_count
    with tempfile.TemporaryDirectory(prefix="tabletfx-tremolo-lfo-clip-test-") as directory:
        root = Path(directory)
        source = root / "constant.wav"
        write_pcm16(source, sample_rate, source_samples)

        def render(clip_percent: int) -> tuple[float, ...]:
            output = root / f"clip-{clip_percent}.wav"
            result = subprocess.run(
                [str(executable), "render", str(source), str(output),
                 "--tremolo-rate-hz", "1", "--tremolo-depth", "1",
                 "--tremolo-waveform", "sine", "--tremolo-sync", "off",
                 "--tremolo-lfo-clip-percent", str(clip_percent)],
                capture_output=True, text=True, check=True,
            )
            if "processors=1" not in result.stdout:
                raise AssertionError("Tremolo LFO Clip CLI did not instantiate one processor")
            data = output.read_bytes()
            return struct.unpack("<" + "f" * frame_count,
                                 data[44:44 + frame_count * 4])

        untouched = render(0)
        clipped = render(100)
        if (clipped[6000] <= untouched[6000] + 0.05 or
                clipped[30000] >= untouched[30000] - 0.05):
            raise AssertionError(
                "Tremolo LFO Clip should flatten both sine peaks while zero preserves the old curve"
            )


def check_tremolo_duty_cycle(executable: Path) -> None:
    sample_rate = 48000
    frame_count = sample_rate
    source_samples = [16384] * frame_count
    with tempfile.TemporaryDirectory(prefix="tabletfx-tremolo-duty-test-") as directory:
        root = Path(directory)
        source = root / "constant.wav"
        write_pcm16(source, sample_rate, source_samples)

        def render(duty_percent: int) -> tuple[float, ...]:
            output = root / f"duty-{duty_percent}.wav"
            result = subprocess.run(
                [str(executable), "render", str(source), str(output),
                 "--tremolo-rate-hz", "1", "--tremolo-depth", "1",
                 "--tremolo-waveform", "square", "--tremolo-sync", "off",
                 "--tremolo-duty-cycle-percent", str(duty_percent)],
                capture_output=True, text=True, check=True,
            )
            if "processors=1" not in result.stdout:
                raise AssertionError("Tremolo Duty Cycle CLI did not instantiate one processor")
            data = output.read_bytes()
            return struct.unpack("<" + "f" * frame_count,
                                 data[44:44 + frame_count * 4])

        neutral = render(50)
        skewed = render(20)
        if (abs(neutral[12000] - 0.5) > 1e-5 or
                abs(skewed[12000]) > 1e-5):
            raise AssertionError(
                "Square Duty Cycle should match the expected same-frame on/off values; "
                f"neutral[12000]={neutral[12000]} skewed[12000]={skewed[12000]} "
            )


def check_vibrato(executable: Path) -> None:
    sample_rate = 48000
    source_samples = [32767] + [0] * 1023
    with tempfile.TemporaryDirectory(prefix="tabletfx-vibrato-cli-test-") as directory:
        root = Path(directory)
        source = root / "impulse.wav"
        output = root / "vibrato.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--vibrato-rate-hz", "5", "--vibrato-depth-ms", "0",
             "--vibrato-mix", "1"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Vibrato options did not instantiate one processor: {result.stdout}")
        data = output.read_bytes()
        samples = struct.unpack("<1024f", data[44:44 + 1024 * 4])
        expected = 32767 / 32768.0
        if any(abs(sample) > 1.0e-7 for sample in samples[:96]) or \
                abs(samples[96] - expected) > 1.0e-5:
            raise AssertionError(
                f"Vibrato CLI should output its center-delay impulse at frame 96; got {samples[96]}"
            )


def check_compressor(executable: Path) -> None:
    sample_rate = 48000
    input_samples = [16384] * sample_rate
    with tempfile.TemporaryDirectory(prefix="tabletfx-compressor-test-") as directory:
        root = Path(directory)
        source = root / "input.wav"
        output = root / "output.wav"
        write_pcm16(source, sample_rate, input_samples)
        result = subprocess.run(
            [
                str(executable), "render", str(source), str(output),
                "--compressor-threshold-db", "-24",
                "--compressor-ratio", "4",
                "--compressor-knee-db", "0",
                "--compressor-attack-ms", "0.1",
                "--compressor-release-ms", "50",
                "--eq-band2-frequency-hz", "1000",
                "--eq-band2-gain-db", "3",
                "--eq-band2-q", "0.7",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        if "processors=2" not in result.stdout:
            raise AssertionError(f"Compressor chain was not constructed: {result.stdout}")
        data = output.read_bytes()
        values = struct.unpack("<" + "f" * sample_rate, data[44:])
        input_level_db = 20.0 * math.log10(0.5)
        expected_level_db = -24.0 + (input_level_db + 24.0) / 4.0
        expected_sample = 10.0 ** (expected_level_db / 20.0)
        if not math.isfinite(values[-1]) or abs(values[-1] - expected_sample) > 2.0e-3:
            raise AssertionError(
                f"Compressor output expected {expected_sample}, got {values[-1]}"
            )
        if not abs(values[-1]) < 0.5:
            raise AssertionError("Compressor did not reduce a signal above threshold")


def check_new_effect_modules(executable: Path) -> None:
    sample_rate = 48000
    frame_count = 4096
    cases = (
        ("optical compressor", 440.0, [
            "--optical-compressor", "--optical-compressor-threshold-db", "-30",
            "--optical-compressor-ratio", "4", "--optical-compressor-knee-db", "0",
        ]),
        ("FET compressor", 440.0, [
            "--fet-compressor", "--fet-compressor-threshold-db", "-30",
            "--fet-compressor-ratio", "8", "--fet-compressor-knee-db", "0",
        ]),
        ("guitar graphic EQ with outer shelves", 800.0, [
            "--guitar-graphic-eq", "--guitar-eq-layout", "ten",
            "--guitar-eq-q-mode", "variable",
            "--guitar-eq-outer-bands", "shelf",
            "--guitar-eq-master-q", "1.5",
            "--guitar-eq-band1-gain-db", "3",
            "--guitar-eq-band4-gain-db", "6",
            "--guitar-eq-band8-gain-db", "-3",
            "--guitar-eq-band10-gain-db", "2",
        ]),
        ("bass graphic EQ", 160.0, [
            "--bass-graphic-eq", "--bass-eq-layout", "seven",
            "--bass-eq-band3-gain-db", "6",
        ]),
        ("shelf/tilt EQ", 1000.0, [
            "--shelf-tilt-eq", "--shelf-tilt-mode", "tilt",
            "--shelf-tilt-frequency-hz", "1000", "--shelf-tilt-gain-db", "6",
        ]),
        ("Tone Tilt fixed 1 kHz pivot", 1000.0, [
            "--shelf-tilt-eq", "--shelf-tilt-mode", "tone-tilt",
            "--shelf-tilt-frequency-hz", "2500", "--shelf-tilt-gain-db", "6",
        ]),
        ("Tone Tilt high-frequency boost", 4000.0, [
            "--shelf-tilt-eq", "--shelf-tilt-mode", "tone-tilt",
            "--shelf-tilt-frequency-hz", "2500", "--shelf-tilt-gain-db", "6",
        ]),
    )
    with tempfile.TemporaryDirectory(prefix="tabletfx-new-effects-cli-test-") as directory:
        root = Path(directory)
        source = root / "tone.wav"
        source_samples = [
            round(12000 * math.sin(2.0 * math.pi * 440.0 * frame / sample_rate))
            for frame in range(frame_count)
        ]
        write_pcm16(source, sample_rate, source_samples)
        for index, (label, frequency, options) in enumerate(cases):
            source_samples = [
                round(12000 * math.sin(2.0 * math.pi * frequency * frame / sample_rate))
                for frame in range(frame_count)
            ]
            write_pcm16(source, sample_rate, source_samples)
            output = root / f"effect-{index}.wav"
            result = subprocess.run(
                [str(executable), "render", str(source), str(output), *options],
                capture_output=True, text=True, check=True,
            )
            if "processors=1" not in result.stdout:
                raise AssertionError(f"{label} CLI did not instantiate one processor: {result.stdout}")
            data = output.read_bytes()
            values = struct.unpack("<" + "f" * frame_count, data[44:])
            reference = [sample / 32768.0 for sample in source_samples]
            if not all(math.isfinite(value) for value in values):
                raise AssertionError(f"{label} CLI produced a non-finite sample")
            if label.startswith("Tone Tilt"):
                output_rms = math.sqrt(sum(value * value for value in values) / len(values))
                reference_rms = math.sqrt(
                    sum(value * value for value in reference) / len(reference)
                )
                if label == "Tone Tilt fixed 1 kHz pivot" and abs(
                    output_rms - reference_rms
                ) > 0.01:
                    raise AssertionError(
                        "Tone Tilt CLI did not retain its fixed 1 kHz pivot"
                    )
                if label == "Tone Tilt high-frequency boost" and not (
                    output_rms > reference_rms * 1.2
                ):
                    raise AssertionError(
                        "Tone Tilt CLI did not boost above its 1 kHz pivot"
                    )
            if max(abs(actual - expected) for actual, expected in zip(values, reference, strict=True)) < 1.0e-5:
                raise AssertionError(f"{label} CLI did not affect its input tone")

        invalid_output = root / "invalid-layout.wav"
        invalid = subprocess.run(
            [str(executable), "render", str(source), str(invalid_output),
             "--guitar-graphic-eq", "--guitar-eq-layout", "five",
             "--guitar-eq-band6-gain-db", "6"],
            capture_output=True, text=True, check=False,
        )
        if invalid.returncode == 0 or "does not include band 6" not in invalid.stderr:
            raise AssertionError(
                "Five-band guitar EQ should reject a nonzero sixth-band gain; "
                f"status={invalid.returncode}, stderr={invalid.stderr!r}"
            )

        invalid_master_q = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid-q.wav"),
             "--guitar-graphic-eq", "--guitar-eq-master-q", "4.1"],
            capture_output=True, text=True, check=False,
        )
        if invalid_master_q.returncode == 0 or "Master Q must be within" not in invalid_master_q.stderr:
            raise AssertionError(
                "Guitar EQ should reject Master Q outside its project range; "
                f"status={invalid_master_q.returncode}, stderr={invalid_master_q.stderr!r}"
            )

        shelf_source = root / "low-tone.wav"
        shelf_frames = 12000
        shelf_samples = [
            round(12000 * math.sin(2.0 * math.pi * 50.0 * frame / sample_rate))
            for frame in range(shelf_frames)
        ]
        write_pcm16(shelf_source, sample_rate, shelf_samples)
        peak_output = root / "outer-peak.wav"
        shelf_output = root / "outer-shelf.wav"
        common_eq = [
            "--guitar-graphic-eq", "--guitar-eq-layout", "seven",
            "--guitar-eq-band1-gain-db", "6",
        ]
        subprocess.run(
            [str(executable), "render", str(shelf_source), str(peak_output), *common_eq],
            capture_output=True, text=True, check=True,
        )
        subprocess.run(
            [str(executable), "render", str(shelf_source), str(shelf_output),
             *common_eq, "--guitar-eq-outer-bands", "shelf"],
            capture_output=True, text=True, check=True,
        )
        peak_samples = struct.unpack(
            "<" + "f" * shelf_frames, peak_output.read_bytes()[44:]
        )
        shelf_values = struct.unpack(
            "<" + "f" * shelf_frames, shelf_output.read_bytes()[44:]
        )
        peak_rms = math.sqrt(sum(value * value for value in peak_samples) / shelf_frames)
        shelf_rms = math.sqrt(sum(value * value for value in shelf_values) / shelf_frames)
        if shelf_rms <= peak_rms * 1.5:
            raise AssertionError(
                "Outer shelf mode did not produce a broader low-frequency response; "
                f"peak RMS={peak_rms}, shelf RMS={shelf_rms}"
            )

        invalid_outer_bands = subprocess.run(
            [str(executable), "render", str(shelf_source),
             str(root / "invalid-outer-bands.wav"), *common_eq,
             "--guitar-eq-outer-bands", "resonant"],
            capture_output=True, text=True, check=False,
        )
        if invalid_outer_bands.returncode == 0 or "outer bands must be peak or shelf" not in invalid_outer_bands.stderr:
            raise AssertionError(
                "Guitar EQ should reject unsupported outer-band modes; "
                f"status={invalid_outer_bands.returncode}, stderr={invalid_outer_bands.stderr!r}"
            )


def check_noise_gate(executable: Path) -> None:
    sample_rate = 48000
    input_samples = [1638, 16384, 2621, 1966, 16384]
    with tempfile.TemporaryDirectory(prefix="tabletfx-gate-test-") as directory:
        root = Path(directory)
        source = root / "input.wav"
        output = root / "output.wav"
        write_pcm16(source, sample_rate, input_samples)
        result = subprocess.run(
            [
                str(executable), "render", str(source), str(output),
                "--gate-threshold-db", "-20",
                "--gate-attenuation-db", "-60",
                "--gate-hysteresis-db", "3",
                "--gate-attack-ms", "0",
                "--gate-hold-ms", "0",
                "--gate-release-ms", "0",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Noise gate was not constructed: {result.stdout}")
        data = output.read_bytes()
        values = struct.unpack("<" + "f" * len(input_samples), data[44:])
        expected = [input_samples[0] / 32768.0 * 0.001,
                    input_samples[1] / 32768.0,
                    input_samples[2] / 32768.0,
                    input_samples[3] / 32768.0 * 0.001,
                    input_samples[4] / 32768.0]
        for index, (actual, wanted) in enumerate(zip(values, expected, strict=True)):
            if not math.isfinite(actual) or abs(actual - wanted) > 1.0e-6:
                raise AssertionError(
                    f"Gate sample {index}: expected {wanted}, got {actual}"
                )


def check_clean_boost(executable: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="tabletfx-clean-boost-test-") as directory:
        root = Path(directory)
        source = root / "input.wav"
        output = root / "output.wav"
        write_pcm16(source, 48000, [8192, -8192])
        result = subprocess.run(
            [str(executable), "render", str(source), str(output), "--boost-db", "6"],
            capture_output=True,
            text=True,
            check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Clean boost was not constructed: {result.stdout}")
        values = struct.unpack("<2f", output.read_bytes()[44:52])
        expected = 0.25 * 10.0 ** (6.0 / 20.0)
        if any(not math.isfinite(value) for value in values) or any(
            abs(actual - wanted) > 1.0e-6
            for actual, wanted in zip(values, (expected, -expected), strict=True)
        ):
            raise AssertionError(f"Clean boost did not apply transparent level gain: {values}")


def check_overdrive(executable: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="tabletfx-overdrive-test-") as directory:
        root = Path(directory)
        source = root / "input.wav"
        output = root / "output.wav"
        write_pcm16(source, 48000, [16384] * 2400)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--overdrive-drive", "0.5", "--overdrive-level-db", "0",
             "--overdrive-mix", "1"],
            capture_output=True,
            text=True,
            check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Overdrive was not constructed: {result.stdout}")
        values = struct.unpack("<" + "f" * 2400, output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in values):
            raise AssertionError("Overdrive CLI produced non-finite audio")
        if not 0.97 < values[-1] < 1.0:
            raise AssertionError(f"Overdrive CLI did not apply its bounded soft clip: {values[-1]}")


def check_mid_overdrive(executable: Path) -> None:
    sample_rate = 48000
    with tempfile.TemporaryDirectory(prefix="tabletfx-mid-overdrive-test-") as directory:
        root = Path(directory)
        rms_values = []
        for label, frequency in (("bass", 90.0), ("mids", 800.0)):
            source = root / f"{label}.wav"
            output = root / f"{label}-processed.wav"
            frames = sample_rate
            values = [round(8192 * math.sin(2.0 * math.pi * frequency * frame / sample_rate))
                      for frame in range(frames)]
            write_pcm16(source, sample_rate, values)
            result = subprocess.run(
                [str(executable), "render", str(source), str(output),
                 "--mid-overdrive-drive", "0",
                 "--mid-overdrive-boost-db", "12",
                 "--mid-overdrive-level-db", "0",
                 "--mid-overdrive-mix", "1"],
                capture_output=True, text=True, check=True,
            )
            if "processors=1" not in result.stdout:
                raise AssertionError(f"Mid-focused overdrive was not constructed: {result.stdout}")
            data = output.read_bytes()
            samples = struct.unpack("<" + "f" * frames, data[44:])
            if not all(math.isfinite(sample) for sample in samples):
                raise AssertionError(f"Mid-focused overdrive produced non-finite {label} audio")
            tail = samples[sample_rate // 2:]
            rms_values.append(math.sqrt(sum(sample * sample for sample in tail) / len(tail)))
        if rms_values[1] <= rms_values[0] * 1.25:
            raise AssertionError(
                f"Mid-focused CLI should emphasize 800 Hz over 90 Hz: bass={rms_values[0]}, mids={rms_values[1]}"
            )


def check_high_gain_distortion(executable: Path) -> None:
    sample_rate = 48000
    with tempfile.TemporaryDirectory(prefix="tabletfx-high-gain-distortion-test-") as directory:
        root = Path(directory)
        rms_values = []
        for label, frequency in (("bass", 90.0), ("mids", 1000.0)):
            source = root / f"{label}.wav"
            output = root / f"{label}-processed.wav"
            frames = sample_rate
            values = [round(512 * math.sin(2.0 * math.pi * frequency * frame / sample_rate))
                      for frame in range(frames)]
            write_pcm16(source, sample_rate, values)
            result = subprocess.run(
                [str(executable), "render", str(source), str(output),
                 "--high-gain-drive", "0.8",
                 "--high-gain-pre-low-cut-hz", "300",
                 "--high-gain-pre-high-cut-hz", "12000",
                 "--high-gain-post-tone-hz", "12000",
                 "--high-gain-level-db", "0",
                 "--high-gain-mix", "1"],
                capture_output=True, text=True, check=True,
            )
            if "processors=1" not in result.stdout:
                raise AssertionError(f"High-gain distortion was not constructed: {result.stdout}")
            data = output.read_bytes()
            samples = struct.unpack("<" + "f" * frames, data[44:])
            if not all(math.isfinite(sample) for sample in samples):
                raise AssertionError(f"High-gain distortion produced non-finite {label} audio")
            tail = samples[sample_rate // 2:]
            rms_values.append(math.sqrt(sum(sample * sample for sample in tail) / len(tail)))
        if rms_values[0] >= rms_values[1] * 0.75:
            raise AssertionError(
                f"High-gain pre low-cut should reduce 90 Hz relative to 1 kHz: bass={rms_values[0]}, mids={rms_values[1]}"
            )


def check_round_fuzz(executable: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="tabletfx-round-fuzz-test-") as directory:
        root = Path(directory)
        source = root / "input.wav"
        output = root / "output.wav"
        write_pcm16(source, 48000, [16384] * 2400)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--round-fuzz", "1", "--round-fuzz-level-db", "0", "--round-fuzz-mix", "1"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Round fuzz was not constructed: {result.stdout}")
        samples = struct.unpack("<" + "f" * 2400, output.read_bytes()[44:])
        if not all(math.isfinite(sample) for sample in samples):
            raise AssertionError("Round fuzz CLI produced non-finite audio")
        if not 0.99 < samples[-1] <= 1.0:
            raise AssertionError(f"Round fuzz did not reach bounded saturation: {samples[-1]}")


def check_envelope_wah(executable: Path) -> None:
    sample_rate = 48000
    samples = [round(16384 * math.sin(2.0 * math.pi * 440.0 * frame / sample_rate))
               for frame in range(4800)]
    with tempfile.TemporaryDirectory(prefix="tabletfx-touch-wah-test-") as directory:
        root = Path(directory)
        source = root / "input.wav"
        write_pcm16(source, sample_rate, samples)
        outputs = []
        for direction in ("up", "down"):
            output = root / f"{direction}.wav"
            result = subprocess.run(
                [
                    str(executable), "render", str(source), str(output),
                    "--touch-wah-sensitivity", "1",
                    "--touch-wah-direction", direction,
                    "--touch-wah-attack-ms", "0",
                    "--touch-wah-release-ms", "0",
                    "--touch-wah-smoothing-ms", "0",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            if "processors=1" not in result.stdout:
                raise AssertionError(f"Envelope wah was not constructed: {result.stdout}")
            values = struct.unpack("<" + "f" * len(samples), output.read_bytes()[44:])
            if any(not math.isfinite(value) for value in values):
                raise AssertionError(f"Envelope wah produced non-finite audio ({direction})")
            rms = math.sqrt(sum(value * value for value in values) / len(values))
            if rms < 1.0e-4:
                raise AssertionError(f"Envelope wah produced unexpectedly silent audio ({direction})")
            outputs.append(values)
        difference = max(abs(up - down) for up, down in zip(*outputs, strict=True))
        if difference < 1.0e-3:
            raise AssertionError("Touch-wah up/down directions produced indistinguishable output")


def check_pcm24_padding(executable: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="tabletfx-pcm24-test-") as directory:
        root = Path(directory)
        source = root / "input-padded.wav"
        output = root / "output.wav"
        write_pcm24(source, 48000, bytes((0x00, 0x00, 0x40, 0x00)))
        result = subprocess.run(
            [str(executable), "render", str(source), str(output)],
            capture_output=True,
            text=True,
            check=True,
        )
        if "frames=1" not in result.stdout:
            raise AssertionError(f"Unexpected 24-bit padded WAV render summary: {result.stdout}")
        data = output.read_bytes()
        (sample,) = struct.unpack("<f", data[44:48])
        if abs(sample - 0.5) > 1.0e-6:
            raise AssertionError(f"Expected padded PCM24 sample 0.5, got {sample}")


def check_malformed_pcm24_rejected(executable: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="tabletfx-invalid-pcm24-test-") as directory:
        root = Path(directory)
        for index, payload in enumerate((bytes((0x00, 0x00, 0x40, 0x01)), bytes((0x00, 0x00, 0x40, 0x00, 0x00)))):
            source = root / f"invalid-{index}.wav"
            output = root / f"invalid-{index}-output.wav"
            write_pcm24(source, 48000, payload)
            result = subprocess.run(
                [str(executable), "render", str(source), str(output)],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode == 0 or "Invalid WAV block alignment" not in result.stderr:
                raise AssertionError(f"Malformed PCM24 alignment was not rejected: {result}")


def check_channel_conversion(executable: Path) -> None:
    sample_rate = 48000
    stereo_samples = [8192, 16384, -8192, 8192]
    with tempfile.TemporaryDirectory(prefix="tabletfx-channel-conversion-test-") as directory:
        root = Path(directory)
        source = root / "stereo.wav"
        average_output = root / "mono-average.wav"
        equal_power_output = root / "mono-equal-power.wav"
        write_pcm16_channels(source, sample_rate, 2, stereo_samples)

        average_result = subprocess.run(
            [str(executable), "render", str(source), str(average_output),
             "--output-channels", "mono"],
            capture_output=True, text=True, check=True,
        )
        if "input_channels=2 channels=1" not in average_result.stdout:
            raise AssertionError(f"Stereo-to-mono summary is wrong: {average_result.stdout}")
        average_data = average_output.read_bytes()
        average_header = struct.unpack("<4sI4s4sIHHIIHH4sI", average_data[:44])
        if average_header[6] != 1:
            raise AssertionError(f"Stereo-to-mono output has {average_header[6]} channels")
        average = struct.unpack("<2f", average_data[44:52])
        expected_average = (0.375, 0.0)
        if any(abs(actual - expected) > 1.0e-6
               for actual, expected in zip(average, expected_average, strict=True)):
            raise AssertionError(f"Average downmix expected {expected_average}, got {average}")

        subprocess.run(
            [str(executable), "render", str(source), str(equal_power_output),
             "--output-channels", "mono", "--mono-sum", "equal-power"],
            capture_output=True, text=True, check=True,
        )
        equal_power_data = equal_power_output.read_bytes()
        equal_power = struct.unpack("<2f", equal_power_data[44:52])
        expected_equal_power = (0.375 * math.sqrt(2.0), 0.0)
        if any(abs(actual - expected) > 1.0e-6
               for actual, expected in zip(equal_power, expected_equal_power, strict=True)):
            raise AssertionError(
                f"Equal-power downmix expected {expected_equal_power}, got {equal_power}"
            )

        mono_source = root / "mono.wav"
        stereo_output = root / "stereo-upmix.wav"
        mono_samples = [8192, -16384, 0]
        write_pcm16(mono_source, sample_rate, mono_samples)
        subprocess.run(
            [str(executable), "render", str(mono_source), str(stereo_output),
             "--output-channels", "stereo"],
            capture_output=True, text=True, check=True,
        )
        stereo_data = stereo_output.read_bytes()
        stereo_header = struct.unpack("<4sI4s4sIHHIIHH4sI", stereo_data[:44])
        if stereo_header[6] != 2:
            raise AssertionError(f"Mono-to-stereo output has {stereo_header[6]} channels")
        upmixed = struct.unpack("<6f", stereo_data[44:68])
        expected_upmixed = tuple(value for sample in mono_samples
                                 for value in (sample / 32768.0, sample / 32768.0))
        if any(abs(actual - expected) > 1.0e-6
               for actual, expected in zip(upmixed, expected_upmixed, strict=True)):
            raise AssertionError(f"Mono upmix expected {expected_upmixed}, got {upmixed}")


def check_modulated_delay(executable: Path) -> None:
    sample_rate = 48000
    delay_frames = 96
    source_samples = [0] * 384
    source_samples[0] = 26214
    with tempfile.TemporaryDirectory(prefix="tabletfx-modulated-delay-cli-test-") as directory:
        root = Path(directory)
        source = root / "impulse.wav"
        output = root / "delayed.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--modulated-delay", "--modulated-delay-time-ms", "2",
             "--modulated-delay-feedback", "0", "--modulated-delay-mix", "1",
             "--modulated-delay-rate-hz", "0.8", "--modulated-delay-depth-ms", "0",
             "--modulated-delay-waveform", "sine",
             "--modulated-delay-spread-degrees", "0",
             "--modulated-delay-trigger-threshold-db", "-24"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError("Modulated Delay CLI controls did not enable one processor")
        rendered = struct.unpack("<" + "f" * len(source_samples), output.read_bytes()[44:])
        if abs(rendered[delay_frames] - (26214 / 32768)) > 0.002:
            raise AssertionError("zero-depth Modulated Delay must produce the 2 ms wet repeat")
        if any(abs(rendered[index]) > 0.002 for index in range(delay_frames + 1, len(rendered))):
            raise AssertionError("zero-feedback Modulated Delay must not produce later repeats")


def check_filtered_delay(executable: Path) -> None:
    sample_rate = 48000
    delay_frames = 96
    source_samples = [0] * 3072
    source_samples[0] = 26214
    with tempfile.TemporaryDirectory(prefix="tabletfx-filtered-delay-cli-test-") as directory:
        root = Path(directory)
        source = root / "impulse.wav"
        output = root / "filtered.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--filtered-delay", "--filtered-delay-time-ms", "2",
             "--filtered-delay-feedback", "0", "--filtered-delay-mix", "1",
             "--filtered-delay-low-cut-hz", "120",
             "--filtered-delay-high-cut-hz", "6000"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError("Filtered Delay CLI controls did not enable one processor")
        rendered = struct.unpack("<" + "f" * len(source_samples), output.read_bytes()[44:])
        if any(abs(rendered[index]) > 0.002 for index in range(delay_frames)):
            raise AssertionError("fully-wet Filtered Delay must not leak dry input")
        if not any(abs(rendered[index]) > 0.01 for index in range(delay_frames, delay_frames + 24)):
            raise AssertionError("Filtered Delay must produce its first filtered repeat")
        if any(abs(rendered[index]) > 0.002 for index in range(delay_frames + 128, len(rendered))):
            raise AssertionError("zero-feedback Filtered Delay must not produce later repeats")

        tempo_output = root / "filtered-tempo.wav"
        tempo_result = subprocess.run(
            [str(executable), "render", str(source), str(tempo_output),
             "--filtered-delay-time-mode", "tempo-sync",
             "--filtered-delay-tempo-bpm", "120",
             "--filtered-delay-division", "sixty-fourth",
             "--filtered-delay-feedback", "0", "--filtered-delay-mix", "1"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in tempo_result.stdout:
            raise AssertionError("tempo-synced Filtered Delay CLI did not enable one processor")
        tempo_rendered = struct.unpack(
            "<" + "f" * len(source_samples), tempo_output.read_bytes()[44:])
        tempo_delay_frames = sample_rate * 60 // (120 * 16)
        if any(abs(tempo_rendered[index]) > 0.002
               for index in range(tempo_delay_frames)):
            raise AssertionError("tempo-synced Filtered Delay must not leak early/dry input")
        if not any(abs(tempo_rendered[index]) > 0.01
                   for index in range(tempo_delay_frames, tempo_delay_frames + 24)):
            raise AssertionError("1/64 tempo-synced Filtered Delay must produce its first repeat")


def check_resonant_delay(executable: Path) -> None:
    sample_rate = 48000
    delay_frames = 96
    source_samples = [0] * 768
    source_samples[0] = 26214
    with tempfile.TemporaryDirectory(prefix="tabletfx-resonant-delay-cli-test-") as directory:
        root = Path(directory)
        source = root / "impulse.wav"
        output = root / "resonant.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--resonant-delay", "--resonant-delay-time-ms", "2",
             "--resonant-delay-feedback", "0", "--resonant-delay-mix", "1",
             "--resonant-delay-center-hz", "1000", "--resonant-delay-q", "2"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError("Resonant Delay CLI controls did not enable one processor")
        rendered = struct.unpack("<" + "f" * len(source_samples), output.read_bytes()[44:])
        if any(abs(rendered[index]) > 0.002 for index in range(delay_frames)):
            raise AssertionError("fully-wet Resonant Delay must not leak dry input")
        if not any(abs(rendered[index]) > 0.01 for index in range(delay_frames, delay_frames + 24)):
            raise AssertionError("Resonant Delay must produce its first band-pass repeat")
        if any(abs(rendered[index]) > 0.002 for index in range(delay_frames + 256, len(rendered))):
            raise AssertionError("zero-feedback Resonant Delay must not produce a later repeat")


def check_harmonic_tremolo(executable: Path) -> None:
    sample_rate = 48000
    source_samples = [
        round(0.65 * 32767 * math.sin(2.0 * math.pi * 60.0 * index / sample_rate))
        for index in range(sample_rate)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-harmonic-tremolo-cli-test-") as directory:
        root = Path(directory)
        source = root / "low-tone.wav"
        output = root / "harmonic.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--harmonic-tremolo-rate-hz", "1",
             "--harmonic-tremolo-depth", "1",
             "--harmonic-tremolo-crossover-hz", "700",
             "--harmonic-tremolo-waveform", "square",
             "--harmonic-tremolo-sync", "off",
             "--harmonic-tremolo-stereo-alternation", "off",
             "--harmonic-tremolo-smoothing-ms", "0"],
            capture_output=True, text=True, check=False,
        )
        if result.returncode != 0:
            raise AssertionError(
                "Harmonic Tremolo CLI render failed: "
                f"stdout={result.stdout!r} stderr={result.stderr!r}"
            )
        if "processors=1" not in result.stdout:
            raise AssertionError("Harmonic Tremolo CLI controls did not enable one processor")
        rendered = struct.unpack("<" + "f" * len(source_samples), output.read_bytes()[44:])
        low_band_on = math.sqrt(sum(value * value for value in rendered[4800:9600]) / 4800)
        low_band_off = math.sqrt(sum(value * value for value in rendered[28800:33600]) / 4800)
        if low_band_on <= low_band_off * 5.0:
            raise AssertionError(
                "Harmonic Tremolo should alternate a low-frequency tone between complementary LFO phases"
            )


def check_auto_swell_delay(executable: Path) -> None:
    sample_rate = 48000
    source_samples = [
        round(0.65 * 32767 * math.sin(2.0 * math.pi * 220.0 * frame / sample_rate))
        for frame in range(sample_rate)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-auto-swell-delay-cli-test-") as directory:
        root = Path(directory)
        source = root / "steady-tone.wav"
        output = root / "swell-delay.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--auto-swell-delay", "--auto-swell-delay-time-ms", "10",
             "--auto-swell-delay-feedback", "0", "--auto-swell-delay-mix", "1",
             "--auto-swell-delay-time-mode", "milliseconds",
             "--auto-swell-delay-tap-division", "quarter",
             "--auto-swell-delay-tempo-bpm", "120",
             "--auto-swell-delay-swell-ms", "200",
             "--auto-swell-delay-mod", "0", "--auto-swell-delay-tone", "0.7",
             "--auto-swell-delay-sense-db", "-72",
             "--auto-swell-delay-taper", "normal",
             "--auto-swell-delay-dry", "off", "--auto-swell-delay-spillover", "off"],
            capture_output=True, text=True, check=False,
        )
        if result.returncode != 0:
            raise AssertionError(
                "Auto-Swell Delay CLI render failed: "
                f"stdout={result.stdout!r} stderr={result.stderr!r}"
            )
        if "processors=1" not in result.stdout:
            raise AssertionError("Auto-Swell Delay controls did not enable one processor")
        rendered = struct.unpack("<" + "f" * len(source_samples), output.read_bytes()[44:])
        before_delay = rendered[:480]
        if any(abs(value) > 0.002 for value in before_delay):
            raise AssertionError("Auto-Swell Delay fully-wet output must respect its delay time")
        early = rendered[1440:3840]
        late = rendered[12000:14400]
        early_rms = math.sqrt(sum(value * value for value in early) / len(early))
        late_rms = math.sqrt(sum(value * value for value in late) / len(late))
        if late_rms <= early_rms * 1.5:
            raise AssertionError("Auto-Swell Delay must apply its configured onset swell to repeats")


def check_sweep_delay(executable: Path) -> None:
    sample_rate = 48000
    delay_frames = 96
    source_samples = [0] * 768
    source_samples[0] = 26214
    with tempfile.TemporaryDirectory(prefix="tabletfx-sweep-delay-cli-test-") as directory:
        root = Path(directory)
        source = root / "impulse.wav"
        output = root / "swept.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--sweep-delay", "--sweep-delay-time-ms", "2",
             "--sweep-delay-feedback", "0", "--sweep-delay-mix", "1",
             "--sweep-delay-start-hz", "1000", "--sweep-delay-stop-hz", "1000",
             "--sweep-delay-resonance-q", "1.2", "--sweep-delay-rate-hz", "0.5",
             "--sweep-delay-waveform", "sine", "--sweep-delay-phase-degrees", "90",
             "--sweep-delay-filter-type", "lowpass",
             "--sweep-delay-rate-mode", "tempo-sync",
             "--sweep-delay-tempo-bpm", "120", "--sweep-delay-division", "quarter"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError("Sweep Delay CLI controls did not enable one processor")
        rendered = struct.unpack("<" + "f" * len(source_samples), output.read_bytes()[44:])
        if not all(math.isfinite(sample) for sample in rendered):
            raise AssertionError("tempo-synchronized low-pass Sweep Delay produced non-finite output")
        if any(abs(rendered[index]) > 0.002 for index in range(delay_frames)):
            raise AssertionError("fully-wet Sweep Delay must not leak dry input")
        if not any(abs(rendered[index]) > 0.01 for index in range(delay_frames, delay_frames + 48)):
            raise AssertionError("Sweep Delay must produce its selected-filter repeat")
        if any(abs(rendered[index]) > 0.01 for index in range(delay_frames + 384, len(rendered))):
            raise AssertionError("zero-feedback Sweep Delay must not produce a second repeat")


def check_formant_filter(executable: Path) -> None:
    sample_rate = 48000
    frame_count = 4800
    source_samples = [
        round(10000 * math.sin(2.0 * math.pi * 430.0 * frame / sample_rate))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-formant-filter-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar-tone.wav"
        dry_output = root / "dry.wav"
        wet_output = root / "formant.wav"
        morph_output = root / "formant-morph.wav"
        lfo_output = root / "formant-lfo.wav"
        expression_heel_output = root / "formant-expression-heel.wav"
        expression_toe_output = root / "formant-expression-toe.wav"
        manual_heel_output = root / "formant-manual-heel.wav"
        manual_toe_output = root / "formant-manual-toe.wav"
        write_pcm16(source, sample_rate, source_samples)
        subprocess.run(
            [str(executable), "render", str(source), str(dry_output)],
            capture_output=True, text=True, check=True,
        )
        result = subprocess.run(
            [str(executable), "render", str(source), str(wet_output),
             "--formant-filter", "--formant-filter-vowel-position", "2.5",
             "--formant-filter-q", "6", "--formant-filter-mix", "0.72",
             "--formant-filter-level-db", "-2"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError("Formant Filter options did not enable one processor")
        dry = struct.unpack("<" + "f" * frame_count, dry_output.read_bytes()[44:])
        wet = struct.unpack("<" + "f" * frame_count, wet_output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in wet):
            raise AssertionError("Formant Filter produced non-finite output")
        if max(abs(a - b) for a, b in zip(dry, wet, strict=True)) < 1.0e-3:
            raise AssertionError("Formant Filter controls did not change the rendered tone")

        morph_result = subprocess.run(
            [str(executable), "render", str(source), str(morph_output),
             "--formant-filter", "--formant-filter-start-vowel-index", "0",
             "--formant-filter-middle-vowel-index", "2",
             "--formant-filter-end-vowel-index", "4",
             "--formant-filter-control-percent", "65",
             "--formant-filter-q", "6", "--formant-filter-mix", "0.72",
             "--formant-filter-level-db", "-2",
             "--formant-filter-balance-percent", "25"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in morph_result.stdout:
            raise AssertionError("three-vowel Formant controls did not enable one processor")
        morph = struct.unpack("<" + "f" * frame_count, morph_output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in morph):
            raise AssertionError("three-vowel Formant mode produced non-finite output")
        if max(abs(a - b) for a, b in zip(dry, morph, strict=True)) < 1.0e-3:
            raise AssertionError("three-vowel Formant controls did not change the rendered tone")

        lfo_result = subprocess.run(
            [str(executable), "render", str(source), str(lfo_output),
             "--formant-filter-control-lfo", "--formant-filter-start-vowel-index", "0",
             "--formant-filter-middle-vowel-index", "2",
             "--formant-filter-end-vowel-index", "4",
             "--formant-filter-control-lfo-waveform-index", "1",
             "--formant-filter-control-lfo-rate-hz", "2",
             "--formant-filter-control-lfo-min-percent", "0",
             "--formant-filter-control-lfo-max-percent", "100",
             "--formant-filter-q", "6", "--formant-filter-mix", "0.72",
             "--formant-filter-level-db", "-2",
             "--formant-filter-balance-percent", "25"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in lfo_result.stdout:
            raise AssertionError("Control LFO did not enable one Formant processor")
        lfo = struct.unpack("<" + "f" * frame_count, lfo_output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in lfo):
            raise AssertionError("Formant Control LFO produced non-finite output")
        if max(abs(a - b) for a, b in zip(morph, lfo, strict=True)) < 1.0e-3:
            raise AssertionError("Formant Control LFO did not move the morph output")

        common_morph_options = [
            "--formant-filter", "--formant-filter-start-vowel-index", "0",
            "--formant-filter-middle-vowel-index", "2",
            "--formant-filter-end-vowel-index", "4",
            "--formant-filter-q", "6", "--formant-filter-mix", "0.72",
            "--formant-filter-level-db", "-2",
            "--formant-filter-balance-percent", "25",
        ]
        endpoint_outputs = (
            ("manual heel", manual_heel_output, "--formant-filter-control-percent", "0"),
            ("manual toe", manual_toe_output, "--formant-filter-control-percent", "100"),
            ("expression heel", expression_heel_output, "--formant-filter-expression-position", "0"),
            ("expression toe", expression_toe_output, "--formant-filter-expression-position", "1"),
        )
        for label, output_path, control_option, control_value in endpoint_outputs:
            expression_flag = ["--formant-filter-control-expression"] \
                if label == "expression heel" else []
            result = subprocess.run(
                [str(executable), "render", str(source), str(output_path),
                 *expression_flag, *common_morph_options,
                 control_option, control_value],
                capture_output=True, text=True, check=True,
            )
            if "processors=1" not in result.stdout:
                raise AssertionError(f"{label} did not enable one Formant processor")

        manual_heel = struct.unpack(
            "<" + "f" * frame_count, manual_heel_output.read_bytes()[44:])
        manual_toe = struct.unpack(
            "<" + "f" * frame_count, manual_toe_output.read_bytes()[44:])
        expression_heel = struct.unpack(
            "<" + "f" * frame_count, expression_heel_output.read_bytes()[44:])
        expression_toe = struct.unpack(
            "<" + "f" * frame_count, expression_toe_output.read_bytes()[44:])
        if not all(math.isfinite(value) for samples in
                   (expression_heel, expression_toe) for value in samples):
            raise AssertionError("Formant Expression produced non-finite output")
        for label, expression, manual in (
            ("heel", expression_heel, manual_heel),
            ("toe", expression_toe, manual_toe),
        ):
            difference = max(abs(a - b) for a, b in
                             zip(expression, manual, strict=True))
            if difference > 1.0e-6:
                raise AssertionError(
                    f"Formant Expression {label} must match manual Control endpoint; "
                    f"maximum difference was {difference}"
                )


def check_harmonic_resonator(executable: Path) -> None:
    sample_rate = 48000
    frame_count = 9600
    source_samples = [
        round(10000 * (math.sin(2.0 * math.pi * 110.0 * frame / sample_rate) +
                       0.35 * math.sin(2.0 * math.pi * 173.0 * frame / sample_rate)))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-harmonic-resonator-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar-tone.wav"
        output = root / "resonated.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--harmonic-resonator", "--harmonic-resonator-root-frequency-hz", "110",
             "--harmonic-resonator-decay-seconds", "0.8",
             "--harmonic-resonator-brightness", "0.7",
             "--harmonic-resonator-mix", "0.65"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError("Harmonic Resonator options did not enable one processor")
        rendered = struct.unpack("<" + "f" * frame_count, output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in rendered):
            raise AssertionError("Harmonic Resonator produced non-finite output")
        dry = [sample / 32768.0 for sample in source_samples]
        if max(abs(a - b) for a, b in zip(dry, rendered, strict=True)) < 1.0e-3:
            raise AssertionError("Harmonic Resonator did not change the rendered signal")


def check_bit_crusher(executable: Path) -> None:
    sample_rate = 48000
    source_values = [6554, 19661, -6554, -19661]
    expected_held = [0.25, 0.25, -0.25, -0.25]
    with tempfile.TemporaryDirectory(prefix="tabletfx-bit-crusher-cli-test-") as directory:
        root = Path(directory)
        source = root / "quantizer-input.wav"
        output = root / "crushed.wav"
        write_pcm16(source, sample_rate, source_values)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--bit-crusher", "--bit-crusher-bit-depth", "3",
             "--bit-crusher-sample-rate-divisor", "2",
             "--bit-crusher-mix", "0.5"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError("Bit Crusher options did not enable one processor")

        rendered = struct.unpack("<" + "f" * len(source_values),
                                 output.read_bytes()[44:])
        dry = [sample / 32768.0 for sample in source_values]
        expected = [sample + (held - sample) * 0.5
                    for sample, held in zip(dry, expected_held, strict=True)]
        if not all(math.isfinite(sample) for sample in rendered):
            raise AssertionError("Bit Crusher produced non-finite output")
        if any(abs(actual - target) > 1.0e-4
               for actual, target in zip(rendered, expected, strict=True)):
            raise AssertionError(
                f"Bit Crusher depth/divisor/mix settings expected {expected}, got {rendered}")

        invalid = subprocess.run(
            [str(executable), "render", str(source), str(root / "invalid.wav"),
             "--bit-crusher-bit-depth", "3.5"],
            capture_output=True, text=True, check=False,
        )
        if invalid.returncode == 0 or "Invalid integer argument" not in invalid.stderr:
            raise AssertionError("Bit Crusher accepted a fractional bit-depth value")


def check_multiband_compressor(executable: Path) -> None:
    sample_rate = 48000
    frame_count = 12000
    source_samples = [
        round(15000 * (
            math.sin(2.0 * math.pi * 90.0 * frame / sample_rate) +
            0.5 * math.sin(2.0 * math.pi * 1200.0 * frame / sample_rate) +
            0.25 * math.sin(2.0 * math.pi * 7000.0 * frame / sample_rate)))
        for frame in range(frame_count)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-multiband-compressor-cli-test-") as directory:
        root = Path(directory)
        source = root / "three-band-tone.wav"
        output = root / "compressed.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--multiband-compressor", "--multiband-slope", "db12",
             "--multiband-low-mid-hz", "500", "--multiband-mid-high-hz", "4000",
             "--multiband-low-threshold-db", "-36", "--multiband-low-ratio", "6",
             "--multiband-low-knee-db", "0", "--multiband-low-attack-ms", "0.1",
             "--multiband-low-release-ms", "30", "--multiband-low-level-db", "2",
             "--multiband-low-detector", "peak", "--multiband-low-mute", "off"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError("Multiband Compressor options did not enable one processor")
        rendered = struct.unpack("<" + "f" * frame_count, output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in rendered):
            raise AssertionError("Multiband Compressor produced non-finite output")
        dry = [sample / 32768.0 for sample in source_samples]
        if max(abs(a - b) for a, b in zip(dry, rendered, strict=True)) < 1.0e-3:
            raise AssertionError("Multiband Compressor controls did not change rendered audio")

        maximize_frames = sample_rate
        maximize_source = root / "peak-maximizer-source.wav"
        maximize_output = root / "peak-maximizer-output.wav"
        maximize_samples = [
            round(0.1 * 32767 * math.sin(
                2.0 * math.pi * 440.0 * frame / sample_rate))
            for frame in range(maximize_frames)
        ]
        write_pcm16(maximize_source, sample_rate, maximize_samples)
        maximize_args = [
            str(executable), "render", str(maximize_source),
            str(maximize_output), "--multiband-peak-maximize",
        ]
        for band in ("low", "mid", "high"):
            maximize_args.extend((f"--multiband-{band}-threshold-db", "0"))
            maximize_args.extend((f"--multiband-{band}-ratio", "1"))
        subprocess.run(maximize_args, capture_output=True, text=True, check=True)
        maximized = struct.unpack(
            "<" + "f" * maximize_frames,
            maximize_output.read_bytes()[44:])
        maximized_peak = max(abs(value) for value in maximized)
        if not all(math.isfinite(value) for value in maximized) or not (
                0.95 < maximized_peak <= 1.0):
            raise AssertionError(
                "Offline peak maximizer did not approach 0 dBFS without clipping: "
                f"peak={maximized_peak}")

        cross_band_samples = [
            round(32767 * (
                0.4 * math.sin(2.0 * math.pi * 80.0 * frame / sample_rate) +
                0.02 * math.sin(2.0 * math.pi * 6000.0 * frame / sample_rate)))
            for frame in range(frame_count)
        ]
        cross_band_source = root / "cross-band-link.wav"
        write_pcm16(cross_band_source, sample_rate, cross_band_samples)

        def render_link(percent: int, filename: str,
                        low_band_high_pass: bool = False) -> list[float]:
            linked_output = root / filename
            arguments = [str(executable), "render", str(cross_band_source), str(linked_output),
                 "--multiband-compressor", "--multiband-slope", "db24",
                 "--multiband-low-mid-hz", "350", "--multiband-mid-high-hz", "2500",
                 "--multiband-cross-band-link-percent", str(percent),
                 "--multiband-low-threshold-db", "-30", "--multiband-low-ratio", "8",
                 "--multiband-low-knee-db", "0", "--multiband-low-attack-ms", "0.1",
                 "--multiband-low-release-ms", "50",
                 "--multiband-mid-threshold-db", "-30", "--multiband-mid-ratio", "8",
                 "--multiband-mid-knee-db", "0", "--multiband-mid-attack-ms", "0.1",
                 "--multiband-mid-release-ms", "50",
                 "--multiband-high-threshold-db", "-30", "--multiband-high-ratio", "8",
                 "--multiband-high-knee-db", "0", "--multiband-high-attack-ms", "0.1",
                 "--multiband-high-release-ms", "50"]
            if low_band_high_pass:
                arguments.append("--multiband-low-band-audio-high-pass")
            subprocess.run(
                arguments,
                capture_output=True, text=True, check=True,
            )
            return list(struct.unpack("<" + "f" * frame_count,
                                      linked_output.read_bytes()[44:]))

        def projected_rms(samples: list[float], frequency_hz: float) -> float:
            in_phase = 0.0
            quadrature = 0.0
            for frame, sample in enumerate(samples):
                phase = 2.0 * math.pi * frequency_hz * frame / sample_rate
                in_phase += sample * math.cos(phase)
                quadrature += sample * math.sin(phase)
            return math.hypot(in_phase, quadrature) * math.sqrt(2.0) / frame_count

        independent_output = render_link(0, "cross-band-independent.wav")
        high_pass_output = render_link(
            0, "low-band-audio-high-pass.wav", low_band_high_pass=True)
        low_band_high_pass_ratio = (
            projected_rms(high_pass_output, 80.0) /
            max(projected_rms(independent_output, 80.0), 1e-12))
        high_band_high_pass_ratio = (
            projected_rms(high_pass_output, 6000.0) /
            max(projected_rms(independent_output, 6000.0), 1e-12))
        if not 0.50 < low_band_high_pass_ratio < 0.85:
            raise AssertionError(
                "80 Hz low-band audio high-pass did not filter its corner tone: "
                f"enabled/disabled ratio={low_band_high_pass_ratio}")
        # The sequential crossover has a small residual Low-band component at
        # 6 kHz, so filtering that branch changes the projected tone slightly.
        if abs(high_band_high_pass_ratio - 1.0) > 1e-3:
            raise AssertionError(
                "Low-band audio high-pass changed high-band output: "
                f"enabled/disabled ratio={high_band_high_pass_ratio}")
        linked_output = render_link(100, "cross-band-linked.wav")
        independent_high_rms = projected_rms(independent_output, 6000.0)
        linked_high_rms = projected_rms(linked_output, 6000.0)
        if independent_high_rms <= 1.0e-4 or linked_high_rms >= independent_high_rms * 0.2:
            raise AssertionError(
                "Full cross-band link did not share low-band gain reduction with the quiet high band: "
                f"independent={independent_high_rms}, linked={linked_high_rms}"
            )

        invalid_link_output = root / "invalid-cross-band-link.wav"
        invalid_link = subprocess.run(
            [str(executable), "render", str(cross_band_source), str(invalid_link_output),
             "--multiband-cross-band-link-percent", "101"],
            capture_output=True, text=True, check=False,
        )
        if invalid_link.returncode == 0 or "within 0..100" not in invalid_link.stderr:
            raise AssertionError("Offline CLI accepted an out-of-range cross-band link percentage")


def check_five_band_parametric_eq(executable: Path) -> None:
    sample_rate = 48000
    frames = sample_rate
    source_samples = [
        int(round(0.25 * 32767 * math.sin(2.0 * math.pi * 1000.0 * frame / sample_rate)))
        for frame in range(frames)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-five-band-eq-cli-test-") as directory:
        root = Path(directory)
        source = root / "one-kilohertz.wav"
        output = root / "boosted.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--five-band-eq-band3-frequency-hz", "1000",
             "--five-band-eq-band3-gain-db", "9",
             "--five-band-eq-band3-q", "1"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError("Five-band parametric EQ options did not enable one processor")
        rendered = struct.unpack("<" + "f" * frames, output.read_bytes()[44:])
        actual_rms = math.sqrt(sum(sample * sample for sample in rendered) / frames)
        source_rms = math.sqrt(sum((sample / 32768.0) ** 2 for sample in source_samples) / frames)
        if not math.isfinite(actual_rms) or actual_rms < source_rms * 2.3:
            raise AssertionError(
                f"Five-band parametric EQ did not boost its center tone: {source_rms} -> {actual_rms}")

    source_samples = [
        int(round(0.25 * 32767 * math.sin(2.0 * math.pi * 2000.0 * frame / sample_rate)))
        for frame in range(frames)
    ]
    with tempfile.TemporaryDirectory(prefix="tabletfx-five-band-eq-cut-cli-test-") as directory:
        root = Path(directory)
        source = root / "two-kilohertz.wav"
        output = root / "high-cut.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--five-band-eq-band5-frequency-hz", "1000",
             "--five-band-eq-band5-shape", "4",
             "--five-band-eq-band5-slope-db-per-octave", "36"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError("Five-band EQ high-cut options did not enable one processor")
        rendered = struct.unpack("<" + "f" * frames, output.read_bytes()[44:])
        actual_rms = math.sqrt(sum(sample * sample for sample in rendered) / frames)
        source_rms = math.sqrt(sum((sample / 32768.0) ** 2 for sample in source_samples) / frames)
        if not math.isfinite(actual_rms) or actual_rms >= source_rms * 0.02:
            raise AssertionError(
                f"Five-band EQ high cut did not attenuate one octave above cutoff: {source_rms} -> {actual_rms}")


def check_note_generator(executable: Path) -> None:
    sample_rate = 48000
    frame_count = 256
    with tempfile.TemporaryDirectory(prefix="tabletfx-note-generator-cli-test-") as directory:
        root = Path(directory)
        source = root / "silence.wav"
        output = root / "generated.wav"
        write_pcm16(source, sample_rate, [0] * frame_count)
        result = subprocess.run(
            [
                str(executable), "render", str(source), str(output),
                "--note-generator", "--note-generator-voice-count", "1",
                "--note-generator-voice-1-note", "69",
                "--note-generator-voice-1-level", "1",
                "--note-generator-output-level", "1",
            ],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Note Generator CLI did not enable one processor: {result.stdout}")
        values = struct.unpack("<" + "f" * frame_count, output.read_bytes()[44:])
        expected = math.sin(2.0 * math.pi * 440.0 / sample_rate)
        if not all(math.isfinite(value) for value in values):
            raise AssertionError("Note Generator produced non-finite audio")
        if abs(values[0]) > 1.0e-6 or abs(values[1] - expected) > 1.0e-4:
            raise AssertionError(
                f"Note Generator did not synthesize MIDI note 69 from silence: {values[:2]}")


def check_fractal_three_voice_synth(executable: Path) -> None:
    sample_rate = 48000
    frame_count = 4096
    with tempfile.TemporaryDirectory(
        prefix="tabletfx-fractal-three-voice-synth-cli-test-"
    ) as directory:
        root = Path(directory)
        source = root / "silence.wav"
        output = root / "synth.wav"
        write_pcm16(source, sample_rate, [0] * frame_count)
        result = subprocess.run(
            [
                str(executable), "render", str(source), str(output),
                "--fractal-three-voice-synth",
                "--fractal-three-voice-synth-voice-1-waveform", "sine",
                "--fractal-three-voice-synth-voice-1-tracking", "off",
                "--fractal-three-voice-synth-voice-1-frequency-hz", "440",
                "--fractal-three-voice-synth-voice-1-level", "0.5",
                "--fractal-three-voice-synth-voice-2-waveform", "off",
                "--fractal-three-voice-synth-voice-3-waveform", "off",
            ],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(
                f"Fractal synth CLI did not enable one processor: {result.stdout}")
        values = struct.unpack("<" + "f" * frame_count, output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in values):
            raise AssertionError("Fractal synth CLI emitted non-finite audio")
        rms = math.sqrt(sum(value * value for value in values) / frame_count)
        crossings = sum(
            1 for index in range(1, frame_count)
            if values[index - 1] <= 0.0 < values[index]
        )
        frequency = crossings * sample_rate / frame_count
        if rms < 0.15 or abs(frequency - 440.0) > 20.0:
            raise AssertionError(
                f"Fractal synth CLI did not render the configured A4: RMS={rms}, "
                f"frequency={frequency} Hz")


def check_enhancer(executable: Path) -> None:
    sample_rate = 48000
    frame_count = 512
    with tempfile.TemporaryDirectory(prefix="tabletfx-enhancer-cli-test-") as directory:
        root = Path(directory)
        source = root / "stereo-input.wav"
        output = root / "stereo-output.wav"
        samples: list[int] = []
        for frame in range(frame_count):
            value = int(12000 * math.sin(2.0 * math.pi * 900.0 * frame / sample_rate))
            samples.extend((value, value))
        write_pcm16_channels(source, sample_rate, 2, samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output), "--enhancer"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(f"Enhancer CLI did not enable one processor: {result.stdout}")
        values = struct.unpack("<" + "f" * (frame_count * 2), output.read_bytes()[44:])
        if not all(math.isfinite(value) for value in values):
            raise AssertionError("Enhancer CLI emitted non-finite stereo output")
        stereo_difference = sum(abs(values[index] - values[index + 1])
                                for index in range(0, len(values), 2))
        if stereo_difference <= 0.01:
            raise AssertionError("Enhancer CLI did not produce its configured stereo image")


def check_adt_spread(executable: Path) -> None:
    sample_rate = 48000
    frame_count = 2048
    with tempfile.TemporaryDirectory(prefix="tabletfx-adt-spread-cli-test-") as directory:
        root = Path(directory)
        source = root / "stereo-di.wav"
        output = root / "adt-spread.wav"
        samples: list[int] = []
        for frame in range(frame_count):
            value = int(12000 * math.sin(2.0 * math.pi * 900.0 * frame / sample_rate))
            samples.extend((value, value))
        write_pcm16_channels(source, sample_rate, 2, samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--enhancer-mode", "adt-spread", "--enhancer-mix", "1",
             "--enhancer-adt-offset-ms", "4", "--enhancer-adt-wobble", "off",
             "--enhancer-adt-crossover", "off", "--enhancer-adt-diffuse", "off"],
            capture_output=True, text=True, check=True,
        )
        if "processors=1" not in result.stdout:
            raise AssertionError(
                f"ADT Spread CLI did not enable exactly one processor: {result.stdout}")
        data = output.read_bytes()
        if len(data) != 44 + frame_count * 2 * 4:
            raise AssertionError(f"Unexpected ADT Spread WAV size: {len(data)}")
        values = struct.unpack("<" + "f" * (frame_count * 2), data[44:])
        if not all(math.isfinite(value) for value in values):
            raise AssertionError("ADT Spread CLI emitted non-finite stereo output")
        probe_frame = 100
        if abs(values[probe_frame * 2]) < 0.1 or abs(values[probe_frame * 2 + 1]) > 1.0e-6:
            raise AssertionError(
                "ADT Spread CLI did not keep the immediate side while delaying the other side")


def check_delay_trails_on_bypass(executable: Path) -> None:
    sample_rate = 48000
    bypass_frame = 256
    source_samples = [0] * 2048
    source_samples[0] = 24000
    for frame in range(bypass_frame, len(source_samples)):
        source_samples[frame] = int(7000 * math.sin(frame * 0.071))
    with tempfile.TemporaryDirectory(prefix="tabletfx-delay-trails-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar.wav"
        no_trails = root / "no-trails.wav"
        trails = root / "trails.wav"
        write_pcm16(source, sample_rate, source_samples)

        def render(destination: Path, trails_on: bool) -> list[float]:
            result = subprocess.run(
                [str(executable), "render", str(source), str(destination),
                 "--delay-ms", "2", "--delay-feedback", "0.5", "--delay-mix", "0.5",
                 "--delay-trails-on-bypass", "on" if trails_on else "off",
                 "--delay-bypass-after-frames", str(bypass_frame)],
                capture_output=True, text=True, check=True,
            )
            if "processors=1" not in result.stdout:
                raise AssertionError(f"Delay Trails CLI did not enable exactly one processor: {result.stdout}")
            data = destination.read_bytes()
            if len(data) != 44 + len(source_samples) * 4:
                raise AssertionError(f"Unexpected Delay Trails WAV size: {len(data)}")
            return list(struct.unpack("<" + "f" * len(source_samples), data[44:]))

        dry = render(no_trails, False)
        wet = render(trails, True)
        tail_start = bypass_frame + 2 * 96
        tail_end = bypass_frame + 500
        dry_error = max(
            abs(dry[frame] - source_samples[frame] / 32768.0)
            for frame in range(bypass_frame, len(source_samples))
        )
        tail_difference_rms = math.sqrt(
            sum((wet[frame] - dry[frame]) ** 2 for frame in range(tail_start, tail_end))
            / (tail_end - tail_start)
        )
        if dry_error > 1.0e-5:
            raise AssertionError(f"Trails Off did not pass dry input after bypass: max error {dry_error}")
        if tail_difference_rms < 1.0e-4:
            raise AssertionError(f"Trails On produced no measurable bypass tail: RMS difference {tail_difference_rms}")
        print("Delay Trails CLI passed: dry passthrough, bypass-tail drain, and Off/On settings")


def check_standard_delay_sixteen_second_range(executable: Path) -> None:
    sample_rate = 8000
    delay_frames = sample_rate * 16
    source_samples = [0] * (delay_frames + 1)
    source_samples[0] = 24576
    with tempfile.TemporaryDirectory(prefix="tabletfx-standard-delay-range-cli-test-") as directory:
        root = Path(directory)
        source = root / "guitar.wav"
        output = root / "delay-16s.wav"
        write_pcm16(source, sample_rate, source_samples)
        result = subprocess.run(
            [str(executable), "render", str(source), str(output),
             "--delay-ms", "16000", "--delay-feedback", "0", "--delay-mix", "1"],
            capture_output=True, text=True, check=True,
        )
        if (f"frames={delay_frames + 1}" not in result.stdout or
                "processors=1" not in result.stdout):
            raise AssertionError(
                f"16-second Standard Delay CLI did not enable exactly one processor: {result.stdout}")
        data = output.read_bytes()
        if len(data) != 44 + len(source_samples) * 4:
            raise AssertionError(f"Unexpected 16-second Delay WAV size: {len(data)}")
        values = struct.unpack("<" + "f" * len(source_samples), data[44:])
        if not all(math.isfinite(value) for value in values):
            raise AssertionError("16-second Standard Delay CLI emitted non-finite output")
        early_peak = max(abs(value) for value in values[:delay_frames])
        expected_echo = source_samples[0] / 32768.0
        if early_peak > 1.0e-5 or abs(values[delay_frames] - expected_echo) > 1.0e-4:
            raise AssertionError(
                "Standard Delay CLI did not preserve the exact 16-second wet echo: "
                f"early_peak={early_peak}, final_sample={values[delay_frames]}, "
                f"expected={expected_echo}")
        print("Standard Delay CLI passed: 16-second control renders at the exact configured frame")


def check_rhythm_tap_delay(executable: Path) -> None:
    sample_rate = 8000
    input_samples = [30000] + [0] * 63
    with tempfile.TemporaryDirectory(prefix="tabletfx-rhythm-tap-cli-test-") as directory:
        root = Path(directory)
        source = root / "impulse.wav"
        output = root / "rhythm-tap.wav"
        baseline_output = root / "rhythm-tap-unity.wav"
        write_pcm16(source, sample_rate, input_samples)

        def render_mix(output_path: Path, mix: int, global_mix: str,
                       offset_pp: int) -> tuple[float, ...]:
            result = subprocess.run(
                [
                    str(executable), "render", str(source), str(output_path),
                    "--rhythm-tap-delay", "--rhythm-tap-repeat-count", "2",
                    "--rhythm-tap-time", "1", "1", "--rhythm-tap-time", "2", "1",
                    "--rhythm-tap-feedback-percent", "0",
                    "--rhythm-tap-input-gain-db", "0",
                    "--rhythm-tap-mix", str(mix), "--rhythm-tap-mono", "on",
                    "--rhythm-tap-global-mix", global_mix,
                    "--rhythm-tap-global-mix-offset-pp", str(offset_pp),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0 or "frames=64" not in result.stdout:
                raise AssertionError(
                    "Rhythm Tap CLI rejected or failed to enable Global Mix: "
                    f"status={result.returncode}, stderr={result.stderr!r}, "
                    f"stdout={result.stdout!r}"
                )
            data = output_path.read_bytes()
            return struct.unpack("<" + "f" * len(input_samples), data[44:])

        result = subprocess.run(
            [
                str(executable), "render", str(source), str(output),
                "--rhythm-tap-delay", "--rhythm-tap-repeat-count", "2",
                "--rhythm-tap-time", "1", "1", "--rhythm-tap-time", "2", "1",
                "--rhythm-tap-feedback-percent", "0",
                "--rhythm-tap-input-gain-db", "6.0206",
                "--rhythm-tap-mix", "100", "--rhythm-tap-mono", "on",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            raise AssertionError(
                "Rhythm Tap CLI rejected its project-authored options: "
                f"{result.stderr}"
            )
        if "frames=64" not in result.stdout:
            raise AssertionError(f"Rhythm Tap CLI stage was not enabled: {result.stdout}")
        data = output.read_bytes()
        header = struct.unpack("<4sI4s4sIHHIIHH4sI", data[:44])
        if header[5:8] != (3, 1, sample_rate) or header[10] != 32:
            raise AssertionError(f"Unexpected Rhythm Tap WAV format: {header}")
        actual = struct.unpack("<" + "f" * len(input_samples), data[44:])
        if not (actual[8] > 0.5 and actual[16] > 0.2):
            raise AssertionError(
                "Rhythm Tap CLI did not render the two configured 1 ms echoes: "
                f"samples={actual[8]}, {actual[16]}"
            )
        baseline_result = subprocess.run(
            [
                str(executable), "render", str(source), str(baseline_output),
                "--rhythm-tap-delay", "--rhythm-tap-repeat-count", "2",
                "--rhythm-tap-time", "1", "1", "--rhythm-tap-time", "2", "1",
                "--rhythm-tap-feedback-percent", "0",
                "--rhythm-tap-mix", "100", "--rhythm-tap-mono", "on",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        if "frames=64" not in baseline_result.stdout:
            raise AssertionError(
                f"Rhythm Tap unity-gain stage was not enabled: {baseline_result.stdout}"
            )
        baseline_data = baseline_output.read_bytes()
        baseline = struct.unpack(
            "<" + "f" * len(input_samples), baseline_data[44:]
        )
        if not (baseline[8] > 0.0 and
                abs(actual[8] / baseline[8] - 2.0) < 0.02):
            raise AssertionError(
                "6.0206 dB Rhythm Tap input gain should double the wet echo: "
                f"unity={baseline[8]}, boosted={actual[8]}"
            )

        adjusted_mix = render_mix(root / "global-mix.wav", 50, "on", 50)
        static_full_wet = render_mix(root / "static-full-wet.wav", 100, "off", 0)
        mix_error = max(abs(left - right)
                        for left, right in zip(adjusted_mix, static_full_wet))
        if mix_error > 1.0e-6:
            raise AssertionError(
                "Rhythm Tap Global Mix +50 pp at base 50% should match static 100% Mix: "
                f"maximum sample error {mix_error}"
            )

        stereo_source = root / "stereo-balance-impulse.wav"
        stereo_samples = [30000, 16000] + [0] * 126
        write_pcm16_channels(stereo_source, sample_rate, 2, stereo_samples)

        def render_stereo_balance(label: str, balance: int) -> tuple[float, ...]:
            stereo_output = root / f"{label}.wav"
            rendered = subprocess.run(
                [
                    str(executable), "render", str(stereo_source),
                    str(stereo_output), "--rhythm-tap-delay",
                    "--rhythm-tap-repeat-count", "1",
                    "--rhythm-tap-time", "1", "1",
                    "--rhythm-tap-feedback-percent", "0",
                    "--rhythm-tap-mix", "50",
                    "--rhythm-tap-balance-percent", str(balance),
                ],
                capture_output=True, text=True, check=False,
            )
            if rendered.returncode != 0 or "frames=64" not in rendered.stdout:
                raise AssertionError(
                    f"Rhythm Tap Balance CLI failed for {balance}%: "
                    f"status={rendered.returncode}, stderr={rendered.stderr!r}"
                )
            data = stereo_output.read_bytes()
            header = struct.unpack("<4sI4s4sIHHIIHH4sI", data[:44])
            if header[6] != 2 or header[10] != 32:
                raise AssertionError(f"Rhythm Tap Balance output is not stereo float WAV: {header}")
            return struct.unpack("<" + "f" * 128, data[44:])

        stereo_center = render_stereo_balance("balance-center", 0)
        stereo_left = render_stereo_balance("balance-left", -100)
        stereo_right = render_stereo_balance("balance-right", 100)
        if not all(abs(stereo_center[index]) > 1e-5 for index in (0, 1, 16, 17)):
            raise AssertionError("Rhythm Tap Balance fixture must exercise stereo dry and wet audio")
        for frame in range(64):
            offset = frame * 2
            if (abs(stereo_left[offset] - stereo_center[offset]) > 1e-6 or
                    abs(stereo_left[offset + 1]) > 1e-7 or
                    abs(stereo_right[offset]) > 1e-7 or
                    abs(stereo_right[offset + 1] - stereo_center[offset + 1]) > 1e-6):
                raise AssertionError(
                    "Rhythm Tap Balance endpoints must preserve the favored channel "
                    f"and mute the opposite channel at frame {frame}"
                )

        quantized_source = root / "quantized-impulse.wav"
        quantized_output = root / "quantized-rhythm-tap.wav"
        quantized_samples = [30000] + [0] * 1099
        write_pcm16(quantized_source, sample_rate, quantized_samples)
        quantized_result = subprocess.run(
            [
                str(executable), "render", str(quantized_source),
                str(quantized_output), "--rhythm-tap-delay",
                "--rhythm-tap-repeat-count", "1",
                "--rhythm-tap-time", "1", "1",
                "--rhythm-tap-quantize", "sixteenth",
                "--rhythm-tap-tempo-bpm", "120",
                "--rhythm-tap-feedback-percent", "0",
                "--rhythm-tap-mix", "100", "--rhythm-tap-mono", "on",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        if "frames=1100" not in quantized_result.stdout:
            raise AssertionError(
                f"Quantized Rhythm Tap CLI did not render all frames: {quantized_result.stdout}"
            )
        quantized_data = quantized_output.read_bytes()
        quantized = struct.unpack(
            "<" + "f" * len(quantized_samples), quantized_data[44:]
        )
        if quantized[1000] < 0.5:
            raise AssertionError(
                "Sixteenth-note Rhythm Tap at 120 BPM should echo at 125 ms; "
                f"sample 1000 was {quantized[1000]}"
            )

        invalid = subprocess.run(
            [
                str(executable), "render", str(source), str(root / "invalid.wav"),
                "--rhythm-tap-delay", "--rhythm-tap-repeat-count", "11",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if invalid.returncode == 0 or "1..10" not in invalid.stderr:
            raise AssertionError(
                "Rhythm Tap CLI should reject repeat counts outside 1..10: "
                f"status={invalid.returncode}, stderr={invalid.stderr!r}"
            )
        invalid_gain = subprocess.run(
            [
                str(executable), "render", str(source),
                str(root / "invalid-input-gain.wav"),
                "--rhythm-tap-delay", "--rhythm-tap-input-gain-db", "13",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if invalid_gain.returncode == 0 or "-24..12 dB" not in invalid_gain.stderr:
            raise AssertionError(
                "Rhythm Tap CLI should reject input gain outside -24..12 dB: "
                f"status={invalid_gain.returncode}, stderr={invalid_gain.stderr!r}"
            )
        invalid_balance = subprocess.run(
            [
                str(executable), "render", str(source),
                str(root / "invalid-balance.wav"),
                "--rhythm-tap-delay", "--rhythm-tap-balance-percent", "101",
            ],
            capture_output=True, text=True, check=False,
        )
        if (invalid_balance.returncode == 0 or
                "within -100..100 percent" not in invalid_balance.stderr):
            raise AssertionError(
                "Rhythm Tap CLI should reject Balance outside ±100%: "
                f"status={invalid_balance.returncode}, stderr={invalid_balance.stderr!r}"
            )
        invalid_global_offset = subprocess.run(
            [
                str(executable), "render", str(source),
                str(root / "invalid-global-mix-offset.wav"),
                "--rhythm-tap-delay", "--rhythm-tap-global-mix-offset-pp", "51",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if (invalid_global_offset.returncode == 0 or
                "within -50..50 pp" not in invalid_global_offset.stderr):
            raise AssertionError(
                "Rhythm Tap CLI should reject Global Mix offsets outside ±50 pp: "
                f"status={invalid_global_offset.returncode}, "
                f"stderr={invalid_global_offset.stderr!r}"
            )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", type=Path, required=True)
    args = parser.parse_args()
    check_bass_attack_softener(args.executable.resolve())
    check_pick_burst(args.executable.resolve())
    check_render(args.executable.resolve())
    check_convolution_reverb(args.executable.resolve())
    check_five_band_parametric_eq(args.executable.resolve())
    check_room_reverb(args.executable.resolve())
    check_hall_reverb(args.executable.resolve())
    check_plate_reverb(args.executable.resolve())
    check_spring_reverb(args.executable.resolve())
    check_auto_swell(args.executable.resolve())
    check_rotary_speaker(args.executable.resolve())
    check_ring_modulator(args.executable.resolve())
    check_tape_echo(args.executable.resolve())
    check_octave_fuzz(args.executable.resolve())
    check_octave_divider(args.executable.resolve())
    check_double_take(args.executable.resolve())
    check_eq5_graphic(args.executable.resolve())
    check_optical_tremolo(args.executable.resolve())
    check_fractal_bias_trem(args.executable.resolve())
    check_vibratone(args.executable.resolve())
    check_stereo_crossover(args.executable.resolve())
    check_rhythmic_slicer(args.executable.resolve())
    check_step_filter(args.executable.resolve())
    check_notch_filter(args.executable.resolve())
    check_reverse_delay(args.executable.resolve())
    check_ducking_delay(args.executable.resolve())
    check_modulated_delay(args.executable.resolve())
    check_filtered_delay(args.executable.resolve())
    check_resonant_delay(args.executable.resolve())
    check_harmonic_tremolo(args.executable.resolve())
    check_auto_swell_delay(args.executable.resolve())
    check_sweep_delay(args.executable.resolve())
    check_formant_filter(args.executable.resolve())
    check_harmonic_resonator(args.executable.resolve())
    check_bit_crusher(args.executable.resolve())
    check_multiband_compressor(args.executable.resolve())
    check_pitch_shifter(args.executable.resolve())
    check_pre_pedal_pitch(args.executable.resolve())
    check_delay_time_modes(args.executable.resolve())
    check_bbd_style_delay(args.executable.resolve())
    check_tape_echo_delay(args.executable.resolve())
    check_ping_pong_delay(args.executable.resolve())
    check_independent_dual_delay(args.executable.resolve())
    check_multitap_delay(args.executable.resolve())
    check_multi_delay_echo_drive(args.executable.resolve())
    check_multi_delay_kill_dry(args.executable.resolve())
    check_tape_heads_delay(args.executable.resolve())
    check_rhythm_tap_delay(args.executable.resolve())
    check_chorus(args.executable.resolve())
    check_chorus_tempo_sync(args.executable.resolve())
    check_chorus_voice_count(args.executable.resolve())
    check_chorus_lfo_phase(args.executable.resolve())
    check_chorus_delay_range(args.executable.resolve())
    check_dimension_chorus(args.executable.resolve())
    check_triple_double_chorus(args.executable.resolve())
    check_four_band_resonator(args.executable.resolve())
    check_diatonic_harmonizer(args.executable.resolve())
    check_fractal_diatonic_harmonizer(args.executable.resolve())
    check_fractal_chromatic_pitch(args.executable.resolve())
    check_pitch_arpeggiator(args.executable.resolve())
    check_mono_guitar_synth(args.executable.resolve())
    check_note_generator(args.executable.resolve())
    check_fractal_three_voice_synth(args.executable.resolve())
    check_enhancer(args.executable.resolve())
    check_adt_spread(args.executable.resolve())
    check_pitch_feedback_delay(args.executable.resolve())
    check_feedback_generator(args.executable.resolve())
    check_feedbacker(args.executable.resolve())
    check_grain_delay(args.executable.resolve())
    check_plex_delay(args.executable.resolve())
    check_celestial_reverb(args.executable.resolve())
    check_cloud_reverb(args.executable.resolve())
    check_three_stage_distortion(args.executable.resolve())
    check_flanger(args.executable.resolve())
    check_manual_thru_zero_flanger(args.executable.resolve())
    check_phaser(args.executable.resolve())
    check_tremolo_lfo_clip(args.executable.resolve())
    check_tremolo_duty_cycle(args.executable.resolve())
    check_vibrato(args.executable.resolve())
    check_compressor(args.executable.resolve())
    check_new_effect_modules(args.executable.resolve())
    check_noise_gate(args.executable.resolve())
    check_clean_boost(args.executable.resolve())
    check_overdrive(args.executable.resolve())
    check_mid_overdrive(args.executable.resolve())
    check_high_gain_distortion(args.executable.resolve())
    check_round_fuzz(args.executable.resolve())
    check_envelope_wah(args.executable.resolve())
    check_pcm24_padding(args.executable.resolve())
    check_malformed_pcm24_rejected(args.executable.resolve())
    check_channel_conversion(args.executable.resolve())
    check_delay_trails_on_bypass(args.executable.resolve())
    check_standard_delay_sixteen_second_range(args.executable.resolve())
    print("Offline render CLI tests passed: PCM16 gain/compressors/gate/clean boost/transparent, mid-focused/high-gain/round fuzz/envelope wah, optical/FET and multiband compressors, three- and five-band parametric, guitar/bass graphic and shelf/tilt EQs/Tone Tilt, Stereoizer/ADT Spread, Room/Hall/Plate/Spring/Shimmer/Celestial Reverb, Auto Swell, Rotary Speaker, Ring Modulator, Tape Echo, Octave Fuzz and Octave Divider, Double Take, Rhythmic Slicer, Step Filter, static Notch and Formant Filters, reverse/ducking/modulated/pitch-feedback/Rhythm Tap delay, Standard Delay at 16 seconds, Feedback Generator, free/tempo-synced/ping-pong/independent dual/multi-tap/tape-head delay, chorus/Dimension Chorus/flanger/manual through-zero flanger/phaser/Tremolo LFO Clip/Duty Cycle/vibrato/pitch shifting and pre-pedal pitch modes, Diatonic Harmonizer, Fractal Diatonic Harmonizer defaults, Fractal Chromatic Pitch Dual/Quad/Quad Chromatic Delay modes, Pitch Arpeggiator, Mono Guitar Synth, free-running Note Generator, Grain Delay, mono/stereo conversion, padded PCM24 input, and malformed alignment rejection.")


if __name__ == "__main__":
    main()
