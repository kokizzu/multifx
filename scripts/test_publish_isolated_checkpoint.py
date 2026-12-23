#!/usr/bin/env python3
"""Focused tests for isolated checkpoint path selection and index safety."""

from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
HELPER_PATH = ROOT / "scripts" / "publish_isolated_checkpoint.py"

DOC_SELECTORS = {
    "glooper": {
        "brand/FENDER.md": ("Glooper source audit",),
        "FLAGSHIP_EFFECT_COMPARISON.md": ("Looper / performance",),
    },
    "headrush-cverb-ten-second-ir": {
        "brand/HEADRUSH.md": ("C-Verb source audit",),
        "FLAGSHIP_EFFECT_COMPARISON.md": ("C-Verb comparison row",),
    },
    "fractal-crystal-echoes": {
        "brand/FRACTAL.md": ("Crystal Echoes source audit",),
    },
}
PARTIAL_CHECKPOINT_LINE_SELECTORS = DOC_SELECTORS
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS = {}
TESSELATOR_SELECTORS = {
    "brand/LINE6.md": ("### Tesselator — Delay",),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "Line 6 Helix Stadium Tesselator — project-authored captured-sequence delay (2026-12-02)",
    ),
    "IMPLEMENTATION_CHECKLIST.md": ("Tesselator Delay",),
    "LATENCY_AND_QUALITY.md": ("Tesselator Delay",),
    "RESEARCH.md": ("Tesselator",),
    "web/audio-worklet.js": ("tesselator-delay", "tesselatorDelay"),
}
PARTIAL_CHECKPOINT_HUNKS = {"tesselator-delay": TESSELATOR_SELECTORS}


def select_checkpoint_line_patch(publisher, checkpoint: str, path: str, diff: str):
    """Test double for the existing publisher selector interface."""
    markers = DOC_SELECTORS.get(checkpoint, {}).get(path)
    if markers is None:
        markers = publisher.PARTIAL_CHECKPOINT_HUNKS.get(checkpoint, {}).get(path)
    if markers is None:
        return None
    selected = [
        line for line in diff.splitlines()
        if line.startswith(("+", "-")) and any(marker in line for marker in markers)
    ]
    if not selected:
        raise AssertionError(f"no selected hunk for {checkpoint}:{path}")
    return "\n".join(selected) + "\n"


class FakePublisher:
    def __init__(self, checkpoint: str, *, inject_unreviewed_path: bool = False):
        self.CHECKPOINTS = {
            "glooper": (
                (
                    "CMakeLists.txt", "brand/FENDER.md",
                    "FLAGSHIP_EFFECT_COMPARISON.md", "research-state.json",
                    "src/effects/glooper.cpp",
                ),
                "feat: Glooper test checkpoint",
            ),
            "headrush-cverb-ten-second-ir": (
                (
                    "brand/HEADRUSH.md", "FLAGSHIP_EFFECT_COMPARISON.md",
                    "research-state.json", "src/effects/convolution_reverb.cpp",
                ),
                "docs: C-Verb test checkpoint",
            ),
            "fractal-crystal-echoes": (
                (
                    "brand/FRACTAL.md", "FLAGSHIP_EFFECT_COMPARISON.md", "research-state.json",
                    "src/effects/crystal_echoes.cpp",
                ),
                "feat: Crystal Echoes test checkpoint",
            ),
            "tesselator-delay": (
                (
                    "brand/LINE6.md", "EFFECTS_MATRIX.md", "FLAGSHIP_EFFECT_COMPARISON.md",
                    "IMPLEMENTATION_CHECKLIST.md", "LATENCY_AND_QUALITY.md",
                    "RESEARCH.md", "research-state.json", "web/audio-worklet.js",
                ),
                "feat: Tesselator test checkpoint",
            ),
            "fractal-plex-bypass": (
                (
                    "EFFECTS_MATRIX.md", "IMPLEMENTATION_CHECKLIST.md",
                    "LATENCY_AND_QUALITY.md", "include/tabletfx/effects/plex_delay.hpp",
                    "make/effects.mk", "make/publish.mk",
                    "scripts/checkpoint_line_selectors.py", "scripts/publish_checkpoint.py",
                    "scripts/publish_isolated_checkpoint.py",
                    "scripts/run_cmake.py", "scripts/test_checkpoint_line_selectors.py",
                    "tests/test_plex_delay.cpp", "web/app.js",
                ),
                "feat: Plex MUTE FX IN bypass checkpoint",
            ),
        }
        self.PARTIAL_CHECKPOINT_HUNKS = {
            "fractal-crystal-echoes": {
                "FLAGSHIP_EFFECT_COMPARISON.md": ("Crystal Echoes",),
                "research-state.json": ("Crystal Echoes checkpoint record",),
                "src/effects/crystal_echoes.cpp": ("crystal_echoes implementation",),
            },
            "tesselator-delay": TESSELATOR_SELECTORS,
            "fractal-plex-bypass": {
                "EFFECTS_MATRIX.md": ("Plex Delay series bypass checkpoint",),
                "IMPLEMENTATION_CHECKLIST.md": ("Plex Delay series bypass",),
                "LATENCY_AND_QUALITY.md": ("Fractal Plex MUTE FX IN series bypass",),
                "include/tabletfx/effects/plex_delay.hpp": ("PlexDelayBypassMode",),
                "make/effects.mk": ("test-plex-delay-bypass-metrics",),
                "make/publish.mk": ("isolated-fractal-plex-bypass",),
                "scripts/checkpoint_line_selectors.py": ("fractal-plex-bypass",),
                "scripts/publish_checkpoint.py": ("FRACTAL_PLEX_BYPASS_CHECKPOINT_PATHS",),
                "scripts/publish_isolated_checkpoint.py": ("fractal-plex-bypass",),
                "scripts/run_cmake.py": ("test-plex-delay-bypass-metrics",),
                "scripts/test_checkpoint_line_selectors.py": ("FractalPlexBypassSelectorTests",),
                "tests/test_plex_delay.cpp": ("test_mute_fx_in_bypass",),
                "web/app.js": ("runFractalPlexBypassBrowserSmokeTest",),
            },
        }
        self.select_checkpoint_line_patch = select_checkpoint_line_patch.__get__(self)
        self.select_staged_checkpoint_line_patch = self.select_checkpoint_line_patch
        self.checkpoint = checkpoint
        self.inject_unreviewed_path = inject_unreviewed_path
        self.real_index_path: Path | None = None
        self.temporary_index_path: Path | None = None
        self.staged_paths: set[str] = set()
        self.selected_patches: dict[str, str] = {}
        self.selector_calls: list[tuple[str, str]] = []
        self.plan_called = False
        self.publish_called = False

    def inspect(self, checkpoint: str):
        paths, _ = self.CHECKPOINTS[checkpoint]
        return paths, (), "main", "ssh://git@github.com/kokizzu/multifx.git"

    def plan(self, checkpoint: str):
        self.plan_called = True
        raise AssertionError(f"isolated plan fell through to normal publisher: {checkpoint}")

    def stage_checkpoint_paths(self, checkpoint: str, paths: tuple[str, ...]) -> None:
        temporary_index = Path(os.environ.get("GIT_INDEX_FILE", ""))
        if not temporary_index.is_file() or temporary_index == self.real_index_path:
            raise AssertionError("publisher did not receive a separate temporary index")
        if temporary_index.read_bytes() != b"HEAD tree\n":
            raise AssertionError("temporary index was not initialized from HEAD")
        self.temporary_index_path = temporary_index
        self.staged_paths.clear()
        self.selected_patches.clear()
        for path in paths:
            if path == "research-state.json" and checkpoint != "fractal-crystal-echoes":
                raise AssertionError("documentation checkpoint attempted to stage research-state")
            selectors = DOC_SELECTORS.get(checkpoint, {}).get(path)
            if selectors is None:
                selectors = self.PARTIAL_CHECKPOINT_HUNKS.get(checkpoint, {}).get(path)
            if selectors is None:
                raise AssertionError(f"no selector registered for {checkpoint}:{path}")
            marker = selectors[0]
            diff = (
                f"diff --git a/{path} b/{path}\n"
                f"+reviewed {marker}\n"
                f"+unreviewed adjacent change\n"
            )
            selected = self.select_checkpoint_line_patch(checkpoint, path, diff)
            self.selector_calls.append((checkpoint, path))
            if selected is None or "unreviewed adjacent change" in selected:
                raise AssertionError(f"selector did not isolate {checkpoint}:{path}")
            self.selected_patches[path] = selected
            self.staged_paths.add(path)
        temporary_index.write_bytes(b"selected isolated checkpoint\n")
        if self.inject_unreviewed_path:
            self.staged_paths.add("unreviewed-user-path.txt")

    def verify_partial_staging(self, checkpoint: str, staged_paths: set[str]) -> None:
        expected = set(self.CHECKPOINTS[checkpoint][0])
        if staged_paths != self.staged_paths or not staged_paths <= expected:
            raise AssertionError("isolated staged paths differ from reviewed allowlist")
        if any("unreviewed adjacent change" in patch for patch in self.selected_patches.values()):
            raise AssertionError("unreviewed adjacent hunk entered isolated index")

    def git(self, *args: str, capture: bool = True) -> str:
        if args[:2] == ("rev-parse", "HEAD"):
            return "1234567890abcdef1234567890abcdef12345678"
        if args[:1] == ("read-tree",):
            Path(os.environ["GIT_INDEX_FILE"]).write_bytes(b"HEAD tree\n")
            return ""
        if args[:2] == ("diff", "--cached"):
            if "--name-only" in args:
                return "\n".join(sorted(self.staged_paths))
            if "--binary" in args:
                return "".join(self.selected_patches[path] for path in sorted(self.selected_patches))
            if "--stat" in args:
                return f"{len(self.staged_paths)} files changed"
            return ""
        return ""

    def publish(self, checkpoint: str) -> None:
        self.publish_called = True


def load_helper():
    spec = importlib.util.spec_from_file_location("isolated_checkpoint_under_test", HELPER_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load isolated checkpoint helper")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class IsolatedCheckpointTests(unittest.TestCase):
    def run_plan(self, checkpoint: str):
        helper = load_helper()
        publisher = FakePublisher(checkpoint)
        with tempfile.TemporaryDirectory(prefix="isolated-checkpoint-test-") as temporary:
            temp_root = Path(temporary)
            real_index = temp_root / "real-index"
            real_index.write_bytes(b"user staged unrelated paths; preserve exactly\n")
            before_hash = hashlib.sha256(real_index.read_bytes()).hexdigest()
            publisher.real_index_path = real_index
            plan_path = temp_root / f"{checkpoint}.json"
            research_state_paths: list[tuple[str, ...]] = []
            helper._load_publisher = lambda: publisher
            helper._real_index_path = lambda: real_index
            helper._plan_path = lambda *_: plan_path
            helper._validate_selected_research_state = lambda paths: research_state_paths.append(tuple(paths))
            if checkpoint == "tesselator-delay":
                def stage_tesselator_state(fake_publisher, _base_commit):
                    fake_publisher.selected_patches["research-state.json"] = (
                        "+reviewed Tesselator research-state checkpoint\n"
                    )
                    fake_publisher.staged_paths.add("research-state.json")
                helper._stage_tesselator_research_state = stage_tesselator_state

            old_argv = sys.argv
            old_index = os.environ.get("GIT_INDEX_FILE")
            os.environ.pop("GIT_INDEX_FILE", None)
            sys.argv = [str(HELPER_PATH), "plan", checkpoint]
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    result = helper.main()
            finally:
                sys.argv = old_argv
                if old_index is None:
                    os.environ.pop("GIT_INDEX_FILE", None)
                else:
                    os.environ["GIT_INDEX_FILE"] = old_index

            self.assertEqual(result, 0)
            self.assertEqual(hashlib.sha256(real_index.read_bytes()).hexdigest(), before_hash)
            self.assertFalse(publisher.plan_called)
            self.assertFalse(publisher.publish_called)
            self.assertEqual(os.environ.get("GIT_INDEX_FILE"), old_index)
            self.assertTrue(plan_path.is_file())
            plan = __import__("json").loads(plan_path.read_text(encoding="utf-8"))
            return publisher, plan, research_state_paths

    def test_unreviewed_staged_path_is_rejected_without_touching_real_index(self):
        helper = load_helper()
        publisher = FakePublisher("glooper", inject_unreviewed_path=True)
        with tempfile.TemporaryDirectory(prefix="isolated-checkpoint-reject-test-") as temporary:
            temp_root = Path(temporary)
            real_index = temp_root / "real-index"
            real_index.write_bytes(b"preserve user staging exactly\n")
            before_hash = hashlib.sha256(real_index.read_bytes()).hexdigest()
            publisher.real_index_path = real_index
            helper._load_publisher = lambda: publisher
            helper._real_index_path = lambda: real_index
            helper._plan_path = lambda *_: temp_root / "rejected-plan.json"
            helper._validate_selected_research_state = lambda _paths: None

            old_argv = sys.argv
            old_index = os.environ.get("GIT_INDEX_FILE")
            os.environ.pop("GIT_INDEX_FILE", None)
            sys.argv = [str(HELPER_PATH), "plan", "glooper"]
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    with self.assertRaisesRegex(SystemExit, "allowlist"):
                        helper.main()
            finally:
                sys.argv = old_argv
                if old_index is None:
                    os.environ.pop("GIT_INDEX_FILE", None)
                else:
                    os.environ["GIT_INDEX_FILE"] = old_index

            self.assertEqual(hashlib.sha256(real_index.read_bytes()).hexdigest(), before_hash)

    def test_glooper_docs_are_isolated_and_skip_research_state(self):
        publisher, plan, state_paths = self.run_plan("glooper")
        expected = {"FLAGSHIP_EFFECT_COMPARISON.md"}
        self.assertEqual(set(plan["paths"]), expected)
        self.assertEqual(publisher.staged_paths, expected)
        self.assertNotIn("research-state.json", publisher.staged_paths)
        self.assertNotIn("brand/FENDER.md", publisher.staged_paths)
        self.assertNotIn("src/effects/glooper.cpp", publisher.staged_paths)
        self.assertEqual(state_paths, [tuple(publisher.CHECKPOINTS["glooper"][0])])
        self.assertEqual(set(publisher.selector_calls), {("glooper", path) for path in expected})

    def test_cverb_docs_are_isolated_and_skip_research_state(self):
        publisher, plan, state_paths = self.run_plan("headrush-cverb-ten-second-ir")
        expected = {"brand/HEADRUSH.md", "FLAGSHIP_EFFECT_COMPARISON.md"}
        self.assertEqual(set(plan["paths"]), expected)
        self.assertEqual(publisher.staged_paths, expected)
        self.assertNotIn("research-state.json", publisher.staged_paths)
        self.assertNotIn("src/effects/convolution_reverb.cpp", publisher.staged_paths)
        self.assertEqual(state_paths, [tuple(publisher.CHECKPOINTS["headrush-cverb-ten-second-ir"][0])])
        self.assertEqual(set(publisher.selector_calls), {
            ("headrush-cverb-ten-second-ir", path) for path in expected
        })

    def test_crystal_echoes_uses_existing_full_path_and_state_selectors(self):
        publisher, plan, state_paths = self.run_plan("fractal-crystal-echoes")
        expected = set(publisher.CHECKPOINTS["fractal-crystal-echoes"][0])
        self.assertEqual(set(plan["paths"]), expected)
        self.assertEqual(publisher.staged_paths, expected)
        self.assertIn("research-state.json", publisher.staged_paths)
        self.assertEqual(state_paths, [tuple(publisher.CHECKPOINTS["fractal-crystal-echoes"][0])])
        self.assertEqual(set(publisher.selector_calls), {
            ("fractal-crystal-echoes", path) for path in expected
        })

    def test_tesselator_isolated_plan_excludes_mixed_inventory_and_selects_only_reviewed_paths(self):
        publisher, plan, state_paths = self.run_plan("tesselator-delay")
        expected = {
            "RESEARCH.md",
            "web/audio-worklet.js",
        }
        self.assertEqual(set(plan["paths"]), expected)
        self.assertEqual(publisher.staged_paths, expected)
        self.assertNotIn("EFFECTS_MATRIX.md", publisher.staged_paths)
        self.assertEqual(
            set(publisher.selector_calls),
            {("tesselator-delay", path) for path in expected - {"research-state.json"}},
        )
        self.assertEqual(
            state_paths, [tuple(publisher.CHECKPOINTS["tesselator-delay"][0])],
        )
        self.assertTrue(all("unreviewed adjacent change" not in patch for patch in publisher.selected_patches.values()))

    def test_fractal_plex_bypass_plan_uses_narrow_paths_and_preserves_real_index(self):
        publisher, plan, state_paths = self.run_plan("fractal-plex-bypass")
        expected = set(publisher.CHECKPOINTS["fractal-plex-bypass"][0])
        self.assertEqual(set(plan["paths"]), expected)
        self.assertEqual(publisher.staged_paths, expected)
        self.assertNotIn("research-state.json", publisher.staged_paths)
        self.assertNotIn("src/effects/plex_delay.cpp", publisher.staged_paths)
        self.assertNotIn("src/web/wasm_chain.cpp", publisher.staged_paths)
        self.assertEqual(
            set(publisher.selector_calls),
            {("fractal-plex-bypass", path) for path in expected},
        )
        self.assertEqual(
            state_paths, [tuple(publisher.CHECKPOINTS["fractal-plex-bypass"][0])],
        )
        self.assertTrue(
            all("unreviewed adjacent change" not in patch
                for patch in publisher.selected_patches.values()),
        )

    def test_crystal_brand_section_is_included_by_its_own_selector(self):
        publisher, plan, state_paths = self.run_plan("fractal-crystal-echoes")
        expected = set(publisher.CHECKPOINTS["fractal-crystal-echoes"][0])
        self.assertEqual(set(plan["paths"]), expected)
        self.assertIn("brand/FRACTAL.md", expected)
        self.assertEqual(publisher.staged_paths, expected)
        self.assertIn(("fractal-crystal-echoes", "brand/FRACTAL.md"), publisher.selector_calls)
        self.assertEqual(state_paths, [tuple(publisher.CHECKPOINTS["fractal-crystal-echoes"][0])])


if __name__ == "__main__":
    unittest.main()
