#!/usr/bin/env python3
"""Read-only inspection of the staged paths for a configured checkpoint."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Sequence

from publish_checkpoint import CHECKPOINTS, ROOT


def _git(repo_root: Path, *arguments: str) -> str:
    result = subprocess.run(
        ["git", *arguments],
        cwd=repo_root,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def inspect_index(repo_root: Path, allowlisted_paths: Sequence[str]) -> dict[str, object]:
    """Return staged names, outside names, and only the allowlisted cached diff."""
    staged_paths = sorted(
        path for path in _git(repo_root, "diff", "--cached", "--name-only").splitlines()
        if path
    )
    allowed = set(allowlisted_paths)
    outside_paths = [path for path in staged_paths if path not in allowed]
    cached_diff = ""
    if allowlisted_paths:
        cached_diff = _git(
            repo_root,
            "diff",
            "--cached",
            "--no-ext-diff",
            "--binary",
            "--",
            *allowlisted_paths,
        )
    return {
        "staged_paths": staged_paths,
        "outside_paths": outside_paths,
        "cached_diff": cached_diff,
    }


def inspect_path_diffs(repo_root: Path, path: str) -> dict[str, str]:
    """Return cached and worktree diffs separately; both operations are read-only."""
    return {
        "cached_diff": _git(
            repo_root, "diff", "--cached", "--no-ext-diff", "--binary", "--", path
        ),
        "worktree_diff": _git(
            repo_root, "diff", "--no-ext-diff", "--binary", "--", path
        ),
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", choices=sorted(CHECKPOINTS))
    parser.add_argument("--compare-path", help="show staged and unstaged diffs for one allowlisted path")
    args = parser.parse_args(argv)
    paths = tuple(CHECKPOINTS[args.checkpoint][0])
    if args.checkpoint == "multiband-compressor" and len(paths) != 21:
        parser.error(
            "multiband-compressor checkpoint must retain its exact 21-path allowlist"
        )

    if args.compare_path:
        if args.compare_path not in paths:
            parser.error(f"path is not allowlisted for {args.checkpoint}: {args.compare_path}")
        diffs = inspect_path_diffs(ROOT, args.compare_path)
        print(f"Checkpoint: {args.checkpoint}")
        print(f"Path: {args.compare_path}")
        print("Cached diff (HEAD to index):")
        print(diffs["cached_diff"], end="" if diffs["cached_diff"].endswith("\n") or not diffs["cached_diff"] else "\n")
        print("Unstaged diff (index to worktree):")
        print(diffs["worktree_diff"], end="" if diffs["worktree_diff"].endswith("\n") or not diffs["worktree_diff"] else "\n")
        return 0

    report = inspect_index(ROOT, paths)
    staged_paths = report["staged_paths"]
    outside_paths = report["outside_paths"]
    cached_diff = report["cached_diff"]
    print(f"Checkpoint: {args.checkpoint}")
    print(f"Allowlisted path count: {len(paths)}")
    print("Staged paths:")
    for path in staged_paths:
        print(f"  {path}")
    print("Staged paths outside allowlist:")
    if outside_paths:
        for path in outside_paths:
            print(f"  {path}")
    else:
        print("  (none)")
    print("Allowlisted cached diff:")
    print(cached_diff, end="" if cached_diff.endswith("\n") or not cached_diff else "\n")
    return 1 if outside_paths else 0


if __name__ == "__main__":
    raise SystemExit(main())
