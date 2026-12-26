from __future__ import annotations

import hashlib
import os
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import mark_ui_reviewed_artifact  # noqa: E402


class MarkUIReviewedArtifactTests(unittest.TestCase):
    def test_marks_one_owned_png_and_preserves_contents(self) -> None:
        with tempfile.TemporaryDirectory(prefix="multifx-ui-review-test-") as directory:
            source = Path(directory) / "home-pending.png"
            content = b"reviewed screenshot bytes"
            source.write_bytes(content)

            result = mark_ui_reviewed_artifact.mark_reviewed(str(source))

            destination = Path(str(result["reviewed_path"]))
            self.assertEqual(destination, source.with_name("home-pending-revied.png"))
            self.assertFalse(source.exists())
            self.assertEqual(destination.read_bytes(), content)
            self.assertEqual(result["size_bytes"], len(content))
            self.assertEqual(result["sha256"], hashlib.sha256(content).hexdigest())
            self.assertEqual(result["owner_uid"], os.getuid())

    def test_refuses_existing_destination_without_overwriting(self) -> None:
        with tempfile.TemporaryDirectory(prefix="multifx-ui-review-test-") as directory:
            source = Path(directory) / "home.png"
            destination = Path(directory) / "home-revied.png"
            source.write_bytes(b"source")
            destination.write_bytes(b"keep")

            with self.assertRaisesRegex(ValueError, "already exists"):
                mark_ui_reviewed_artifact.mark_reviewed(str(source))
            self.assertEqual(source.read_bytes(), b"source")
            self.assertEqual(destination.read_bytes(), b"keep")

    def test_rejects_symlinks_and_non_png_files(self) -> None:
        with tempfile.TemporaryDirectory(prefix="multifx-ui-review-test-") as directory:
            target = Path(directory) / "home.png"
            link = Path(directory) / "linked.png"
            other = Path(directory) / "home.jpg"
            target.write_bytes(b"png")
            link.symlink_to(target)
            other.write_bytes(b"jpeg")

            with self.assertRaisesRegex(ValueError, "regular file"):
                mark_ui_reviewed_artifact.mark_reviewed(str(link))
            with self.assertRaisesRegex(ValueError, "unmarked PNG"):
                mark_ui_reviewed_artifact.mark_reviewed(str(other))
            self.assertTrue(target.exists())


if __name__ == "__main__":
    unittest.main()
