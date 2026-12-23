#!/usr/bin/env python3
"""Inspect Acoustic index selectors, relevant hunks, and the real index hash."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, text=True, capture_output=True
    ).stdout


def main() -> None:
    index_path = Path(git("rev-parse", "--git-path", "index").strip())
    if not index_path.is_absolute():
        index_path = ROOT / index_path
    print("=== Real index ===")
    print(f"sha256: {hashlib.sha256(index_path.read_bytes()).hexdigest()}")
    print("staged paths:")
    for row in git("diff", "--cached", "--name-status").splitlines():
        print(f"  {row}")

    plan_candidates = sorted(Path("/tmp").glob("multifx-isolated-acoustic-simulator-*.json"),
                             key=lambda path: path.stat().st_mtime)
    plan_path = plan_candidates[-1] if plan_candidates else None
    if plan_path is not None and plan_path.is_file():
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        print("=== Saved isolated plan structure ===")
        print(f"path: {plan_path}")

        def describe(value: object, prefix: str = "plan") -> None:
            if isinstance(value, dict):
                for key, child in value.items():
                    child_path = f"{prefix}.{key}"
                    if isinstance(child, (dict, list)):
                        print(f"{child_path}: {type(child).__name__} ({len(child)})")
                        describe(child, child_path)
                    else:
                        rendered = str(child).replace("\n", "\\n")
                        print(f"{child_path}: {type(child).__name__} {rendered[:180]}")
            elif isinstance(value, list):
                for index, child in enumerate(value):
                    describe(child, f"{prefix}[{index}]")

        describe(plan)

        strings: list[str] = []

        def collect_strings(value: object) -> None:
            if isinstance(value, str):
                strings.append(value)
            elif isinstance(value, dict):
                for child in value.values():
                    collect_strings(child)
            elif isinstance(value, list):
                for child in value:
                    collect_strings(child)

        collect_strings(plan)
        print("=== Selected research-state Acoustic lines ===")
        for patch in strings:
            if "diff --git a/research-state.json" in patch:
                for line in patch.splitlines():
                    if line.startswith(("@@", "+", "-")) and (
                        "acoustic" in line.lower() or "HeadRush Prime Acoustic Sim" in line
                    ):
                        print(line)

    print("=== Acoustic checkpoint allowlist ===")
    publish_lines = (ROOT / "scripts/publish_checkpoint.py").read_text(encoding="utf-8").splitlines()
    path_start = next(i for i, line in enumerate(publish_lines)
                      if line == "ACOUSTIC_SIMULATOR_CHECKPOINT_PATHS = (")
    path_end = next(i for i in range(path_start + 1, len(publish_lines))
                    if publish_lines[i] == ")")
    for number in range(path_start, path_end + 1):
        print(f"{number + 1}: {publish_lines[number]}")
    print("=== Acoustic research-state selector ===")
    state_start = next(i for i, line in enumerate(publish_lines)
                       if '    "research-state.json": (' in line and i > path_end)
    for number in range(state_start, min(len(publish_lines), state_start + 8)):
        print(f"{number + 1}: {publish_lines[number]}")

        print("=== Legacy broad state diagnostic skipped ===")
        return
    state_diff = git("diff", "HEAD", "--unified=1", "--", "research-state.json").splitlines()
    header = ""
    changed: list[str] = []

    def emit_state_hunk() -> None:
        if any("HeadRush Prime Acoustic Sim" in line for line in changed):
            print(header)
            additions = [line for line in changed if line.startswith("+")]
            print(f"added lines in hunk: {len(additions)}")
            for line in additions[:3]:
                print(line)
            print("...")
            for line in additions[-15:]:
                print(line)
            marker = '+      "name": "HeadRush Prime Acoustic Sim — project-authored Acoustic Simulator",'
            marker_index = additions.index(marker)
            acoustic_additions = additions[marker_index:]
            print(f"Acoustic added lines from marker to hunk end: {len(acoustic_additions)}")
            for line in acoustic_additions:
                print(line)

    for line in state_diff:
        if line.startswith("@@"):
            emit_exact_state_hunk()
            header, changed = line, []
        elif line.startswith(("+", "-")):
            changed.append(line)
    emit_exact_state_hunk()
    return

    config = (ROOT / "scripts/publish_checkpoint.py").read_text(encoding="utf-8").splitlines()
    partial_start = next(i for i, line in enumerate(config)
                         if 'PARTIAL_CHECKPOINT_LINE_SELECTORS["acoustic-simulator"]' in line)
    index_start = next(i for i in range(partial_start, len(config))
                       if config[i] == '    "web/index.html": (')
    index_end = next(i for i in range(index_start + 1, len(config))
               if config[i] == '    "make/effects.mk": (')
    print("=== Acoustic web/index.html selectors ===")
    for number in range(index_start, index_end):
        print(f"{number + 1}: {config[number]}")

    wasm_start = next(i for i in range(partial_start, len(config))
                      if config[i] == '    "src/web/wasm_chain.cpp": (')
    wasm_end = next(i for i in range(wasm_start + 1, len(config))
                    if config[i] == '    "web/app.js": (')
    print("=== Acoustic src/web/wasm_chain.cpp selectors ===")
    for number in range(wasm_start, wasm_end):
        print(f"{number + 1}: {config[number]}")

    publisher = ROOT / "scripts/publish_isolated_checkpoint.py"
    publisher_lines = publisher.read_text(encoding="utf-8").splitlines()
    print("=== Isolated publisher staged/worktree selector flow ===")
    for i, line in enumerate(publisher_lines):
        if "select_staged_checkpoint_line_patch" in line or "diff --cached" in line or "staged_patch" in line:
            left, right = max(0, i - 5), min(len(publisher_lines), i + 9)
            print(f"--- {publisher.relative_to(ROOT)}:{left + 1}-{right} ---")
            for number in range(left, right):
                print(f"{number + 1}: {publisher_lines[number]}")

    for args in (("diff", "--cached", "--unified=0", "--", "web/index.html"),
                 ("diff", "--unified=0", "--", "web/index.html")):
        lines = git(*args).splitlines()
        print(f"=== {' '.join(args[:2])} Acoustic hunks ===")
        header = ""
        changed: list[str] = []

        def emit() -> None:
            if any(line.startswith("+") and "Acoustic Simulator" in line for line in changed):
                print(header)
                for line in changed:
                    if line.startswith(("+", "-")):
                        print(line)

        for line in lines:
            if line.startswith("@@"):
                emit()
                header, changed = line, []
            elif line.startswith(("+", "-")):
                changed.append(line)
        emit()

    sys.path.insert(0, str(ROOT / "scripts"))
    from checkpoint_line_selectors import select_exact_line_operations

    spec = importlib.util.spec_from_file_location(
        "acoustic_publish_checkpoint", ROOT / "scripts/publish_checkpoint.py"
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    operations = module.PARTIAL_CHECKPOINT_LINE_SELECTORS["acoustic-simulator"]["web/index.html"]
    print("=== Direct selector outcomes for index diff variants ===")
    for args in (("diff", "HEAD", "--unified=0", "--", "web/index.html"),
                 ("diff", "--unified=0", "--", "web/index.html"),
                 ("diff", "--cached", "--unified=0", "--", "web/index.html")):
        patch = git(*args)
        print(f"--- {' '.join(args[:2])} marker counts ---")
        for operation in operations:
            span = operation.get("span", {})
            marker = span.get("start")
            if marker:
                print(f"{patch.splitlines().count(marker)} {marker}")
        for operation in operations:
            try:
                select_exact_line_operations(patch, (operation,))
                print("  individual selector: ok")
            except Exception as exc:
                print(f"  individual selector: {type(exc).__name__}: {exc}")
        try:
            selected = select_exact_line_operations(patch, operations)
            print(f"{' '.join(args[:2])}: selected {len(selected.splitlines())} lines")
        except Exception as exc:  # diagnostic only; keep raw selector error visible
            print(f"{' '.join(args[:2])}: {type(exc).__name__}: {exc}")


def emit_exact_state_hunk() -> None:
    marker = '+      "name": "HeadRush Prime Acoustic Sim — project-authored Acoustic Simulator",'
    state_diff = subprocess.run(
        ["git", "diff", "--unified=0", "HEAD", "--", "research-state.json"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.splitlines()
    marker_positions = [index for index, line in enumerate(state_diff) if line == marker]
    print("=== Exact Acoustic research-state hunk ===")
    if len(marker_positions) != 1:
        print(f"unique marker count: {len(marker_positions)}")
        return
    marker_index = marker_positions[0]
    hunk_start = max(index for index in range(marker_index + 1) if state_diff[index].startswith("@@ "))
    hunk_end = next(
        (index for index in range(marker_index + 1, len(state_diff)) if state_diff[index].startswith("@@ ")),
        len(state_diff),
    )
    hunk = state_diff[hunk_start:hunk_end]
    additions = [line for line in hunk if line.startswith("+") and not line.startswith("+++")]
    added_index = additions.index(marker)
    print(hunk[0])
    print(f"added lines in hunk: {len(additions)}")
    print(f"added lines from unique Acoustic name through hunk end: {len(additions) - added_index}")
    if added_index > 0:
        print(f"preceding added line: {additions[added_index - 1]}")
    for line in additions[added_index:]:
        print(line[:180])
    current_lines = open("research-state.json", encoding="utf-8").read().splitlines()
    current_name_index = current_lines.index(marker[1:])
    print("=== Current Acoustic state boundaries ===")
    for index in range(current_name_index - 2, min(current_name_index + 36, len(current_lines))):
        print(f"{index + 1}: {current_lines[index][:180]}")


def porta_selector_diagnostic() -> None:
    import importlib
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / "scripts"))
    publisher = importlib.import_module("publish_checkpoint")
    checkpoint = "porta-box424-effect"
    print("=== PortaBox isolated selector ===")
    print("checkpoint paths:", publisher.CHECKPOINTS[checkpoint][0])
    acoustic_line_selectors = publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS.get("acoustic-simulator", {})
    print("Acoustic make/effects selector:", acoustic_line_selectors.get("make/effects.mk"))
    print("Acoustic web/app selector:", acoustic_line_selectors.get("web/app.js"))
    print("Acoustic scripts/web selector:", acoustic_line_selectors.get("scripts/web.py"))
    print("Prior Porta classification selectors:", publisher.PARTIAL_CHECKPOINT_LINE_SELECTORS.get("porta-box424-classification"))
    for name in dir(publisher):
        if "SELECTOR" in name or name in ("PARTIAL_CHECKPOINT_CONTEXT", "PARTIAL_CHECKPOINT_HUNKS"):
            value = getattr(publisher, name)
            if isinstance(value, dict) and checkpoint in value:
                print(f"{name}:", value[checkpoint])
    source_lines = open("scripts/publish_checkpoint.py", encoding="utf-8").read().splitlines()
    staging_index = next(index for index, line in enumerate(source_lines) if line.startswith("def stage_checkpoint_paths("))
    print("=== stage_checkpoint_paths ===")
    for index in range(staging_index, min(staging_index + 60, len(source_lines))):
        print(f"{index + 1}: {source_lines[index]}")
    diff = subprocess.run(
        ["git", "diff", "--no-ext-diff", "--unified=0", "HEAD", "--", "make/effects.mk"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    print("=== make/effects.mk worktree diff ===")
    print(diff)
    print("=== PortaBox-related diff hunks by checkpoint path ===")
    for path in publisher.CHECKPOINTS[checkpoint][0]:
        path_diff = subprocess.run(
            ["git", "diff", "--no-ext-diff", "--unified=0", "HEAD", "--", path],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.splitlines()
        hunk_header = ""
        changed = []

        def emit_hunk() -> None:
            if not any("porta" in line.lower() or "portabox" in line.lower() for line in changed):
                return
            print(f"{path} {hunk_header}")
            if len(changed) <= 30:
                for changed_line in changed:
                    print(" ", changed_line[:220])
                return
            matching = [i for i, line in enumerate(changed) if "porta" in line.lower() or "portabox" in line.lower()]
            shown = set()
            for match in matching:
                shown.update(range(max(0, match - 2), min(len(changed), match + 3)))
            for index in sorted(shown):
                print(" ", changed[index][:220])

        for line in path_diff:
            if line.startswith("@@"):
                if changed:
                    emit_hunk()
                hunk_header = line
                changed = []
            elif (line.startswith("+") and not line.startswith("+++")) or (
                line.startswith("-") and not line.startswith("---")
            ):
                changed.append(line)
        if changed:
            emit_hunk()


if __name__ == "__main__":
    porta_selector_diagnostic()
    raise SystemExit(0)
    main()
    emit_exact_state_hunk()
    state_tree = __import__("json").loads(open("research-state.json", encoding="utf-8").read())
    print("=== Current Acoustic JSON record location ===")

    def find_acoustic(node, path=()):
        if isinstance(node, dict):
            if node.get("name") == "HeadRush Prime Acoustic Sim — project-authored Acoustic Simulator":
                print(f"record_path={path}")
            for key, value in node.items():
                find_acoustic(value, path + (key,))
        elif isinstance(node, list):
            for index, value in enumerate(node):
                find_acoustic(value, path + (index,))

    find_acoustic(state_tree)
    latency_lines = open("LATENCY_AND_QUALITY.md", encoding="utf-8").read().splitlines()
    latency_matches = [index for index, line in enumerate(latency_lines) if "Acoustic Simulator" in line or "Acoustic Sim" in line]
    print("=== Acoustic Simulator latency section ===")
    for match in latency_matches:
        for index in range(max(0, match - 2), min(len(latency_lines), match + 28)):
            print(f"{index + 1}: {latency_lines[index]}")
        print("...")
    publisher_lines = open("scripts/publish_isolated_checkpoint.py", encoding="utf-8").read().splitlines()
    anchors = [
        index
        for index, line in enumerate(publisher_lines)
        if any(token in line for token in ("GIT_INDEX_FILE", "temporary_index", "plan_checkpoint", "def plan", "git show"))
    ]
    print("=== Isolated publisher temporary-index flow ===")
    for anchor in anchors:
        start = max(0, anchor - 4)
        end = min(len(publisher_lines), anchor + 7)
        for index in range(start, end):
            print(f"{index + 1}: {publisher_lines[index]}")
        print("...")
    print("=== Isolated publisher imports and plan scope ===")
    for start, end in ((0, 55), (235, 300)):
        for index in range(start, min(end, len(publisher_lines))):
            print(f"{index + 1}: {publisher_lines[index]}")
        print("...")
    print("=== Existing isolated research-state merge ===")
    for index in range(75, min(255, len(publisher_lines))):
        print(f"{index + 1}: {publisher_lines[index]}")
    checkpoint_lines = open("scripts/publish_checkpoint.py", encoding="utf-8").read().splitlines()
    verifier_index = next(
        index for index, line in enumerate(checkpoint_lines) if line.startswith("def verify_partial_staging(")
    )
    print("=== Exact partial-staging verifier ===")
    for index in range(verifier_index, min(verifier_index + 90, len(checkpoint_lines))):
        print(f"{index + 1}: {checkpoint_lines[index]}")
    effects_diff = subprocess.run(
        ["git", "diff", "--no-ext-diff", "--unified=0", "HEAD", "--", "make/effects.mk"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    print("=== Current make/effects.mk diff ===")
    print(effects_diff)
    selector_lines = checkpoint_lines
    selector_matches = [
        index for index, line in enumerate(selector_lines)
        if "porta-box424-effect" in line or "make/effects.mk" in line
    ]
    print("=== PortaBox selector references ===")
    for index in selector_matches:
        for row in range(max(0, index - 2), min(len(selector_lines), index + 4)):
            print(f"{row + 1}: {selector_lines[row]}")
        print("...")
