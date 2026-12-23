from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def show_range(relative_path: str, first: int, last: int) -> None:
    lines = (ROOT / relative_path).read_text(encoding="utf-8").splitlines()
    print(f"--- {relative_path}:{first}-{last} ---")
    for index in range(first - 1, min(last, len(lines))):
        print(f"{index + 1}: {lines[index]}")


def print_current_items(value: object, path: str = "$") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if isinstance(child, str) and "Through-Zero Flanger LFO Quantize" in child:
                print(f"current item at {path}.{key}: {child}")
                siblings = {
                    sibling_key: sibling_value
                    for sibling_key, sibling_value in value.items()
                    if sibling_key != key and any(
                        word in sibling_key.lower()
                        for word in ("status", "next", "queue", "complete", "cursor")
                    )
                }
                if siblings:
                    print("related fields:", json.dumps(siblings, ensure_ascii=False)[:2000])
            print_current_items(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            print_current_items(child, f"{path}[{index}]")


def main() -> None:
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    print("research-state keys:", ", ".join(sorted(state)))
    print_current_items(state)
    show_range("make/research.mk", 190, 225)
    show_range("scripts/publish_isolated_checkpoint.py", 86, 115)


if __name__ == "__main__":
    main()
