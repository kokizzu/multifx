#!/usr/bin/env python3
"""Plan and record the published EQF-17 Filter LFO waveform checkpoint."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CHECKLIST_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-15"
BASE_COMMIT = "f14fb5c847015b4f862135b369426cb5cd5cdce1"
EXPECTED_CURRENT = (
    "Fender Tone Master Pro Large Hall Dispersion — project-authored "
    "Hall Reverb mapping"
)
CHECKPOINT_NAME = "Fractal FM9-family Filter LFO waveform families — Stereo Filter ID 96"
NEXT_FEATURE = (
    "Audit and implement project-authored hold-to-mute for the existing "
    "HeadRush Prime-inspired Drum Machine at picker ID 127. Current support "
    "docs and the accessible Prime v5.0.0 guide support a hold action that "
    "temporarily silences Drum Machine output; release timing, Count-In, Fill, "
    "pattern-transition, and v5.2 guide-body behavior remain unverified. "
    "Preserve all independent queues and device/model cursors."
)

OLD_DOC_ROW = (
    "- [ ] Update Fractal brand, flagship comparison, Effects Matrix, latency "
    "report, EQF-17, and source/performance ledger without claiming vendor "
    "waveform equations, DSP, or sound parity."
)
NEW_DOC_ROW = (
    "- [x] Publish source-qualified Fractal brand, flagship comparison, "
    "Effects Matrix, latency report, and EQF-17 checklist updates in "
    f"`{BASE_COMMIT[:8]}`; `make -s test-docs` passes (326 requirements / "
    "353 rows), with no vendor waveform equations, DSP, or sound parity "
    "claimed."
)
OLD_VALIDATE_ROW = (
    "- [ ] Validate documentation, research ledger, picker count, JSON, and "
    "whitespace; commit the tested implementation/docs, push to verified "
    "`origin/main`, and verify zero ahead/behind."
)
STATE_PENDING_ROW = (
    "- [ ] Update `research-state.json` for EQF-17 after the implementation "
    "and documentation commits are published; preserve all 19 independent "
    "research items and every unrelated cursor."
)
VERIFY_PENDING_ROW = (
    "- [ ] Verify the ledger, picker count, JSON, and whitespace; commit/push "
    "the ledger update to verified `origin/main` and confirm zero "
    "ahead/behind."
)
NEW_VALIDATE_ROWS = f"{STATE_PENDING_ROW}\n{VERIFY_PENDING_ROW}"
STATE_COMPLETE_ROW = (
    "- [x] Record EQF-17 in `research-state.json`; the ledger validates "
    "259 completed / 136 active / 19 queued, and preserves the independent "
    "queue plus the capability-audit cursor."
)
VERIFY_COMPLETE_ROW = (
    "- [x] Verify EQF-17 with 5/5 checkpoint regression tests, "
    "`make -s verify-fractal-filter-waveforms-checkpoint`, "
    "`make -s research-verify` (259 / 19), `make -s test-docs` "
    "(326 / 353), `make -s inspect-effect-picker` (162 rows), `jq empty "
    "research-state.json`, and `git diff --check`."
)
PUBLICATION_PENDING_ROW = (
    "- [ ] Publish the validated research ledger/checklist update to verified "
    "`origin/main`; fetch and confirm zero ahead/behind."
)
PUBLICATION_COMPLETE_PREFIX = (
    "- [x] Publish EQF-17 research ledger/checklist commit "
)

SOURCE_URLS = [
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf#page=46",
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf#page=112",
    "https://www.fractalaudio.com/fm9-downloads/",
]


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def check_base_commit(require_head_equal: bool) -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    fetched = git("rev-parse", "FETCH_HEAD")
    if require_head_equal and (head != BASE_COMMIT or fetched != BASE_COMMIT):
        raise ValueError(
            f"publish {BASE_COMMIT} and fetch origin/main before applying "
            f"the ledger (HEAD={head}, FETCH_HEAD={fetched})"
        )
    if not require_head_equal:
        subprocess.run(
            ["git", "merge-base", "--is-ancestor", BASE_COMMIT, fetched],
            cwd=ROOT,
            check=True,
        )


def upsert(records: list[dict], record: dict) -> None:
    matches = [
        index for index, item in enumerate(records)
        if item.get("name") == record["name"] and item.get("date") == record["date"]
    ]
    if len(matches) > 1:
        raise ValueError(f"duplicate checkpoint record: {record['name']}")
    if matches:
        records[matches[0]] = copy.deepcopy(record)
    else:
        records.append(copy.deepcopy(record))


def make_record() -> dict:
    return {
        "name": CHECKPOINT_NAME,
        "date": DATE,
        "device": (
            "Fractal FM9 family; the November 2026 Blocks Guide names FM9, "
            "but the current Downloads page describes the linked guide as "
            "Axe-Fx III/FM3 material and lists firmware v12.0 for FM9 "
            "Original/Turbo without separately naming Mark II Turbo. Exact "
            "Mark II Turbo applicability and installed firmware remain unknown."
        ),
        "feature": (
            "Project-authored Log, Exponential, Trapezoid, and Astable Filter "
            "LFO shapes at existing Stereo Filter picker ID 96; no picker or "
            "active-model-count change."
        ),
        "category": "Filters & wah",
        "picker_index": 96,
        "display_number": 97,
        "documented_controls": (
            "The November 2026 Blocks Guide, printed p. 45 / PDF p. 46, "
            "describes Filter LFO Type, Rate, Duty, Tempo, Quantize, Frequency, "
            "and Mod Freq and says the LFO applies to standard Filter types, "
            "All-Pass, and Ladder Filter. Its shared waveform chart, printed "
            "p. 111 / PDF p. 112, lists Log, Exponential, Trapezoid, and "
            "Astable. Astable has its own Beta instead of Duty; the guide gives "
            "qualitative shape descriptions but no numeric Beta bounds/default "
            "or equations."
        ),
        "project_controls": (
            "The existing Stereo Filter ID 96 exposes project-authored Log, "
            "descending Exponential, Trapezoid, and Astable shapes. Astable "
            "Beta is 0–1, default 0; the project LFO remains Off by default and "
            "Sine remains the default shape. Beta 0 is triangle-like; Beta 1 "
            "uses quarter-cycle holds around a smooth rise. No picker row is "
            "added. Project curves, bounds, and defaults are not reverse-"
            "engineered Fractal behavior."
        ),
        "implementation_commits": [
            "f3271f42f9909a02571353f480770514bd032daa",
            "5a51411d8f43542eac0565104c4f1785adf3cc2e",
            "039d2f72ed6dd5557582c734791c0ab21d87c9e5",
            BASE_COMMIT,
        ],
        "implementation_commit": BASE_COMMIT,
        "verification": {
            "native": (
                "make -s test-stereo-filter passes 1/1 focused CTest with "
                "finite/bounded deterministic shape checks, Astable Beta "
                "endpoint behavior, stable memory, and zero process allocations; "
                "the public-header rebuild compiled 305 native targets."
            ),
            "browser_wasm": (
                "make -s web-test-stereo-filter passes HeadlessChrome 151 "
                "local Guitar-TECHS stereo DI Play/capture at 48 kHz / 48,000 "
                "frames with the 39-value WASM path. Log, Exponential, "
                "Trapezoid, Astable Beta 0, and Beta 0-vs-1 capture RMS "
                "differences from their comparisons are 2.4093, 3.2228, "
                "3.5109, 2.6320, and 3.2787."
            ),
            "windows": (
                "make -s test-windows-stereo-filter-random-lfo passes 1/1 "
                "CTest. Log/Exponential/Trapezoid/Astable shared-core RMS "
                "error is zero; stable state is 39,272 B with zero callback "
                "allocations. Physical Windows playback remains manual."
            ),
            "mingw": (
                "make -s windows-cross-build completes all 125 MinGW targets, "
                "including the live host and focused test; this is compile "
                "coverage, not physical Windows playback."
            ),
            "resources": (
                "One preliminary AMD Ryzen 9 5950X Release run at 48 kHz "
                "stereo/128 frames (2.6667 ms budget), 3,000 warm-ups, and "
                "20,000 measured callbacks/profile. Whole-effect callback-time "
                "budget shares: p50 0.1763–0.1815%, p95 0.2711–0.4208%, "
                "p99 0.3128–0.4755%, p99.9 0.5306–1.1884%, max "
                "2.2670–6.4104%. Profiles: Sine 0.1785/0.4208/0.4755/"
                "1.1884/5.0495%; Log 0.1815/0.2850/0.3199/0.5790/4.5571%; "
                "Exponential 0.1763/0.2903/0.3184/0.5625/5.1305%; Trapezoid "
                "0.1767/0.2955/0.3221/0.6038/6.4104%; Astable Beta 0 "
                "0.1770/0.2711/0.3128/0.5306/2.2670%; Beta 1 "
                "0.1785/0.3131/0.3252/0.5989/5.7212% (p50/p95/p99/p99.9/max). "
                "Host load was 22.01/18.03/14.32; six timed loops total 0.6570 "
                "s, excluding warm-up/sorting/build/startup. All profiles had "
                "0/20,000 callback-budget misses, zero allocations, and 39,272 "
                "B fixed state (+8 B versus the prior 39,264 B state). High "
                "load and overlapping tails do not establish incremental cost; "
                "these are desktop whole-effect shares, not Fractal DSP-meter "
                "values or target-device guarantees."
            ),
            "documentation": (
                "make -s test-docs passes 326 source requirements / 353 "
                "tracked rows. Source-qualified brand, flagship comparison, "
                "Effects Matrix, latency report, and checklist updates are in "
                f"{BASE_COMMIT[:8]}; git diff --check passes."
            ),
        },
        "remaining": [
            "Repeat the six-profile benchmark during a controlled low-load window; the available run was under high host load and does not establish incremental shape cost.",
            "Human listening and physical FM9 comparison remain manual.",
            "Exact FM9 Mark II Turbo applicability and installed firmware remain unknown.",
            "Physical Windows playback and sustained Android/Linux/Windows target-device timing remain manual.",
        ],
        "official_sources": [
            {
                "title": "Fractal Audio Systems Blocks Guide, Filter LFO",
                "url": SOURCE_URLS[0],
                "revision": (
                    "November 2026; printed p. 45 / PDF p. 46; checked "
                    "2026-12-15."
                ),
            },
            {
                "title": "Fractal Audio Systems Blocks Guide, shared LFO waveform chart",
                "url": SOURCE_URLS[1],
                "revision": (
                    "November 2026; printed p. 111 / PDF p. 112; checked "
                    "2026-12-15."
                ),
            },
            {
                "title": "FM9 Downloads and firmware compatibility",
                "url": SOURCE_URLS[2],
                "revision": (
                    "Checked 2026-12-15; linked guide described as Axe-Fx III/"
                    "FM3; v12.0 lists FM9 Original/Turbo without separately "
                    "naming Mark II Turbo; installed firmware unknown."
                ),
            },
        ],
        "source_urls": SOURCE_URLS,
        "qualification": (
            "Project-authored curves at existing Stereo Filter ID 96, not a "
            "new model or Fractal setting/equation/DSP/sound match. Preserve "
            "the source, high-load benchmark, and exact-model/firmware limits."
        ),
        "status": (
            f"Native, browser/WASM, focused Windows, 125-target MinGW, "
            f"benchmark, and documentation work is published through {BASE_COMMIT} "
            "on upstream main. Research-state validation is recorded in this "
            "checkpoint; low-load benchmark repetition and physical/model/"
            "firmware checks remain open."
        ),
    }


def updated_state(state: dict, implementation_commit: str) -> dict:
    result = copy.deepcopy(state)
    current = result.get("current_checkpoint")
    if not isinstance(current, dict):
        raise ValueError("current_checkpoint must remain an object")
    if current.get("name") == CHECKPOINT_NAME:
        record = make_record()
        if result.get("latest_audit") != record:
            raise ValueError("an EQF-17 ledger record exists but differs from this checkpoint")
        if record["implementation_commit"] != implementation_commit:
            raise ValueError("implementation commit differs from the recorded EQF-17 commit")
        return result
    if current.get("name") != EXPECTED_CURRENT:
        raise ValueError(
            f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed"
        )
    if result.get("latest_audit", {}).get("name") != EXPECTED_CURRENT:
        raise ValueError("latest_audit and current_checkpoint do not agree")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(result.get(key), list):
            raise ValueError(f"{key} must remain a list")
    queue = result.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    if not isinstance(result.get("continuation_cursor"), dict):
        raise ValueError("continuation_cursor must remain an object")
    if not isinstance(result.get("capability_audit_cursor"), dict):
        raise ValueError("capability_audit_cursor is missing or changed")

    previous = copy.deepcopy(result["latest_audit"])
    match = re.search(r"\b([0-9a-f]{40})\b", previous.get("status", ""))
    if not match:
        raise ValueError("previous checkpoint status has no published commit SHA")
    previous_commit = match.group(1)
    record = make_record()
    record["implementation_commit"] = implementation_commit
    record["status"] = record["status"].replace(BASE_COMMIT, implementation_commit)
    upsert(result["completed_checkpoints"], previous)
    upsert(result["completed_checkpoints"], record)
    upsert(result["active_goal_checkpoints"], record)
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = previous_commit
    result["current_checkpoint"] = {
        key: record[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = copy.deepcopy(record)
    result["updated"] = DATE

    cursor = result["continuation_cursor"]
    cursor["next_device"] = "HeadRush Prime"
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] = (
        f"EQF-17 implementation and documentation through {implementation_commit} "
        "are published on upstream main. Continue with Prime Drum Machine Mute; "
        "the accessible v5.0.0 guide and current support article describe a hold "
        "action, while v5.2 guide-body behavior and release/interactions remain "
        "uncertain. Preserve the independent 19-item research queue and every "
        "other cursor."
    )
    return result


def write_atomic(path: Path, text: str) -> None:
    mode = stat.S_IMODE(path.stat().st_mode)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as handle:
        temporary = Path(handle.name)
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(temporary, mode)
    os.replace(temporary, path)


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count == 0 and new in text:
        return text
    if count != 1:
        raise ValueError(f"expected one {label} checklist marker, found {count}")
    return text.replace(old, new, 1)


def plan() -> None:
    check_base_commit(require_head_equal=True)
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = updated_state(state, BASE_COMMIT)
    checklist = CHECKLIST_PATH.read_text(encoding="utf-8")
    replace_once(checklist, OLD_DOC_ROW, NEW_DOC_ROW, "published-docs")
    replace_once(checklist, OLD_VALIDATE_ROW, NEW_VALIDATE_ROWS, "research-state")
    print(f"base commit: {BASE_COMMIT} (published and fetched on main)")
    print(f"current checkpoint: {state['current_checkpoint']['name']}")
    print(f"next checkpoint: {updated['current_checkpoint']['name']}")
    print(
        "counts: completed "
        f"{len(state['completed_checkpoints'])} -> "
        f"{len(updated['completed_checkpoints'])}; active "
        f"{len(state['active_goal_checkpoints'])} -> "
        f"{len(updated['active_goal_checkpoints'])}; independent queue "
        f"remains {len(updated['next_research'])}"
    )
    print("preserved: capability_audit_cursor and all 19 next_research entries")
    print(f"next feature: {NEXT_FEATURE}")


def apply_state() -> None:
    check_base_commit(require_head_equal=True)
    if git("status", "--porcelain", "--", "research-state.json", "IMPLEMENTATION_CHECKLIST.md"):
        raise ValueError("research-state.json or IMPLEMENTATION_CHECKLIST.md has local edits")
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = updated_state(state, BASE_COMMIT)
    checklist = CHECKLIST_PATH.read_text(encoding="utf-8")
    checklist = replace_once(checklist, OLD_DOC_ROW, NEW_DOC_ROW, "published-docs")
    checklist = replace_once(
        checklist, OLD_VALIDATE_ROW, NEW_VALIDATE_ROWS, "research-state"
    )
    if updated != state:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
    if checklist != CHECKLIST_PATH.read_text(encoding="utf-8"):
        write_atomic(CHECKLIST_PATH, checklist)
    print(
        f"Applied EQF-17 ledger: completed={len(updated['completed_checkpoints'])}, "
        f"active={len(updated['active_goal_checkpoints'])}, "
        f"queued={len(updated['next_research'])}"
    )


def verify_state() -> None:
    check_base_commit(require_head_equal=False)
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    matches = [
        item for item in state.get("completed_checkpoints", [])
        if item.get("name") == CHECKPOINT_NAME and item.get("date") == DATE
    ]
    if len(matches) != 1 or state.get("latest_audit") != matches[0]:
        raise ValueError("expected one matching current EQF-17 checkpoint")
    if state.get("current_checkpoint", {}).get("name") != CHECKPOINT_NAME:
        raise ValueError("EQF-17 is not the current checkpoint")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("next flagship cursor does not point to Prime Mute")
    if state.get("latest_audit", {}).get("implementation_commit") != BASE_COMMIT:
        raise ValueError("implementation commit pointer is not the published benchmark/docs commit")
    checklist = CHECKLIST_PATH.read_text(encoding="utf-8")
    pending = NEW_VALIDATE_ROWS in checklist
    validated = (
        STATE_COMPLETE_ROW in checklist
        and VERIFY_COMPLETE_ROW in checklist
        and (
            PUBLICATION_PENDING_ROW in checklist
            or PUBLICATION_COMPLETE_PREFIX in checklist
        )
    )
    if NEW_DOC_ROW not in checklist or not (pending or validated):
        raise ValueError("EQF-17 checklist markers are missing")
    if OLD_DOC_ROW in checklist or OLD_VALIDATE_ROW in checklist:
        raise ValueError("stale EQF-17 checklist markers remain")
    record = matches[0]
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", BASE_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
    )
    print(
        f"Verified EQF-17 commit {record['implementation_commit']}; "
        f"completed={len(state['completed_checkpoints'])}, "
        f"active={len(state['active_goal_checkpoints'])}, "
        f"queued={len(state['next_research'])}"
    )


def main() -> None:
    actions = {"plan": plan, "apply-state": apply_state, "verify-state": verify_state}
    if len(sys.argv) != 2 or sys.argv[1] not in actions:
        raise SystemExit(f"usage: {Path(__file__).name} {'|'.join(actions)}")
    try:
        actions[sys.argv[1]]()
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error


if __name__ == "__main__":
    main()
