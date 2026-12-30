#!/usr/bin/env python3
"""Record the verified compact portable-preset export UI review."""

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
BASE_HEAD = "f21cb2adb846b2567db18e718105b820e41009ed"
PREVIOUS_CHECKPOINT_COMMIT = "283eae27ee99f59067b77e7b037d04d18c771ec3"
PREVIOUS_IMPL = "283eae27ee99f59067b77e7b037d04d18c771ec3"
PREVIOUS_NAME = "Flagship Mono Guitar Synth page-selector accessibility review — UI-14f96"
NAME = "Flagship compact portable-preset export/recovery review — UI-14f97"
NEXT_FEATURE = (
    "UI-14f98: continue the next unreviewed browser/WASM flow against the flagship crosswalk, one flow at a time, "
    "with fresh visual and behavior evidence; keep quiet-host and physical-device gates closed."
)
STATUS = (
    "At 320x700, the 19-event keyboard flow opens portable sharing, prepares and reviews exact JSON, invalidates "
    "stale consent after an edit, rebuilds the preview, and downloads one exact local Blob. Chromium exposes visible "
    "focus for each step; both summary targets, action buttons, and the review row are at least 44px high. The 140px "
    "preview remains scrollable and the document has no horizontal overflow. Existing 390x844 keyboard export "
    "regression also passes."
)
PUBLICATION = (
    f"Implementation/test commit {BASE_HEAD} and this crosswalk/research closeout are published on upstream main."
)
CROSSWALK_EVIDENCE = (
    " UI-14f97 reviews portable preset export/recovery at 320x700 with 19 trusted keyboard events: open the share "
    "panel and format details, prepare the JSON, tab through Import, preview and consent, reject stale consent after "
    "an edit, rebuild the exact preview, then download one exact local Blob. The compact review checks each focused "
    "control and its 2px outline below sticky navigation, four 44px-or-larger summary/action targets plus the 44px "
    "review row, a scrollable 140px JSON preview, and no horizontal document overflow. Download feedback says the "
    "file stayed local and was not sent. The 320x700 capture was inspected, marked `-revied`, and removed by exact "
    "plan/apply (53,244 B SHA256 `19553c219781961405c03fc7f1cce58cbfaa55ca040d0cc52e3460ae9858c314`). The "
    "existing 390x844 keyboard export regression also passes; its inspected capture was removed by exact plan/apply "
    "(64,486 B SHA256 `5b4017c34f8a3e540609cf7face8c7e8e42a25af9ed4d416aebcb15abf16a8ce`). The workspace nav remains "
    "horizontally scrollable at compact widths, as separately reviewed in UI-14f58; this checkpoint did not repeat "
    "that navigation review."
)
CHECKLIST_ITEM = (
    "- [x] 2026-12-30 21:32 (0:24) UI-14f97: `make -s web-test-ui14f97-preset-export-compact-review` passes at "
    "320x700. The 19-event keyboard flow opens portable sharing, reviews exact JSON, rejects stale consent after an "
    "edit, rebuilds the preview, and downloads one exact local Blob. Each focused control stays within the viewport "
    "below sticky navigation with a visible outline and no horizontal page overflow; summary/action targets and the "
    "review row are at least 44px. The JSON preview is scrollable at 140px. The existing 390x844 export keyboard "
    "regression also passes. Both screenshots were visually inspected, marked `-revied`, and removed by exact "
    "plan/apply; sizes and hashes are in the crosswalk. `web-js-check`, artifact tests (3/3), scratch tests (10/10), "
    "docs, research, JSON and diff checks pass. Implementation/test commit `f21cb2adb846b2567db18e718105b820e41009ed` "
    "and closeout are verified on upstream main at 0/0. The initial compact runs caught a sub-44px share heading "
    "and a nearly clipped preview; both were fixed. No DSP or audio path changed. OS screen-reader and native file "
    "dialog behavior remain unverified."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact portable-preset export/recovery review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md save/import/export and responsive/accessibility rows; UI-14f22 verifies "
            "the stale-preview keyboard route at 390x844, and UI-14f44/f65 cover compact and tablet preset save/open."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700 for the compact review and 390x844 regression, with browser-local "
            "preset data and a Blob download; no external model or service."
        ),
    },
    "feature": (
        "Review compact portable preset export, exact-preview consent, stale-edit invalidation/recovery, local "
        "download, visible keyboard focus, 44px targets, and viewport bounds."
    ),
    "verification": {
        "automated": (
            "make -s web-test-ui14f97-preset-export-compact-review passes at 320x700 with 19 keyboard events, one "
            "exact local Blob download, stale-preview rejection and rebuild, viewport/focus assertions, and no "
            "horizontal overflow. make -s web-test-preset-share-keyboard-export-mobile-review with an isolated "
            "output path passes the existing 390x844 regression."
        ),
        "visual_review": (
            "At 320x700, the review consent and focused Download control are visible beneath the sticky navigation; "
            "both share headings and buttons meet 44px, and the compact JSON preview is scrollable at 140px. The "
            "capture was inspected, marked `-revied`, and removed through exact reviewed-scratch plan/apply: "
            "53,244 B SHA256 19553c219781961405c03fc7f1cce58cbfaa55ca040d0cc52e3460ae9858c314. The inspected 390x844 "
            "regression capture was also marked and removed: 64,486 B SHA256 "
            "5b4017c34f8a3e540609cf7face8c7e8e42a25af9ed4d416aebcb15abf16a8ce."
        ),
        "resources": (
            "No DSP or audio path changed. This browser-local export test does not establish OS screen-reader speech, "
            "native file-dialog behavior, physical output routing, or target-device performance."
        ),
        "repository_checks": (
            "web-js-check passes through the focused review target. Artifact tests pass 3/3 and reviewed-scratch "
            "tests pass 10/10. The guarded docs/research closeout, JSON parsing, and git diff checks pass."
        ),
        "publication": PUBLICATION,
    },
    "remaining": [
        NEXT_FEATURE,
        "OS screen-reader speech, native file-picker behavior, physical output/listening, and target-device timing remain manual or gated.",
    ],
    "qualification": (
        "This is a browser keyboard and responsive-layout review of the portable export flow, not OS screen-reader "
        "or native file-dialog evidence. The downloaded Blob is verified byte-for-byte as the reviewed preview and "
        "stays local. The workspace navigation remains horizontally scrollable at compact widths; UI-14f58 covers "
        "its keyboard route."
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
    if "UI-14f64" not in line or "UI-14f97" in line:
        raise ValueError("preset flow crosswalk is not at its expected pre-UI-14f97 state")
    ending = "\n" if line.endswith("\n") else ""
    body = line[:-1] if ending else line
    lines[matches[0]] = body.rstrip()[:-1].rstrip() + CROSSWALK_EVIDENCE + " |" + ending
    return "".join(lines)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    prior = [index for index, line in enumerate(lines)
             if line.startswith("- [x] 2026-12-30 21:00 (0:29) UI-14f96:")]
    if len(prior) != 1 or any("UI-14f97:" in line for line in lines):
        raise ValueError("implementation checklist is not at the expected UI-14f96 state")
    ending = "\n" if lines[prior[0]].endswith("\n") else ""
    lines.insert(prior[0] + 1, CHECKLIST_ITEM + ending)
    parents = [index for index, line in enumerate(lines) if line.startswith("- [ ] UI-14f ")]
    if len(parents) != 1:
        raise ValueError(f"expected one UI-14f parent item, found {len(parents)}")
    old = "Next: UI-14f97 continues the next unreviewed browser/WASM flow against the flagship crosswalk."
    new = (
        "UI-14f97 verifies the compact portable-preset export/recovery keyboard route, stale-preview guard, local "
        "download, 44px targets and 320x700 bounds. Next: UI-14f98 continues the next unreviewed browser/WASM "
        "flow against the flagship crosswalk."
    )
    if old not in lines[parents[0]]:
        raise ValueError("UI-14f parent checklist does not point to UI-14f97")
    lines[parents[0]] = lines[parents[0]].replace(old, new)
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_HEAD or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("freshly fetched upstream main must match the published UI-14f97 implementation")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (561, 329, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if state.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("UI-14f96 implementation checkpoint differs from expected source")
    if state.get("latest_audit", {}).get("implementation_commit") != PREVIOUS_IMPL:
        raise ValueError("UI-14f96 latest-audit implementation commit differs from expected source")
    if "UI-14f64" not in crosswalk_text or "UI-14f97" in crosswalk_text:
        raise ValueError("published preset crosswalk is not at the expected UI-14f96 state")
    if "UI-14f96:" not in implementation_text or any(
        line.startswith("- [x]") and "UI-14f97" in line for line in implementation_text.splitlines()
    ):
        raise ValueError("published implementation checklist is not at the expected UI-14f96 state")
    return state, state_text, crosswalk_text, implementation_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or not rows or not isinstance(rows[0], dict) or rows[0].get("name") != PREVIOUS_NAME:
            raise ValueError(f"{key} is not headed by UI-14f96")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f97 verifies the compact portable-share export/recovery flow: 19 keyboard events, stale-consent "
        "invalidation and preview rebuild, exact local Blob download, visible focus, minimum touch targets and "
        "320x700 bounds; 390x844 regression also passes. The summaries and preview were adjusted for compact "
        "viewport use. The initial phone nav remains horizontally scrollable as recorded in UI-14f58."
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
        raise ValueError("serialized UI-14f97 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f97")
    if state.get("previous_checkpoint_commit") != BASE_HEAD:
        raise ValueError("previous checkpoint commit does not match published UI-14f97 implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f98")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 562), ("active_goal_checkpoints", 330)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f97 insertion")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    if CROSSWALK_EVIDENCE not in read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md"):
        raise ValueError("published crosswalk is missing UI-14f97 evidence")
    if CHECKLIST_ITEM not in read_at(head, "IMPLEMENTATION_CHECKLIST.md"):
        raise ValueError("published implementation checklist is missing UI-14f97 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f97 compact preset export/recovery review verified on main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    if action == "test" and git("rev-parse", "HEAD") != BASE_HEAD:
        verify_published()
        print("Published UI-14f97 closeout test is idempotent.")
        return
    base, base_text, crosswalk_text, implementation_text = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_text, expected)
    crosswalk = update_crosswalk(crosswalk_text)
    implementation = update_implementation(implementation_text)
    if action == "plan":
        print("UI-14f97 closeout: completed 561 -> 562; active goal 329 -> 330; preserve 19 independent items.")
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
            raise ValueError("a source document changed outside the guarded UI-14f97 plan")
        print("UI-14f97 crosswalk, checklist, state round-trip, and 19-item queue checks pass.")
        return
    if current != published:
        if current == planned:
            print("UI-14f97 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f97 crosswalk, implementation checklist, and research checkpoint.")


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except (IndexError, ValueError) as error:
        print(f"UI-14f97 checkpoint rejected: {error}", file=sys.stderr)
        raise SystemExit(2)
