#!/usr/bin/env python3
"""Show XR1 checkpoint selector definitions and regression context."""

from pathlib import Path
import hashlib
import importlib.util
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "LATENCY_AND_QUALITY.md",
    "scripts/run_cmake.py",
    "make/effects.mk",
    "apps/phrase_looper_bench.cpp",
    "scripts/test_xr1_phrase_looper_double_cut_checkpoint.py",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
    "make/publish.mk",
)
NEEDLES = ("Phrase Looper", "phrase looper", "phrase_looper", "phrase-looper", "xr1-phrase-looper-double-cut", "XR1_PHRASE_LOOPER", "untracked", "intent", "Intent")
CODE_PATHS = (
    "CMakeLists.txt",
    "apps/phrase_looper_bench.cpp",
    "include/tabletfx/effects/looper.hpp",
    "make/effects.mk",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/web/wasm_chain.cpp",
    "tests/test_looper.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)


def main() -> int:
    selected_files = (
        "scripts/run_cmake.py",
        "make/effects.mk",
        "apps/phrase_looper_bench.cpp",
        "scripts/test_xr1_phrase_looper_double_cut_checkpoint.py",
        "scripts/publish_isolated_checkpoint.py",
    )
    for relative in selected_files:
        path = ROOT / relative
        lines = path.read_text(encoding="utf-8").splitlines()
        if relative == "apps/phrase_looper_bench.cpp":
            print(f"=== {relative} complete ({len(lines)} lines) ===")
            print("\n".join(f"{index + 1}: {line}" for index, line in enumerate(lines)))
            continue
        if relative == "scripts/test_xr1_phrase_looper_double_cut_checkpoint.py":
            print(f"=== {relative} (complete) ===")
            print("\n".join(f"{index + 1}: {line}" for index, line in enumerate(lines)))
            continue
        if relative == "scripts/checkpoint_line_selectors.py":
            start = next(
                (index for index, line in enumerate(lines)
                 if line.startswith("XR1_PHRASE_LOOPER_DOUBLE_CUT_SELECTORS =")),
                None,
            )
            if start is not None:
                end = next(
                    (index for index in range(start + 1, len(lines))
                     if lines[index].startswith("PARTIAL_CHECKPOINT_LINE_SELECTORS[\"xr1-")),
                    len(lines),
                )
                print(f"=== {relative} XR1 selector map ===")
                print("\n".join(f"{index + 1}: {lines[index]}" for index in range(start, end + 1)))
            continue
        hits = [index for index, line in enumerate(lines) if any(needle in line for needle in NEEDLES)]
        if not hits:
            continue
        print(f"=== {relative} ===")
        selected: set[int] = set()
        for hit in hits:
            selected.update(range(max(0, hit - 8), min(len(lines), hit + 28)))
        previous = -2
        for index in sorted(selected):
            if index > previous + 1:
                print("...")
            print(f"{index + 1}: {lines[index]}")
            previous = index
    keywords = (
        "phrase looper", "phrase_looper", "phrase-looper", "looper_cut",
        "looper-double", "looper-cut", "short-cut", "cut_after_frames",
        "cutafterframes", "keep-percent", "keep percent", "looper-command",
        "quantize-looper", "quantizationbpm", "quantizationsubdivision",
        "tabletfx_looper_tests",
    )
    selected_code_paths = CODE_PATHS
    status = subprocess.run(
        ["git", "status", "--short", "--", "apps/phrase_looper_bench.cpp"],
        cwd=ROOT, text=True, capture_output=True, check=True,
    )
    print(f"=== apps/phrase_looper_bench.cpp status ===\n{status.stdout.strip() or '(no git status entry)'}")
    bench_path = ROOT / "apps/phrase_looper_bench.cpp"
    bench_lines = bench_path.read_text(encoding="utf-8").splitlines()
    bench_diff_lines = ["+" + line + "\n" for line in bench_lines]
    print(
        "=== apps/phrase_looper_bench.cpp whole-file selector === "
        f"line_count={len(bench_diff_lines)} "
        f"sha256={hashlib.sha256(''.join(bench_diff_lines).encode('utf-8')).hexdigest()} "
        f"start={bench_diff_lines[0].rstrip()}"
    )
    for label, cached in (("cached (HEAD→index)", True), ("worktree (index→worktree)", False)):
        for relative in selected_code_paths:
            command = ["git", "diff", "--no-ext-diff", "--unified=0"]
            if cached:
                command.append("--cached")
            command.extend(("--", relative))
            result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, check=True)
            lines = result.stdout.splitlines()
            if len(lines) <= 4:
                continue
            if cached:
                changed_lines = [line for line in lines if line.startswith(("+", "-")) and not line.startswith(("+++", "---"))]
                matches = [line for line in changed_lines if any(word in line.lower() for word in keywords)]
                if not matches:
                    continue
                print(f"=== {label}: {relative} (XR1-matching cached changes) ===")
                for item in matches:
                    digest = hashlib.sha256((item + "\n").encode("utf-8")).hexdigest()
                    print(f"{item} [sha256={digest}]")
                continue
            hunk_lines: list[tuple[str, list[str], list[str]]] = []
            hunk = ""
            changed = []
            all_changed = []
            for line in lines:
                if line.startswith("@@ "):
                    if changed:
                        hunk_lines.append((hunk, changed, all_changed))
                    hunk = line
                    changed = []
                    all_changed = []
                elif line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
                    all_changed.append(line)
                    lowered = line.lower()
                    if relative == "apps/phrase_looper_bench.cpp" or any(word in lowered for word in keywords):
                        changed.append(line)
            if changed:
                hunk_lines.append((hunk, changed, all_changed))
            if hunk_lines:
                print(f"=== {label}: {relative} ===")
                for header, selected_lines, all_lines in hunk_lines:
                    all_digest = hashlib.sha256("".join(item + "\n" for item in all_lines).encode("utf-8")).hexdigest()
                    print(f"{header} [all_change_lines={len(all_lines)} sha256={all_digest}]")
                    groups = []
                    group = []
                    for item in all_lines:
                        if group and item[:1] not in ("+", "-"):
                            groups.append(group)
                            group = []
                        if group and item[0] != group[-1][0]:
                            groups.append(group)
                            group = []
                        group.append(item)
                    if group:
                        groups.append(group)
                    for group in groups:
                        if not any(any(word in item.lower() for word in keywords) for item in group):
                            continue
                        digest = hashlib.sha256("".join(item + "\n" for item in group).encode("utf-8")).hexdigest()
                        print(f"GROUP line_count={len(group)} sha256={digest} start={group[0][:180]}")
                        if len(group) <= 10:
                            for item in group:
                                print(f"GROUPLINE {item}")
                        if relative == "scripts/run_cmake.py":
                            phrase_start = next(
                                (index for index, item in enumerate(group)
                                 if item.startswith("+def bench_phrase_looper(")),
                                None,
                            )
                            if phrase_start is not None:
                                phrase_end = next(
                                    (index for index in range(phrase_start + 1, len(group))
                                     if group[index].startswith("+def ")),
                                    len(group),
                                )
                                phrase_function = group[phrase_start:phrase_end]
                                phrase_hash = hashlib.sha256(
                                    "".join(item + "\n" for item in phrase_function).encode("utf-8")
                                ).hexdigest()
                                print(
                                    f"PHRASE_FUNCTION line_count={len(phrase_function)} "
                                    f"sha256={phrase_hash} start={phrase_function[0]}"
                                )
                    for item in selected_lines:
                        digest = hashlib.sha256((item + "\n").encode("utf-8")).hexdigest()
                        print(f"{item} [sha256={digest}]")
    doc_markers = {
        "FLAGSHIP_EFFECT_COMPARISON.md": ("Loop & performance / routing",),
        "IMPLEMENTATION_CHECKLIST.md": (
            "Loop & performance / routing",
            "XRecer XR1 — Looper",
            "PRC-07",
        ),
        "LATENCY_AND_QUALITY.md": ("Phrase Looper Double / Short Cut",),
    }
    for relative, markers in doc_markers.items():
        result = subprocess.run(
            ["git", "diff", "--no-ext-diff", "--unified=0", "--", relative],
            cwd=ROOT, text=True, capture_output=True, check=True,
        )
        lines = result.stdout.splitlines()
        matching = [
            line for line in lines
            if line.startswith(("+", "-")) and not line.startswith(("+++", "---"))
            and any(marker in line for marker in markers)
        ]
        if matching:
            print(f"=== document selector candidates: {relative} ===")
            for item in matching:
                digest = hashlib.sha256((item + "\n").encode("utf-8")).hexdigest()
                print(f"{item} [sha256={digest}]")
        if relative == "LATENCY_AND_QUALITY.md":
            hunks = []
            header = ""
            body = []
            for line in lines:
                if line.startswith("@@ "):
                    if header:
                        hunks.append((header, body))
                    header, body = line, []
                elif header and line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
                    body.append(line + "\n")
            if header:
                hunks.append((header, body))
            for header, body in hunks:
                first_phrase_line = next(
                    (index for index, line in enumerate(body)
                     if "Phrase Looper Double / Short Cut" in line),
                    None,
                )
                if first_phrase_line is not None:
                    phrase_body = body[first_phrase_line:]
                    digest = hashlib.sha256("".join(phrase_body).encode("utf-8")).hexdigest()
                    print(f"{header} [start_index={first_phrase_line} line_count={len(phrase_body)} sha256={digest}]")
                    for item in phrase_body:
                        print(item.rstrip("\n"))
    selector_path = ROOT / "scripts/checkpoint_line_selectors.py"
    spec = importlib.util.spec_from_file_location("xr1_line_selectors", selector_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("could not load checkpoint selector definitions")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    print("=== current XR1 span digest candidates ===")
    for relative, operations in module.XR1_PHRASE_LOOPER_DOUBLE_CUT_SELECTORS.items():
        if relative not in ("research-state.json", "LATENCY_AND_QUALITY.md"):
            continue
        result = subprocess.run(
            ["git", "diff", "--no-ext-diff", "--unified=0", "--", relative],
            cwd=ROOT, text=True, capture_output=True, check=True,
        )
        diff_lines = result.stdout.splitlines()
        hunks = []
        body = []
        for line in diff_lines:
            if line.startswith("@@ "):
                if body:
                    hunks.append(body)
                body = []
            elif line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
                body.append(line)
        if body:
            hunks.append(body)
        for operation in operations:
            span = operation.get("span")
            if span is None:
                continue
            prefix = span["start_prefix"]
            count = span["line_count"]
            matches = []
            for hunk in hunks:
                for index, line in enumerate(hunk):
                    if line.startswith(prefix) and index + count <= len(hunk):
                        selected = hunk[index:index + count]
                        digest = hashlib.sha256("".join(item + "\n" for item in selected).encode("utf-8")).hexdigest()
                        matches.append((digest, selected))
            if matches:
                for digest, selected in matches:
                    print(f"{relative} line_count={count} sha256={digest} prefix={prefix!r}")
                    print("\n".join(selected))
    print("=== checkpoint untracked-file handling references ===")
    for path in sorted((ROOT / "scripts").glob("*.py")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if any(term in line.lower() for term in ("untracked", "intent-to-add", "add -n", "allow_untracked")):
                print(f"{path.relative_to(ROOT)}:{number}: {line.strip()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
