#!/usr/bin/env python3
"""Record the published Fractal Multi-Delay Kill Dry checkpoint."""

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
DATE = "2026-12-16"
NAME = "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
EXPECTED_CURRENT = "Line 6 Stadium global LFO phase reset — Windows WASAPI route coverage"
IMPLEMENTATION_COMMIT = "54912c7c9d4fcd9d9533bbd5ec359ef1f8360036"
PREVIOUS_COMMIT = "2ee3c83164e8b353fc49c05d37f81df700b49794"
GUIDE_MIX_URL = (
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf#page=5"
)
GUIDE_DELAY_URL = (
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf#page=69"
)
DOWNLOADS_URL = "https://www.fractalaudio.com/fm9-downloads/"

TICK = chr(96)
APPLY_PENDING = (
    f"- [ ] Apply the source-qualified Kill Dry record to {TICK}research-state.json{TICK}, "
    "preserving the independent cursors and all 19 research queue items."
)
PUBLISH_PENDING = (
    f"- [ ] Commit/push the ledger update to verified {TICK}main{TICK} "
    "and confirm zero ahead/behind."
)

RECORD = {
    "name": NAME,
    "date": DATE,
    "device": (
        "Fractal FM9 family; exact FM9 Mark II Turbo applicability and installed "
        "firmware remain unknown."
    ),
    "feature": (
        "Project-authored Kill Dry direct-path control on existing Multi-Delay "
        "processor, Delay picker ID 72; no new processor or active-model entry."
    ),
    "category": "Delay",
    "picker_index": 72,
    "display_number": 73,
    "documented_controls": (
        "The November 2026 Fractal Audio Blocks Guide common Mix/Level page "
        "(PDF p. 5 / printed p. 4) defines Kill Dry as suppressing direct signal "
        "for parallel wet/dry routing. The Multi-Delay Mix page (PDF p. 69 / "
        "printed p. 68) lists Kill Dry On/Off but does not give its default or "
        "transition law. The FM9 Downloads page does not separately establish "
        "Mark II Turbo compatibility; installed firmware is unknown."
    ),
    "project_controls": (
        "The project adds a default-Off direct-path gain control with a "
        "project-authored 256-frame transition from unity to zero. Wet mix and "
        "delay history remain unchanged. It adds 24 B of state, no delay storage, "
        "fixed latency, callback allocation, picker row, or active-model member. "
        "In a serial chain, wet-only output can be silent between repeats or at "
        "Mix 0. This is not a Fractal default, control law, or sound/DSP parity claim."
    ),
    "verification": {
        "native": (
            "make -s test-multi-delay-kill-dry passes default-Off, dry suppression, "
            "wet-path preservation, transition, bounds, and allocation checks."
        ),
        "offline_cli": (
            "make -s test-multi-delay-cli-kill-dry passes the one-stage offline "
            "signal-path assertions."
        ),
        "browser_wasm": (
            "make -s web-test-multi-delay-kill-dry passes HeadlessChrome 151 "
            "Play/capture on local prerecorded 48 kHz stereo Guitar-TECHS DI "
            "across all six Multi-Delay topologies. Off dry pre-echo RMS is "
            "0.0275908, On is 0, and wet RMS is 0.0285182."
        ),
        "windows": (
            "make -s test-windows-multi-delay-kill-dry and make -s test-windows-host "
            "pass the focused route and all 9 host checks; physical endpoint playback "
            "remains untested."
        ),
        "mingw": "make -s windows-cross-build passes with no work pending.",
        "performance": (
            "Preliminary 48 kHz stereo/128-frame Ryzen 9 5950X Release profile, "
            "3,000 warm-up plus 20,000 measured callbacks per case: Off/On p50 "
            "0.1474/0.1481%, p95 0.1751/0.1774%, p99 0.3146/0.3083%, p99.9 "
            "0.5051/0.5423%, max 3.8806/3.8393% of the 2.6667 ms deadline. "
            "Paired p50/p95/p99 deltas are 0.0007/0.0023/0.1399 percentage points; "
            "0/20,000 misses and zero allocations per profile. Total state is "
            "1,553,256 B (+24 B). Host-load metadata was not captured, so repeat "
            "during a quiet controlled window."
        ),
        "audio_boundary": (
            "WASAPI decodes endpoint PCM once to the capture float ring, keeps the "
            "effect chain float32, and encodes once after the final effect. Browser "
            "AudioWorklet remains Float32. There is no per-effect ADC/DAC or PCM "
            "conversion."
        ),
        "documentation": (
            "brand/FRACTAL.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, "
            "LATENCY_AND_QUALITY.md, PROJECT_REQUIREMENTS.md, and "
            "IMPLEMENTATION_CHECKLIST.md document the exact scope and limits. "
            "make -s test-docs, make -s research-verify, JSON parsing, and "
            "git diff --check passed before implementation publication."
        ),
    },
    "remaining": [
        "Repeat callback timing during a controlled quiet host window.",
        "Manual listening and physical Windows endpoint playback.",
        "Exact FM9 Mark II Turbo applicability and installed firmware remain unknown.",
        "Full preset and scene switching remain incomplete; no claim of whole-preset gapless switching.",
        "Android/Linux live audio adapters and sustained target-device timing remain open.",
    ],
    "official_sources": [
        {
            "title": "Fractal Audio Systems Blocks Guide, common Mix/Level controls",
            "url": GUIDE_MIX_URL,
            "revision": (
                "November 2026 guide; PDF p. 5 / printed p. 4. Defines Kill Dry's "
                "direct-signal role for parallel wet/dry routing, without a default "
                "or transition law. Checked 2026-12-15."
            ),
        },
        {
            "title": "Fractal Audio Systems Blocks Guide, Multi-Delay Mix controls",
            "url": GUIDE_DELAY_URL,
            "revision": (
                "November 2026 guide; PDF p. 69 / printed p. 68. Lists Kill Dry "
                "On/Off, without documenting a default. Checked 2026-12-15."
            ),
        },
        {
            "title": "Fractal Audio FM9 downloads and firmware",
            "url": DOWNLOADS_URL,
            "revision": (
                "Checked 2026-12-15. Current page does not establish exact FM9 "
                "Mark II Turbo applicability or installed firmware."
            ),
        },
    ],
    "source_urls": [GUIDE_MIX_URL, GUIDE_DELAY_URL, DOWNLOADS_URL],
    "qualification": (
        "Kill Dry is a project-authored direct-path control on existing "
        "Multi-Delay ID 72. It adds no new model, and does not claim Fractal "
        "default, transition behavior, firmware applicability, DSP, or sound parity. "
        "Serial wet-only operation may be silent between repeats or at Mix 0."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Implementation/docs commit {IMPLEMENTATION_COMMIT} is published and "
        "verified on origin/main. Native, offline CLI, browser/WASM, Windows host, "
        "and MinGW checks pass; quiet-host timing and physical/manual checks remain."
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
        raise ValueError(f"expected verified primary branch main, found {branch}")
    if head != fetched or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize verified origin/main before ledger work")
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
        index for index, item in enumerate(records)
        if item.get("name") == record["name"] and item.get("date") == record["date"]
    ]
    if len(matches) > 1:
        raise ValueError(f"duplicate research record: {record['name']}")
    if matches:
        records[matches[0]] = copy.deepcopy(record)
    else:
        records.append(copy.deepcopy(record))


def build_updated_state(source: dict) -> dict:
    state = copy.deepcopy(source)
    current = state.get("current_checkpoint")
    if not isinstance(current, dict) or current.get("name") not in (EXPECTED_CURRENT, NAME):
        raise ValueError("current research checkpoint changed; inspect before applying")
    if not isinstance(state.get("next_research"), list) or len(state["next_research"]) != 19:
        raise ValueError("the independent 19-item general research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")

    if current.get("name") == NAME:
        previous = copy.deepcopy(state.get("previous_checkpoint", {}))
    else:
        previous = copy.deepcopy(state.get("latest_audit", {}))
    if previous.get("name") != EXPECTED_CURRENT:
        raise ValueError("latest prior audit changed; inspect before applying")
    if state.get("previous_checkpoint_commit") != PREVIOUS_COMMIT:
        raise ValueError("published prior-checkpoint commit pointer changed")

    upsert(state["completed_checkpoints"], previous)
    upsert(state["completed_checkpoints"], RECORD)
    upsert(state["active_goal_checkpoints"], RECORD)
    state["previous_checkpoint"] = previous
    state["previous_checkpoint_commit"] = PREVIOUS_COMMIT
    state["current_checkpoint"] = {
        key: RECORD[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    state["latest_audit"] = copy.deepcopy(RECORD)
    state["updated"] = DATE
    return state


def update_checklist_text(text: str, completed_at: str, elapsed: str) -> str:
    completed_line = (
        f"- [x] {completed_at} ({elapsed}) Applied the source-qualified Kill Dry "
        f"record to {TICK}research-state.json{TICK}, preserving both independent "
        "cursors and all 19 general research queue items."
    )
    if APPLY_PENDING in text:
        text = text.replace(APPLY_PENDING, completed_line, 1)
    elif completed_line not in text:
        raise ValueError("Kill Dry research-ledger checklist marker changed")
    if PUBLISH_PENDING not in text and not re.search(
        r"^- \[x\] \d{4}-\d{2}-\d{2} \d{2}:\d{2} \(0:\d{2}\) Published "
        r"Kill Dry ledger commit [0-9a-f]{40} to verified origin/main; "
        r"fresh fetch confirms zero ahead/behind\.$",
        text,
        re.MULTILINE,
    ):
        raise ValueError("Kill Dry ledger publication marker changed")
    return text


def published_checklist_text(
    text: str, commit: str, completed_at: str, elapsed: str
) -> str:
    replacement = (
        f"- [x] {completed_at} ({elapsed}) Published Kill Dry ledger commit "
        f"{commit} to verified origin/main; fresh fetch confirms zero ahead/behind."
    )
    if PUBLISH_PENDING in text:
        return text.replace(PUBLISH_PENDING, replacement, 1)
    if replacement in text:
        return text
    legacy = (
        f"- [x] Published Kill Dry ledger commit {commit} to verified origin/main; "
        "fresh fetch confirms zero ahead/behind."
    )
    if legacy in text:
        return text.replace(legacy, replacement, 1)
    raise ValueError("Kill Dry ledger publication checklist marker changed")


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
    source = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(source)
    text = update_checklist_text(
        CHECKLIST_PATH.read_text(encoding="utf-8"), "2026-12-16 00:00", "0:00"
    )
    print(f"published_implementation={IMPLEMENTATION_COMMIT}")
    print(f"HEAD={head}; fetched_main={fetched}")
    print(
        f"completed={len(source['completed_checkpoints'])}->"
        f"{len(updated['completed_checkpoints'])}; "
        f"active={len(source['active_goal_checkpoints'])}->"
        f"{len(updated['active_goal_checkpoints'])}"
    )
    print(
        "preserved next_research, continuation_cursor, and capability_audit_cursor="
        f"{updated['next_research'] == source['next_research'] and updated['continuation_cursor'] == source['continuation_cursor'] and updated['capability_audit_cursor'] == source['capability_audit_cursor']}"
    )
    print(f"checklist_bytes={len(text.encode('utf-8'))}; plan_only=true")


def apply(elapsed: str) -> None:
    head, fetched = require_published_implementation()
    source = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(source)
    if updated["next_research"] != source["next_research"]:
        raise ValueError("independent general research queue would change")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if updated[key] != source[key]:
            raise ValueError(f"independent cursor {key} would change")
    from datetime import datetime
    from zoneinfo import ZoneInfo

    completed_at = datetime.now(ZoneInfo("Asia/Singapore")).strftime("%Y-%m-%d %H:%M")
    checklist = update_checklist_text(
        CHECKLIST_PATH.read_text(encoding="utf-8"), completed_at, elapsed
    )
    write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
    write_atomic(CHECKLIST_PATH, checklist)
    print(
        f"Applied Kill Dry ledger; published implementation={IMPLEMENTATION_COMMIT}; "
        f"HEAD={head}; FETCH_HEAD={fetched}; "
        f"completed={len(updated['completed_checkpoints'])}; "
        f"active={len(updated['active_goal_checkpoints'])}; queued=19"
    )


def verify() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    records = [
        item for item in state.get("completed_checkpoints", [])
        if item.get("name") == NAME and item.get("date") == DATE
    ]
    active = [
        item for item in state.get("active_goal_checkpoints", [])
        if item.get("name") == NAME and item.get("date") == DATE
    ]
    if len(records) != 1 or len(active) != 1:
        raise ValueError("expected exactly one Kill Dry record in both ledgers")
    if records[0].get("implementation_commit") != IMPLEMENTATION_COMMIT:
        raise ValueError("Kill Dry record points at the wrong implementation commit")
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not name Kill Dry")
    if state.get("previous_checkpoint", {}).get("name") != EXPECTED_CURRENT:
        raise ValueError("previous_checkpoint does not retain the prior checkpoint")
    if state.get("previous_checkpoint_commit") != PREVIOUS_COMMIT:
        raise ValueError("prior checkpoint commit pointer changed")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent general research queue changed")
    checklist = CHECKLIST_PATH.read_text(encoding="utf-8")
    if APPLY_PENDING in checklist or PUBLISH_PENDING not in checklist:
        if APPLY_PENDING in checklist or not re.search(
            r"^- \[x\] \d{4}-\d{2}-\d{2} \d{2}:\d{2} \(0:\d{2}\) Published "
            r"Kill Dry ledger commit [0-9a-f]{40} to verified origin/main; "
            r"fresh fetch confirms zero ahead/behind\.$",
            checklist,
            re.MULTILINE,
        ):
            raise ValueError("Kill Dry checklist does not match ledger publication state")
    if not re.search(
        r"^- \[x\] \d{4}-\d{2}-\d{2} \d{2}:\d{2} \(0:\d{2}\) Applied the "
        r"source-qualified Kill Dry record to "
        + re.escape(TICK)
        + r"research-state\.json"
        + re.escape(TICK)
        + r", preserving both independent cursors and all 19 general research queue items\.$",
        checklist,
        re.MULTILINE,
    ):
        raise ValueError("completed Kill Dry ledger application line is missing")
    print(
        f"Verified Kill Dry ledger; completed={len(state['completed_checkpoints'])}; "
        f"active={len(state['active_goal_checkpoints'])}; queued=19"
    )


def record_published(commit: str, elapsed: str) -> None:
    head, fetched = require_published_implementation()
    if commit != head or commit != fetched:
        raise ValueError("ledger commit must equal freshly fetched origin/main")
    from datetime import datetime
    from zoneinfo import ZoneInfo

    completed_at = datetime.now(ZoneInfo("Asia/Singapore")).strftime("%Y-%m-%d %H:%M")
    text = CHECKLIST_PATH.read_text(encoding="utf-8")
    updated = published_checklist_text(text, commit, completed_at, elapsed)
    if updated != text:
        write_atomic(CHECKLIST_PATH, updated)
    print(f"Recorded published Kill Dry ledger commit {commit}; HEAD={head}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action", choices=("plan", "apply", "verify", "record-published", "test")
    )
    parser.add_argument("value", nargs="?")
    parser.add_argument("elapsed", nargs="?")
    args = parser.parse_args()
    if args.action == "plan":
        plan()
    elif args.action == "apply":
        apply(args.value or "0:00")
    elif args.action == "verify":
        verify()
    elif args.action == "record-published":
        if not args.value or not re.fullmatch(r"[0-9a-f]{40}", args.value):
            parser.error("record-published requires a full lowercase commit SHA")
        record_published(args.value, args.elapsed or "0:00")
    else:
        raise ValueError("use the dedicated unittest target for regression tests")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
