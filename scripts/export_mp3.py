#!/usr/bin/env python3
"""Encode an already-rendered PCM16 WAV with an explicitly selected LAME binary."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import wave
from collections.abc import Callable, Sequence


MAX_INPUT_BYTES = 64 * 1024 * 1024
MAX_OUTPUT_BYTES = 64 * 1024 * 1024
MAX_DURATION_SECONDS = 300
SUPPORTED_SAMPLE_RATES = {8000, 11025, 12000, 16000, 22050, 24000, 32000, 44100, 48000}

MPEG1_LAYER3_KBPS = (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 0)
MPEG2_LAYER3_KBPS = (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160, 0)


class ExportError(RuntimeError):
    """A validation or encoder failure that preserved the requested output."""


class ExportCancelled(ExportError):
    """The user cancelled the external encoder process."""


def _validate_pcm16_wav(path: Path) -> None:
    try:
        info = path.stat()
        if not path.is_file() or info.st_size < 44 or info.st_size > MAX_INPUT_BYTES:
            raise ExportError("Input must be a regular PCM16 WAV no larger than 64 MiB.")
        with wave.open(str(path), "rb") as source:
            if source.getcomptype() != "NONE":
                raise ExportError("Compressed WAV input is not supported.")
            if source.getnchannels() not in (1, 2) or source.getsampwidth() != 2:
                raise ExportError("Input must be mono or stereo PCM16 WAV.")
            if source.getframerate() not in SUPPORTED_SAMPLE_RATES:
                raise ExportError("Input sample rate is not supported by the MP3 route.")
            if source.getnframes() <= 0:
                raise ExportError("Input WAV contains no audio frames.")
            if source.getnframes() > source.getframerate() * MAX_DURATION_SECONDS:
                raise ExportError("Input WAV exceeds the 5-minute export limit.")
    except ExportError:
        raise
    except (OSError, EOFError, wave.Error) as error:
        raise ExportError("Input is not a readable PCM16 WAV.") from error


def _encoder_path(value: str | os.PathLike[str]) -> Path:
    raw = Path(value)
    if not raw.is_absolute():
        raise ExportError("Pass an absolute path to the user-installed encoder.")
    try:
        path = raw.resolve(strict=True)
    except OSError as error:
        raise ExportError("The selected encoder does not exist or cannot be resolved.") from error
    if not path.is_file():
        raise ExportError("The selected encoder is not a regular file.")
    if os.name == "nt":
        if path.suffix.lower() != ".exe":
            raise ExportError("On Windows, select a LAME .exe file.")
    elif not os.access(path, os.X_OK):
        raise ExportError("The selected encoder is not executable.")
    return path


def _mp3_frame_length(header: bytes) -> int | None:
    if len(header) != 4:
        return None
    word = int.from_bytes(header, "big")
    if (word >> 21) != 0x7FF:
        return None

    version = (word >> 19) & 0b11
    layer = (word >> 17) & 0b11
    bitrate_index = (word >> 12) & 0b1111
    sample_rate_index = (word >> 10) & 0b11
    padding = (word >> 9) & 1
    if version == 0b01 or layer != 0b01 or sample_rate_index == 0b11:
        return None
    if bitrate_index in (0, 0b1111):
        return None

    sample_rates = (44100, 48000, 32000)
    sample_rate = sample_rates[sample_rate_index]
    bitrate_table = MPEG1_LAYER3_KBPS if version == 0b11 else MPEG2_LAYER3_KBPS
    if version == 0b10:
        sample_rate //= 2
    elif version == 0b00:
        sample_rate //= 4

    bitrate = bitrate_table[bitrate_index] * 1000
    coefficient = 144 if version == 0b11 else 72
    return (coefficient * bitrate) // sample_rate + padding


def validate_mp3(path: str | os.PathLike[str]) -> None:
    """Check ID3 bounds and a complete contiguous MPEG Layer III frame stream."""
    mp3 = Path(path)
    try:
        size = mp3.stat().st_size
        if not mp3.is_file() or size < 4 or size > MAX_OUTPUT_BYTES:
            raise ExportError("Encoder output is empty or exceeds the 64 MiB limit.")
        with mp3.open("rb") as source:
            prefix = source.read(10)
            position = 0
            if prefix[:3] == b"ID3":
                if len(prefix) < 10 or prefix[3] == 0xFF or any(byte & 0x80 for byte in prefix[6:10]):
                    raise ExportError("Encoder output has an invalid ID3 header.")
                tag_size = (
                    (prefix[6] << 21) | (prefix[7] << 14) |
                    (prefix[8] << 7) | prefix[9]
                )
                position = 10 + tag_size
                if position > size:
                    raise ExportError("Encoder output has a truncated ID3 tag.")

            frames = 0
            while position + 4 <= size:
                source.seek(position)
                header = source.read(4)
                if header[:3] == b"TAG" and size - position == 128:
                    position = size
                    break
                length = _mp3_frame_length(header)
                if length is None:
                    raise ExportError("Encoder output does not contain a valid MP3 frame stream.")
                if position + length > size:
                    raise ExportError("Encoder output contains a truncated MP3 frame.")
                position += length
                frames += 1

            if frames == 0:
                raise ExportError("Encoder output contains no complete MP3 frames.")
            if position != size:
                raise ExportError("Encoder output has invalid trailing data.")
    except ExportError:
        raise
    except OSError as error:
        raise ExportError("Encoder output could not be read for validation.") from error


def _stop_process(process: subprocess.Popen[bytes]) -> None:
    if process.poll() is not None:
        return
    try:
        process.terminate()
        process.wait(timeout=2.0)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
    except OSError:
        if process.poll() is None:
            process.kill()
            process.wait()


def _run_encoder(
    command: Sequence[str], cancelled: Callable[[], bool]
) -> None:
    if cancelled():
        raise ExportCancelled("MP3 export cancelled before encoding started.")
    try:
        process = subprocess.Popen(
            list(command),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            shell=False,
        )
    except OSError as error:
        raise ExportError("Could not start the selected MP3 encoder.") from error

    try:
        while True:
            if cancelled():
                _stop_process(process)
                raise ExportCancelled("MP3 export cancelled; the WAV and destination are intact.")
            try:
                result = process.wait(timeout=0.05)
                break
            except subprocess.TimeoutExpired:
                continue
    except KeyboardInterrupt as error:
        _stop_process(process)
        raise ExportCancelled("MP3 export cancelled; the WAV and destination are intact.") from error

    if result != 0:
        raise ExportError("The MP3 encoder failed; the WAV and destination are intact.")


def _publish_no_replace(staged: Path, target: Path) -> None:
    try:
        os.link(staged, target)
    except FileExistsError as error:
        raise ExportError("The destination already exists; it was not overwritten.") from error
    except OSError:
        if os.name == "nt":
            try:
                # Windows rename is atomic and fails when the destination exists.
                os.rename(staged, target)
                return
            except FileExistsError as exists_error:
                raise ExportError("The destination already exists; it was not overwritten.") from exists_error
            except OSError as rename_error:
                raise ExportError("Could not publish the validated MP3 without replacing a file.") from rename_error
        raise ExportError("Could not publish the validated MP3 without replacing a file.") from error


def encode_mp3(
    input_wav: str | os.PathLike[str],
    output_mp3: str | os.PathLike[str],
    encoder: str | os.PathLike[str],
    encoder_arguments: Sequence[str] = (),
    cancelled: Callable[[], bool] = lambda: False,
) -> Path:
    """Encode to a no-replace sibling target with bounded temporary storage."""
    source = Path(input_wav).resolve(strict=True)
    target_argument = Path(output_mp3).expanduser()
    if target_argument.suffix.lower() != ".mp3":
        raise ExportError("The output filename must end in .mp3.")
    target = target_argument.resolve(strict=False)
    if source == target:
        raise ExportError("Input WAV and MP3 output must be different files.")
    if not target.parent.is_dir():
        raise ExportError("The output directory must already exist.")
    try:
        os.lstat(target)
    except FileNotFoundError:
        pass
    except OSError as error:
        raise ExportError("The output destination cannot be inspected safely.") from error
    else:
        raise ExportError("The destination already exists; it was not overwritten.")

    _validate_pcm16_wav(source)
    encoder_path = _encoder_path(encoder)
    extra = tuple(str(argument) for argument in encoder_arguments)
    if any("\x00" in argument for argument in extra):
        raise ExportError("Encoder arguments cannot contain NUL bytes.")

    with tempfile.TemporaryDirectory(prefix=".multifx-mp3-", dir=target.parent) as temporary:
        staged = Path(temporary) / "encoded.mp3"
        command = (
            str(encoder_path), *extra, "--quiet", "--cbr", "-b", "256",
            str(source), str(staged),
        )
        _run_encoder(command, cancelled)
        validate_mp3(staged)
        _publish_no_replace(staged, target)
    return target


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--encoder", required=True, help="absolute path to the user-installed LAME executable")
    parser.add_argument("--input", required=True, help="already-rendered mono/stereo PCM16 WAV")
    parser.add_argument("--output", required=True, help="new .mp3 path; an existing file is never replaced")
    arguments = parser.parse_args(argv)
    started = time.monotonic()
    try:
        output = encode_mp3(arguments.input, arguments.output, arguments.encoder)
    except ExportCancelled as error:
        print(f"MP3 export cancelled: {error}", file=sys.stderr)
        return 130
    except (ExportError, OSError) as error:
        print(f"MP3 export failed: {error}", file=sys.stderr)
        return 1
    elapsed = time.monotonic() - started
    print(f"Wrote validated MP3 ({output.stat().st_size} bytes) in {elapsed:.3f} s.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
