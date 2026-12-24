from __future__ import annotations

import hashlib
import os
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import cleanup_reviewed_scratch  # noqa: E402


class ReviewedScratchCleanupTests(unittest.TestCase):
    def test_plan_reports_exact_owned_file(self) -> None:
        with tempfile.TemporaryDirectory(prefix="multifx-cleanup-test-") as directory:
            path = Path(directory) / "review.log"
            contents = b"owned disposable test log\n"
            path.write_bytes(contents)

            plan = cleanup_reviewed_scratch.inspect_scratch_path(str(path))

            self.assertEqual(plan["path"], str(path.resolve()))
            self.assertEqual(plan["size_bytes"], len(contents))
            self.assertEqual(plan["sha256"], hashlib.sha256(contents).hexdigest())
            self.assertEqual(plan["owner_uid"], os.getuid())

    def test_apply_removes_only_matching_reviewed_file(self) -> None:
        with tempfile.TemporaryDirectory(prefix="multifx-cleanup-test-") as directory:
            path = Path(directory) / "review.log"
            contents = b"reviewed bytes\n"
            path.write_bytes(contents)

            result = cleanup_reviewed_scratch.remove_reviewed_scratch_path(
                str(path), len(contents), hashlib.sha256(contents).hexdigest(),
            )

            self.assertFalse(path.exists())
            self.assertEqual(result["size_bytes"], len(contents))

    def test_apply_preserves_file_when_content_changes(self) -> None:
        with tempfile.TemporaryDirectory(prefix="multifx-cleanup-test-") as directory:
            path = Path(directory) / "review.log"
            path.write_bytes(b"before review\n")
            plan = cleanup_reviewed_scratch.inspect_scratch_path(str(path))
            path.write_bytes(b"changed after plan\n")

            with self.assertRaisesRegex(ValueError, "differs from the reviewed plan"):
                cleanup_reviewed_scratch.remove_reviewed_scratch_path(
                    str(path), int(plan["size_bytes"]), str(plan["sha256"]),
                )
            self.assertTrue(path.exists())

    def test_rejects_symlink_and_paths_outside_tmp(self) -> None:
        with tempfile.TemporaryDirectory(prefix="multifx-cleanup-test-") as directory:
            target = Path(directory) / "target.log"
            link = Path(directory) / "link.log"
            target.write_bytes(b"do not remove through a link\n")
            link.symlink_to(target)

            with self.assertRaisesRegex(ValueError, "regular file"):
                cleanup_reviewed_scratch.inspect_scratch_path(str(link))
            with self.assertRaisesRegex(ValueError, "inside /tmp"):
                cleanup_reviewed_scratch.inspect_scratch_path(str(ROOT / "README.md"))
            self.assertTrue(target.exists())

    def test_apply_removes_reviewed_empty_directory(self) -> None:
        with tempfile.TemporaryDirectory(prefix="multifx-cleanup-test-") as parent:
            path = Path(parent) / "empty"
            path.mkdir()
            plan = cleanup_reviewed_scratch.inspect_scratch_path(str(path))

            result = cleanup_reviewed_scratch.remove_reviewed_scratch_path(
                str(path), int(plan["size_bytes"]), str(plan["sha256"]),
            )

            self.assertFalse(path.exists())
            self.assertEqual(result["kind"], "empty_directory")

    def test_rejects_nonempty_directory(self) -> None:
        with tempfile.TemporaryDirectory(prefix="multifx-cleanup-test-") as parent:
            path = Path(parent) / "not-empty"
            path.mkdir()
            (path / "keep.txt").write_text("preserved", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "must be empty"):
                cleanup_reviewed_scratch.inspect_scratch_path(str(path))


if __name__ == "__main__":
    unittest.main()
