#!/usr/bin/env python3
"""Print short existing flagship-effect documentation snippets for review."""

from pathlib import Path
import json


ROOT = Path(__file__).resolve().parents[1]
TERMS = (
    "Prime Eleven Reverb",
    "Acoustic Simulator",
    "PortaBox 424",
    "Fractal Chromatic Pitch",
    "Lightyear Overdrive",
    "Greer Amps Lightspeed",
)
FILES = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
)


def main() -> int:
    for relative in FILES:
        path = ROOT / relative
        content = path.read_text(encoding="utf-8")
        if relative != "research-state.json":
            print(f"===== end of {relative} =====")
            print("\n".join(content.splitlines()[-8:]))
            continue
        printed: set[tuple[int, int]] = set()
        print(f"===== {relative} =====")
        for term in TERMS:
            start = 0
            while (offset := content.find(term, start)) >= 0:
                left = max(0, content.rfind("\n", 0, offset - 1) + 1)
                right = content.find("\n", offset + len(term))
                if right < 0:
                    right = len(content)
                left = max(left, offset - 220)
                right = min(right, offset + 460)
                key = (left, right)
                if key not in printed:
                    print(content[left:right].replace("\n", " "))
                    printed.add(key)
                start = offset + len(term)
        if not printed:
            print("(no matching snippets)")
        if relative == "research-state.json":
            state = json.loads(content)
            print(f"research-state root: {type(state).__name__}")
            if isinstance(state, dict):
                for key, value in state.items():
                    if isinstance(value, list):
                        named = [
                            item.get("name") or item.get("title")
                            for item in value
                            if isinstance(item, dict)
                        ]
                        print(
                            f"{key}: list length={len(value)}; named records="
                            f"{[name for name in named if name is not None][-10:]}"
                        )
                    else:
                        print(f"{key}: {type(value).__name__}")
                if state.get("active_goal_checkpoints"):
                    print(
                        "last active goal checkpoint:\n"
                        + json.dumps(
                            state["active_goal_checkpoints"][-1],
                            ensure_ascii=False,
                            indent=2,
                        )
                    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
