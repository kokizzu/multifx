#!/usr/bin/env python3
"""Record the verified compact portable-preset import browser review."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import sys

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, write_atomic


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_HEAD = "f55203a89106d1eea63b64d761344a6383a3abc5"
PREVIOUS_CHECKPOINT_COMMIT = "f21cb2adb846b2567db18e718105b820e41009ed"
PREVIOUS_IMPL = "f21cb2adb846b2567db18e718105b820e41009ed"
PREVIOUS_NAME = "Flagship compact portable-preset export/recovery review — UI-14f97"
NAME = "Flagship compact portable-preset import and Apply review — UI-14f98"
NEXT_FEATURE = (
    "UI-14f99: review the next unreviewed browser/WASM flow against the flagship crosswalk, one flow at a time, "
    "with fresh visual and behavior evidence; keep quiet-host and physical-device gates closed."
)
STATUS = (
    "At 320x700, the 19-event keyboard import flow reviews a local portable preset and keeps its changed gain "
    "staged until the separate Apply action. All five focused headings/actions remain inside the viewport below "
    "sticky navigation, the measured action targets are at least 44px high, and the document has no horizontal "
    "overflow. Apply updates the existing rig without replacing its local source or AudioWorklet; 16 finite, "
    "non-silent blocks pass after application."
)
PUBLICATION = (
    f"Implementation/test commit {BASE_HEAD} and this crosswalk/research closeout are published on upstream main."
)
CROSSWALK_EVIDENCE = (
    " UI-14f98 reviews portable-preset import at 320x700 with the 19-event keyboard path: open sharing and format "
    "details, prepare the local preview, choose the injected local file, inspect the staged preset, then use the "
    "separate Apply action. Applying the staged +8 dB gain leaves the existing Guitar-TECHS source and "
    "AudioWorklet identities intact; 16 finite, non-silent blocks pass. Chromium confirms visible focus on the "
    "share heading, format disclosure, Prepare preview, Import, and Apply. All five focused targets remain within "
    "the 320x700 viewport below sticky navigation; the measured disclosure/action targets are at least 44px, and "
    "the document has no horizontal overflow. The screenshot was visually inspected, marked `-revied`, and "
    "removed through exact reviewed-scratch plan/apply (54,158 B SHA256 "
    "e9e531340267ffc033e90d8c01c2fbd9502af12268d86e0299cfa30d5f3fb0eb). This is browser keyboard and local "
    "preset-state evidence; native file-dialog, operating-system screen-reader, physical output/listening, and "
    "target-device timing remain unverified."
)
CHECKLIST_ITEM = (
    "- [x] 2026-12-30 21:42 (0:09) UI-14f98: `make -s web-test-ui14f98-preset-import-compact-review` passes "
    "at 320x700. The 19-event keyboard flow opens portable sharing, prepares a local preview, imports the local "
    "fixture, and keeps its +8 dB change staged until explicit Apply. Five focused targets stay in-bounds below "
    "sticky navigation with visible focus and no horizontal overflow; disclosure/action targets are at least "
    "44px. Apply updates the existing rig while preserving the same Guitar-TECHS source and AudioWorklet; 16 "
    "finite, non-silent blocks pass. The capture was visually inspected, marked `-revied`, and removed by exact "
    "plan/apply; its size and hash are in the crosswalk. `web-js-check`, artifact tests (3/3), scratch tests "
    "(10/10), and `git diff --check` pass. Implementation/test commit "
    "`f55203a89106d1eea63b64d761344a6383a3abc5` and this closeout are verified on upstream main at 0/0. This "
    "adds gated browser assertions only; no production UI, DSP, memory, or latency changed. Native dialog, "
    "screen-reader speech, physical output/listening, and device timing remain open."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact portable-preset import and Apply review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md save/import/export and responsive/accessibility rows; UI-14f39 "
            "covers rejected unsupported stages, UI-14f44 covers compact local save/open/apply, and UI-14f97 "
            "covers compact portable export."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700 with browser-local preset state, a local File fixture, muted "
            "audio output, and the repository-local prerecorded Guitar-TECHS DI source."
        ),
    },
    "feature": (
        "Review compact portable-preset import, visible keyboard focus, staged-versus-live state, explicit Apply, "
        "44px targets, and viewport bounds while preserving the current audio source and Worklet."
    ),
    "verification": {
        "automated": (
            "make -s web-test-ui14f98-preset-import-compact-review passes at 320x700. The 19-event keyboard "
            "path opens the share/format disclosures, prepares a preview, imports a local File fixture, confirms "
            "the +8 dB preset is reviewed while live settings remain at +12 dB, then activates Apply and checks "
            "the resulting settings. The same source and Worklet remain active and 16 finite, non-silent 256-frame "
            "blocks pass. Five focused targets are checked for visible focus, in-viewport bounds, and no horizontal "
            "document overflow; disclosure/action targets are at least 44px high."
        ),
        "visual_review": (
            "The 320x700 capture shows the focused Apply control fully inside the viewport below sticky navigation "
            "and the following local preset library beginning below it. The test records x=65, width=190 and "
            "height=44 for format details, Prepare preview, Import, and Apply; the share heading is 190x64. The "
            "capture was inspected, marked `-revied`, and removed through exact reviewed-scratch plan/apply: "
            "54,158 B SHA256 e9e531340267ffc033e90d8c01c2fbd9502af12268d86e0299cfa30d5f3fb0eb."
        ),
        "resources": (
            "This checkpoint adds gated browser assertions only; no production UI, effect DSP, memory, callback "
            "work, or fixed latency changed. It does not test native file-dialog interaction, OS screen-reader "
            "speech, physical output/listening, or target-device timing."
        ),
        "repository_checks": (
            "The focused review target includes web-js-check. UI review artifact tests pass 3/3, reviewed-scratch "
            "tests pass 10/10, and git diff --check passes. The guarded documentation/research round-trip, docs, "
            "research, and JSON checks are recorded by this closeout."
        ),
        "publication": PUBLICATION,
    },
    "remaining": [
        NEXT_FEATURE,
        "Native file-dialog behavior, OS screen-reader speech, physical output/listening, and target-device timing remain manual or gated.",
    ],
    "qualification": (
        "The browser test injects a local File fixture and checks DOM/browser keyboard behavior. It is not evidence "
        "for native file-picker presentation, OS assistive technology, physical audio output, or device performance."
    ),
    "implementation_commit": BASE_HEAD,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": RECORD["category"],
    "status": STATUS,
}


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines)
               if line.startswith("| Save, import/export and recover a preset |")]
    if len(matches) != 1:
        raise ValueError(f"expected one preset save/import/export row, found {len(matches)}")
    line = lines[matches[0]]
    if "UI-14f97" not in line or "UI-14f98" in line:
        raise ValueError("preset-flow crosswalk is not at the expected pre-UI-14f98 state")
    ending = "\n" if line.endswith("\n") else ""
    body = line[:-1] if ending else line
    lines[matches[0]] = body.rstrip()[:-1].rstrip() + CROSSWALK_EVIDENCE + " |" + ending
    return "".join(lines)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    prior = [index for index, line in enumerate(lines)
             if line.startswith("- [x] 2026-12-30 21:32 (0:24) UI-14f97:")]
    if len(prior) != 1 or any("UI-14f98:" in line for line in lines):
        raise ValueError("implementation checklist is not at the expected UI-14f97 state")
    ending = "\n" if lines[prior[0]].endswith("\n") else ""
    lines.insert(prior[0] + 1, CHECKLIST_ITEM + ending)
    parents = [index for index, line in enumerate(lines) if line.startswith("- [ ] UI-14f ")]
    if len(parents) != 1:
        raise ValueError(f"expected one UI-14f parent item, found {len(parents)}")
    old = "Next: UI-14f98 continues the next unreviewed browser/WASM flow against the flagship crosswalk."
    new = (
        "UI-14f98 verifies compact portable-preset import, staged review, separate Apply, visible focus, 44px "
        "targets, and 320x700 bounds. Next: UI-14f99 continues the next unreviewed browser/WASM flow against "
        "the flagship crosswalk."
    )
    if old not in lines[parents[0]]:
        raise ValueError("UI-14f parent checklist does not point to UI-14f98")
    lines[parents[0]] = lines[parents[0]].replace(old, new)
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_HEAD or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("freshly fetched upstream main must match the published UI-14f98 implementation")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (562, 330, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if state.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("UI-14f97 implementation checkpoint differs from expected source")
    if state.get("latest_audit", {}).get("implementation_commit") != PREVIOUS_IMPL:
        raise ValueError("UI-14f97 latest-audit implementation commit differs from expected source")
    if "UI-14f97" not in crosswalk_text or "UI-14f98" in crosswalk_text:
        raise ValueError("published preset crosswalk is not at the expected UI-14f97 state")
    if "UI-14f97:" not in implementation_text or any(
        line.startswith("- [x]") and "UI-14f98" in line for line in implementation_text.splitlines()
    ):
        raise ValueError("published implementation checklist is not at the expected UI-14f97 state")
    return state, state_text, crosswalk_text, implementation_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or not rows or not isinstance(rows[0], dict) or rows[0].get("name") != PREVIOUS_NAME:
            raise ValueError(f"{key} is not headed by UI-14f97")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f98 verifies compact portable import at 320x700: five keyboard-focused controls stay below sticky "
        "navigation, at least 44px where actionable, and in-bounds without horizontal overflow. The staged +8 dB "
        "preset changes live audio only after explicit Apply; the same Guitar-TECHS source and Worklet continue "
        "with 16 finite, non-silent blocks. Native picker and OS screen-reader behavior remain unverified."
    )
    result["continuation_cursor"] = cursor
    return result


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", RECORD)
    for key in (
        "previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint", "latest_audit",
        "continuation_cursor", "updated",
    ):
        text = replace_top_level_value(text, key, expected[key])
    if json.loads(text) != expected:
        raise ValueError("serialized UI-14f98 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f98")
    if state.get("previous_checkpoint_commit") != BASE_HEAD:
        raise ValueError("previous checkpoint commit does not match published UI-14f98 implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f99")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 563), ("active_goal_checkpoints", 331)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f98 insertion")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    if CROSSWALK_EVIDENCE not in read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md"):
        raise ValueError("published crosswalk is missing UI-14f98 evidence")
    if CHECKLIST_ITEM not in read_at(head, "IMPLEMENTATION_CHECKLIST.md"):
        raise ValueError("published implementation checklist is missing UI-14f98 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f98 compact preset import review verified on main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    if action == "test" and git("rev-parse", "HEAD") != BASE_HEAD:
        verify_published()
        print("Published UI-14f98 closeout test is idempotent.")
        return
    base, base_text, crosswalk_text, implementation_text = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_text, expected)
    crosswalk = update_crosswalk(crosswalk_text)
    implementation = update_implementation(implementation_text)
    if action == "plan":
        print("UI-14f98 closeout: completed 562 -> 563; active goal 330 -> 331; preserve 19 independent items.")
        print(f"Implementation source: {BASE_HEAD}")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    current = (
        STATE_PATH.read_text(encoding="utf-8"), CROSSWALK_PATH.read_text(encoding="utf-8"),
        IMPLEMENTATION_PATH.read_text(encoding="utf-8"),
    )
    planned = (state_text, crosswalk, implementation)
    published = (base_text, crosswalk_text, implementation_text)
    if action == "test":
        verify_state(expected)
        if current not in (published, planned):
            raise ValueError("a source document changed outside the guarded UI-14f98 plan")
        print("UI-14f98 crosswalk, checklist, state round-trip, and 19-item queue checks pass.")
        return
    if current != published:
        if current == planned:
            print("UI-14f98 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f98 crosswalk, implementation checklist, and research checkpoint.")


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except (IndexError, ValueError) as error:
        print(f"UI-14f98 checkpoint rejected: {error}", file=sys.stderr)
        raise SystemExit(2)
