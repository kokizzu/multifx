#!/usr/bin/env python3
"""Record published native NAM pack import and scan resource measurements."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess

import record_tonegrid_nam_cli_provenance_checkpoint as cli_core
import record_tonegrid_nam_pack_cli_checkpoint as pack_cli
import record_tonegrid_native_nam_pack_checkpoint as native_core


ROOT = native_core.ROOT
STATE_PATH = native_core.STATE_PATH
DATE = "2026-12-21"
NAME = "ToneGrid source adoption — native NAM pack resource benchmark"
COMMIT = "2aaaedcf46027c59fb42ef05524bf84292e1eaa9"
REVISION = native_core.REVISION

MEASUREMENTS = [
    {
        "models": 1,
        "import_wall_ms_median": 38.047,
        "import_thread_cpu_ms_median": 37.200,
        "import_process_rss_peak_bytes_sampled": 9039872,
        "import_rss_growth_bytes_max_sampled": 3788800,
        "scan_wall_ms_median": 17.741,
        "scan_thread_cpu_ms_median": 17.502,
        "scan_process_rss_peak_bytes_sampled": 9039872,
        "scan_rss_growth_bytes_max_sampled": 45056,
    },
    {
        "models": 2,
        "import_wall_ms_median": 68.640,
        "import_thread_cpu_ms_median": 68.566,
        "import_process_rss_peak_bytes_sampled": 9039872,
        "import_rss_growth_bytes_max_sampled": 3366912,
        "scan_wall_ms_median": 35.582,
        "scan_thread_cpu_ms_median": 34.904,
        "scan_process_rss_peak_bytes_sampled": 9048064,
        "scan_rss_growth_bytes_max_sampled": 45056,
    },
    {
        "models": 8,
        "import_wall_ms_median": 290.674,
        "import_thread_cpu_ms_median": 290.310,
        "import_process_rss_peak_bytes_sampled": 9093120,
        "import_rss_growth_bytes_max_sampled": 3334144,
        "scan_wall_ms_median": 141.129,
        "scan_thread_cpu_ms_median": 140.863,
        "scan_process_rss_peak_bytes_sampled": 9093120,
        "scan_rss_growth_bytes_max_sampled": 53248,
    },
]

STATUS = (
    f"Native NAM pack import and complete-scan control-path measurements are "
    f"published in {COMMIT}. On one Linux Ryzen 9 5950X Release host, median "
    "import/scan wall times for 1/2/8 metadata-varied local A2 fixtures are "
    "38.047/68.640/290.674 ms and 17.741/35.582/141.129 ms. Thread CPU "
    "medians are 37.200/68.566/290.310 ms and 17.502/34.904/140.863 ms. "
    "One-millisecond sampled process RSS peaks are 9,039,872/9,039,872/"
    "9,093,120 bytes; short peaks can be missed. This is not a 128-entry or "
    "512 MiB maximum-quota, diverse-model-shape, Windows-performance, or "
    "physical-device result. Pack control paths add 0% audio-callback DSP; "
    "native graphical selection and Android app integration remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "native NAM pack control-path resource measurement",
    "source_revision": {
        "main": REVISION,
        "checked_at": DATE,
        "source": "Source/UserPedalLibrary.h",
    },
    "feature": (
        "Measure native pack import and complete-scan wall time, per-thread CPU, "
        "and sampled process RSS using only repository-local A2 fixture bytes."
    ),
    "workload": {
        "host": "Linux x86_64, AMD Ryzen 9 5950X, Release build",
        "fixture": "Repository-local NeuralAmpModelerCore/example_models/A2.nam, 665758 bytes",
        "variants": "Only the year metadata differs to produce distinct exact hashes; model shape and audio content are otherwise the same.",
        "model_counts": [1, 2, 8],
        "repetitions_per_operation_and_count": 3,
        "rss_sampling_interval_ms": 1,
    },
    "median_measurements": MEASUREMENTS,
    "verification": {
        "linux": (
            "make -s test-nam-model-library-pack-bench passes the isolated CTest "
            "smoke. make -s bench-nam-model-library-pack completes import and "
            "complete scans for 1, 2, and 8 fixtures with three repetitions each."
        ),
        "windows": (
            "make -s test-windows-nam-model-library-pack-bench passes the MinGW "
            "build and Wine control-path smoke. Wine is not physical Windows "
            "performance or device validation."
        ),
        "regressions": (
            "make -s test-nam-model-library and "
            "make -s test-nam-model-library-preset-attachment pass; the latter "
            "retains the local prerecorded Guitar-TECHS prepared handoff checks."
        ),
        "audio_boundary": (
            "Import and scanning stay outside the audio callback and report 0% "
            "audio-callback DSP. They add no audio buffer, endpoint conversion, "
            "effect-stage processing, or switching latency."
        ),
    },
    "limitations": [
        "One desktop CPU and one local A2 model shape were measured.",
        "The largest scenario has 8 entries, below the 128-entry / 512 MiB quota.",
        "One-millisecond RSS sampling can miss shorter working-set peaks; RSS includes the process and runtime baseline.",
        "Windows was compile/Wine smoke-tested only; no physical Windows timing, audio-device, or listening test was performed.",
        "These control-path measurements do not estimate NAM steady-state DSP or callback cost.",
    ],
    "official_sources": [
        f"https://github.com/gbenselum/tonegrid-source/commit/{REVISION}",
        f"https://github.com/gbenselum/tonegrid-source/blob/{REVISION}/Source/UserPedalLibrary.h",
    ],
    "qualification": (
        "This measures Multifx's independently authored pack implementation, not "
        "ToneGrid resource use or performance parity. The benchmark uses no "
        "external captures and copies no ToneGrid code or licensed assets."
    ),
    "implementation_commit": COMMIT,
    "status": STATUS,
}

LIBRARY_STATUS = (
    f"Native slot storage, exact-hash saved-stage assignment, pack import/scan/"
    f"resolve, Windows/Linux CLI import/list/assignment, and native pack "
    f"resource measurements are published; the latest benchmark is {COMMIT}. "
    "The measured 1/2/8-model local-A2 control-path workload and its limits are "
    "recorded separately. Browser IndexedDB has its own pack flow. Native "
    "graphical library workflows, durable calibration/provenance editing, and "
    "Android app support remain open."
)

LIBRARY_NEXT = (
    "Add native graphical per-slot and pack selection where a supported host UI "
    "exists. Bind calibration only to verified durable, machine-local profiles "
    "and integrate the library in an Android app shell when one exists. Keep the "
    "one-active-NAM graph policy until representative live combinations are measured."
)

PACK_STATUS = (
    f"Native transactional content-addressed pack import, scan, exact resolve, "
    f"Windows/Linux CLI import/list/assignment, and off-callback resource "
    f"measurements are published through {COMMIT}. The 1/2/8-model benchmark "
    "uses only metadata-varied copies of one repository-local A2 fixture, three "
    "repetitions per case, and 1 ms sampled process RSS. It does not characterize "
    "maximum quota or diverse model shapes. Import and scan add 0% callback DSP. "
    "Native graphical library selection remains open."
)

PACK_APPENDIX = (
    f" Native pack import and complete-scan resource measurements are published "
    f"in {COMMIT}. The Linux Ryzen 9 5950X Release benchmark used the "
    "repository-local 665,758-byte A2 model with only year metadata varied, "
    "for 1/2/8 entries and three repetitions each. Median import wall/CPU ms "
    "were 38.047/37.200, 68.640/68.566, and 290.674/290.310; scan wall/CPU "
    "ms were 17.741/17.502, 35.582/34.904, and 141.129/140.863. One-ms "
    "sampled process RSS peaks were 9.04/9.04/9.09 MB; observed growth can "
    "miss shorter peaks. This does not cover maximum quota, different model "
    "shapes, physical Windows performance, or device audio. Pack control paths "
    "add 0% callback DSP."
)

PROJECT_APPENDIX = (
    " Native NAM pack import and complete-scan resource benchmarks cover 1/2/8 "
    "metadata-varied local A2 fixtures with three repetitions each; the Linux "
    "Ryzen 9 5950X Release medians and sampled RSS limits are in the dedicated "
    f"checkpoint {COMMIT}. This does not measure maximum-quota or diverse-shape "
    "libraries, physical Windows performance, or NAM callback DSP."
)


def roadmap(state: dict[str, object]) -> dict[str, object]:
    return native_core.roadmap(state)


def validate_applied(state: dict[str, object]) -> dict[str, object]:
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    rows = state.get("completed_checkpoints")
    if not isinstance(rows, list):
        raise ValueError("completed_checkpoints must remain an array")
    matches = [
        row for row in rows
        if isinstance(row, dict) and row.get("name") == NAME
    ]
    if matches != [RECORD]:
        raise ValueError("native NAM pack resource checkpoint is inconsistent")
    target = roadmap(state)
    inventory = target["source_inventory"]
    library = inventory["user_pedal_library"]
    verification = target["verification"]
    if library.get("multifx_status") != LIBRARY_STATUS:
        raise ValueError("user-pedal-library resource status is inconsistent")
    if library.get("next_step") != LIBRARY_NEXT:
        raise ValueError("user-pedal-library next step is inconsistent")
    if verification.get("native_nam_multi_model_packs") != PACK_STATUS:
        raise ValueError("native NAM pack resource status is inconsistent")
    if not isinstance(verification.get("user_pedal_library"), str) or (
        verification["user_pedal_library"].count(PACK_APPENDIX) != 1
    ):
        raise ValueError("pack resource appendix is missing or duplicated")
    controls = target.get("project_controls")
    if not isinstance(controls, str) or controls.count(PROJECT_APPENDIX) != 1:
        raise ValueError("pack resource crosswalk appendix is missing or duplicated")
    if STATUS not in target.get("status", ""):
        raise ValueError("ToneGrid roadmap status does not mention the benchmark")
    return state


def updated(source: dict[str, object]) -> dict[str, object]:
    rows = source.get("completed_checkpoints")
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("completed_checkpoints must remain an array of objects")
    matches = [row for row in rows if row.get("name") == NAME]
    if matches:
        validate_applied(source)
        return copy.deepcopy(source)

    result = pack_cli.updated(source)
    if result.get("next_research") != source.get("next_research"):
        raise ValueError("independent research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor", "current_checkpoint"):
        if result.get(key) != source.get(key):
            raise ValueError(f"independent research state changed: {key}")

    target = roadmap(result)
    inventory = target["source_inventory"]
    library = inventory["user_pedal_library"]
    if library.get("multifx_status") != pack_cli.ASSIGNMENT_LIBRARY_STATUS:
        raise ValueError("user-pedal-library status changed; reconcile before recording")
    if library.get("next_step") != pack_cli.ASSIGNMENT_LIBRARY_NEXT:
        raise ValueError("user-pedal-library next step changed; reconcile before recording")
    library["multifx_status"] = LIBRARY_STATUS
    library["next_step"] = LIBRARY_NEXT

    verification = target["verification"]
    if verification.get("native_nam_multi_model_packs") != pack_cli.ASSIGNMENT_NATIVE_PACK_STATUS:
        raise ValueError("native NAM pack status changed; reconcile before recording")
    verification["native_nam_multi_model_packs"] = PACK_STATUS
    current_library_verification = verification.get("user_pedal_library")
    if not isinstance(current_library_verification, str):
        raise ValueError("user-pedal-library verification must remain a string")
    if PACK_APPENDIX not in current_library_verification:
        current_library_verification += PACK_APPENDIX
    verification["user_pedal_library"] = current_library_verification

    project_controls = target.get("project_controls")
    if not isinstance(project_controls, str):
        raise ValueError("ToneGrid project-controls crosswalk is missing")
    if PROJECT_APPENDIX not in project_controls:
        project_controls += PROJECT_APPENDIX
    target["project_controls"] = project_controls

    old_status = target.get("status")
    history = target.get("status_history")
    if not isinstance(old_status, str) or not isinstance(history, list):
        raise ValueError("ToneGrid status history is malformed")
    if STATUS not in old_status:
        history.append({"date": DATE, "status": old_status})
        target["status"] = old_status + " " + STATUS

    result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    validate_applied(result)
    return result


def run_test() -> None:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    result = updated(state)
    if result["completed_checkpoints"][0] != RECORD:
        raise AssertionError("resource benchmark record was not inserted first")
    if not any(
        row.get("name") == pack_cli.ASSIGNMENT_NAME
        for row in result["completed_checkpoints"]
    ):
        raise AssertionError("the published pack assignment record was not preserved")
    if not any(row.get("name") == pack_cli.NAME for row in result["completed_checkpoints"]):
        raise AssertionError("the published pack CLI record was not preserved")
    if updated(result) != result:
        raise AssertionError("resource benchmark ledger update is not idempotent")
    for key in (
        "next_research",
        "continuation_cursor",
        "capability_audit_cursor",
        "current_checkpoint",
    ):
        if result.get(key) != state.get(key):
            raise AssertionError(f"independent state changed: {key}")
    changed = copy.deepcopy(state)
    roadmap(changed)["source_inventory"]["revision"] = "changed-source"
    try:
        updated(changed)
    except ValueError:
        pass
    else:
        raise AssertionError("changed ToneGrid source revision was accepted")
    changed = copy.deepcopy(state)
    changed["next_research"].append({"unexpected": True})
    try:
        updated(changed)
    except ValueError:
        pass
    else:
        raise AssertionError("changed independent queue was accepted")
    print("ToneGrid native NAM pack resource checkpoint tests passed.")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("plan", "apply", "verify", "test"))
    arguments = parser.parse_args()
    if arguments.stage == "test":
        run_test()
        return 0
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    result = updated(state)
    if arguments.stage == "plan":
        print(f"checkpoint={NAME}")
        print(f"implementation_commit={COMMIT}")
        print(f"completed={len(state['completed_checkpoints'])} -> {len(result['completed_checkpoints'])}")
        print("1/2/8-model medians, exact source revision, queues, and cursors are guarded")
        return 0

    cli_core.require_published(pack_cli.COMMIT)
    for required in (pack_cli.ASSIGNMENT_COMMIT, COMMIT):
        subprocess.run(
            ["git", "merge-base", "--is-ancestor", required, "FETCH_HEAD"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
    if arguments.stage == "apply":
        if result != state:
            cli_core.write_atomic(result)
        print(f"recorded={NAME}")
        print(f"implementation_commit={COMMIT}")
        return 0
    if result != state:
        raise ValueError(f"{NAME} is not recorded exactly")
    print(f"verified={NAME}")
    print(f"completed={len(state['completed_checkpoints'])}")
    print(f"queued={len(state['next_research'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
