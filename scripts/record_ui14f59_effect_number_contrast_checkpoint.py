#!/usr/bin/env python3
"""Record the compact effect-number contrast fix and browser evidence."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, write_atomic


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_COMMIT = "46977b37cdb45c785929586db87d655e1994534b"
PREVIOUS_NAME = "Flagship compact integrated workspace route review — UI-14f58"
NAME = "Compact effect-position number contrast review — UI-14f59"
NEXT_FEATURE = (
    "UI-14f: continue responsive/accessibility review against the flagship crosswalk; keep screen-reader, physical, "
    "listening, and device-timing gates open."
)
STATUS = (
    "At 320px width, the browser self-test now measures the effect-position number against both enabled and bypassed "
    "catalog-row backgrounds. It reproduced the enabled-row contrast defect at 4.08:1 and bypassed-row contrast at "
    "4.51:1. Raising the muted number color from #728198 to the existing #91a0b2 token yields 6.05:1 and 6.69:1, "
    "respectively. The complete Source/Play → Rig → Presets → Scenes → Perform → Source route still uses the same "
    "local Guitar-TECHS source and AudioWorklet and verifies finite, non-silent 128-frame stereo blocks at every step."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f59 adds a computed-color contrast assertion for the compact effect-position numbers: the first measured "
    "enabled and bypassed catalog rows must each reach 4.5:1. The regression first reproduced 4.08:1 / 4.51:1; the "
    "muted number color now uses #91a0b2 and measures 6.05:1 / 6.69:1 at 320px width. The local Guitar-TECHS route "
    "continues through the same Worklet with finite, non-silent stereo blocks. A fresh 320×1000 view of the numbered "
    "rig rows was visually reviewed, marked `-revied`, and removed with exact reviewed-scratch plan/apply."
)
VISUAL_ITEM = (
    "- [x] UI-14f59: `make -s web-test-ui14f59-effect-number-contrast-review` passes at 320px width. The integrated "
    "browser route measures effect-position number contrast against enabled and bypassed row backgrounds: the "
    "reproduced pre-fix values were 4.08:1 and 4.51:1; after changing `#728198` to the existing `#91a0b2` token they "
    "are 6.05:1 and 6.69:1, above the 4.5:1 threshold. The same local stereo Guitar-TECHS file and AudioWorklet "
    "continue through Source/Play → Rig → Presets → Scenes → Perform → Source with finite, non-silent 128-frame "
    "blocks at every step. A fresh 320×1000 view of the numbered rig rows was visually reviewed, marked `-revied`, "
    "and removed through exact reviewed-scratch plan/apply. One earlier final-sized capture at "
    "`/tmp/multifx-ui14f59-effect-number-contrast-review/effect-number-first-row-320x1000.png` (71,863 B) vanished "
    "before it could be marked; the exact output directory was absent on recheck and no delete command was run. A "
    "replacement capture was reviewed and cleaned through the exact helper. This is a CSS and browser-test change; "
    "DSP, callback load, audio latency, and effect memory did not change."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Compact browser accessibility and effect-position contrast review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md responsive/accessibility row and compact UI-14f58 workspace route; "
            "WCAG 2.2 SC 1.4.3 normal-text 4.5:1 contrast criterion."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x1000, muted output, local stereo Guitar-TECHS DI fixture "
            "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/directinput/directinput_01.wav."
        ),
    },
    "feature": (
        "Measure rendered effect-position numbers against enabled and bypassed catalog-row backgrounds, fix any "
        "contrast failure, review the compact numbered rig rows, and preserve local-guitar playback continuity."
    ),
    "verification": {
        "automated": (
            "The first `make -s web-test-workspace-route` after adding the assertion failed as expected with enabled "
            "contrast 4.08:1 and bypassed contrast 4.51:1. After the CSS fix, `make -s web-test-workspace-route` "
            "passes and reports 6.05:1 / 6.69:1 against a 4.5:1 minimum. "
            "`make -s web-test-ui14f59-effect-number-contrast-review` passes at 320x1000 with the same local "
            "Guitar-TECHS source and AudioWorklet; 16 finite, non-silent 128-frame stereo blocks pass after each "
            "workspace step."
        ),
        "visual_review": (
            "The 320x1000 screenshot shows the compact current-rig numbered rows and Bypass controls without "
            "horizontal clipping. The final capture was inspected, marked `-revied`, and removed using its exact "
            "reviewed-scratch plan/apply. An earlier same-sized capture disappeared before marking; its exact path "
            "and size are preserved in the implementation checklist."
        ),
        "repository_checks": (
            "`web-js-check`, `test-docs`, `research-verify`, `test-ui-review-artifact`, `test-reviewed-scratch`, "
            "`jq empty research-state.json`, and `git diff --check` pass. No GitHub workflow changed."
        ),
        "resources": (
            "The number color is display-only; no DSP algorithm, active-rig position, callback work, audio conversion, "
            "state memory, or playback latency changed. SYN-05, PitchEngine, Wine, physical output, and device checks "
            "were not run."
        ),
        "publication": "The validated implementation, comparison row, and research entry are published together on upstream main.",
    },
    "remaining": [
        NEXT_FEATURE,
        "Physical keyboard, screen-reader behavior, output/listening, and target-device timing remain manual or device-gated.",
        "Keep quiet-host-gated SYN-05, PitchEngine, and other deferred checks closed; do not retry a rejected request.",
        "Review-scratch exception: the earlier 71,863 B `/tmp/multifx-ui14f59-effect-number-contrast-review/effect-number-first-row-320x1000.png` disappeared before rename; no delete command ran, and the exact directory was absent on recheck.",
    ],
    "qualification": (
        "Contrast values are computed from browser-rendered CSS colors for the default effect-row backgrounds; custom "
        "user pedal-skin artwork is not covered. The screenshot is headless and muted, so it does not establish human "
        "listening or physical-device behavior."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Compact browser accessibility and effect-position contrast review",
    "status": STATUS,
}


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines)
               if line.startswith("| Verify responsive and accessible interaction |")]
    if len(matches) != 1:
        raise ValueError(f"expected one responsive/access row, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f59" in line:
        raise ValueError("responsive/access row already contains UI-14f59")
    ending = "\n" if line.endswith("\n") else ""
    body = (line[:-1] if ending else line).rstrip()
    if not body.endswith("|"):
        raise ValueError("responsive/access row does not end with a Markdown table separator")
    lines[index] = body[:-1].rstrip() + " " + RESPONSIVE_EVIDENCE + " |" + ending
    return "".join(lines)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("- [x] UI-14f58:")]
    if len(matches) != 1:
        raise ValueError(f"expected one UI-14f58 implementation item, found {len(matches)}")
    if any("UI-14f59" in line for line in lines):
        raise ValueError("implementation checklist already contains UI-14f59")
    lines.insert(matches[0] + 1, VISUAL_ITEM + "\n")
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("fetch and synchronize the published UI-14f58 implementation first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (523, 291, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if any(row.get("name") == NAME for key in ("completed_checkpoints", "active_goal_checkpoints")
           for row in state.get(key, []) if isinstance(row, dict)):
        raise ValueError("UI-14f59 is already recorded in research-state")
    if "UI-14f58" not in crosswalk_text or "UI-14f59" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f58 state")
    if "UI-14f58" not in implementation_text or "UI-14f59" in implementation_text:
        raise ValueError("published implementation checklist is not at the expected UI-14f58 state")
    return state, state_text, crosswalk_text, implementation_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result[key]
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError(f"{key} must remain a list of checkpoint objects")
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
        " UI-14f59 fixes compact effect-position number contrast from 4.08:1 enabled / 4.51:1 bypassed to 6.05:1 / "
        "6.69:1 and adds a rendered-style regression to the local-guitar workspace route. Screen-reader, quiet-host, "
        "physical output, and target-device checks remain open."
    )
    result["continuation_cursor"] = cursor
    return result


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", RECORD)
    for key in ("previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint", "latest_audit",
                "continuation_cursor", "updated"):
        text = replace_top_level_value(text, key, expected[key])
    if json.loads(text) != expected:
        raise ValueError("format-preserving research-state output differs from planned state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f59")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f58")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not remain on UI-14f")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, count in (("completed_checkpoints", 524), ("active_goal_checkpoints", 292)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f59 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f59 record")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state = json.loads(read_at(head, "research-state.json"))
    crosswalk = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    verify_state(state)
    if RESPONSIVE_EVIDENCE not in crosswalk or VISUAL_ITEM not in crosswalk or VISUAL_ITEM not in implementation:
        raise ValueError("published crosswalk/checklist is missing UI-14f59 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f59 contrast, crosswalk, and research checkpoint verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    base, base_state_text, base_crosswalk, base_implementation = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_state_text, expected)
    crosswalk = update_crosswalk(base_crosswalk)
    implementation = update_implementation(base_implementation)
    current_state = STATE_PATH.read_text(encoding="utf-8")
    current_crosswalk = CROSSWALK_PATH.read_text(encoding="utf-8")
    current_implementation = IMPLEMENTATION_PATH.read_text(encoding="utf-8")
    if action == "plan":
        print("UI-14f59 closeout: completed 523 -> 524; active goal 291 -> 292; preserve 19 independent items.")
        print(f"Next responsive/accessibility work: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_state not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f59 plan")
        if current_crosswalk not in (base_crosswalk, crosswalk):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f59 plan")
        if current_implementation not in (base_implementation, implementation):
            raise ValueError("implementation checklist changed outside the guarded UI-14f59 plan")
        print("UI-14f59 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if (current_state, current_crosswalk, current_implementation) != (
        base_state_text, base_crosswalk, base_implementation,
    ):
        if (current_state, current_crosswalk, current_implementation) == (state_text, crosswalk, implementation):
            print("UI-14f59 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f59 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f59_effect_number_contrast_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
