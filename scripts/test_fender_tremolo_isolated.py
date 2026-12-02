#!/usr/bin/env python3
"""Synthetic tests for the Fender Tremolo private-index publisher."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import fender_tremolo_isolated as isolated


SELECTORS = {
    "feature.txt": ((
        ("fender old\n",), ("fender new\n",),
    ),),
}

OLD_STATUS = "Queued source checkpoint."
NEW_STATUS = "Completed source-backed control checkpoint."


def run(*args: str, cwd: Path, env: dict[str, str] | None = None) -> str:
    result = subprocess.run(
        args, cwd=cwd, env=env, check=True, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True,
    )
    return result.stdout.strip()


def state_text(status: str, *, updated: str, neighbor: str = "Keep this.") -> str:
    # Deliberately nonuniform but valid JSON formatting tests byte preservation.
    return (
        '{\n  "updated" : ' + json.dumps(updated) + ',\n'
        '  "current_checkpoint" : "Tesselator",\n'
        '  "next_research" : [\n'
        '    {"device":"Fender Tone Master Pro", "feature":'
        + json.dumps(isolated.CHECKPOINT_FEATURE) + ', "status":'
        + json.dumps(status) + '},\n'
        '    { "device" : "neighbor", "status" : '
        + json.dumps(neighbor) + ' }\n'
        '  ]\n}\n'
    )


def fixture_repo(root: Path) -> tuple[Path, Path]:
    bare = root / "remote.git"
    repo = root / "repo"
    run("git", "init", "--bare", "--initial-branch=main", str(bare), cwd=root)
    run("git", "init", "--initial-branch=main", str(repo), cwd=root)
    run("git", "config", "user.name", "Synthetic Test", cwd=repo)
    run("git", "config", "user.email", "synthetic@example.invalid", cwd=repo)
    (repo / "feature.txt").write_text(
        "keep\nfender old\nanchor\nfractal old\nend\n", encoding="utf-8")
    (repo / "research-state.json").write_text(
        state_text(OLD_STATUS, updated="2026-12-01"), encoding="utf-8")
    run("git", "add", "feature.txt", "research-state.json", cwd=repo)
    run("git", "commit", "-m", "base", cwd=repo)
    run("git", "remote", "add", "origin", str(bare), cwd=repo)
    run("git", "push", "-u", "origin", "main", cwd=repo)
    run("git", "remote", "set-head", "origin", "main", cwd=repo)
    (repo / "new-file.txt").write_text("authored new file\n", encoding="utf-8")
    (repo / "feature.txt").write_text(
        "keep\nfender new\nanchor\nfractal new\nend\n", encoding="utf-8")
    (repo / "research-state.json").write_text(
        state_text(NEW_STATUS, updated="2026-12-02", neighbor="unrelated local edit"),
        encoding="utf-8",
    )
    return repo, bare


class ExactSelectionTests(unittest.TestCase):
    def test_selects_only_exact_matching_operation(self) -> None:
        base = "keep\nfender old\nanchor\nfractal old\nend\n"
        work = "keep\nfender new\nanchor\nfractal new\nend\n"
        selected = isolated.exact_line_selection(
            base, work, ((('fender old\n',), ('fender new\n',)),),
        )
        self.assertEqual(selected, "keep\nfender new\nanchor\nfractal old\nend\n")

    def test_stale_selector_fails_closed(self) -> None:
        with self.assertRaises(isolated.PlanError):
            isolated.exact_line_selection(
                "base\n", "changed\n", ((('missing\n',), ('changed\n',)),),
            )

    def test_duplicate_exact_operation_fails_closed(self) -> None:
        with self.assertRaises(isolated.PlanError):
            isolated.exact_line_selection(
                "fender old\nanchor\nfender old\n",
                "fender new\nanchor\nfender new\n",
                ((('fender old\n',), ('fender new\n',)),),
            )

    def test_make_targets_select_the_exact_updater_and_publisher_scripts(self) -> None:
        operation = isolated.SELECTED_OPERATIONS["make/research.mk"][0]
        selected = "".join(operation[2])
        self.assertIn("$(PYTHON) scripts/update_research_queue_item.py plan", selected)
        self.assertIn("$(PYTHON) scripts/update_research_queue_item.py apply", selected)
        self.assertIn("$(PYTHON) scripts/test_research_queue_item.py", selected)
        self.assertIn("$(PYTHON) scripts/fender_tremolo_isolated.py plan", selected)
        self.assertIn("$(PYTHON) scripts/fender_tremolo_isolated.py publish", selected)
        self.assertIn("$(PYTHON) scripts/test_fender_tremolo_isolated.py", selected)
        self.assertNotIn("inspect-fender-tremolo", selected)
        self.assertEqual(
            isolated.exact_line_selection("", "".join(operation[1]), (operation,)),
            selected,
        )

    def test_checklist_selects_only_verified_tremolo_section(self) -> None:
        operation = isolated.SELECTED_OPERATIONS["IMPLEMENTATION_CHECKLIST.md"][0]
        selected = isolated.exact_line_selection(
            "", "".join(operation[1]), (operation,))
        self.assertEqual(selected, "".join(operation[1]))
        self.assertEqual(selected.count("## Fender Tone Master Pro Standard Tremolo controls"), 1)
        self.assertEqual(selected.count("- [x]"), 1)
        self.assertEqual(selected.count("- [ ]"), 1)
        self.assertIn("1.5964%", selected)
        self.assertIn("Human listening, hardware comparison, installed firmware, and target-device timing remain open.", selected)
        self.assertNotIn("3.062%", selected)


class StateMergeTests(unittest.TestCase):
    def test_merge_preserves_unrelated_json_bytes(self) -> None:
        base = state_text(OLD_STATUS, updated="2026-12-01")
        work = state_text(NEW_STATUS, updated="2026-12-02", neighbor="local-only")
        merged = isolated.merge_research_state(base, work)
        expected = base.replace(json.dumps("2026-12-01"), json.dumps("2026-12-02"), 1)
        expected = expected.replace(json.dumps(OLD_STATUS), json.dumps(NEW_STATUS), 1)
        self.assertEqual(merged, expected)
        self.assertIn('"current_checkpoint" : "Tesselator"', merged)
        self.assertIn('"status" : "Keep this."', merged)
        self.assertNotIn("local-only", merged)

    def test_wrong_queue_identity_fails_closed(self) -> None:
        base = state_text(OLD_STATUS, updated="2026-12-01")
        work = state_text(NEW_STATUS, updated="2026-12-02").replace(
            isolated.CHECKPOINT_FEATURE, "different feature")
        with self.assertRaises(isolated.PlanError):
            isolated.merge_research_state(base, work)


class SyntheticPublicationTests(unittest.TestCase):
    def test_plan_uses_deterministic_git_directory_path(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repo, _ = fixture_repo(Path(directory))
            plan = isolated.plan_repo(
                repo, expected_origin=str(Path(directory) / "remote.git"),
                synthetic=True, selectors=SELECTORS,
                whole_new_files=("new-file.txt",),
            )
            self.assertEqual(isolated._plan_path(repo).relative_to(repo),
                             Path(isolated.PLAN_RELATIVE_PATH))
            self.assertEqual(plan["selected_paths"],
                             ["feature.txt", "new-file.txt", "research-state.json"])

    def test_plan_leaves_real_index_bytes_unchanged(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repo, _ = fixture_repo(Path(directory))
            before = isolated.index_hash(repo)
            isolated.plan_repo(
                repo, expected_origin=str(Path(directory) / "remote.git"),
                synthetic=True, selectors=SELECTORS,
                whole_new_files=("new-file.txt",),
            )
            self.assertEqual(isolated.index_hash(repo), before)

    def test_changed_patch_invalidates_reviewed_plan(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            repo, _ = fixture_repo(root)
            remote = str(root / "remote.git")
            isolated.plan_repo(repo, expected_origin=remote, synthetic=True,
                               selectors=SELECTORS, whole_new_files=("new-file.txt",))
            (repo / "feature.txt").write_text(
                "keep\nfender changed after review\nanchor\nfractal new\nend\n",
                encoding="utf-8")
            with self.assertRaises(isolated.PlanError):
                isolated.publish_repo(repo, expected_origin=remote, synthetic=True,
                                      selectors=SELECTORS,
                                      whole_new_files=("new-file.txt",))

    def test_synthetic_bare_remote_publish_is_exact_and_keeps_index(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            repo, bare = fixture_repo(root)
            remote = str(bare)
            index_before = isolated.index_hash(repo)
            plan = isolated.plan_repo(repo, expected_origin=remote, synthetic=True,
                                      selectors=SELECTORS,
                                      whole_new_files=("new-file.txt",))
            self.assertEqual(isolated.index_hash(repo), index_before)
            commit = isolated.publish_repo(repo, expected_origin=remote, synthetic=True,
                                           selectors=SELECTORS,
                                           whole_new_files=("new-file.txt",))
            remote_sha = run("git", "ls-remote", remote, "refs/heads/main", cwd=repo).split()[0]
            self.assertEqual(remote_sha, commit)
            self.assertEqual(isolated.index_hash(repo), index_before)
            changed_paths = set(run("git", "show", "--pretty=format:", "--name-only",
                                    commit, cwd=repo).splitlines())
            self.assertEqual(changed_paths,
                             {"feature.txt", "new-file.txt", "research-state.json"})
            self.assertEqual(run("git", "rev-parse", f"{commit}^", cwd=repo), plan["base"])
            published_feature = run("git", "show", f"{commit}:feature.txt", cwd=repo)
            self.assertIn("fender new", published_feature)
            self.assertIn("fractal old", published_feature)
            published_state = run("git", "show", f"{commit}:research-state.json", cwd=repo)
            self.assertIn(NEW_STATUS, published_state)
            self.assertIn('"status" : "Keep this."', published_state)
            self.assertNotIn("unrelated local edit", published_state)

    def test_remote_advance_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            repo, bare = fixture_repo(root)
            remote = str(bare)
            isolated.plan_repo(repo, expected_origin=remote, synthetic=True,
                               selectors=SELECTORS, whole_new_files=("new-file.txt",))
            # Advance origin/main from a separate clone while the reviewed local HEAD stays put.
            clone = root / "other"
            run("git", "clone", remote, str(clone), cwd=root)
            run("git", "config", "user.name", "Synthetic Test", cwd=clone)
            run("git", "config", "user.email", "synthetic@example.invalid", cwd=clone)
            (clone / "remote.txt").write_text("advance\n", encoding="utf-8")
            run("git", "add", "remote.txt", cwd=clone)
            run("git", "commit", "-m", "advance", cwd=clone)
            run("git", "push", "origin", "main", cwd=clone)
            with self.assertRaises(isolated.PlanError):
                isolated.publish_repo(repo, expected_origin=remote, synthetic=True,
                                      selectors=SELECTORS,
                                      whole_new_files=("new-file.txt",))


if __name__ == "__main__":
    unittest.main(verbosity=2)
