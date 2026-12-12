#!/usr/bin/env python3
"""Record the verified browser-only Ogg Opus convolution-IR checkpoint."""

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
EXPECTED_CURRENT = (
    "Fractal FM9-family Delay block 16-second ceiling — project-authored Standard Delay ID 21"
)
EXPECTED_NEXT = (
    "Evaluate safe OPUS IR decoding for native/offline, browser/WASM, and Windows paths "
    "without adding an unreviewed decoder dependency; retain the precise platform/format "
    "gap if support is not practical. Then decide whether the Windows live WASAPI convolution "
    "route can meet callback and memory limits, without claiming live support until measured."
)
NEXT_FEATURE = (
    "Measure whether live Windows WASAPI Convolution Reverb can meet the callback deadline "
    "and memory limits at 48 kHz stereo. Verify the current maximum-length IR path, callback "
    "allocation behavior, and focused host timing; implement a live route only if the measured "
    "design is safe, otherwise record the exact limitation. Do not claim physical endpoint "
    "support without playback verification."
)
NAME = "HeadRush Prime C-Verb — browser-only bounded Ogg Opus IR import"
DATE = "2026-12-12"


def checkpoint(feature_head: str) -> dict:
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            "HeadRush Prime C-Verb, based on the v5.0.0 User Guide; the current v5.2.0 "
            "notes list no C-Verb change, and installed hardware firmware is unknown."
        ),
        "feature": (
            "Add a bounded, single-stream Ogg Opus IR path to browser/WASM C-Verb without "
            "bundling a codec dependency; retain explicit native/offline and Windows decoder gaps."
        ),
        "category": "Reverb",
        "picker_index": 58,
        "display_number": None,
        "documented_controls": (
            "The exact-model Prime v5.0.0 User Guide §4.4.2 / printed p. 25 documents C-Verb "
            "support for WAV/AIF/OPUS, first-two-channel handling for multichannel IRs, one "
            "instance per rig, a 10-second limit, and CPU use that depends on IR length. The "
            "v5.2.0 update notes checked 2026-12-12 list no C-Verb change. The guide does not "
            "state Ogg mapping-family behavior or whether surround layouts are downmixed."
        ),
        "project_controls": (
            "Browser/WASM accepts single-stream Ogg Opus mapping family 0 (mono/stereo) and "
            "family 1 (one to eight channels), at most 8 MiB and 480,000 target-rate frames. "
            "The 12-byte Ogg signature and file-size limit are checked before reading the full "
            "file; CRC, page sequencing, headers, channel mapping, granule duration, and "
            "chaining/multiplexing are checked before decodeAudioData. Multichannel input uses "
            "the first two stored decoded channels without surround downmix. Native/offline "
            "import explicitly rejects Opus."
        ),
        "status": (
            f"Feature implementation commit {feature_head} is verified on upstream origin/main. "
            "Focused native, offline CLI, browser/WASM, MinGW cross-build, docs, and research "
            "checks pass; physical listening and live Windows WASAPI remain open."
        ),
        "verification": {
            "native": (
                "make -s web-test-convolution-ir-opus passes the focused convolution-reverb "
                "CTest (1/1). Native/offline import remains deliberately unsupported; the CLI "
                "regression verifies its explicit browser-only error using a committed synthetic "
                "Opus fixture."
            ),
            "browser": (
                "make -s web-test-convolution-ir-opus passes in HeadlessChrome 151. The picker "
                "loads family-0 mono and family-1 six/eight-channel files, verifies exact "
                "first-two stored-channel selection, and rejects truncated, corrupt, chained, "
                "oversized, and over-10-second inputs. A fake oversized File verifies rejection "
                "before the full-file arrayBuffer read."
            ),
            "windows_cross_build": (
                "make -s windows-cross-build passes all 96 MinGW targets, including the shared "
                "core, WASAPI host, and offline renderer. This verifies compilation, not live "
                "Opus decoding or physical endpoint playback."
            ),
            "memory_performance": (
                "The 0.5-second eight-channel fixture decodes to 768,000 B of AudioBuffer PCM, "
                "then the selected stereo copy occupies 192,000 B. These are buffer dimensions, "
                "not heap profiling. The 8 MiB compressed-file bound is checked before full-file "
                "read. Convolution process-time DSP/state, fixed latency, and callback allocations "
                "are unchanged; import-time CPU was not benchmarked."
            ),
            "documentation": (
                "README.md, AUDIO_COMPATIBILITY.md, LATENCY_AND_QUALITY.md, "
                "IMPLEMENTATION_CHECKLIST.md, and web/index.html record browser-only support, "
                "the no-downmix channel rule, limits, lossy-codec caveat, and platform gaps. "
                "make -s test-docs verifies 330 source requirements and 353 tracked rows."
            ),
        },
        "remaining": [
            "Native/offline Opus import remains unsupported because no portable decoder dependency is bundled.",
            "Live Windows WASAPI convolution and physical endpoint playback are a separate pending measurement.",
            "Opus is lossy and may alter IR fidelity; import-time CPU and browser heap were not benchmarked.",
            "Only HeadlessChrome 151 was exercised; other browser/device decoder support remains unverified.",
        ],
        "official_sources": [
            {
                "title": "HeadRush Prime User Guide",
                "url": "https://cdn.inmusicbrands.com/Software/SGEE/5/HeadRush%20Prime%20-%20User%20Guide%20-%20v5.0.0.pdf",
                "revision": (
                    "v5.0.0, §4.4.2 / printed p. 25; lists WAV/AIF/OPUS, first-two-channel "
                    "multichannel handling, one instance per rig, 10-second maximum, and CPU use "
                    "dependent on IR length. Does not identify Ogg mapping families or downmixing."
                ),
            },
            {
                "title": "HeadRush Prime v5.2.0 firmware update notes",
                "url": "https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf",
                "revision": "Checked 2026-12-12; no C-Verb-specific change listed; installed firmware remains unknown.",
            },
            {
                "title": "RFC 7845: Ogg Encapsulation for the Opus Audio Codec",
                "url": "https://www.rfc-editor.org/rfc/rfc7845",
                "revision": "§§4.2–4.3 define pre-skip/granule sample positions; §5.1.1 defines mapping families 0 and 1 and family-1 speaker order.",
            },
            {
                "title": "MDN media container formats",
                "url": "https://developer.mozilla.org/en-US/docs/Web/Media/Guides/Formats/Containers",
                "revision": "Checked 2026-12-12; documents Ogg and Opus as a codec/container combination and shows browser support differences.",
            },
            {
                "title": "MDN BaseAudioContext.decodeAudioData",
                "url": "https://developer.mozilla.org/en-US/docs/Web/API/BaseAudioContext/decodeAudioData",
                "revision": "Checked 2026-12-12; complete ArrayBuffer decode is asynchronous and resamples output to AudioContext.sampleRate.",
            },
            {
                "title": "Microsoft Media Foundation supported media formats",
                "url": "https://learn.microsoft.com/en-us/windows/win32/medfound/supported-media-formats-in-media-foundation",
                "revision": "Checked 2026-12-12; lists formats supported natively and allows third-party plugins; does not list Ogg Opus.",
            },
            {
                "title": "Opusfile API documentation",
                "url": "https://www.opus-codec.org/docs/opusfile_api-0.2/",
                "revision": "Documents a high-level native Ogg Opus decoder option; no dependency was added because the local development headers and MinGW dependencies were unavailable.",
            },
        ],
        "official_source": {
            "urls": [
                "https://cdn.inmusicbrands.com/Software/SGEE/5/HeadRush%20Prime%20-%20User%20Guide%20-%20v5.0.0.pdf",
                "https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf",
                "https://www.rfc-editor.org/rfc/rfc7845",
                "https://developer.mozilla.org/en-US/docs/Web/Media/Guides/Formats/Containers",
                "https://developer.mozilla.org/en-US/docs/Web/API/BaseAudioContext/decodeAudioData",
                "https://learn.microsoft.com/en-us/windows/win32/medfound/supported-media-formats-in-media-foundation",
                "https://www.opus-codec.org/docs/opusfile_api-0.2/",
            ]
        },
        "source_urls": [
            "https://cdn.inmusicbrands.com/Software/SGEE/5/HeadRush%20Prime%20-%20User%20Guide%20-%20v5.0.0.pdf",
            "https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf",
            "https://www.rfc-editor.org/rfc/rfc7845",
            "https://developer.mozilla.org/en-US/docs/Web/Media/Guides/Formats/Containers",
            "https://developer.mozilla.org/en-US/docs/Web/API/BaseAudioContext/decodeAudioData",
            "https://learn.microsoft.com/en-us/windows/win32/medfound/supported-media-formats-in-media-foundation",
            "https://www.opus-codec.org/docs/opusfile_api-0.2/",
        ],
        "qualification": (
            "This is project-authored browser/WASM file import, not HeadRush firmware parity. "
            "Prime's guide documents OPUS but not the container's mapping-family behavior or "
            "downmix policy. Mapping-family-1 surround files retain their specified speaker order; "
            "the importer uses the first two decoded channels without downmix. Ogg Opus is lossy. "
            "The project does not bundle an Opus decoder, so native/offline support and Windows "
            "live-host decoding remain unsupported; live WASAPI convolution is measured separately."
        ),
    }


def replace_record(records: list, value: dict) -> None:
    for index, item in enumerate(records):
        if isinstance(item, dict) and item.get("name") == value["name"]:
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def published_head() -> str:
    branch = subprocess.run(
        ["git", "branch", "--show-current"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    upstream = subprocess.run(
        ["git", "rev-parse", "origin/main"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    if branch != "main" or head != upstream:
        raise ValueError("apply requires the published main commit to equal fetched origin/main")
    return head


def update_state(state: dict, feature_head: str) -> dict:
    if state.get("current_checkpoint", {}).get("name") == NAME:
        return copy.deepcopy(state)
    current = state.get("current_checkpoint")
    cursor = state.get("continuation_cursor", {})
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError("current checkpoint changed; inspect research-state.json before advancing")
    if cursor.get("next_feature") != EXPECTED_NEXT:
        raise ValueError("continuation cursor changed; preserve it and review before advancing")
    completed = state.get("completed_checkpoints")
    active = state.get("active_goal_checkpoints")
    if not isinstance(completed, list) or not isinstance(active, list):
        raise ValueError("checkpoint history members must remain lists")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    if not any(
        isinstance(item, dict) and item.get("name") == previous.get("name")
        for item in result["completed_checkpoints"]
    ):
        result["completed_checkpoints"].append(copy.deepcopy(previous))

    item = checkpoint(feature_head)
    replace_record(result["completed_checkpoints"], item)
    replace_record(result["active_goal_checkpoints"], item)
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = feature_head
    result["current_checkpoint"] = {
        key: item[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = copy.deepcopy(item)
    result["continuation_cursor"]["next_device"] = "HeadRush Prime"
    result["continuation_cursor"]["next_feature"] = NEXT_FEATURE
    result["continuation_cursor"]["qualification"] = (
        "Prime C-Verb's documented first-two-channel behavior now has bounded browser/WASM "
        "Ogg Opus coverage for mapping families 0 and 1, with explicit 8 MiB and target-frame "
        "limits. It remains lossy and uses the first two stored decoded channels without a "
        "surround downmix. Native/offline Opus and live Windows Opus decoding remain unsupported "
        "without a verified portable decoder dependency. Evaluate the live Windows WASAPI "
        "convolution route separately against callback timing and memory; do not claim physical "
        "endpoint support without playback verification. Preserve the independent expression-"
        "volume, footswitch-display, general-research, and manual-check queues."
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if mode == "apply":
        feature_head = published_head()
    else:
        feature_head = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip()
    already_current = state.get("current_checkpoint", {}).get("name") == NAME
    result = update_state(state, feature_head)
    print(f"Checkpoint: {NAME}")
    print(f"Feature implementation commit: {feature_head}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    print(f"Active-goal checkpoints: {len(result['active_goal_checkpoints'])}")
    print(f"Queued research items preserved: {len(result['next_research'])}")
    if already_current:
        print("Already current; research-state.json unchanged")
        return 0
    if mode == "plan":
        print("Plan only; research-state.json unchanged. Re-run after the implementation is pushed.")
        return 0

    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=ROOT,
        prefix=".research-state-", suffix=".tmp", delete=False,
    ) as temporary:
        json.dump(result, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, STATE_PATH)
    print("Recorded the published checkpoint and advanced only the flagship-effects cursor.")
    print("Independent expression-volume, display, and general-research queues remain unchanged.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
