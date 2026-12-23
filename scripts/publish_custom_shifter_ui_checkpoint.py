#!/usr/bin/env python3
"""Inspect, commit, or push the isolated Custom Shifter ID146 UI repair."""

from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

from custom_shifter_ui_checkpoint import (
    EXPECTED_BASE,
    MESSAGE,
    PATHS,
    _run_git,
    build_patch,
    create_commit_on_main,
    index_hash,
    private_index_tree,
    push_main,
    repository_state,
    verify_repository,
    worktree_hash,
)


ROOT = Path(__file__).resolve().parents[1]


def source_texts(base: str) -> tuple[dict[str, str], dict[str, str]]:
    base_texts = {
        path: _run_git(ROOT, "show", f"{base}:{path}") for path in PATHS
    }
    local_texts = {
        path: (ROOT / path).read_text(encoding="utf-8") for path in PATHS
    }
    return base_texts, local_texts


def patch_stat(patch: str) -> tuple[int, int, int]:
    files = sum(line.startswith("diff --git ") for line in patch.splitlines())
    additions = sum(
        line.startswith("+") and not line.startswith("+++")
        for line in patch.splitlines()
    )
    deletions = sum(
        line.startswith("-") and not line.startswith("---")
        for line in patch.splitlines()
    )
    return files, additions, deletions


def inspect_plan() -> None:
    state = verify_repository(ROOT)
    base = state["head"]
    parent = _run_git(ROOT, "rev-parse", f"{base}^").strip()
    real_index_before = index_hash(ROOT)
    worktree_before = worktree_hash(ROOT, base)
    base_texts, local_texts = source_texts(base)
    patch = build_patch(base_texts, local_texts)
    tree, private_patch, paths = private_index_tree(ROOT, base, patch)
    real_index_after = index_hash(ROOT)
    worktree_after = worktree_hash(ROOT, base)
    if (real_index_before, worktree_before) != (real_index_after, worktree_after):
        raise SystemExit("private plan changed the real index or worktree bytes")
    files, additions, deletions = patch_stat(private_patch)
    print(f"base={base}")
    print(f"parent={parent}")
    print(f"origin_main={state['origin_main']}")
    print(f"intended_message={MESSAGE}")
    print(f"private_tree={tree}")
    print(f"selected_paths={','.join(paths)}")
    print(f"stat={files} files, {additions} insertions, {deletions} deletions")
    print("private_index_diff:")
    print(private_patch, end="")
    print(f"real_index_sha256_before={real_index_before}")
    print(f"real_index_sha256_after={real_index_after}")
    print(f"worktree_sha256_before={worktree_before}")
    print(f"worktree_sha256_after={worktree_after}")
    print("real index and worktree bytes unchanged")


def commit_plan() -> None:
    state = verify_repository(ROOT)
    base = state["head"]
    base_texts, local_texts = source_texts(base)
    patch = build_patch(base_texts, local_texts)
    index_before = index_hash(ROOT)
    worktree_before = worktree_hash(ROOT, base)
    commit, private_patch, paths = create_commit_on_main(ROOT, patch)
    index_after = index_hash(ROOT)
    worktree_after = worktree_hash(ROOT, base)
    print(f"base={base}")
    print(f"commit={commit}")
    print(f"message={MESSAGE}")
    print(f"paths={paths.replace(chr(10), ',')}")
    print(f"real_index_sha256_before={index_before}")
    print(f"real_index_sha256_after={index_after}")
    print(f"worktree_sha256_before={worktree_before}")
    print(f"worktree_sha256_after={worktree_after}")
    print(f"new_head={_run_git(ROOT, 'rev-parse', 'HEAD').strip()}")
    print("Commit created on existing main; push was not run.")


def push_plan() -> None:
    state = repository_state(ROOT)
    commit = state["head"]
    output = push_main(ROOT, commit)
    print(output, end="")
    print(f"pushed_commit={commit}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("inspect", "commit", "push"))
    args = parser.parse_args()
    try:
        if args.mode == "inspect":
            inspect_plan()
        elif args.mode == "commit":
            commit_plan()
        else:
            push_plan()
    except (subprocess.CalledProcessError, OSError, RuntimeError) as error:
        print(f"refusing: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
