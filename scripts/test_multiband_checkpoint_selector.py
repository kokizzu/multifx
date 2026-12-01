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
        self.assertIn("Auto Attack/Release uses faster times for faster transients", selected)
        self.assertIn('for="multiband-auto-attack-release"', selected)
        self.assertIn("project range −24…+24 dB", selected)
        self.assertNotIn("tremolo-ducking-percent", selected)
        self.assertNotIn("looper-quantize-recording", selected)

    def test_staged_index_html_selector_selects_only_staged_mbc_controls(self):
        import pathlib
        import subprocess
        from checkpoint_line_selectors import select_staged_checkpoint_line_patch

        root = pathlib.Path(__file__).resolve().parents[1]
        diff = subprocess.run(
            ["git", "diff", "--cached", "--unified=0", "--", "web/index.html"],
            cwd=root, check=True, capture_output=True, text=True,
        ).stdout
        selected = select_staged_checkpoint_line_patch("multiband-compressor", "web/index.html", diff)
        self.assertIsNotNone(selected)
        self.assertIn('for="multiband-auto-attack-release"', selected)
        self.assertIn("project range −24…+24 dB", selected)
        self.assertNotIn("Auto Attack/Release uses faster times for faster transients", selected)
        self.assertNotIn("tremolo-ducking-percent", selected)
        self.assertNotIn("looper-quantize-recording", selected)

    def test_staged_app_js_selector_selects_mbc_patch_and_applies_to_head(self):
        import pathlib
        import subprocess
        import tempfile
        from checkpoint_line_selectors import (
            STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS,
            select_staged_checkpoint_line_patch,
        )

        for operation in STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"]["web/app.js"]:
            if "range" in operation:
                selected_range = operation["range"]
                self.assertIsInstance(selected_range.get("hunk_header"), str)
                self.assertIsInstance(selected_range.get("start_index"), int)
                self.assertIsInstance(selected_range.get("end_index"), int)
                self.assertIsInstance(selected_range.get("sha256"), str)

        root = pathlib.Path(__file__).resolve().parents[1]
        diff = subprocess.run(
            ["git", "diff", "--cached", "--unified=0", "--", "web/app.js"],
            cwd=root, check=True, capture_output=True, text=True,
        ).stdout
        for operation in STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"]["web/app.js"]:
            if "range" in operation:
                self.assertEqual(len(operation["range"].get("sha256", "")), 64)
        selected = select_staged_checkpoint_line_patch("multiband-compressor", "web/app.js", diff)
        self.assertIsNotNone(selected)
        self.assertIn('+    const multibandCompressorFocusedOnly =', selected)
        self.assertIn('+      new URLSearchParams(location.search).get("selftest") === "multiband-compressor";', selected)
        self.assertIn('-    if (!focusedEffectOnly && (EFFECT_NAMES.length !== 135 || effectRows.length !== 135 ||', selected)
        self.assertIn('+    if (!focusedEffectOnly && !multibandCompressorFocusedOnly && (EFFECT_NAMES.length !== 135 || effectRows.length !== 135 ||', selected)
        self.assertNotIn("EFFECT_NAMES.length !== 139", selected)
        self.assertNotIn("expectedEffectIds =", selected)

        head_source = subprocess.run(
            ["git", "show", "HEAD:web/app.js"], cwd=root, check=True,
            capture_output=True, text=True,
        ).stdout
        with tempfile.TemporaryDirectory() as temporary:
            app_path = pathlib.Path(temporary) / "web" / "app.js"
            app_path.parent.mkdir()
            app_path.write_text(head_source)
            applied = subprocess.run(
                ["git", "apply", "--recount", "--unidiff-zero"], cwd=temporary, input=selected,
                check=False, text=True, capture_output=True,
            )
            self.assertEqual(
                applied.returncode, 0,
                applied.stderr + "\nHEAD lines 539-544: " + repr(head_source.splitlines()[538:544]) + "\n" + selected,
            )
            subprocess.run(["node", "--check", str(app_path)], check=True, capture_output=True, text=True)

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

    def test_cmake_selector_excludes_neighboring_targets(self) -> None:
        patch = """diff --git a/CMakeLists.txt b/CMakeLists.txt
--- a/CMakeLists.txt
+++ b/CMakeLists.txt
@@ -20,0 +21,4 @@
+add_executable(tabletfx_multiband_compressor_bench apps/multiband_compressor_bench.cpp)
+target_link_libraries(tabletfx_multiband_compressor_bench PRIVATE tabletfx_core)
+add_executable(tabletfx_dynamic_bloom_bench apps/dynamic_bloom_bench.cpp)
+target_link_libraries(tabletfx_dynamic_bloom_bench PRIVATE tabletfx_core)
"""
        selected = select_exact_line_operations(
            patch, PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"]["CMakeLists.txt"]
        )
        self.assertIn("tabletfx_multiband_compressor_bench", selected)
        self.assertNotIn("tabletfx_dynamic_bloom_bench", selected)

    def test_app_js_selector_adds_only_mbc_and_applies_to_head(self) -> None:
        repo_root = Path(__file__).resolve().parents[1]
        diff = subprocess.run(
            ["git", "diff", "HEAD", "--unified=0", "--", "web/app.js"],
            cwd=repo_root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        selected = select_exact_line_operations(
            diff,
            PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"]["web/app.js"],
        )
        self.assertIn('+    const multibandCompressorFocusedOnly =', selected)
        self.assertIn(
            '+      new URLSearchParams(location.search).get("selftest") === "multiband-compressor";',
            selected,
        )
        self.assertIn(
            '+    if (!focusedEffectOnly && !multibandCompressorFocusedOnly && '
            '(EFFECT_NAMES.length !== 135 || effectRows.length !== 135 ||',
            selected,
        )
        self.assertIn(
            '-    if (!focusedEffectOnly && (EFFECT_NAMES.length !== 135 || '
            'effectRows.length !== 135 ||',
            selected,
        )
        self.assertNotIn("const focusedEffectOnly =", selected)
        self.assertNotIn('Array.from({ length: 139 }', selected)
        self.assertNotIn("EFFECT_NAMES.length !== 139", selected)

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

    def test_research_state_selects_only_the_bounded_mbc_record(self) -> None:
        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"][
            "research-state.json"
        ]
        header = "@@ -3131,0 +3148,34 @@"
        object_lines = [
            "+    {",
            '+      "name": "Fractal FM9 Mark II Turbo — Multiband Compressor",',
            '+      "device": "Fractal FM9 Mark II Turbo",',
            '+      "feature": "Project-authored three-band Multiband Compressor",',
            '+      "date": "2026-12-01",',
            '+      "picker_index": 45,',
            '+      "display_number": 46,',
            '+      "category": "Dynamics",',
            '+      "official_sources": [',
            '+        {"title": "Blocks Guide", "url": "https://example.invalid/blocks.pdf"},',
            '+        {"title": "FM9 downloads", "url": "https://example.invalid/downloads"}',
            '+      ],',
            '+      "documented_controls": "three bands, crossovers and Auto A/R direction",',
            '+      "project_controls": "project-authored ranges and transient law",',
            '+      "verification": {',
            '+        "native": "pass",',
            '+        "browser": "pass",',
            '+        "windows": "pass",',
            '+        "benchmark": "pass"',
            '+      },',
            '+      "status": "complete",',
            '+      "remaining": ["human listening"]',
        ]
        while len(object_lines) < 32:
            object_lines.insert(-1, f'+      "fixture_field_{len(object_lines)}": "bounded",')
        object_lines.append("+    }")
        self.assertEqual(len(object_lines), 33)
        patch = "\n".join(
            [
                "diff --git a/research-state.json b/research-state.json",
                "--- a/research-state.json",
                "+++ b/research-state.json",
                header,
                "+    },",  # preceding record closure must not be selected
                *object_lines,
                '+    {"name": "Line 6 Helix Stadium PortaBox 424 control-role mapping"},',
            ]
        ) + "\n"
        selected = select_exact_line_operations(patch, operations)
        self.assertIn('"Fractal FM9 Mark II Turbo — Multiband Compressor"', selected)
        self.assertNotIn('+    },', selected)
        self.assertNotIn('"Line 6 Helix Stadium PortaBox 424 control-role mapping"', selected)
        self.assertEqual(
            sum(
                line.startswith("+") and not line.startswith("+++")
                for line in selected.splitlines()
            ),
            33,
        )

    def test_mixed_repository_files_select_only_the_mbc_ranges(self) -> None:
        make_diff = subprocess.run(
            ["git", "diff", "--unified=0", "--", "make/effects.mk"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        excluded_markers = {
            "EFFECTS_MATRIX.md": ("dynamic-bloom", "crisscross-delay"),
            "FLAGSHIP_EFFECT_COMPARISON.md": ("Studio Delay", "Glooper"),
            "IMPLEMENTATION_CHECKLIST.md": ("Fender", "dynamic bloom"),
            "LATENCY_AND_QUALITY.md": ("Crisscross", "Heliosphere"),
            "RESEARCH.md": ("Line 6", "Glooper"),
            "research-state.json": ("next_device", "PortaBox 424 control-role mapping"),
            "scripts/publish_checkpoint.py": ("GLOOPER_CHECKPOINT_PATHS", "MUFF_FUZZ"),
            "scripts/web.py": (),
            "src/web/wasm_chain.cpp": ("DynamicBloom", "CrystalEchoes", "CrisscrossDelay"),
            "web/app.js": ("expectedEffectIds = Array.from", "focusedEffectOnly = [", "heliosphere-delay"),
            "web/audio-worklet.js": ("DynamicBloom", "CrystalEchoes", "CrisscrossDelay"),
            "web/index.html": ("Shimmer Reverb", "HeadRush Prime"),
            "scripts/run_cmake.py": ("bench_crisscross_delay", "bench_dynamic_bloom"),
            "make/effects.mk": ("inspect-heliosphere-integration-context", "ladder-publisher-context"),
            "scripts/checkpoint_line_selectors.py": ('PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-resonator-effect"]', 'PARTIAL_CHECKPOINT_LINE_SELECTORS["euclidean-delay"]'),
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
                    self.assertIn("Fractal FM9 Mark II Turbo — Multiband Compressor", selected)
                    self.assertEqual(
                        sum(
                            line.startswith("+") and not line.startswith("+++")
                            for line in selected.splitlines()
                        ),
                        33,
                    )
                elif path == "IMPLEMENTATION_CHECKLIST.md":
                    self.assertIn("DYN-10", selected)
                    self.assertIn("DSP-01", selected)
                elif path == "LATENCY_AND_QUALITY.md":
                    self.assertIn("Current Multiband Compressor verification", selected)
                elif path == "RESEARCH.md":
                    self.assertIn("Multiband Compressor current source", selected)
                elif path == "scripts/web.py":
                    self.assertIn("multiband_compressor_only", selected)
                    self.assertIn("selftest=multiband-compressor", selected)
                elif path == "src/web/wasm_chain.cpp":
                    self.assertIn("MultibandCompressorParameters", selected)
                elif path == "web/app.js":
                    self.assertIn("multibandCompressorFocusedOnly", selected)
                    self.assertIn("runMultibandCompressorBrowserSmokeTest", selected)
                elif path == "web/audio-worklet.js":
                    self.assertIn("multibandCompressor", selected)
                elif path == "web/index.html":
                    self.assertIn("multiband-auto-attack-release", selected)
                    self.assertIn("project range −24…+24 dB", selected)
                elif path == "scripts/run_cmake.py":
                    self.assertIn("bench_multiband_compressor", selected)
                elif path == "make/effects.mk":
                    self.assertIn("test-multiband-compressor", selected)
                    self.assertIn("bench-multiband-compressor", selected)
                elif path == "scripts/checkpoint_line_selectors.py":
                    self.assertIn('PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"]', selected)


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
