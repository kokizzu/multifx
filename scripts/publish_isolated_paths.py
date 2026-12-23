#!/usr/bin/env python3
"""Plan, verify, or publish an explicit file set through a temporary Git index."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parent.parent
PLAN_ROOT = Path(tempfile.gettempdir())
DEFAULT_MESSAGE = "chore: publish selected validated paths"
EXPECTED_REPO = ("github.com", "kokizzu", "multifx")
SAFE_PATH = re.compile(r"^[A-Za-z0-9._/-]+$")


def _real_git_env() -> dict[str, str]:
    env = os.environ.copy()
    env.pop("GIT_INDEX_FILE", None)
    env["GIT_OPTIONAL_LOCKS"] = "0"
    return env


def _run_git(*args: str, env: dict[str, str] | None = None, cwd: Path = ROOT) -> bytes:
    result = subprocess.run(
        ["git", *args], cwd=cwd, env=env or os.environ.copy(),
        capture_output=True, check=False,
    )
    if result.returncode:
        details = b"\n".join(part.strip() for part in (result.stdout, result.stderr) if part.strip())
        raise SystemExit(details.decode("utf-8", errors="replace") or f"git {' '.join(args)} failed")
    return result.stdout


def _git_text(*args: str, env: dict[str, str] | None = None, cwd: Path = ROOT) -> str:
    return _run_git(*args, env=env, cwd=cwd).decode("utf-8", errors="surrogateescape")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _index_path() -> Path:
    raw = _git_text("rev-parse", "--git-path", "index", env=_real_git_env()).strip()
    path = Path(raw)
    return path if path.is_absolute() else ROOT / path


def _index_sha256() -> str:
    path = _index_path()
    return _file_sha256(path) if path.is_file() else "missing"


def _canonical_remote(raw: str) -> str:
    if raw.startswith("git@github.com:"):
        host = "github.com"
        repository = raw.removeprefix("git@github.com:")
    else:
        parsed = urlsplit(raw)
        host = (parsed.hostname or "").lower()
        repository = parsed.path.lstrip("/")
        if parsed.password is not None or (
            parsed.username is not None
            and not (parsed.scheme == "ssh" and parsed.username == "git")
        ):
            raise SystemExit("refusing remote URLs with embedded credentials")
        if parsed.port is not None or parsed.query or parsed.fragment:
            raise SystemExit(f"refusing noncanonical GitHub remote URL: {raw}")
    if repository.endswith(".git"):
        repository = repository[:-4]
    parts = repository.split("/")
    identity = (host.lower(), *(part.lower() for part in parts))
    if identity != EXPECTED_REPO:
        raise SystemExit(
            f"refusing remote outside exact kokizzu/multifx identity: {raw}"
        )
    return "github.com/kokizzu/multifx"


def _repository_state() -> tuple[str, str, str]:
    remote_url = _git_text("remote", "get-url", "origin", env=_real_git_env()).strip()
    canonical_remote = _canonical_remote(remote_url)
    branch = _git_text("branch", "--show-current", env=_real_git_env()).strip()
    if branch != "main":
        raise SystemExit(f"refusing non-primary branch: expected main, current {branch or 'detached HEAD'}")
    upstream = _git_text(
        "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}", env=_real_git_env(),
    ).strip()
    if upstream != "origin/main":
        raise SystemExit(f"refusing unexpected tracked upstream: {upstream or 'none'}")
    symref = _git_text("ls-remote", "--symref", "origin", "HEAD", env=_real_git_env())
    default_ref = next(
        (line.split()[1] for line in symref.splitlines() if line.startswith("ref:")),
        "",
    )
    if default_ref != "refs/heads/main":
        raise SystemExit(f"upstream default branch is {default_ref or 'unknown'}, expected main")
    remote_main = next(
        (line.split()[0] for line in _git_text(
            "ls-remote", "origin", "refs/heads/main", env=_real_git_env(),
        ).splitlines() if line.strip()),
        "",
    )
    head = _git_text("rev-parse", "HEAD", env=_real_git_env()).strip()
    if not remote_main or head != remote_main:
        raise SystemExit("local main is not exactly at current origin/main; synchronize safely first")
    return canonical_remote, remote_url, head


def _normalize_paths(raw_paths: list[str]) -> tuple[str, ...]:
    if not raw_paths:
        raise SystemExit("provide one or more --path repository-relative file paths")
    if len(set(raw_paths)) != len(raw_paths):
        raise SystemExit("duplicate --path arguments are not allowed")
    normalized: list[str] = []
    for raw in raw_paths:
        if not SAFE_PATH.fullmatch(raw) or raw.startswith("-") or "\\" in raw:
            raise SystemExit(f"unsafe path syntax: {raw!r}")
        if raw.startswith("/") or any(part in ("", ".", "..") for part in raw.split("/")):
            raise SystemExit(f"path must be a normalized repository-relative file: {raw!r}")
        path = PurePosixPath(raw)
        if ".git" in path.parts:
            raise SystemExit(f"refusing to publish Git metadata path: {raw}")
        if raw.lower() == ".github/workflows" or raw.lower().startswith(".github/workflows/"):
            raise SystemExit(f"refusing workflow path: {raw}")
        resolved = (ROOT / Path(*path.parts)).resolve(strict=False)
        try:
            resolved.relative_to(ROOT)
        except ValueError as error:
            raise SystemExit(f"path resolves outside the repository: {raw}") from error
        actual = ROOT / Path(*path.parts)
        if actual.is_symlink() or (actual.exists() and not actual.is_file()):
            raise SystemExit(f"expected an ordinary file path, found symlink or directory: {raw}")
        normalized.append(path.as_posix())
    return tuple(sorted(normalized))


def _parse_status_paths(status: bytes) -> list[str]:
    fields = status.split(b"\0")
    paths: list[str] = []
    index = 0
    while index < len(fields) - 1:
        record = fields[index]
        index += 1
        if not record:
            continue
        if len(record) < 4 or record[2:3] != b" ":
            raise SystemExit("could not safely parse porcelain status while snapshotting worktree")
        code, path = record[:2], os.fsdecode(record[3:])
        paths.append(path)
        if b"R" in code or b"C" in code:
            if index >= len(fields) - 1:
                raise SystemExit("incomplete rename record in Git status")
            paths.append(os.fsdecode(fields[index]))
            index += 1
    return sorted(set(paths))


def _directory_fingerprint(path: Path) -> str:
    digest = hashlib.sha256()
    for current, dirs, files in os.walk(path, followlinks=False):
        dirs[:] = sorted(name for name in dirs if name != ".git")
        for name in sorted(files):
            item = Path(current) / name
            relative = item.relative_to(path).as_posix()
            digest.update(relative.encode("utf-8", errors="surrogateescape"))
            digest.update(b"\0")
            if item.is_symlink():
                digest.update(os.readlink(item).encode("utf-8", errors="surrogateescape"))
            elif item.is_file():
                digest.update(_file_sha256(item).encode("ascii"))
            digest.update(b"\0")
    return digest.hexdigest()


def _path_fingerprint(repo: Path, relative: str) -> str:
    path = repo / relative
    if path.is_symlink():
        return "symlink:" + os.readlink(path)
    if path.is_file():
        return "file:" + _file_sha256(path)
    if path.is_dir():
        # Dirty submodules and unusual untracked directories are covered by a
        # content digest without following symlinks or hashing nested .git data.
        return "directory:" + _directory_fingerprint(path)
    return "missing"


def _worktree_snapshot() -> tuple[str, list[str], dict[str, str]]:
    env = _real_git_env()
    status = _run_git("status", "--porcelain=v1", "-z", "--untracked-files=all", env=env)
    dirty_paths = _parse_status_paths(status)
    path_hashes = {path: _path_fingerprint(ROOT, path) for path in dirty_paths}
    payload = json.dumps(
        {"status": status.hex(), "paths": path_hashes},
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return _sha256(payload), dirty_paths, path_hashes


def _real_snapshot() -> dict[str, Any]:
    before_index = _index_sha256()
    worktree_sha, dirty_paths, path_hashes = _worktree_snapshot()
    after_index = _index_sha256()
    if before_index != after_index:
        raise SystemExit("real Git index changed while taking a read-only snapshot")
    return {
        "real_index_sha256": before_index,
        "worktree_sha256": worktree_sha,
        "dirty_worktree_paths": dirty_paths,
        "dirty_worktree_file_hashes": path_hashes,
    }


def _isolated_patch(paths: tuple[str, ...]) -> tuple[str, str, str]:
    with tempfile.TemporaryDirectory(prefix="multifx-explicit-path-index-") as temporary_directory:
        index = Path(temporary_directory) / "index"
        env = os.environ.copy()
        if env.get("GIT_INDEX_FILE"):
            raise SystemExit("refusing nested temporary-index operation")
        env["GIT_INDEX_FILE"] = str(index)
        env["GIT_OPTIONAL_LOCKS"] = "0"
        _run_git("read-tree", "HEAD", env=env)
        _run_git("add", "-A", "--", *paths, env=env)
        changed = _run_git(
            "diff", "--cached", "--name-only", "--no-renames", "-z", env=env,
        ).split(b"\0")
        staged_paths = sorted(os.fsdecode(path) for path in changed if path)
        if staged_paths != list(paths):
            raise SystemExit(
                "selected paths must all have changes and match the temporary index exactly; "
                f"expected={list(paths)}, staged={staged_paths}"
            )
        _run_git("diff", "--cached", "--check", env=env)
        patch = _run_git("diff", "--cached", "--binary", "--no-ext-diff", env=env)
        patch_sha = _sha256(patch)
        stat = _git_text("diff", "--cached", "--stat", "--no-renames", env=env).rstrip()
        return patch_sha, patch.decode("utf-8", errors="replace"), stat


def _plan_path(base_commit: str, paths: tuple[str, ...], message: str, patch_sha: str) -> Path:
    key = json.dumps(
        {"base": base_commit, "paths": paths, "message": message, "patch": patch_sha},
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return PLAN_ROOT / f"multifx-explicit-paths-{_sha256(key)[:20]}.json"


def _prepare(paths: tuple[str, ...], message: str) -> tuple[dict[str, Any], str, str]:
    canonical_remote, remote_url, base_commit = _repository_state()
    before = _real_snapshot()
    selected_hashes_before = {path: _path_fingerprint(ROOT, path) for path in paths}
    patch_sha, patch, stat = _isolated_patch(paths)
    after = _real_snapshot()
    selected_hashes_after = {path: _path_fingerprint(ROOT, path) for path in paths}
    if before != after or selected_hashes_before != selected_hashes_after:
        raise SystemExit("real index/worktree changed during isolated planning; refusing to continue")
    plan: dict[str, Any] = {
        "schema": 1,
        "repository": canonical_remote,
        "remote_url": remote_url,
        "branch": "main",
        "base_commit": base_commit,
        "paths": list(paths),
        "message": message,
        "patch_sha256": patch_sha,
        "selected_worktree_file_hashes": selected_hashes_before,
        **before,
    }
    return plan, patch, stat


def _write_plan(plan: dict[str, Any]) -> Path:
    path = _plan_path(
        plan["base_commit"], tuple(plan["paths"]), plan["message"], plan["patch_sha256"],
    )
    serialized = json.dumps(plan, indent=2, sort_keys=True) + "\n"
    if path.exists():
        if path.read_text(encoding="utf-8") != serialized:
            raise SystemExit("refusing to overwrite a different isolated path review plan")
    else:
        path.write_text(serialized, encoding="utf-8")
    return path


def _load_reviewed_plan(plan: dict[str, Any]) -> Path:
    path = _plan_path(
        plan["base_commit"], tuple(plan["paths"]), plan["message"], plan["patch_sha256"],
    )
    if not path.is_file():
        raise SystemExit(f"no matching reviewed isolated path plan exists: {path}")
    reviewed = json.loads(path.read_text(encoding="utf-8"))
    if reviewed != plan:
        raise SystemExit("selected paths or worktree/index state differ from the reviewed plan")
    return path


def _verify_live_state(plan: dict[str, Any]) -> None:
    canonical_remote, remote_url, base_commit = _repository_state()
    if canonical_remote != plan["repository"] or remote_url != plan["remote_url"]:
        raise SystemExit("remote identity changed since plan review")
    if base_commit != plan["base_commit"]:
        raise SystemExit("local main advanced since plan review")
    current = _real_snapshot()
    for key in ("real_index_sha256", "worktree_sha256"):
        if current[key] != plan[key]:
            raise SystemExit(f"{key} changed since plan review; refusing")


def _print_plan(plan: dict[str, Any], patch: str, stat: str) -> None:
    print(f"Repository: {plan['repository']} ({plan['remote_url']})")
    print(f"Branch: {plan['branch']} (verified upstream default)")
    print(f"Base commit: {plan['base_commit']}")
    print(f"Commit message: {plan['message']}")
    print("Exact selected paths:")
    for path in plan["paths"]:
        print("  " + path)
    print("Temporary-index diff summary:")
    print(stat or "(empty)")
    print("Temporary-index patch:")
    print(patch, end="" if patch.endswith("\n") else "\n")
    print("Real index SHA-256:", plan["real_index_sha256"])
    print("Real worktree snapshot SHA-256:", plan["worktree_sha256"])
    print("No real index or worktree files were staged or modified.")


def _publish(plan: dict[str, Any], plan_file: Path) -> None:
    # Rebuild the reviewed tree under another private index, then commit that
    # tree. The user's real index is never selected by Git during this path.
    before = _real_snapshot()
    if before["real_index_sha256"] != plan["real_index_sha256"] or before["worktree_sha256"] != plan["worktree_sha256"]:
        raise SystemExit("real index/worktree changed immediately before commit")
    with tempfile.TemporaryDirectory(prefix="multifx-explicit-path-index-") as temporary_directory:
        env = os.environ.copy()
        env["GIT_INDEX_FILE"] = str(Path(temporary_directory) / "index")
        env["GIT_OPTIONAL_LOCKS"] = "0"
        _run_git("read-tree", plan["base_commit"], env=env)
        _run_git("add", "-A", "--", *plan["paths"], env=env)
        changed = _run_git(
            "diff", "--cached", "--name-only", "--no-renames", "-z", env=env,
        ).split(b"\0")
        staged_paths = sorted(os.fsdecode(path) for path in changed if path)
        if staged_paths != plan["paths"]:
            raise SystemExit("temporary index changed after verification; refusing to commit")
        patch = _run_git("diff", "--cached", "--binary", "--no-ext-diff", env=env)
        if _sha256(patch) != plan["patch_sha256"]:
            raise SystemExit("temporary-index patch changed after verification; refusing to commit")
        _run_git("diff", "--cached", "--check", env=env)
        current_head = _git_text("rev-parse", "HEAD", env=_real_git_env()).strip()
        if current_head != plan["base_commit"]:
            raise SystemExit("local main advanced after review; refusing to commit")
        tree = _git_text("write-tree", env=env).strip()
        _run_git("commit", "-m", plan["message"], env=env)

    commit = _git_text("rev-parse", "HEAD", env=_real_git_env()).strip()
    committed_tree = _git_text("rev-parse", f"{commit}^{{tree}}", env=_real_git_env()).strip()
    committed_parent = _git_text("rev-parse", f"{commit}^", env=_real_git_env()).strip()
    if committed_tree != tree or committed_parent != plan["base_commit"]:
        raise SystemExit("new HEAD does not match the reviewed temporary-index tree and parent")
    current_index_sha = _index_sha256()
    if current_index_sha != plan["real_index_sha256"]:
        raise SystemExit("real staging index changed during commit; refusing to push")
    # HEAD changed, so porcelain status naturally changes. Compare every file
    # that was dirty at review time and every selected file by content instead.
    check_paths = sorted(set(plan["dirty_worktree_paths"]) | set(plan["paths"]))
    current_hashes = {path: _path_fingerprint(ROOT, path) for path in check_paths}
    expected_hashes = {
        path: plan["dirty_worktree_file_hashes"].get(
            path, plan["selected_worktree_file_hashes"].get(path),
        )
        for path in check_paths
    }
    if current_hashes != expected_hashes:
        raise SystemExit("worktree file contents changed during commit; refusing to push")
    _, post_dirty_paths, _ = _worktree_snapshot()
    if not set(post_dirty_paths).issubset(set(plan["dirty_worktree_paths"]) | set(plan["paths"])):
        raise SystemExit("commit hooks changed additional worktree paths; refusing to push")
    if _git_text("rev-parse", "HEAD", env=_real_git_env()).strip() != commit:
        raise SystemExit("local main changed after commit; refusing to push a different tip")
    _run_git("push", "origin", f"{commit}:refs/heads/main", env=_real_git_env())
    remote_main = next(
        (line.split()[0] for line in _git_text(
            "ls-remote", "origin", "refs/heads/main", env=_real_git_env(),
        ).splitlines() if line.strip()),
        "",
    )
    if remote_main != commit:
        raise SystemExit(f"push verification failed: local {commit}, remote {remote_main or 'missing'}")
    if _index_sha256() != plan["real_index_sha256"]:
        raise SystemExit("real staging index changed after push")
    plan_file.unlink(missing_ok=True)
    print(f"Published and verified {commit} on origin/main; real index hash unchanged.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("plan", "verify", "publish"))
    parser.add_argument("--path", action="append", default=[], help="exact repository-relative file path; repeat")
    parser.add_argument("--message", default=DEFAULT_MESSAGE, help="commit subject used by publish")
    args = parser.parse_args()
    paths = _normalize_paths(args.path)
    if "\n" in args.message or "\r" in args.message or not args.message.strip():
        parser.error("--message must be a nonempty single-line commit subject")
    plan, patch, stat = _prepare(paths, args.message)
    if args.mode == "plan":
        plan_file = _write_plan(plan)
        _print_plan(plan, patch, stat)
        print("Review plan saved outside the repository:", plan_file)
        return 0
    plan_file = _load_reviewed_plan(plan)
    _verify_live_state(plan)
    if args.mode == "verify":
        print("Reviewed path list, patch hash, primary branch, exact remote, HEAD, real index, and worktree verified.")
        print("No commit or push was performed.")
        return 0
    _publish(plan, plan_file)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
