#!/usr/bin/env python3
"""Record the published Fractal Multi-Delay Echo Drive research checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CHECKLIST_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-15"
NAME = "Fractal FM9-family Multi-Delay Drive stage — project-authored Echo Drive"
EXPECTED_CURRENT = (
    "Fender Tone Master Pro Large Room Room Size — project-authored Room Reverb mapping"
)
IMPLEMENTATION_COMMIT = "1b003b4c5ead27c8ecf1c15621937f1d09401451"
PREVIOUS_COMMIT = "39aeef435ddfaadf8af97fe6b805a5c649be20ef"
GUIDE_URL = (
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf#page=63"
)
DOWNLOADS_URL = "https://www.fractalaudio.com/fm9-downloads/"

PENDING_LINE = (
    "- [ ] Publish the implementation and documentation commit, then update "
    "and publish the research-state record with its verified commit ID."
)
APPLIED_LINES = (
    f"- [x] Published implementation/docs commit `{IMPLEMENTATION_COMMIT}` on "
    "verified origin/main; a fresh fetch confirms zero ahead/behind.\n"
    f"- [x] Applied the source-qualified Echo Drive record to research-state.json "
    f"with implementation commit `{IMPLEMENTATION_COMMIT}`; preserved the 19-item "
    "research queue and independent cursor.\n"
    "- [ ] Commit and push this research-state/checklist ledger update to verified "
    "main, then record its commit SHA."
)
LEDGER_PENDING_LINE = (
    "- [ ] Commit and push this research-state/checklist ledger update to verified "
    "main, then record its commit SHA."
)
BENCHMARK_PREFIX = "- [ ] Repeat the callback benchmark during a quiet host window;"
BENCHMARK_CURRENT_NOTE = (
    "Latest quiet-host check at 2026-12-15 15:14 SGT found load 9.39/8.62/7.87, "
    "with a migration-title job, OBS, Hakuneko, ClickHouse, Firefox, and other "
    "active processes competing for CPU; defer timing until a quiet window."
)

RECORD = {
    "name": NAME,
    "date": DATE,
    "device": (
        "Fractal FM9 family; exact FM9 Mark II Turbo applicability and installed "
        "firmware remain unknown."
    ),
    "feature": (
        "Project-authored wet-only Echo Drive added to the existing Multi-Delay "
        "processor at Delay picker ID 72; no new processor or active-model entry."
    ),
    "category": "Delay",
    "picker_index": 72,
    "display_number": 73,
    "documented_controls": (
        "The November 2026 Fractal Audio Blocks Guide's Quad-Tap signal-flow "
        "diagram (PDF p. 63 / printed p. 62) shows Drive after Input Gain, "
        "Envelope, and summing, and before EQ, Diffusion, and the Delay Line. "
        "It does not publish a numeric range/default, transfer curve, DSP cost, "
        "latency, or establish that every Multitap type has Drive. The current "
        "FM9 Downloads page lists v12.0 for FM9 Original/Turbo without separately "
        "naming Mark II Turbo; exact applicability and installed firmware are unknown."
    ),
    "project_controls": (
        "Project-authored soft clipping runs only on the audible wet return after "
        "feedback history is written. It defaults Off with stored 6 dB and a "
        "project-only 0–24 dB amount; enable/amount changes ramp over 256 frames. "
        "Dry audio and stored repeats are unchanged. The project placement and "
        "bounded rational curve differ from the guide diagram. It adds 32 B of "
        "scalar state, no delay storage, fixed latency, or processing allocation; "
        "no picker row or active-model membership changes. No Fractal controls, "
        "topology, DSP, latency, or sound parity is claimed."
    ),
    "verification": {
        "native": (
            "make -s test-multi-delay passes dry/history preservation, bounds, "
            "finite allocation-free processing, and the 256-frame control ramp."
        ),
        "offline_cli": (
            "make -s test-multi-delay-cli passes one-stage offline rendering, "
            "unchanged dry samples, audible repeat difference, and rejection "
            "above the project 24 dB maximum."
        ),
        "browser_wasm": (
            "make -s web-test-multi-delay-echo-drive passes HeadlessChrome 151 "
            "Play/capture using local prerecorded Guitar-TECHS DI across all six "
            "Multi-Delay topologies."
        ),
        "windows": (
            "make -s test-windows-multi-delay-echo-drive passes 1/1 focused "
            "WASAPI callback/parser checks with finite output and zero callback "
            "allocations. Physical Windows endpoint playback remains untested."
        ),
        "mingw": (
            "make -s windows-cross-build compiled 131/131 MinGW targets, including "
            "the Windows host and tests; recorded elapsed time was 73 seconds."
        ),
        "performance": (
            "One preliminary AMD Ryzen 9 5950X Release run at 48 kHz stereo, "
            "128 frames (2.6667 ms deadline), 3,000 warm-up and 20,000 measured "
            "callbacks/profile: p95 budget share was 0.2490% Off and 0.2734% On "
            "at 6 dB; paired p95 delta 0.0229 percentage points; 0/20,000 observed "
            "deadline misses and zero process allocations. Total Multi-Delay state "
            "is 1,553,232 B (+32 B). Host load was not captured, so this single run "
            "does not establish stable incremental CPU cost. A quiet-host repeat remains open."
        ),
        "switch_continuity": (
            "The Echo Drive parameter ramp is covered natively. Shared browser and "
            "Windows continuity tests verify representative effect on/off changes "
            "without silence or AudioWorklet restart; they do not prove whole-preset "
            "or scene switching."
        ),
        "documentation": (
            "The exact-model comparison, Effects Matrix, latency report, and "
            "implementation checklist record source qualifications, measurements, "
            "and remaining work. make -s test-docs passed before publication."
        ),
    },
    "remaining": [
        "Repeat callback measurements during a quiet host window; the recorded run is preliminary.",
        "Human listening and physical Windows endpoint playback remain manual.",
        "Exact FM9 Mark II Turbo applicability and installed firmware remain unknown.",
        "Gap-free whole-preset and scene switching is not implemented; the current app has no complete preset/scene load path.",
        "Android/Linux live audio adapters and sustained target-device timing remain open.",
    ],
    "official_sources": [
        {
            "title": "Fractal Audio Systems Blocks Guide, Quad-Tap signal-flow diagram",
            "url": GUIDE_URL,
            "revision": (
                "November 2026 guide; PDF p. 63 / printed p. 62. Drive is shown "
                "before EQ, Diffusion, and the Delay Line; no numeric Drive setting "
                "or universal Multitap availability is stated. Checked 2026-12-15."
            ),
        },
        {
            "title": "Fractal Audio FM9 downloads and firmware",
            "url": DOWNLOADS_URL,
            "revision": (
                "Checked 2026-12-15; current page lists v12.0 for FM9 Original/Turbo "
                "without separately naming Mark II Turbo. Installed firmware is unknown."
            ),
        },
    ],
    "source_urls": [GUIDE_URL, DOWNLOADS_URL],
    "qualification": (
        "This is a project-authored control on existing Multi-Delay ID 72, not a "
        "Fractal setting or DSP/sound match. Preserve the guide's missing range, "
        "curve, DSP, latency, and topology details, plus exact-model firmware "
        "uncertainty and the remaining whole-preset switching work."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Implementation/docs commit {IMPLEMENTATION_COMMIT} is published and "
        "verified on origin/main. Native, offline CLI, browser/WASM, Windows "
        "callback, MinGW, and documentation checks pass; quiet-host timing, "
        "listening, and hardware/firmware checks remain open."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_implementation() -> tuple[str, str]:
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    head = git("rev-parse", "HEAD")
    fetched = git("rev-parse", "FETCH_HEAD")
    if branch != "main":
        raise ValueError(f"expected primary branch main, found {branch}")
    if head != fetched:
        raise ValueError(f"fetch required before ledger update: HEAD={head}, FETCH_HEAD={fetched}")
    if head != git("rev-parse", "origin/main"):
        raise ValueError("origin/main does not match the freshly fetched main")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return head, fetched


def upsert(records: list[dict], record: dict) -> None:
    matches = [
        i for i, item in enumerate(records)
        if item.get("name") == record["name"] and item.get("date") == record["date"]
    ]
    if len(matches) > 1:
        raise ValueError(f"duplicate checkpoint record: {record['name']}")
    if matches:
        records[matches[0]] = copy.deepcopy(record)
    else:
        records.append(copy.deepcopy(record))


def build_updated_state(source: dict) -> dict:
    state = copy.deepcopy(source)
    current = state.get("current_checkpoint")
    if not isinstance(current, dict) or current.get("name") not in (EXPECTED_CURRENT, NAME):
        raise ValueError("research-state current checkpoint changed; inspect before applying")
    queue = state.get("next_research")
    cursor = state.get("continuation_cursor")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item general research queue changed")
    if not isinstance(cursor, dict):
        raise ValueError("continuation_cursor must remain an object")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")

    if current.get("name") == NAME:
        previous = copy.deepcopy(state.get("previous_checkpoint", {}))
        previous_commit = state.get("previous_checkpoint_commit", "")
    else:
        previous = copy.deepcopy(state.get("latest_audit", {}))
        if previous.get("name") != EXPECTED_CURRENT:
            raise ValueError("latest_audit does not match the expected previous checkpoint")
        previous_commit = state.get("previous_checkpoint_commit", "")
    if previous.get("name") != EXPECTED_CURRENT or previous_commit != PREVIOUS_COMMIT:
        raise ValueError("previous published checkpoint pointer changed; inspect before applying")

    upsert(state["completed_checkpoints"], previous)
    upsert(state["completed_checkpoints"], RECORD)
    upsert(state["active_goal_checkpoints"], RECORD)
    state["previous_checkpoint"] = previous
    state["previous_checkpoint_commit"] = previous_commit
    state["current_checkpoint"] = {
        key: RECORD[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    state["latest_audit"] = copy.deepcopy(RECORD)
    state["updated"] = DATE
    return state


def update_checklist_text(text: str) -> str:
    benchmark_matches = [
        i for i, line in enumerate(text.splitlines()) if line.startswith(BENCHMARK_PREFIX)
    ]
    if len(benchmark_matches) != 1:
        raise ValueError("Echo Drive quiet-host benchmark checklist item changed")
    if BENCHMARK_CURRENT_NOTE not in text:
        lines = text.splitlines()
        index = benchmark_matches[0]
        lines[index] = f"{lines[index]} {BENCHMARK_CURRENT_NOTE}"
        text = "\n".join(lines) + ("\n" if text.endswith("\n") else "")
    if PENDING_LINE in text:
        return text.replace(PENDING_LINE, APPLIED_LINES, 1)
    if APPLIED_LINES in text:
        return text
    raise ValueError("Echo Drive ledger checklist marker changed; inspect before applying")


def published_checklist_text(text: str, commit: str) -> str:
    replacement = (
        f"- [x] Published Echo Drive research-state/checklist ledger commit `{commit}` "
        "to verified origin/main; a fresh fetch confirms zero ahead/behind."
    )
    if LEDGER_PENDING_LINE in text:
        return text.replace(LEDGER_PENDING_LINE, replacement, 1)
    if replacement in text:
        return text
    raise ValueError("ledger publication checklist marker changed")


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


def plan() -> None:
    head, fetched = require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    checklist = update_checklist_text(CHECKLIST_PATH.read_text(encoding="utf-8"))
    cursor_preserved = updated["continuation_cursor"] == state["continuation_cursor"]
    queue_preserved = updated["next_research"] == state["next_research"]
    print(f"implementation={IMPLEMENTATION_COMMIT}; fetched_main={fetched}; HEAD={head}")
    print(f"checkpoint={NAME}")
    print(f"completed={len(state['completed_checkpoints'])}->{len(updated['completed_checkpoints'])}")
    print(f"active={len(state['active_goal_checkpoints'])}->{len(updated['active_goal_checkpoints'])}")
    print(f"queue_preserved={queue_preserved}; continuation_cursor_preserved={cursor_preserved}")
    print(f"checklist_bytes={len(checklist.encode('utf-8'))}; plan_only=true")


def apply() -> None:
    head, fetched = require_published_implementation()
    original_state_text = STATE_PATH.read_text(encoding="utf-8")
    state = json.loads(original_state_text)
    updated = build_updated_state(state)
    if updated["next_research"] != state["next_research"]:
        raise ValueError("independent general research queue would change")
    if updated["continuation_cursor"] != state["continuation_cursor"]:
        raise ValueError("continuation cursor would change")
    checklist = update_checklist_text(CHECKLIST_PATH.read_text(encoding="utf-8"))
    write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
    write_atomic(CHECKLIST_PATH, checklist)
    print(
        f"Applied Echo Drive ledger at {IMPLEMENTATION_COMMIT}; fetched_main={fetched}; "
        f"HEAD={head}; completed={len(updated['completed_checkpoints'])}; "
        f"active={len(updated['active_goal_checkpoints'])}; queued=19"
    )


def verify() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    matches = [
        item for item in state.get("completed_checkpoints", [])
        if item.get("name") == NAME and item.get("date") == DATE
    ]
    active = [
        item for item in state.get("active_goal_checkpoints", [])
        if item.get("name") == NAME and item.get("date") == DATE
    ]
    if len(matches) != 1 or len(active) != 1:
        raise ValueError("expected one Echo Drive record in completed and active ledgers")
    if matches[0].get("implementation_commit") != IMPLEMENTATION_COMMIT:
        raise ValueError("Echo Drive record points to the wrong implementation commit")
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not name Echo Drive")
    if state.get("previous_checkpoint", {}).get("name") != EXPECTED_CURRENT:
        raise ValueError("previous_checkpoint does not preserve the prior Room Size checkpoint")
    if state.get("previous_checkpoint_commit") != PREVIOUS_COMMIT:
        raise ValueError("previous checkpoint commit pointer changed")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent 19-item research queue changed")
    checklist = CHECKLIST_PATH.read_text(encoding="utf-8")
    applied_lines = APPLIED_LINES.splitlines()
    publication_pending = LEDGER_PENDING_LINE in checklist
    publication_recorded = re.search(
        r"^- \[x\] Published Echo Drive research-state/checklist ledger commit `"
        r"[0-9a-f]{40}` to verified origin/main; a fresh fetch confirms zero ahead/behind\.$",
        checklist,
        re.MULTILINE,
    ) is not None
    if not all(line in checklist for line in applied_lines[:2]) or not (
        publication_pending or publication_recorded
    ):
        raise ValueError("implementation checklist ledger/publication markers are missing")
    print(
        f"Verified Echo Drive ledger {IMPLEMENTATION_COMMIT}; "
        f"completed={len(state['completed_checkpoints'])}; "
        f"active={len(state['active_goal_checkpoints'])}; queued=19"
    )


def record_published(commit: str) -> None:
    head, fetched = require_published_implementation()
    if commit != head or commit != fetched:
        raise ValueError("ledger commit must equal freshly fetched origin/main before recording")
    text = CHECKLIST_PATH.read_text(encoding="utf-8")
    updated = published_checklist_text(text, commit)
    if updated == text:
        print(f"ledger publication already recorded: {commit}")
        return
    write_atomic(CHECKLIST_PATH, updated)
    print(f"Recorded published Echo Drive ledger commit {commit}; local HEAD={head}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify", "record-published"))
    parser.add_argument("commit", nargs="?")
    args = parser.parse_args()
    if args.action == "plan":
        plan()
    elif args.action == "apply":
        apply()
    elif args.action == "verify":
        verify()
    else:
        if not args.commit or not re.fullmatch(r"[0-9a-f]{40}", args.commit):
            parser.error("record-published requires a full lowercase commit SHA")
        record_published(args.commit)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
