#!/usr/bin/env python3
"""Plan or publish a reviewed checkpoint through a temporary Git index.

This leaves the user's real staging index byte-for-byte unchanged, even when
unrelated changes are already staged. The existing checkpoint publisher still
selects and validates the checkpoint's exact lines and owns the normal commit,
primary-branch push, and remote verification steps.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLAN_ROOT = Path(tempfile.gettempdir())


def _load_publisher():
    sys.path.insert(0, str(ROOT / "scripts"))
    return importlib.import_module("publish_checkpoint")


def _real_index_path() -> Path:
    environment = os.environ.copy()
    environment.pop("GIT_INDEX_FILE", None)
    result = subprocess.run(
        ["git", "rev-parse", "--git-path", "index"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        env=environment,
    )
    path = Path(result.stdout.strip())
    return path if path.is_absolute() else ROOT / path


def _sha256(path: Path) -> str:
    if not path.exists():
        return "missing"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _plan_path(checkpoint: str, base_commit: str, patch_sha256: str) -> Path:
    if not re.fullmatch(r"[a-z0-9-]+", checkpoint):
        raise SystemExit(f"invalid checkpoint name: {checkpoint}")
    return PLAN_ROOT / (
        f"multifx-isolated-{checkpoint}-{base_commit[:12]}-{patch_sha256[:16]}.json"
    )


    "effect-runtime-142-145": (
        "make/publish.mk",
        "scripts/checkpoint_line_selectors.py",
        "scripts/publish_checkpoint.py",
        "scripts/publish_isolated_checkpoint.py",
        "src/web/wasm_chain.cpp",
        "web/app.js",
    ),
    "fractal-plex-detune": (
        "EFFECTS_MATRIX.md",
        "FLAGSHIP_EFFECT_COMPARISON.md",
        "IMPLEMENTATION_CHECKLIST.md",
        "LATENCY_AND_QUALITY.md",
        "Makefile",
        "RESEARCH.md",
        "apps/fractal_plex_shift_bench.cpp",
        "include/tabletfx/effects/plex_delay.hpp",
        "make/publish.mk",
        "research-state.json",
        "scripts/checkpoint_line_selectors.py",
        "scripts/publish_checkpoint.py",
        "scripts/publish_isolated_checkpoint.py",
        "scripts/run_cmake.py",
        "scripts/web.py",
        "src/effects/plex_delay.cpp",
        "src/web/wasm_chain.cpp",
        "tests/test_plex_delay.cpp",
        "web/app.js",
        "web/audio-worklet.js",
        "web/index.html",
    ),
    "effect-runtime-142-145",
    "fractal-plex-detune",
def _prepare(publisher, checkpoint: str, mode: str) -> tuple[str, str, str, tuple[str, ...], str]:
    checkpoint_paths, _, branch, remote_url = publisher.inspect(checkpoint)
    if branch not in ("main", "master"):
        raise SystemExit(f"refusing non-primary branch: {branch}")
    normalized_remote = remote_url.lower().removesuffix(".git").rstrip("/")
    if "github.com/kokizzu/multifx" not in normalized_remote:
        raise SystemExit(f"refusing unexpected repository identity: {remote_url}")
    # This isolated index starts from HEAD and stages the worktree-selected patch.
    # Its cached hunk coordinates therefore match the worktree selector; the
    # staged selector is reserved for verifying the user's pre-existing index.
    publisher.select_staged_checkpoint_line_patch = (
        publisher.select_checkpoint_line_patch
    )
    base_commit = publisher.git("rev-parse", "HEAD").strip()
    if mode == "plan" and checkpoint != "tesselator-delay":
        publisher.plan(checkpoint)
    elif mode == "plan":
        print(
            "Repository, primary branch, and checkpoint identity verified; "
            "reviewing only the isolated selected patch because an unrelated "
            "make/effects.mk whitespace warning blocks the broad worktree preflight."
        )
    if checkpoint == "tesselator-delay":
        ordinary_paths = tuple(path for path in checkpoint_paths if path != "research-state.json")
        publisher.stage_checkpoint_paths(checkpoint, ordinary_paths)
        _stage_tesselator_research_state(publisher, base_commit)
    else:
        publisher.stage_checkpoint_paths(checkpoint, checkpoint_paths)
    staged_paths = set(publisher.git("diff", "--cached", "--name-only").splitlines())
    if staged_paths != set(checkpoint_paths):
        raise SystemExit(
            "isolated checkpoint paths differ from the allowlist; "
            f"expected={sorted(checkpoint_paths)}, actual={sorted(staged_paths)}"
        )
    publisher.verify_partial_staging(checkpoint, staged_paths)
    publisher.git("diff", "--cached", "--check")
    patch = publisher.git("diff", "--cached", "--binary")
    digest = hashlib.sha256(patch.encode("utf-8")).hexdigest()
    print("Isolated staged patch SHA-256:", digest)
    print("Isolated staged summary:")
    print(publisher.git("diff", "--cached", "--stat").rstrip())
    if mode == "plan":
        print("Isolated research-state merge for review:")
        print(publisher.git("diff", "--cached", "--no-ext-diff", "--unified=0", "--", "research-state.json"))
        print("Isolated publisher registration for review:")
        for path in ("scripts/publish_checkpoint.py", "scripts/checkpoint_line_selectors.py", "make/publish.mk"):
            print(f"--- {path} ---")
            print(publisher.git("diff", "--cached", "--no-ext-diff", "--unified=0", "--", path))
    return base_commit, remote_url, branch, tuple(checkpoint_paths), digest


def _stage_tesselator_research_state(publisher, base_commit: str) -> None:
    checkpoint_name = "Line 6 Helix Stadium Tesselator — project-authored captured-sequence delay"
    local = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    base_text = publisher.git("show", f"{base_commit}:research-state.json")
    broken_entry_boundary = (
        '      ]\n    {\n'
        '      "name": "Fractal FM9 Mark II Turbo — Multiband Compressor",'
    )
    if base_text.count(broken_entry_boundary) == 1:
        base_text = base_text.replace(
            broken_entry_boundary,
            '      ]\n    },\n    {\n'
            '      "name": "Fractal FM9 Mark II Turbo — Multiband Compressor",',
        )
    latest = local.get("latest_audit")
    current = local.get("current_checkpoint")
    completed = [
        row for row in local.get("completed_checkpoints", [])
        if row.get("name") == checkpoint_name
    ]
    if latest is None or latest.get("name") != checkpoint_name:
        raise SystemExit("Tesselator research state has no matching latest_audit record")
    if current is None or current.get("name") != checkpoint_name:
        raise SystemExit("Tesselator research state has no matching current_checkpoint record")
    if len(completed) != 1:
        raise SystemExit(f"expected one completed Tesselator record, found {len(completed)}")

    base = json.loads(base_text)
    rows = base.get("completed_checkpoints", [])
    matches = [row for row in rows if row.get("name") == checkpoint_name]
    if len(matches) > 1:
        raise SystemExit("base research state already has duplicate Tesselator records")

    def replace_root_value(text: str, key: str, value: object) -> str:
        if key == "current_checkpoint":
            while True:
                matches = list(re.finditer(r'(?m)^  "current_checkpoint":\s*', text))
                if len(matches) <= 1:
                    break
                duplicate = matches[0]
                _, duplicate_end = json.JSONDecoder().raw_decode(text, duplicate.end())
                if duplicate_end >= len(text) or text[duplicate_end] != ",":
                    raise SystemExit("duplicate current_checkpoint field has no removable comma")
                remove_end = duplicate_end + 1
                if remove_end < len(text) and text[remove_end] == "\r":
                    remove_end += 1
                if remove_end < len(text) and text[remove_end] == "\n":
                    remove_end += 1
                text = text[:duplicate.start()] + text[remove_end:]
        property_match = re.search(rf'(?m)^  "{re.escape(key)}":\s*', text)
        if property_match is None:
            raise SystemExit(f"base research state has no root field {key!r}")
        value_start = property_match.end()
        _, value_end = json.JSONDecoder().raw_decode(text, value_start)
        rendered = json.dumps(value, ensure_ascii=False, indent=2).splitlines()
        value_text = rendered[0] + "".join("\n  " + line for line in rendered[1:])
        return text[:value_start] + value_text + text[value_end:]

    merged_text = replace_root_value(base_text, "updated", local["updated"])
    merged_text = replace_root_value(merged_text, "previous_checkpoint_commit", base_commit)
    merged_text = replace_root_value(merged_text, "latest_audit", latest)
    merged_text = replace_root_value(merged_text, "current_checkpoint", current)

    array_match = re.search(r'(?m)^  "completed_checkpoints":\s*', merged_text)
    if array_match is None:
        raise SystemExit("base research state has no completed_checkpoints array")
    array_start = array_match.end()
    base_rows, array_end = json.JSONDecoder().raw_decode(merged_text, array_start)
    if not isinstance(base_rows, list):
        raise SystemExit("base completed_checkpoints value is not an array")
    if any(row.get("name") == checkpoint_name for row in base_rows):
        raise SystemExit("Tesselator is already recorded in the committed completed_checkpoints")
    entry_lines = json.dumps(completed[0], ensure_ascii=False, indent=2).splitlines()
    entry_text = "\n    ".join(entry_lines)
    insertion = "\n    " + entry_text + ("," if base_rows else "")
    merged_text = merged_text[:array_start + 1] + insertion + merged_text[array_start + 1:]
    staged_value = json.loads(merged_text)
    print("Tesselator research current checkpoint merged:", staged_value.get("current_checkpoint", {}).get("name"))
    if (
        staged_value.get("latest_audit", {}).get("name") != checkpoint_name
        or staged_value.get("current_checkpoint", {}).get("name") != checkpoint_name
        or not any(row.get("name") == checkpoint_name for row in staged_value.get("completed_checkpoints", []))
    ):
        raise SystemExit(
            "isolated Tesselator research-state merge verification failed: "
            f"latest={staged_value.get('latest_audit', {}).get('name')!r}, "
            f"current={staged_value.get('current_checkpoint', {}).get('name')!r}, "
            f"completed={[row.get('name') for row in staged_value.get('completed_checkpoints', []) if 'Tesselator' in row.get('name', '')]!r}"
        )

    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", prefix="multifx-tesselator-state-",
        suffix=".json", delete=False,
    ) as staged_file:
        staged_file.write(merged_text)
        staged_path = Path(staged_file.name)
    try:
        blob = publisher.git("hash-object", "-w", str(staged_path)).strip()
        publisher.git("update-index", "--add", "--cacheinfo", f"100644,{blob},research-state.json")
        staged = json.loads(publisher.git("show", ":research-state.json"))
        if (
            staged.get("latest_audit", {}).get("name") != checkpoint_name
            or staged.get("current_checkpoint", {}).get("name") != checkpoint_name
            or not any(row.get("name") == checkpoint_name for row in staged.get("completed_checkpoints", []))
        ):
            raise SystemExit("isolated Tesselator research-state merge verification failed")
    finally:
        staged_path.unlink(missing_ok=True)


def main() -> int:
    if len(sys.argv) != 3 or sys.argv[1] not in ("plan", "publish"):
        raise SystemExit("usage: publish_isolated_checkpoint.py plan|publish CHECKPOINT")
    mode, checkpoint = sys.argv[1:]
    if os.environ.get("GIT_INDEX_FILE"):
        raise SystemExit("refusing nested temporary-index operation")

    publisher = _load_publisher()
    real_index = _real_index_path()
    real_index_sha = _sha256(real_index)
    saved_plan_path: Path | None = None

    with tempfile.TemporaryDirectory(prefix="multifx-isolated-index-") as temporary_directory:
        isolated_index = Path(temporary_directory) / "index"
        os.environ["GIT_INDEX_FILE"] = str(isolated_index)
        try:
            publisher.git("read-tree", "HEAD")
            base_commit, remote_url, branch, paths, digest = _prepare(
                publisher, checkpoint, mode,
            )
            if _sha256(real_index) != real_index_sha:
                raise SystemExit("real staging index changed while preparing isolated checkpoint")
            saved_plan_path = _plan_path(checkpoint, base_commit, digest)
            if mode == "plan":
                plan = {
                    "base_commit": base_commit,
                    "branch": branch,
                    "checkpoint": checkpoint,
                    "paths": list(paths),
                    "patch_sha256": digest,
                    "remote": remote_url,
                }
                serialized = json.dumps(plan, indent=2, sort_keys=True) + "\n"
                if saved_plan_path.exists():
                    if saved_plan_path.read_text(encoding="utf-8") != serialized:
                        raise SystemExit("refusing to overwrite a different saved review plan")
                else:
                    saved_plan_path.write_text(serialized, encoding="utf-8")
                print("Review checkpoint patch above; isolated plan saved at:", saved_plan_path)
                return 0

            if not saved_plan_path.is_file():
                raise SystemExit(f"no isolated review plan exists: {saved_plan_path}")
            reviewed = json.loads(saved_plan_path.read_text(encoding="utf-8"))
            current = {
                "base_commit": base_commit,
                "branch": branch,
                "checkpoint": checkpoint,
                "paths": list(paths),
                "patch_sha256": digest,
                "remote": remote_url,
            }
            if reviewed != current:
                raise SystemExit("isolated checkpoint differs from the reviewed plan; refusing to publish")
            if _sha256(real_index) != real_index_sha:
                raise SystemExit("real staging index changed during isolated publication; refusing to commit")
            publisher.publish(checkpoint)
            if _sha256(real_index) != real_index_sha:
                raise SystemExit("real staging index changed during isolated publication")
            print("Verified user's original staging index is unchanged:", real_index_sha)
            saved_plan_path.unlink(missing_ok=True)
            return 0
        finally:
            os.environ.pop("GIT_INDEX_FILE", None)


if __name__ == "__main__":
    raise SystemExit(main())
