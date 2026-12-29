#!/usr/bin/env python3
"""Record the verified 320x700 A–B route review."""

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
DATE = "2026-12-29"
BASE_COMMIT = "c947e58f1e99f1822e8f2bbfd40a00368dd862f6"
PREVIOUS_NAME = "Flagship A–B practice-loop route navigation review — UI-14f42"
NAME = "Flagship compact A–B workspace route review — UI-14f43"
NEXT_FEATURE = (
    "UI-14f44: review saved-preset Open/Cancel/Confirm and explicit Apply at 320x700, reusing published "
    "UI-14f29/30 keyboard and compatibility coverage. Check route focus, visible controls, supported order, "
    "and unchanged live Guitar-TECHS source until Apply. Keep native picker, screen-reader, physical "
    "output/listening, and device-timing gates open."
)
STATUS = (
    "At 320x700, keyboard traversal reveals the A–B workspace link without clipping its focus outline; "
    "the route target and practice controls remain visible during local guitar playback."
)

OLD_AB = "UI-14f43 will check 320×700 navigation."
NEW_AB = (
    "UI-14f43 reviews the route at 320×700. The five-link workspace bar scrolls horizontally without "
    "page overflow; real Tab traverses Source → Rig → Presets → Scenes → A–B, and a 2 px outline stays "
    "inside the viewport as the bar scrolls 18 px to reveal A–B. Enter reaches `#practice-loop-title` "
    "11 px below the sticky bar with all three practice controls visible. The same local Guitar-TECHS "
    "source and Worklet produce 16 finite, non-silent 128-frame stereo blocks after Play and navigation; "
    "markers and loop enable remain unchanged. The first run exposed a clipped A–B focus outline at "
    "linkRight 320 px versus navRight 310 px. Focus-aware `scrollIntoView` and a 4 px inline scroll gutter "
    "fix it. A fresh 320×700 capture was visually inspected, marked `-revied`, and removed with the exact "
    "reviewed-scratch plan/apply flow. No DSP, callback, memory, or playback-latency change. UI-14f44 "
    "will review compact saved-preset Open/Cancel/Confirm and Apply."
)
OLD_RESPONSIVE = "UI-14f43 will check the route at 320×700."
NEW_RESPONSIVE = (
    "UI-14f43 verifies the A–B route at 320×700. Actual Tab traverses all five workspace links; the "
    "horizontally scrolling bar reveals A–B by 18 px and keeps its 2 px focus ring inside the viewport. "
    "Enter places the title 11 px below sticky navigation; all three loop controls stay visible while the "
    "same Guitar-TECHS source/Worklet produces 16 finite, non-silent stereo blocks after Play and navigation. "
    "The first run reproduced a clipped focus outline; focus-aware scrolling and a 4 px inline gutter fix it. "
    "The capture was reviewed, marked `-revied`, and removed. UI-14f44 will review compact saved-preset "
    "Open/Cancel/Confirm and explicit Apply. Native picker, screen-reader, contrast, physical output, "
    "listening and device checks remain open."
)
VISUAL_ITEM = (
    "- [x] UI-14f43: `make -s web-test-ui14f43-compact-loop-route-review` passes at 320×700 with local "
    "stereo Guitar-TECHS DI. Real Chromium Tab traverses Source → Rig → Presets → Scenes → A–B; the "
    "horizontal nav scrolls 18 px and keeps each focused link and 2 px outline visible. Enter reaches "
    "`#practice-loop-title` 11 px below sticky navigation, with Set A, Set B and loop enable visible. The "
    "same source and Worklet produce 16 finite, non-silent 128-frame stereo blocks after Play and navigation; "
    "markers and loop enable remain unchanged. The initial test reproduced the A–B link/focus outline clipped "
    "at the nav edge; focus-aware `scrollIntoView` plus a 4 px inline gutter fixed it. The f42 390×844 and "
    "1280×900 route regression also passes. The fresh 320×700 screenshot was inspected, marked `-revied`, and "
    "removed through exact reviewed-scratch plan/apply. `web-js-check`, artifact 3/3, cleanup 6/6, and "
    "`git diff --check` pass. Implementation `c947e58f1e99f1822e8f2bbfd40a00368dd862f6` and this checkpoint are published on upstream `main`. "
    "No DSP, callback, memory, or latency changed. Native picker, screen-reader, physical output/listening, "
    "and target-device timing remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser A–B route and keyboard accessibility review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md HeadRush Prime-style A–B practice, compact responsive, and "
            "keyboard accessibility crosswalk; UI-14f36 playback/marking and UI-14f42 route coverage reused."
        ),
        "runtime": (
            "HeadlessChrome 151 on Linux at 320x700 with local stereo Guitar-TECHS DI and the existing "
            "browser AudioWorklet."
        ),
    },
    "feature": (
        "Verify real keyboard traversal through the horizontally scrolling workspace navigation, visible "
        "A–B link focus, sticky target placement, practice controls, and same-source playback continuity."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f43-compact-loop-route-review` passes at 320x700. Actual Chromium Tab "
            "traverses Source, Rig & effects, Presets, Scenes, and A–B loop; 18 px horizontal scrolling reveals "
            "the A–B link while its 2 px focus outline remains within the viewport. Enter activates the link; "
            "the hash is `#practice-loop-title`, its title is 11 px below sticky navigation, and all three "
            "practice controls remain visible. The same local Guitar-TECHS source and Worklet yield 16 finite, "
            "non-silent 128-frame stereo blocks after Play and route navigation. Markers and loop enable remain "
            "unchanged. The published f42 route regression passes at 390x844 and 1280x900."
        ),
        "visual_review": (
            "The fresh 320x700 capture shows the horizontally scrolled A–B link with visible focus, readable "
            "practice heading/status, both marker buttons and loop control. It was inspected, marked `-revied`, "
            "and removed through exact reviewed-scratch plan/apply. The two f42 regression captures were also "
            "inspected, marked, and removed; their empty task directory was removed after review."
        ),
        "repository_checks": (
            "`make -s web-js-check test-ui-review-artifact test-reviewed-scratch` and `git diff --check` pass."
        ),
        "resources": (
            "This is workspace navigation and browser-test coverage only. No effect, DSP, audio callback, "
            "per-instance memory, buffer, or playback latency changed."
        ),
        "publication": (
            "Implementation c947e58f1e99f1822e8f2bbfd40a00368dd862f6 and the follow-up "
            "crosswalk/research checkpoint are published on upstream main."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Physical footswitch labels/LEDs and hardware assignments remain device-gated.",
        "Native handset file-picker, screen-reader, endpoint routing/listening, and target-device timing remain manual or device-gated.",
        "The quiet-host-gated UI-14d2b suite and separate SYN-05/PitchEngine profiles remain deferred; do not retry a failed gated request.",
    ],
    "qualification": (
        "The browser route was reviewed at 320x700 with real keyboard Tab and Enter and at 390x844/1280x900 "
        "for regression. The local Guitar-TECHS playback checks do not establish physical output, listening, "
        "native picker, screen-reader, footswitch, or target-device behavior."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser A–B route and keyboard accessibility review",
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
    text = replace_once(text, OLD_RESPONSIVE, NEW_RESPONSIVE, "responsive crosswalk continuation")
    marker = "\nClose each item only after its screenshot is inspected"
    return replace_once(text, marker, "\n" + VISUAL_ITEM + marker, "visual checklist insertion point")


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("- [x] UI-14f42:")]
    if len(matches) != 1 or "UI-14f43:" in text:
        raise ValueError(f"expected one UI-14f42 implementation entry and no UI-14f43; found {len(matches)}")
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
    if (
        head != BASE_COMMIT
        or head != git("rev-parse", "FETCH_HEAD")
        or head != git("rev-parse", "origin/main")
    ):
        raise ValueError("fetch and synchronize the published UI-14f43 implementation first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = (
        len(state.get("completed_checkpoints", [])),
        len(state.get("active_goal_checkpoints", [])),
        len(state.get("next_research", [])),
    )
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (507, 275, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if OLD_AB not in crosswalk_text or OLD_RESPONSIVE not in crosswalk_text:
        raise ValueError("published crosswalk does not leave UI-14f43 pending")
    if "UI-14f43:" in implementation_text:
        raise ValueError("implementation checklist already contains UI-14f43")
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
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_COMMIT
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f43 verifies real Tab traversal through all five workspace links at 320x700, with the "
        "horizontal bar scrolling 18 px to reveal A–B and keeping the 2 px focus outline inside the viewport. "
        "Enter lands on `#practice-loop-title` 11 px below sticky navigation. All three loop controls remain "
        "visible while the same Guitar-TECHS source and Worklet produce 16 finite, non-silent 128-frame stereo "
        "blocks after Play and navigation. Marker/loop state is untouched; f36/f42 coverage is reused. The "
        "first run reproduced clipping at navRight 310/linkRight 320; focus-aware scrolling and a 4 px inline "
        "gutter fixed it. The f42 390x844/1280x900 regression passes. No DSP, callback, memory, or latency "
        "changed. Next: 320x700 preset Open/Cancel/Confirm and explicit Apply."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f43")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f44")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, expected_count in (("completed_checkpoints", 508), ("active_goal_checkpoints", 276)):
        rows = state.get(key)
        if not isinstance(rows, list) or not rows or rows[0] != RECORD or len(rows) != expected_count:
            raise ValueError(f"{key} does not contain exactly the expected UI-14f43 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f43 record")


def write_atomic(path: Path, text: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=f".{path.name}.ui14f43-", suffix=".tmp", delete=False,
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
    if (
        git("rev-parse", "--abbrev-ref", "HEAD") != "main"
        or head != git("rev-parse", "FETCH_HEAD")
        or head != git("rev-parse", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state = json.loads(read_at(head, "research-state.json"))
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    verify_state(state)
    if (
        NEW_AB not in crosswalk_text
        or NEW_RESPONSIVE not in crosswalk_text
        or VISUAL_ITEM not in crosswalk_text
    ):
        raise ValueError("published flagship crosswalk is missing UI-14f43 evidence")
    if VISUAL_ITEM not in implementation_text:
        raise ValueError("published implementation checklist is missing UI-14f43")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f43 crosswalk and research checkpoint verified on synchronized main.")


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
            f"UI-14f43: completed {len(base['completed_checkpoints'])} -> "
            f"{len(expected['completed_checkpoints'])}; active goal "
            f"{len(base['active_goal_checkpoints'])} -> {len(expected['active_goal_checkpoints'])}; "
            "preserve 19 independent items. Record compact A–B route evidence."
        )
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_text not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f43 plan")
        if current_crosswalk not in (base_crosswalk_text, crosswalk_text):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f43 plan")
        if current_implementation not in (base_implementation_text, implementation_text):
            raise ValueError("implementation checklist changed outside the guarded UI-14f43 plan")
        print("UI-14f43 documents, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if (
        current_text != base_state_text
        or current_crosswalk != base_crosswalk_text
        or current_implementation != base_implementation_text
    ):
        if current_text == state_text and current_crosswalk == crosswalk_text and current_implementation == implementation_text:
            print("UI-14f43 apply: guarded closeout is already applied locally; publish it before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk_text)
    write_atomic(IMPLEMENTATION_PATH, implementation_text)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f43 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f43_compact_loop_route_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
