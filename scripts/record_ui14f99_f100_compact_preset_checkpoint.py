#!/usr/bin/env python3
"""Record the verified compact preset deletion and empty-library recovery flows."""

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
BASE_HEAD = "3cf061d20c008f7e2eabf40944dbb2bd41b069a9"
PREVIOUS_CHECKPOINT_COMMIT = "f55203a89106d1eea63b64d761344a6383a3abc5"
PREVIOUS_NAME = "Flagship compact portable-preset import and Apply review — UI-14f98"
NEXT_FEATURE = (
    "UI-14f101: continue the next unreviewed browser/WASM flow against the flagship crosswalk, one flow at a time, "
    "with fresh visual and behavior evidence. Keep quiet-host, physical-device, screen-reader, and human-listening "
    "checks gated."
)
IMPLEMENTATION99 = "a7f533d8294146f9af3cac6843c3c8a1b5fa9634"
IMPLEMENTATION100 = BASE_HEAD

NAME99 = "Flagship compact saved-preset deletion review — UI-14f99"
NAME100 = "Flagship compact empty-library save recovery review — UI-14f100"
STATUS99 = (
    "At 320x700, Enter opens the named delete confirmation with Cancel focused; Escape preserves the selected "
    "copy and active audio; Tab then Enter confirms removal and returns focus to the preset name. The same local "
    "Guitar-TECHS source and AudioWorklet remain active with 32 finite, non-silent blocks checked during the "
    "delete path. The dialog is 288x226, both actions are 45px high, and the page has no horizontal overflow."
)
STATUS100 = (
    "At 320x700, after the final local preset is deleted, a keyboard user can enter a new local name and save a "
    "replacement copy. The saved row and success feedback return, focus stays visible on Save, and the existing "
    "8 dB live state, preset document, Guitar-TECHS source, and AudioWorklet remain unchanged; 16 finite, "
    "non-silent blocks pass after save. The page has no horizontal overflow."
)

CROSSWALK_EVIDENCE = (
    " UI-14f99 reviews compact saved-preset deletion at 320x700. Enter opens the named confirmation with Cancel "
    "focused; Escape preserves the selected local copy and current audio; reopening and pressing Tab then Enter "
    "removes only that copy and returns focus to the name field. The dialog is 288x226, Cancel and Delete are "
    "45px high, and the page has no horizontal overflow. The same Guitar-TECHS source and AudioWorklet remain "
    "active, with 32 finite, non-silent 128-frame stereo blocks checked during deletion. The two captures were "
    "inspected, marked `-revied`, and removed through exact reviewed-scratch plan/apply (54,090 B SHA256 "
    "`ed362438fb8e909c2365d2b3ecf299bfe84bd4f08991cb4afc1b00eafd3a6ac6`; 53,413 B SHA256 "
    "`188671cdd3509a41c608a8648ebdd80b832d807a6420c7685ead59a3d80b0e36`). The compact focus scroll-margin "
    "fix also passes the existing UI-14f44 regression. UI-14f100 continues from the empty library: the keyboard "
    "user saves a new `After Delete` copy, the selected row and local success status return, and the same 8 dB "
    "live state, source, and Worklet remain unchanged with 16 finite, non-silent blocks. The focused Save action "
    "and library row fit in the 320x700 capture without horizontal page overflow; the inspected capture was "
    "marked `-revied` and removed through exact plan/apply (58,055 B SHA256 "
    "`f9af22f95261e0a48fd44600a9c0d0b9522ee49fb6d4aeff05a7725d39a32130`). These are muted browser-local "
    "keyboard checks; native dialogs, OS screen-reader speech, physical output/listening, and device timing remain "
    "unverified."
)

CHECKLIST_ITEM99 = (
    "- [x] 2026-12-30 22:11 (0:20) UI-14f99: `make -s web-test-ui14f99-preset-delete-compact-review` passes "
    "at 320x700. Enter opens the named confirmation with Cancel focused, Escape preserves the record and active "
    "audio, and Tab then Enter confirms deletion and returns focus to the local name field. The dialog measures "
    "288x226 with 45px actions; the same Guitar-TECHS source and Worklet continue with 32 finite, non-silent "
    "128-frame stereo blocks and no horizontal overflow. Both captures were inspected, marked `-revied`, and "
    "removed by exact plan/apply; sizes and hashes are in the crosswalk. The existing compact save/open regression "
    "passes after the focus-scroll fix. `web-js-check`, artifact 3/3, scratch 10/10, and `git diff --check` pass. "
    "Implementation commit `a7f533d8294146f9af3cac6843c3c8a1b5fa9634` is published on upstream `main`. The focus "
    "scroll-margin change fixes a clipped compact keyboard target; no DSP or playback latency changed."
)
CHECKLIST_ITEM100 = (
    "- [x] 2026-12-30 22:21 (0:10) UI-14f100: `make -s web-test-ui14f100-empty-library-save-review` passes "
    "at 320x700. After deleting the final saved copy, the keyboard flow types `After Delete`, tabs to Save, and "
    "presses Enter; the new local row and saved status return. The record retains the same 8 dB gain while the "
    "browser preset document, live gain, Guitar-TECHS source, and Worklet stay unchanged; 16 finite, non-silent "
    "128-frame stereo blocks pass. Focus remains visible on the 44px Save control and the page does not overflow. "
    "The 58,055 B capture was inspected, marked `-revied`, and removed by exact plan/apply (SHA256 "
    "`f9af22f95261e0a48fd44600a9c0d0b9522ee49fb6d4aeff05a7725d39a32130`). `web-js-check`, artifact 3/3, "
    "scratch 10/10, and `git diff --check` pass. Implementation commit "
    "`3cf061d20c008f7e2eabf40944dbb2bd41b069a9` is published on upstream `main`. This adds browser test "
    "coverage only; no production UI, DSP, memory, or playback latency changed."
)


def make_record(name: str, implementation: str, category: str, feature: str, status: str,
                automated: str, visual: str, resources: str) -> dict[str, object]:
    return {
        "name": name,
        "date": DATE,
        "category": category,
        "source_revision": {
            "implementation_commit": implementation,
            "reference": (
                "FLAGSHIP_EFFECT_COMPARISON.md saved-preset library, save/import/export, and "
                "responsive/accessibility rows; the 320x700 compact browser keyboard flow is compared "
                "with the documented flagship preset/library interactions."
            ),
            "runtime": (
                "HeadlessChrome on Linux at 320x700 with browser-local preset storage, muted output, and "
                "the repository-local prerecorded Guitar-TECHS DI source."
            ),
        },
        "feature": feature,
        "verification": {
            "automated": automated,
            "visual_review": visual,
            "resources": resources,
            "repository_checks": (
                "The focused review target includes web-js-check. UI review artifact tests pass 3/3, "
                "reviewed-scratch tests pass 10/10, and git diff --check passes. Guarded documentation, "
                "research, and JSON checks are recorded by this closeout."
            ),
            "publication": (
                f"Implementation/test commit {implementation} and the crosswalk/research closeout are "
                "verified on upstream main at zero ahead/behind."
            ),
        },
        "remaining": [
            NEXT_FEATURE,
            "Native dialog and operating-system screen-reader behavior, physical output/listening, and target-device timing remain unverified or gated.",
        ],
        "qualification": (
            "This is browser-local keyboard and viewport evidence with muted output. It does not establish "
            "native dialog presentation, OS assistive-technology speech, human listening, physical output, "
            "or target-device performance."
        ),
        "implementation_commit": implementation,
        "status": status,
    }


RECORD99 = make_record(
    NAME99,
    IMPLEMENTATION99,
    "Flagship compact saved-preset delete confirmation and focus review",
    "Review deletion confirmation, Cancel preservation, focus return, and confirmed removal of a browser-local preset without changing active audio.",
    STATUS99,
    (
        "make -s web-test-ui14f99-preset-delete-compact-review passes its two 320x700 captures and keyboard "
        "path. Escape preserves the selected record, Tab reaches Delete preset, Enter removes only the confirmed "
        "record, and focus returns to the name field. The same source and Worklet remain active with 32 finite, "
        "non-silent 128-frame stereo blocks during deletion; the dialog is 288x226 with 45px Cancel/Delete "
        "actions and the document has no horizontal overflow. The existing UI-14f44 compact preset regression "
        "passes after applying an 8px focus scroll margin."
    ),
    (
        "The 320x700 captures show the focused Cancel action in the named confirmation and, after confirmed "
        "delete, the empty library with focus returned to the preset name. Both were inspected, marked `-revied`, "
        "and removed through exact plan/apply: 54,090 B SHA256 "
        "ed362438fb8e909c2365d2b3ecf299bfe84bd4f08991cb4afc1b00eafd3a6ac6 and 53,413 B SHA256 "
        "188671cdd3509a41c608a8648ebdd80b832d807a6420c7685ead59a3d80b0e36. The exact empty output directory "
        "was separately planned and removed."
    ),
    (
        "The review added browser assertions and a compact focus scroll-margin rule. No effect DSP, audio callback "
        "work, effect state, audio buffer, memory use, conversion, or playback latency changed."
    ),
)
RECORD100 = make_record(
    NAME100,
    IMPLEMENTATION100,
    "Flagship compact empty-library local-preset save recovery review",
    "Review keyboard save recovery after the final browser-local preset is deleted; verify local saved feedback and record data while current audio remains unchanged.",
    STATUS100,
    (
        "make -s web-test-ui14f100-empty-library-save-review passes at 320x700. After the final record is "
        "deleted, trusted keyboard text entry names a new copy `After Delete`, Tab reaches Save, and Enter "
        "restores the selected library row and local success feedback. IndexedDB contains the copy with the "
        "same 8 dB gain as the empty-state document. Live gain, document JSON, source, and Worklet stay "
        "unchanged; 16 finite, non-silent 128-frame stereo blocks pass after saving, and the document has no "
        "horizontal overflow."
    ),
    (
        "The fresh 320x700 capture shows the focused 44px Save action, `Saved After Delete` status, selected "
        "library row, and local-only explanatory text without clipping or horizontal page overflow. It was "
        "inspected, marked `-revied`, and removed through exact plan/apply: 58,055 B SHA256 "
        "f9af22f95261e0a48fd44600a9c0d0b9522ee49fb6d4aeff05a7725d39a32130; the exact empty output directory "
        "was separately planned and removed."
    ),
    (
        "This checkpoint adds gated browser acceptance coverage only. It does not change production UI or DSP, "
        "effect state, memory use, audio buffers, conversions, or playback latency."
    ),
)

CURRENT = {
    "name": NAME100,
    "date": DATE,
    "category": RECORD100["category"],
    "status": STATUS100,
}


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines)
               if line.startswith("| Save, import/export and recover a preset |")]
    if len(matches) != 1:
        raise ValueError(f"expected one preset save/import/export row, found {len(matches)}")
    line = lines[matches[0]]
    if "UI-14f98" not in line or "UI-14f99" in line or "UI-14f100" in line:
        raise ValueError("preset-flow crosswalk is not at the expected pre-UI-14f99 state")
    ending = "\n" if line.endswith("\n") else ""
    body = line[:-1] if ending else line
    lines[matches[0]] = body.rstrip()[:-1].rstrip() + CROSSWALK_EVIDENCE + " |" + ending
    return "".join(lines)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    prior = [index for index, line in enumerate(lines)
             if line.startswith("- [x] 2026-12-30 21:42 (0:09) UI-14f98:")]
    if len(prior) != 1 or any(
        line.startswith("- [x]") and ("UI-14f99:" in line or "UI-14f100:" in line)
        for line in lines
    ):
        raise ValueError("implementation checklist is not at the expected UI-14f98 state")
    ending = "\n" if lines[prior[0]].endswith("\n") else ""
    lines[prior[0] + 1:prior[0] + 1] = [CHECKLIST_ITEM99 + ending, CHECKLIST_ITEM100 + ending]
    parents = [index for index, line in enumerate(lines) if line.startswith("- [ ] UI-14f ")]
    if len(parents) != 1:
        raise ValueError(f"expected one UI-14f parent item, found {len(parents)}")
    old = "Next: UI-14f99 continues the next unreviewed browser/WASM flow against the flagship crosswalk."
    new = (
        "UI-14f99 verifies compact saved-preset deletion, Cancel preservation, focus return, and confirmed "
        "removal while live audio stays unchanged. UI-14f100 verifies a keyboard save from the compact "
        "empty-library state, local success feedback, and unchanged live audio. Next: UI-14f101 continues "
        "the next unreviewed browser/WASM flow against the flagship crosswalk."
    )
    if old not in lines[parents[0]]:
        raise ValueError("UI-14f parent checklist does not point to UI-14f99")
    lines[parents[0]] = lines[parents[0]].replace(old, new)
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_HEAD or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("freshly fetched upstream main must match the UI-14f100 implementation")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (563, 331, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if state.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT or \
            state.get("latest_audit", {}).get("implementation_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("UI-14f98 implementation/checkpoint differs from expected source")
    if "UI-14f98" not in crosswalk_text or "UI-14f99" in crosswalk_text or "UI-14f100" in crosswalk_text:
        raise ValueError("preset crosswalk is not at the expected UI-14f98 state")
    if "UI-14f98:" not in implementation_text or any(
        line.startswith("- [x]") and ("UI-14f99" in line or "UI-14f100" in line)
        for line in implementation_text.splitlines()
    ):
        raise ValueError("implementation checklist is not at the expected UI-14f98 state")
    return state, state_text, crosswalk_text, implementation_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or not rows or rows[0].get("name") != PREVIOUS_NAME:
            raise ValueError(f"{key} is not headed by UI-14f98")
        rows.insert(0, copy.deepcopy(RECORD99))
        rows.insert(0, copy.deepcopy(RECORD100))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD100)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f99 verifies compact saved-preset deletion with a named Cancel-first dialog, 45px actions, "
        "focus return, unchanged source/Worklet/audio, and 32 finite non-silent blocks at 320x700. UI-14f100 "
        "saves a new local copy from the empty-library state and confirms its record/status while preserving "
        "the same 8 dB live state and source/Worklet with 16 finite non-silent blocks. Screenshots were inspected "
        "and removed through exact reviewed-scratch plans."
    )
    result["continuation_cursor"] = cursor
    return result


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD99)
    text = insert_record(text, "completed_checkpoints", RECORD100)
    text = insert_record(text, "active_goal_checkpoints", RECORD99)
    text = insert_record(text, "active_goal_checkpoints", RECORD100)
    for key in (
        "previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint", "latest_audit",
        "continuation_cursor", "updated",
    ):
        text = replace_top_level_value(text, key, expected[key])
    if json.loads(text) != expected:
        raise ValueError("serialized UI-14f99/f100 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD100:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f100")
    if state.get("previous_checkpoint_commit") != BASE_HEAD:
        raise ValueError("previous checkpoint commit does not match published UI-14f100 implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f101")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    expected_counts = {"completed_checkpoints": 565, "active_goal_checkpoints": 333}
    for key, count in expected_counts.items():
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or rows[:2] != [RECORD100, RECORD99]:
            raise ValueError(f"{key} does not contain the expected UI-14f99/f100 insertions")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    if CROSSWALK_EVIDENCE not in read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md"):
        raise ValueError("published crosswalk is missing UI-14f99/f100 evidence")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    if CHECKLIST_ITEM99 not in implementation_text or CHECKLIST_ITEM100 not in implementation_text:
        raise ValueError("published implementation checklist is missing UI-14f99/f100 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f99/f100 compact preset reviews verified on main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    if action == "test" and git("rev-parse", "HEAD") != BASE_HEAD:
        verify_published()
        print("Published UI-14f99/f100 closeout test is idempotent.")
        return
    base, base_text, crosswalk_text, implementation_text = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_text, expected)
    crosswalk = update_crosswalk(crosswalk_text)
    implementation = update_implementation(implementation_text)
    if action == "plan":
        print("UI-14f99/f100 closeout: completed 563 -> 565; active goal 331 -> 333; preserve 19 independent items.")
        print(f"Published implementation sources: {IMPLEMENTATION99} and {IMPLEMENTATION100}")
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
            raise ValueError("a source document changed outside the guarded UI-14f99/f100 plan")
        print("UI-14f99/f100 crosswalk, checklist, state round-trip, and 19-item queue checks pass.")
        return
    if current != published:
        if current == planned:
            print("UI-14f99/f100 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f99/f100 crosswalk, implementation checklist, and research checkpoint.")


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except (IndexError, ValueError) as error:
        print(f"UI-14f99/f100 checkpoint rejected: {error}", file=sys.stderr)
        raise SystemExit(2)
