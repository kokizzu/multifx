#!/usr/bin/env python3
"""Check that the staged Phaser checkpoint matches the tested integration."""

from __future__ import annotations

import subprocess
import re
from pathlib import Path


def staged(path: str) -> str:
    return subprocess.run(
        ["git", "show", f":{path}"], check=True, text=True, capture_output=True
    ).stdout


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(message)


def main() -> None:
    publisher = Path("scripts/publish_checkpoint.py").read_text()
    print("STAGING FUNCTION CANDIDATES")
    print("\n".join(
        f"{index + 1}: {line}"
        for index, line in enumerate(publisher.splitlines())
        if line.startswith("def ") and any(token in line for token in ("stage", "patch", "checkpoint"))
    ))
    context_start = publisher.index('PARTIAL_CHECKPOINT_CONTEXT["fractal-phaser-global-mix"]')
    print(publisher[context_start:context_start + 800])
    staged_diff = subprocess.run(
        ["git", "diff", "--cached", "--", "web/app.js"],
        check=True, text=True, capture_output=True,
    ).stdout
    print("STAGED APP DIFF")
    print(staged_diff)
    worktree_lines = Path("web/app.js").read_text().splitlines()
    selftest_start = next(i for i, line in enumerate(worktree_lines) if "async function runBrowserSelfTest()" in line)
    print("TEST STATE DECLARATIONS")
    print("\n".join(
        f"{i + 1}: {line}"
        for i, line in enumerate(worktree_lines)
        if any(term in line for term in ("const reference", "reference =", "const captureView", "const audioContext", "const workletNode"))
    ))
    print("\n".join(f"{i + 1}: {worktree_lines[i]}" for i in range(20800, 20845)))
    print("\n".join(f"{i + 1}: {worktree_lines[i]}" for i in range(20845, 20910)))
    app = staged("web/app.js")
    head = subprocess.run(
        ["git", "show", "HEAD:web/app.js"], check=True, text=True, capture_output=True
    ).stdout
    if not re.search(
        r"phaserStereo\.checked\s*\?\s*1\s*:\s*0\s*,\s*"
        r"phaserGlobalMixEnabled\.checked\s*\?\s*1\s*:\s*0\s*,\s*"
        r"Number\(phaserGlobalMixOffset\.value\)\s*,\s*\];",
        app,
        re.DOTALL,
    ):
        raise SystemExit("Staged Phaser parameter array is incomplete or misplaced.")
    require(
        app.count('get("selftest") === "fractal-phaser-global-mix"') == 1,
        "Staged Phaser browser self-test registration is missing or duplicated.",
    )
    multitap_lines = [
        f"{index + 1}: {line}"
        for index, line in enumerate(app.splitlines())
        if 'get("selftest") === "fractal-multitap-global-mix"' in line
    ]
    worktree_app = Path("web/app.js").read_text()
    worktree_lines = worktree_app.splitlines()
    start = next(i for i, line in enumerate(worktree_lines) if "async function runBrowserSelfTest()" in line)
    print("WORKTREE TEST STATE DECLARATIONS")
    print("\n".join(
        f"{i + 1}: {line}"
        for i, line in enumerate(worktree_lines)
        if start <= i < start + 350
        and any(term in line for term in ("const reference", "reference =", "const captureView", "const audioContext", "const workletNode"))
    ))
    print("WORKTREE SELFTEST START")
    print("\n".join(f"{i + 1}: {worktree_lines[i]}" for i in range(start, start + 35)))
    phaser_index = next(i for i, line in enumerate(worktree_lines) if 'get("selftest") === "fractal-phaser-global-mix"' in line)
    print("WORKTREE PHASER BRANCH")
    print("\n".join(f"{i + 1}: {worktree_lines[i]}" for i in range(phaser_index - 2, phaser_index + 100)))
    for label, source in (("HEAD", head), ("WORKTREE", worktree_app)):
        lines = source.splitlines()
        print(label)
        for index, line in enumerate(lines):
            if 'get("selftest") === "fractal-multitap-global-mix"' in line:
                print("\n".join(
                    f"{i + 1}: {lines[i]}"
                    for i in range(max(0, index - 2), min(len(lines), index + 3))
                ))
    print("Current worktree Multitap registrations: " + str(
        worktree_app.count('get("selftest") === "fractal-multitap-global-mix"')
    ))
    if len(multitap_lines) != 1:
        lines = app.splitlines()
        for report in multitap_lines:
            index = int(report.split(":", 1)[0]) - 1
            print("\n".join(f"{i + 1}: {lines[i]}" for i in range(index - 2, index + 4)))
        raise SystemExit("Staged browser file contains an unexpected duplicate Multitap registration.")
    runner = staged("scripts/web.py")
    require(
        runner.count('elif action == "test-fractal-phaser-global-mix":') == 1,
        "Staged browser runner lacks one unique Phaser test action.",
    )
    require(
        '"test-fractal-phaser-global-mix",' not in runner,
        "Staged browser runner contains a stray Phaser action value.",
    )
    makefile = staged("make/publish.mk")
    require(
        "inspect-effect-draft-sources" not in makefile,
        "Unrelated draft inspection targets leaked into the staged checkpoint.",
    )
    tests = staged("tests/test_phaser.cpp")
    require(
        tests.count("test_project_global_mix_is_opt_in_and_preserves_base_mix();") == 1,
        "Staged native test entry point is missing or duplicated.",
    )
    print("Staged Phaser integration matches the tested UI, browser, and native paths.")


if __name__ == "__main__":
    main()
