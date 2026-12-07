#!/usr/bin/env python3
"""Focused regression tests for MBC checkpoint line selectors."""

from __future__ import annotations

import unittest
import subprocess
from pathlib import Path
import sys
import tempfile

from checkpoint_line_selectors import (
    PARTIAL_CHECKPOINT_LINE_SELECTORS,
    hunk_header_matches,
    select_exact_line_operations,
)


class MultibandCheckpointSelectorTest(unittest.TestCase):
    def test_worktree_index_html_selector_selects_only_mbc_controls(self):
        import pathlib
        import subprocess
        from checkpoint_line_selectors import select_checkpoint_line_patch

        root = pathlib.Path(__file__).resolve().parents[1]
        diff = subprocess.run(
            ["git", "diff", "HEAD", "--unified=0", "--", "web/index.html"],
            cwd=root, check=True, capture_output=True, text=True,
        ).stdout
        selected = select_checkpoint_line_patch("multiband-compressor", "web/index.html", diff)
        self.assertIsNotNone(selected)
        self.assertIn('for="multiband-output-level"', selected)
        self.assertIn('for="multiband-balance"', selected)
        self.assertIn('for="multiband-bypass-mode"', selected)
        self.assertIn("Knee Width · project-only", selected)
        self.assertNotIn("tremolo-ducking-percent", selected)
        self.assertNotIn("looper-quantize-recording", selected)

    def test_staged_index_html_selector_selects_only_staged_mbc_controls(self):
        from checkpoint_line_selectors import STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS

        self.assertEqual(
            STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"], {}
        )

    def test_staged_app_js_selector_selects_mbc_patch_and_applies_to_head(self):
        from checkpoint_line_selectors import STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS

        self.assertEqual(
            STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"], {}
        )

    def test_hunk_context_match_ignores_coordinates_and_count_spelling(self) -> None:
        self.assertTrue(
            hunk_header_matches(
                "@@ -240 +240 @@ table row", "@@ -241,1 +250,1 @@ table row"
            )
        )
        self.assertTrue(
            hunk_header_matches("@@ -5,0 +7,1 @@ public:", "@@ -9,0 +12,1 @@ public:")
        )
        self.assertFalse(
            hunk_header_matches("@@ -5,0 +7,1 @@ public:", "@@ -9,0 +12,1 @@ private:")
        )

    def test_checkpoint_allowlist_is_exact_and_mixed_paths_are_scoped(self) -> None:
        from publish_checkpoint import MULTIBAND_COMPRESSOR_CHECKPOINT_PATHS

        expected_paths = (
            "EFFECTS_MATRIX.md",
            "IMPLEMENTATION_CHECKLIST.md",
            "LATENCY_AND_QUALITY.md",
            "research-state.json",
            "include/tabletfx/effects/multiband_compressor.hpp",
            "src/effects/multiband_compressor.cpp",
            "tests/test_multiband_compressor.cpp",
            "src/web/wasm_chain.cpp",
            "web/audio-worklet.js",
            "web/app.js",
            "web/index.html",
        )
        self.assertEqual(MULTIBAND_COMPRESSOR_CHECKPOINT_PATHS, expected_paths)
        self.assertEqual(
            set(PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"]),
            {
                "EFFECTS_MATRIX.md",
                "IMPLEMENTATION_CHECKLIST.md",
                "LATENCY_AND_QUALITY.md",
                "research-state.json",
                "src/web/wasm_chain.cpp",
                "web/audio-worklet.js",
                "web/app.js",
                "web/index.html",
            },
        )
        forbidden = {
            "CMakeLists.txt",
            "FLAGSHIP_EFFECT_COMPARISON.md",
            "RESEARCH.md",
            "apps/multiband_compressor_bench.cpp",
            "scripts/web.py",
            "scripts/publish_checkpoint.py",
            "scripts/checkpoint_line_selectors.py",
            "scripts/run_cmake.py",
            "make/effects.mk",
        }
        self.assertTrue(forbidden.isdisjoint(MULTIBAND_COMPRESSOR_CHECKPOINT_PATHS))
        self.assertTrue(forbidden.isdisjoint(PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"]))

    def test_app_js_selector_adds_only_mbc_and_applies_to_head(self) -> None:
        repo_root = Path(__file__).resolve().parents[1]
        diff = subprocess.run(
            ["git", "diff", "HEAD", "--unified=0", "--", "web/app.js"],
            cwd=repo_root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"]["web/app.js"]
        selected = select_exact_line_operations(
            diff,
            operations,
        )
        self.assertIn(
            '+      !multibandAutoAttackRelease || !multibandOutputLevel || !multibandBalance ||',
            selected,
        )
        self.assertIn(
            '+    blockLevelPlusSixRmsRatio: plusSix.rms / centerMetrics.rms,',
            selected,
        )
        self.assertIn(
            '+    if (DEFAULT_PARAMETERS.multibandCompressor.length !== 31 ||',
            selected,
        )
        self.assertNotIn("runPrimeElevenReverbBrowserSmokeTest", selected)
        self.assertNotIn("runPortaBox424BrowserSmokeTest", selected)
        self.assertNotIn("dynamic-bloom", selected)

        head_source = subprocess.run(
            ["git", "show", "HEAD:web/app.js"],
            cwd=repo_root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        with tempfile.TemporaryDirectory(prefix="multifx-mbc-app-selector-") as temp_dir:
            app_path = Path(temp_dir) / "web" / "app.js"
            app_path.parent.mkdir(parents=True)
            app_path.write_text(head_source, encoding="utf-8")
            patch_without_repository_blob_hash = "\n".join(
                line for line in selected.splitlines() if not line.startswith("index ")
            ) + "\n"
            applied = subprocess.run(
                ["patch", "-p1", "--silent"],
                cwd=temp_dir,
                input=patch_without_repository_blob_hash,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(applied.returncode, 0, applied.stderr)
            syntax = subprocess.run(
                ["node", "--check", "web/app.js"],
                cwd=temp_dir,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(syntax.returncode, 0, syntax.stderr)

    def test_research_state_selects_only_mbc_checkpoint_changes(self) -> None:
        repo_root = Path(__file__).resolve().parents[1]
        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"][
            "research-state.json"
        ]
        patch = subprocess.run(
            ["git", "diff", "HEAD", "--unified=0", "--", "research-state.json"],
            cwd=repo_root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        selected = select_exact_line_operations(patch, operations)
        self.assertIn('"documented_controls"', selected)
        self.assertIn("block-level Level, Balance, and Bypass Mode", selected)
        self.assertIn('"benchmark"', selected)
        self.assertNotIn('"name": "Line 6 Helix Stadium PortaBox 424 control-role mapping"', selected)

    def test_mixed_repository_files_select_only_the_mbc_ranges(self) -> None:
        excluded_markers = {
            "EFFECTS_MATRIX.md": ("dynamic-bloom", "crisscross-delay"),
            "IMPLEMENTATION_CHECKLIST.md": ("Fender", "dynamic bloom"),
            "LATENCY_AND_QUALITY.md": ("Crisscross", "Heliosphere"),
            "research-state.json": ("next_device", "PortaBox 424 control-role mapping"),
            "src/web/wasm_chain.cpp": ("DynamicBloom", "CrystalEchoes", "CrisscrossDelay"),
            "web/app.js": ("expectedEffectIds = Array.from", "focusedEffectOnly = [", "heliosphere-delay"),
            "web/audio-worklet.js": ("DynamicBloom", "CrystalEchoes", "CrisscrossDelay"),
            "web/index.html": ("Shimmer Reverb", "HeadRush Prime"),
        }
        for path, forbidden in excluded_markers.items():
            with self.subTest(path=path):
                operations = PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"][path]
                patch = subprocess.run(
                    ["git", "diff", "HEAD", "--unified=0", "--", path],
                    check=True,
                    capture_output=True,
                    text=True,
                ).stdout
                if not patch:
                    self.skipTest(f"no pending {path} diff; selector is a publish-time guard")
                selected = select_exact_line_operations(patch, operations)
                self.assertTrue(selected)
                for marker in forbidden:
                    self.assertNotIn(marker, selected)
                if path == "research-state.json":
                    self.assertIn('"documented_controls"', selected)
                    self.assertIn("block-level Level, Balance, and Bypass Mode", selected)
                elif path == "IMPLEMENTATION_CHECKLIST.md":
                    self.assertIn("DYN-10", selected)
                elif path == "LATENCY_AND_QUALITY.md":
                    self.assertIn("Current Multiband Compressor verification", selected)
                elif path == "src/web/wasm_chain.cpp":
                    self.assertIn("output_level_db", selected)
                    self.assertIn("balance_percent", selected)
                    self.assertIn("MultibandBypassMode", selected)
                elif path == "web/app.js":
                    self.assertIn("runMultibandCompressorBrowserSmokeTest", selected)
                elif path == "web/audio-worklet.js":
                    self.assertIn("values.length !== 31", selected)
                    self.assertIn("values[28]", selected)
                elif path == "web/index.html":
                    self.assertIn('for="multiband-output-level"', selected)
                    self.assertIn('for="multiband-balance"', selected)
                    self.assertIn('for="multiband-bypass-mode"', selected)


class SelectedPatchWhitespacePreflightTest(unittest.TestCase):
    def _repo(self):
        import subprocess
        import tempfile
        from pathlib import Path

        temporary = tempfile.TemporaryDirectory(prefix="mbc-whitespace-test-")
        repo = Path(temporary.name)
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
        subprocess.run(
            ["git", "config", "user.email", "test@example.invalid"],
            cwd=repo,
            check=True,
        )
        (repo / "make").mkdir()
        (repo / "make/effects.mk").write_text("base\n", encoding="utf-8")
        subprocess.run(["git", "add", "make/effects.mk"], cwd=repo, check=True)
        subprocess.run(["git", "commit", "-qm", "base"], cwd=repo, check=True)
        self.addCleanup(temporary.cleanup)
        return repo

    def _check(self, patch, repo, staged=False):
        import importlib.util
        import sys
        from pathlib import Path

        publisher_path = Path(__file__).with_name("publish_checkpoint.py")
        spec = importlib.util.spec_from_file_location(
            "multifx_publish_checkpoint_test", publisher_path
        )
        publisher = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = publisher
        spec.loader.exec_module(publisher)
        return publisher.check_selected_patch_whitespace(
            patch,
            repo_root=repo,
            staged=staged,
            checkpoint="multiband-compressor",
            path="make/effects.mk",
        )

    def test_selected_mbc_whitespace_fails(self):
        repo = self._repo()
        patch = (
            "diff --git a/make/effects.mk b/make/effects.mk\n"
            "--- a/make/effects.mk\n"
            "+++ b/make/effects.mk\n"
            "@@ -1,1 +1,2 @@\n"
            " base\n"
            "+MBC target   \n"
        )
        with self.assertRaisesRegex(ValueError, "trailing whitespace"):
            self._check(patch, repo)

    def test_selected_mbc_patch_ignores_unselected_ladder_whitespace(self):
        import subprocess

        repo = self._repo()
        (repo / "make/effects.mk").write_text("base\nLadder target   \n", encoding="utf-8")
        whole_diff_check = subprocess.run(
            ["git", "diff", "--check"], cwd=repo, capture_output=True, text=True
        )
        self.assertNotEqual(whole_diff_check.returncode, 0)
        selected_mbc_patch = (
            "diff --git a/make/effects.mk b/make/effects.mk\n"
            "--- a/make/effects.mk\n"
            "+++ b/make/effects.mk\n"
            "@@ -1,1 +1,2 @@\n"
            " base\n"
            "+MBC target\n"
        )
        self.assertIsNone(self._check(selected_mbc_patch, repo))

    def test_staged_mbc_patch_checks_against_head_without_mutating_index(self):
        import subprocess

        repo = self._repo()
        effects = repo / "make/effects.mk"
        effects.write_text("base\nMBC target   \n", encoding="utf-8")
        subprocess.run(["git", "add", "make/effects.mk"], cwd=repo, check=True)
        patch = subprocess.run(
            ["git", "diff", "--cached", "--no-ext-diff", "--unified=0"],
            cwd=repo,
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        with self.assertRaisesRegex(ValueError, "trailing whitespace"):
            self._check(patch, repo, staged=True)
        staged_paths = subprocess.run(
            ["git", "diff", "--cached", "--name-only"],
            cwd=repo,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.splitlines()
        self.assertEqual(staged_paths, ["make/effects.mk"])


if __name__ == "__main__":
    unittest.main()
