#!/usr/bin/env python3
"""Record the verified A–B practice-loop workspace-route review."""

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
BASE_COMMIT = "a42defd22088c3b83c7f6a889db7491f0d49403c"
PREVIOUS_NAME = "Flagship integrated workspace route review — UI-14f41"
NAME = "Flagship A–B practice-loop route navigation review — UI-14f42"
NEXT_FEATURE = (
    "UI-14f43: review the A–B route at 320x700, including horizontal workspace-nav reachability, "
    "focused-link visibility, target placement below the sticky bar, and practice-control visibility. "
    "Reuse the published loop playback tests without repeating A/B marking. Keep native file-picker, "
    "screen-reader, physical output/listening, and quiet-host/device checks open."
)
STATUS = (
    "Keyboard navigation reaches the A–B practice controls below sticky navigation at phone and "
    "desktop widths while local Guitar-TECHS playback remains continuous."
)

OLD_AB_END = (
    "Native file-picker, physical keyboard/screen-reader, endpoint routing/listening, and device timing remain open."
)
NEW_AB_END = (
    "Native file-picker, physical keyboard/screen-reader, endpoint routing/listening, and device timing remain open. "
    "UI-14f42 verifies the A–B workspace link with real Enter while local Guitar-TECHS audio is playing at "
    "390×844 and 1280×900. The hash changes to `#practice-loop-title`; the heading lands 11 px below the sticky "
    "bar, all three loop controls remain visible, and the focused link has a 2 px outline. The same source and "
    "Worklet continue with 16 finite, non-silent 128-frame stereo blocks after Play and navigation. The review "
    "leaves markers and loop-enable state untouched, reusing UI-14f36 playback/marking coverage. Two fresh "
    "screenshots were reviewed, marked `-revied`, and removed through exact reviewed-scratch plan/apply. "
    "The initial assertion was tightened to wait for completed alignment; the final capture keeps the tested "
    "viewport state. No production UI, DSP, or playback latency changed. UI-14f43 will check 320×700 navigation."
)
OLD_RESPONSIVE = "UI-14f42 will review A–B loop route visibility and navigation."
NEW_RESPONSIVE = (
    "UI-14f42 verifies A–B route navigation at 390×844 and 1280×900: all five nav links fit, Enter on the "
    "A–B link reveals the heading 11 px below the sticky bar, the three controls remain visible, and link focus "
    "has a 2 px outline. The same local source/Worklet continues through 16 finite, non-silent blocks after "
    "Play and route navigation; no A/B markers or loop state are changed. Captures were inspected, marked "
    "`-revied`, and removed. UI-14f43 will check the route at 320×700."
)
VISUAL_ITEM = (
    "- [x] UI-14f42: `make -s web-test-ui14f42-loop-route-review` passes at 390×844 and 1280×900 with local "
    "stereo Guitar-TECHS DI. Real Enter on Play and the A–B workspace link verifies the route hash, visible "
    "2 px focus, heading 11 px below sticky navigation, and all three practice controls in view. The same "
    "source and Worklet produce 16 finite, non-silent 128-frame stereo blocks after Play and navigation; "
    "markers and loop enable remain untouched, reusing UI-14f36 loop coverage. The first run exposed a weak "
    "early-visibility assertion and a capture-only extra scroll; the test now waits for final alignment and "
    "captures the actual tested view. Both final screenshots were inspected, marked `-revied`, and removed "
    "through exact reviewed-scratch plan/apply. Artifact 3/3, cleanup 6/6, `web-js-check`, and `git diff --check` "
    "pass. Test implementation `a42defd22088c3b83c7f6a889db7491f0d49403c` and this checkpoint are published "
    "on upstream `main`. No production UI, DSP, or playback latency changed. Native file-picker, screen-reader, "
    "physical output/listening, and device timing remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser A–B route navigation and responsive review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md HeadRush Prime-style A/B practice and responsive/accessibility "
            "crosswalk; published UI-14f36 marking/playback coverage reused."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 390x844 and 1280x900 with local stereo Guitar-TECHS DI and the "
            "existing browser Worklet."
        ),
    },
    "feature": (
        "Review keyboard activation of the A–B workspace link, visible target/control placement below sticky "
        "navigation, and local playback continuity without editing marker state."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f42-loop-route-review` passes at 390x844 and 1280x900. Actual Chromium "
            "Enter starts local Guitar-TECHS playback and activates the A–B navigation link. The route hash "
            "is `#practice-loop-title`; the heading is 11 px below the sticky navigation, the three practice "
            "controls stay in view, and the focused link has a 2 px outline. The same source and Worklet stay "
            "active with 16 finite, non-silent 128-frame stereo blocks after Play and route navigation. No "
            "markers are set and loop enable remains off; UI-14f36's tested marking/wrapping/resume behavior "
            "is reused. `make -s test-ui-review-artifact test-reviewed-scratch` passes 3/3 and 6/6."
        ),
        "visual_review": (
            "Fresh phone and desktop captures show the A–B title, Set A, Set B, loop control, readable status, "
            "and visible focused nav link. Both images were inspected, marked with exact `-revied`, and removed "
            "through reviewed-scratch plan/apply; both screenshot directories are absent."
        ),
        "repository_checks": (
            "`make -s test-docs research-verify` validates the synchronized crosswalk and state; "
            "`git diff --check` passes."
        ),
        "resources": (
            "The change adds browser acceptance coverage only. No production UI, DSP algorithm, effect state, "
            "callback work, buffer, default, output conversion, or playback latency changed."
        ),
        "publication": (
            "Test implementation commit a42defd22088c3b83c7f6a889db7491f0d49403c and the follow-up "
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
        "The browser route was reviewed at 390x844 and 1280x900. It leaves marker/loop state untouched and "
        "does not repeat UI-14f36's A/B marking, wrapping, Stop, or resume checks. Browser playback does not "
        "establish native output, physical-switch, screen-reader, listening, or target-device behavior."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser A–B route navigation and responsive review",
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
    text = replace_once(text, OLD_AB_END, NEW_AB_END, "A–B practice crosswalk continuation")
    text = replace_once(text, OLD_RESPONSIVE, NEW_RESPONSIVE, "responsive crosswalk continuation")
    marker = "\nClose each item only after its screenshot is inspected"
    return replace_once(text, marker, "\n" + VISUAL_ITEM + marker, "visual checklist insertion point")


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("- [x] UI-14f41:")]
    if len(matches) != 1:
        raise ValueError(f"expected one implementation f41 entry, found {len(matches)}")
    if "UI-14f42:" in text:
        raise ValueError("implementation checklist already contains UI-14f42")
    lines.insert(matches[0] + 1, VISUAL_ITEM + "\n")
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT or head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize the published UI-14f42 test first")
    state_text = subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    crosswalk_text = subprocess.run(
        ["git", "show", f"{head}:FLAGSHIP_EFFECT_COMPARISON.md"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    implementation_text = subprocess.run(
        ["git", "show", f"{head}:IMPLEMENTATION_CHECKLIST.md"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    state = json.loads(state_text)
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("the published checkpoint is not UI-14f41")
    counts = (
        len(state.get("completed_checkpoints", [])),
        len(state.get("active_goal_checkpoints", [])),
        len(state.get("next_research", [])),
    )
    if counts != (506, 274, 19):
        raise ValueError(f"research counts changed to {counts}; inspect before applying")
    if OLD_AB_END not in crosswalk_text or OLD_RESPONSIVE not in crosswalk_text:
        raise ValueError("the published crosswalk does not leave UI-14f42 pending")
    if "UI-14f42:" in implementation_text:
        raise ValueError("the implementation checklist already contains UI-14f42")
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
        " UI-14f42 tests real Enter on the A–B nav link at 390x844 and 1280x900 with local Guitar-TECHS "
        "playback. The link retains a 2 px visible focus outline; the `#practice-loop-title` target aligns "
        "11 px below sticky navigation, with all three practice controls visible and no horizontal page or "
        "panel overflow. The same source/Worklet produces 16 finite, non-silent 128-frame stereo blocks "
        "after Play and route navigation. Markers and loop enable are unchanged; existing UI-14f36 loop "
        "playback coverage is reused. The first run's visibility-only predicate could pass before delayed "
        "alignment; strict target-position waiting fixed it. The screenshot harness also re-scrolled the "
        "target, so the final review captures without its extra selector scroll. No production UI/DSP or "
        "latency changed. Next: compact 320x700 A–B nav reachability and target visibility."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f42")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published test implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f43")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, expected_count in (("completed_checkpoints", 507), ("active_goal_checkpoints", 275)):
        rows = state.get(key)
        if not isinstance(rows, list) or not rows or rows[0] != RECORD or len(rows) != expected_count:
            raise ValueError(f"{key} does not contain exactly the expected UI-14f42 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f42 record")


def write_atomic(path: Path, text: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=f".{path.name}.ui14f42-", suffix=".tmp", delete=False,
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
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state = json.loads(subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout)
    crosswalk_text = subprocess.run(
        ["git", "show", f"{head}:FLAGSHIP_EFFECT_COMPARISON.md"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    implementation_text = subprocess.run(
        ["git", "show", f"{head}:IMPLEMENTATION_CHECKLIST.md"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    verify_state(state)
    if (
        NEW_AB_END not in crosswalk_text
        or NEW_RESPONSIVE not in crosswalk_text
        or VISUAL_ITEM not in crosswalk_text
    ):
        raise ValueError("published flagship crosswalk is missing the UI-14f42 closeout")
    if VISUAL_ITEM not in implementation_text:
        raise ValueError("published implementation checklist is missing UI-14f42")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f42 crosswalk and research checkpoint verified on synchronized main.")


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
            f"UI-14f42: completed {len(base['completed_checkpoints'])} -> "
            f"{len(expected['completed_checkpoints'])}; active goal "
            f"{len(base['active_goal_checkpoints'])} -> {len(expected['active_goal_checkpoints'])}; "
            "preserve 19 independent items. Update A–B route and responsive evidence."
        )
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_text not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f42 plan")
        if current_crosswalk not in (base_crosswalk_text, crosswalk_text):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f42 plan")
        if current_implementation not in (base_implementation_text, implementation_text):
            raise ValueError("implementation checklist changed outside the guarded UI-14f42 plan")
        print("UI-14f42 documents, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current_text != base_state_text or current_crosswalk != base_crosswalk_text or current_implementation != base_implementation_text:
        if current_text == state_text and current_crosswalk == crosswalk_text and current_implementation == implementation_text:
            print("UI-14f42 apply: guarded closeout is already applied locally; publish it before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk_text)
    write_atomic(IMPLEMENTATION_PATH, implementation_text)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f42 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f42_loop_route_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
