#!/usr/bin/env python3
"""Record the Fractal Pitch tracking/detector source gap and next cursor."""

from __future__ import annotations

import argparse
import copy
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-14"
NAME = "Fractal FM9-family Chromatic Pitch Tracking/Detector Source — documented gap"
EXPECTED_CURRENT = "Fractal FM9-family Chromatic Pitch Bypass Mode — Pitch ID 112"
EXPECTED_CURSOR = (
    "Audit the November 2026 Blocks Guide's Chromatic Pitch Tracking and Detector "
    "Source roles against exact FM9 product and firmware documentation. Keep NOTES "
    "versus CHORDS tracking separate from polyphonic synthesis, and Block In versus "
    "physical Input 1–4 routing. Implement only a bounded project choice supported "
    "by sources; otherwise record the gap and continue to another eligible source-"
    "backed flagship feature. Preserve picker membership, the Mark II Turbo/installed-"
    "firmware uncertainty, and the independent research, expression-volume, footswitch-"
    "display, capability-audit, and XR1 cursors."
)
NEXT_DEVICE = "Fender Tone Master Pro — Large Hall High/Low EQ"
NEXT_FEATURE = (
    "Audit Fender Tone Master Pro Large Hall High EQ and Low EQ against the "
    "inspectable v1.1.100 / Rev. A Model Guide and current firmware history. The "
    "current Guide H PDF is 252,466,827 bytes and cannot be inspected by the document "
    "reader; keep that revision and installed-firmware uncertainty explicit. If no "
    "newer source is readable, implement the documented frequency-shaping roles as "
    "project-authored wet-only EQ on existing Hall Reverb ID 29, with neutral defaults "
    "and measured CPU, memory, latency, and allocation behavior. Preserve picker counts."
)

BLOCKS_GUIDE_PITCH = (
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf#page=78"
)
BLOCKS_GUIDE_INPUTS = (
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf#page=7"
)
FM9_DOWNLOADS = "https://www.fractalaudio.com/fm9-downloads/"

BRAND_MARKER = "**Tracking and Detector Source recheck (2026-12-14):**"
BRAND_TEXT = """**Tracking and Detector Source recheck (2026-12-14):** The November 2026 Blocks Guide, printed p. 77 / PDF p. 78, says Chromatic Pitch types can optimize for single NOTES or CHORDS, but publishes no detector algorithm, mode default, quality, or latency. Its separate **Tracking** splice-length control is for Whammy and Virtual Capo. Detector Source is Block In or Input 1/2/3/4; Block In analyzes the Pitch block input and can include effect tails and Pitch feedback, while a numbered input is an independent physical-input tap unaffected by other preset effects. The Input/Output page, printed p. 5 / PDF p. 6, maps each numbered Input block to its corresponding physical input. Detune and Crystal do not use Detector Source.

The current FM9 Downloads page, checked 2026-12-14, still describes the linked guide as Axe-Fx III/FM3 material and lists firmware v12.0 (2026-07-07) for FM9 Original/Turbo without separately naming Mark II Turbo; its linked FM9 Owner's Manual is v3.x dated 2022-08-17. Installed firmware and Mark II Turbo applicability remain unknown. Code review confirms Pitch ID 112 performs fixed shifts without input-note tracking and does not receive an independently selectable physical Input 1–4 detector bus. No selector or NOTES/CHORDS control is added: without the underlying tracker and input routing, either would misrepresent behavior. This remains an explicit implementation gap, not a negative feature claim.

Sources: [November 2026 Blocks Guide, Detector Source and Pitch Tracking, printed p. 77 / PDF p. 78](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=78); [Input/Output page, printed p. 5 / PDF p. 6](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=7); [FM9 Downloads and firmware, checked 2026-12-14](https://www.fractalaudio.com/fm9-downloads/)."""

COMPARISON_MARKER = "- [x] **2026-12-14 Tracking/Detector Source recheck:**"
COMPARISON_LINE = (
    COMPARISON_MARKER
    + " The November 2026 Guide (printed p. 77 / PDF p. 78) confirms NOTES/CHORDS "
    "is a Chromatic Pitch tracking optimization but publishes no algorithm, mode "
    "default, quality, or latency. Its separate splice-length Tracking control is "
    "for Whammy and Virtual Capo. Detector Source distinguishes Block In (which can "
    "include effect tails and Pitch feedback) from physical Input 1/2/3/4; the Input/"
    "Output page (printed p. 5 / PDF p. 6) maps those numbered inputs to their physical "
    "inputs. The current FM9 Downloads page still lists v12.0 for Original/Turbo and "
    "describes the linked guide as Axe-Fx III/FM3; exact Mark II Turbo applicability "
    "and installed firmware remain unknown. Project ID 112 has no input-note tracker "
    "or selectable four-input detector route, so no cosmetic controls were added. "
    "[Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf#page=78) · [Input/Output page](https://www.fractalaudio.com/"
    "downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=7) · "
    "[FM9 downloads](https://www.fractalaudio.com/fm9-downloads/)"
)

CHECKLIST_MARKER = "- [x] 2026-12-14 rechecked Fractal FM9 Pitch Tracking and Detector Source:"
CHECKLIST_LINE = (
    CHECKLIST_MARKER
    + " the November 2026 Blocks Guide confirms NOTES/CHORDS is limited to "
    "Chromatic types and separates it from the Whammy/Virtual Capo splice-length "
    "Tracking control. Detector Source is Block In or a numbered physical Input 1–4; "
    "the Input/Output page maps each Input block to its corresponding physical input. "
    "The current FM9 Downloads page still lists v12.0 for Original/Turbo and describes "
    "the linked guide as Axe-Fx III/FM3. Code review confirms fixed-shift Pitch ID 112 "
    "has no note detector or selectable four-input bus, so adding UI alone would be "
    "misleading. No DSP change; preserve this source gap and continue to the next "
    "eligible source-backed effect. Exact Mark II Turbo applicability and installed "
    "firmware remain unknown."
)


def git(*arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments], cwd=ROOT, text=True, capture_output=True, check=True
    ).stdout.strip()


def ensure_preconditions() -> dict[str, Any]:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if state.get("current_checkpoint", {}).get("name") != EXPECTED_CURRENT:
        raise ValueError("current research checkpoint changed; reread before applying")
    cursor = state.get("continuation_cursor", {})
    if cursor.get("next_feature") != EXPECTED_CURSOR:
        raise ValueError("continuation cursor changed; preserve and review it")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")
    return state


def insert_after_prefix(text: str, prefix: str, marker: str, insertion: str,
                        path: str) -> str:
    lines = text.splitlines()
    hits = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(hits) != 1:
        raise ValueError(f"{path}: expected one anchor beginning {prefix!r}")
    existing = [index for index, line in enumerate(lines) if line.startswith(marker)]
    if existing:
        if len(existing) != 1 or lines[existing[0]] != insertion:
            raise ValueError(f"{path}: recheck marker exists with different content")
        return text
    lines.insert(hits[0] + 1, insertion)
    return "\n".join(lines) + "\n"


def document_updates() -> dict[str, str]:
    brand_path = ROOT / "brand/FRACTAL.md"
    brand = brand_path.read_text(encoding="utf-8")
    if BRAND_MARKER in brand:
        if BRAND_TEXT not in brand:
            raise ValueError("brand/FRACTAL.md recheck content changed")
        before, after = brand.split(BRAND_TEXT, 1)
        brand = before.rstrip("\n") + "\n\n" + BRAND_TEXT + "\n\n" + after.lstrip("\n")
    else:
        anchor = "\nThe Blocks Guide documents these controls for the FM9 family"
        if brand.count(anchor) != 1:
            raise ValueError("brand/FRACTAL.md source-audit insertion point changed")
        brand = brand.replace(anchor, "\n" + BRAND_TEXT + "\n" + anchor, 1)

    comparison_path = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
    comparison = insert_after_prefix(
        comparison_path.read_text(encoding="utf-8"),
        "- [x] **Detector Source / Formant / Pitch Mix source audit:**",
        COMPARISON_MARKER,
        COMPARISON_LINE,
        "FLAGSHIP_EFFECT_COMPARISON.md",
    )

    checklist_path = ROOT / "IMPLEMENTATION_CHECKLIST.md"
    checklist = insert_after_prefix(
        checklist_path.read_text(encoding="utf-8"),
        "- [x] 2026-12-06 audit the additional FM9-family Pitch controls:",
        CHECKLIST_MARKER,
        CHECKLIST_LINE,
        "IMPLEMENTATION_CHECKLIST.md",
    )
    return {
        "brand/FRACTAL.md": brand,
        "FLAGSHIP_EFFECT_COMPARISON.md": comparison,
        "IMPLEMENTATION_CHECKLIST.md": checklist,
    }


def write_atomic(path: Path, contents: str) -> None:
    mode = path.stat().st_mode & 0o777
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(contents)
        temporary_path = Path(temporary.name)
    os.chmod(temporary_path, mode)
    os.replace(temporary_path, path)


def apply_docs() -> None:
    ensure_preconditions()
    for relative, planned in document_updates().items():
        path = ROOT / relative
        current = path.read_text(encoding="utf-8")
        if current != planned:
            write_atomic(path, planned)
            print(f"updated {relative}")
        else:
            print(f"unchanged {relative}")


def verify_docs() -> None:
    ensure_preconditions()
    for relative, planned in document_updates().items():
        if (ROOT / relative).read_text(encoding="utf-8") != planned:
            raise ValueError(f"{relative} differs from the planned source-gap record")
    print("Verified Fractal Pitch tracking/detector source gap and exact-model caveats.")


def upsert(records: list[dict[str, Any]], checkpoint: dict[str, Any]) -> None:
    for index, record in enumerate(records):
        if record.get("name") == checkpoint["name"]:
            records[index] = copy.deepcopy(checkpoint)
            return
    records.append(copy.deepcopy(checkpoint))


def make_record(documentation_commit: str) -> dict[str, Any]:
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            "Fractal FM9-family Pitch block. The November 2026 Blocks Guide cover "
            "names FM9, while the live FM9 Downloads page describes the linked guide "
            "as Axe-Fx III/FM3 and lists v12.0 for Original/Turbo, not Mark II Turbo "
            "separately. The linked FM9 Owner's Manual is v3.x dated 2022-08-17. "
            "Exact Mark II Turbo applicability and installed firmware remain unknown."
        ),
        "feature": (
            "Recheck Chromatic Pitch Tracking and Detector Source roles, record the "
            "project implementation gap, and preserve the existing fixed-shift row."
        ),
        "category": "Pitch",
        "picker_index": 112,
        "display_number": 113,
        "documented_controls": (
            "The Guide (printed p. 77 / PDF p. 78) says Chromatic types can optimize "
            "tracking for single NOTES or CHORDS but gives no detector algorithm, "
            "numeric mode default, quality, or latency. Its distinct Tracking splice-"
            "length parameter is for Whammy and Virtual Capo. Detector Source is Block "
            "In or physical Input 1/2/3/4; Block In can track Pitch-block input tails "
            "and feedback, whereas the numbered input tap is unaffected by preceding "
            "preset effects. The Input/Output page (printed p. 5 / PDF p. 6) maps each "
            "numbered Input block to its corresponding physical input. Detune and "
            "Crystal do not use Detector Source."
        ),
        "project_controls": (
            "No new control is exposed. Pitch ID 112 is fixed-shift processing without "
            "an input-note tracker or independently selectable physical Input 1–4 "
            "detector bus. A NOTES/CHORDS toggle or physical-source selector would be "
            "cosmetic without a separately designed tracker and host routing."
        ),
        "verification": {
            "source": (
                "Rechecked the official November 2026 Blocks Guide printed pp. 5 and "
                "76–77 (PDF pp. 6 and 77–78) and the live FM9 Downloads page on "
                "2026-12-14. The page lists firmware v12.0 dated 2026-07-07 for "
                "Original/Turbo, without separately naming Mark II Turbo."
            ),
            "project": (
                "Read-only code review of FractalChromaticPitch, PolyPitchShifter, "
                "the two existing monophonic trackers, and current effect/audio routes "
                "confirmed no NOTES/CHORDS mode or selectable four-physical-input "
                "detector route for Pitch ID 112. No source code or picker membership changed."
            ),
            "documentation": (
                "brand/FRACTAL.md, FLAGSHIP_EFFECT_COMPARISON.md, and "
                "IMPLEMENTATION_CHECKLIST.md record the source recheck and gap. "
                "The documentation-only audit is published in "
                f"{documentation_commit}. make -s test-docs, make -s research-verify, "
                "jq empty research-state.json, and git diff --check validate the record."
            ),
            "resources": (
                "No DSP implementation was added; CPU, memory, allocation, and latency "
                "are unchanged. Do not report this documentation checkpoint as an "
                "implemented tracking or detector feature."
            ),
        },
        "remaining": [
            "Fractal's NOTES/CHORDS detector algorithm, numeric defaults, tracking quality, latency, DSP use, and exact mode behavior remain unpublished in the checked guide.",
            "The project has no Chromatic Pitch input-note tracker or independent physical Input 1–4 detector bus; any future implementation needs a real tracker and host-routing design.",
            "The FM9 guide/download metadata conflict remains, firmware v12.0 does not separately name Mark II Turbo, and installed hardware firmware is unknown.",
            "Human listening, hardware comparison, and target-device timing remain manual; no Fractal tracking, detector, DSP, or sound parity is claimed.",
        ],
        "official_sources": [
            {
                "title": "Fractal Audio Systems Blocks Guide",
                "url": BLOCKS_GUIDE_PITCH,
                "revision": (
                    "November 2026; printed p. 77 / PDF p. 78 for tracking/detector "
                    "roles; printed p. 5 / PDF p. 6 for numbered Input blocks; checked "
                    "2026-12-14."
                ),
            },
            {
                "title": "FM9 Downloads and firmware",
                "url": FM9_DOWNLOADS,
                "revision": (
                    "Live page checked 2026-12-14; linked guide described as covering "
                    "Axe-Fx III/FM3; firmware v12.0 dated 2026-07-07 is listed for "
                    "FM9 Original/Turbo, not Mark II Turbo separately."
                ),
            },
        ],
        "source_urls": [BLOCKS_GUIDE_PITCH, BLOCKS_GUIDE_INPUTS, FM9_DOWNLOADS],
        "official_source": {
            "urls": [BLOCKS_GUIDE_PITCH, BLOCKS_GUIDE_INPUTS, FM9_DOWNLOADS]
        },
        "qualification": (
            "The existing documentation already records the source roles; this dated "
            "recheck confirms them and makes the physical-input distinction explicit. "
            "NOTES/CHORDS is not polyphonic synthesis. The guide does not specify an "
            "algorithm, quality, defaults, DSP, or latency. Physical Input 1–4 is not "
            "the project's single pre-effect audio sample. Do not infer exact Mark II "
            "Turbo applicability or installed firmware."
        ),
        "documentation_commit": documentation_commit,
        "status": (
            "Published source-gap audit "
            f"{documentation_commit}. The documentation is complete for the available "
            "evidence; no project selector/tracker is implemented. Continue at "
            "Fender Tone Master Pro Large Hall High/Low EQ."
        ),
    }


def updated_state(state: dict[str, Any], documentation_commit: str) -> dict[str, Any]:
    current = state.get("current_checkpoint")
    cursor = state.get("continuation_cursor")
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError("expected the published Fractal Pitch Bypass checkpoint")
    if not isinstance(cursor, dict) or cursor.get("next_feature") != EXPECTED_CURSOR:
        raise ValueError("flagship continuation cursor changed; preserve and review it")
    if not re.fullmatch(r"[0-9a-f]{40}", documentation_commit):
        raise ValueError("documentation commit must be a full 40-character SHA")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(state.get("latest_audit", {}))
    record = make_record(documentation_commit)
    upsert(result["completed_checkpoints"], record)
    upsert(result["active_goal_checkpoints"], record)
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = documentation_commit
    result["latest_audit"] = copy.deepcopy(record)
    result["current_checkpoint"] = {
        "name": NAME,
        "date": DATE,
        "category": "Pitch",
        "picker_index": 112,
        "display_number": 113,
        "status": record["status"],
    }
    result["continuation_cursor"]["next_device"] = NEXT_DEVICE
    result["continuation_cursor"]["next_feature"] = NEXT_FEATURE
    result["continuation_cursor"]["qualification"] = (
        f"{NAME} source recheck and documented implementation gap were recorded "
        f"in {documentation_commit}. The guide lacks the NOTES/CHORDS algorithm, "
        "quality, defaults, and latency; the project has no input-note tracker or "
        "selectable physical Input 1–4 bus for Pitch ID 112. Next verify Fender's "
        "Large Hall High/Low EQ with exact-model sources; preserve the oversized "
        "Guide H and installed-firmware uncertainties, plus all independent cursors."
    )
    return result


def write_state(state: dict[str, Any]) -> None:
    mode = STATE_PATH.stat().st_mode & 0o777
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", newline="\n", dir=ROOT,
        prefix=".research-state-", suffix=".tmp", delete=False,
    ) as temporary:
        json.dump(state, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.chmod(temporary_path, mode)
    os.replace(temporary_path, STATE_PATH)


def verify_state(state: dict[str, Any]) -> None:
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not identify the Pitch source gap")
    if state.get("latest_audit", {}).get("name") != NAME:
        raise ValueError("latest_audit does not identify the Pitch source gap")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue was not preserved")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        matches = [item for item in state.get(key, []) if item.get("name") == NAME]
        if len(matches) != 1:
            raise ValueError(f"{key} must contain one source-gap checkpoint")
    record = state["latest_audit"]
    commit = record.get("documentation_commit")
    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("source-gap audit is missing its published documentation SHA")
    cursor = state.get("continuation_cursor", {})
    if cursor.get("next_device") != NEXT_DEVICE or cursor.get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor does not point to Fender Large Hall EQ")
    if state.get("previous_checkpoint", {}).get("name") != EXPECTED_CURRENT:
        raise ValueError("previous_checkpoint does not preserve the Bypass audit")
    subprocess.run(["git", "merge-base", "--is-ancestor", commit, "origin/main"],
                   cwd=ROOT, check=True)
    if git("branch", "--show-current") != "main" or git("rev-parse", "HEAD") != git("rev-parse", "origin/main"):
        raise ValueError("local main must match freshly fetched origin/main")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "mode",
        choices=("plan-docs", "apply-docs", "verify-docs", "plan-state", "apply-state", "verify-state"),
    )
    mode = parser.parse_args().mode
    if mode in {"plan-docs", "apply-docs", "verify-docs"}:
        ensure_preconditions()
        planned = document_updates()
        if mode == "plan-docs":
            for relative, content in planned.items():
                current = (ROOT / relative).read_text(encoding="utf-8")
                print(f"{'change' if current != content else 'keep'} {relative}")
            print("Plan only; documentation files unchanged")
            return 0
        if mode == "apply-docs":
            apply_docs()
        verify_docs()
        return 0

    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if mode == "verify-state":
        verify_state(state)
        print(f"Verified published {NAME}: {state['latest_audit']['documentation_commit']}")
        print(
            f"Completed checkpoints: {len(state['completed_checkpoints'])}; "
            f"active: {len(state['active_goal_checkpoints'])}; queued: 19"
        )
        return 0
    documentation_commit = git("rev-parse", "HEAD")
    planned = updated_state(state, documentation_commit)
    if mode == "plan-state":
        print(f"Checkpoint: {NAME}")
        print(f"Published documentation commit: {documentation_commit}")
        print(
            f"Completed checkpoints after apply: "
            f"{len(planned['completed_checkpoints'])}"
        )
        print(f"Independent research items preserved: {len(planned['next_research'])}")
        print(f"Next device: {NEXT_DEVICE}")
        print("Plan only; research-state.json unchanged")
        return 0
    if git("branch", "--show-current") != "main" or documentation_commit != git("rev-parse", "origin/main"):
        raise ValueError("apply-state requires published docs on synchronized main")
    subprocess.run(["git", "merge-base", "--is-ancestor", documentation_commit, "origin/main"],
                   cwd=ROOT, check=True)
    write_state(planned)
    print("Recorded the Pitch source gap and advanced to Fender Large Hall High/Low EQ.")
    print("The 19-item research queue and independent cursors are preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
