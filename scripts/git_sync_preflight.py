#!/usr/bin/env python3
"""Fetch the verified primary branch and report safe synchronization state."""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_REMOTE_URLS = {
    "ssh://git@github.com/kokizzu/multifx.git",
    "git@github.com:kokizzu/multifx.git",
    "https://github.com/kokizzu/multifx.git",
}


def git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        check=True,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return result.stdout.strip()


def main() -> int:
    remote_url = git("remote", "get-url", "origin")
    if remote_url not in EXPECTED_REMOTE_URLS:
        raise SystemExit(f"Unexpected origin URL; refusing sync: {remote_url}")

    default_ref = ""
    for line in git("ls-remote", "--symref", "origin", "HEAD").splitlines():
        if line.startswith("ref: refs/heads/") and line.endswith("\tHEAD"):
            default_ref = line.removeprefix("ref: refs/heads/").split("\t", 1)[0]
            break
    if not default_ref:
        raise SystemExit("Could not verify origin's default branch from its HEAD symref")

    branch = git("symbolic-ref", "--quiet", "--short", "HEAD")
    upstream = git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    if branch != default_ref or upstream != f"origin/{default_ref}":
        raise SystemExit(
            f"Primary-branch mismatch: local={branch}, upstream={upstream}, "
            f"verified default=origin/{default_ref}"
        )

    git(
        "fetch",
        "origin",
        f"refs/heads/{default_ref}:refs/remotes/origin/{default_ref}",
    )
    left, right = git(
        "rev-list", "--left-right", "--count", f"HEAD...origin/{default_ref}"
    ).split()
    ahead, behind = int(left), int(right)
    status = git("status", "--short", "--untracked-files=all")
    entries = status.splitlines() if status else []
    staged = sum(line[0] not in (" ", "?") for line in entries)
    unstaged = sum(line[1] not in " " for line in entries if not line.startswith("??"))
    untracked = sum(line.startswith("??") for line in entries)

    print(f"Repository: kokizzu/multifx ({remote_url})")
    print(f"Verified primary: {default_ref}; local branch/upstream: {branch}/{upstream}")
    print(f"Ahead/behind after fetching origin/{default_ref}: {ahead}/{behind}")
    print(f"Index/worktree state: staged={staged}, unstaged={unstaged}, untracked={untracked}")
    if ahead:
        commits = git("log", "--oneline", f"origin/{default_ref}..HEAD")
        print("Local-only commits:")
        print(commits or "(none)")

    dirty = bool(entries)
    if behind and dirty:
        print("BLOCKED: upstream is ahead while the index/worktree is dirty; no merge attempted.")
        return 2
    if ahead and behind:
        print("BLOCKED: branch diverged; inspect both commit ranges before any rewrite.")
        return 2
    if behind:
        git("merge", "--ff-only", f"origin/{default_ref}")
        print(f"Fast-forwarded clean {branch} to origin/{default_ref}.")
    elif ahead:
        print("Local branch is ahead; no publication attempted by preflight.")
    else:
        print("Local primary branch matches the fetched upstream.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
