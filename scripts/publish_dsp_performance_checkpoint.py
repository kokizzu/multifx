#!/usr/bin/env python3
"""Publish the DSP benchmark with an isolated Git index and safe push checks."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
PLAN_PATH = Path("/tmp/multifx-dsp-performance-plan.json")
PRIMARY_BRANCH = "main"
ORIGIN = "ssh://git@github.com/kokizzu/multifx.git"
MAKEFILE_INCLUDE = "include make/performance.mk"
COMMIT_MESSAGE = "bench: compare Goose and C++ DSP performance"
CHECKPOINT_FILES = (
    "DSP_PERFORMANCE_REQUIREMENTS.md",
    "make/performance.mk",
    "benchmarks/language_dsp_cpp.cpp",
    "benchmarks/language_dsp_goose.goose",
    "scripts/benchmark_language_dsp.py",
    "scripts/bootstrap_goose_for_benchmark.py",
    "scripts/publish_dsp_performance_checkpoint.py",
)


def git(args: list[str], *, env: dict[str, str] | None = None, check: bool = True) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if check and result.returncode:
        raise RuntimeError(
            f"git {' '.join(args)} failed ({result.returncode}): "
            f"{result.stderr.strip() or result.stdout.strip()}"
        )
    return result.stdout


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def index_path() -> Path:
    value = git(["rev-parse", "--git-path", "index"]).strip()
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def verify_repository() -> tuple[str, str, str, str]:
    branch = git(["branch", "--show-current"]).strip()
    if branch != PRIMARY_BRANCH:
        raise RuntimeError(f"expected primary branch {PRIMARY_BRANCH}, found {branch!r}")
    origin = git(["remote", "get-url", "origin"]).strip()
    if origin.rstrip("/").removesuffix(".git") != ORIGIN.removesuffix(".git"):
        raise RuntimeError(f"unexpected origin: {origin}")
    head = git(["rev-parse", "HEAD"]).strip()
    symref = git(["ls-remote", "--symref", "origin", "HEAD"])
    default_branch = ""
    for line in symref.splitlines():
        if line.startswith("ref: refs/heads/") and line.endswith("\tHEAD"):
            default_branch = line.split("refs/heads/", 1)[1].split("\t", 1)[0]
            break
    if default_branch != PRIMARY_BRANCH:
        raise RuntimeError(f"origin default branch is {default_branch!r}, expected main")
    remote_lines = git(["ls-remote", "origin", f"refs/heads/{PRIMARY_BRANCH}"]).splitlines()
    if len(remote_lines) != 1:
        raise RuntimeError(f"could not uniquely verify origin/{PRIMARY_BRANCH}")
    remote_sha = remote_lines[0].split()[0]
    if remote_sha != head:
        raise RuntimeError(
            f"local HEAD {head} is not the current origin/{PRIMARY_BRANCH} {remote_sha}; "
            "reconcile the primary branch before publishing"
        )
    return branch, origin, head, remote_sha


def verify_worktree_files() -> dict[str, str]:
    hashes: dict[str, str] = {}
    tracked = set(git(["ls-tree", "-r", "--name-only", "HEAD"]).splitlines())
    for relative in CHECKPOINT_FILES:
        if relative in tracked:
            raise RuntimeError(f"checkpoint path already exists in HEAD: {relative}")
        path = ROOT / relative
        if not path.is_file():
            raise RuntimeError(f"checkpoint file missing: {relative}")
        if relative.startswith(".github/workflows/"):
            raise RuntimeError("workflow files are excluded from this checkpoint")
        hashes[relative] = sha256_bytes(path.read_bytes())

    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
    lines = [line.strip() for line in makefile.splitlines() if line.strip()]
    if lines.count(MAKEFILE_INCLUDE) != 1 or lines[-1] != MAKEFILE_INCLUDE:
        raise RuntimeError("Makefile must contain one final include for make/performance.mk")
    return hashes


def current_plan() -> dict[str, object]:
    branch, origin, head, remote_sha = verify_repository()
    hashes = verify_worktree_files()
    real_index = index_path()
    return {
        "branch": branch,
        "origin": origin,
        "head": head,
        "default_branch": PRIMARY_BRANCH,
        "remote_sha": remote_sha,
        "real_index_sha256": sha256_bytes(real_index.read_bytes()),
        "files": hashes,
        "makefile_change": "add one include line to HEAD:Makefile only",
        "commit_message": COMMIT_MESSAGE,
    }


def git_with_index(index: Path, args: list[str]) -> str:
    env = os.environ.copy()
    env["GIT_INDEX_FILE"] = str(index)
    return git(args, env=env)


def build_isolated_index(head: str, index: Path) -> list[str]:
    env = os.environ.copy()
    env["GIT_INDEX_FILE"] = str(index)
    git(["read-tree", head], env=env)
    git(["add", "--", *CHECKPOINT_FILES], env=env)

    original_makefile = git(["show", f"{head}:Makefile"])
    if MAKEFILE_INCLUDE in original_makefile.splitlines():
        raise RuntimeError("HEAD:Makefile already includes the performance targets")
    updated_makefile = original_makefile
    if updated_makefile and not updated_makefile.endswith("\n"):
        updated_makefile += "\n"
    updated_makefile += MAKEFILE_INCLUDE + "\n"
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="\n") as staged_makefile:
        staged_makefile.write(updated_makefile)
        staged_makefile.flush()
        blob = git(["hash-object", "-w", staged_makefile.name]).strip()
    git(["update-index", "--add", "--cacheinfo", f"100644,{blob},Makefile"], env=env)

    selected = git(["diff", "--cached", "--name-only"], env=env).splitlines()
    expected = sorted([*CHECKPOINT_FILES, "Makefile"])
    if sorted(selected) != expected:
        raise RuntimeError(f"isolated index contains unexpected paths: {selected}")
    git(["diff", "--cached", "--check"], env=env)
    return selected


def show_plan(plan: dict[str, object]) -> None:
    with tempfile.NamedTemporaryFile(prefix="multifx-dsp-index-", dir="/tmp") as handle:
        index = Path(handle.name)
        selected = build_isolated_index(str(plan["head"]), index)
        env = os.environ.copy()
        env["GIT_INDEX_FILE"] = str(index)
        stat = git(["diff", "--cached", "--stat"], env=env)
        print(f"Repository: {ORIGIN}")
        print(f"Primary branch: {plan['branch']} (remote default verified)")
        print(f"Base commit: {plan['head']}")
        print("Real user index: unchanged; isolated temporary index used")
        print("Selected paths:")
        for path in selected:
            print(f"  {path}")
        print("Staged diff check: clean")
        print("Diff summary:")
        print(stat.rstrip())
        print("Makefile patch is derived from HEAD and adds only the performance include.")
        print("No workflows, pre-existing staged changes, or other worktree edits are selected.")


def save_plan(plan: dict[str, object]) -> None:
    encoded = json.dumps(plan, indent=2, sort_keys=True) + "\n"
    if PLAN_PATH.exists():
        if PLAN_PATH.read_text(encoding="utf-8") != encoded:
            raise RuntimeError(f"a different checkpoint plan already exists: {PLAN_PATH}")
        return
    temporary = PLAN_PATH.with_suffix(".tmp")
    temporary.write_text(encoded, encoding="utf-8")
    temporary.replace(PLAN_PATH)


def load_and_verify_plan() -> dict[str, object]:
    if not PLAN_PATH.is_file():
        raise RuntimeError(f"run the plan target first; missing {PLAN_PATH}")
    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    commit_sha = plan.get("commit_sha")
    if commit_sha:
        head = git(["rev-parse", "HEAD"]).strip()
        if head != commit_sha:
            raise RuntimeError("local HEAD changed after the planned commit")
        if sha256_bytes(index_path().read_bytes()) != plan["real_index_sha256"]:
            raise RuntimeError("the user's real staging index changed after planning")
        return plan
    now = current_plan()
    for key in ("branch", "origin", "head", "default_branch", "remote_sha", "real_index_sha256", "files", "makefile_change", "commit_message"):
        if now[key] != plan.get(key):
            raise RuntimeError(f"checkpoint changed after planning: {key}")
    return plan


def publish() -> int:
    plan = load_and_verify_plan()
    commit_sha = str(plan.get("commit_sha", ""))
    if not commit_sha:
        with tempfile.NamedTemporaryFile(prefix="multifx-dsp-index-", dir="/tmp") as handle:
            index = Path(handle.name)
            selected = build_isolated_index(str(plan["head"]), index)
            env = os.environ.copy()
            env["GIT_INDEX_FILE"] = str(index)
            print("Publishing reviewed selected paths:")
            for path in selected:
                print(f"  {path}")
            git(["commit", "-m", COMMIT_MESSAGE], env=env)
        commit_sha = git(["rev-parse", "HEAD"]).strip()
        plan["commit_sha"] = commit_sha
        PLAN_PATH.write_text(json.dumps(plan, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    parent = git(["rev-parse", f"{commit_sha}^1"]).strip()
    if parent != str(plan["head"]):
        raise RuntimeError("planned commit does not have the verified base as its parent")
    remote_lines = git(["ls-remote", "origin", f"refs/heads/{PRIMARY_BRANCH}"]).splitlines()
    if len(remote_lines) != 1 or remote_lines[0].split()[0] != parent:
        raise RuntimeError("origin/main moved; refusing to push over remote changes")
    print(f"Pushing {commit_sha} to origin/{PRIMARY_BRANCH} with ordinary git push")
    git(["push", "origin", PRIMARY_BRANCH])
    published = git(["ls-remote", "origin", f"refs/heads/{PRIMARY_BRANCH}"]).splitlines()
    if len(published) != 1 or published[0].split()[0] != commit_sha:
        raise RuntimeError("push returned but origin/main does not contain the checkpoint commit")
    if sha256_bytes(index_path().read_bytes()) != plan["real_index_sha256"]:
        raise RuntimeError("the user's original staging index changed during publication")
    PLAN_PATH.unlink()
    print(f"Published and verified {commit_sha} on origin/{PRIMARY_BRANCH}")
    return 0


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in ("plan", "publish"):
        raise RuntimeError("usage: publish_dsp_performance_checkpoint.py plan|publish")
    if git(["rev-parse", "--show-toplevel"]).strip() != str(ROOT):
        raise RuntimeError("unexpected repository root")
    if sys.argv[1] == "plan":
        plan = current_plan()
        show_plan(plan)
        save_plan(plan)
        print(f"Reviewed plan saved: {PLAN_PATH}")
        return 0
    return publish()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"DSP checkpoint publication failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
