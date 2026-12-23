#!/usr/bin/env python3
"""Tests for read-only staged checkpoint inspection."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from inspect_checkpoint_index import inspect_index, inspect_path_diffs


class InspectCheckpointIndexTest(unittest.TestCase):
    def test_reports_allowlisted_diff_and_outside_paths_without_mutating_index(self):
        with tempfile.TemporaryDirectory(prefix="checkpoint-index-test-") as temporary:
            repo = Path(temporary)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
            subprocess.run(
                ["git", "config", "user.email", "test@example.invalid"],
                cwd=repo,
                check=True,
            )
            (repo / "allowed.txt").write_text("before\n", encoding="utf-8")
            (repo / "outside.txt").write_text("before\n", encoding="utf-8")
            subprocess.run(
                ["git", "add", "allowed.txt", "outside.txt"], cwd=repo, check=True
            )
            subprocess.run(["git", "commit", "-qm", "base"], cwd=repo, check=True)

            (repo / "allowed.txt").write_text("after allowed\n", encoding="utf-8")
            (repo / "outside.txt").write_text("after outside\n", encoding="utf-8")
            subprocess.run(
                ["git", "add", "allowed.txt", "outside.txt"], cwd=repo, check=True
            )
            before_names = subprocess.run(
                ["git", "diff", "--cached", "--name-only"],
                cwd=repo,
                check=True,
                capture_output=True,
                text=True,
            ).stdout

            report = inspect_index(repo, ("allowed.txt",))

            after_names = subprocess.run(
                ["git", "diff", "--cached", "--name-only"],
                cwd=repo,
                check=True,
                capture_output=True,
                text=True,
            ).stdout
            self.assertEqual(before_names, after_names)
            self.assertEqual(report["staged_paths"], ["allowed.txt", "outside.txt"])
            self.assertEqual(report["outside_paths"], ["outside.txt"])
            self.assertIn("after allowed", report["cached_diff"])
            self.assertNotIn("after outside", report["cached_diff"])

    def test_separates_cached_and_worktree_diffs_without_index_mutation(self):
        with tempfile.TemporaryDirectory(prefix="checkpoint-index-split-test-") as temporary:
            repo = Path(temporary)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
            subprocess.run(
                ["git", "config", "user.email", "test@example.invalid"],
                cwd=repo,
                check=True,
            )
            source = repo / "web.js"
            source.write_text("const value = 0;\n", encoding="utf-8")
            subprocess.run(["git", "add", "web.js"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-qm", "base"], cwd=repo, check=True)

            source.write_text("const value = 1;\n", encoding="utf-8")
            subprocess.run(["git", "add", "web.js"], cwd=repo, check=True)
            source.write_text("const value = 2;\n", encoding="utf-8")
            staged_before = subprocess.run(
                ["git", "diff", "--cached", "--no-ext-diff", "--binary", "--", "web.js"],
                cwd=repo,
                check=True,
                capture_output=True,
                text=True,
            ).stdout
            worktree_before = subprocess.run(
                ["git", "diff", "--no-ext-diff", "--binary", "--", "web.js"],
                cwd=repo,
                check=True,
                capture_output=True,
                text=True,
            ).stdout

            report = inspect_path_diffs(repo, "web.js")

            self.assertEqual(report["cached_diff"], staged_before)
            self.assertEqual(report["worktree_diff"], worktree_before)
            self.assertIn("const value = 1;", report["cached_diff"])
            self.assertIn("const value = 2;", report["worktree_diff"])
            self.assertEqual(
                subprocess.run(
                    ["git", "diff", "--cached", "--no-ext-diff", "--binary", "--", "web.js"],
                    cwd=repo,
                    check=True,
                    capture_output=True,
                    text=True,
                ).stdout,
                staged_before,
            )


if __name__ == "__main__":
    unittest.main()
