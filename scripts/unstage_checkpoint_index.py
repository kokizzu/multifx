#!/usr/bin/env python3
"""Safely remove one reviewed checkpoint patch from the Git index only.

Usage is routed through Make targets. `plan` prints the complete cached patch
and its SHA-256. `apply` requires that reviewed digest, verifies the exact
checkpoint path allowlist again, then reverse-applies only that patch to the
index. It never resets or writes the worktree.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVIEW_RECORD = Path(tempfile.gettempdir()) / "multifx-checkpoint-unstage-review.json"


def git(*args: str, input_text: str | None = None) -> str:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, input=input_text, capture_output=True,
        text=True, check=False,
    )
    if result.returncode != 0:
        detail = "\n".join(
            part.strip() for part in (result.stdout, result.stderr)
            if part and part.strip()
        )
        raise SystemExit(detail or f"git {' '.join(args)} failed")
    return result.stdout


def selected_checkpoint(checkpoint: str) -> tuple[list[str], str]:
    import publish_checkpoint

    paths, _deferred, _branch, remote_url = publish_checkpoint.inspect(checkpoint)
    if not paths:
        raise SystemExit("Checkpoint has no selected paths; refusing index mutation")
    if any(path.startswith(".github/workflows/") for path in paths):
        raise SystemExit("Workflow paths are forbidden in checkpoint index recovery")
    return list(paths), remote_url


def cached_checkpoint_patch(checkpoint: str) -> tuple[list[str], str, str]:
    paths, remote_url = selected_checkpoint(checkpoint)
    staged_paths = set(git("diff", "--cached", "--name-only").splitlines())
    expected_paths = set(paths)
    if staged_paths != expected_paths:
        extra = sorted(staged_paths - expected_paths)
        missing = sorted(expected_paths - staged_paths)
        raise SystemExit(
            "Refusing to unstage: cached paths must equal the checkpoint whitelist. "
            f"Extra={extra}; missing={missing}"
        )

    patch = git(
        "diff", "--cached", "--binary", "--no-ext-diff", "--no-color",
        "--unified=0", "--", *paths,
    )
    patch_paths = {
        match.group(1)
        for match in re.finditer(r"^diff --git a/(.+?) b/[^\n]+$", patch, re.MULTILINE)
    }
    if patch_paths != expected_paths:
        raise SystemExit(
            "Refusing to unstage: patch file headers do not match the checkpoint "
            f"whitelist. Found={sorted(patch_paths)}"
        )
    if not patch:
        raise SystemExit("Refusing to unstage an empty cached patch")
    return paths, patch, remote_url


def worktree_snapshot() -> dict[str, tuple[int, str]]:
    """Hash tracked and nonignored untracked paths, independent of index state."""
    head_paths = set(
        git("ls-tree", "-r", "-z", "--name-only", "HEAD").split("\0")
    )
    work_paths = set(
        git("ls-files", "-c", "-o", "--exclude-standard", "-z").split("\0")
    )
    work_paths.discard("")
    snapshots: dict[str, tuple[int, str]] = {}
    for relative_path in sorted(head_paths | work_paths):
        if not relative_path:
            continue
        absolute_path = ROOT / relative_path
        try:
            info = os.lstat(absolute_path)
        except FileNotFoundError:
            snapshots[relative_path] = (0, "missing")
            continue
        mode = stat.S_IFMT(info.st_mode) | stat.S_IMODE(info.st_mode)
        if stat.S_ISREG(info.st_mode):
            value = hashlib.sha256(absolute_path.read_bytes()).hexdigest()
        elif stat.S_ISLNK(info.st_mode):
            value = os.readlink(absolute_path)
        else:
            value = f"special:{info.st_size}"
        snapshots[relative_path] = (mode, value)
    return snapshots


def plan(checkpoint: str) -> None:
    paths, patch, remote_url = cached_checkpoint_patch(checkpoint)
    digest = hashlib.sha256(patch.encode("utf-8")).hexdigest()
    REVIEW_RECORD.write_text(
        json.dumps(
            {"checkpoint": checkpoint, "paths": paths, "sha256": digest},
            sort_keys=True,
        ) + "\n",
        encoding="utf-8",
    )
    print(f"Repository: {remote_url}")
    print(f"Checkpoint: {checkpoint}")
    print("Exact staged path allowlist:")
    for path in paths:
        print(f"  {path}")
    print(f"Cached patch SHA-256: {digest}")
    print(f"Review record: {REVIEW_RECORD}")
    print("Review the complete cached patch below before running apply:")
    print("----- BEGIN EXACT CACHED PATCH -----")
    print(patch, end="" if patch.endswith("\n") else "\n")
    print("----- END EXACT CACHED PATCH -----")


def apply(checkpoint: str) -> None:
    try:
        reviewed = json.loads(REVIEW_RECORD.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise SystemExit(f"No valid cached-patch review record; rerun plan: {error}")
    if reviewed.get("checkpoint") != checkpoint:
        raise SystemExit("Review record is for a different checkpoint; rerun plan")
    paths, patch, remote_url = cached_checkpoint_patch(checkpoint)
    digest = hashlib.sha256(patch.encode("utf-8")).hexdigest()
    if reviewed.get("paths") != paths or reviewed.get("sha256") != digest:
        raise SystemExit(
            "Cached patch changed after review; refusing index mutation. "
            f"Current SHA-256={digest}"
        )

    worktree_before = worktree_snapshot()
    git(
        "apply", "--cached", "--reverse", "--unidiff-zero",
        "--whitespace=nowarn", "-",
        input_text=patch,
    )
    staged_after = set(git("diff", "--cached", "--name-only").splitlines())
    if staged_after:
        raise SystemExit(
            "Index reverse-apply left staged paths; stop and inspect: "
            + ", ".join(sorted(staged_after))
        )
    if worktree_snapshot() != worktree_before:
        raise SystemExit("Worktree content changed during index-only reverse-apply")

    print(f"Safely unstaged checkpoint {checkpoint} from {remote_url}.")
    print(f"Reverse-applied cached patch SHA-256: {digest}")
    print("Verified: index is clear; tracked/nonignored paths, modes, and content hashes are unchanged.")
    print("Paths preserved in the worktree:")
    for path in paths:
        print(f"  {path}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="action", required=True)
    plan_parser = subparsers.add_parser("plan")
    plan_parser.add_argument("checkpoint")
    apply_parser = subparsers.add_parser("apply")
    apply_parser.add_argument("checkpoint")
    args = parser.parse_args()
    if args.action == "plan":
        plan(args.checkpoint)
    else:
        apply(args.checkpoint)
    return 0


if __name__ == "__main__":
    sys.exit(main())
