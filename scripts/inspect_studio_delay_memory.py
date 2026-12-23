#!/usr/bin/env python3
"""Print focused Studio Pan Delay preparation and browser-memory context."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SECTIONS = {
    "include/tabletfx/effects/studio_pan_delay.hpp": ("memory_bytes()", "prepare()"),
    "src/effects/studio_pan_delay.cpp": (
        "bool StudioPanDelay::prepare", "void StudioPanDelay::set_bypass",
        "void StudioPanDelay::process",
    ),
    "src/web/wasm_chain.cpp": (
        "configure_studio_pan_delay", "tf_chain_set_studio_pan_delay",
        "tf_chain_effect_memory_bytes", "set_effect_enabled",
    ),
    "web/app.js": (
        "async function runStudioPanDelayBrowserSmokeTest",
        "effectMemoryBytes: effectMemory[effectIndex]",
        "effect-memory",
        ".onmessage",
    ),
    "web/audio-worklet.js": (
        'message.type === "enable"', "tf_chain_effect_memory_bytes",
        'message.type === "effect-memory-request"',
    ),
    "scripts/web.py": ("studio_pan_delay.cpp", "_tf_chain_effect_memory_bytes"),
}


def main() -> int:
    for relative, needles in SECTIONS.items():
        path = ROOT / relative
        if not path.exists():
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        matches = [
            index for index, line in enumerate(lines)
            if any(needle.lower() in line.lower() for needle in needles)
        ]
        if not matches:
            continue
        print(f"===== {relative} =====")
        emitted: set[int] = set()
        for index in matches:
            before, after = (4, 90) if relative == "web/app.js" and "runStudioPanDelay" in lines[index] else (5, 18)
            for current in range(max(0, index - before), min(len(lines), index + after)):
                if current in emitted:
                    continue
                print(f"{current + 1}: {lines[current]}")
                emitted.add(current)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
