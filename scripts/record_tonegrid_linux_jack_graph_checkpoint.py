#!/usr/bin/env python3
"""Record the published Linux JACK prepared-graph bridge in ToneGrid research."""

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
DATE = "2026-12-16"
NAME = "ToneGrid source adoption — Linux JACK prepared-preset-graph bridge"
LIVE_NAME = "ToneGrid source adoption — Linux JACK live preset/scene CLI host"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
IMPLEMENTATION_COMMIT = "379f5454c519c64368d6ad29764d92ce7cc80920"
LIVE_HOST_COMMIT = "f15d5292dc176307e0e008fef820cdb6b1fad727"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_URL = (
    f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}"
)
REPOSITORY_COMMIT_URL = (
    f"https://github.com/kokizzu/multifx/commit/{IMPLEMENTATION_COMMIT}"
)
LIVE_HOST_COMMIT_URL = (
    f"https://github.com/kokizzu/multifx/commit/{LIVE_HOST_COMMIT}"
)
OLD_HOST_REMAINING = (
    "WASAPI device-rate adaptation is published at capture/render boundaries "
    "around a fixed 48 kHz float32 engine. The Android Oboe callback adapter "
    "and Linux JACK/PipeWire one-effect CLI host are published; full Android "
    "app/SDK/device integration, Linux preset-graph and real-server routing, "
    "physical Windows endpoint playback, sustained device-clock drift behavior, "
    "and physical round-trip latency remain open."
)
NEW_HOST_REMAINING = (
    "WASAPI device-rate adaptation is published at capture/render boundaries "
    "around a fixed 48 kHz float32 engine. The Android Oboe callback adapter "
    "and Linux JACK/PipeWire one-effect CLI host are published; Linux also has "
    "a portable prepared-preset-graph callback bridge, but live CLI preset/scene "
    "selection and real-server routing are unverified. Full Android app/SDK/device "
    "integration, physical Windows endpoint playback, sustained device-clock "
    "drift behavior, and physical round-trip latency remain open."
)
LIVE_HOST_REMAINING = (
    "WASAPI device-rate adaptation is published at capture/render boundaries "
    "around a fixed 48 kHz float32 engine. Linux now has a JACK CLI host for "
    "saved preset graphs with preset loading, initial scene selection/listing, "
    "and stdin base/scene/bypass commands. Graph changes are prepared on the "
    "control thread, use a 256-frame crossfade and bounded eight-second "
    "delay-tail drain, and leave the active graph running when rejected. "
    "Automated local-DI coverage passes, but no interactive live session, "
    "JACK/PipeWire server, or physical device route was tested. Full Android "
    "app/SDK/device integration, physical Windows endpoint playback, sustained "
    "device-clock drift behavior, and physical round-trip latency remain open."
)
ROADMAP_STATUS_SUFFIX = (
    f"The portable Linux preset-graph callback bridge is published in "
    f"{IMPLEMENTATION_COMMIT}; the CLI still uses its single-effect UI, and no "
    "JACK/PipeWire server or physical device route has been verified. Android "
    "app/device integration, live Linux preset/scene selection, physical Windows "
    "endpoint behavior, and complete cross-platform preset switching remain open."
)
LIVE_ROADMAP_STATUS_SUFFIX = (
    f"Linux live preset/scene CLI support is published in {LIVE_HOST_COMMIT} "
    "and passes portable local-DI tests. No interactive CLI session, running "
    "JACK/PipeWire server, or physical device route has been verified. Android "
    "app/device integration, physical Windows endpoint behavior, and complete "
    "cross-platform preset/scene workflows remain open."
)
OLD_JAM_REMAINING = (
    "Decide whether JAM and LEARN modules belong in TabletFX scope; only human "
    "listening and target-device checks should remain after in-scope automation "
    "is complete."
)
NEW_JAM_REMAINING = (
    "Implement independently authored JAM practice/scale and LEARN "
    "learning-catalogue workflows; keep this open until automated tests and "
    "manual verification cover both. Do not copy or redistribute ToneGrid "
    "lesson/media content, and do not claim full product or content parity."
)
JAM_STATUS_SUFFIX = (
    "JAM and LEARN are explicit, independently authored workflow goals, not "
    "scope decisions; both remain unimplemented. Do not copy or redistribute "
    "ToneGrid lesson/media content, and do not claim full product or content parity."
)
LEGACY_JAM_SCOPE_ITEMS = [
    (
        "ToneGrid source adoption — bounded browser processed-take recorder",
        "Finish the broader saved 13-slot preset/scene and NAM browser/host integration; retain calibration/provenance, optional VST3/TONE3000 review, and JAM/LEARN scope decisions.",
        "Finish the broader saved 13-slot preset/scene and NAM browser/host integration; retain calibration/provenance and optional VST3/TONE3000 review, and implement independently authored JAM/LEARN workflows without copying or redistributing ToneGrid lesson/media content.",
    ),
    (
        "ToneGrid source adoption — native NAM Amp EQ and Amp Normalization",
        "Implement device-rate adaptation, input calibration/model compensation, model provenance, and the general-session recorder where in scope; continue separate VST3/TONE3000 license/security review and decide JAM/LEARN scope.",
        "Implement device-rate adaptation, input calibration/model compensation, model provenance, and the general-session recorder where in scope; continue separate VST3/TONE3000 license/security review; also implement independently authored JAM/LEARN workflows without copying or redistributing ToneGrid lesson/media content.",
    ),
    (
        "ToneGrid source adoption — native NAM A2 runtime",
        "Complete 13-slot presets, session recording, and any in-scope JAM/LEARN, VST3, or TONE3000 work after their scope and license/security checks.",
        "Complete 13-slot presets and session recording; implement independently authored JAM/LEARN workflows without copying or redistributing ToneGrid lesson/media content; review optional VST3/TONE3000 scope, licensing, and security separately.",
    ),
]

SOURCES = [
    TONEGRID_URL,
    REPOSITORY_COMMIT_URL,
    f"https://github.com/kokizzu/multifx/blob/{IMPLEMENTATION_COMMIT}/include/tabletfx/audio/linux_jack_preset_graph_bridge.hpp",
    f"https://github.com/kokizzu/multifx/blob/{IMPLEMENTATION_COMMIT}/src/audio/linux_jack_preset_graph_bridge.cpp",
    f"https://github.com/kokizzu/multifx/blob/{IMPLEMENTATION_COMMIT}/tests/test_linux_jack_preset_graph_bridge.cpp",
]

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "Portable Linux host callback test on a Ryzen 9 5950X using the local "
        "prerecorded Guitar-TECHS 48 kHz stereo DI. No running JACK/PipeWire "
        "server, physical interface, or live audio device was used."
    ),
    "feature": (
        "Project-authored planar-float32 Linux JACK adapter for the native "
        "prepared preset graph; a portable callback bridge, not ToneGrid DSP "
        "or application parity."
    ),
    "category": "host integration",
    "documented_controls": (
        "The pinned ToneGrid source describes a desktop guitar pedalboard and "
        "a flexible pedal graph. This checkpoint adopts no ToneGrid code, "
        "preset, graphic, or other asset."
    ),
    "project_controls": (
        "The bridge prepares the graph and reusable mono/stereo buffers before "
        "callbacks. A control-thread request selects a preset scene through the "
        "existing graph runtime; callback processing only moves planar float32 "
        "samples through bounded preallocated interleaved float32 workspaces. "
        "The callback performs no allocation, lock, logging, I/O, or graph "
        "destruction; the control thread reclaims retired state. Internal effects "
        "stay float32 with no per-effect PCM, ADC, or DAC conversion. JACK/server "
        "owns physical endpoint conversion. The portable CLI still uses its "
        "original single-effect UI and does not expose live preset/scene selection."
    ),
    "verification": {
        "native_contract": (
            "make -s test-linux-jack-preset-graph passes 1/1 using local "
            "prerecorded 48 kHz stereo Guitar-TECHS DI. It checks base-to-scene "
            "processing without silent blocks, bounded sample continuity, zero "
            "callback allocations, unsupported replacement rejection without "
            "active-graph mutation, delay-tail-policy rejection, and oversized "
            "callback handling. This is a portable bridge test, not a live JACK "
            "or PipeWire server test."
        ),
        "performance": (
            "Ryzen 9 5950X Release build, 48 kHz stereo/128-frame callbacks "
            "(2.667 ms deadline), 64 warm-up plus 2,000 measured calls on the "
            "local prerecorded DI: p50/p95/p99/p99.9/max are 390/410/450/580/4,960 "
            "ns, or 0.01463/0.01538/0.01688/0.02175/0.18600% of the deadline; "
            "0/2,000 deadline misses and zero callback allocations. The scene "
            "switch test's maximum adjacent-sample delta is 0.01274487. Bridge "
            "workspace is 8,192 B and total known bridge-plus-graph route memory "
            "is 22,213 B; neither count includes JACK/server/device memory. These "
            "are portable desktop measurements, not live-server or hardware latency."
        ),
        "host_group": (
            "make -s test-linux-jack-host passes 3/3. These portable host tests "
            "do not start a JACK/PipeWire server."
        ),
        "audio_boundary": (
            "The bridge accepts planar float32 from JACK and only interleaves "
            "into preallocated float32 graph buffers and deinterleaves the float32 "
            "result. There is one endpoint-format boundary around the graph; "
            "per-effect ADC/DAC or PCM conversions are absent."
        ),
        "documentation": (
            "README.md and IMPLEMENTATION_CHECKLIST.md record the metrics and "
            "the distinction between this callback contract, the single-effect "
            "CLI, and untested server/device routing."
        ),
    },
    "remaining": [
        "Integrate this bridge into apps/linux_jack_host.cpp with live saved-preset and scene selection, file loading, and control-thread graph preparation/reclamation; verify the flow through the CLI.",
        "Run the host with JACK and PipeWire servers and physical audio devices. Verify device negotiation, disconnect/recovery, no-gap preset/effect switching, endpoint latency, and callback load on real routes.",
        "Repeat timing under a controlled quiet-host window and perform manual listening; the current callback benchmark is a portable prerecorded-audio test only.",
    ],
    "official_source": {"urls": SOURCES},
    "source_urls": SOURCES,
    "qualification": (
        "The implementation commit publishes a reusable portable callback "
        "bridge and automated local-DI tests, not a running JACK/PipeWire server, "
        "real-device integration, or live CLI preset picker. ToneGrid's "
        "application code is AGPL-3.0-only and separate content retains separate "
        "terms; this project independently authors its implementation and copies "
        "no ToneGrid code or assets."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Linux preset-graph bridge implementation {IMPLEMENTATION_COMMIT} is "
        "published and verified on origin/main. Portable bridge, prerecorded "
        "audio, allocation, continuity, and callback-load checks pass. Live CLI "
        "preset/scene selection, real-server/device routing, and physical latency "
        "remain open."
    ),
}

LIVE_SOURCES = [
    TONEGRID_URL,
    LIVE_HOST_COMMIT_URL,
    f"https://github.com/kokizzu/multifx/blob/{LIVE_HOST_COMMIT}/apps/linux_jack_host.cpp",
    f"https://github.com/kokizzu/multifx/blob/{LIVE_HOST_COMMIT}/apps/linux_jack_host_control.hpp",
    f"https://github.com/kokizzu/multifx/blob/{LIVE_HOST_COMMIT}/tests/test_linux_jack_host_control.cpp",
    f"https://github.com/kokizzu/multifx/blob/{LIVE_HOST_COMMIT}/tests/fixtures/linux_jack_host_cli.preset.json",
]

LIVE_RECORD: dict[str, object] = {
    "name": LIVE_NAME,
    "date": DATE,
    "device": (
        "Portable Linux JACK-host tests using local prerecorded Guitar-TECHS "
        "DI. No running JACK/PipeWire server, interactive live CLI session, "
        "physical interface, or audio device was tested."
    ),
    "feature": (
        "Live Linux CLI preset and scene control over the prepared native "
        "preset-graph bridge; this is host integration, not ToneGrid DSP or "
        "application parity."
    ),
    "category": "host integration",
    "documented_controls": (
        "ToneGrid's pinned source includes a flexible pedal graph and local "
        "preset workflows. This implementation is independently authored and "
        "does not copy ToneGrid code, presets, graphics, lessons, or media."
    ),
    "project_controls": (
        "The CLI loads and validates a saved preset before activating JACK, "
        "can list its scenes, and can select an initial scene. Stdin commands "
        "select the base preset, select a saved scene, or enable/bypass a stage. "
        "Graph preparation and retired-state reclamation stay on the control "
        "thread. Accepted changes use the existing 256-frame crossfade and a "
        "bounded eight-second delay-tail drain with a 100 ms quiet window; "
        "rejected changes leave the active graph running. Audio processing stays "
        "float32 between the JACK endpoint boundary and effects, with no "
        "per-effect ADC/DAC or PCM conversion."
    ),
    "verification": {
        "portable_host_tests": (
            "Root reports make -s test-linux-jack-host passing 7/7 and "
            "make -s test-linux-jack-preset-graph passing 1/1 with local "
            "prerecorded Guitar-TECHS DI, no silent transition blocks, zero "
            "callback allocations, and 0/2,000 deadline misses. The tests do "
            "not start a JACK/PipeWire server or exercise live stdin against a "
            "physical route."
        ),
        "performance": (
            "48 kHz stereo/128-frame callback (2.667 ms deadline), 2,000 "
            "measured calls on local prerecorded guitar: p50/p95/p99/p99.9/max "
            "are 310/330/370/500/930 ns, or "
            "0.01162/0.01238/0.01388/0.01875/0.03488% of the deadline; "
            "0/2,000 misses and zero callback allocations. The graph-transition "
            "input/output RMS is 0.04822770/0.16002680. Workspace is 8,192 B and "
            "the known bridge-plus-graph route is 22,213 B; neither includes the "
            "JACK server or device. This is a portable callback measurement, not "
            "live CLI or hardware latency."
        ),
        "switch_policy": (
            "Saved preset loading happens before JACK activation. Scene and "
            "stage-bypass requests are prepared off callback; accepted changes "
            "crossfade over 256 frames, with delay tails limited to an eight-second "
            "drain and 100 ms quiet window. Unsupported requests preserve the "
            "active graph."
        ),
        "audio_boundary": (
            "JACK supplies planar float32. The bridge uses preallocated float32 "
            "interleaving workspaces and the preset graph remains float32; device "
            "conversion belongs at the JACK/server endpoints and no per-effect "
            "PCM, ADC, or DAC conversion occurs."
        ),
    },
    "remaining": [
        "Manually run the saved-preset, initial-scene, base/scene, and stage-bypass CLI flow with a JACK/PipeWire server and physical interface; confirm routing, no-gap switching, delay-tail behavior, and recovery after route changes.",
        "Measure physical round-trip latency and sustained CPU/memory on real Linux audio hardware, and perform manual listening. Portable prerecorded-DI callback tests do not establish endpoint behavior.",
        "Expand the currently supported native preset stage/parameter subset before treating the host as a complete 13-slot ToneGrid-style pedalboard; do not claim full product, content, DSP, or sound parity.",
    ],
    "official_source": {"urls": LIVE_SOURCES},
    "source_urls": LIVE_SOURCES,
    "qualification": (
        "Commit f15d529 adds a live CLI preset/scene/bypass host path and "
        "automated portable tests. No running server, interactive live session, "
        "or physical route was tested. The supported native preset subset is not "
        "the full ToneGrid board. ToneGrid application code is AGPL-3.0-only and "
        "lesson/media and other content keep separate terms; no source, presets, "
        "or assets are copied."
    ),
    "implementation_commit": LIVE_HOST_COMMIT,
    "status": (
        f"Live Linux preset/scene host implementation {LIVE_HOST_COMMIT} is "
        "published and verified on origin/main. Portable host and graph tests "
        "pass with the recorded performance bounds. Running-server, interactive "
        "live CLI, hardware, physical latency, and manual listening checks remain open."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_implementation() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    origin_main = git("rev-parse", "origin/main")
    fetched = git("rev-parse", "FETCH_HEAD")
    if head != origin_main or head != fetched:
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", LIVE_HOST_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def has_matching_record(state: dict[str, object]) -> bool:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [item for item in records if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate Linux JACK graph research records found")
    if not matches:
        return False
    if matches[0] != RECORD:
        raise ValueError("an existing Linux JACK graph record differs; inspect it")
    return True


def has_matching_live_record(state: dict[str, object]) -> bool:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [item for item in records if item.get("name") == LIVE_NAME]
    if len(matches) > 1:
        raise ValueError("duplicate Linux live-host research records found")
    if not matches:
        return False
    if matches[0] != LIVE_RECORD:
        raise ValueError("an existing Linux live-host record differs; inspect it")
    return True


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    current = source.get("current_checkpoint")
    latest = source.get("latest_audit")
    if not isinstance(current, dict) or current.get("name") != CURRENT_CHECKPOINT:
        raise ValueError("current flagship checkpoint changed; inspect before applying")
    if not isinstance(latest, dict) or latest.get("name") != CURRENT_CHECKPOINT:
        raise ValueError("latest audit no longer matches the current checkpoint")
    queue = source.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    records = source.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")
    roadmaps = [item for item in records if item.get("name") == ROADMAP_NAME]
    if len(roadmaps) != 1:
        raise ValueError("expected exactly one ToneGrid adoption roadmap")

    result = copy.deepcopy(source)
    roadmap = next(
        item for item in result["completed_checkpoints"]
        if item.get("name") == ROADMAP_NAME
    )
    remaining = roadmap.get("remaining")
    if not isinstance(remaining, list):
        raise ValueError("ToneGrid roadmap remaining work must remain a list")
    old_matches = [item for item in remaining if item == OLD_HOST_REMAINING]
    new_matches = [item for item in remaining if item == NEW_HOST_REMAINING]
    live_matches = [item for item in remaining if item == LIVE_HOST_REMAINING]
    if (len(old_matches) > 1 or len(new_matches) > 1 or len(live_matches) > 1 or
            sum(bool(matches) for matches in (old_matches, new_matches, live_matches)) > 1):
        raise ValueError("ToneGrid host status is duplicated or inconsistent")
    if old_matches:
        remaining[remaining.index(OLD_HOST_REMAINING)] = LIVE_HOST_REMAINING
    elif new_matches:
        remaining[remaining.index(NEW_HOST_REMAINING)] = LIVE_HOST_REMAINING
    elif not live_matches:
        raise ValueError("ToneGrid host status changed; inspect before applying")

    old_jam_matches = [item for item in remaining if item == OLD_JAM_REMAINING]
    new_jam_matches = [item for item in remaining if item == NEW_JAM_REMAINING]
    if (len(old_jam_matches) > 1 or len(new_jam_matches) > 1 or
            (old_jam_matches and new_jam_matches)):
        raise ValueError("ToneGrid JAM/LEARN scope is duplicated or inconsistent")
    if old_jam_matches:
        remaining[remaining.index(OLD_JAM_REMAINING)] = NEW_JAM_REMAINING
    elif not new_jam_matches:
        raise ValueError("ToneGrid JAM/LEARN roadmap item changed; inspect before applying")

    for record_name, old_item, new_item in LEGACY_JAM_SCOPE_ITEMS:
        named_records = [
            item for item in result["completed_checkpoints"]
            if item.get("name") == record_name
        ]
        if len(named_records) != 1:
            raise ValueError(f"expected exactly one checkpoint named {record_name!r}")
        old_item_matches = [item for item in named_records[0].get("remaining", [])
                            if item == old_item]
        new_item_matches = [item for item in named_records[0].get("remaining", [])
                            if item == new_item]
        if (len(old_item_matches) > 1 or len(new_item_matches) > 1 or
                (old_item_matches and new_item_matches)):
            raise ValueError(f"JAM/LEARN scope text conflicts in {record_name!r}")
        if old_item_matches:
            row = named_records[0]["remaining"]
            row[row.index(old_item)] = new_item
        elif not new_item_matches:
            raise ValueError(f"JAM/LEARN scope item changed in {record_name!r}")

    status = roadmap.get("status")
    if not isinstance(status, str):
        raise ValueError("ToneGrid roadmap status must remain text")
    old_suffix = ROADMAP_STATUS_SUFFIX in status
    live_suffix = LIVE_ROADMAP_STATUS_SUFFIX in status
    if old_suffix and live_suffix:
        raise ValueError("ToneGrid Linux host status contains conflicting suffixes")
    if old_suffix:
        status = status.replace(ROADMAP_STATUS_SUFFIX, LIVE_ROADMAP_STATUS_SUFFIX, 1)
    elif not live_suffix:
        raise ValueError("ToneGrid roadmap has no expected Linux host status")
    if JAM_STATUS_SUFFIX not in status:
        status = status.rstrip() + " " + JAM_STATUS_SUFFIX
    roadmap["status"] = status

    already_recorded = has_matching_record(source)
    if not already_recorded:
        result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    live_already_recorded = has_matching_live_record(source)
    if not live_already_recorded:
        result["completed_checkpoints"].insert(0, copy.deepcopy(LIVE_RECORD))
    result["updated"] = DATE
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


def replace_once(content: str, old: str, new: str, label: str) -> str:
    count = content.count(old)
    if count != 1:
        raise ValueError(f"expected one textual {label} to update, found {count}")
    return content.replace(old, new, 1)


def render_updated_state(
    raw: str, source: dict[str, object], updated: dict[str, object]
) -> str:
    """Apply only the guarded JSON field edits, preserving all other formatting."""
    content = raw
    if not has_matching_record(source):
        marker = '  "completed_checkpoints": [\n'
        if content.count(marker) != 1:
            raise ValueError("could not locate the root completed_checkpoints array")
        encoded_record = json.dumps(RECORD, ensure_ascii=False, indent=2)
        indented_record = "\n".join(
            "    " + line for line in encoded_record.splitlines()
        )
        content = replace_once(
            content,
            marker,
            marker + indented_record + ",\n",
            "completed_checkpoints insertion point",
        )
    if not has_matching_live_record(source):
        marker = '  "completed_checkpoints": [\n'
        if content.count(marker) != 1:
            raise ValueError("could not locate the root completed_checkpoints array")
        encoded_record = json.dumps(LIVE_RECORD, ensure_ascii=False, indent=2)
        indented_record = "\n".join(
            "    " + line for line in encoded_record.splitlines()
        )
        content = replace_once(
            content,
            marker,
            marker + indented_record + ",\n",
            "live-host completed_checkpoints insertion point",
        )

    source_roadmap = next(
        item for item in source["completed_checkpoints"]
        if item.get("name") == ROADMAP_NAME
    )
    updated_roadmap = next(
        item for item in updated["completed_checkpoints"]
        if item.get("name") == ROADMAP_NAME
    )
    source_remaining = source_roadmap["remaining"]
    updated_remaining = updated_roadmap["remaining"]
    if OLD_HOST_REMAINING in source_remaining:
        content = replace_once(
            content,
            json.dumps(OLD_HOST_REMAINING, ensure_ascii=False),
            json.dumps(LIVE_HOST_REMAINING, ensure_ascii=False),
            "ToneGrid roadmap host remaining item",
        )
    elif NEW_HOST_REMAINING in source_remaining:
        content = replace_once(
            content,
            json.dumps(NEW_HOST_REMAINING, ensure_ascii=False),
            json.dumps(LIVE_HOST_REMAINING, ensure_ascii=False),
            "ToneGrid roadmap live-host remaining item",
        )
    elif LIVE_HOST_REMAINING not in source_remaining:
        raise ValueError("ToneGrid host remaining item changed during render")
    if LIVE_HOST_REMAINING not in updated_remaining:
        raise ValueError("updated ToneGrid live-host remaining item is missing")

    if OLD_JAM_REMAINING in source_remaining:
        content = replace_once(
            content,
            json.dumps(OLD_JAM_REMAINING, ensure_ascii=False),
            json.dumps(NEW_JAM_REMAINING, ensure_ascii=False),
            "ToneGrid JAM/LEARN roadmap item",
        )
    elif NEW_JAM_REMAINING not in source_remaining:
        raise ValueError("ToneGrid JAM/LEARN item changed during render")
    elif NEW_JAM_REMAINING not in updated_remaining:
        raise ValueError("updated ToneGrid JAM/LEARN item is missing")

    for record_name, old_item, new_item in LEGACY_JAM_SCOPE_ITEMS:
        source_record = next(
            item for item in source["completed_checkpoints"]
            if item.get("name") == record_name
        )
        source_items = source_record.get("remaining", [])
        if old_item in source_items:
            content = replace_once(
                content,
                json.dumps(old_item, ensure_ascii=False),
                json.dumps(new_item, ensure_ascii=False),
                f"JAM/LEARN work item in {record_name}",
            )
        elif new_item not in source_items:
            raise ValueError(f"JAM/LEARN scope item changed in {record_name!r}")

    source_status = source_roadmap.get("status")
    updated_status = updated_roadmap.get("status")
    if source_status != updated_status:
        content = replace_once(
            content,
            json.dumps(source_status, ensure_ascii=False),
            json.dumps(updated_status, ensure_ascii=False),
            "ToneGrid roadmap status",
        )

    source_date = source.get("updated")
    updated_date = updated.get("updated")
    if source_date != updated_date:
        old_line = f'  "updated": {json.dumps(source_date, ensure_ascii=False)},'
        new_line = f'  "updated": {json.dumps(updated_date, ensure_ascii=False)},'
        content = replace_once(content, old_line, new_line, "root updated date")

    if json.loads(content) != updated:
        raise ValueError("targeted JSON edits do not match the guarded updated state")
    return content


def verify_state() -> None:
    require_published_implementation()
    raw = STATE_PATH.read_text(encoding="utf-8")
    state = json.loads(raw)
    if not has_matching_record(state):
        raise ValueError("Linux JACK graph research record has not been applied")
    if not has_matching_live_record(state):
        raise ValueError("Linux live-host research record has not been applied")
    roadmaps = [
        item for item in state["completed_checkpoints"]
        if item.get("name") == ROADMAP_NAME
    ]
    if len(roadmaps) != 1:
        raise ValueError("ToneGrid adoption roadmap is missing or duplicated")
    if LIVE_HOST_REMAINING not in roadmaps[0].get("remaining", []):
        raise ValueError("ToneGrid roadmap status was not updated for the live host")
    if LIVE_ROADMAP_STATUS_SUFFIX not in roadmaps[0].get("status", ""):
        raise ValueError("ToneGrid roadmap status does not cite the live host")
    if ROADMAP_STATUS_SUFFIX in roadmaps[0].get("status", ""):
        raise ValueError("stale single-effect Linux roadmap status remains")
    if NEW_JAM_REMAINING not in roadmaps[0].get("remaining", []):
        raise ValueError("ToneGrid roadmap does not keep JAM/LEARN work open")
    if JAM_STATUS_SUFFIX not in roadmaps[0].get("status", ""):
        raise ValueError("ToneGrid roadmap does not define JAM/LEARN adoption scope")
    for record_name, _, new_item in LEGACY_JAM_SCOPE_ITEMS:
        matches = [
            item for item in state["completed_checkpoints"]
            if item.get("name") == record_name
        ]
        if len(matches) != 1 or new_item not in matches[0].get("remaining", []):
            raise ValueError(f"JAM/LEARN adoption goal is stale in {record_name!r}")
    print(
        "Verified ToneGrid Linux JACK live-host record; "
        f"completed={len(state['completed_checkpoints'])}, "
        f"queue={len(state['next_research'])}, "
        "both independent cursors are preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_published_implementation()
    raw = STATE_PATH.read_text(encoding="utf-8")
    state = json.loads(raw)
    updated = build_updated_state(state)
    if args.action == "verify":
        verify_state()
    elif args.action == "plan":
        print(f"implementation commit: {LIVE_HOST_COMMIT}")
        print(
            "will record the ToneGrid Linux live host and reconcile roadmap host "
            "and JAM/LEARN items "
            f"({len(state['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])})"
        )
        print(
            "will preserve current checkpoint, latest audit, both independent "
            "cursors, and all 19 queued items; JAM/LEARN remains open pending "
            "implementation and verification"
        )
    else:
        if updated == state:
            print("Linux JACK live-host research record is already applied; no state changed.")
        else:
            write_atomic(STATE_PATH, render_updated_state(raw, state, updated))
            print(f"Appended Linux JACK live-host record for {LIVE_HOST_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
