#!/usr/bin/env python3
"""Print isolated publisher registry and merge APIs needed for Glooper Time."""

from pathlib import Path
import sys


def main() -> int:
    publisher = Path("scripts/publish_isolated_checkpoint.py").read_text()
    print("=== isolated publisher selector and plan flow ===")
    for number, line in enumerate(publisher.splitlines()[255:435], 256):
        print(f"{number}: {line}")
    for number, line in enumerate(publisher.splitlines()[650:755], 651):
        print(f"{number}: {line}")
    for number, line in enumerate(publisher.splitlines()[900:940], 901):
        print(f"{number}: {line}")

    sys.path.insert(0, str(Path("scripts").resolve()))
    import publish_checkpoint as selectors
    print("=== Glooper selector registry keys ===")
    for registry_name in (
        "PARTIAL_CHECKPOINT_LINE_SELECTORS",
        "STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS",
        "PARTIAL_CHECKPOINT_HUNKS",
    ):
        registry = getattr(selectors, registry_name, {})
        selected = registry.get("glooper", {})
        print(f"{registry_name}: {list(selected) if isinstance(selected, dict) else type(selected).__name__}")
    print("=== Glooper Time selector registry keys ===")
    for registry_name in (
        "PARTIAL_CHECKPOINT_LINE_SELECTORS",
        "STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS",
        "PARTIAL_CHECKPOINT_HUNKS",
    ):
        registry = getattr(selectors, registry_name, {})
        selected = registry.get("glooper-time", {})
        print(f"{registry_name}: {list(selected) if isinstance(selected, dict) else type(selected).__name__}")

    test_path = Path("scripts/test_publish_isolated_checkpoint.py")
    if test_path.exists():
        test_lines = test_path.read_text().splitlines()
        print("=== isolated publisher test setup ===")
        for number, line in enumerate(test_lines[180:260], 181):
            print(f"{number}: {line}")

    for relative in (
        "scripts/checkpoint_line_selectors.py",
        "scripts/test_checkpoint_line_selectors.py",
    ):
        lines = Path(relative).read_text(encoding="utf-8").splitlines()
        print(f"=== {relative}: Glooper context ===")
        matching = [index for index, line in enumerate(lines) if "glooper" in line.lower()]
        shown: set[int] = set()
        for index in matching:
            for near in range(max(0, index - 3), min(len(lines), index + 9)):
                if near not in shown:
                    shown.add(near)
                    print(f"{near + 1}: {lines[near]}")

    return 0


def main() -> int:
    checkpoint = Path("scripts/publish_checkpoint.py").read_text(encoding="utf-8").splitlines()
    for start, stop in ((4995, 5177),):
        print(f"=== scripts/publish_checkpoint.py: lines {start + 1}-{stop} ===")
        for number, line in enumerate(checkpoint[start:stop], start + 1):
            print(f"{number}: {line}")
    print("=== scripts/publish_checkpoint.py: Glooper merge remainder ===")
    for number, line in enumerate(checkpoint[5105:5177], 5106):
        print(f"{number}: {line}")
    root_members = next(index for index, line in enumerate(checkpoint) if line.startswith("def _root_json_members("))
    print("=== scripts/publish_checkpoint.py: root JSON members ===")
    for number, line in enumerate(checkpoint[root_members:root_members + 95], root_members + 1):
        print(f"{number}: {line}")
    isolated = Path("scripts/publish_isolated_checkpoint.py").read_text(encoding="utf-8").splitlines()
    print("=== scripts/publish_isolated_checkpoint.py: plan/apply control flow ===")
    for number, line in enumerate(isolated[742:910], 743):
        print(f"{number}: {line}")
    for number, line in enumerate(isolated[2355:2465], 2356):
        print(f"{number}: {line}")
    checklist = Path("IMPLEMENTATION_CHECKLIST.md").read_text(encoding="utf-8").splitlines()
    print("=== IMPLEMENTATION_CHECKLIST.md: current tail ===")
    for number, line in enumerate(checklist[-40:], max(1, len(checklist) - 39)):
        print(f"{number}: {line}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
