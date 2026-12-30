#!/usr/bin/env python3
"""Record the active-chain Mono Synth Track-to-Arp keyboard review."""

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
BASE_COMMIT = "98e5d4874a435afa571f7208e9b1ecff44aaa61d"
PREVIOUS_CHECKPOINT_COMMIT = "fc81be3b3d0fa40f4b97128649bb3ca4f397d1d8"
PREVIOUS_NAME = "Flagship active-chain Mono Synth Voice-to-Track keyboard review — UI-14f77"
NAME = "Flagship active-chain Mono Synth Track-to-Arp keyboard review — UI-14f78"
NEXT_FEATURE = (
    "UI-14c: review the Mono Guitar Synth Arp enable and Steps-page keyboard flow during local Guitar-TECHS "
    "playback; keep quiet-host checks, the previously rejected Pedal Range request, and native-device/manual "
    "gates closed."
)
STATUS = (
    "At 320x700 and 800x900, trusted Chromium Tab moves from Mono Guitar Synth Track to Arp and Enter selects "
    "Arp while local Guitar-TECHS playback remains active. The Arp enable remains off, focused controls stay "
    "visible below sticky navigation, and the page has no horizontal overflow."
)
KEYBOARD_EVIDENCE = (
    " UI-14f78 verifies keyboard navigation from Mono Guitar Synth Track to Arp at 320x700 and 800x900 with "
    "local Guitar-TECHS Play active. Trusted Chromium Tab moves visible focus to Arp and Enter selects that "
    "page. The fixture sets the optional arpeggiator Off before Play; navigating does not enable it. Both views "
    "keep the 44px page tab and 44px Arp control below the 63px sticky navigation and inside the viewport, with "
    "no horizontal page overflow. Post-capture checks confirm Track is hidden, Arp is visible and selected, "
    "keyboard focus remains visible, and playback still reports Playing processed chain. The two reviewed "
    "captures were 55,573 B (SHA256 "
    "`3671c1f69917c9be891185f95cf76de65a6e35a8a65dd486c26f8d9e39d291ee`) and 88,710 B (SHA256 "
    "`c879c0e066fd24d643b57008138d2d233b679b3f47f5c09091626af989adaa37`); both were marked `-revied` and "
    "removed through exact reviewed-scratch plan/apply."
)
VISUAL_ITEM = (
    "- [x] 2026-12-30 13:35 (0:08) UI-14f78: `make -s web-test-ui14f78-monosynth-arp-keyboard-review` passes "
    "at 320x700 and 800x900 using local Guitar-TECHS Play. The fixture explicitly turns the optional Arp off "
    "before playback; trusted Chromium Tab moves from Track to Arp and Enter selects it without enabling Arp. "
    "The 44px tab and Arp control remain below sticky navigation and in the viewport, focus is visible, and the "
    "page has no horizontal overflow. Successful screenshots were inspected, marked `-revied`, and removed by "
    "exact reviewed-scratch plan/apply (55,573 B, SHA256 "
    "`3671c1f69917c9be891185f95cf76de65a6e35a8a65dd486c26f8d9e39d291ee`; 88,710 B, SHA256 "
    "`c879c0e066fd24d643b57008138d2d233b679b3f47f5c09091626af989adaa37`). The first run found the existing "
    "browser self-test left Arp on; the review now normalizes it off before Play and passes. `web-js-check`, "
    "artifact tests (3/3), scratch tests (10/10), docs/research validation and `git diff --check` pass. "
    "Implementation commit `98e5d4874a435afa571f7208e9b1ecff44aaa61d` is verified on upstream `main` at 0/0; "
    "no DSP changed."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship active-chain Mono Synth Track-to-Arp keyboard review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md keyboard editing, page navigation, and local audio rows; UI-14f78 "
            "adds a distinct active-chain Mono Guitar Synth Track-to-Arp keyboard interaction."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700 and 800x900 with muted browser output and the repository-local "
            "prerecorded Guitar-TECHS stereo DI through the browser audio path."
        ),
    },
    "feature": (
        "Review keyboard navigation from the active-chain Mono Guitar Synth Track page to its optional Arp page "
        "during normal local prerecorded guitar playback without enabling the arpeggiator."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f78-monosynth-arp-keyboard-review` passes at 320x700 and 800x900. The "
            "existing `test-rig-monosynth` browser regression passes first. The focused review normalizes the "
            "optional arpeggiator to Off, starts normal Play, sends a trusted Tab from Track to Arp and Enter to "
            "activate it. Post-capture checks confirm Arp remains Off, the Arp page is visible and selected, "
            "Track is hidden, keyboard focus is visible, and audio status remains Playing processed chain."
        ),
        "visual_review": (
            "At 320x700, the selected 44px Arp tab is at y=327.5 and the 44px off control is at y=383.5..427.5; "
            "both clear the 63px sticky navigation and the document width is 320px. At 800x900, the selected "
            "44px tab is at y=428.3, the 44px off control is at y=484.3..528.3, and the document width is 785px. "
            "The 55,573 B and 88,710 B captures were inspected, marked `-revied`, and removed through exact "
            "reviewed-scratch plan/apply; hashes are recorded in the crosswalk."
        ),
        "resources": (
            "No effect, algorithm, memory layout, callback work, or fixed latency changed. The existing browser "
            "self-test reports coarse whole-callback host/browser samples of 3.71% average / 37.5% peak at "
            "320x700 and 3.13% average / 37.5% peak at 800x900; these are not Mono Synth-specific incremental "
            "DSP attribution or a target-device estimate."
        ),
        "repository_checks": (
            "The focused two-viewport browser review, `web-js-check`, review-artifact tests (3/3), reviewed-scratch "
            "tests (10/10), `test-docs`, `research-verify`, JSON validation, and `git diff --check` pass. No "
            "screenshot or video is tracked."
        ),
        "publication": (
            "The keyboard navigation review target and harness are published in "
            "`98e5d4874a435afa571f7208e9b1ecff44aaa61d`; this crosswalk and research closeout is a following "
            "primary-branch commit."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Native physical-keyboard and OS screen-reader speech, human listening, and physical-device timing remain manual or gated.",
    ],
    "qualification": (
        "This is a browser keyboard and layout review of the project-authored Mono Guitar Synth editor. It does "
        "not claim hardware/UI parity, physical keyboard or screen-reader acceptance, human listening, or "
        "target-device DSP performance."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship active-chain Mono Synth Track-to-Arp keyboard review",
    "status": STATUS,
}


def append_row(text: str, prefix: str, evidence: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one crosswalk row beginning {prefix!r}, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f78" in line:
        raise ValueError("crosswalk row already contains UI-14f78")
    ending = "\n" if line.endswith("\n") else ""
    body = (line[:-1] if ending else line).rstrip()
    if not body.endswith("|"):
        raise ValueError("crosswalk row does not end with a Markdown table separator")
    lines[index] = body[:-1].rstrip() + " " + evidence + " |" + ending
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    return append_row(text, "| Keyboard editing of numeric parameters |", KEYBOARD_EVIDENCE)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    previous = [index for index, line in enumerate(lines) if line.startswith("- [x] 2026-12-30 13:23 (0:13) UI-14f77:")]
    if len(previous) != 1 or any("UI-14f78" in line for line in lines):
        raise ValueError(f"expected one completed UI-14f77 item and no UI-14f78 item; found {len(previous)}")
    ending = "\n" if lines[previous[0]].endswith("\n") else ""
    lines.insert(previous[0] + 1, VISUAL_ITEM + ending)
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")) or head != BASE_COMMIT:
        raise ValueError("fetch and synchronize the published UI-14f78 implementation checkpoint first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (542, 310, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if "UI-14f77" not in crosswalk_text or "UI-14f78" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f77 state")
    if "UI-14f78" in implementation_text:
        raise ValueError("published implementation checklist already contains UI-14f78")
    return state, state_text, crosswalk_text, implementation_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        result[key].insert(0, copy.deepcopy(RECORD))
    if len(result["next_research"]) != 19:
        raise ValueError("independent research queue changed")
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = PREVIOUS_CHECKPOINT_COMMIT
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f78 verifies real Chromium Tab and Enter navigation from the Track page to Arp during local "
        "guitar playback at compact phone and tablet widths while preserving the disabled Arp state."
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
        raise ValueError("serialized checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f78")
    if state.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f77")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not remain on browser flow review")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 543), ("active_goal_checkpoints", 311)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f78 insertion")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    crosswalk = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    if KEYBOARD_EVIDENCE not in crosswalk or VISUAL_ITEM not in implementation:
        raise ValueError("published crosswalk or implementation checklist is missing UI-14f78 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f78 Track-to-Arp keyboard review verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    base, base_text, base_crosswalk, base_implementation = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_text, expected)
    crosswalk = update_crosswalk(base_crosswalk)
    implementation = update_implementation(base_implementation)
    if action == "plan":
        print("UI-14f78 closeout: completed 542 -> 543; active goal 310 -> 311; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    current = (
        STATE_PATH.read_text(encoding="utf-8"),
        CROSSWALK_PATH.read_text(encoding="utf-8"),
        IMPLEMENTATION_PATH.read_text(encoding="utf-8"),
    )
    planned = (state_text, crosswalk, implementation)
    published = (base_text, base_crosswalk, base_implementation)
    if action == "test":
        verify_state(expected)
        if current not in (published, planned):
            raise ValueError("a source document changed outside the guarded UI-14f78 plan")
        print("UI-14f78 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current != published:
        if current == planned:
            print("UI-14f78 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f78 crosswalk, checklist, and research checkpoint atomically per file.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f78_monosynth_arp_keyboard_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
