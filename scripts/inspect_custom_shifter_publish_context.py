#!/usr/bin/env python3
"""Show only Custom Shifter publication text and selector context."""

from __future__ import annotations

import subprocess
import sys
import os
import tempfile
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def print_context(path: str, terms: tuple[str, ...], radius: int = 4) -> None:
    lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
    matches = [i for i, line in enumerate(lines) if any(t in line for t in terms)]
    print(f"===== {path}: {len(matches)} matches =====")
    shown: set[int] = set()
    for index in matches:
        lo, hi = max(0, index - radius), min(len(lines), index + radius + 1)
        if shown and lo <= max(shown):
            lo = max(shown) + 1
        for line_no in range(lo, hi):
            line = lines[line_no]
            if path == "FLAGSHIP_EFFECT_COMPARISON.md" and len(line) > 500:
                line = line[:500] + " …"
            print(f"{line_no + 1:5}: {line}")
            shown.add(line_no)


def print_relevant_diff(path: str, terms: tuple[str, ...] = ("fractal fm9 mark ii turbo — custom shifter",)) -> None:
    environment = os.environ.copy()
    with tempfile.TemporaryDirectory(prefix="multifx-inspect-index-") as temporary_directory:
        environment["GIT_INDEX_FILE"] = str(Path(temporary_directory) / "index")
        subprocess.run(
            ["git", "read-tree", "HEAD"], cwd=ROOT, env=environment, check=True,
            capture_output=True, text=True,
        )
        result = subprocess.run(
            ["git", "diff", "--no-ext-diff", "--unified=0", "--", path],
            cwd=ROOT, env=environment, check=True, capture_output=True, text=True,
        )
    lines = result.stdout.splitlines()
    hunks: list[list[str]] = []
    current: list[str] = []
    for line in lines:
        if line.startswith("@@ "):
            if current:
                hunks.append(current)
            current = [line]
        elif current:
            current.append(line)
    if current:
        hunks.append(current)
    relevant = [h for h in hunks if not terms or any(any(t in line.lower() for t in terms) for line in h)]
    print(f"===== git diff HEAD -- {path}: {len(relevant)} matching hunks =====")
    for hunk in relevant:
        print("\n".join(hunk))
        body = [line for line in hunk[1:] if line.startswith(("+", "-")) and not line.startswith(("+++", "---"))]
        print("change lines:", len(body))
        print("range digest:", hashlib.sha256("".join(line + "\n" for line in body).encode("utf-8")).hexdigest())
        if path == "make/effects.mk":
            for index, line in enumerate(body):
                digest = hashlib.sha256((line + "\n").encode("utf-8")).hexdigest()
                print(f"line {index}: {line!r} sha256={digest}")


def inspect_intent_to_add_file(path: str) -> None:
    environment = os.environ.copy()
    with tempfile.TemporaryDirectory(prefix="multifx-inspect-new-file-") as temporary_directory:
        environment["GIT_INDEX_FILE"] = str(Path(temporary_directory) / "index")
        subprocess.run(
            ["git", "read-tree", "HEAD"], cwd=ROOT, env=environment, check=True,
            capture_output=True, text=True,
        )
        subprocess.run(
            ["git", "add", "--intent-to-add", "--", path], cwd=ROOT,
            env=environment, check=True, capture_output=True, text=True,
        )
        result = subprocess.run(
            ["git", "diff", "--no-ext-diff", "--unified=0", "--", path],
            cwd=ROOT, env=environment, check=True, capture_output=True, text=True,
        )
    print(f"===== intent-to-add diff for {path} =====")
    for index, line in enumerate(result.stdout.splitlines()):
        if line.startswith("@@ ") or line.startswith("\\") or line.startswith("diff --git"):
            print(f"meta: {line}")
        elif line.startswith("+") and not line.startswith("+++"):
            print(f"add[{index}]: {line}")
        else:
            print(f"other[{index}]: {line}")
    print(f"intent-to-add diff line count: {len(result.stdout.splitlines())}")


def summarize_diff(path: str) -> None:
    environment = os.environ.copy()
    with tempfile.TemporaryDirectory(prefix="multifx-summarize-diff-") as temporary_directory:
        environment["GIT_INDEX_FILE"] = str(Path(temporary_directory) / "index")
        subprocess.run(
            ["git", "read-tree", "HEAD"], cwd=ROOT, env=environment, check=True,
            capture_output=True, text=True,
        )
        lines = subprocess.run(
            ["git", "diff", "--no-ext-diff", "--unified=0", "--", path],
            cwd=ROOT, env=environment, check=True, capture_output=True, text=True,
        ).stdout.splitlines()
    header = None
    changes = []
    for line in lines:
        if line.startswith("@@ "):
            if header is not None:
                changed = [item for item in changes if (item.startswith("+") and not item.startswith("+++")) or (item.startswith("-") and not item.startswith("---"))]
                if changed:
                    print(f"{path} {header} changed={len(changed)} first={changed[0][:180]!r} last={changed[-1][:180]!r}")
            header, changes = line, []
        elif header is not None:
            changes.append(line)
    if header is not None:
        changed = [item for item in changes if (item.startswith("+") and not item.startswith("+++")) or (item.startswith("-") and not item.startswith("---"))]
        if changed:
            print(f"{path} {header} changed={len(changed)} first={changed[0][:180]!r} last={changed[-1][:180]!r}")


def summarize_research_states() -> None:
    local = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    base_text = subprocess.run(
        ["git", "show", "HEAD:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    base = json.loads(base_text)
    changed_keys = sorted(
        key for key in set(base) | set(local) if base.get(key) != local.get(key)
    )
    print("research-state top-level keys changed:", changed_keys)
    for checkpoint_key in ("completed_checkpoints", "active_goal_checkpoints"):
        base_names = {row.get("name") for row in base.get(checkpoint_key, [])}
        local_names = {row.get("name") for row in local.get(checkpoint_key, [])}
        print(f"research-state {checkpoint_key} added:", sorted(local_names - base_names))
        print(f"research-state {checkpoint_key} removed:", sorted(base_names - local_names))
    for key in ("previous_checkpoint", "next_research"):
        print(f"research-state {key} HEAD:", base.get(key))
        print(f"research-state {key} local:", local.get(key))
    for state_name, state in (("HEAD", base), ("local", local)):
        print(f"research-state {state_name} latest_audit:", state.get("latest_audit", {}).get("name"))
        print(f"research-state {state_name} current_checkpoint:", state.get("current_checkpoint", {}).get("name"))
        print(f"research-state {state_name} continuation_cursor:", state.get("continuation_cursor"))
        print(f"research-state {state_name} capability_audit_cursor:", state.get("capability_audit_cursor"))
        print(f"research-state {state_name} completed_count:", len(state.get("completed_checkpoints", [])))
        print(f"research-state {state_name} active_count:", len(state.get("active_goal_checkpoints", [])))
        active = state.get("active_goal_checkpoints", [])
        print(f"research-state {state_name} last active:", active[-1].get("name") if active else None)
        for collection in ("completed_checkpoints", "active_goal_checkpoints"):
            matches = [row for row in state.get(collection, []) if row.get("name") == "Fractal FM9 Mark II Turbo — Custom Shifter"]
            print(f"research-state {state_name} {collection} custom-shifter records:", len(matches), [(sorted(row.keys()), row.get("status"), row.get("feature")) for row in matches])


def print_matching_doc_hunks(paths: tuple[str, ...]) -> None:
    wanted_headers = {
        "IMPLEMENTATION_CHECKLIST.md": ("@@ -14,0 +15,8 @@",),
        "LATENCY_AND_QUALITY.md": (
            "@@ -1467,5 +1508 @@", "@@ -1473 +1510 @@",
            "@@ -1475,10 +1512 @@", "@@ -1487,0 +1516 @@",
        ),
        "RESEARCH.md": ("@@ -1007,0 +1019,12 @@",),
    }
    environment = os.environ.copy()
    with tempfile.TemporaryDirectory(prefix="multifx-inspect-index-") as temporary_directory:
        environment["GIT_INDEX_FILE"] = str(Path(temporary_directory) / "index")
        subprocess.run(
            ["git", "read-tree", "HEAD"], cwd=ROOT, env=environment, check=True,
            capture_output=True, text=True,
        )
        for path in paths:
            diff = subprocess.run(
                ["git", "diff", "--no-ext-diff", "--unified=0", "--", path],
                cwd=ROOT, env=environment, check=True, capture_output=True, text=True,
            ).stdout.splitlines(keepends=True)
            hunks: list[list[str]] = []
            current: list[str] = []
            for line in diff:
                if line.startswith("@@ "):
                    if current:
                        hunks.append(current)
                    current = [line]
                elif current:
                    current.append(line)
            if current:
                hunks.append(current)
            for hunk in hunks:
                selected_header = any(
                    hunk[0].startswith(wanted)
                    for wanted in wanted_headers.get(path, ())
                )
                if not selected_header and not any(
                    term in line.lower()
                    for line in hunk
                    for term in ("custom shifter", "fractal-custom-shifter", "fractal_custom_shifter")
                ):
                    continue
                changes = [
                    line for line in hunk[1:]
                    if (line.startswith("+") and not line.startswith("+++"))
                    or (line.startswith("-") and not line.startswith("---"))
                ]
                print(f"{path}: {hunk[0].rstrip()} changes={len(changes)} sha256={hashlib.sha256(''.join(changes).encode('utf-8')).hexdigest()}")


def main() -> int:
    summarize_research_states()
    print_context("scripts/publish_isolated_checkpoint.py", ("fractal-custom-shifter",), radius=5)
    print_context("research-state.json", ("active_goal_checkpoints", "Fractal FM9 Mark II Turbo — Custom Shifter", "next_device", "next_feature"), radius=7)
    summarize_diff("EFFECTS_MATRIX.md")
    print_context("scripts/checkpoint_line_selectors.py", ("line-count spans cannot use end-marker options",), radius=12)
    inspect_intent_to_add_file("scripts/test_fractal_custom_shifter_publish_selector.py")
    selector_diff = subprocess.run(
        ["git", "diff", "--no-ext-diff", "--unified=0", "HEAD", "--", "scripts/checkpoint_line_selectors.py"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout
    current_header = None
    current_changes = []
    for line in selector_diff.splitlines(keepends=True):
        if line.startswith("@@ "):
            if current_header and any("PARTIAL_CHECKPOINT_LINE_SELECTORS[\\\"fractal-custom-shifter\\\"]" in item for item in current_changes):
                start = next(i for i, item in enumerate(current_changes) if "PARTIAL_CHECKPOINT_LINE_SELECTORS[\\\"fractal-custom-shifter\\\"]" in item)
                print(f"custom selector self-span: header={current_header} start_index={start} remaining={len(current_changes) - start} total={len(current_changes)}")
            current_header = line.rstrip()
            current_changes = []
        elif (line.startswith("+") and not line.startswith("+++")) or (line.startswith("-") and not line.startswith("---")):
            current_changes.append(line)
    if current_header and any("PARTIAL_CHECKPOINT_LINE_SELECTORS[\\\"fractal-custom-shifter\\\"]" in item for item in current_changes):
        start = next(i for i, item in enumerate(current_changes) if "PARTIAL_CHECKPOINT_LINE_SELECTORS[\\\"fractal-custom-shifter\\\"]" in item)
        print(f"custom selector self-span: header={current_header} start_index={start} remaining={len(current_changes) - start} total={len(current_changes)}")
    print_relevant_diff("EFFECTS_MATRIX.md", ())
    print_relevant_diff("web/index.html", ())
    print_relevant_diff("FLAGSHIP_EFFECT_COMPARISON.md")
    print_relevant_diff("brand/FRACTAL.md", ("custom shifter",))
    print_relevant_diff("scripts/publish_isolated_checkpoint.py", ("intent-to-add", "indexed_paths"))
    print_relevant_diff("make/effects.mk", ("fractal-custom-shifter",))
    print_relevant_diff("make/publish.mk", ("fractal-custom-shifter",))
    print_relevant_diff("scripts/checkpoint_line_selectors.py", ("fractal-custom-shifter",))
    print_relevant_diff("scripts/publish_checkpoint.py", ("FRACTAL_CUSTOM_SHIFTER", "fractal-custom-shifter"))
    print_relevant_diff("scripts/test_fractal_custom_shifter_publish_selector.py", ("CustomShifter", "custom shifter"))
    print_relevant_diff("scripts/web.py", ("fractal-custom-shifter", "Custom Shifter"))
    print_relevant_diff("src/web/wasm_chain.cpp", ("fractal_custom_shifter",))
    print_relevant_diff("web/app.js", ("fractal-custom-shifter", "Fractal Custom Shifter"))
    print_relevant_diff("EFFECTS_MATRIX.md", ())
    print_matching_doc_hunks((
        "EFFECTS_MATRIX.md", "FLAGSHIP_EFFECT_COMPARISON.md",
        "IMPLEMENTATION_CHECKLIST.md", "LATENCY_AND_QUALITY.md", "RESEARCH.md",
        "make/effects.mk",
    ))
    print_context("scripts/checkpoint_line_selectors.py", ("def hunk_header_matches",), radius=35)
    sys.path.insert(0, str(ROOT / "scripts"))
    import publish_checkpoint
    from checkpoint_line_selectors import (
        PARTIAL_CHECKPOINT_LINE_SELECTORS,
        STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS,
        select_exact_line_operations,
    )

    print("research-state worktree selector:", PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-custom-shifter"].get("research-state.json"))
    print("research-state staged selector:", STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS.get("fractal-custom-shifter", {}).get("research-state.json"))

    with tempfile.TemporaryDirectory(prefix="multifx-inspect-web-selector-") as temporary_directory:
        selector_environment = os.environ.copy()
        selector_environment["GIT_INDEX_FILE"] = str(Path(temporary_directory) / "index")
        subprocess.run(
            ["git", "read-tree", "HEAD"], cwd=ROOT, env=selector_environment,
            check=True, capture_output=True, text=True,
        )
        web_diff = subprocess.run(
            ["git", "diff", "--no-ext-diff", "--unified=0", "--", "scripts/web.py"],
            cwd=ROOT, env=selector_environment, check=True, capture_output=True, text=True,
        ).stdout
    web_operations = PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-custom-shifter"]["scripts/web.py"]
    print("web selector diagnostic diff length:", len(web_diff))
    print("web selector diagnostic hunk headers:", " | ".join(line for line in web_diff.splitlines() if line.startswith("@@ ")))
    print("web selector diagnostic first change:", next((line for line in web_diff.splitlines() if line.startswith(("+", "-")) and not line.startswith(("+++", "---"))), "none"))
    for index, operation in enumerate(web_operations):
        try:
            select_exact_line_operations(web_diff, (operation,))
        except ValueError as error:
            print(f"web.py selector operation {index} FAILED: {error}")
        else:
            print(f"web.py selector operation {index} OK")
    with tempfile.TemporaryDirectory(prefix="multifx-inspect-wasm-selector-") as temporary_directory:
        selector_environment = os.environ.copy()
        selector_environment["GIT_INDEX_FILE"] = str(Path(temporary_directory) / "index")
        subprocess.run(
            ["git", "read-tree", "HEAD"], cwd=ROOT, env=selector_environment,
            check=True, capture_output=True, text=True,
        )
        wasm_diff = subprocess.run(
            ["git", "diff", "--no-ext-diff", "--unified=0", "--", "src/web/wasm_chain.cpp"],
            cwd=ROOT, env=selector_environment, check=True, capture_output=True, text=True,
        ).stdout
    wasm_operations = PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-custom-shifter"]["src/web/wasm_chain.cpp"]
    for index, operation in enumerate(wasm_operations):
        try:
            select_exact_line_operations(wasm_diff, (operation,))
        except ValueError as error:
            print(f"wasm_chain.cpp selector operation {index} FAILED: {error}")
        else:
            print(f"wasm_chain.cpp selector operation {index} OK")
    with tempfile.TemporaryDirectory(prefix="multifx-inspect-matrix-stage-") as temporary_directory:
        selector_environment = os.environ.copy()
        selector_environment["GIT_INDEX_FILE"] = str(Path(temporary_directory) / "index")
        subprocess.run(
            ["git", "read-tree", "HEAD"], cwd=ROOT, env=selector_environment,
            check=True, capture_output=True, text=True,
        )
        matrix_diff = subprocess.run(
            ["git", "diff", "--no-ext-diff", "--unified=0", "--", "EFFECTS_MATRIX.md"],
            cwd=ROOT, env=selector_environment, check=True, capture_output=True, text=True,
        ).stdout
        matrix_operations = PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-custom-shifter"]["EFFECTS_MATRIX.md"]
        matrix_selected = select_exact_line_operations(matrix_diff, matrix_operations)
        subprocess.run(
            ["git", "apply", "--cached", "--unidiff-zero"], cwd=ROOT,
            env=selector_environment, input=matrix_selected, check=True,
            capture_output=True, text=True,
        )
        matrix_staged = subprocess.run(
            ["git", "diff", "--cached", "--no-ext-diff", "--unified=0", "--", "EFFECTS_MATRIX.md"],
            cwd=ROOT, env=selector_environment, check=True, capture_output=True, text=True,
        ).stdout
    print("matrix staged diff:", matrix_staged)
    try:
        select_exact_line_operations(matrix_staged, matrix_operations)
    except ValueError as error:
        print(f"matrix staged selector FAILED: {error}")
    else:
        print("matrix staged selector OK")
    with tempfile.TemporaryDirectory(prefix="multifx-inspect-latency-stage-") as temporary_directory:
        selector_environment = os.environ.copy()
        selector_environment["GIT_INDEX_FILE"] = str(Path(temporary_directory) / "index")
        subprocess.run(
            ["git", "read-tree", "HEAD"], cwd=ROOT, env=selector_environment,
            check=True, capture_output=True, text=True,
        )
        latency_diff = subprocess.run(
            ["git", "diff", "--no-ext-diff", "--unified=0", "--", "LATENCY_AND_QUALITY.md"],
            cwd=ROOT, env=selector_environment, check=True, capture_output=True, text=True,
        ).stdout
        latency_operations = PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-custom-shifter"]["LATENCY_AND_QUALITY.md"]
        latency_selected = select_exact_line_operations(latency_diff, latency_operations)
        subprocess.run(
            ["git", "apply", "--cached", "--unidiff-zero"], cwd=ROOT,
            env=selector_environment, input=latency_selected, check=True,
            capture_output=True, text=True,
        )
        latency_staged = subprocess.run(
            ["git", "diff", "--cached", "--no-ext-diff", "--unified=0", "--", "LATENCY_AND_QUALITY.md"],
            cwd=ROOT, env=selector_environment, check=True, capture_output=True, text=True,
        ).stdout
    print("latency staged headers:", " | ".join(line for line in latency_staged.splitlines() if line.startswith("@@ ")))
    try:
        select_exact_line_operations(latency_staged, latency_operations)
    except ValueError as error:
        print(f"latency staged selector FAILED: {error}")
    else:
        print("latency staged selector OK")
    with tempfile.TemporaryDirectory(prefix="multifx-inspect-makefile-stage-") as temporary_directory:
        selector_environment = os.environ.copy()
        selector_environment["GIT_INDEX_FILE"] = str(Path(temporary_directory) / "index")
        subprocess.run(
            ["git", "read-tree", "HEAD"], cwd=ROOT, env=selector_environment,
            check=True, capture_output=True, text=True,
        )
        makefile_diff = subprocess.run(
            ["git", "diff", "--no-ext-diff", "--unified=0", "--", "Makefile"],
            cwd=ROOT, env=selector_environment, check=True, capture_output=True, text=True,
        ).stdout
        makefile_operations = PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-custom-shifter"]["Makefile"]
        makefile_selected = select_exact_line_operations(makefile_diff, makefile_operations)
        subprocess.run(
            ["git", "apply", "--cached", "--unidiff-zero"], cwd=ROOT,
            env=selector_environment, input=makefile_selected, check=True,
            capture_output=True, text=True,
        )
        makefile_staged = subprocess.run(
            ["git", "diff", "--cached", "--no-ext-diff", "--unified=0", "--", "Makefile"],
            cwd=ROOT, env=selector_environment, check=True, capture_output=True, text=True,
        ).stdout
    print("Makefile staged headers:", " | ".join(line for line in makefile_staged.splitlines() if line.startswith("@@ ")))
    print("Makefile staged changes:", " | ".join(line for line in makefile_staged.splitlines() if (line.startswith("+") and not line.startswith("+++")) or (line.startswith("-") and not line.startswith("---"))))
    try:
        select_exact_line_operations(makefile_staged, makefile_operations)
    except ValueError as error:
        print(f"Makefile staged selector FAILED: {error}")
    else:
        print("Makefile staged selector OK")
    with tempfile.TemporaryDirectory(prefix="multifx-inspect-web-stage-") as temporary_directory:
        selector_environment = os.environ.copy()
        selector_environment["GIT_INDEX_FILE"] = str(Path(temporary_directory) / "index")
        subprocess.run(
            ["git", "read-tree", "HEAD"], cwd=ROOT, env=selector_environment,
            check=True, capture_output=True, text=True,
        )
        web_diff = subprocess.run(
            ["git", "diff", "--no-ext-diff", "--unified=0", "--", "scripts/web.py"],
            cwd=ROOT, env=selector_environment, check=True, capture_output=True, text=True,
        ).stdout
        web_operations = PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-custom-shifter"]["scripts/web.py"]
        web_selected = select_exact_line_operations(web_diff, web_operations)
        subprocess.run(
            ["git", "apply", "--cached", "--unidiff-zero"], cwd=ROOT,
            env=selector_environment, input=web_selected, check=True,
            capture_output=True, text=True,
        )
        web_staged = subprocess.run(
            ["git", "diff", "--cached", "--no-ext-diff", "--unified=0", "--", "scripts/web.py"],
            cwd=ROOT, env=selector_environment, check=True, capture_output=True, text=True,
        ).stdout
    print("web.py staged headers:", " | ".join(line for line in web_staged.splitlines() if line.startswith("@@ ")))
    print("web.py staged changes:", " | ".join(line for line in web_staged.splitlines() if (line.startswith("+") and not line.startswith("+++")) or (line.startswith("-") and not line.startswith("---"))))
    try:
        select_exact_line_operations(web_staged, web_operations)
    except ValueError as error:
        print(f"web.py staged selector FAILED: {error}")
    else:
        print("web.py staged selector OK")
    with tempfile.TemporaryDirectory(prefix="multifx-inspect-worklet-stage-") as temporary_directory:
        selector_environment = os.environ.copy()
        selector_environment["GIT_INDEX_FILE"] = str(Path(temporary_directory) / "index")
        subprocess.run(
            ["git", "read-tree", "HEAD"], cwd=ROOT, env=selector_environment,
            check=True, capture_output=True, text=True,
        )
        worklet_diff = subprocess.run(
            ["git", "diff", "--no-ext-diff", "--unified=0", "--", "web/audio-worklet.js"],
            cwd=ROOT, env=selector_environment, check=True, capture_output=True, text=True,
        ).stdout
        worklet_operations = PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-custom-shifter"]["web/audio-worklet.js"]
        worklet_selected = select_exact_line_operations(worklet_diff, worklet_operations)
        subprocess.run(
            ["git", "apply", "--cached", "--unidiff-zero"], cwd=ROOT,
            env=selector_environment, input=worklet_selected, check=True,
            capture_output=True, text=True,
        )
        worklet_staged = subprocess.run(
            ["git", "diff", "--cached", "--no-ext-diff", "--unified=0", "--", "web/audio-worklet.js"],
            cwd=ROOT, env=selector_environment, check=True, capture_output=True, text=True,
        ).stdout
    print("worklet staged headers:", " | ".join(line for line in worklet_staged.splitlines() if line.startswith("@@ ")))
    print("worklet staged changes:", " | ".join(line for line in worklet_staged.splitlines() if (line.startswith("+") and not line.startswith("+++")) or (line.startswith("-") and not line.startswith("---"))))
    try:
        select_exact_line_operations(worklet_staged, worklet_operations)
    except ValueError as error:
        print(f"worklet staged selector FAILED: {error}")
    else:
        print("worklet staged selector OK")
    with tempfile.TemporaryDirectory(prefix="multifx-inspect-index-html-stage-") as temporary_directory:
        selector_environment = os.environ.copy()
        selector_environment["GIT_INDEX_FILE"] = str(Path(temporary_directory) / "index")
        subprocess.run(
            ["git", "read-tree", "HEAD"], cwd=ROOT, env=selector_environment,
            check=True, capture_output=True, text=True,
        )
        html_diff = subprocess.run(
            ["git", "diff", "--no-ext-diff", "--unified=0", "--", "web/index.html"],
            cwd=ROOT, env=selector_environment, check=True, capture_output=True, text=True,
        ).stdout
        html_operations = PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-custom-shifter"]["web/index.html"]
        html_selected = select_exact_line_operations(html_diff, html_operations)
        subprocess.run(
            ["git", "apply", "--cached", "--unidiff-zero"], cwd=ROOT,
            env=selector_environment, input=html_selected, check=True,
            capture_output=True, text=True,
        )
        html_staged = subprocess.run(
            ["git", "diff", "--cached", "--no-ext-diff", "--unified=0", "--", "web/index.html"],
            cwd=ROOT, env=selector_environment, check=True, capture_output=True, text=True,
        ).stdout
    print("web/index.html staged headers:", " | ".join(line for line in html_staged.splitlines() if line.startswith("@@ ")))
    print("web/index.html staged changes:", " | ".join(line for line in html_staged.splitlines() if (line.startswith("+") and not line.startswith("+++")) or (line.startswith("-") and not line.startswith("---"))))
    try:
        select_exact_line_operations(html_staged, html_operations)
    except ValueError as error:
        print(f"web/index.html staged selector FAILED: {error}")
    else:
        print("web/index.html staged selector OK")

    checkpoint = "fractal-custom-shifter"
    print("line-selector paths:", sorted(PARTIAL_CHECKPOINT_LINE_SELECTORS.get(checkpoint, {})))
    print(
        "flagship selector:",
        PARTIAL_CHECKPOINT_LINE_SELECTORS.get(checkpoint, {}).get("FLAGSHIP_EFFECT_COMPARISON.md"),
    )
    print(
        "brand selector:",
        PARTIAL_CHECKPOINT_LINE_SELECTORS.get(checkpoint, {}).get("brand/FRACTAL.md"),
    )
    print(
        "selector self-change:",
        PARTIAL_CHECKPOINT_LINE_SELECTORS.get(checkpoint, {}).get("scripts/checkpoint_line_selectors.py"),
    )
    print(
        "isolated-publisher selector:",
        PARTIAL_CHECKPOINT_LINE_SELECTORS.get(checkpoint, {}).get("scripts/publish_isolated_checkpoint.py"),
    )
    print(
        "effects.mk selector:",
        PARTIAL_CHECKPOINT_LINE_SELECTORS.get(checkpoint, {}).get("make/effects.mk"),
    )
    print("hunk-selector value:", publish_checkpoint.PARTIAL_CHECKPOINT_HUNKS.get(checkpoint))
    print_context(
        "scripts/publish_checkpoint.py",
        ("Line-selected checkpoint path is untracked",),
        radius=8,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
