#!/usr/bin/env python3
"""Print exact worktree hunks for the Fractal Tremolo/Synth source audit."""

import subprocess
import sys
import json
from pathlib import Path


PATHS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "research-state.json",
    "tests/test_optical_tremolo.cpp",
    "CMakeLists.txt",
    "include/tabletfx/effects/fractal_three_voice_synth.hpp",
    "src/effects/fractal_three_voice_synth.cpp",
    "tests/test_fractal_three_voice_synth.cpp",
    "make/effects.mk",
    "scripts/run_cmake.py",
)


def main() -> int:
    result = subprocess.run(
        ["git", "diff", "--no-ext-diff", "--unified=0", "--", *PATHS],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode:
        sys.stderr.write(result.stderr)
        return result.returncode
    focus = (
        "Fractal FM9-family Synth Bass",
        "Fractal Tremolo Trigger Threshold",
        "Fractal source audit",
        "Line 6 Helix Stadium XL",
        "Stadium Sidechain",
        "trigger_crossing_restarts_at_start_phase",
        "fractal-synth",
        "fractal-tremolo-trigger",
        "FractalThreeVoiceSynth",
        "kBassDetectorFrame",
        "bass_tracking_benchmark",
        "test_bass_detector_initial_onset_latency",
        "test_bass_short_frame_low_notes_attack_and_chord_behavior",
        "tabletfx_fractal_three_voice_synth_bass_latency_bench",
        "bench-fractal-three-voice-synth-bass",
    )
    for raw_file in result.stdout.split("diff --git a/")[1:]:
        path = raw_file.split(" ", 1)[0]
        file_header, *hunks = ("diff --git a/" + raw_file).split("\n@@")
        selected = [
            hunk for hunk in hunks
            if any(marker.casefold() in hunk.casefold() for marker in focus)
        ]
        if not selected:
            continue
        sys.stdout.write(file_header)
        for hunk in selected:
            sys.stdout.write("\n@@" + hunk)
    selector_source = Path("scripts/checkpoint_line_selectors.py").read_text(encoding="utf-8").splitlines()
    for name in ("def select_exact_line_operations(",):
        start = next((index for index, line in enumerate(selector_source) if line.startswith(name)), None)
        if start is not None:
            print("\n===== selector operation implementation =====")
            print("\n".join(selector_source[start:start + 110]))
    state = json.loads(Path("research-state.json").read_text(encoding="utf-8"))
    print("\n===== research-state current/latest/cursor =====")
    print("top-level keys: " + ", ".join(state.keys()))
    state_lines = Path("research-state.json").read_text(encoding="utf-8").splitlines()
    for index, line in enumerate(state_lines):
        if line.strip() in {'"previous_checkpoint": {', '"current_checkpoint": {'}:
            print(f"state context near line {index + 1}:")
            for number, context in enumerate(state_lines[max(0, index - 4):index + 2], max(1, index - 3)):
                print(f"{number}: {context}")
    for key in state:
        if any(token in key.casefold() for token in ("current", "latest", "cursor", "completed")):
            value = state[key]
            if key.casefold() == "completed_checkpoints":
                print(f"{key}: {len(value)} entries")
                for index, entry in enumerate(value):
                    name = entry.get("name", "")
                    if "Fractal FM9-family three-voice Synth" in name or "Tremolo" in name:
                        summary = {field: entry.get(field) for field in (
                            "name", "date", "category", "picker_index", "status",
                            "project_controls", "remaining",
                        ) if field in entry}
                        print(f"completed_checkpoints[{index}]: {json.dumps(summary, ensure_ascii=False)}")
                if value:
                    print(f"completed_checkpoints[{len(value) - 1}]: {json.dumps(value[-1], ensure_ascii=False)}")
            else:
                if isinstance(value, dict):
                    value = {field: value.get(field) for field in (
                        "name", "date", "category", "picker_index", "next_device",
                        "next_feature", "qualification", "status",
                    ) if field in value}
                print(f"{key}: {json.dumps(value, ensure_ascii=False)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
