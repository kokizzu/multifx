from __future__ import annotations

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import mark_reviewed_scratch  # noqa: E402


class ReviewedScratchMarkTests(unittest.TestCase):
    def test_exact_apply_marks_reviewed_destination(self) -> None:
        with tempfile.TemporaryDirectory(prefix="multifx-mark-test-") as directory:
            path = Path(directory) / "capture.png"
            path.write_bytes(b"image bytes")

            result = mark_reviewed_scratch.mark_reviewed_scratch_path(
                str(path), path.stat().st_size, hashlib.sha256(path.read_bytes()).hexdigest(),
            )

            self.assertEqual(Path(str(result["reviewed_path"])).name, "capture-revied.png")
            self.assertFalse(path.exists())
            self.assertEqual(Path(str(result["reviewed_path"])).read_bytes(), b"image bytes")

    def test_preserves_source_when_digest_does_not_match(self) -> None:
        with tempfile.TemporaryDirectory(prefix="multifx-mark-test-") as directory:
            path = Path(directory) / "capture.png"
            path.write_bytes(b"image bytes")

            with self.assertRaisesRegex(ValueError, "SHA-256"):
                mark_reviewed_scratch.mark_reviewed_scratch_path(str(path), path.stat().st_size, "0" * 64)
            self.assertTrue(path.exists())
            self.assertFalse(path.with_name("capture-revied.png").exists())

    def test_refuses_existing_reviewed_destination(self) -> None:
        with tempfile.TemporaryDirectory(prefix="multifx-mark-test-") as directory:
            path = Path(directory) / "capture.png"
            destination = Path(directory) / "capture-revied.png"
            path.write_bytes(b"keep source")
            destination.write_bytes(b"keep existing")

            with self.assertRaisesRegex(ValueError, "already exists"):
                mark_reviewed_scratch.mark_reviewed_scratch_path(
                    str(path), path.stat().st_size, hashlib.sha256(path.read_bytes()).hexdigest(),
                )
            self.assertEqual(path.read_bytes(), b"keep source")
            self.assertEqual(destination.read_bytes(), b"keep existing")

    def test_rejects_already_marked_source(self) -> None:
        with tempfile.TemporaryDirectory(prefix="multifx-mark-test-") as directory:
            path = Path(directory) / "capture-revied.png"
            path.write_bytes(b"already reviewed")
            with self.assertRaisesRegex(ValueError, "already has"):
                mark_reviewed_scratch.reviewed_destination(path)


if __name__ == "__main__":
    unittest.main()
