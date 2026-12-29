#!/usr/bin/env python3
"""Record the verified compact browser saved-preset flow review."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile

from record_zoom_b1on_role_crosswalk_checkpoint import insert_record, replace_top_level_value


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_COMMIT = "dbdf521219e959ad26d82edf6f95798dee87f2c4"
PREVIOUS_NAME = "Flagship compact A–B workspace route review — UI-14f43"
NAME = "Flagship compact saved-preset Open and Apply review — UI-14f44"
NEXT_FEATURE = (
    "UI-14f45: review compact scene assignment and Perform feedback at 320x700, checking reachable keyboard focus, "
    "visible assignment/Stop/Panic controls, and same-source Guitar-TECHS continuity. Reuse published scene and "
    "Perform behavior coverage; keep screen-reader, physical output/listening, quiet-host, and device-timing gates open."
)
STATUS = (
    "At 320x700, actual keyboard Save, Open, Cancel, confirmation, review, and explicit Apply all pass with focused "
    "targets inside the viewport. The Presets link stays visible in sticky navigation and preset actions stay below it. "
    "Saved Clean Boost is 8 dB; Cancel preserves the live 10 dB "
    "copy and the same Guitar-TECHS source/Worklet; confirmed Open stages 8 dB without changing audio, and Apply "
    "updates the same Worklet. The supported compressor → Clean Boost order remains unchanged, and finite, non-silent "
    "stereo blocks pass before and after Apply."
)

OLD_AB = "UI-14f44 will review compact saved-preset Open/Cancel/Confirm and Apply."
NEW_AB = "UI-14f44 independently reviews the saved-preset flow at 320×700; see the saved-preset row."
OLD_RESPONSIVE = "UI-14f44 will review compact saved-preset Open/Cancel/Confirm and explicit Apply."
NEW_RESPONSIVE = (
    "UI-14f44 reviews compact saved-preset Save/Open/Cancel/Confirm/Apply at 320×700. The focused Presets route link "
    "stays visible in sticky navigation; each focused library and Apply control stays in view below it. Page width "
    "does not overflow, controls meet "
    "44 px, and supported compressor → Clean Boost order remains unchanged. The saved 8 dB value stays staged while "
    "live audio remains at 10 dB through Cancel and confirmed Open, then Apply changes it to 8 dB on the same source "
    "and Worklet. `web-test-ui14f44-compact-preset-review` passes; its screenshot was inspected, marked `-revied`, "
    "and removed with exact reviewed-scratch plan/apply. UI-14f45 will review compact scene assignment and Perform."
)
OPEN_ROW_MARKER = "Local-library regressions pass; native file-picker and screen-reader behavior remain unverified."
OPEN_ROW_EVIDENCE = (
    "UI-14f44 rechecks this flow at 320×700 with actual keyboard Save → Open → Cancel → confirm replacement → "
    "review → explicit Apply. Every focused action stays within the viewport below sticky navigation; no page overflow "
    "occurs and controls remain at least 44 px high. Saved gain 8 dB and supported compressor → Clean Boost order are "
    "verified; Cancel and confirmed Open preserve live 10 dB audio on the same source/Worklet until Apply changes it "
    "to 8 dB. Finite non-silent stereo blocks pass before and after Apply."
)
VISUAL_ITEM = (
    "- [x] UI-14f44: `make -s web-test-ui14f44-compact-preset-review` passes at 320×700 with local stereo Guitar-TECHS "
    "DI. Real keyboard Save → Open → Cancel → confirm replacement → review → explicit Apply preserves `compressor, "
    "clean-boost`; the saved gain is 8 dB, live gain stays at 10 dB through Cancel/Open, and Apply changes it to 8 dB "
    "on the same source and Worklet. The focused Presets link stays visible in sticky navigation, and each focused "
    "library/action target stays within the viewport below it; no horizontal document overflow, controls are at least "
    "44 px, and the focused Apply view is "
    "readable. Finite, non-silent stereo blocks pass around the edits and after Apply. Fresh capture was visually "
    "inspected, marked `-revied`, and removed through exact reviewed-scratch plan/apply; its empty directory was also "
    "planned and removed. `web-js-check`, artifact 3/3, cleanup 6/6, and `git diff --check` pass. Implementation "
    "`dbdf521219e959ad26d82edf6f95798dee87f2c4` and this crosswalk/research checkpoint are published on upstream "
    "`main`. This adds browser acceptance coverage only; production UI, DSP, memory, and playback latency did not change. "
    "Native picker, screen-reader, physical output/listening, and target-device checks remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser saved-preset keyboard and live-audio review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md Fender preset/library and setlist, XR1 File Manager, and FM9-Edit "
            "saved-preset review/Apply crosswalk; UI-14f29/30 behavior and compatibility coverage reused."
        ),
        "runtime": (
            "HeadlessChrome 151 on Linux at 320x700 with local stereo Guitar-TECHS DI; browser output muted."
        ),
    },
    "feature": (
        "Verify compact keyboard routing through save-as-copy, dirty-copy Open cancellation and confirmation, "
        "review-only opening, and explicit Apply without changing live audio early."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f44-compact-preset-review` passes. It saves `Practice Lead` with Clean Boost at "
            "8 dB, changes the live copy to 10 dB, cancels dirty-copy replacement, confirms Open, verifies the visible "
            "supported compressor → Clean Boost order, and confirms the same source/Worklet stays at 10 dB until "
            "explicit Apply changes it to 8 dB. The focused Presets link stays visible in sticky navigation; the name "
            "input, Save button, saved-preset selection, Open button, and Apply button stay in the 320x700 viewport "
            "below it. Document width does not overflow, controls are at least 44 px, and finite non-silent stereo blocks pass around "
            "editing and after Apply."
        ),
        "visual_review": (
            "The fresh 320x700 final Apply capture was inspected: the compact preset panel and Apply action are "
            "readable without horizontal clipping. It was marked with the exact `-revied` suffix and removed using "
            "reviewed-scratch plan/apply; the exact empty task directory was also planned and removed. No image or "
            "video is tracked."
        ),
        "repository_checks": (
            "`make -s web-js-check test-ui-review-artifact test-reviewed-scratch` and `git diff --check` pass. "
            "The existing 390x844 UI-14f29 and 780x900 UI-14f30 results were reused, not rerun."
        ),
        "resources": (
            "Only browser acceptance checks and their Make entry point changed. No production UI, effect DSP, "
            "callback work, processor state, buffer, memory use, or playback latency changed."
        ),
        "publication": (
            "Compact test implementation dbdf521219e959ad26d82edf6f95798dee87f2c4 and this closeout are published "
            "on upstream main."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Native file-picker and screen-reader announcement behavior remain unverified and device/assistive-technology gated.",
        "Human listening, physical output, and target-device timing remain manual; host captures do not establish these.",
        "Physical footswitch labels and assignments remain device-gated.",
        "The quiet-host-gated UI-14d2b suite and separate SYN-05/PitchEngine profiles remain deferred; do not retry a failed gated request.",
    ],
    "qualification": (
        "The browser-local IndexedDB flow does not exercise a native OS file picker. HeadlessChrome output is muted; "
        "finite non-silent blocks verify continuity and state, not human listening. Physical routing, screen readers, "
        "target-device timing, and physical footswitch feedback are not established."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser saved-preset keyboard and live-audio review",
    "status": STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise ValueError(f"expected one {label}, found {count}")
    return text.replace(old, new, 1)


def update_crosswalk(text: str) -> str:
    text = replace_once(text, OLD_AB, NEW_AB, "A–B route continuation")
    text = replace_once(text, OLD_RESPONSIVE, NEW_RESPONSIVE, "responsive review continuation")
    text = replace_once(text, OPEN_ROW_MARKER, OPEN_ROW_EVIDENCE + " " + OPEN_ROW_MARKER,
                        "saved-preset flow evidence")
    marker = "\nClose each item only after its screenshot is inspected"
    return replace_once(text, marker, "\n" + VISUAL_ITEM + marker, "visual checklist insertion point")


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("- [x] UI-14f43:")]
    if len(matches) != 1 or "UI-14f44:" in text:
        raise ValueError(f"expected one UI-14f43 implementation entry and no UI-14f44; found {len(matches)}")
    lines.insert(matches[0] + 1, VISUAL_ITEM + "\n")
    return "".join(lines)


def read_at(head: str, path: str) -> str:
    return subprocess.run(
        ["git", "show", f"{head}:{path}"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT or head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize the published UI-14f44 implementation first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = (
        len(state.get("completed_checkpoints", [])),
        len(state.get("active_goal_checkpoints", [])),
        len(state.get("next_research", [])),
    )
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (508, 276, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if any(marker not in crosswalk_text for marker in (OLD_AB, OLD_RESPONSIVE, OPEN_ROW_MARKER)):
        raise ValueError("published crosswalk does not leave the UI-14f44 compact review pending")
    if "UI-14f44:" in implementation_text:
        raise ValueError("implementation checklist already contains UI-14f44")
    return state, state_text, crosswalk_text, implementation_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result[key]
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError(f"{key} must remain a list of checkpoint objects")
        if any(row.get("name") == NAME for row in rows):
            raise ValueError(f"{NAME} already exists in {key}")
        rows.insert(0, copy.deepcopy(RECORD))
    if len(result["next_research"]) != 19:
        raise ValueError("the independent research queue changed")
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_COMMIT
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f44 verifies the compact 320x700 saved-preset keyboard flow: Save-as-copy, dirty-copy Open cancel "
        "and confirmation, review-only Open, and explicit Apply. Focused controls remain in view below sticky nav; "
        "the page does not overflow and 44 px targets are retained. The saved 8 dB value and supported stage order "
        "stay intact while same-source playback remains at 10 dB until Apply updates the existing Worklet. Finite, "
        "non-silent stereo blocks pass before and after Apply. Browser output is muted and no native picker, screen "
        "reader, physical output, listening, or device behavior is claimed. Next: compact scene assignment/Perform."
    )
    result["continuation_cursor"] = cursor
    return result


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", RECORD)
    for key in (
        "previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint",
        "latest_audit", "continuation_cursor", "updated",
    ):
        text = replace_top_level_value(text, key, expected[key])
    if json.loads(text) != expected:
        raise ValueError("format-preserving research-state output differs from the planned state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f44")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f45")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, expected_count in (("completed_checkpoints", 509), ("active_goal_checkpoints", 277)):
        rows = state.get(key)
        if not isinstance(rows, list) or not rows or rows[0] != RECORD or len(rows) != expected_count:
            raise ValueError(f"{key} does not contain exactly the expected UI-14f44 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f44 record")


def write_atomic(path: Path, text: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=f".{path.name}.ui14f44-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary.write(text)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, path)
        temporary_path = None
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state = json.loads(read_at(head, "research-state.json"))
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    verify_state(state)
    if any(marker not in crosswalk_text for marker in (NEW_AB, NEW_RESPONSIVE, OPEN_ROW_EVIDENCE, VISUAL_ITEM)):
        raise ValueError("published flagship crosswalk is missing UI-14f44 evidence")
    if VISUAL_ITEM not in implementation_text:
        raise ValueError("published implementation checklist is missing UI-14f44")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f44 crosswalk and research checkpoint verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    base, base_state_text, base_crosswalk_text, base_implementation_text = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_state_text, expected)
    crosswalk_text = update_crosswalk(base_crosswalk_text)
    implementation_text = update_implementation(base_implementation_text)
    current_text = STATE_PATH.read_text(encoding="utf-8")
    current_crosswalk = CROSSWALK_PATH.read_text(encoding="utf-8")
    current_implementation = IMPLEMENTATION_PATH.read_text(encoding="utf-8")
    if action == "plan":
        print(
            f"UI-14f44: completed {len(base['completed_checkpoints'])} -> "
            f"{len(expected['completed_checkpoints'])}; active goal "
            f"{len(base['active_goal_checkpoints'])} -> {len(expected['active_goal_checkpoints'])}; "
            "preserve 19 independent items. Record compact saved-preset flow evidence."
        )
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_text not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f44 plan")
        if current_crosswalk not in (base_crosswalk_text, crosswalk_text):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f44 plan")
        if current_implementation not in (base_implementation_text, implementation_text):
            raise ValueError("implementation checklist changed outside the guarded UI-14f44 plan")
        print("UI-14f44 documents, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current_text != base_state_text or current_crosswalk != base_crosswalk_text or \
            current_implementation != base_implementation_text:
        if current_text == state_text and current_crosswalk == crosswalk_text and \
                current_implementation == implementation_text:
            print("UI-14f44 apply: guarded closeout is already applied locally; publish it before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk_text)
    write_atomic(IMPLEMENTATION_PATH, implementation_text)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f44 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f44_compact_preset_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
