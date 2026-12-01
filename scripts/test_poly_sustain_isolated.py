#!/usr/bin/env python3
"""Focused tests for the Poly Sustain isolated patch and state merge."""

from __future__ import annotations

import json
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from poly_sustain_isolated import (
    CHECKPOINT_NAME,
    SELECTORS,
    PATHS,
    merge_research_state,
    select_exact_line_operations,
)


class PolySustainIsolatedPlanTests(unittest.TestCase):
    def test_synthetic_publish_revalidates_plan_and_preserves_index(self):
        source_root = Path(__file__).resolve().parents[1]
        helper = Path(__file__).with_name("poly_sustain_isolated.py")

        def git(root: Path, *args: str) -> str:
            result = subprocess.run(
                ["git", *args], cwd=root, text=True, capture_output=True, check=False
            )
            if result.returncode:
                self.fail(f"git {' '.join(args)} failed: {result.stderr.strip()}")
            return result.stdout

        with tempfile.TemporaryDirectory(prefix="poly-sustain-publish-test-") as temp_dir:
            temp_root = Path(temp_dir)
            repo = temp_root / "repo"
            remote = temp_root / "origin.git"
            repo.mkdir()
            subprocess.run(
                ["git", "init", "--bare", "--initial-branch=main", str(remote)],
                text=True, capture_output=True, check=True,
            )
            git(repo, "init", "--initial-branch=main")
            git(repo, "config", "user.name", "Poly Sustain synthetic test")
            git(repo, "config", "user.email", "poly-sustain-test@example.invalid")

            tracked = set(git(source_root, "ls-files", "--", *PATHS).splitlines())
            for path in tracked:
                content = git(source_root, "show", f"HEAD:{path}")
                destination = repo / path
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_text(content, encoding="utf-8")
            git(repo, "add", "-A")
            git(repo, "commit", "-m", "synthetic reviewed base")
            git(repo, "remote", "add", "origin", str(remote))
            git(repo, "push", "-u", "origin", "main")

            for path in PATHS:
                source = source_root / path
                if not source.is_file():
                    self.fail(f"required synthetic fixture is missing: {path}")
                destination = repo / path
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(source.read_bytes())

            index_path = repo / ".git" / "index"
            index_before = hashlib.sha256(index_path.read_bytes()).hexdigest()
            plan_temp = temp_root / "plan-temp"
            publish_temp = temp_root / "publish-temp"
            plan_temp.mkdir()
            publish_temp.mkdir()
            env = os.environ.copy()
            env["POLY_SUSTAIN_REPO_ROOT"] = str(repo)
            env["POLY_SUSTAIN_SYNTHETIC_TEST"] = "1"
            env["POLY_SUSTAIN_SYNTHETIC_ROOT"] = str(temp_root)
            env["TMPDIR"] = str(plan_temp)

            planned = subprocess.run(
                [sys.executable, str(helper), "plan"], cwd=source_root, env=env,
                text=True, capture_output=True, check=False,
            )
            self.assertEqual(planned.returncode, 0, planned.stdout + planned.stderr)
            review_line = next(
                (line for line in planned.stdout.splitlines() if line.startswith("Review plan:")),
                None,
            )
            self.assertIsNotNone(review_line, planned.stdout)
            review_path = Path(review_line.split(":", 1)[1].strip())
            review = json.loads(review_path.read_text(encoding="utf-8"))
            self.assertIn("EFFECTS_MATRIX.md", review["paths"])
            self.assertEqual(review_path.parent.name, "poly-sustain-review-plans")
            self.assertEqual(
                review_path.name,
                f"multifx-poly-sustain-{review['base_commit'][:12]}-{review['patch_sha256'][:16]}.json",
            )
            self.assertEqual(hashlib.sha256(index_path.read_bytes()).hexdigest(), index_before)

            publish_env = env.copy()
            publish_env["TMPDIR"] = str(publish_temp)
            published = subprocess.run(
                [
                    "make", "-f", str(repo / "make" / "publish.mk"),
                    "isolated-poly-sustain-publish", f"PYTHON={sys.executable}",
                ],
                cwd=repo, env=publish_env, text=True, capture_output=True, check=False,
            )
            self.assertEqual(published.returncode, 0, published.stdout + published.stderr)
            pushed_sha = git(repo, "ls-remote", "origin", "refs/heads/main").split()[0]
            self.assertEqual(git(repo, "rev-parse", "HEAD").strip(), pushed_sha)
            commit_paths = tuple(sorted(
                path for path in git(repo, "show", "--format=", "--name-only", pushed_sha).splitlines()
                if path
            ))
            self.assertEqual(commit_paths, tuple(review["paths"]))
            self.assertEqual(hashlib.sha256(index_path.read_bytes()).hexdigest(), index_before)
            self.assertIn("Verified remote SHA:", published.stdout)

    def test_exact_selector_excludes_adjacent_benchmark_registration(self):
        diff = """diff --git a/CMakeLists.txt b/CMakeLists.txt
--- a/CMakeLists.txt
+++ b/CMakeLists.txt
@@ -1,0 +2,3 @@
+add_executable(tabletfx_other_bench apps/other_bench.cpp)
+add_executable(tabletfx_poly_sustain_bench apps/poly_sustain_bench.cpp)
+target_link_libraries(tabletfx_poly_sustain_bench PRIVATE tabletfx_core)
"""
        selected = select_exact_line_operations(diff, SELECTORS["CMakeLists.txt"])
        self.assertIn("+add_executable(tabletfx_poly_sustain_bench", selected)
        self.assertIn("+target_link_libraries(tabletfx_poly_sustain_bench", selected)
        self.assertNotIn("other_bench", selected)

    def test_local_span_selector_excludes_lines_after_marker(self):
        diff = """diff --git a/doc.md b/doc.md
--- a/doc.md
+++ b/doc.md
@@ -1,0 +2,4 @@
+start checkpoint
+selected detail
+end checkpoint
+neighboring work
"""
        selected = select_exact_line_operations(diff, ({"span": {
            "start": "+start checkpoint",
            "end": "+end checkpoint",
            "end_after_start": True,
        }},))
        self.assertIn("+selected detail", selected)
        self.assertNotIn("neighboring work", selected)

    def test_local_replacement_selector_maps_only_reviewed_line(self):
        diff = """diff --git a/doc.md b/doc.md
--- a/doc.md
+++ b/doc.md
@@ -4 +4 @@
-old checkpoint
+new checkpoint
"""
        selected = select_exact_line_operations(diff, ({"replace": {
            "before": "-old checkpoint",
            "current": "+new checkpoint",
            "selected": "+selected checkpoint",
        }},))
        self.assertIn("+selected checkpoint", selected)
        self.assertNotIn("+new checkpoint", selected)
        self.assertIn("-old checkpoint", selected)

    def test_state_merge_changes_only_date_and_poly_record(self):
        base = {
            "updated": "2026-12-01",
            "current_checkpoint": {"name": "Line 6 Tesselator", "cursor": 9},
            "queued_research": ["HeadRush", "Fender"],
            "active_goal_checkpoints": [{"name": "existing", "status": "base"}],
            "unrelated": {"preserve": True},
        }
        poly = {"name": CHECKPOINT_NAME, "status": "automated-complete"}
        local = {
            "updated": "2026-12-02",
            "current_checkpoint": {"name": "wrong local cursor", "cursor": 99},
            "queued_research": ["discarded local queue"],
            "active_goal_checkpoints": [
                {"name": "existing", "status": "local edit to unrelated record"},
                poly,
                {"name": "unrelated new row", "status": "do not copy"},
            ],
            "unrelated": {"preserve": False},
        }

        merged = json.loads(merge_research_state(
            json.dumps(base, ensure_ascii=False),
            json.dumps(local, ensure_ascii=False),
        ))
        expected = dict(base)
        expected["updated"] = "2026-12-02"
        expected["active_goal_checkpoints"] = [base["active_goal_checkpoints"][0], poly]
        self.assertEqual(merged, expected)

    def test_state_merge_preserves_unrelated_malformed_but_valid_formatting(self):
        base_text = (
            '{\n'
            '  "updated" : "2026-12-01",\n'
            '  "current_checkpoint" : { "name" : "Tesselator", "cursor" : 3 },\n'
            '  "queued_research" : ["Prime",  "Fender"],\n'
            '  "active_goal_checkpoints" : [\n'
            '    { "name" : "existing", "spacing" : [1,  2] }\n'
            '  ],\n'
            '  "unrelated" : { "keep" : true,  "values" : [ 3,4 ] }\n'
            '}\n'
        )
        poly = {"name": CHECKPOINT_NAME, "status": "automated-complete"}
        local_text = json.dumps({
            "updated": "2026-12-02",
            "current_checkpoint": {"name": "wrong local cursor", "cursor": 99},
            "queued_research": ["discard local queue"],
            "active_goal_checkpoints": [poly],
            "unrelated": {"keep": False},
        }, ensure_ascii=False)

        expected = base_text.replace(
            '"updated" : "2026-12-01"',
            '"updated" : "2026-12-02"',
            1,
        ).replace(
            '    { "name" : "existing", "spacing" : [1,  2] }\n  ],',
            '    { "name" : "existing", "spacing" : [1,  2] },\n'
            '    {\n'
            '      "name": "Line 6 Helix Stadium XL — Poly Sustain-inspired hold validation",\n'
            '      "status": "automated-complete"\n'
            '    }\n'
            '  ],',
            1,
        )
        self.assertEqual(merge_research_state(base_text, local_text), expected)

    def test_state_merge_replaces_only_existing_target_object_bytes(self):
        base_text = (
            '{\n'
            '  "updated" : "2026-12-01",\n'
            '  "active_goal_checkpoints" : [\n'
            '    { "name" : "Line 6 Helix Stadium XL — Poly Sustain-inspired hold validation", "status" : "old" },\n'
            '    { "name" : "other", "spacing" : [1,  2] }\n'
            '  ]\n'
            '}\n'
        )
        poly = {"name": CHECKPOINT_NAME, "status": "new"}
        local_text = json.dumps({
            "updated": "2026-12-02",
            "active_goal_checkpoints": [poly],
        }, ensure_ascii=False)
        expected = base_text.replace('"updated" : "2026-12-01"', '"updated" : "2026-12-02"', 1)
        expected = expected.replace(
            '{ "name" : "Line 6 Helix Stadium XL — Poly Sustain-inspired hold validation", "status" : "old" }',
            '{\n'
            '      "name": "Line 6 Helix Stadium XL — Poly Sustain-inspired hold validation",\n'
            '      "status": "new"\n'
            '    }',
            1,
        )
        self.assertEqual(merge_research_state(base_text, local_text), expected)

    def test_state_merge_rejects_duplicate_local_target_rows(self):
        base = {"updated": "2026-12-01", "active_goal_checkpoints": []}
        row = {"name": CHECKPOINT_NAME}
        local = {
            "updated": "2026-12-02",
            "active_goal_checkpoints": [row, dict(row)],
        }
        with self.assertRaisesRegex(ValueError, "expected one local Poly Sustain row"):
            merge_research_state(json.dumps(base), json.dumps(local))


if __name__ == "__main__":
    unittest.main(verbosity=2)
