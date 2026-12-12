#!/usr/bin/env python3
"""Generate tiny synthetic Ogg Opus fixtures for the C-Verb browser tests."""

from __future__ import annotations

import math
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import wave


ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "testdata" / "convolution_ir_opus"
SAMPLE_RATE = 48000


def write_pcm(path: Path, channels: int, frames: int, sample) -> None:
    with wave.open(str(path), "wb") as output:
        output.setnchannels(channels)
        output.setsampwidth(2)
        output.setframerate(SAMPLE_RATE)
        block = bytearray()
        for frame in range(frames):
            for channel in range(channels):
                value = max(-32768, min(32767, int(sample(frame, channel))))
                block.extend(struct.pack("<h", value))
        output.writeframes(block)


def encode(ffmpeg: str, source: Path, destination: Path, mapping_family: int | None) -> None:
    command = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(source),
        "-map_metadata", "-1", "-vn", "-c:a", "libopus", "-b:a", "96k",
        "-vbr", "off", "-application", "audio", "-frame_duration", "20",
    ]
    if mapping_family is not None:
        command.extend(("-mapping_family", str(mapping_family)))
    command.append(str(destination))
    subprocess.run(command, check=True)
    encoded = destination.read_bytes()
    if not encoded.startswith(b"OggS") or b"OpusHead" not in encoded:
        raise RuntimeError(f"Encoder did not produce Ogg Opus: {destination.name}")


def main() -> None:
    names = (
        "mono-pulse.opus",
        "six-channel.opus",
        "eight-channel.opus",
        "over-10-seconds.opus",
    )
    DESTINATION.mkdir(parents=True, exist_ok=True)
    existing = [DESTINATION / name for name in names if (DESTINATION / name).exists()]
    for path in existing:
        encoded = path.read_bytes()
        if not encoded.startswith(b"OggS") or b"OpusHead" not in encoded:
            raise SystemExit(f"Existing fixture is not Ogg Opus: {path}")
        print(f"{path.relative_to(ROOT)}: using existing {path.stat().st_size}-byte fixture")
    missing_names = set(names) - {path.name for path in existing}
    if not missing_names:
        return
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        raise SystemExit(
            "ffmpeg with the libopus encoder is required only to generate missing fixtures"
        )
    with tempfile.TemporaryDirectory(prefix=".tmp-opus-fixtures-",
                                     dir=DESTINATION) as temporary:
        temporary_path = Path(temporary)
        sources = (
            ("mono-pulse", 1, SAMPLE_RATE // 2, None,
             lambda frame, channel: {0: 24000, 240: 12000, 960: -6000}.get(frame, 0)),
            ("six-channel", 6, SAMPLE_RATE // 2, 1,
             lambda frame, channel: round(
                 (0.22 if channel == 0 else 0.18 if channel == 1 else 0.35)
                 * math.sin(2.0 * math.pi * (110.0 * (2 ** channel)) * frame / SAMPLE_RATE)
                 * 32767.0
             )),
            ("eight-channel", 8, SAMPLE_RATE // 2, 1,
             lambda frame, channel: round(
                 (0.22 if channel == 0 else 0.18 if channel == 1 else 0.35)
                 * math.sin(2.0 * math.pi * (55.0 * (2 ** channel)) * frame / SAMPLE_RATE)
                 * 32767.0
             )),
            ("over-10-seconds", 1, SAMPLE_RATE * 10 + SAMPLE_RATE // 8, None,
             lambda frame, channel: round(
                 0.08 * math.sin(2.0 * math.pi * 220.0 * frame / SAMPLE_RATE) * 32767.0
             )),
        )
        staged: list[tuple[Path, Path]] = []
        for name, channels, frames, mapping_family, sample in sources:
            final_path = DESTINATION / f"{name}.opus"
            if final_path.exists():
                continue
            wav_path = temporary_path / f"{name}.wav"
            opus_path = temporary_path / f"{name}.opus"
            write_pcm(wav_path, channels, frames, sample)
            encode(ffmpeg, wav_path, opus_path, mapping_family)
            staged.append((opus_path, final_path))
        for source, destination in staged:
            source.replace(destination)
    for name in names:
        path = DESTINATION / name
        print(f"{path.relative_to(ROOT)}: {path.stat().st_size} bytes")


if __name__ == "__main__":
    main()
