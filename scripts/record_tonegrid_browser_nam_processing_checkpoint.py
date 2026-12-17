#!/usr/bin/env python3
"""Record the published production browser NAM processing checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-17"
NAME = "ToneGrid source adoption — production browser NAM processing"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
IMPLEMENTATION_COMMIT = "e8549bc2d71764e01ece6e58a7f6cb1228415084"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_URL = f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}"
NAM_FORMAT_URL = "https://neural-amp-modeler.readthedocs.io/en/latest/model-file.html"
OLD_PENDING = (
    "Integrate user-supplied NAM playback into browser/WASM only after a measured "
    "A2 prototype; the bounded metadata-only inspector is published in a separate "
    "Web Worker. For playback, keep model setup, prewarm, and graph retirement off "
    "the AudioWorklet render callback; prove no-gap switching, allocations, latency, "
    "CPU, memory, and safe model provenance within the browser memory cap."
)
NEW_PENDING = (
    "Persist browser NAM assets in validated presets and the local library, then "
    "support model replacement during playback only with a bounded off-callback "
    "prepare/retire policy and measured overlap CPU, memory, tail handling, and "
    "no-gap transitions. Current file load/replacement requires stopped playback "
    "and is not saved with presets. AudioWorklet scheduling and target-device "
    "deadline safety remain unproven."
)
OLD_PROJECT_CONTROLS = (
    "Browser/WASM asset/controller loading and Android app integration remain open."
)
NEW_PROJECT_CONTROLS = (
    "Browser/WASM now supports explicit local NAM file loading and playback; "
    "validated NAM asset persistence in presets/library, controller assignment, "
    "and Android app integration remain open."
)
OLD_DOCUMENTATION_FRAGMENT = (
    "browser/WASM routing and persisted NAM preset slots remain open."
)
NEW_DOCUMENTATION_FRAGMENT = (
    "browser/WASM local NAM playback is published; persisted NAM preset slots "
    "remain open."
)

STATUS = (
    f"Production browser NAM playback is published in {IMPLEMENTATION_COMMIT}. "
    "HeadlessChrome local-guitar tests validate bounded local A2 loading, "
    "in-place Float32 processing, transactional rejection, bypassed safe start, "
    "and 256-frame live enable/bypass transitions without silent blocks or a "
    "Worklet restart. Stopped-only replacement, preset/library asset persistence, "
    "full graph parity, Worklet deadline proof, and physical-device checks remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid source snapshot {TONEGRID_REVISION}; NAM model-file behavior "
        "is checked against the format documentation and the vendored NAM Core."
    ),
    "feature": (
        "Connect supported user-supplied NAM A2 models to the production browser "
        "AudioWorklet and the existing float32 effect chain."
    ),
    "category": "browser NAM processing and effect transitions",
    "documented_controls": (
        "ToneGrid enables NAM A2 Fast. This project supports only the validated "
        "A2 model shapes and host sample rates in its NAM runtime; Mono/Poly "
        "tracking and other architectures are not inferred."
    ),
    "project_controls": (
        "The browser requires an explicit local-file selection, limits input to "
        "16 MiB, validates the supported A2 architecture/rate and any claimed "
        "weights_hash, and displays the exact selected-file SHA-256 when browser "
        "crypto is available. Model construction and prewarm occur while playback "
        "is stopped; a successful load starts bypassed. Live enable/bypass uses "
        "the existing 256-frame transition. NAM processes the existing stereo "
        "Float32 output in place after pedal stages and before output DSP. The "
        "recurrent model advances while bypassed, so bypass still incurs normal "
        "inference CPU. Replacement retires the old model only on the stopped "
        "control path; no extra chain-sized audio buffer or per-effect PCM "
        "conversion is added."
    ),
    "verification": {
        "browser_worklet": (
            "make -s web-test-nam-model-worklet-current passes HeadlessChrome 151 "
            "with the local 48 kHz stereo Guitar-TECHS DI fixture (48,000 frames). "
            "The local A2 file is 665,758 B; load/prewarm took 248.755 ms in this "
            "run. Malformed replacement is rejected without losing the old model. "
            "Enable and bypass each use 256 frames; there are zero silent audible "
            "transition blocks, zero non-finite samples, and no Worklet restart. "
            "Model lower bound is 57,892 B, chain memory rises by 57,908 B, WASM "
            "linear memory stays 120,848,384 B, and no chain-sized audio buffer "
            "is added. The Worklet's 1 ms timer fallback quantizes p50/p95/max to "
            "37.5/37.5/75% in this run and is not a reliable scheduling deadline."
        ),
        "production_c_api": (
            "make -s web-test-nam-chain-current passes 5,000 48 kHz stereo / "
            "128-frame calls against the production C API, with local prerecorded "
            "guitar, transactional malformed/oversize/hash rejection, finite "
            "audible output, and no silent four-block toggle windows. The latest "
            "main-thread measurement is 0.580 ms p50 (21.75%), 1.005 ms p95 "
            "(37.69%), and 5.940 ms max (222.75%) of a 2.667 ms block budget. "
            "The maximum exceeds one budget; the harness excludes Worklet "
            "scheduling and WASM input/output copies. WASM memory remains "
            "100,663,296 B during this harness and the reported model lower bound "
            "is 57,892 B."
        ),
        "continuity_and_platforms": (
            "make -s web-test-effect-switch-continuity-cached passes local-guitar "
            "effect enable/bypass, saved browser scenes, and the supported "
            "native-v2/v3 preset subset with bounded adjacent-sample changes and "
            "no Worklet restart. make -s test-preset-graph-runtime passes 1/1; "
            "make -s test-wasapi-preset-graph-processor passes 1/1, including "
            "zero callback allocations and 0/20,000 graph-transition deadline "
            "misses; make -s test-linux-jack-preset-graph passes 1/1 with zero "
            "callback allocations and 0/2,000 transition deadline misses. These "
            "cover existing supported subsets, not complete 13-slot graph parity "
            "or physical endpoint playback."
        ),
        "audio_boundary": (
            "Browser AudioWorklet input and output use Float32; NAM modifies the "
            "existing output buffer in place. There is no per-effect PCM/float "
            "conversion. Native host requirements keep endpoint PCM decode at "
            "capture and final PCM encode at render, with one shared float32 "
            "stream between effects."
        ),
        "documentation": (
            "make -s test-docs passes with 326 source requirements / 354 tracked "
            "rows; make -s research-verify, the guarded ledger tests, jq JSON "
            "validation, and git diff --check pass after this record is applied."
        ),
    },
    "remaining": [
        "Persist browser NAM assets in validated presets and the local library; current file loading is session-local and replacement requires stopped playback.",
        "Complete the 13-slot preset graph and supported stage/parameter coverage across native, browser/WASM, Windows, Linux, and Android, including measured no-gap transitions and bounded tail policy.",
        "Complete safe cross-platform NAM asset and controller persistence with canonical path confinement, exact-file hashes, creator provenance, and explicit review.",
    ],
    "official_source": {"urls": [TONEGRID_URL, NAM_FORMAT_URL]},
    "source_urls": [TONEGRID_URL, NAM_FORMAT_URL],
    "qualification": (
        "This publishes local browser inference for a limited validated NAM A2 "
        "subset, not ToneGrid application, GUI, catalog, sound, or DSP parity. "
        "The pinned ToneGrid application is AGPL-3.0-only; NAM captures, IRs, "
        "lessons, logos, presets, and other content keep separate terms. No "
        "ToneGrid code or assets are copied or bundled. The test's main-thread "
        "C API timings and millisecond-resolution Worklet readings are not "
        "target-device or hard real-time guarantees."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_implementation() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "origin/main") or head != git("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def records(state: dict[str, object]) -> list[dict[str, object]]:
    value = state.get("completed_checkpoints")
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return value


def roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [item for item in records(state) if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid full-source roadmap")
    return matches[0]


def validate_independent_state(state: dict[str, object]) -> None:
    for key in ("current_checkpoint", "latest_audit"):
        value = state.get(key)
        if not isinstance(value, dict) or value.get("name") != CURRENT_CHECKPOINT:
            raise ValueError(f"{key} changed; preserve its independent cursor")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")


def has_matching_record(state: dict[str, object]) -> bool:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate browser NAM processing records found")
    if not matches:
        return False
    if matches[0] != RECORD:
        raise ValueError("existing browser NAM processing record differs; inspect it")
    current_roadmap = roadmap(state)
    remaining = current_roadmap.get("remaining")
    verification = current_roadmap.get("verification")
    if (
        not isinstance(remaining, list)
        or OLD_PENDING in remaining
        or remaining.count(NEW_PENDING) != 1
        or not isinstance(verification, dict)
        or verification.get("browser_nam_playback") != STATUS
        or current_roadmap.get("status") != ROADMAP_STATUS
    ):
        raise ValueError("the browser NAM roadmap update is incomplete or changed")
    return True


ROADMAP_STATUS = (
    f"Refreshed 2026-12-17 after production browser NAM playback commit "
    f"{IMPLEMENTATION_COMMIT}. Local supported A2 files now load into the "
    "production AudioWorklet and process in the shared Float32 chain; stopped-only "
    "replacement, preset/library NAM asset persistence, full graph coverage, and "
    "real-time/device proof remain open. Source pin, license qualifications, the "
    "independent Fractal checkpoint, both cursors, and all 19 queued items are retained."
)


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_independent_state(source)
    if has_matching_record(source):
        return copy.deepcopy(source)

    current_roadmap = roadmap(source)
    remaining = current_roadmap.get("remaining")
    verification = current_roadmap.get("verification")
    project_controls = current_roadmap.get("project_controls")
    status = current_roadmap.get("status")
    status_history = current_roadmap.get("status_history")
    if not isinstance(remaining, list) or remaining.count(OLD_PENDING) != 1:
        raise ValueError("the exact pending browser NAM roadmap entry changed")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    if not isinstance(project_controls, str) or project_controls.count(OLD_PROJECT_CONTROLS) != 1:
        raise ValueError("ToneGrid roadmap project controls changed")
    if not isinstance(status, str) or not isinstance(status_history, list):
        raise ValueError("ToneGrid roadmap status/history is malformed")

    result = copy.deepcopy(source)
    updated_roadmap = roadmap(result)
    updated_roadmap["remaining"] = [
        NEW_PENDING if item == OLD_PENDING else item
        for item in updated_roadmap["remaining"]
    ]
    updated_roadmap["project_controls"] = project_controls.replace(
        OLD_PROJECT_CONTROLS, NEW_PROJECT_CONTROLS
    )
    updated_roadmap["status_history"].append(status)
    updated_roadmap["status"] = ROADMAP_STATUS
    updated_roadmap["verification"]["browser_nam_playback"] = STATUS

    documentation = updated_roadmap["verification"].get("documentation")
    if not isinstance(documentation, str) or documentation.count(OLD_DOCUMENTATION_FRAGMENT) != 1:
        raise ValueError("ToneGrid roadmap documentation text changed")
    updated_roadmap["verification"]["documentation"] = documentation.replace(
        OLD_DOCUMENTATION_FRAGMENT, NEW_DOCUMENTATION_FRAGMENT
    )

    result["updated"] = DATE
    records(result).insert(0, copy.deepcopy(RECORD))
    return result


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        newline="\n",
        dir=path.parent,
        prefix=f".{path.name}-",
        suffix=".tmp",
        delete=False,
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    if not has_matching_record(state):
        raise ValueError("published browser NAM processing checkpoint is not recorded")
    print(
        "Verified published browser NAM processing; "
        f"completed={len(records(state))}, queue={len(state['next_research'])}, "
        "independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    if action == "verify":
        verify_state()
        return 0
    if has_matching_record(state):
        print("Browser NAM processing checkpoint is already applied; no state changed.")
        return 0
    updated = build_updated_state(state)
    if action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            "will append one browser NAM processing checkpoint "
            f"({len(records(state))} -> {len(records(updated))})"
        )
        print(
            "will retain the 19-item queue and both research cursors; "
            "the pending browser NAM item will narrow to persistence and live replacement"
        )
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded production browser NAM processing for {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
