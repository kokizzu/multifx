#!/usr/bin/env python3
"""Guard the narrowly selected Fractal Bass Focus checkpoint."""

from __future__ import annotations

import sys
import hashlib
import json
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import checkpoint_line_selectors  # noqa: E402


class FractalTzfBassFocusSelectorTests(unittest.TestCase):
    def test_registered_selector_is_limited_to_bass_focus_paths(self) -> None:
        selectors = checkpoint_line_selectors.PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fractal-tzf-bass-focus"
        ]
        self.assertEqual(
            set(selectors),
            {
                "CMakeLists.txt",
                "include/tabletfx/effects/manual_thru_zero_flanger.hpp",
                "make/publish.mk",
                "scripts/checkpoint_line_selectors.py",
                "scripts/publish_checkpoint.py",
                "scripts/publish_isolated_checkpoint.py",
                "scripts/validate_research_state.py",
                "src/effects/manual_thru_zero_flanger.cpp",
                "src/web/wasm_chain.cpp",
                "web/app.js",
                "web/audio-worklet.js",
                "web/index.html",
            },
        )
        publisher_source = (
            ROOT / "scripts" / "publish_isolated_checkpoint.py"
        ).read_text(encoding="utf-8")
        self.assertIn('current["research_state_repair"] = (', publisher_source)
        self.assertIn("verify_partial_staging_without_merged_state", publisher_source)
        self.assertIn('set(staged_paths) - {"research-state.json"}', publisher_source)

    def test_app_selector_carries_bass_focus_and_preserves_shared_assertion_shape(self) -> None:
        app_selectors = repr(
            checkpoint_line_selectors.PARTIAL_CHECKPOINT_LINE_SELECTORS[
                "fractal-tzf-bass-focus"
            ]["web/app.js"]
        )
        self.assertIn("bassFocusDryReference", app_selectors)
        self.assertIn("bassFocusAmount", app_selectors)
        self.assertIn("length !== 19", app_selectors)
        self.assertIn("'line_count': 5", app_selectors)
        self.assertIn("'line_count': 9", app_selectors)
        self.assertIn("await captureContinuation(0.1, { startPlayback: true", app_selectors)
        self.assertIn("await captureContinuation(0.35, { startPlayback: false", app_selectors)
        self.assertIn("return captureContinuation(0.35, { startPlayback: false", app_selectors)
        app_source = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
        self.assertIn(
            'const manualTzfHint = manualTzfHints[1]?.textContent ?? "";',
            app_source,
        )
        self.assertNotIn("lfo_quantize", app_selectors)
        self.assertNotIn("length !== 82", app_selectors)

    def test_publisher_selectors_include_only_the_guarded_state_merge_support(self) -> None:
        selectors = checkpoint_line_selectors.PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fractal-tzf-bass-focus"
        ]
        self.assertIn("scripts/publish_isolated_checkpoint.py", selectors)
        isolated = repr(selectors["scripts/publish_isolated_checkpoint.py"])
        self.assertIn("research_state_repair", isolated)
        self.assertIn("FRACTAL_TZF_BASS_FOCUS_NAME", isolated)
        self.assertNotIn("lfo_quantize", isolated)
        validator = repr(selectors["scripts/validate_research_state.py"])
        self.assertIn("RESEARCH_STATE_PATH", validator)
        self.assertEqual(
            selectors["scripts/validate_research_state.py"],
            (
                "+import os",
                '-STATE_PATH = ROOT / "research-state.json"',
                '+STATE_PATH = Path(os.environ.get("RESEARCH_STATE_PATH", ROOT / "research-state.json"))',
            ),
        )

    def test_source_and_test_selectors_exclude_unrelated_quantize_work(self) -> None:
        selectors = checkpoint_line_selectors.PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fractal-tzf-bass-focus"
        ]
        selected = repr(selectors)
        self.assertIn("bass_focus_amount", selected)
        self.assertNotIn("lfo_quantize", selected)

    def test_native_regression_uses_an_exact_bass_focus_hunk_marker(self) -> None:
        import publish_checkpoint

        self.assertEqual(
            publish_checkpoint.PARTIAL_CHECKPOINT_HUNKS[
                "fractal-tzf-bass-focus"
            ]["tests/test_manual_thru_zero_flanger.cpp"],
            ("test_bass_focus_path_mix_boundaries_stereo_and_reset",),
        )

    def test_new_benchmark_is_a_single_reviewed_new_file_hunk(self) -> None:
        import publish_checkpoint

        benchmark = "apps/fractal_tzf_bass_focus_bench.cpp"
        markers = publish_checkpoint.PARTIAL_CHECKPOINT_HUNKS[
            "fractal-tzf-bass-focus"
        ][benchmark]
        self.assertEqual(markers, ("bass_focus_100_mix_50",))
        self.assertNotIn("lfo_quantize", repr(markers))
        base_entries = subprocess.run(
            ["git", "ls-tree", "-r", "HEAD", "--name-only", "--", benchmark],
            cwd=ROOT, check=True, capture_output=True, text=True,
        ).stdout.splitlines()
        self.assertEqual(base_entries, [])
        source_hash = hashlib.sha256((ROOT / benchmark).read_bytes()).hexdigest()
        self.assertEqual(
            source_hash,
            "9aa2c3a2c2bc9933c26233435154d4da60232be90b904b65ad6d32f3912d141c",
        )

    def test_research_merge_repairs_only_the_known_base_boundary(self) -> None:
        import publish_isolated_checkpoint

        bf_name = publish_isolated_checkpoint.FRACTAL_TZF_BASS_FOCUS_NAME
        chromatic_name = "Fractal FM9 Mark II Turbo — Chromatic Pitch"
        previous = {
            "name": "Fractal FM9 Mark II Turbo — Custom Shifter",
            "remaining": ["keep this prior record"],
        }
        chromatic = {"name": chromatic_name, "status": "keep this next record"}
        base = {
            "updated": "2026-12-02",
            "latest_audit": {"name": "old audit"},
            "current_checkpoint": {"name": "old checkpoint"},
            "previous_checkpoint": {"name": "older checkpoint"},
            "previous_checkpoint_commit": "old-sha",
            "continuation_cursor": {"task": "old task"},
            "capability_audit_cursor": {"task": "old capability"},
            "next_research": [{"device": "HeadRush Prime", "feature": "keep queue"}],
            "completed_checkpoints": [previous, chromatic],
            "active_goal_checkpoints": [{"name": "old active record"}],
            "preserved_metadata": {"nested": [1, 2, 3]},
        }
        local = dict(base)
        bf_record = {"name": bf_name, "status": "automated-complete"}
        local.update({
            "updated": "2026-12-03",
            "latest_audit": bf_record,
            "current_checkpoint": bf_record,
            "previous_checkpoint": chromatic,
            "continuation_cursor": {"task": "next general task"},
            "capability_audit_cursor": {"task": "next Fractal audit"},
            "completed_checkpoints": [previous, chromatic, bf_record],
            "active_goal_checkpoints": [{"name": "old active record"}, bf_record],
        })

        valid_base_text = json.dumps(base, ensure_ascii=False, indent=2)
        valid_boundary = publish_isolated_checkpoint.FRACTAL_TZF_BASS_FOCUS_REPAIRED_BOUNDARY
        broken_boundary = publish_isolated_checkpoint.FRACTAL_TZF_BASS_FOCUS_BROKEN_BOUNDARY
        self.assertEqual(valid_base_text.count(valid_boundary), 1)
        broken_base_text = valid_base_text.replace(valid_boundary, broken_boundary, 1)
        displaced_close = publish_isolated_checkpoint.FRACTAL_TZF_BASS_FOCUS_MALFORMED_TAIL
        valid_completed_tail = "\n    }\n  ],\n  \"active_goal_checkpoints\":"
        broken_completed_tail = displaced_close + "\n  \"active_goal_checkpoints\":"
        self.assertEqual(broken_base_text.count(valid_completed_tail), 1)
        broken_base_text = broken_base_text.replace(
            valid_completed_tail, broken_completed_tail, 1,
        )
        with self.assertRaises(json.JSONDecodeError):
            json.loads(broken_base_text)

        merged_text = publish_isolated_checkpoint.merge_fractal_tzf_bass_focus_research_state(
            broken_base_text, json.dumps(local, ensure_ascii=False), "base-sha",
        )
        merged = json.loads(merged_text)
        self.assertEqual(merged["completed_checkpoints"], [previous, chromatic, bf_record])
        self.assertEqual(
            [row["name"] for row in merged["completed_checkpoints"][:2]],
            [previous["name"], chromatic_name],
        )
        self.assertEqual(merged["active_goal_checkpoints"], [{"name": "old active record"}, bf_record])
        self.assertEqual(merged["previous_checkpoint_commit"], "base-sha")
        self.assertEqual(merged["next_research"], base["next_research"])
        self.assertEqual(merged["preserved_metadata"], base["preserved_metadata"])
        self.assertEqual(merged["capability_audit_cursor"], local["capability_audit_cursor"])

    def test_research_merge_rejects_missing_or_ambiguous_repair_boundary(self) -> None:
        import publish_isolated_checkpoint

        broken = publish_isolated_checkpoint.FRACTAL_TZF_BASS_FOCUS_BROKEN_BOUNDARY
        valid = publish_isolated_checkpoint.FRACTAL_TZF_BASS_FOCUS_REPAIRED_BOUNDARY
        fixture = valid
        self.assertEqual(fixture.count(valid), 1)
        valid_local = json.dumps({})
        missing_boundary = "unrelated"
        duplicated_boundary = broken + "\n" + broken
        for candidate in (missing_boundary, duplicated_boundary):
            with self.subTest(candidate=candidate[:24]):
                with self.assertRaisesRegex(SystemExit, "expected exactly one malformed research-state boundary"):
                    publish_isolated_checkpoint.merge_fractal_tzf_bass_focus_research_state(
                        candidate, valid_local, "base-sha",
                    )


if __name__ == "__main__":
    unittest.main(verbosity=2)
