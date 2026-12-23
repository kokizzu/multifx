from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from deformer_practice import DeFormerPracticeError, DeFormerRunner, STEM_IDS


class FakeAudio:
    def __init__(self, channels: int, frames: int) -> None:
        self.shape = (channels, frames)

    def repeat(self, channels: int, _axis: int) -> "FakeAudio":
        return FakeAudio(channels * self.shape[0], self.shape[1])

    def mean(self, *, dim: int, keepdim: bool) -> "FakeAudio":
        if dim != 0 or not keepdim:
            raise AssertionError("fake mono reduction expected channel mean")
        return FakeAudio(1, self.shape[1])


class FakeApi:
    def __init__(self) -> None:
        self.loaded: list[tuple[str, str]] = []
        self.separate_calls = 0
        self.fail_after: str | None = None
        self.fail_read = False
        self.input_channels = 2

    def load_model(self, checkpoint: str, *, device: str) -> object:
        self.loaded.append((checkpoint, device))
        return object()

    def Separator(self, _model: object) -> SimpleNamespace:
        owner = self

        class FakeSeparator:
            def separate(self, _audio: FakeAudio, _sample_rate: int) -> dict[str, FakeAudio]:
                owner.separate_calls += 1
                # Reverse insertion order to assert the adapter emits the stable
                # published stem order rather than depending on mapping order.
                return {stem_id: FakeAudio(2, 88_200) for stem_id in reversed(STEM_IDS)}

        return SimpleNamespace(separate=FakeSeparator().separate)

    def read_audio(self, path: str) -> tuple[FakeAudio, int]:
        if self.fail_read:
            raise OSError("injected reader failure")
        if not Path(path).is_file():
            raise FileNotFoundError(path)
        return FakeAudio(self.input_channels, 88_200), 44_100

    def write_audio(self, path: Path, _audio: FakeAudio, _sample_rate: int) -> None:
        if self.fail_after == path.name:
            raise OSError("injected writer failure")
        path.write_bytes(b"RIFF" + b"\0" * 4 + b"WAVE" + b"\0" * 32 + path.stem.encode("ascii"))


class DeFormerPracticeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory(prefix="multifx-deformer-practice-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.deformer_root = self.root / "DeFormer"
        (self.deformer_root / "deformer").mkdir(parents=True)
        (self.deformer_root / "deformer" / "__init__.py").write_text("# test package\n")
        self.checkpoint = self.root / "deformer_s.pt"
        self.checkpoint.write_bytes(b"local mock checkpoint")
        self.input_path = self.root / "practice.wav"
        self.input_path.write_bytes(b"local mock audio")
        self.output_root = self.root / "sessions"
        self.output_root.mkdir()
        self.api = FakeApi()

    def make_runner(self, **kwargs) -> DeFormerRunner:
        return DeFormerRunner(
            self.deformer_root,
            self.checkpoint,
            "cpu",
            api=self.api,
            **kwargs,
        )

    def test_loads_only_absolute_local_checkpoint_and_returns_ordered_aligned_stems(self) -> None:
        runner = self.make_runner()
        result = runner.separate_file(self.input_path, self.output_root)

        self.assertEqual(self.api.loaded, [(str(self.checkpoint.resolve()), "cpu")])
        self.assertEqual(self.api.separate_calls, 1)
        self.assertEqual(result["sample_rate"], 44_100)
        self.assertEqual(result["channels"], 2)
        self.assertEqual(result["source_channels"], 2)
        self.assertEqual(result["frames"], 88_200)
        self.assertEqual(result["duration_seconds"], 2.0)
        expected_hash = hashlib.sha256(self.checkpoint.read_bytes()).hexdigest()
        self.assertEqual(result["checkpoint_sha256"], expected_hash)
        self.assertEqual(result["device"], "cpu")
        self.assertIsNone(result["model_accelerator_memory_bytes"])
        self.assertIsNone(result["peak_accelerator_memory_bytes"])
        self.assertIsInstance(result["peak_host_rss_bytes"], int)
        self.assertEqual([stem["id"] for stem in result["stems"]], list(STEM_IDS))
        self.assertEqual([stem["filename"] for stem in result["stems"]],
                         [f"{stem_id}.wav" for stem_id in STEM_IDS])
        self.assertTrue(all(Path(stem["path"]).is_file() for stem in result["stems"]))
        self.assertEqual(Path(result["session_directory"]).parent, self.output_root.resolve())
        self.assertGreater(result["separation_seconds"], -1.0)
        self.assertGreaterEqual(result["processing_seconds"], result["separation_seconds"])
        self.assertGreaterEqual(result["cpu_seconds"], 0.0)

    def test_mono_input_is_expanded_for_deformer_then_returned_as_aligned_mono(self) -> None:
        self.api.input_channels = 1
        runner = self.make_runner()
        result = runner.separate_file(self.input_path, self.output_root)

        self.assertEqual(result["source_channels"], 1)
        self.assertEqual(result["channels"], 1)
        self.assertEqual(result["frames"], 88_200)
        self.assertTrue(all(Path(stem["path"]).is_file() for stem in result["stems"]))

    def test_rejects_remote_checkpoint_url_before_loading_any_model(self) -> None:
        with self.assertRaisesRegex(DeFormerPracticeError, "URLs are not accepted"):
            DeFormerRunner(self.deformer_root, "https://example.invalid/deformer_s.pt", "cpu", api=self.api)
        self.assertEqual(self.api.loaded, [])

    def test_rejects_symlink_input_without_following_it(self) -> None:
        alias = self.root / "alias.wav"
        try:
            alias.symlink_to(self.input_path)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks are not available in this test environment")
        runner = self.make_runner()
        with self.assertRaisesRegex(DeFormerPracticeError, "regular file"):
            runner.separate_file(alias, self.output_root)
        self.assertEqual(self.api.separate_calls, 0)

    def test_rejects_oversized_input_without_creating_session_output(self) -> None:
        runner = self.make_runner(max_input_bytes=4)
        with self.assertRaisesRegex(DeFormerPracticeError, "input limit"):
            runner.separate_file(self.input_path, self.output_root)
        self.assertEqual(list(self.output_root.iterdir()), [])

    def test_rejects_output_over_budget_and_removes_only_new_session(self) -> None:
        sentinel = self.output_root / "keep-me.txt"
        sentinel.write_text("existing output")
        runner = self.make_runner(max_output_bytes=44)
        with self.assertRaisesRegex(DeFormerPracticeError, "output limit"):
            runner.separate_file(self.input_path, self.output_root)
        self.assertEqual(sentinel.read_text(), "existing output")
        self.assertEqual(list(self.output_root.iterdir()), [sentinel])

    def test_rejects_overlong_audio_after_decode_and_before_separation(self) -> None:
        runner = self.make_runner(max_duration_seconds=1.0)
        with self.assertRaisesRegex(DeFormerPracticeError, "configured limit"):
            runner.separate_file(self.input_path, self.output_root)
        self.assertEqual(self.api.separate_calls, 0)
        self.assertEqual(list(self.output_root.iterdir()), [])

    def test_failed_write_removes_only_new_session_and_preserves_existing_output(self) -> None:
        sentinel = self.output_root / "keep-me.txt"
        sentinel.write_text("existing output")
        self.api.fail_after = "piano.wav"
        runner = self.make_runner()
        with self.assertRaisesRegex(OSError, "injected writer failure"):
            runner.separate_file(self.input_path, self.output_root)
        self.assertEqual(sentinel.read_text(), "existing output")
        self.assertEqual(list(self.output_root.iterdir()), [sentinel])

    def test_failed_reader_does_not_leave_session_or_mask_original_error(self) -> None:
        sentinel = self.output_root / "keep-me.txt"
        sentinel.write_text("existing output")
        self.api.fail_read = True
        runner = self.make_runner()
        with self.assertRaisesRegex(OSError, "injected reader failure"):
            runner.separate_file(self.input_path, self.output_root)
        self.assertEqual(sentinel.read_text(), "existing output")
        self.assertEqual(list(self.output_root.iterdir()), [sentinel])

    def test_rejects_output_root_inside_repository(self) -> None:
        runner = self.make_runner()
        with self.assertRaisesRegex(DeFormerPracticeError, "outside the Multifx repository"):
            runner.separate_file(self.input_path, Path(__file__).resolve().parents[1])


if __name__ == "__main__":
    unittest.main()
