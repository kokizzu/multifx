#!/usr/bin/env python3
"""Record the source-limited HeadRush Prime Up Tune audit.

The documentation checkpoint is deliberately split from its research-ledger
commit: apply the docs, validate and publish them, then refresh the ledger with
that published docs commit as its checkpoint reference.
"""

from __future__ import annotations

import argparse
import copy
import difflib
import json
import os
import stat
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DOC_PATHS = (
    ROOT / "brand/HEADRUSH.md",
    ROOT / "FLAGSHIP_EFFECT_COMPARISON.md",
    ROOT / "IMPLEMENTATION_CHECKLIST.md",
)
DATE = "2026-12-13"
EXPECTED_CURSOR_DEVICE = "HeadRush Prime"
EXPECTED_CURRENT = (
    "HeadRush Prime C-Verb — bounded Windows live WASAPI Convolution Reverb"
)
PRODUCT_URL = "https://www.headrushfx.com/products/prime/"
DOWNLOADS_URL = "https://www.headrushfx.com/downloads"
NOTES_URL = (
    "https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20"
    "HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf"
)
GUIDE_URL = (
    "https://cdn.inmusicbrands.com/Software/SGEE/52/HeadRush%20Prime%20-%20"
    "User%20Guide%20-%20v5.2.0.pdf"
)

BRAND_BLOCK = f"""**Freshness check ({DATE}):** The official [Prime product page]({PRODUCT_URL})
and [Downloads page]({DOWNLOADS_URL}) were rechecked. The Up Tune model card
still labels it “HeadRush Original” and publishes no parameter table; Downloads
lists the v5.2.0 updater, notes, and User Guide. The official [v5.2.0 notes]({NOTES_URL})
identify October 2026 as the release and limit the current-version section to
NAM A2 enhancements, fixes, and general improvements; they do not announce an
Up Tune change. Their historical v5.0.0 section records Up Tune's addition.
The [v5.2.0 guide]({GUIDE_URL}) remains listed, but its direct PDF was not
readable in this source reader. The local text extraction checked 2026-12-04
contains generic editing guidance on printed pp. 22–30 and no Up Tune table.
Exact Up Tune intervals/range, defaults, Mix, input-note handling/polyphony,
latency, DSP, and restrictions remain unknown. Existing project pitch shifting
is broad functional coverage only; these sources do not justify a separate
implementation or a Prime parity claim."""

FLAGSHIP_BLOCK = (
    f"- **Up Tune source refresh ({DATE}):** The current official Prime product "
    f"page still identifies Up Tune as HeadRush Original without a parameter "
    f"table, and Downloads lists the v5.2.0 guide/firmware. The v5.2.0 "
    f"current-version notes cover NAM A2 enhancements and fixes; Up Tune is "
    f"recorded only in the cumulative historical v5.0.0 section. The listed "
    f"v5.2 guide remains unreadable in this source reader; its 2026-12-04 local "
    f"text extraction has no model-specific Up Tune table. Controls, range, "
    f"defaults, Mix, input-note polyphony/tracking, latency, and DSP remain "
    f"unknown. Existing generic pitch shifting is related coverage only, not "
    f"evidence for a separate implementation or Prime parity. "
    f"[Prime product page]({PRODUCT_URL}) · [Downloads]({DOWNLOADS_URL}) · "
    f"[v5.2.0 notes]({NOTES_URL})"
)

CHECKLIST_BLOCK = (
    f"- [x] Rechecked official Prime product/Downloads pages and v5.2.0 notes "
    f"on {DATE}: the product card still lists Up Tune as HeadRush Original "
    f"without controls; Downloads lists v5.2.0 and its User Guide; the current "
    f"firmware section describes NAM A2 changes/fixes, while the cumulative "
    f"history records Up Tune under v5.0.0. The listed v5.2 guide remains "
    f"unreadable to this source reader; the 2026-12-04 local extraction has no "
    f"model-specific Up Tune table. Exact controls, ranges/defaults, Mix, "
    f"input-note handling/polyphony, latency, and DSP remain unknown. Keep the "
    f"Prime pitch gap documentation-limited; generic project pitch shifting "
    f"does not justify a separate row or parity claim. Product: {PRODUCT_URL}; "
    f"downloads: {DOWNLOADS_URL}; notes: {NOTES_URL}."
)

CHECKPOINT = {
    "name": "HeadRush Prime Up Tune — current v5.2 source audit",
    "date": DATE,
    "device": "HeadRush Prime; installed device firmware is unknown.",
    "feature": "Refresh the exact-model source audit for Up Tune; documentation remains insufficient to justify a separate implementation or control claims.",
    "category": "Pitch FX source audit",
    "picker_index": None,
    "display_number": None,
    "documented_controls": (
        "The current official Prime product page lists Up Tune as HeadRush Original "
        "without a parameter table. Downloads lists the v5.2.0 firmware and User "
        "Guide. The v5.2.0 notes (October 2026) describe NAM A2 enhancements, "
        "fixes, and general improvements in the current section; the cumulative "
        "historical v5.0.0 section records Up Tune's addition. The listed v5.2 "
        "guide could not be read in this source reader; the local 2026-12-04 text "
        "extraction has generic editing guidance on printed pp. 22–30 and no "
        "Up Tune table."
    ),
    "project_controls": (
        "No code, effect row, or picker membership changed. Existing generic pitch "
        "transposition is related functional coverage only."
    ),
    "status": (
        "Source-audit documentation commit {head} is verified on upstream main. "
        "No implementation or inventory change is justified by the available "
        "Up Tune evidence; undocumented controls remain unknown."
    ),
    "verification": {
        "script": "make -s test-prime-v52-manual-audit passes its guarded plan/apply/verify regression tests.",
        "docs": "make -s test-docs, make -s research-verify, JSON parsing, and git diff --check pass after the ledger update.",
        "publication": "The documentation checkpoint is on kokizzu/multifx main; the ledger checkpoint is committed and pushed separately.",
    },
    "official_sources": [
        {
            "title": "HeadRush Prime product page",
            "url": PRODUCT_URL,
            "revision": "Checked 2026-12-13; Up Tune is labeled HeadRush Original; no parameter table is published.",
        },
        {
            "title": "HeadRush Downloads",
            "url": DOWNLOADS_URL,
            "revision": "Checked 2026-12-13; lists the Prime v5.2.0 updater, firmware notes, and User Guide.",
        },
        {
            "title": "HeadRush Prime firmware update instructions",
            "url": NOTES_URL,
            "revision": "v5.2.0, released October 2026; current-version section covers NAM A2 enhancements/fixes and general improvements. Historical v5.0.0 section records Up Tune's addition.",
        },
        {
            "title": "HeadRush Prime User Guide",
            "url": GUIDE_URL,
            "revision": "v5.2.0 is listed by Downloads. Direct PDF unreadable in the current source reader; local text extraction checked 2026-12-04 has generic printed pp. 22–30 and no Up Tune table.",
        },
    ],
    "official_source": {
        "urls": [PRODUCT_URL, DOWNLOADS_URL, NOTES_URL, GUIDE_URL],
    },
    "source_urls": [PRODUCT_URL, DOWNLOADS_URL, NOTES_URL, GUIDE_URL],
    "qualification": (
        "Do not infer Up Tune interval/range, defaults, Mix, input-note handling or "
        "polyphony, tracking quality, latency, DSP, or restrictions from its name, "
        "the HeadRush Original label, Drop Tune, related pedals, or a generic pitch "
        "shifter. A listed guide is not evidence that its model-specific table was "
        "read. Installed firmware remains unknown."
    ),
    "remaining": [
        "A readable exact-model Up Tune parameter table or manufacturer clarification is still needed for controls, range, defaults, Mix, note handling, latency, and DSP.",
        "Prime installed-firmware confirmation, listening, and physical-device comparison remain separate manual checks.",
    ],
}

NEXT_CURSOR = {
    "task": "Flagship effects implementation and capability audit",
    "next_device": "XRecer XR1",
    "next_feature": (
        "Continue the exact-model XR1 V1.1 effect/control gap audit using its "
        "current official documentation. Choose the next independently useful "
        "feature only where manufacturer evidence is actionable; document model, "
        "revision, controls, and unknowns before implementing a distinct tested "
        "project gap. Keep XR1 Loop File format/channel behavior and installed "
        "firmware unknown where sources do not establish them."
    ),
    "qualification": (
        "The 2026-12-13 Prime Up Tune source refresh found no manufacturer control "
        "table; its controls, defaults, input-note behavior, latency, and DSP remain "
        "unknown and no separate effect implementation is justified. Preserve "
        "Prime documentation-limited and hardware/manual checks. Preserve the "
        "independent expression-volume, footswitch-display, general-research, "
        "capability-audit, and manual-check queues."
    ),
}


def update_brand(text: str) -> str:
    if BRAND_BLOCK in text:
        return text
    marker = "**Freshness check (2026-12-10):**"
    if text.count(marker) != 1:
        raise ValueError("expected exactly one existing Prime Up Tune 2026-12-10 freshness check")
    start = text.index(marker)
    boundary = text.find("\n\nSources:\n", start)
    if boundary < 0:
        raise ValueError("Prime Up Tune source list boundary not found")
    return text[:boundary] + "\n\n" + BRAND_BLOCK + text[boundary:]


def insert_after_matching_line(text: str, prefix: str, block: str, label: str) -> str:
    lines = text.splitlines(keepends=True)
    if block in text:
        return text
    indices = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(indices) != 1:
        raise ValueError(f"expected one {label} insertion line, found {len(indices)}")
    index = indices[0]
    if not lines[index].endswith("\n"):
        lines[index] += "\n"
    lines.insert(index + 1, block + "\n")
    return "".join(lines)


def update_flagship(text: str) -> str:
    return insert_after_matching_line(
        text,
        "- **Inventory qualifications:** The page labels Overdrive “16”",
        FLAGSHIP_BLOCK,
        "Prime inventory qualifications",
    )


def update_checklist(text: str) -> str:
    return insert_after_matching_line(
        text,
        "- [x] Rechecked current official Prime product and Downloads pages plus the v5.2.0 firmware PDF on 2026-12-10.",
        CHECKLIST_BLOCK,
        "Prime Up Tune checklist source record",
    )


def updated_docs() -> dict[Path, str]:
    update_functions = (update_brand, update_flagship, update_checklist)
    return {
        path: update(path.read_text(encoding="utf-8"))
        for path, update in zip(DOC_PATHS, update_functions)
    }


def verify_docs() -> None:
    contents = {path: path.read_text(encoding="utf-8") for path in DOC_PATHS}
    if BRAND_BLOCK not in contents[DOC_PATHS[0]]:
        raise ValueError("brand/HEADRUSH.md lacks the 2026-12-13 source refresh")
    if contents[DOC_PATHS[0]].count("Freshness check (2026-12-10)") != 1:
        raise ValueError("older Prime Up Tune source note was not preserved")
    if contents[DOC_PATHS[1]].count("- **Up Tune source refresh (2026-12-13):**") != 1:
        raise ValueError("flagship comparison source refresh is missing or duplicated")
    if contents[DOC_PATHS[2]].count("- [x] Rechecked official Prime product/Downloads pages") != 1:
        raise ValueError("implementation checklist source refresh is missing or duplicated")


def insert_or_replace(records: list, value: dict) -> None:
    for index, record in enumerate(records):
        if (
            isinstance(record, dict)
            and record.get("name") == value.get("name")
            and record.get("date") == value.get("date")
        ):
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def updated_state(state: dict, head: str) -> dict:
    current = state.get("current_checkpoint")
    latest = state.get("latest_audit")
    cursor = state.get("continuation_cursor")
    if (
        isinstance(current, dict)
        and current.get("name") == CHECKPOINT["name"]
        and isinstance(cursor, dict)
        and cursor.get("next_device") == NEXT_CURSOR["next_device"]
    ):
        verify_state(state)
        return copy.deepcopy(state)
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError("research current checkpoint changed; inspect before recording")
    if not isinstance(latest, dict) or latest.get("name") != EXPECTED_CURRENT:
        raise ValueError("research latest audit changed; inspect before recording")
    if not isinstance(cursor, dict) or cursor.get("next_device") != EXPECTED_CURSOR_DEVICE:
        raise ValueError("research continuation cursor changed; inspect before recording")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"research-state.{key} must remain a list")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    if not any(
        isinstance(item, dict)
        and item.get("name") == previous.get("name")
        and item.get("date") == previous.get("date")
        for item in result["completed_checkpoints"]
    ):
        result["completed_checkpoints"].append(previous)
    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["status"] = checkpoint["status"].format(head=head)
    insert_or_replace(result["completed_checkpoints"], checkpoint)
    insert_or_replace(result["active_goal_checkpoints"], checkpoint)
    result["updated"] = DATE
    result["previous_checkpoint_commit"] = head
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = copy.deepcopy(checkpoint)
    result["continuation_cursor"] = copy.deepcopy(NEXT_CURSOR)
    return result


def verify_state(state: dict) -> None:
    current = state.get("current_checkpoint")
    latest = state.get("latest_audit")
    if not isinstance(current, dict) or current.get("name") != CHECKPOINT["name"]:
        raise ValueError("research current checkpoint does not identify the Up Tune audit")
    if not isinstance(latest, dict) or latest.get("name") != CHECKPOINT["name"]:
        raise ValueError("research latest audit does not identify the Up Tune audit")
    if not any(
        isinstance(item, dict)
        and item.get("name") == CHECKPOINT["name"]
        and item.get("date") == DATE
        for item in state.get("completed_checkpoints", [])
    ):
        raise ValueError("completed checkpoint history lacks the Up Tune audit")
    if not any(
        isinstance(item, dict)
        and item.get("name") == CHECKPOINT["name"]
        and item.get("date") == DATE
        for item in state.get("active_goal_checkpoints", [])
    ):
        raise ValueError("active goal history lacks the Up Tune audit")
    if state.get("continuation_cursor") != NEXT_CURSOR:
        raise ValueError("continuation cursor differs from the XR1 continuation")


def atomic_write(path: Path, content: str) -> None:
    permissions = stat.S_IMODE(path.stat().st_mode)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary.write(content)
            temporary_path = Path(temporary.name)
        os.chmod(temporary_path, permissions)
        os.replace(temporary_path, path)
    except BaseException:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
        raise


def primary_head() -> str:
    branch = subprocess.run(
        ["git", "branch", "--show-current"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if branch != "main":
        raise ValueError(f"expected verified primary branch main, found {branch!r}")
    remote = subprocess.run(
        ["git", "remote", "get-url", "origin"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if "kokizzu/multifx" not in remote:
        raise ValueError(f"origin is not kokizzu/multifx: {remote!r}")
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    fetched = subprocess.run(
        ["git", "rev-parse", "FETCH_HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    if head != fetched:
        raise ValueError("HEAD must equal the freshly fetched origin main (FETCH_HEAD)")
    return head


def render_diff(path: Path, old: str, new: str) -> str:
    relative = path.relative_to(ROOT)
    return "".join(
        difflib.unified_diff(
            old.splitlines(keepends=True),
            new.splitlines(keepends=True),
            fromfile=f"a/{relative}",
            tofile=f"b/{relative}",
        )
    )


def docs_plan() -> dict[Path, tuple[str, str]]:
    return {
        path: (path.read_text(encoding="utf-8"), updated)
        for path, updated in updated_docs().items()
    }


def run_docs(mode: str) -> int:
    primary_head()
    plan = docs_plan()
    changes = 0
    for path, (old, new) in plan.items():
        if old != new:
            changes += 1
            if mode == "plan":
                print(render_diff(path, old, new), end="")
    if mode == "plan":
        print(f"Plan only: {changes} documentation files would change; no writes performed.")
        return 0
    if mode == "apply":
        for path, (old, new) in plan.items():
            if old != new:
                atomic_write(path, new)
        verify_docs()
        print(f"Applied guarded Up Tune source refresh to {changes} documentation files.")
        return 0
    verify_docs()
    print("Prime Up Tune source documentation verified; older qualifications are preserved.")
    return 0


def state_plan(head: str) -> tuple[dict, dict]:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    result = updated_state(state, head)
    return state, result


def run_ledger(mode: str) -> int:
    head = primary_head()
    verify_docs()
    old, new = state_plan(head)
    if mode == "ledger-plan":
        diff = difflib.unified_diff(
            json.dumps(old, ensure_ascii=False, indent=2).splitlines(keepends=True),
            json.dumps(new, ensure_ascii=False, indent=2).splitlines(keepends=True),
            fromfile="a/research-state.json",
            tofile="b/research-state.json",
        )
        print("".join(diff), end="")
        print(f"Plan only: {len(new['completed_checkpoints'])} completed; next device XRecer XR1.")
        return 0
    if mode == "ledger-apply":
        serialized = json.dumps(new, ensure_ascii=False, indent=2) + "\n"
        atomic_write(STATE_PATH, serialized)
        verify_state(json.loads(STATE_PATH.read_text(encoding="utf-8")))
        print(
            f"Recorded Prime Up Tune source audit against published docs commit {head}; "
            "continuation cursor now points to XRecer XR1."
        )
        return 0
    verify_state(old)
    print(
        f"Research ledger verified: {len(old['completed_checkpoints'])} completed; "
        "continuation cursor points to XRecer XR1."
    )
    return 0


def self_test() -> None:
    brand_source = (
        "### Named pitch models\n\n"
        "**Freshness check (2026-12-10):** Previous source qualification.\n\n"
        "Sources:\n\n- preserved source\n"
    )
    brand_once = update_brand(brand_source)
    assert update_brand(brand_once) == brand_once
    assert "Previous source qualification." in brand_once
    assert BRAND_BLOCK in brand_once

    comparison_source = (
        "- **Inventory qualifications:** The page labels Overdrive “16” "
        "but names 18 models.\n"
    )
    comparison_once = update_flagship(comparison_source)
    assert update_flagship(comparison_once) == comparison_once
    assert FLAGSHIP_BLOCK in comparison_once

    checklist_source = (
        "- [x] Rechecked current official Prime product and Downloads pages plus "
        "the v5.2.0 firmware PDF on 2026-12-10. Older note.\n"
    )
    checklist_once = update_checklist(checklist_source)
    assert update_checklist(checklist_once) == checklist_once
    assert CHECKLIST_BLOCK in checklist_once

    current = {
        "name": EXPECTED_CURRENT,
        "date": "2026-12-13",
        "category": "Reverb",
        "picker_index": 58,
        "display_number": None,
        "status": "existing",
    }
    sample_state = {
        "completed_checkpoints": [copy.deepcopy(current)],
        "active_goal_checkpoints": [],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "continuation_cursor": {"next_device": EXPECTED_CURSOR_DEVICE},
        "next_research": [{"task": "independent queue"}],
        "capability_audit_cursor": {"next_device": "Fractal"},
    }
    updated = updated_state(sample_state, "a" * 40)
    verify_state(updated)
    assert updated["next_research"] == sample_state["next_research"]
    assert updated["capability_audit_cursor"] == sample_state["capability_audit_cursor"]
    assert len(updated["completed_checkpoints"]) == 2
    assert updated_state(updated, "b" * 40) == updated
    print("Prime Up Tune audit script tests pass: guarded insertion, idempotence, history, and queue preservation.")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "mode",
        choices=("plan", "apply", "verify", "ledger-plan", "ledger-apply", "ledger-verify", "test"),
    )
    mode = parser.parse_args().mode
    if mode == "test":
        self_test()
        return 0
    if mode.startswith("ledger-"):
        return run_ledger(mode)
    return run_docs(mode)


if __name__ == "__main__":
    raise SystemExit(main())
