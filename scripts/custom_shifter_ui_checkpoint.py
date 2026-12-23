#!/usr/bin/env python3
"""Safe private-index publisher for the Custom Shifter ID146 UI repair."""

from __future__ import annotations

import difflib
import hashlib
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Mapping


EXPECTED_BASE = "bf7d8c7970ec2981a9a657aa71e06fc85c88f2a9"
EXPECTED_ORIGIN = "ssh://git@github.com/kokizzu/multifx.git"
MESSAGE = "fix(web): integrate Fractal Custom Shifter at picker ID 146"
PATHS = (
    "EFFECTS_MATRIX.md",
    "src/web/wasm_chain.cpp",
    "web/app.js",
)
FORBIDDEN_ADDITIONS = (
    "Prime BBD",
    "prime-bbd-delay",
    'data-effect="147"',
    "147U",
)


class CheckpointError(RuntimeError):
    pass


def verify_ref_values(
    *, head: str, branch: str, local_main: str, origin_main: str,
    origin_url: str, expected_base: str = EXPECTED_BASE,
) -> None:
    """Fail closed unless this is the expected main checkout and remote."""
    expected_origin = EXPECTED_ORIGIN.lower().removesuffix(".git").rstrip("/")
    normalized_origin = origin_url.lower().removesuffix(".git").rstrip("/")
    if normalized_origin.startswith("git@github.com:"):
        normalized_origin = "ssh://git@github.com/" + normalized_origin.split(":", 1)[1]
    if branch != "main":
        raise CheckpointError(f"refusing non-primary checkout branch {branch!r}")
    if not (head == local_main == origin_main == expected_base):
        raise CheckpointError(
            "base mismatch: expected HEAD, local main, and origin/main all at "
            f"{expected_base}; got {head}, {local_main}, {origin_main}"
        )
    if normalized_origin != expected_origin:
        raise CheckpointError(f"unexpected origin identity {origin_url!r}")


def _one_line(text: str, prefix: str, source: str) -> str:
    matches = [line for line in text.splitlines(keepends=True) if line.startswith(prefix)]
    if len(matches) != 1:
        raise CheckpointError(f"expected one {prefix!r} line in {source}; found {len(matches)}")
    return matches[0]


def _insert_after(text: str, marker: str, addition: str, source: str) -> str:
    if text.count(marker) != 1:
        raise CheckpointError(f"expected one insertion marker in {source}: {marker!r}")
    return text.replace(marker, marker + addition, 1)


def _insert_before(text: str, marker: str, addition: str, source: str) -> str:
    if text.count(marker) != 1:
        raise CheckpointError(f"expected one insertion marker in {source}: {marker!r}")
    return text.replace(marker, addition + marker, 1)


def _git_patch(path: str, base_text: str, selected_text: str) -> str:
    diff = list(difflib.unified_diff(
        base_text.splitlines(keepends=True),
        selected_text.splitlines(keepends=True),
        fromfile=f"a/{path}", tofile=f"b/{path}", n=3,
    ))
    if not diff:
        raise CheckpointError(f"selected file has no changes: {path}")
    return f"diff --git a/{path} b/{path}\n" + "".join(diff)


def build_selected_files(
    base_texts: Mapping[str, str], local_texts: Mapping[str, str],
) -> dict[str, str]:
    """Merge only the three reviewed ID146 fragments onto base file contents."""
    if set(base_texts) != set(PATHS) or set(local_texts) != set(PATHS):
        raise CheckpointError(f"input file set must be exactly {PATHS}")

    base_app = base_texts["web/app.js"]
    local_app = local_texts["web/app.js"]
    name_line = _one_line(
        local_app,
        '  "Custom Shifter · project-authored monophonic two-map pitch shift",',
        "web/app.js",
    )
    if name_line in base_app:
        raise CheckpointError("Custom Shifter label already exists in base EFFECT_NAMES")
    app = _insert_after(
        base_app,
        '  "Barber Pole Phaser · project-authored Fractal-inspired sweep",\n',
        name_line,
        "web/app.js EFFECT_NAMES",
    )

    smoke_start = "async function runFractalCustomShifterBrowserSmokeTest(reference, captureView, captureBuffer) {"
    smoke_next = "async function runLadderFilterBrowserSmokeTest(reference, captureView, captureBuffer) {"
    if local_app.count(smoke_start) != 1 or local_app.count(smoke_next) != 1:
        raise CheckpointError("Custom Shifter smoke and Ladder smoke boundaries must each occur once")
    smoke_begin = local_app.index(smoke_start)
    smoke_end = local_app.index(smoke_next, smoke_begin)
    smoke = local_app[smoke_begin:smoke_end].rstrip() + "\n\n"
    app = _insert_before(app, smoke_next, smoke, "web/app.js browser smokes")

    parity_comment = _one_line(
        local_app,
        "    // Custom Shifter has focused local-DI Play/capture coverage, not CLI parity.",
        "web/app.js parity comment",
    )
    parity_disable = _one_line(
        local_app,
        "    parityEnabled[146] = false;",
        "web/app.js parity state",
    )
    if local_app.index(parity_comment) > local_app.index(parity_disable):
        raise CheckpointError("Custom Shifter parity comment must precede its parity exclusion")
    app = _insert_after(
        app,
        "    parityEnabled[108] = false;\n",
        parity_comment + parity_disable,
        "web/app.js parity exclusion",
    )

    base_matrix = base_texts["EFFECTS_MATRIX.md"]
    if "| `fractal-custom-shifter` |" in base_matrix:
        raise CheckpointError("Custom Shifter matrix row already exists in base")
    matrix_row = _one_line(
        local_texts["EFFECTS_MATRIX.md"],
        "| `fractal-custom-shifter` | Pitch |",
        "EFFECTS_MATRIX.md",
    )
    barber_row = _one_line(
        base_matrix,
        "| `barber-pole-phaser` | Modulation |",
        "base EFFECTS_MATRIX.md",
    )
    matrix = _insert_after(base_matrix, barber_row, matrix_row, "EFFECTS_MATRIX.md")

    base_wasm = base_texts["src/web/wasm_chain.cpp"]
    if "case 146U:" in base_wasm:
        raise CheckpointError("Custom Shifter WASM enabled-state case already exists in base")
    local_wasm = local_texts["src/web/wasm_chain.cpp"]
    wasm_case = (
        _one_line(
            local_wasm,
            "        case 146U: return fractal_custom_shifter_ != nullptr &&",
            "WASM case line 1",
        )
        + _one_line(
            local_wasm,
            "                          fractal_custom_shifter_enabled_;",
            "WASM case line 2",
        )
    )
    barber_case = _one_line(
        base_wasm,
        "        case 145U: return barber_pole_phaser_ != nullptr && barber_pole_phaser_enabled_;",
        "base WASM enabled-state switch",
    )
    wasm = _insert_after(base_wasm, barber_case, wasm_case, "WASM enabled-state switch")

    return {
        "EFFECTS_MATRIX.md": matrix,
        "src/web/wasm_chain.cpp": wasm,
        "web/app.js": app,
    }


def build_patch(base_texts: Mapping[str, str], local_texts: Mapping[str, str]) -> str:
    selected = build_selected_files(base_texts, local_texts)
    patch = "".join(_git_patch(path, base_texts[path], selected[path]) for path in PATHS)
    validate_patch_scope(patch)
    return patch


def changed_paths(patch: str) -> tuple[str, ...]:
    return tuple(
        line.split(" b/", 1)[1]
        for line in patch.splitlines()
        if line.startswith("diff --git a/") and " b/" in line
    )


def validate_patch_scope(patch: str, expected_paths: tuple[str, ...] = PATHS) -> None:
    paths = changed_paths(patch)
    if paths != expected_paths:
        raise CheckpointError(f"patch paths must be exactly {expected_paths}; got {paths}")
    additions = [
        line[1:] for line in patch.splitlines()
        if line.startswith("+") and not line.startswith("+++")
    ]
    for forbidden in FORBIDDEN_ADDITIONS:
        if any(forbidden in line for line in additions):
            raise CheckpointError(f"patch contains forbidden BBD/ID147 addition {forbidden!r}")
    if any(line.startswith("-") and not line.startswith("---") for line in patch.splitlines()):
        raise CheckpointError("feature patch must contain additions only")


def _run_git(
    root: Path, *args: str, env: dict[str, str] | None = None,
    input_text: str | None = None,
) -> str:
    result = subprocess.run(
        ["git", *args], cwd=root, check=True, text=True, capture_output=True,
        env=env, input=input_text,
    )
    return result.stdout


def repository_state(root: Path) -> dict[str, str]:
    branch = _run_git(root, "symbolic-ref", "--short", "HEAD").strip()
    return {
        "head": _run_git(root, "rev-parse", "HEAD").strip(),
        "branch": branch,
        "local_main": _run_git(root, "rev-parse", "refs/heads/main").strip(),
        "origin_main": _run_git(root, "rev-parse", "refs/remotes/origin/main").strip(),
        "origin_url": _run_git(root, "remote", "get-url", "origin").strip(),
    }


def verify_repository(root: Path, expected_base: str = EXPECTED_BASE) -> dict[str, str]:
    state = repository_state(root)
    verify_ref_values(**state, expected_base=expected_base)
    return state


def _index_path(root: Path) -> Path:
    raw = _run_git(root, "rev-parse", "--git-path", "index").strip()
    path = Path(raw)
    return path if path.is_absolute() else root / path


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def index_hash(root: Path) -> str:
    return _sha256(_index_path(root).read_bytes())


def worktree_hash(root: Path, base_commit: str = "HEAD") -> str:
    """Hash physical tracked and non-ignored untracked file content, independent of HEAD status."""
    base_paths = _run_git(root, "ls-tree", "-r", "--name-only", "-z", base_commit).split("\0")
    index_paths = _run_git(
        root, "ls-files", "--cached", "--others", "--exclude-standard", "-z"
    ).split("\0")
    paths = sorted({path for path in (*base_paths, *index_paths) if path})
    digest = hashlib.sha256()
    for relative in paths:
        path = root / relative
        digest.update(relative.encode())
        digest.update(b"\0")
        try:
            if path.is_symlink():
                digest.update(b"L")
                digest.update(os.readlink(path).encode())
            elif path.is_file():
                digest.update(b"F")
                digest.update(path.read_bytes())
            else:
                digest.update(b"MISSING")
        except OSError as error:
            raise CheckpointError(f"cannot hash worktree path {relative}: {error}") from error
        digest.update(b"\0")
    return digest.hexdigest()


def private_index_tree(root: Path, base_commit: str, patch: str) -> tuple[str, str, tuple[str, ...]]:
    """Apply the reviewed patch to a throwaway index initialized from base."""
    validate_patch_scope(patch)
    before_index = index_hash(root)
    before_worktree = worktree_hash(root, base_commit)
    with tempfile.TemporaryDirectory(prefix="multifx-custom-shifter-ui-index-") as temporary:
        private_index = str(Path(temporary) / "index")
        env = os.environ.copy()
        env["GIT_INDEX_FILE"] = private_index
        _run_git(root, "read-tree", base_commit, env=env)
        _run_git(
            root, "apply", "--cached", "--whitespace=nowarn", "--unidiff-zero",
            env=env, input_text=patch,
        )
        paths = tuple(_run_git(
            root, "diff", "--cached", "--name-only", "--no-renames", base_commit,
            env=env,
        ).splitlines())
        if paths != PATHS:
            raise CheckpointError(f"private index path set differs from allowlist: {paths}")
        statuses = _run_git(
            root, "diff", "--cached", "--name-status", "--no-renames", base_commit,
            env=env,
        ).splitlines()
        if any(not row.startswith("M\t") for row in statuses):
            raise CheckpointError(f"private index contains non-modification entries: {statuses}")
        final_patch = _run_git(
            root, "diff", "--cached", "--binary", "--no-renames", base_commit,
            env=env,
        )
        validate_patch_scope(final_patch)
        tree = _run_git(root, "write-tree", env=env).strip()
    if before_index != index_hash(root):
        raise CheckpointError("real Git index changed during private-index preparation")
    if before_worktree != worktree_hash(root, base_commit):
        raise CheckpointError("worktree bytes changed during private-index preparation")
    return tree, final_patch, paths


def create_commit_on_main(
    root: Path, patch: str, *, expected_base: str = EXPECTED_BASE,
    message: str = MESSAGE,
) -> tuple[str, str, str]:
    """Create a commit and advance existing main using a compare-and-swap ref update."""
    state = verify_repository(root, expected_base)
    base = state["head"]
    before_index = index_hash(root)
    before_worktree = worktree_hash(root, base)
    tree, final_patch, paths = private_index_tree(root, base, patch)
    if paths != PATHS:
        raise CheckpointError(f"unexpected selected file paths {paths}")
    commit = _run_git(root, "commit-tree", tree, "-p", base, "-m", message).strip()
    if _run_git(root, "rev-parse", f"{commit}^").strip() != base:
        raise CheckpointError("generated commit does not have the verified main base as parent")
    if _run_git(root, "rev-parse", f"{commit}^{{tree}}").strip() != tree:
        raise CheckpointError("generated commit tree differs from private-index tree")
    if _run_git(root, "show", "-s", "--format=%s", commit).rstrip("\n") != message:
        raise CheckpointError("generated commit subject differs from the requested message")
    _run_git(root, "update-ref", "refs/heads/main", commit, base)
    if _run_git(root, "rev-parse", "HEAD").strip() != commit:
        raise CheckpointError("existing main did not advance to the generated commit")
    if _run_git(root, "rev-parse", "refs/remotes/origin/main").strip() != expected_base:
        raise CheckpointError("origin/main changed during local commit creation")
    if before_index != index_hash(root):
        raise CheckpointError("real Git index changed during local commit creation")
    if before_worktree != worktree_hash(root, base):
        raise CheckpointError("worktree bytes changed during local commit creation")
    return commit, final_patch, "\n".join(paths)


def push_main(root: Path, commit: str, *, expected_base: str = EXPECTED_BASE) -> str:
    """Push the prepared local main commit with ordinary non-force git push."""
    state = repository_state(root)
    if state["branch"] != "main" or state["head"] != commit or state["local_main"] != commit:
        raise CheckpointError("push requires the requested commit on the existing local main branch")
    normalized_origin = state["origin_url"].lower().removesuffix(".git").rstrip("/")
    if normalized_origin.startswith("git@github.com:"):
        normalized_origin = "ssh://git@github.com/" + normalized_origin.split(":", 1)[1]
    expected_origin = EXPECTED_ORIGIN.lower().removesuffix(".git").rstrip("/")
    if normalized_origin != expected_origin:
        raise CheckpointError(f"unexpected origin identity {state['origin_url']!r}")
    if state["origin_main"] != expected_base:
        raise CheckpointError("origin/main moved; refusing to push until safely reconciled")
    if _run_git(root, "rev-parse", f"{commit}^").strip() != expected_base:
        raise CheckpointError("local main commit is not based directly on the expected origin/main")
    committed_patch = _run_git(
        root, "diff", "--binary", "--no-renames", expected_base, commit,
    )
    validate_patch_scope(committed_patch)
    if _run_git(root, "show", "-s", "--format=%s", commit).rstrip("\n") != MESSAGE:
        raise CheckpointError("local main commit has an unexpected subject")
    return _run_git(root, "push", "origin", "main")
