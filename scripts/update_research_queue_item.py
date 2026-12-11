#!/usr/bin/env python3
"""Plan/apply a byte-preserving completion note for one research queue item."""

from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
TARGET_DEVICE = "Fender Tone Master Pro"
TARGET_FEATURE = "Tremolo LFO Clip, Duty Cycle, and Tap Division control mapping"
TREMOLO_REPLACEMENT = (
    "Completed 2026-12-02: Model Guide v1.1.100 / Rev. A p.34 names Rate, Intensity, Tap "
    "Division, Duty Cycle, Shape, and LFO Clip. TabletFX's Modulation Tremolo ID 15 now exposes "
    "those roles with project-authored values and DSP: Shape 0–100% (50% neutral), Duty 5–95% "
    "(50% default), 11 beat divisions, and LFO Clip 0–100% (0% default). Native tests, local "
    "prerecorded guitar-DI browser/WASM Play, Windows MinGW cross-build, and isolated benchmark "
    "pass; native/browser state is 160/136 B, added fixed latency is zero, callback processing "
    "allocates no memory, and the highest measured desktop profile max is 1.5964% of the 2.6667 "
    "ms callback budget. The guide publishes no numeric bounds/defaults or curves; no Fender "
    "settings/DSP/sound parity is claimed. Human listening, hardware comparison, and target-device "
    "timing remain open. See FLAGSHIP_EFFECT_COMPARISON.md and LATENCY_AND_QUALITY.md."
)
REPLACEMENT = TREMOLO_REPLACEMENT
PITCH_SEQUENCE_DEVICE = "Fender Tone Master Pro"
PITCH_SEQUENCE_FEATURE = "Pitch Sequencer parameter surface and categorized project implementation"
PITCH_SEQUENCE_WINDOWS_REPLACEMENT = (
    "Source review refreshed 2026-12-12: Fender firmware history still lists v1.8.87 (2026-11-23); "
    "v1.8.58 fixed a stability issue affecting Pitch Sequencer but adds no model controls. The exact "
    "Model Guide v1.1.100 / Rev. A predates the effect, and Fender's v1.8.45 article describes "
    "sequences, glitches, glides, and freeze without parameter tables, ranges/defaults, tracking, "
    "polyphony, DSP, or latency. Existing project-authored Pitch Sequence ID 74 is categorized and "
    "now has a Windows WASAPI route; its separate Windows gap is closed. The route is disabled by "
    "default, uses project-authored bounds, allocates no state while stopped, and reuses the shared "
    "DSP when active. Focused native test, focused Windows host tests, and MinGW cross-build pass; "
    "the Windows host test also processes 48,000 frames of local Guitar-TECHS DI with zero callback "
    "allocations. Project pitch-shifter latency is 5.333 ms and active 48 kHz stereo state is 544,568 B. "
    "The Linux-hosted processor p95 is about 12% of a 2.667 ms callback budget, excluding Windows "
    "endpoint/device scheduling. This remains functional project coverage, not Fender algorithm, "
    "parameter, sound, or DSP parity. Human listening, hardware behavior, installed firmware, and "
    "target-device timing remain open."
)

UPDATES = {
    "tremolo": (TARGET_DEVICE, TARGET_FEATURE, TREMOLO_REPLACEMENT),
    "pitch-sequence-windows": (
        PITCH_SEQUENCE_DEVICE,
        PITCH_SEQUENCE_FEATURE,
        PITCH_SEQUENCE_WINDOWS_REPLACEMENT,
    ),
}


def matching_queue_item(state: dict, update_key: str = "tremolo") -> tuple[list[dict], int, dict]:
    if update_key not in UPDATES:
        raise ValueError(f"unknown queue update {update_key!r}")
    target_device, target_feature, _ = UPDATES[update_key]
    queue = state.get("next_research")
    if not isinstance(queue, list) or not all(isinstance(item, dict) for item in queue):
        raise ValueError("next_research must remain a list of objects")
    matches = [
        (i, item) for i, item in enumerate(queue)
        if item.get("device") == target_device and item.get("feature") == target_feature
    ]
    if len(matches) != 1:
        raise ValueError(
            f"expected one {TARGET_DEVICE!r}/{TARGET_FEATURE!r} record, found {len(matches)}"
        )
    index, old = matches[0]
    if not isinstance(old.get("status"), str):
        raise ValueError("target next_research record must have a string status")
    return queue, index, old


def find_json_string_span(source: str, wanted: str) -> tuple[int, int]:
    decoder = json.JSONDecoder()
    matches: list[tuple[int, int]] = []
    position = 0
    while position < len(source):
        if source[position] != '"':
            position += 1
            continue
        value, end = decoder.raw_decode(source, position)
        if value == wanted:
            matches.append((position, end))
        position = end
    if len(matches) != 1:
        raise ValueError(f"expected one serialized queue string, found {len(matches)}")
    return matches[0]


def updated_text(source: str, update_key: str = "tremolo") -> tuple[str, int, str]:
    state = json.loads(source)
    queue, index, old = matching_queue_item(state, update_key)
    old_status = old["status"]
    replacement_status = UPDATES[update_key][2]
    if old_status == replacement_status:
        return source, index, old_status
    start, end = find_json_string_span(source, old_status)
    replacement = json.dumps(replacement_status, ensure_ascii=False)
    result = source[:start] + replacement + source[end:]
    verified = json.loads(result)
    after_queue, after_index, after_item = matching_queue_item(verified, update_key)
    if after_index != index or after_item.get("status") != replacement_status:
        raise ValueError("updated queue item did not round-trip")
    expected = json.loads(source)
    expected["next_research"][index]["status"] = replacement_status
    if verified != expected:
        raise ValueError("update changed data outside the selected status field")
    return result, index, old_status


def main() -> int:
    if len(sys.argv) not in (2, 3) or sys.argv[1] not in ("plan", "apply"):
        raise SystemExit("usage: update_research_queue_item.py plan|apply [tremolo|pitch-sequence-windows]")
    mode = sys.argv[1]
    update_key = sys.argv[2] if len(sys.argv) == 3 else "tremolo"
    if update_key not in UPDATES:
        raise SystemExit("unknown queue update; choose tremolo or pitch-sequence-windows")
    target_device, target_feature, replacement_status = UPDATES[update_key]
    original = STATE_PATH.read_text(encoding="utf-8")
    result, index, old = updated_text(original, update_key)
    print(f"Queue index: {index} (entry {index + 1})")
    state = json.loads(original)
    current_checkpoint = state.get("current_checkpoint", {})
    if isinstance(current_checkpoint, dict):
        current_summary = {
            key: current_checkpoint.get(key)
            for key in ("name", "date", "category", "picker_index", "display_number")
            if key in current_checkpoint
        }
    else:
        current_summary = current_checkpoint
    continuation_cursor = state.get("continuation_cursor", {})
    if isinstance(continuation_cursor, dict):
        continuation_summary = {
            key: continuation_cursor.get(key)
            for key in ("task", "next_device")
            if key in continuation_cursor
        }
    else:
        continuation_summary = continuation_cursor
    print(f"Current checkpoint preserved: {json.dumps(current_summary, ensure_ascii=False)}")
    print(f"Continuation cursor preserved: {json.dumps(continuation_summary, ensure_ascii=False)}")
    print(f"Queue selection: {target_device} / {target_feature}")
    if old == replacement_status:
        print("Already up to date")
        return 0
    print("Current status:")
    print(old)
    print("Replacement:")
    print(replacement_status)
    if mode == "apply":
        STATE_PATH.write_text(result, encoding="utf-8")
        print("Updated only the selected JSON string; all other bytes were preserved")
    else:
        print("Plan only; no file changed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
