#!/usr/bin/env python3
"""Plan, apply, or verify the browser Phrase Looper base-import checkpoint."""

from __future__ import annotations

import copy
import difflib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
IMPLEMENTATION_COMMIT = "78073f0a6abc0bbe8b0d27855567ac66c7741e06"
PREVIOUS_CHECKPOINT = "XRecer XR1 Loop Files — Phrase Looper saved-file layering"
ACTIVE_CHECKPOINT = "XRecer XR1 Loop Files — bounded project Phrase Looper WAV slots"
CHECKPOINT = "XRecer XR1 Loop Files — bounded browser base-slot import"
SOURCE_URLS = [
    "https://wiki.xrecer.com/docs/looper/index.html",
    "https://wiki.xrecer.com/docs/fx-chain/index.html",
    "https://www.xrecer.com/pages/faq",
]

README_OLD = (
    "Browser layer transfer is limited to 1,024 samples per AudioWorklet callback; "
    "its measured timer is only 1 ms resolution, so glitch-free playback during a "
    "full-size stage still needs manual device listening."
)
README_NEW = (
    "Browser base-slot loading and layer staging copy at most 1,024 samples per "
    "AudioWorklet callback without a second full-size decoded-sample buffer. A "
    "maximum stereo base load uses 3,072,044 B of transferred WAV plus WASM scratch "
    "over 375 callbacks (997.855 ms in HeadlessChrome 151); the latest run measured "
    "37.5% of the full callback budget. Its 1 ms timer fallback is coarse, so "
    "glitch-free physical playback remains a manual check."
)

BRAND_OLD = (
    "Browser staging\ntransfers the WAV buffer without making a second decoded sample array and copies\n"
    "at most 1,024 samples (4 KiB) on each AudioWorklet callback."
)
BRAND_NEW = (
    "Browser layer staging\ntransfers the WAV buffer without making a second decoded sample array and copies\n"
    "at most 1,024 samples (4 KiB) on each AudioWorklet callback."
)
BRAND_BASE_IMPORT = (
    "Base Load Slot also transfers the original WAV without a second decoded "
    "sample-data buffer and copies at most 1,024 samples per AudioWorklet callback. "
    "For the maximum 192,000-frame stereo file, the transferred 1,536,044 B WAV and "
    "1,536,000 B WASM scratch total 3,072,044 B of live payload; fixed browser looper "
    "memory remains 3,072,216 B. HeadlessChrome 151 completed 375 callbacks in "
    "997.855 ms. The latest millisecond-fallback reading reported 37.5% maximum "
    "full-callback budget share (37.5% for both the largest chunk and final commit), "
    "with 6 ms summed copy/commit time. These coarse readings do not prove physical "
    "device glitch-free playback. The Load Slot status reports chunk count, maximum "
    "callback share, and timer resolution."
)

FLAGSHIP_OLD = (
    "Browser staging transfers one 1,536,044-byte WAV buffer and copies at most "
    "1,024 samples per AudioWorklet callback over 375 callbacks (about 0.99 seconds); "
    "allocation measured 0–2 ms and maximum chunk copy 1 ms with a millisecond-resolution "
    "fallback timer, so physical-device glitch-free behavior remains unverified."
)
FLAGSHIP_NEW = (
    "Browser layer staging transfers one 1,536,044-byte WAV buffer and copies at most "
    "1,024 samples per AudioWorklet callback over 375 callbacks (about 0.99 seconds); "
    "allocation measured 0–2 ms and maximum chunk copy 1 ms with a millisecond-resolution "
    "fallback timer. Base Load Slot uses the same callback copy cap without a second "
    "decoded sample-data buffer; a maximum stereo import uses 3,072,044 B of transient "
    "WAV+scratch data and completed 375 callbacks in 997.855 ms. HeadlessChrome 151 "
    "reported 37.5% maximum full-callback budget share and 6 ms summed copy/commit time "
    "with a 1 ms timer fallback. Physical-device glitch-free behavior remains unverified."
)

MATRIX_OLD = (
    "The earlier base-only WAV-slot run measured 3,072,216 B WASM looper memory before "
    "any layer buffer was staged; the maximum stereo WAV is 1,536,044 B."
)
MATRIX_NEW = (
    "The maximum stereo browser base import uses 3,072,044 B of transient WAV+scratch "
    "payload while fixed WASM Phrase Looper memory remains 3,072,216 B; the WAV is "
    "1,536,044 B. HeadlessChrome 151 measured 375 callbacks, 997.855 ms end-to-end, "
    "and 37.5% maximum full-callback budget share with a millisecond fallback timer."
)

HTML_OLD = (
    "Browser staging copies at most 1,024 samples (4 KiB) per AudioWorklet callback, "
    "and reports chunk count, copy time, allocation time, and measured callback-budget share."
)
HTML_NEW = HTML_OLD + (
    " Base Load Slot also validates the original WAV without a second sample-data copy "
    "and writes at most 1,024 samples per callback. A maximum stereo import uses "
    "3,072,044 B of transferred WAV plus WASM scratch and spans 375 callbacks "
    "(997.855 ms in HeadlessChrome 151); the latest full-callback share was 37.5%. "
    "Load Slot reports the maximum callback share and timer resolution. The 1 ms timer "
    "fallback is coarse and does not prove glitch-free physical playback."
)

CHECKLIST_OLD = (
    "- [ ] Bound the browser base Load Slot whole-file transfer path; separately verify "
    "no audible glitches during maximum-size browser staging on physical target devices."
)
CHECKLIST_NEW = (
    "- [x] Bound browser base Load Slot imports: transfer the original WAV without a "
    "second decoded sample-data buffer and copy at most 1,024 samples per AudioWorklet "
    "callback. `make -s web-test-phrase-looper` passes in HeadlessChrome 151 with the "
    "192,000-frame stereo file: 375 callbacks, 997.855 ms, 3,072,044 B transient "
    "WAV+scratch payload, 6 ms summed copy/commit time, and 37.5% maximum full-callback "
    "budget share using a 1 ms timer fallback. Fixed WASM looper memory remains "
    "3,072,216 B; the test verifies Play is rejected during import and the restored "
    "Guitar-TECHS DI loop plays afterward. Implementation commit `78073f0a6abc0bbe8b0d27855567ac66c7741e06` "
    "is published on upstream `main`. The coarse timer does not prove glitch-free "
    "physical playback."
)
CHECKLIST_MANUAL_OLD = (
    "- [ ] Manual listening, physical XR1 comparison, installed-firmware confirmation, "
    "physical Windows endpoint playback, and sustained Android/Linux/Windows "
    "target-device timing remain open."
)
CHECKLIST_MANUAL_NEW = (
    "- [ ] Manual listening during maximum-size browser base-slot loading and layer "
    "staging, physical XR1 comparison, installed-firmware confirmation, physical "
    "Windows endpoint playback, and sustained Android/Linux/Windows target-device "
    "timing remain open."
)

LATENCY_HEADING = "## XR1-inspired Phrase Looper bounded browser base-slot import — 2026-12-13"
LATENCY_SECTION = f"""{LATENCY_HEADING}

This is a project-authored storage/control-path change, not a new DSP effect. It adds
no algorithmic latency or DSP load. The browser validates the IEEE float WAV in a
view over the transferred file, then the AudioWorklet copies at most 1,024 samples
(4 KiB) per process callback into a temporary WASM scratch buffer. Once complete, it
uses the existing stopped-loop load operation to commit the samples. Play and other
loop edits are rejected while the import is pending. The Windows host and native
slot-loading paths were not changed; their existing file preparation remains before
playback.

`make -s web-test-phrase-looper` passes with the prerecorded Guitar-TECHS DI in
HeadlessChrome 151. For the maximum 192,000-frame stereo file at 48 kHz with
128-frame callbacks, import completed 375 chunks in 997.855 ms. Peak live payload
was 3,072,044 B: the transferred 1,536,044 B WAV plus 1,536,000 B WASM scratch.
The fixed browser Phrase Looper memory remained 3,072,216 B. The test confirmed Play
was rejected while import was pending, then verified post-load guitar playback.

The latest run reported 6 ms total chunk-copy/commit time, 1 ms maximum chunk copy,
1 ms final commit, and 37.5% of the 2.667 ms callback budget for both the maximum
chunk and the whole callback. All browser timing uses a 1 ms fallback timer, so these
figures are coarse and do not establish deadline margin or glitch-free physical
playback. `transientBufferBytes` counts the WAV and explicit scratch payload only;
WebAssembly linear-memory high-water growth/retention after `_free` was not measured.
Physical listening and Android/Linux/Windows target-device timing remain manual.
"""


def load_state() -> dict[str, object]:
    return json.loads(STATE_PATH.read_text(encoding="utf-8"))


def get_implementation_commit(state: dict[str, object]) -> str:
    if state.get("current_checkpoint", {}).get("name") == CHECKPOINT:
        commit = str(state.get("previous_checkpoint_commit", ""))
    else:
        commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip()
    if commit != IMPLEMENTATION_COMMIT:
        raise SystemExit(
            f"expected published base-import implementation {IMPLEMENTATION_COMMIT}, got {commit}"
        )
    return commit


def replace_fragment(text: str, old: str, new: str, label: str) -> str:
    if new in text:
        return text
    count = text.count(old)
    if count == 1:
        return text.replace(old, new, 1)
    raise SystemExit(f"expected exactly one old or updated {label}; found old={count}")


def update_docs(commit: str) -> dict[Path, str]:
    updated: dict[Path, str] = {}

    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    updated[readme] = replace_fragment(text, README_OLD, README_NEW, "README performance paragraph")

    brand = ROOT / "brand/XRECER.md"
    text = brand.read_text(encoding="utf-8")
    text = replace_fragment(text, BRAND_OLD, BRAND_NEW, "XR1 layer-transfer wording")
    brand_base_old = "controls backed by IndexedDB. "
    brand_base_new = brand_base_old + BRAND_BASE_IMPORT + " "
    text = replace_fragment(text, brand_base_old, brand_base_new, "XR1 browser slot controls")
    updated[brand] = text

    comparison = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
    text = comparison.read_text(encoding="utf-8")
    updated[comparison] = replace_fragment(text, FLAGSHIP_OLD, FLAGSHIP_NEW, "XR1 comparison transfer measurements")

    matrix = ROOT / "EFFECTS_MATRIX.md"
    text = matrix.read_text(encoding="utf-8")
    updated[matrix] = replace_fragment(text, MATRIX_OLD, MATRIX_NEW, "Phrase Looper matrix memory record")

    web_index = ROOT / "web/index.html"
    text = web_index.read_text(encoding="utf-8")
    updated[web_index] = replace_fragment(text, HTML_OLD, HTML_NEW, "browser slot-transfer help")

    checklist = ROOT / "IMPLEMENTATION_CHECKLIST.md"
    text = checklist.read_text(encoding="utf-8")
    text = replace_fragment(text, CHECKLIST_OLD, CHECKLIST_NEW, "base-slot implementation checklist")
    text = replace_fragment(text, CHECKLIST_MANUAL_OLD, CHECKLIST_MANUAL_NEW, "manual looper checks")
    updated[checklist] = text

    latency = ROOT / "LATENCY_AND_QUALITY.md"
    text = latency.read_text(encoding="utf-8")
    if LATENCY_HEADING in text:
        if LATENCY_SECTION.strip() not in text:
            raise SystemExit("base-import latency section exists but differs; inspect before updating")
        updated[latency] = text
    else:
        updated[latency] = text.rstrip() + "\n\n" + LATENCY_SECTION

    return updated


def update_state(state: dict[str, object], commit: str) -> dict[str, object]:
    result = copy.deepcopy(state)
    current = result.get("current_checkpoint", {})
    latest = result.get("latest_audit", {})
    completed = result.get("completed_checkpoints", [])
    queued = result.get("next_research", [])
    active = result.get("active_goal_checkpoints", [])
    if current.get("name") == CHECKPOINT and latest.get("name") == CHECKPOINT:
        verify_state(result, commit)
        return result
    if current.get("name") != PREVIOUS_CHECKPOINT or latest.get("name") != PREVIOUS_CHECKPOINT:
        raise SystemExit("current research item changed; inspect before applying")
    if not isinstance(completed, list) or len(completed) != 217 or completed[-1].get("name") != PREVIOUS_CHECKPOINT:
        raise SystemExit("expected 217 completed checkpoints ending at Phrase Looper layers")
    if not isinstance(queued, list) or len(queued) != 19:
        raise SystemExit("expected to preserve all 19 queued research items")
    if not isinstance(active, list):
        raise SystemExit("active goal checkpoint list is invalid")

    source_urls = [source.get("url") for source in latest.get("official_sources", [])]
    if source_urls != SOURCE_URLS:
        raise SystemExit("official XR1 source list changed; inspect before updating")

    old_current = copy.deepcopy(current)
    audit = copy.deepcopy(latest)
    audit.update(
        {
            "name": CHECKPOINT,
            "date": "2026-12-13",
            "feature": (
                "Bounded browser base WAV-slot import for existing Phrase Looper ID 60; "
                "no new DSP effect, picker row, or active-model-count change."
            ),
            "project_controls": (
                str(audit.get("project_controls", "")) + " Browser base Load Slot also transfers "
                "the original WAV without a second decoded sample-data buffer and writes at most "
                "1,024 samples per AudioWorklet callback. Its maximum stereo import spans 375 "
                "callbacks and uses 3,072,044 B of transferred WAV plus WASM scratch payload."
            ),
            "status": (
                f"Implementation commit {commit} is published on upstream origin/main and verified "
                "at zero ahead/behind. Native and HeadlessChrome/WASM local-guitar tests pass; "
                "browser import copies at most 1,024 samples per callback, blocks Play while pending, "
                "and retains fixed Phrase Looper memory. Documentation/research checks are recorded "
                "in this checkpoint; the 1 ms timer fallback remains too coarse to prove physical "
                "glitch-free behavior."
            ),
            "verification": {
                **audit.get("verification", {}),
                "browser": (
                    str(audit.get("verification", {}).get("browser", "")) + " Base Load Slot now "
                    "transfers the original WAV without a second decoded sample-data buffer and copies "
                    "at most 1,024 samples per AudioWorklet callback. The maximum stereo file completes "
                    "375 chunks in 997.855 ms at 48 kHz/128 frames, uses 3,072,044 B of transferred "
                    "WAV+scratch payload, and leaves fixed browser looper memory at 3,072,216 B. The "
                    "latest 1 ms-fallback run reports 6 ms total copy/commit CPU time, 37.5% maximum "
                    "chunk/commit/full-callback budget share, rejects Play while loading, and verifies "
                    "post-load Guitar-TECHS DI playback. This timer resolution does not prove glitch-free "
                    "device playback."
                ),
                "performance": (
                    str(audit.get("verification", {}).get("performance", "")) + " Browser base import "
                    "uses 375 bounded callbacks for a 192,000-frame stereo loop; the 3,072,044 B figure "
                    "counts the transferred 1,536,044 B WAV and 1,536,000 B WASM scratch. The 1 ms timer "
                    "fallback makes callback and summed-copy figures coarse; WebAssembly linear-memory "
                    "high-water growth/retention after freeing scratch was not measured."
                ),
                "memory_latency": (
                    str(audit.get("verification", {}).get("memory_latency", "")) + " Browser fixed "
                    "Phrase Looper effect memory remains 3,072,216 B before optional layers. Base-slot "
                    "import adds no DSP or fixed algorithmic latency; its explicit transient payload is "
                    "3,072,044 B at maximum stereo capacity."
                ),
                "documentation": (
                    str(audit.get("verification", {}).get("documentation", "")) + " The base-import "
                    "README, model/comparison/matrix records, browser help, implementation checklist, "
                    "and latency note are synchronized; `make -s test-docs`, `make -s research-verify`, "
                    "`jq empty research-state.json`, and `git diff --check` pass."
                ),
            },
            "remaining": [
                "Manual listening during maximum-size browser base-slot loading and layer staging, physical Windows endpoint playback, and sustained Android/Linux/Windows target-device timing remain open; the 1 ms timer does not prove glitch-free behavior.",
                "XR1 Loop File format, channel layout, preset linkage, four-minute project support, and installed firmware remain unspecified; no XR1 file/DSP/latency/sound parity is claimed.",
                "Continue the exact-model XRecer XR1 V1.1 effect/control gap audit and implement the next distinct feature only where current documentation supports a useful testable gap.",
            ],
            "qualification": (
                "This checkpoint improves only the browser import path for the project-authored Phrase Looper "
                "WAV slots. It does not transfer project format, limits, resource measurements, or behavior "
                "to XR1. The XR1 manual revision is not installed-firmware evidence. No XR1 format, DSP, "
                "latency, sound, or UI parity is claimed; no new active model or picker row was added."
            ),
        }
    )

    current = {
        "name": CHECKPOINT,
        "date": "2026-12-13",
        "category": "Loop & performance",
        "picker_index": 60,
        "display_number": 61,
        "status": audit["status"],
    }
    result["previous_checkpoint"] = old_current
    result["current_checkpoint"] = current
    result["latest_audit"] = audit
    result["completed_checkpoints"].append(copy.deepcopy(audit))
    result["previous_checkpoint_commit"] = commit
    result["continuation_cursor"] = {
        "task": "Flagship effects implementation and capability audit",
        "next_device": "XRecer XR1",
        "next_feature": (
            "Continue the exact-model XRecer XR1 V1.1 effect/control gap audit from current manufacturer "
            "documentation; implement the next distinct useful gap only where the evidence supports one. "
            "Keep Loop File encoding, channel layout, installed firmware, and four-minute project capacity unknown."
        ),
        "qualification": (
            "The existing project WAV slots support one base loop plus up to four saved-file layers. "
            "Browser base and layer transfers use 1,024-sample chunks; the timing fallback is 1 ms and "
            "does not prove glitch-free physical playback. Preserve the independent expression-volume, "
            "footswitch-display, capability, general-research, and manual-check queues."
        ),
    }
    active_matches = [item for item in result["active_goal_checkpoints"] if item.get("name") == ACTIVE_CHECKPOINT]
    if len(active_matches) != 1:
        raise SystemExit("expected exactly one matching active goal checkpoint")
    active_matches[0]["status"] = audit["status"]
    active_matches[0]["remaining"] = copy.deepcopy(audit["remaining"])
    active_matches[0]["qualification"] = audit["qualification"]
    result["updated"] = "2026-12-13"
    return result


def verify_state(state: dict[str, object], commit: str) -> None:
    if state.get("current_checkpoint", {}).get("name") != CHECKPOINT:
        raise SystemExit("current checkpoint was not updated")
    if state.get("latest_audit", {}).get("name") != CHECKPOINT:
        raise SystemExit("latest audit was not updated")
    if state.get("previous_checkpoint_commit") != commit:
        raise SystemExit("implementation commit does not match the ledger")
    completed = state.get("completed_checkpoints", [])
    if not isinstance(completed, list) or len(completed) != 218 or completed[-1].get("name") != CHECKPOINT:
        raise SystemExit("completed checkpoint history is inconsistent")
    if len(state.get("next_research", [])) != 19:
        raise SystemExit("the independent 19-item research queue changed")
    if [source.get("url") for source in state["latest_audit"].get("official_sources", [])] != SOURCE_URLS:
        raise SystemExit("official XR1 sources were not preserved")
    active = [item for item in state.get("active_goal_checkpoints", []) if item.get("name") == ACTIVE_CHECKPOINT]
    if len(active) != 1 or "browser import copies" not in active[0].get("status", "").lower():
        raise SystemExit("active goal checkpoint status was not synchronized")


def write_atomically(path: Path, content: str) -> None:
    temporary_path: str | None = None
    try:
        descriptor, temporary_path = tempfile.mkstemp(
            prefix=f".{path.name}.xr1-base-import.", suffix=".tmp", dir=path.parent
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            output.write(content)
            output.flush()
            os.fsync(output.fileno())
        os.chmod(temporary_path, path.stat().st_mode)
        os.replace(temporary_path, path)
    finally:
        if temporary_path and os.path.exists(temporary_path):
            os.unlink(temporary_path)


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in {"plan", "apply", "verify"}:
        raise SystemExit("usage: record_xr1_phrase_looper_base_import_checkpoint.py plan|apply|verify")
    mode = sys.argv[1]
    state = load_state()
    commit = get_implementation_commit(state)
    docs = update_docs(commit)
    updated_state = update_state(state, commit)
    state_text = json.dumps(updated_state, ensure_ascii=False, indent=2) + "\n"
    outputs = {**docs, STATE_PATH: state_text}

    if mode == "plan":
        changed = [path for path, content in outputs.items() if path.read_text(encoding="utf-8") != content]
        print(f"Implementation commit: {commit}")
        print(f"Research checkpoint: {PREVIOUS_CHECKPOINT} -> {CHECKPOINT}")
        print("Maximum browser import: 375 chunks, 3,072,044 B transient payload, 997.855 ms")
        print(f"Completed research checkpoints: {len(updated_state['completed_checkpoints'])}")
        print(f"Queued research items preserved: {len(updated_state['next_research'])}")
        if changed:
            print("Files to update:")
            for path in changed:
                print(f"  {path.relative_to(ROOT)}")
        else:
            print("Documentation and research ledger are already synchronized.")
        return

    if mode == "verify":
        verify_state(state, commit)
        pending = [path.relative_to(ROOT) for path, content in outputs.items()
                   if path.read_text(encoding="utf-8") != content]
        if pending:
            raise SystemExit(f"documentation is not synchronized: {', '.join(map(str, pending))}")
        print("XR1 Phrase Looper base-import documentation and ledger verified; 19 queued items preserved.")
        return

    for path, content in outputs.items():
        if path.read_text(encoding="utf-8") != content:
            write_atomically(path, content)
    verify_state(load_state(), commit)
    print("Applied synchronized base-import documentation and research-state checkpoint.")


if __name__ == "__main__":
    main()
