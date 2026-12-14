#!/usr/bin/env python3
"""Plan, apply, and verify the published Glooper pitch-shift research record."""

from __future__ import annotations

import argparse
import copy
import json
import os
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-14"
NAME = "Fender Tone Master Pro Glooper shared loop-return pitch shift — project-authored"
EXPECTED_CURRENT = "Fractal FM9-family generic Flanger Random LFO — Modulation ID 17"
ARTICLE_URL = "https://www.fender.com/articles/instruments/tone-master-pro-firmware-update"
FIRMWARE_URL = (
    "https://support.fender.com/hc/en-us/articles/"
    "46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates"
)
CHECKPOINT = {
    "name": NAME,
    "date": DATE,
    "device": (
        "Fender Tone Master Pro; current U.S. firmware page lists v1.8.87 "
        "dated 2026-11-23. Installed hardware firmware is unknown."
    ),
    "feature": (
        "Add a project-authored shared ±12-semitone shift on the summed loop "
        "return of existing Glooper-inspired Loop & performance ID 131 / "
        "display 132; preserve picker membership and disabled default."
    ),
    "category": "Loop & performance",
    "picker_index": 131,
    "display_number": 132,
    "documented_controls": (
        "Fender's official feature article describes Glooper as multiple loops "
        "at different speeds that can be adjusted, pitch-shifted, frozen, and "
        "reversed. The official U.S. firmware history records the feature in "
        "v1.4.71 dated 2024-11-20 and, checked 2026-12-14, lists v1.8.87 dated "
        "2026-11-23. The current note does not mention a Glooper change; this "
        "does not establish unchanged behavior or installed firmware. Fender "
        "does not publish a Glooper-specific pitch range/default, algorithm, "
        "latency, DSP, exact loop count/capacity, or complete control table. "
        "The linked current Model Guide H body could not be inspected."
    ),
    "project_controls": (
        "The project adds a shared −12…+12 semitone control, default 0, after "
        "summing both lane returns. It uses one existing Eco STFT PolyPitch "
        "Shifter instance; zero bypasses its processing, and active pitch does "
        "not change lane rate/duration or affect live dry guitar. At 48 kHz the "
        "wet loop return reports 128 samples (2.667 ms) of pitch latency while "
        "the live dry path remains immediate. At 48 kHz stereo native Glooper "
        "state is 1,786,200 B (1,536,000 B loop storage); focused browser/WASM "
        "effect state is 1,783,508 B. The real-time process path makes no "
        "allocations. These are project choices and measurements, not Fender "
        "settings, DSP, algorithm, latency, or sound parity."
    ),
    "verification": {
        "native": (
            "make -s test-glooper passes. Coverage includes default/range and "
            "reported latency, +12 and −12 semitone response on a 220 Hz loop, "
            "unchanged loop frame count/playback rate, and zero allocations "
            "during active process calls."
        ),
        "browser_wasm": (
            "make -s web-test-glooper passes HeadlessChrome 151 using local "
            "prerecorded Guitar-TECHS stereo DI at 48 kHz. The visible Record, "
            "Finish/Play, loop Play, and app Play path returns +12 semitones to "
            "WASM and produces shifted-vs-neutral capture RMS difference "
            "0.102501. The browser test reads 1,783,508 B per-effect state; the "
            "95,031,060 B chain and 100,663,296 B heap are separate totals."
        ),
        "windows": (
            "make -s test-windows-glooper passes the portable WASAPI CLI/parser "
            "and shared-core callback test on local 48 kHz Guitar-TECHS DI. It "
            "covers default/±12 bounds, loop record/stop/play, neutral vs +12 "
            "output difference, 1,786,200 B state, 0 vs 128 frames reported "
            "latency, and zero callback allocations. make -s test-windows-host "
            "also passes all seven selected Windows processor CTest cases."
        ),
        "mingw": (
            "make -s windows-cross-build passes all 115 configured MinGW build "
            "steps, including the live WASAPI host and processor test executable. "
            "This compile/link check is not physical Windows endpoint playback."
        ),
        "performance": (
            "make -s bench-glooper on AMD Ryzen 9 5950X Release, 48 kHz stereo, "
            "128-frame/2.666667 ms callbacks, 3,000 warm-up and 20,000 measured "
            "calls/profile. Neutral two-lane playback p50/p95/p99/p99.9/max is "
            "0.1448/0.1452/0.2276/0.4718/0.8899%; +12 is "
            "10.7973/13.2874/14.7484/18.8004/29.2932%; −12 is "
            "11.5252/12.8913/15.0777/18.5716/35.6638%. Each profile has "
            "0/20,000 deadline misses. A prior independent run measured active "
            "p95 at 14.1289% (+12) and 14.0370% (−12). Latest active p95 is "
            "12.9–13.3% and p99.9 is 18.6–18.8% of this desktop callback "
            "budget; these isolated timings are "
            "not target-device or total-chain estimates."
        ),
        "documentation": (
            "brand/FENDER.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, "
            "LATENCY_AND_QUALITY.md, and IMPLEMENTATION_CHECKLIST.md retain the "
            "vendor qualifications and project controls/resources."
        ),
    },
    "remaining": [
        "Human listening and comparison with a physical Tone Master Pro remain manual.",
        "Exact current Model Guide H applicability and installed hardware firmware are unknown.",
        "Physical Windows endpoint playback and sustained Android/Linux/Windows device timing remain manual.",
        "Fender publishes no matching Glooper algorithm, parameter mapping, DSP, or latency specification; no parity is claimed.",
    ],
    "official_sources": [
        {
            "title": "What's New With Tone Master Pro's Firmware Update (Now with Bass)",
            "url": ARTICLE_URL,
            "revision": (
                "Checked 2026-12-14. Describes Glooper qualitatively as multiple "
                "loops at different speeds that can be adjusted, pitch-shifted, "
                "frozen, and reversed; it gives no controls, range/default, "
                "algorithm, latency, or DSP details."
            ),
        },
        {
            "title": "Fender Tone Master Pro Firmware and Pro Control App Updates",
            "url": FIRMWARE_URL,
            "revision": (
                "Checked 2026-12-14. Records Glooper in v1.4.71 dated "
                "2024-11-20; current U.S. entry is v1.8.87 dated 2026-11-23 and "
                "does not mention a Glooper change. Installed firmware is unknown."
            ),
        },
    ],
    "source_urls": [ARTICLE_URL, FIRMWARE_URL],
    "qualification": (
        "The shared pitch control and all implementation measurements are "
        "project-authored. Preserve unknown exact Guide-H applicability and "
        "installed firmware; do not claim Fender algorithm, settings, DSP, "
        "latency, or sound parity."
    ),
}


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def status_for(implementation_commit: str) -> str:
    return (
        f"Implementation/docs commit {implementation_commit} is published and "
        "verified on origin/main at zero ahead/behind. Native, local-DI "
        "browser/WASM, portable Windows, MinGW, and desktop resource checks pass; "
        "the listed manual listening/device/source checks remain open."
    )


def checkpoint_for(implementation_commit: str) -> dict:
    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["implementation_commit"] = implementation_commit
    checkpoint["status"] = status_for(implementation_commit)
    return checkpoint


def updated_state(state: dict, implementation_commit: str) -> dict:
    current = state.get("current_checkpoint")
    if isinstance(current, dict) and current.get("name") == NAME:
        existing = next(
            (item for item in state.get("completed_checkpoints", [])
             if isinstance(item, dict) and item.get("name") == NAME),
            None,
        )
        if existing == checkpoint_for(implementation_commit):
            return copy.deepcopy(state)
        raise ValueError("Glooper pitch checkpoint already exists with different contents")
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")
    if len(state["next_research"]) != 19:
        raise ValueError("independent 19-item research queue changed; inspect before apply")
    cursor = state.get("continuation_cursor")
    if not isinstance(cursor, dict) or cursor.get("task") != "Flagship effects implementation and capability audit":
        raise ValueError("flagship continuation cursor changed; inspect before apply")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    checkpoint = checkpoint_for(implementation_commit)
    result["completed_checkpoints"].append(copy.deepcopy(checkpoint))
    result["active_goal_checkpoints"].append({
        key: checkpoint[key]
        for key in (
            "name", "date", "device", "feature", "category", "picker_index",
            "display_number", "status",
        )
    })
    result["updated"] = DATE
    result["previous_checkpoint_commit"] = implementation_commit
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = copy.deepcopy(checkpoint)
    result["continuation_cursor"]["qualification"] = (
        f"{NAME} implementation/docs commit {implementation_commit} is published "
        "and verified on origin/main. Select the next source-supported flagship "
        "effect; preserve the independent 19-item general research queue and all "
        "other cursors."
    )
    return result


def verify_state(state: dict, implementation_commit: str) -> None:
    checkpoint = checkpoint_for(implementation_commit)
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not identify Glooper pitch shift")
    if state.get("latest_audit") != checkpoint:
        raise ValueError("latest_audit does not match the Glooper pitch record")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not any(
            isinstance(item, dict) and item.get("name") == NAME
            and item.get("date") == DATE
            for item in state.get(key, [])
        ):
            raise ValueError(f"{key} is missing Glooper pitch shift")


def write_state(state: dict) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=ROOT,
        prefix=".research-state-", suffix=".tmp", delete=False,
    ) as temporary:
        json.dump(state, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, STATE_PATH)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply", "verify"))
    parser.add_argument("implementation_commit", nargs="?")
    args = parser.parse_args()
    if args.mode in ("apply", "verify") and not args.implementation_commit:
        parser.error(f"{args.mode} requires the implementation commit SHA")

    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if args.mode == "plan":
        print(f"Checkpoint: {NAME}")
        print(f"Expected current checkpoint: {EXPECTED_CURRENT}")
        print(f"Completed records now: {len(state.get('completed_checkpoints', []))}")
        print(f"Research queue preserved: {len(state.get('next_research', []))} entries")
        print("Plan only; research-state.json unchanged")
        return 0

    if args.mode == "apply":
        if git_text("branch", "--show-current") != "main":
            raise ValueError("research checkpoint must be applied on primary main")
        if git_text("rev-parse", "HEAD") != git_text("rev-parse", "origin/main"):
            raise ValueError("HEAD must equal freshly fetched origin/main before apply")
        if git_text("status", "--porcelain", "--", "research-state.json"):
            raise ValueError("research-state.json already has local changes")
        if subprocess.run(
            ["git", "merge-base", "--is-ancestor", args.implementation_commit, "origin/main"],
            cwd=ROOT, check=False,
        ).returncode != 0:
            raise ValueError("implementation commit is not published on origin/main")
        updated = updated_state(state, args.implementation_commit)
        if updated != state:
            write_state(updated)
        verify_state(json.loads(STATE_PATH.read_text(encoding="utf-8")), args.implementation_commit)
        print(f"Applied published checkpoint {NAME} ({args.implementation_commit})")
        print("The independent 19-item research queue and other audit cursors are preserved.")
        return 0

    verify_state(state, args.implementation_commit)
    print(f"Verified {NAME} ({args.implementation_commit})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
