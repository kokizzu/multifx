#!/usr/bin/env python3
"""Show exact MBC documentation and selector/test context for review."""

from __future__ import annotations

import re
import subprocess
import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DOC_MARKERS = {
    "EFFECTS_MATRIX.md": ("multiband-compressor",),
    "IMPLEMENTATION_CHECKLIST.md": ("DYN-10", "Multiband compression"),
    "LATENCY_AND_QUALITY.md": ("Multiband Compressor verification",),
    "research-state.json": (
        "Fractal FM9 Mark II Turbo",
        "multiband-compressor",
        "Multiband Compressor",
        "MBC",
    ),
}
TEST_NAMES = (
    "test_worktree_index_html_selector_selects_only_mbc_controls",
    "test_staged_index_html_selector_selects_only_staged_mbc_controls",
    "test_staged_app_js_selector_selects_mbc_patch_and_applies_to_head",
    "test_app_js_selector_adds_only_mbc_and_applies_to_head",
    "test_mixed_repository_files_select_only_the_mbc_ranges",
)
PATCH_MARKERS = {
    "EFFECTS_MATRIX.md": ("multiband-compressor",),
    "IMPLEMENTATION_CHECKLIST.md": ("DYN-10",),
    "LATENCY_AND_QUALITY.md": ("Multiband Compressor verification",),
    "research-state.json": ("multiband", "Multiband Compressor", "MBC"),
    "src/web/wasm_chain.cpp": (
        "output_level_db", "bypass_mode", "auto_attack_release", "band_parameters.muted",
    ),
    "web/audio-worklet.js": ("values.length !== 31", "values[28]", "values[29]", "values[30]"),
    "web/app.js": (
        "multibandOutputLevel",
        "multibandBalance",
        "multibandBypassMode",
        "Three-band compressor block-level controls",
        "blockLevelPlusSixRmsRatio",
    ),
    "web/index.html": (
        "multiband-output-level",
        "multiband-bypass-mode",
        "Knee Width · project-only",
    ),
}


def run_diff(path: str, staged: bool = False, net: bool = False) -> str:
    command = ["git", "diff"]
    if net:
        command.extend(["HEAD", "--unified=0"])
    else:
        command.append("--unified=0")
    if staged and not net:
        command.insert(2, "--cached")
    command.extend(["--", path])
    result = subprocess.run(command, cwd=ROOT, check=True, capture_output=True, text=True)
    return result.stdout


def repo_status() -> str:
    fields = (
        ("branch", ["git", "branch", "--show-current"]),
        ("upstream", ["git", "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"]),
        ("status", ["git", "status", "--short"]),
    )
    output: list[str] = []
    for label, command in fields:
        result = subprocess.run(
            command, cwd=ROOT, check=True, capture_output=True, text=True,
        )
        output.append(f"{label}: {result.stdout.strip() or '(clean)'}")
    return "\n".join(output)


def relevant_hunks(diff: str, markers: tuple[str, ...]) -> list[str]:
    result: list[str] = []
    current: list[str] = []
    for line in diff.splitlines():
        if line.startswith("@@ "):
            if current and any(marker in "\n".join(current) for marker in markers):
                result.append("\n".join(current))
            current = [line]
        elif current:
            current.append(line)
    if current and any(marker in "\n".join(current) for marker in markers):
        result.append("\n".join(current))
    return result


def hunk_hashes(diff: str, markers: tuple[str, ...]) -> list[str]:
    results: list[str] = []
    header = ""
    body: list[str] = []

    def add_hunk() -> None:
        changed = [
            line for line in body
            if line.startswith(("+", "-")) and not line.startswith(("+++", "---"))
        ]
        if changed and any(marker in "\n".join(changed) for marker in markers):
            digest = hashlib.sha256("".join(changed).encode("utf-8")).hexdigest()
            results.append(
                f"{header} start_index=0 end_index={len(changed)} sha256={digest}"
            )

    for line in diff.splitlines(keepends=True):
        if line.startswith("@@ "):
            add_hunk()
            header, body = line.rstrip("\n"), []
        elif header:
            body.append(line)
    add_hunk()
    return results


def selector_blocks() -> str:
    text = (ROOT / "scripts/checkpoint_line_selectors.py").read_text()
    markers = (
        'PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"] = {',
        'STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"] = {',
    )
    blocks: list[str] = []
    for marker in markers:
        start = text.find(marker)
        if start < 0:
            raise RuntimeError(f"MBC selector block not found: {marker}")
        following = re.search(
            r"\n(?:PARTIAL|STAGED_PARTIAL)_CHECKPOINT_LINE_SELECTORS\[\"[^\"]+\"\] = \{",
            text[start + len(marker):],
        )
        end = start + len(marker) + following.start() if following else len(text)
        blocks.append(text[start:end].rstrip())
    return "\n\n".join(blocks)


def test_blocks() -> str:
    text = (ROOT / "scripts/test_multiband_checkpoint_selector.py").read_text()
    lines = text.splitlines()
    starts = [
        index for index, line in enumerate(lines)
        if line.startswith("    def test_")
        and any(name in line for name in TEST_NAMES)
    ]
    if len(starts) != len(TEST_NAMES):
        raise RuntimeError(
            f"expected {len(TEST_NAMES)} selector tests, found {len(starts)}"
        )
    blocks: list[str] = []
    for start in starts:
        end = next(
            (index for index in range(start + 1, len(lines))
             if lines[index].startswith("    def test_")),
            len(lines),
        )
        blocks.append("\n".join(lines[start:end]).rstrip())
    return "\n\n".join(blocks)


def selector_range_hash_context() -> str:
    lines = (ROOT / "scripts/checkpoint_line_selectors.py").read_text().splitlines()
    matches = [index for index, line in enumerate(lines) if "sha256" in line]
    contexts = []
    for index in matches:
        if 1550 <= index <= 1700:
            start = max(0, index - 5)
            end = min(len(lines), index + 6)
            contexts.append("\n".join(
                f"{line_number + 1}: {lines[line_number]}"
                for line_number in range(start, end)
            ))
    return "\n\n".join(contexts)


def main() -> int:
    print("===== repository status =====")
    print(repo_status())
    for path, markers in DOC_MARKERS.items():
        for staged, label in ((True, "cached"), (False, "unstaged")):
            hunks = relevant_hunks(run_diff(path, staged), markers)
            print(f"===== {label}: {path} ({len(hunks)} MBC hunks) =====")
            print("\n".join(hunks) if hunks else "(none)")
    print("===== exact MBC hunk selectors =====")
    for path, markers in PATCH_MARKERS.items():
        print(f"net HEAD→worktree: {path}")
        summaries = hunk_hashes(run_diff(path, net=True), markers)
        print("\n".join(summaries) if summaries else "(none)")
    print("===== MBC selector blocks =====")
    print(selector_blocks())
    print("===== selector range hashing =====")
    print(selector_range_hash_context())
    from pathlib import Path

    publisher_context = {
        "scripts/publish_checkpoint.py": (
            "MULTIBAND", 48,
            "multiband-compressor", 40,
            "PARTIAL_CHECKPOINT_LINE_SELECTORS", 36,
            "select_checkpoint_line_patch", 30,
        ),
        "scripts/publish_isolated_checkpoint.py": (
            "MULTIBAND", 48,
            "multiband-compressor", 42,
            "PARTIAL_CHECKPOINT_LINE_SELECTORS", 36,
            "select_checkpoint_line_patch", 30,
        ),
        "scripts/publish_isolated_paths.py": (
            "MULTIBAND", 48,
            "multiband-compressor", 42,
            "MULTIBAND_COMPRESSOR_CHECKPOINT_PATHS", 36,
            "PARTIAL_CHECKPOINT_LINE_SELECTORS", 30,
        ),
    }
    root = Path(__file__).resolve().parents[1]
    print(f"Publisher source keys: {tuple(publisher_context)}")
    for relative, markers in publisher_context.items():
        source_path = root / relative
        if not source_path.exists():
            print(f"===== {relative}: unavailable at {source_path} =====")
            continue
        source_lines = source_path.read_text(encoding="utf-8").splitlines()
        print(f"===== {relative}: exists; scanning {len(source_lines)} lines =====")
        all_mbc_matches = [
            (index, line)
            for index, line in enumerate(source_lines)
            if "multiband" in line.lower() or "partial_checkpoint_line_selectors" in line.lower()
        ]
        print(f"MBC/selector matches: {len(all_mbc_matches)}")
        for index, line in all_mbc_matches[:24]:
            print(f"{index + 1:5}: {line}")
        emitted = []
        print(f"===== {relative}: current MBC publication context ({len(source_lines)} lines) =====")
        for marker, after in zip(markers[::2], markers[1::2]):
            for index, source_line in enumerate(source_lines):
                if marker not in source_line:
                    continue
                start = max(0, index - 3)
                end = min(len(source_lines), index + after)
                if any(start <= old_end and old_start <= end for old_start, old_end in emitted):
                    continue
                emitted.append((start, end))
                print(f"--- lines {start + 1}-{end} (matched {marker!r}) ---")
                for line_number in range(start, end):
                    print(f"{line_number + 1:5}: {source_lines[line_number]}")

    print("===== MBC selector test blocks =====")
    print(test_blocks())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
