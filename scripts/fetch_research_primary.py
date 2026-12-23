#!/usr/bin/env python3
"""Fetch the verified primary branch without changing the worktree."""

from __future__ import annotations

import subprocess


def run_git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], check=False, capture_output=True, text=True)


def require_ok(result: subprocess.CompletedProcess[str], action: str) -> str:
    if result.returncode:
        raise SystemExit(f"{action} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def main() -> None:
    branch = require_ok(run_git("branch", "--show-current"), "read current branch")
    if branch != "main":
        raise SystemExit(f"refusing to fetch task changes from non-primary branch {branch!r}")

    remote_url = require_ok(run_git("remote", "get-url", "origin"), "read origin URL")
    if not remote_url.endswith("github.com/kokizzu/multifx.git"):
        raise SystemExit(f"origin is not kokizzu/multifx: {remote_url}")

    print(f"verified repository: {remote_url}")
    print("verified default branch: main (GitHub repository metadata)")
    before = require_ok(run_git("rev-parse", "HEAD"), "read local HEAD")
    require_ok(run_git("fetch", "--no-tags", "origin", "main"), "fetch origin/main")
    after = require_ok(run_git("rev-parse", "refs/remotes/origin/main"),
                       "read fetched origin/main")
    ancestry = run_git("merge-base", "--is-ancestor", before,
                       "refs/remotes/origin/main")
    print(f"local HEAD: {before}")
    print(f"origin/main: {after}")
    print(f"local HEAD is ancestor of origin/main: {'yes' if ancestry.returncode == 0 else 'no'}")
    print("worktree unchanged; no pull or branch update performed")


if __name__ == "__main__":
    main()
