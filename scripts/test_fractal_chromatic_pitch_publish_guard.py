#!/usr/bin/env python3
"""Tests stale-plan rejection and publication dispatch for Fractal pitch."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import Mock


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from publish_fractal_chromatic_pitch_checkpoint import (  # noqa: E402
    dispatch_publish,
    verify_real_index_unchanged,
    verify_reviewed_plan,
    verify_worktree_unchanged,
)
from publish_checkpoint import (  # noqa: E402
    CHECKPOINTS,
    FRACTAL_CHROMATIC_PITCH_CHECKPOINT_PATHS,
)


class FractalChromaticPitchPublishGuardTests(unittest.TestCase):
    def setUp(self) -> None:
        self.record = {
            "base_commit": "a" * 40,
            "branch": "main",
            "checkpoint": "fractal-chromatic-pitch",
            "paths": ["CMakeLists.txt", "brand/FRACTAL.md"],
            "patch_sha256": "b" * 64,
            "remote": "ssh://git@github.com/kokizzu/multifx.git",
        }

    def test_stale_base_hash_or_path_is_rejected(self):
        for key, value in (
            ("base_commit", "c" * 40),
            ("patch_sha256", "d" * 64),
            ("paths", ["CMakeLists.txt"]),
        ):
            with self.subTest(key=key):
                tampered = dict(self.record)
                tampered[key] = value
                with self.assertRaisesRegex(SystemExit, "reviewed base/hash/path"):
                    verify_reviewed_plan(tampered, self.record)

    def test_matching_review_dispatches_publish_once(self):
        publisher = Mock()
        dispatch_publish(publisher, self.record, dict(self.record))
        publisher.publish.assert_called_once_with("fractal-chromatic-pitch")

    def test_tampered_review_never_dispatches_publish(self):
        publisher = Mock()
        tampered = dict(self.record, patch_sha256="e" * 64)
        with self.assertRaises(SystemExit):
            dispatch_publish(publisher, tampered, self.record)
        publisher.publish.assert_not_called()

    def test_real_index_and_selected_worktree_must_remain_unchanged(self):
        verify_real_index_unchanged("index-before", "index-before")
        verify_worktree_unchanged({"brand/FRACTAL.md": "same"}, {"brand/FRACTAL.md": "same"})
        with self.assertRaisesRegex(SystemExit, "staging index changed"):
            verify_real_index_unchanged("before", "after")
        with self.assertRaisesRegex(SystemExit, "worktree files changed"):
            verify_worktree_unchanged({"brand/FRACTAL.md": "before"}, {"brand/FRACTAL.md": "after"})

    def test_publisher_registry_and_make_targets_use_scoped_wrapper(self):
        self.assertEqual(
            tuple(sorted(CHECKPOINTS["fractal-chromatic-pitch"][0])),
            tuple(sorted(FRACTAL_CHROMATIC_PITCH_CHECKPOINT_PATHS)),
        )
        make_text = (ROOT / "make/publish.mk").read_text(encoding="utf-8")
        self.assertIn(
            "scripts/publish_fractal_chromatic_pitch_checkpoint.py plan",
            make_text,
        )
        self.assertIn(
            "scripts/publish_fractal_chromatic_pitch_checkpoint.py publish",
            make_text,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
