#!/usr/bin/env python3
"""Record native Cabinet IR library resource measurements."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile

import record_tonegrid_cabinet_ir_index_checkpoint as index_checkpoint


ROOT = index_checkpoint.ROOT
STATE_PATH = index_checkpoint.STATE_PATH
DATE = "2026-12-21"
NAME = "ToneGrid source adoption — native Cabinet IR library resource benchmark"
IMPLEMENTATION_COMMIT = "6fe8ac8951faf3c651dc15126b0fc86d33fd60f6"
REVISION = index_checkpoint.TONEGRID_MAIN
TREE = index_checkpoint.TONEGRID_TREE

MEASUREMENTS = [
    {
        "entries": 1,
        "wav_bytes_each": 262144,
        "scan_hash_decode": {
            "iterations": 20,
            "wall_ms_per_op": 0.965,
            "thread_cpu_ms_per_op": 0.964,
            "rss_peak_bytes_sampled": 5193728,
        },
        "index_refresh": {
            "iterations": 20,
            "wall_ms_per_op": 2.479,
            "thread_cpu_ms_per_op": 1.165,
            "rss_peak_bytes_sampled": 5423104,
        },
        "index_load": {
            "iterations": 100,
            "wall_ms_per_op": 0.029,
            "thread_cpu_ms_per_op": 0.029,
            "rss_peak_bytes_sampled": 5431296,
        },
    },
    {
        "entries": 8,
        "wav_bytes_each": 262144,
        "scan_hash_decode": {
            "iterations": 8,
            "wall_ms_per_op": 7.369,
            "thread_cpu_ms_per_op": 7.365,
            "rss_peak_bytes_sampled": 5431296,
        },
        "index_refresh": {
            "iterations": 8,
            "wall_ms_per_op": 18.080,
            "thread_cpu_ms_per_op": 7.486,
            "rss_peak_bytes_sampled": 5451776,
        },
        "index_load": {
            "iterations": 100,
            "wall_ms_per_op": 0.070,
            "thread_cpu_ms_per_op": 0.070,
            "rss_peak_bytes_sampled": 5451776,
        },
    },
    {
        "entries": 32,
        "wav_bytes_each": 262144,
        "scan_hash_decode": {
            "iterations": 4,
            "wall_ms_per_op": 28.575,
            "thread_cpu_ms_per_op": 28.561,
            "rss_peak_bytes_sampled": 5468160,
        },
        "index_refresh": {
            "iterations": 4,
            "wall_ms_per_op": 30.732,
            "thread_cpu_ms_per_op": 29.192,
            "rss_peak_bytes_sampled": 5513216,
        },
        "index_load": {
            "iterations": 100,
            "wall_ms_per_op": 0.260,
            "thread_cpu_ms_per_op": 0.259,
            "rss_peak_bytes_sampled": 5513216,
        },
    },
    {
        "entries": 128,
        "wav_bytes_each": 262144,
        "scan_hash_decode": {
            "iterations": 3,
            "wall_ms_per_op": 115.707,
            "thread_cpu_ms_per_op": 115.611,
            "rss_peak_bytes_sampled": 5574656,
        },
        "index_refresh": {
            "iterations": 3,
            "wall_ms_per_op": 118.135,
            "thread_cpu_ms_per_op": 116.617,
            "rss_peak_bytes_sampled": 5758976,
        },
        "index_load": {
            "iterations": 50,
            "wall_ms_per_op": 0.943,
            "thread_cpu_ms_per_op": 0.943,
            "rss_peak_bytes_sampled": 5758976,
        },
    },
]

MAXIMUM_FILE = {
    "wav_bytes": 16777216,
    "audio": "generated 2 s, 192 kHz, stereo Float32; RIFF JUNK padding fills the 16 MiB file bound",
    "scan_hash_decode": {
        "iterations": 20,
        "wall_ms_per_op": 58.369,
        "thread_cpu_ms_per_op": 58.357,
        "rss_peak_bytes_sampled": 25616384,
    },
    "index_refresh": {
        "iterations": 20,
        "wall_ms_per_op": 97.947,
        "thread_cpu_ms_per_op": 58.278,
        "rss_peak_bytes_sampled": 25403392,
    },
    "index_load": {
        "iterations": 100,
        "wall_ms_per_op": 0.029,
        "thread_cpu_ms_per_op": 0.029,
        "rss_peak_bytes_sampled": 25403392,
    },
    "package_create": {
        "iterations": 3,
        "wall_ms_per_op": 171.347,
        "thread_cpu_ms_per_op": 140.956,
        "rss_peak_bytes_sampled": 39108608,
    },
    "package_reuse": {
        "iterations": 3,
        "wall_ms_per_op": 143.070,
        "thread_cpu_ms_per_op": 143.037,
        "rss_peak_bytes_sampled": 39108608,
    },
}

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "native Cabinet IR library control-path resource measurement",
    "source_revision": {
        "main": REVISION,
        "tree": TREE,
        "checked_at": DATE,
        "source": "Source/Content/Cabinets/CabinetFolders.h",
    },
    "feature": (
        "Measure generated local WAV scan/hash/decode, persistent Cabinet IR "
        "index refresh/load, and content-addressed preset packaging paths."
    ),
    "workload": {
        "host": "Linux x86_64, AMD Ryzen 9 5950X, Release build",
        "fixtures": (
            "Generated valid WAV files only; no captured audio, third-party IR, "
            "ToneGrid source, or ToneGrid asset was used. Small files contain "
            "256 decoded Float32 frames and RIFF JUNK padding."
        ),
        "entry_scenarios": "1/8/32/128 entries at 256 KiB each; 128 entries scan 32 MiB total.",
        "maximum_file": MAXIMUM_FILE,
        "repetition_counts": MEASUREMENTS,
        "rss_sampling_interval_ms": 1,
        "cache_state": "Repeated operations use the local page cache; no cold-storage timing is claimed.",
    },
    "measurements": {
        "entry_scenarios": MEASUREMENTS,
        "maximum_file": MAXIMUM_FILE,
    },
    "limits": {
        "per_wav_bytes": 16777216,
        "library_entries": 128,
        "scanned_bytes": 536870912,
        "covered": "The maximum per-file size and maximum entry count were exercised; aggregate scanned bytes were 32 MiB.",
        "not_covered": "The 512 MiB aggregate scanned-byte limit and physical Windows performance were not exercised.",
    },
    "verification": {
        "linux": (
            "make -s test-cabinet-ir-library-bench passes the generated 16 MiB WAV, "
            "scan/hash/decode, persistent-index refresh/load, and content-addressed "
            "create/reuse smoke. make -s bench-cabinet-ir-library completes the "
            "1/8/32/128-entry and maximum-file cases."
        ),
        "library_regressions": (
            "make -s test-cabinet-ir-library-native, "
            "make -s test-cabinet-ir-preset-attachment, and "
            "make -s test-preset-graph-cabinet-ir pass."
        ),
        "windows": (
            "make -s test-windows-cabinet-ir-library-bench passes a MinGW Windows "
            "build and generated-WAV smoke under Wine. This is not physical Windows "
            "performance or filesystem/device verification."
        ),
        "audio_boundary": (
            "All scans, hashing, decoding, index operations, and packaging remain on "
            "the control path: 0% audio-callback DSP, no new audio buffer, no fixed "
            "latency, and no per-effect PCM or ADC/DAC conversion."
        ),
    },
    "limitations": [
        "One Linux CPU and one generated Float32 WAV pattern were measured.",
        "Measurements are repeated warm-page-cache averages from one benchmark invocation, not medians from independent host runs; background load was not isolated.",
        "Sampled process RSS includes the runtime and allocator baseline; allocator reuse and 1 ms sampling mean it is not an exact per-operation allocation peak.",
        "The 128-entry case totals 32 MiB and does not exercise the 512 MiB aggregate scan cap.",
        "Windows was MinGW compile/link and Wine smoke-tested only; physical Windows throughput and filesystem behavior remain unknown.",
    ],
    "official_sources": [
        f"https://github.com/gbenselum/tonegrid-source/commit/{REVISION}",
        f"https://github.com/gbenselum/tonegrid-source/blob/{REVISION}/Source/Content/Cabinets/CabinetFolders.h",
        f"https://github.com/gbenselum/tonegrid-source/blob/{REVISION}/Source/Content/Cabinets/CabinetProcessor.h",
    ],
    "qualification": (
        "This measures Multifx's independently authored native Cabinet IR library, "
        "not ToneGrid resource use or performance parity. ToneGrid is AGPL-3.0-only; "
        "third-party IRs and other content retain separate terms. No ToneGrid code "
        "or assets were copied."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Native Cabinet IR library scan/hash/decode, persistent-index refresh/load, "
        f"and content-addressed packaging measurements are published with implementation "
        f"{IMPLEMENTATION_COMMIT}. The maximum 16 MiB WAV and 128-entry/32 MiB scan "
        "cases pass; the aggregate 512 MiB cap and physical Windows behavior remain "
        "unmeasured. Control-path operations add 0% audio-callback DSP."
    ),
}


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    index_checkpoint.validate_state(source)
    result = copy.deepcopy(source)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        records = result[key]
        matches = [record for record in records if record.get("name") == NAME]
        if len(matches) > 1:
            raise ValueError(f"duplicate {NAME} records found")
        if matches and matches[0] != RECORD:
            raise ValueError(f"existing {NAME} record differs; inspect it")
        if not matches:
            records.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def require_published_implementation() -> None:
    if index_checkpoint.git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = index_checkpoint.git("rev-parse", "HEAD")
    if (head != index_checkpoint.git("rev-parse", "origin/main") or
            head != index_checkpoint.git("rev-parse", "FETCH_HEAD")):
        raise ValueError("fetch and verify the pushed main commit before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )


def write_state_atomically(updated: dict[str, object]) -> None:
    payload = json.dumps(updated, indent=2, ensure_ascii=False) + "\n"
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{STATE_PATH.name}.", suffix=".tmp", dir=STATE_PATH.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as output:
            output.write(payload)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, STATE_PATH)
        directory_fd = os.open(STATE_PATH.parent, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    except BaseException:
        try:
            temporary.unlink()
        except FileNotFoundError:
            pass
        raise


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("plan", "apply", "verify"))
    stage = parser.parse_args().stage
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))

    if stage == "plan":
        planned = build_updated_state(current)
        print(f"Record: {NAME}")
        print(f"Implementation commit: {IMPLEMENTATION_COMMIT}")
        print(f"Completed checkpoints: {len(planned['completed_checkpoints'])}")
        print(f"Active goal checkpoints: {len(planned['active_goal_checkpoints'])}")
        print("Current checkpoint, independent cursors, source pins, and 19 queued items are preserved.")
        return 0

    if stage == "apply":
        require_published_implementation()
        write_state_atomically(build_updated_state(current))
        print(f"Recorded {NAME} in research-state.json.")
        return 0

    updated = build_updated_state(current)
    if updated != current:
        raise ValueError(f"{NAME} is missing from research-state.json")
    print(f"Verified {NAME} in both checkpoint lists.")
    print("Current checkpoint, independent cursors, source pins, and 19 queued items are preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
