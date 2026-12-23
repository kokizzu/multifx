#!/usr/bin/env python3
"""Focused tests for the private-index Custom Shifter UI checkpoint."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from custom_shifter_ui_checkpoint import (
    EXPECTED_ORIGIN,
    PATHS,
    CheckpointError,
    build_patch,
    build_selected_files,
    create_commit_on_main,
    index_hash,
    private_index_tree,
    worktree_hash,
)


def fixture_texts() -> tuple[dict[str, str], dict[str, str]]:
    matrix_base = "| `barber-pole-phaser` | Modulation | source verified |\n"
    matrix_local = matrix_base + "| `fractal-custom-shifter` | Pitch | project-authored |\n"
    wasm_base = (
        "        case 145U: return barber_pole_phaser_ != nullptr && barber_pole_phaser_enabled_;\n"
        "        default: return false;\n"
    )
    wasm_local = (
        "        case 145U: return barber_pole_phaser_ != nullptr && barber_pole_phaser_enabled_;\n"
        "        case 146U: return fractal_custom_shifter_ != nullptr &&\n"
        "                          fractal_custom_shifter_enabled_;\n"
        "        default: return false;\n"
    )
    app_base = """const EFFECT_NAMES = [
  "Barber Pole Phaser · project-authored Fractal-inspired sweep",
];
async function runLadderFilterBrowserSmokeTest(reference, captureView, captureBuffer) {
  return reference;
}
function verifyParity() {
    parityEnabled[108] = false;
}
"""
    app_local = """const EFFECT_NAMES = [
  "Barber Pole Phaser · project-authored Fractal-inspired sweep",
  "Custom Shifter · project-authored monophonic two-map pitch shift",
];
async function runFractalCustomShifterBrowserSmokeTest(reference, captureView, captureBuffer) {
  if (captureBuffer.length < 2) throw new Error("local DI required");
  return reference;
}

async function runLadderFilterBrowserSmokeTest(reference, captureView, captureBuffer) {
  return reference;
}
function verifyParity() {
    parityEnabled[108] = false;
    // Custom Shifter has focused local-DI Play/capture coverage, not CLI parity.
    parityEnabled[146] = false;
}
"""
    base = {
        "EFFECTS_MATRIX.md": matrix_base,
        "src/web/wasm_chain.cpp": wasm_base,
        "web/app.js": app_base,
    }
    local = {
        "EFFECTS_MATRIX.md": matrix_local,
        "src/web/wasm_chain.cpp": wasm_local,
        "web/app.js": app_local,
    }
    return base, local


def git(root: Path, *args: str, input_text: str | None = None) -> str:
    completed = subprocess.run(
        ["git", *args], cwd=root, check=True, text=True, capture_output=True,
        input=input_text,
    )
    return completed.stdout.strip()


def initialized_repo(root: Path) -> str:
    git(root, "init", "--quiet", "-b", "main")
    git(root, "config", "user.name", "Checkpoint Test")
    git(root, "config", "user.email", "checkpoint@example.invalid")
    base_texts, _ = fixture_texts()
    for relative, content in base_texts.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    (root / "unrelated.txt").write_text("base\n", encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "--quiet", "-m", "test base")
    base = git(root, "rev-parse", "HEAD")
    git(root, "update-ref", "refs/remotes/origin/main", base)
    git(root, "remote", "add", "origin", EXPECTED_ORIGIN)
    return base


class CustomShifterUiCheckpointTests(unittest.TestCase):
    def test_rejects_wrong_base_branch_and_remote(self) -> None:
        common = {
            "head": "base",
            "branch": "main",
            "local_main": "base",
            "origin_main": "base",
            "origin_url": EXPECTED_ORIGIN,
            "expected_base": "base",
        }
        for change in (
            {"head": "wrong"},
            {"local_main": "wrong"},
            {"origin_main": "wrong"},
            {"branch": "feature"},
            {"origin_url": "https://github.com/other/repo.git"},
        ):
            with self.subTest(change=change), self.assertRaises(CheckpointError):
                from custom_shifter_ui_checkpoint import verify_ref_values

                verify_ref_values(**(common | change))

    def test_selects_only_custom_shifter_id_146_fragments(self) -> None:
        base, local = fixture_texts()
        selected = build_selected_files(base, local)
        patch = build_patch(base, local)
        self.assertEqual(tuple(selected), PATHS)
        self.assertIn("| `fractal-custom-shifter` | Pitch |", selected["EFFECTS_MATRIX.md"])
        self.assertIn("case 146U: return fractal_custom_shifter_", selected["src/web/wasm_chain.cpp"])
        self.assertIn('"Custom Shifter · project-authored monophonic two-map pitch shift"', selected["web/app.js"])
        self.assertIn("runFractalCustomShifterBrowserSmokeTest", selected["web/app.js"])
        self.assertIn("parityEnabled[146] = false;", selected["web/app.js"])
        self.assertNotIn("Prime BBD", patch)
        self.assertNotIn("prime-bbd-delay", patch)
        self.assertNotIn("case 147U", patch)
        self.assertEqual(patch.count("diff --git "), 3)

    def test_private_index_preserves_real_index_and_worktree(self) -> None:
        with tempfile.TemporaryDirectory(prefix="custom-shifter-private-index-test-") as temporary:
            root = Path(temporary)
            base = initialized_repo(root)
            _, local_texts = fixture_texts()
            for relative, content in local_texts.items():
                (root / relative).write_text(content, encoding="utf-8")
            (root / "unrelated.txt").write_text("staged unrelated\n", encoding="utf-8")
            git(root, "add", "unrelated.txt")
            (root / "unrelated.txt").write_text("working unrelated\n", encoding="utf-8")
            (root / "local-note.txt").write_text("untracked user file\n", encoding="utf-8")
            base_texts, local_texts = fixture_texts()
            patch = build_patch(base_texts, local_texts)
            index_before = index_hash(root)
            worktree_before = worktree_hash(root, base)
            tree, selected_patch, paths = private_index_tree(root, base, patch)
            self.assertTrue(tree)
            self.assertEqual(paths, PATHS)
            self.assertEqual(index_before, index_hash(root))
            self.assertEqual(worktree_before, worktree_hash(root, base))
            self.assertEqual(git(root, "diff", "--cached", "--name-only"), "unrelated.txt")
            self.assertNotIn("unrelated.txt", selected_patch)
            self.assertEqual(git(root, "status", "--short").count("\n") + 1, 5)

    def test_commit_advances_only_existing_main_without_touching_index(self) -> None:
        with tempfile.TemporaryDirectory(prefix="custom-shifter-commit-test-") as temporary:
            root = Path(temporary)
            base = initialized_repo(root)
            _, local_texts = fixture_texts()
            for relative, content in local_texts.items():
                (root / relative).write_text(content, encoding="utf-8")
            (root / "unrelated.txt").write_text("staged unrelated\n", encoding="utf-8")
            git(root, "add", "unrelated.txt")
            (root / "unrelated.txt").write_text("working unrelated\n", encoding="utf-8")
            (root / "local-note.txt").write_text("untracked user file\n", encoding="utf-8")
            base_texts, local_texts = fixture_texts()
            patch = build_patch(base_texts, local_texts)
            index_before = index_hash(root)
            worktree_before = worktree_hash(root, base)
            commit, _, paths = create_commit_on_main(root, patch, expected_base=base)
            self.assertEqual(paths.splitlines(), list(PATHS))
            self.assertEqual(git(root, "symbolic-ref", "--short", "HEAD"), "main")
            self.assertEqual(git(root, "rev-parse", "HEAD"), commit)
            self.assertEqual(git(root, "rev-parse", f"{commit}^"), base)
            self.assertEqual(index_before, index_hash(root))
            self.assertEqual(worktree_before, worktree_hash(root, base))


if __name__ == "__main__":
    unittest.main(verbosity=2)
