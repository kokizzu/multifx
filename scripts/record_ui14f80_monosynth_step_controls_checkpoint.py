#!/usr/bin/env python3
"""Record the Mono Guitar Synth step-bank and step-value keyboard review."""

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
BASE_COMMIT = "ee1f2aec07e9bfa8f038f07aa32f854dc40a9413"
PREVIOUS_CHECKPOINT_COMMIT = "15b3963b578e906c023594c6b5f18433451b82d4"
PREVIOUS_NAME = "Flagship active-chain Mono Synth Arp-to-Steps keyboard review — UI-14f79"
NAME = "Flagship active-chain Mono Synth step-bank and value keyboard review — UI-14f80"
NEXT_FEATURE = (
    "UI-14f81: review keyboard access to the Mono Guitar Synth 9–12 and 13–16 banks and a high step value at "
    "320x700 and 800x900 during local Guitar-TECHS playback; keep quiet-host checks, the previously rejected "
    "Pedal Range request, and native-device/manual gates closed."
)
STATUS = (
    "At 320x700 and 800x900, with eight active steps, trusted Chromium Tab moves from bank 1–4 to 5–8 and "
    "Enter selects the second bank. Tab reaches Step 5 and ArrowRight changes its shift from 0 to +1 semitone "
    "while local Guitar-TECHS playback remains active. Page tabs and step controls stay visible below sticky "
    "navigation, with no horizontal page overflow."
)
KEYBOARD_EVIDENCE = (
    " UI-14f80 verifies the next Mono Guitar Synth Steps keyboard route at 320x700 and 800x900 during local "
    "Guitar-TECHS Play. The fixture exposes eight active steps. Trusted Chromium Tab moves from bank 1–4 to "
    "bank 5–8 and Enter selects it; Tab then reaches Step 5 and ArrowRight changes the value from 0 to "
    "+1 semitone, updating its exact-value mirror. The Steps page tab, selected bank, focused control, and "
    "Step 5 row remain visible below the 63px sticky navigation; controls are 44px or taller and there is no "
    "horizontal page overflow. The local processed chain continues playing. Four reviewed captures were "
    "45,767 B / `SHA256 207fd4027154838cbee315be0edb48c3442d5c479538305a4d92d0159d1b28aa`, 82,510 B / "
    "`SHA256 faede4c2da23bebf1035b9fa180a2388f469d5c4bf7587f39afc3a0d4791636d`, 45,466 B / "
    "`SHA256 65b3b6eff9fbbf8459d5c1f2a7a35e20274a22ce244eeacc92e2a491ca47f6f8`, and 82,099 B / "
    "`SHA256 158eb94bb7e3f3412dea20a5eef8ca5ec0bc6d102b9377aa18a66d4de054f3b3`; each was inspected, "
    "marked `-revied`, and removed by exact reviewed-scratch plan/apply."
)
VISUAL_ITEM = (
    "- [x] 2026-12-30 14:14 (0:29) UI-14f80: `make -s web-test-ui14f80-monosynth-step-controls-review` passes "
    "at 320x700 and 800x900. With eight active steps, trusted Chromium Tab moves from bank 1–4 to 5–8, "
    "Enter selects the bank, Tab reaches Step 5, and ArrowRight changes its value from 0 to +1 semitone. "
    "The Steps tab, selected bank, focus, and Step 5 control stay visible below sticky navigation; the page "
    "has no horizontal overflow and local Guitar-TECHS Play remains active. Four fresh screenshots were "
    "inspected, marked `-revied`, and removed through exact plan/apply (45,767 B SHA256 "
    "`207fd4027154838cbee315be0edb48c3442d5c479538305a4d92d0159d1b28aa`; 82,510 B SHA256 "
    "`faede4c2da23bebf1035b9fa180a2388f469d5c4bf7587f39afc3a0d4791636d`; 45,466 B SHA256 "
    "`65b3b6eff9fbbf8459d5c1f2a7a35e20274a22ce244eeacc92e2a491ca47f6f8`; 82,099 B SHA256 "
    "`158eb94bb7e3f3412dea20a5eef8ca5ec0bc6d102b9377aa18a66d4de054f3b3`). `web-js-check`, artifact "
    "tests (3/3), reviewed-scratch tests (10/10), docs/research validation and `git diff --check` pass. "
    "Implementation commit and research closeout are verified on upstream `main` at 0/0; no DSP changed."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship active-chain Mono Synth step-bank and value keyboard review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md keyboard editing, page navigation, and local audio rows; UI-14f80 "
            "extends the published Arp-to-Steps keyboard path to the 5–8 bank and a semitone-value edit."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700 and 800x900 with muted browser output and the repository-local "
            "prerecorded Guitar-TECHS stereo DI through the browser audio path."
        ),
    },
    "feature": (
        "Review keyboard navigation from Mono Guitar Synth bank 1–4 to bank 5–8, then to Step 5, while editing "
        "one semitone and keeping local prerecorded guitar playback active."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f80-monosynth-step-controls-review` passes four HeadlessChrome runs: bank "
            "selection and Step 5 editing at 320x700 and 800x900. Trusted Tab and Enter select bank 5–8; a second "
            "trusted Tab reaches Step 5 and ArrowRight changes its value from 0 to +1. The exact-value mirror "
            "updates, visible focus remains, and the processed local Guitar-TECHS chain stays in Playing state."
        ),
        "visual_review": (
            "The final four captures were visually inspected after scrolling the Steps container so the full "
            "Voice/Track/Arp/Steps page row is visible. At 320x700 the page tab is y=70.5..114.5 and the Step 5 "
            "control is y=301.5..362.5 (61px); at 800x900 the page tab is y=71.3..115.3 and the Step 5 control "
            "is y=313.3..403.3 (90px). Both clear sticky navigation at y=63. Document widths are 320px and "
            "785px respectively. Hashes, sizes, and exact cleanup are recorded in the crosswalk."
        ),
        "resources": (
            "No production UI, DSP, effect algorithm, memory layout, callback work, or fixed latency changed. "
            "Browser self-test whole-chain callback samples varied between roughly 1.95% and 4.62% average; one "
            "Step 5 phone sample reported a 375% peak callback. These coarse browser timing samples are not "
            "attributable to this editor action or Mono Synth incremental DSP and do not establish target-device "
            "deadline behavior; quiet-host and device gates remain open."
        ),
        "repository_checks": (
            "The four-view browser review and `web-js-check` pass. Review-artifact tests pass 3/3, "
            "reviewed-scratch tests 10/10, `test-docs`, `research-verify`, JSON validation, and `git diff --check` "
            "pass. No screenshot or video is tracked."
        ),
        "publication": (
            "The step-bank/value browser review target and harness are published in the implementation commit; "
            "this crosswalk and research closeout is a following primary-branch commit."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Native physical-keyboard and OS screen-reader speech, human listening, and physical-device timing remain manual or gated.",
    ],
    "qualification": (
        "This is browser keyboard and responsive-layout evidence for the project-authored Mono Guitar Synth "
        "editor. It does not claim hardware/UI parity, physical keyboard or screen-reader acceptance, human "
        "listening, or target-device DSP performance."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship active-chain Mono Synth step-bank and value keyboard review",
    "status": STATUS,
}


def append_row(text: str, prefix: str, evidence: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one crosswalk row beginning {prefix!r}, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f80" in line:
        raise ValueError("crosswalk row already contains UI-14f80")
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
    previous = [index for index, line in enumerate(lines) if line.startswith("- [x] 2026-12-30 13:44 (0:08) UI-14f79:")]
    if len(previous) != 1 or any("UI-14f80" in line for line in lines):
        raise ValueError(f"expected one completed UI-14f79 item and no UI-14f80 item; found {len(previous)}")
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
        raise ValueError("fetch and synchronize the published UI-14f80 implementation checkpoint first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (544, 312, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if "UI-14f79" not in crosswalk_text or "UI-14f80" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f79 state")
    if "UI-14f80" in implementation_text:
        raise ValueError("published implementation checklist already contains UI-14f80")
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
        " UI-14f80 reviews bank 1–4 to 5–8 keyboard activation and a Step 5 semitone edit during local playback "
        "at compact phone and tablet widths."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f80")
    if state.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f79")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not remain on browser flow review")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 545), ("active_goal_checkpoints", 313)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f80 insertion")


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
        raise ValueError("published crosswalk or implementation checklist is missing UI-14f80 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f80 Mono Synth bank/value keyboard review verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    if action == "test" and git("rev-parse", "HEAD") != BASE_COMMIT:
        verify_published()
        print("Published UI-14f80 closeout test is idempotent.")
        return
    base, base_text, base_crosswalk, base_implementation = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_text, expected)
    crosswalk = update_crosswalk(base_crosswalk)
    implementation = update_implementation(base_implementation)
    if action == "plan":
        print("UI-14f80 closeout: completed 544 -> 545; active goal 312 -> 313; preserve 19 independent items.")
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
            mismatches = [
                name
                for name, actual, before, after in zip(
                    ("research-state.json", "FLAGSHIP_EFFECT_COMPARISON.md", "IMPLEMENTATION_CHECKLIST.md"),
                    current,
                    published,
                    planned,
                )
                if actual not in (before, after)
            ]
            state_keys = [
                key for key, value in expected.items()
                if json.loads(current[0]).get(key) != value
            ]
            actual_state = json.loads(current[0])
            record_mismatches = []
            for container, record in (
                ("latest_audit", actual_state.get("latest_audit")),
                ("completed_checkpoints[0]", (actual_state.get("completed_checkpoints") or [None])[0]),
                ("active_goal_checkpoints[0]", (actual_state.get("active_goal_checkpoints") or [None])[0]),
            ):
                if isinstance(record, dict):
                    fields = [key for key, value in RECORD.items() if record.get(key) != value]
                    if fields:
                        record_mismatches.append(container + ": " + ", ".join(fields))
                    if isinstance(record.get("verification"), dict):
                        nested = [
                            key for key, value in RECORD["verification"].items()
                            if record["verification"].get(key) != value
                        ]
                        if nested:
                            record_mismatches.append(container + ".verification: " + ", ".join(nested))
            detail = "research-state keys: " + ", ".join(state_keys) if state_keys else ""
            if record_mismatches:
                detail += ("; " if detail else "") + "record fields: " + "; ".join(record_mismatches)
            raise ValueError(
                "source documents changed outside the guarded UI-14f80 plan: " + ", ".join(mismatches) +
                (" (" + detail + ")" if detail else "")
            )
        print("UI-14f80 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current != published:
        if current == planned:
            print("UI-14f80 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f80 crosswalk, checklist, and research checkpoint.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f80_monosynth_step_controls_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
