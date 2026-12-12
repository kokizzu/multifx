#!/usr/bin/env python3
"""Plan, apply, or verify the XR1 Phrase Looper Doubler Level checkpoint."""

from __future__ import annotations

import copy
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = "research-state.json"
PREVIOUS_NAME = "XRecer XR1 Phrase Looper Double while playing and Cut at Playhead"
CHECKPOINT_NAME = "XRecer XR1 Phrase Looper Doubler Level — project-authored mapping"
ACTIVE_NAME = CHECKPOINT_NAME
MANUAL_URL = "https://wiki.xrecer.com/docs/looper/index.html"
INTRO_URL = "https://wiki.xrecer.com/docs/intro/index.html"
SOURCE_URLS = [MANUAL_URL, INTRO_URL]

BRAND_PATH = "brand/XRECER.md"
COMPARISON_PATH = "FLAGSHIP_EFFECT_COMPARISON.md"
MATRIX_PATH = "EFFECTS_MATRIX.md"
README_PATH = "README.md"
LATENCY_PATH = "LATENCY_AND_QUALITY.md"
CHECKLIST_PATH = "IMPLEMENTATION_CHECKLIST.md"

BRAND_MARKER = "defaults, overdub semantics, DSP, latency, or sound parity."
BRAND_SECTION = """The same existing Phrase Looper now exposes a project-authored **Doubler
Level** control at −50…0 dB, defaulting to 0 dB. On each overdub, it scales the
stored loop mix by `10^(dB/20)` before adding the new input at the existing
Overdub Input setting. Live overdub monitoring is unchanged. This implements
the manual's example (at −5 dB, each new layer lowers earlier layers by 5 dB),
but the manual does not specify the project's exact formula, default,
monitoring behavior, installed firmware, or Simple Looper applicability. It is
not a claim of XR1 UI, firmware, DSP, or sound parity.

The control adds 8 B to the existing maximum-capacity state (3,072,320 B
native / 3,072,240 B browser/WASM); the two loop sample buffers remain
3,072,000 B. It adds no sample storage, processing allocation, or fixed
latency. On the AMD Ryzen 9 5950X Release host, the 48 kHz stereo/128-frame
overdub profile measured 0.080625% p95 and 1.492538% maximum callback-budget
use at 0 dB, and 0.079875% p95 / 1.528163% maximum at −5 dB. The paired p95
difference is within timing noise; the benchmark does not isolate a pre-feature
baseline. Full conditions are in [LATENCY_AND_QUALITY.md](../LATENCY_AND_QUALITY.md)."""

COMPARISON_HEADING = "## Line 6 Helix Stadium XL Dimension W control mapping (2026-11-27)"
COMPARISON_MARKER = "**XR1 Phrase Looper Doubler Level mapping — project-authored.**"
COMPARISON_SECTION = f"""{COMPARISON_MARKER} The official [XR1 User Manual V1.1.0 Looper page]({MANUAL_URL}) lists Doubler Level at −50 to 0 dB and gives −5 dB as an example that lowers each earlier layer by 5 dB. TabletFX maps this to existing Phrase Looper ID 60 with a project default of 0 dB: before each overdub, the stored mix is scaled by `10^(dB/20)` and the new input is added using the existing Overdub Input setting. Live monitoring is unchanged. The manual does not specify the exact implementation/default, Simple Looper applicability, or installed firmware. This is project-authored behavior, not XR1 parity."""

MATRIX_MARKER = "No offline-renderer integration, XR1 file compatibility, manufacturer parity, or physical-device listening is claimed."
MATRIX_ADDITION = (
    "The official XR1 V1.1.0 Looper page lists Doubler Level −50…0 dB and says "
    "a −5 dB setting lowers earlier layers by 5 dB per new layer. Existing "
    "Phrase Looper ID 60 now provides a project-authored 0 dB default; each "
    "overdub scales the stored mix by 10^(dB/20), then adds input at the current "
    "Overdub Input level, without changing live monitoring. The manual does not "
    "establish this exact mapping, its default, Simple Looper applicability, or "
    "installed firmware. Native/browser state is 3,072,320/3,072,240 B (+8 B "
    "each), with unchanged 3,072,000 B sample storage, no processing allocation "
    "or fixed latency. At −5 dB, native p95/max callback-budget use was "
    "0.079875/1.528163%; the paired 0 dB p95 was 0.080625% (difference within "
    "timing noise). "
)

README_MARKER = "This is not XR1 Loop File compatibility, its four-minute limit, or preset-linked storage."
README_ADDITION = (
    "Phrase Looper also has a project-authored Doubler Level (−50…0 dB, 0 dB "
    "default) that scales the stored loop mix before each new overdub; it does "
    "not change live monitoring or claim XR1 DSP/firmware parity. "
)

LATENCY_HEADING = "## XR1-inspired Phrase Looper Doubler Level — 2026-12-13"
CHECKLIST_HEADING = "## XR1 Phrase Looper Doubler Level — 2026-12-13"
LATENCY_SECTION = f"""{LATENCY_HEADING}

The official [XR1 User Manual V1.1.0 Looper page]({MANUAL_URL}) lists Doubler
Level at −50 to 0 dB and says a −5 dB value lowers earlier layers by 5 dB on
each new layer. The manual revision is dated November 2026; it is not evidence
of installed firmware. It does not specify the control default, per-sample
formula, live-monitor effect, or availability on Simple Looper.

TabletFX adds this as a project-authored control to its existing Phrase Looper
ID 60, with a 0 dB neutral default. Each overdub scales the currently stored
mix by `10^(dB/20)` before adding the new input at the configured Overdub Input
level. The live monitor path is unchanged. No picker row or active effect count
is added, and no XR1 UI, firmware, DSP, setting, or sound parity is claimed.

`make -s test-phrase-looper` passes the native looper/slot tests for the neutral
default, dB conversion/clamping, repeated overdubs, unchanged live monitor,
undo restoration, fixed storage, finite output, and zero processing
allocations. The focused browser/WASM Play test passes in HeadlessChrome 151
with the prerecorded Guitar-TECHS DI. At −50 dB it reports 0.061571 RMS before
and 0.062902 after a complete overdub (ratio 1.021624); the tolerated ratio
checks that the fresh pass remains audible while prior audio is strongly
attenuated. Current browser looper state is 3,072,240 B.

`make -s test-windows-phrase-looper` passes the portable WASAPI route, dB
configuration bounds, −6.0206 dB stored-sample comparison, and zero callback
allocations. `make -s windows-cross-build` passes the MinGW build, including the
Windows host. Physical Windows endpoint playback remains untested.

The `make -s bench-phrase-looper` paired run used an AMD Ryzen 9 5950X Linux
Release build, 48 kHz stereo, 128-frame callbacks, a 2.666667 ms deadline, 256
warm-up and 30,000 measured callbacks per profile. At neutral 0 dB, p50/p95/
p99/p99.9/max callback-budget use was
0.073125/0.080625/0.094500/0.391500/1.492538%; at −5 dB it was
0.072750/0.079875/0.094125/0.385912/1.528163%. The p95 difference was −0.000750
percentage points, within measurement noise; both profiles use the new code
path, so this comparison does not isolate the change against a pre-feature
binary. Both had zero deadline misses. Maximum-capacity native/browser state is
3,072,320/3,072,240 B, +8 B per object versus before this control; the two
sample buffers remain 3,072,000 B. The control adds no sample buffer, fixed
latency, or callback allocation. These are desktop-host process measurements,
not target-device CPU guarantees.

Human listening, physical XR1 comparison, installed firmware and Simple Looper
applicability, physical Windows endpoint playback, and sustained Android/Linux/
Windows device timing remain manual checks."""


def checklist_section() -> str:
    now = datetime.now(ZoneInfo("Asia/Singapore")).strftime("%Y-%m-%d %H:%M")
    return f"""{CHECKLIST_HEADING}

- [x] {now} Recheck the official XR1 V1.1.0 Looper page and introduction: Doubler Level is −50…0 dB; its −5 dB example lowers earlier layers by 5 dB each time. Manual revision is November 2026, not installed-firmware evidence; Simple Looper applicability remains unknown.
- [x] Add project-authored Doubler Level to existing Phrase Looper ID 60, default 0 dB, scaling the stored mix before each overdub while preserving the configured input gain and live monitor. Add no picker row.
- [x] `make -s test-phrase-looper` and `make -s web-test-phrase-looper` pass native and HeadlessChrome/WASM tests, including recorded Guitar-TECHS DI playback, −50 dB overdub, undo, fixed memory, and zero process allocations.
- [x] `make -s test-windows-phrase-looper` and `make -s windows-cross-build` pass the shared Windows processor, bounded CLI setting, stored-sample attenuation, zero allocations, and MinGW host build.
- [x] Measure the 48 kHz stereo/128-frame overdub path on Ryzen 9 5950X: 0.080625% neutral / 0.079875% attenuated p95, −0.000750 percentage-point paired difference within timing noise, zero misses; current maxima 1.492538/1.528163%. Fixed state grows 8 B native/WASM with no added sample storage or latency.
- [x] Synchronize XR1 brand, flagship comparison, matrix, README, latency notes, checklist, and research state; preserve the independent capability cursor and all 19 general research items. Documentation, research, JSON, helper, and whitespace checks pass.
- [x] Publish implementation commit `724613c930be3bbc37629179e1ee3a690b744757` and this source-qualified documentation/research checkpoint to upstream `main`; fresh fetch confirms zero ahead/behind.
- [ ] Manual listening, physical XR1 comparison, installed firmware and Simple Looper applicability, physical Windows endpoint playback, and sustained Android/Linux/Windows target-device timing remain open.
"""


def replace_once(content: str, old: str, new: str, label: str) -> str:
    if new in content:
        if content.count(new) != 1:
            raise SystemExit(f"updated {label} text occurs more than once")
        return content
    if content.count(old) != 1:
        raise SystemExit(f"expected one original {label} marker; inspect before applying")
    return content.replace(old, new, 1)


def append_once(content: str, marker: str, addition: str, label: str) -> str:
    if marker in content:
        if content.count(marker) != 1:
            raise SystemExit(f"{label} marker occurs more than once")
        return content
    return content.rstrip() + "\n\n" + addition.strip() + "\n"


def insert_before_once(content: str, marker: str, addition: str, label: str) -> str:
    if addition in content:
        if content.count(addition) != 1:
            raise SystemExit(f"{label} section occurs more than once")
        return content
    if content.count(marker) != 1:
        raise SystemExit(f"expected one {label} insertion point")
    return content.replace(marker, addition.rstrip() + "\n\n" + marker, 1)


def update_brand(content: str) -> str:
    if content.count("### Looper and Doubler Level") != 1:
        raise SystemExit("brand/XRECER.md must contain one Looper and Doubler Level section")
    return replace_once(content, BRAND_MARKER, BRAND_MARKER + "\n\n" + BRAND_SECTION,
                       "XR1 brand Doubler Level mapping")


def update_comparison(content: str) -> str:
    if content.count(COMPARISON_HEADING) != 1:
        raise SystemExit("flagship comparison insertion point changed")
    return insert_before_once(content, COMPARISON_HEADING, COMPARISON_SECTION,
                              "XR1 Doubler Level comparison")


def update_matrix(content: str) -> str:
    return replace_once(content, MATRIX_MARKER, MATRIX_ADDITION + MATRIX_MARKER,
                        "Phrase Looper matrix Doubler Level entry")


def update_readme(content: str) -> str:
    return replace_once(content, README_MARKER, README_ADDITION + README_MARKER,
                        "Phrase Looper README summary")


def update_state(state: dict[str, object], commit: str) -> dict[str, object]:
    result = copy.deepcopy(state)
    current = result.get("current_checkpoint", {})
    latest = result.get("latest_audit", {})
    completed = result.get("completed_checkpoints", [])
    queued = result.get("next_research", [])
    if current.get("name") == CHECKPOINT_NAME and latest.get("name") == CHECKPOINT_NAME:
        verify_state(result, commit)
        return result
    if current.get("name") != PREVIOUS_NAME or latest.get("name") != PREVIOUS_NAME:
        raise SystemExit("current XR1 research item changed; inspect before applying")
    if not isinstance(completed, list) or len(completed) != 219 or completed[-1].get("name") != PREVIOUS_NAME:
        raise SystemExit("research history changed; inspect before applying")
    if not isinstance(queued, list) or len(queued) != 19:
        raise SystemExit("expected to preserve all 19 queued research items")

    old_current = copy.deepcopy(current)
    audit = copy.deepcopy(latest)
    audit.update({
        "name": CHECKPOINT_NAME,
        "date": "2026-12-13",
        "device": "XRecer XR1 User Manual V1.1.0 dated November 2026; installed firmware and Simple Looper applicability unknown.",
        "feature": "Project-authored Doubler Level on existing Phrase Looper ID 60; no new picker row or active model-count change.",
        "category": "Loop & performance",
        "picker_index": 60,
        "display_number": 61,
        "documented_controls": (
            "The official XR1 User Manual V1.1.0 Looper page lists Doubler Level at −50 to 0 dB and gives −5 dB as an example "
            "that lowers earlier layers by 5 dB with each new layer. The introduction page dates V1.1.0 to November 2026. "
            "The manual does not specify a default, exact per-sample formula, live-monitor behavior, installed firmware, or "
            "whether this applies to Simple Looper."
        ),
        "project_controls": (
            "Existing Phrase Looper ID 60 exposes project-authored Doubler Level −50…0 dB with a neutral 0 dB default. "
            "Each overdub scales the stored composite by 10^(dB/20) before adding the fresh input at the existing Overdub Input "
            "setting. Live overdub monitoring is unchanged. This mapping is not XR1 setting, firmware, DSP, UI, or sound parity."
        ),
        "status": (
            f"Implementation commit {commit} is published on upstream origin/main. Native, HeadlessChrome/WASM local-guitar, "
            "portable WASAPI processor, MinGW, and paired callback benchmark checks pass. The source-qualified docs and "
            "research-ledger checks pass; human listening and physical-device checks remain open."
        ),
        "verification": {
            "native": (
                "make -s test-phrase-looper passes the neutral default, −6.0206 dB gain mapping, −50 dB clamp, non-finite "
                "fallback, repeated overdub attenuation, unchanged live monitoring, undo restoration, fixed memory, and zero "
                "process allocations. Maximum stereo native state is 3,072,320 B."
            ),
            "browser": (
                "make -s web-test-phrase-looper passes in HeadlessChrome 151 using the local prerecorded Guitar-TECHS DI and "
                "the categorized Loop & performance Phrase Looper ID 60. It verifies the −50 dB control, overdub, audible "
                "result, and undo. Latest unity/attenuated RMS is 0.061571/0.062902 (ratio 1.021624); browser looper state is "
                "3,072,240 B. The RMS is a smoke assertion, not a listening-quality score."
            ),
            "windows": (
                "make -s test-windows-phrase-looper passes bounded CLI parsing, −6.0206 dB previous-sample attenuation, "
                "zero callback allocations, and the portable WASAPI processor route. Physical Windows endpoint playback remains untested."
            ),
            "windows_cross_build": "make -s windows-cross-build passes the MinGW build, including the Windows live host and tests.",
            "performance": (
                "AMD Ryzen 9 5950X Linux Release, 48 kHz stereo, 128 frames, 2.666667 ms callback deadline; 256 warm-up and "
                "30,000 measured callbacks per paired profile. At 0 dB neutral, p50/p95/p99/p99.9/max was "
                "0.073125/0.080625/0.094500/0.391500/1.492538% of budget. At −5 dB it was "
                "0.072750/0.079875/0.094125/0.385912/1.528163%. The p95 difference was −0.000750 percentage points, "
                "within timing noise; both profiles run the new code path, so this does not isolate a pre-feature baseline. "
                "Both had zero callback deadline misses."
            ),
            "memory_latency": (
                "The new control adds 8 B to the previous maximum-capacity state: 3,072,320 B native / 3,072,240 B browser/WASM. "
                "The two fixed sample buffers remain 3,072,000 B. No sample storage, process allocation, or fixed algorithmic "
                "latency is added."
            ),
            "documentation": (
                "brand/XRECER.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, README.md, LATENCY_AND_QUALITY.md, "
                "IMPLEMENTATION_CHECKLIST.md, and research-state.json record the manual scope, project mapping, measurements, "
                "and remaining manual checks. Independent cursors and all 19 queued research items are preserved."
            ),
        },
        "official_sources": copy.deepcopy(latest.get("official_sources", [])),
        "source_urls": copy.deepcopy(latest.get("source_urls", [])),
        "official_source": copy.deepcopy(latest.get("official_source", {"urls": []})),
        "remaining": [
            "The manual does not specify the exact Doubler Level implementation/default or establish Simple Looper applicability; installed firmware remains unknown.",
            "Human listening, physical XR1 comparison, physical Windows endpoint playback, and sustained Android/Linux/Windows target-device timing remain manual.",
        ],
        "qualification": (
            "The manufacturer documents the −50…0 dB control and its effect on earlier layers, but not TabletFX's formula, "
            "default, or live-monitor routing. The project implementation is limited to existing Phrase Looper ID 60. No XR1 "
            "settings, firmware, UI, DSP, or sound parity is claimed; Simple Looper applicability and installed firmware remain unknown."
        ),
    })

    official = audit["official_sources"]
    if not isinstance(official, list):
        raise SystemExit("official XR1 sources are not a list")
    source_revisions = {
        MANUAL_URL: "XRecer XR1 User Manual V1.1.0 Looper page; checked 2026-12-13. Lists Doubler Level −50…0 dB and the −5 dB earlier-layer example; does not establish installed firmware or Simple Looper applicability.",
        INTRO_URL: "XRecer XR1 User Manual introduction; V1.1.0 dated November 2026, checked 2026-12-13. Manual revision date, not installed hardware firmware.",
    }
    for url, revision in source_revisions.items():
        match = next((item for item in official if isinstance(item, dict) and item.get("url") == url), None)
        if match is None:
            official.append({"title": "XRecer XR1 User Manual — Looper and revision", "url": url, "revision": revision})
        else:
            match["revision"] = revision
    audit["official_sources"] = official
    source_urls = audit["source_urls"]
    if not isinstance(source_urls, list):
        raise SystemExit("source_urls is not a list")
    for url in SOURCE_URLS:
        if url not in source_urls:
            source_urls.append(url)
    audit["source_urls"] = source_urls
    source_obj = audit["official_source"]
    urls = source_obj.get("urls", []) if isinstance(source_obj, dict) else []
    if not isinstance(urls, list):
        raise SystemExit("official_source.urls is not a list")
    for url in SOURCE_URLS:
        if url not in urls:
            urls.append(url)
    audit["official_source"] = {"urls": urls}

    result["previous_checkpoint"] = old_current
    result["current_checkpoint"] = {
        "name": CHECKPOINT_NAME,
        "date": "2026-12-13",
        "category": "Loop & performance",
        "picker_index": 60,
        "display_number": 61,
        "status": audit["status"],
    }
    result["latest_audit"] = audit
    result["completed_checkpoints"].append(copy.deepcopy(audit))
    result["previous_checkpoint_commit"] = commit
    result["continuation_cursor"] = {
        "task": "Flagship effects implementation and capability audit",
        "next_device": "XRecer XR1",
        "next_feature": (
            "Continue the exact-model XR1 V1.1 audit after Doubler Level: verify any available evidence about its availability "
            "on Simple Looper, then inspect remaining source-supported XR1 control gaps. Do not infer settings, firmware, or parity."
        ),
        "qualification": (
            "Doubler Level −50…0 dB and the −5 dB earlier-layer example are documented in the XR1 V1.1.0 Looper page; "
            "its defaults, exact implementation, Simple Looper applicability, and installed firmware remain unknown. Preserve "
            "the separate expression-volume, footswitch-display, capability-audit, general-research, and manual-check queues."
        ),
    }
    active = result.get("active_goal_checkpoints", [])
    if not isinstance(active, list):
        raise SystemExit("active_goal_checkpoints is not a list")
    matches = [item for item in active if item.get("name") == ACTIVE_NAME]
    if matches:
        if len(matches) != 1:
            raise SystemExit("duplicate active XR1 Doubler Level checkpoint")
        active.remove(matches[0])
    active.append({
        "name": ACTIVE_NAME,
        "feature": "Project-authored Doubler Level on existing Phrase Looper ID 60; no new picker row or active model-count change.",
        "category": "Loop & performance",
        "picker_index": 60,
        "display_number": 61,
        "status": audit["status"],
        "verification": copy.deepcopy(audit["verification"]),
        "remaining": copy.deepcopy(audit["remaining"]),
        "qualification": audit["qualification"],
        "official_sources": copy.deepcopy(official),
        "source_urls": copy.deepcopy(source_urls),
    })
    result["active_goal_checkpoints"] = active
    result["updated"] = "2026-12-13"
    verify_state(result, commit)
    return result


def verify_state(state: dict[str, object], commit: str) -> None:
    completed = state.get("completed_checkpoints", [])
    if (state.get("current_checkpoint", {}).get("name") != CHECKPOINT_NAME or
            state.get("latest_audit", {}).get("name") != CHECKPOINT_NAME or
            not isinstance(completed, list) or len(completed) != 220 or
            completed[-1].get("name") != CHECKPOINT_NAME or
            state.get("previous_checkpoint", {}).get("name") != PREVIOUS_NAME or
            state.get("previous_checkpoint_commit") != commit or
            len(state.get("next_research", [])) != 19):
        raise SystemExit("XR1 Doubler Level research-state checkpoint failed verification")
    latest = state["latest_audit"]
    if not all(url in latest.get("source_urls", []) for url in SOURCE_URLS):
        raise SystemExit("XR1 Doubler Level primary sources are missing from the ledger")
    matches = [item for item in state.get("active_goal_checkpoints", []) if item.get("name") == ACTIVE_NAME]
    if len(matches) != 1:
        raise SystemExit("active XR1 Doubler Level checkpoint is missing or duplicated")


def load_state(root: Path) -> dict[str, object]:
    return json.loads((root / STATE_PATH).read_text(encoding="utf-8"))


def implementation_commit(root: Path = ROOT) -> str:
    required = {
        "include/tabletfx/effects/looper.hpp",
        "src/web/wasm_chain.cpp",
        "src/audio/wasapi_live_effect_processor.cpp",
        "apps/windows_live_host.cpp",
        "tests/test_looper.cpp",
        "tests/test_wasapi_live_effect_processor.cpp",
    }
    candidates = subprocess.run(
        ["git", "log", "--format=%H", "--", *sorted(required)], cwd=root,
        text=True, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    ).stdout.splitlines()
    for commit in candidates:
        if not re.fullmatch(r"[0-9a-f]{40}", commit):
            continue
        paths = subprocess.run(
            ["git", "show", "--format=", "--name-only", commit], cwd=root,
            text=True, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        ).stdout.splitlines()
        if required.issubset(set(paths)):
            return commit
    raise SystemExit("no commit contains the validated Doubler Level implementation paths")


def render_outputs(root: Path, commit: str) -> dict[Path, str]:
    brand = update_brand((root / BRAND_PATH).read_text(encoding="utf-8"))
    comparison = update_comparison((root / COMPARISON_PATH).read_text(encoding="utf-8"))
    matrix = update_matrix((root / MATRIX_PATH).read_text(encoding="utf-8"))
    readme = update_readme((root / README_PATH).read_text(encoding="utf-8"))
    latency_path = root / LATENCY_PATH
    checklist_path = root / CHECKLIST_PATH
    latency = append_once(latency_path.read_text(encoding="utf-8"), LATENCY_HEADING,
                          LATENCY_SECTION, "Doubler Level latency section")
    checklist = append_once(checklist_path.read_text(encoding="utf-8"), CHECKLIST_HEADING,
                            checklist_section(), "Doubler Level implementation checklist")
    state = update_state(load_state(root), commit)
    return {
        root / BRAND_PATH: brand,
        root / COMPARISON_PATH: comparison,
        root / MATRIX_PATH: matrix,
        root / README_PATH: readme,
        latency_path: latency,
        checklist_path: checklist,
        root / STATE_PATH: json.dumps(state, ensure_ascii=False, indent=2) + "\n",
    }


def write_atomically(path: Path, content: str) -> None:
    temporary_path: str | None = None
    try:
        descriptor, temporary_path = tempfile.mkstemp(
            prefix=f".{path.name}.xr1-doubler-level.", suffix=".tmp", dir=path.parent
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            output.write(content)
            output.flush()
            os.fsync(output.fileno())
        os.chmod(temporary_path, path.stat().st_mode)
        if path.name == "research-state.json":
            json.loads(Path(temporary_path).read_text(encoding="utf-8"))
        os.replace(temporary_path, path)
    finally:
        if temporary_path and os.path.exists(temporary_path):
            os.unlink(temporary_path)


def write_outputs(outputs: dict[Path, str]) -> None:
    for path, content in outputs.items():
        if path.read_text(encoding="utf-8") != content:
            write_atomically(path, content)


def main() -> None:
    modes = {"plan", "apply", "verify"}
    if len(sys.argv) != 2 or sys.argv[1] not in modes:
        raise SystemExit("usage: make plan-xr1-phrase-looper-doubler-level-checkpoint | apply-xr1-phrase-looper-doubler-level-checkpoint | verify-xr1-phrase-looper-doubler-level-checkpoint")
    mode = sys.argv[1]
    commit = implementation_commit()
    outputs = render_outputs(ROOT, commit)
    changed = [path for path, content in outputs.items() if path.read_text(encoding="utf-8") != content]
    if mode == "plan":
        print(f"Implementation commit: {commit}")
        print(f"Research checkpoint: {PREVIOUS_NAME} -> {CHECKPOINT_NAME}")
        print("Research history: 219 -> 220; all 19 queued items and independent cursors are preserved")
        if changed:
            print("Files to update:")
            for path in changed:
                print(f"  {path.relative_to(ROOT)}")
        else:
            print("Documentation and research ledger are already synchronized.")
        return
    if mode == "verify":
        verify_state(load_state(ROOT), commit)
        if changed:
            raise SystemExit("checkpoint files differ from the reviewed plan: " + ", ".join(path.name for path in changed))
        print("XR1 Phrase Looper Doubler Level documents and research ledger verified.")
        return
    write_outputs(outputs)
    verify_state(load_state(ROOT), commit)
    print("Applied and verified XR1 Phrase Looper Doubler Level documentation and research checkpoint.")


if __name__ == "__main__":
    main()
