"""Automated safety and CLI tests for user-provided LAME MP3 export."""

from __future__ import annotations

import hashlib
import errno
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
import wave
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import export_mp3
from export_mp3 import ExportCancelled, ExportError, encode_mp3, validate_mp3


def make_mp3_frames(count: int = 2) -> bytes:
    header = bytes.fromhex("ff fbd0 64")
    frame_length = 835  # MPEG-1 Layer III, 256 kbit/s, 44.1 kHz, no padding.
    frame = header + bytes(frame_length - len(header))
    return frame * count


def write_wav(path: Path, *, rate: int = 48000, channels: int = 2, frames: int = 4800) -> None:
    with wave.open(str(path), "wb") as output:
        output.setnchannels(channels)
        output.setsampwidth(2)
        output.setframerate(rate)
        output.writeframes(bytes(frames * channels * 2))


class Mp3ExportTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory(prefix="multifx-mp3-test-")
        self.root = Path(self.temporary.name)
        self.input = self.root / "session with spaces.wav"
        self.output = self.root / "rendered audio.mp3"
        write_wav(self.input)
        self.input_hash = hashlib.sha256(self.input.read_bytes()).hexdigest()

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def encoder(self, body: str) -> tuple[str, tuple[str, ...]]:
        script = self.root / "fake encoder.py"
        script.write_text(body, encoding="utf-8")
        return sys.executable, (str(script),)

    def assert_no_staging_left(self) -> None:
        self.assertEqual(list(self.root.glob(".multifx-mp3-*")), [])

    def test_success_uses_explicit_cbr_arguments_and_preserves_wav(self) -> None:
        executable, prefix = self.encoder(
            "from pathlib import Path\n"
            "import sys\n"
            "args=sys.argv[1:]\n"
            "assert args[0:4] == ['--quiet','--cbr','-b','256']\n"
            "Path(args[-1]).write_bytes(bytes.fromhex('ff fbd0 64') + bytes(831) + "
            "bytes.fromhex('ff fbd0 64') + bytes(831))\n"
        )
        result = encode_mp3(self.input, self.output, executable, prefix)
        self.assertEqual(result, self.output)
        self.assertGreater(self.output.stat().st_size, 1_600)
        self.assertEqual(hashlib.sha256(self.input.read_bytes()).hexdigest(), self.input_hash)
        self.assert_no_staging_left()

    def test_existing_destination_is_never_overwritten(self) -> None:
        self.output.write_bytes(b"keep this existing file")
        executable, prefix = self.encoder("raise SystemExit(91)\n")
        with self.assertRaises(ExportError):
            encode_mp3(self.input, self.output, executable, prefix)
        self.assertEqual(self.output.read_bytes(), b"keep this existing file")
        self.assert_no_staging_left()

    def test_nonzero_encoder_exit_preserves_output(self) -> None:
        executable, prefix = self.encoder("raise SystemExit(7)\n")
        with self.assertRaises(ExportError):
            encode_mp3(self.input, self.output, executable, prefix)
        self.assertFalse(self.output.exists())
        self.assertEqual(hashlib.sha256(self.input.read_bytes()).hexdigest(), self.input_hash)
        self.assert_no_staging_left()

    def test_malformed_encoder_output_is_rejected(self) -> None:
        executable, prefix = self.encoder(
            "from pathlib import Path\nimport sys\nPath(sys.argv[-1]).write_bytes(b'not mp3')\n"
        )
        with self.assertRaises(ExportError):
            encode_mp3(self.input, self.output, executable, prefix)
        self.assertFalse(self.output.exists())
        self.assert_no_staging_left()

    def test_cancel_stops_child_and_removes_temporary_output(self) -> None:
        executable, prefix = self.encoder(
            "import time\ntime.sleep(30)\n"
        )
        cancelled = threading.Event()
        timer = threading.Timer(0.1, cancelled.set)
        timer.start()
        try:
            with self.assertRaises(ExportCancelled):
                encode_mp3(self.input, self.output, executable, prefix, cancelled.is_set)
        finally:
            timer.cancel()
        self.assertFalse(self.output.exists())
        self.assert_no_staging_left()

    def test_invalid_wav_and_output_suffix_are_rejected_before_launch(self) -> None:
        bad_input = self.root / "broken.wav"
        bad_input.write_bytes(b"bad")
        executable, prefix = self.encoder("raise SystemExit(91)\n")
        with self.assertRaises(ExportError):
            encode_mp3(bad_input, self.output, executable, prefix)
        with self.assertRaises(ExportError):
            encode_mp3(self.input, self.root / "rendered.bin", executable, prefix)
        self.assertFalse(self.output.exists())
        self.assert_no_staging_left()

    def test_mp3_frame_validation_rejects_truncated_or_unknown_data(self) -> None:
        valid = self.root / "valid.mp3"
        valid.write_bytes(make_mp3_frames())
        validate_mp3(valid)
        valid.write_bytes(make_mp3_frames(1)[:-1])
        with self.assertRaises(ExportError):
            validate_mp3(valid)
        valid.write_bytes(b"not an mp3 stream")
        with self.assertRaises(ExportError):
            validate_mp3(valid)

    def test_windows_link_failure_uses_the_no_replace_rename_route(self) -> None:
        staged = self.root / "staged.mp3"
        staged.write_bytes(make_mp3_frames())
        target = self.root / "published.mp3"
        with (
            mock.patch.object(export_mp3.os, "name", "nt"),
            mock.patch.object(
                export_mp3.os,
                "link",
                side_effect=OSError(errno.EPERM, "hard links unavailable"),
            ),
            mock.patch.object(export_mp3.os, "rename") as rename,
        ):
            export_mp3._publish_no_replace(staged, target)
        rename.assert_called_once_with(staged, target)


if __name__ == "__main__":
    unittest.main()
