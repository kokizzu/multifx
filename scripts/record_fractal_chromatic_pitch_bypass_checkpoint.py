#!/usr/bin/env python3
"""Record the source-backed Fractal Pitch bypass checkpoint."""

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
NAME = "Fractal FM9-family Chromatic Pitch Bypass Mode — Pitch ID 112"
EXPECTED_CURRENT = "Fractal FM9-family Chromatic Pitch Global Mix — Pitch ID 112"
EXPECTED_CURSOR = (
    "Continue the Fractal Pitch Mix audit after Global Mix: verify which Bypass Mode "
    "choices the exact Pitch block documents and whether their behavior is specified; "
    "implement only source-supported choices on existing Pitch ID 112. If Pitch-specific "
    "choices remain unpublished, retain the gap and move to another eligible source-backed "
    "flagship feature. Preserve picker membership, exact Mark II Turbo/firmware uncertainty, "
    "the independent 19-item research queue, and all other cursors."
)
NEXT_FEATURE = (
    "Audit the November 2026 Blocks Guide's Chromatic Pitch Tracking and Detector Source "
    "roles against exact FM9 product and firmware documentation. Keep NOTES versus CHORDS "
    "tracking separate from polyphonic synthesis, and Block In versus physical Input 1–4 "
    "routing. Implement only a bounded project choice supported by sources; otherwise "
    "record the gap and continue to another eligible source-backed flagship feature. "
    "Preserve picker membership, the Mark II Turbo/installed-firmware uncertainty, and "
    "the independent research, expression-volume, footswitch-display, capability-audit, "
    "and XR1 cursors."
)
BLOCKS_GUIDE = (
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf"
)
FM9_MANUAL = (
    "https://www.fractalaudio.com/downloads/manuals/FM9/FM9-Owners-Manual.pdf"
)
FM9_DOWNLOADS = "https://www.fractalaudio.com/fm9-downloads/"


BRAND_SECTION = """### FM9-family Chromatic Pitch Bypass Mode — project-authored (2026-12-14)

The November 2026 [Blocks Guide](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=5), printed p. 4 / PDF p. 5, defines THRU as a disengaged shunt and MUTE FX IN as muting only the effect input while dry signal and tails continue. It says bypass choices vary by block; the Pitch Mix page (printed p. 86 / PDF p. 87) lists Bypass Mode but does not enumerate Pitch's choices. The FM9 Owner's Manual v3.x for Original/Turbo (August 17, 2022), printed p. 59, says Pitch may use MUTE FX IN or a different option such as THRU depending on type and settings, and recommends trying them. This does not establish an exhaustive Pitch menu. The live FM9 Downloads page, checked 2026-12-14, describes the linked Blocks Guide as Axe-Fx III/FM3 material and lists firmware v12.0 for FM9 Original/Turbo, not Mark II Turbo separately. Exact Mark II Turbo applicability and installed firmware remain unknown.

TabletFX adds project-authored THRU and MUTE FX IN choices to existing Pitch ID 112, defaulting to THRU. Bypassed THRU passes samples unchanged and ignores the block controls. MUTE FX IN sends zero new signal to the pitch processor while preserving the project's dry Mix path and already-stored Quad Chromatic Delay tails; Input Gain does not alter the dry path. The project keeps the existing Balanced wet latency of 5.333 ms at 48 kHz and immediate dry path, and adds no delay storage, fixed latency, or processing allocation. The browser/WASM vector appends mode at index 55, accepts prior shorter vectors, and the Windows live host offers startup mode and bypass switches. These are two project implementations of named behaviors, not Fractal menu, DSP, settings, or sound parity. The full CPU table and browser capture evidence are in `LATENCY_AND_QUALITY.md`.

Four sequential AMD Ryzen 9 5950X Release runs used the four-voice Quad Chromatic Delay profile at 48 kHz stereo/128-frame callbacks (2.667 ms budget), with 2,000 warmups and 20,000 measured callbacks per mode. Whole-effect CPU-time p95 was 29.40–30.08% active, 21.86–22.54% for MUTE FX IN, and 0.04% for THRU. One active run had two wall-deadline misses; the other mode/runs had none. Native state remained 2,777,792 B in all modes. These are desktop processor-call shares, not Fractal DSP-meter percentages, and the mode differences do not isolate incremental bypass overhead.

Sources: [November 2026 Blocks Guide, common Bypass Mode definitions, printed p. 4 / PDF p. 5](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=5) · [Pitch Mix page, printed p. 86 / PDF p. 87](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=87) · [FM9 Owner's Manual v3.x, printed p. 59](https://www.fractalaudio.com/downloads/manuals/FM9/FM9-Owners-Manual.pdf#page=64) · [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).

"""


FLAGSHIP_SECTION = """## Fractal FM9-family Chromatic Pitch Bypass Mode — project-authored (2026-12-14)

The November 2026 Blocks Guide's common Bypass Mode page (printed p. 4 / PDF p. 5) defines THRU as a complete shunt and MUTE FX IN as muting effect input while dry signal and stored tails continue. It says modes vary by block. The Pitch Mix page (printed p. 86 / PDF p. 87) lists Bypass Mode without listing Pitch-specific values. The FM9 Owner's Manual v3.x for Original/Turbo (August 17, 2022), printed p. 59, specifically suggests MUTE FX IN or another mode such as THRU for Pitch depending on type/settings; it does not publish an exhaustive per-type menu. The current FM9 Downloads page describes the linked guide as Axe-Fx III/FM3 material and v12.0 as compatible with Original/Turbo, without naming Mark II Turbo separately. Installed firmware and exact Mark II Turbo applicability remain unknown.

At existing Pitch ID 112, TabletFX exposes two project-authored bypass choices, default THRU. THRU is an identity route that ignores the block's parameters. MUTE FX IN zeros new pitch-processor input while retaining the project's dry Mix path and already-stored Quad Chromatic Delay tails; the project Input Gain does not change dry audio. This does not implement every mode on the Fractal product or establish matching tail/mix behavior. The browser/WASM parameter vector appends the choice at index 55 and accepts older vector lengths; Windows has startup-only `--fractal-chromatic-bypass-mode thru|mute-fx-in` and `--fractal-chromatic-pitch-bypassed on|off`. The app still has no general preset persistence. No picker row or active inventory count changes.

Native `make -s test-fractal-chromatic-pitch` verifies exact THRU identity despite non-neutral controls, invalid-mode fallback, MUTE FX IN's 65% dry contribution at 35% Mix, retained Quad Delay tail, Input Gain isolation, stable memory, and zero processing allocations. HeadlessChrome 151 `make -s -o web-build web-test-fractal-chromatic-pitch-bypass` uses the existing local Guitar-TECHS stereo DI at 48 kHz through Play/capture; both modes capture 48,000 frames, and the measured MUTE FX IN RMS is 0.022926 versus the expected dry-Mix result 0.022637 (absolute difference 0.000288 within the 5% allowance), with unchanged active effect memory. The browser/native chain comparison passes. The focused Windows parser/WASAPI CTest passes (1/1), verifies THRU and MUTE FX IN startup routing and zero callback allocations, and `make -s windows-cross-build` builds all 117 MinGW targets. Physical Windows endpoint playback remains untested.

Four sequential AMD Ryzen 9 5950X Release runs timed the whole four-voice Quad Chromatic Delay effect at 48 kHz stereo, 128 frames, a 2.666667 ms budget, 2,000 warmups, and 20,000 measured callbacks per mode. CPU percentages below are measured processor CPU time divided by the callback budget; wall-clock deadline misses are reported separately. They are not Fractal DSP-meter percentages.

| Mode | p50 range | p95 range | p99 range | p99.9 range | Maximum range | Wall deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Active | 23.29–23.78% | 29.40–30.08% | 32.33–37.16% | 40.01–45.00% | 45.41–58.73% | 0–2 of 20,000 (2 in one run) |
| MUTE FX IN | 17.40–17.55% | 21.86–22.54% | 23.29–28.01% | 31.16–41.44% | 33.64–50.89% | 0 in all runs |
| THRU | 0.04% | 0.04% | 0.04% | 0.04–0.19% | 0.34–0.71% | 0 in all runs |

The active-minus-MUTE p95 differences across the four separate runs are 7.16–7.69 percentage points; this descriptive comparison is not isolated incremental bypass cost. The single active-mode wall miss result occurred even though measured CPU time remained below one budget, so host scheduling contributes to the miss measure. Memory is 2,777,792 B in every mode with zero measured callback memory delta. Existing wet latency remains 5.333 ms and dry remains immediate; native tests verify allocation-free processing. These results do not establish sustained device timing or a hardware DSP share. Human listening, physical FM9 menu/mode confirmation, exact Mark II Turbo and installed firmware, physical Windows playback, and sustained Android/Linux/Windows timing remain open.

Sources: [November 2026 Blocks Guide, common bypass definitions](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=5) · [Pitch Mix page](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=87) · [FM9 Owner's Manual v3.x, printed p. 59](https://www.fractalaudio.com/downloads/manuals/FM9/FM9-Owners-Manual.pdf#page=64) · [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).

"""


LATENCY_SECTION = """## Fractal FM9-family Chromatic Pitch Bypass Mode (2026-12-14)

The November 2026 Blocks Guide (printed p. 4 / PDF p. 5) defines THRU as a complete shunt and MUTE FX IN as muting effect inputs while dry audio and effect tails continue. It says available choices vary by block. Pitch's Mix page (printed p. 86 / PDF p. 87) lists Bypass Mode but does not name its choices. The FM9 Owner's Manual v3.x for Original/Turbo (August 17, 2022), printed p. 59, says Pitch may use MUTE FX IN or a different choice such as THRU depending on type/settings, and recommends trying; it does not establish an exhaustive Pitch menu. The current Downloads page describes the linked guide as Axe-Fx III/FM3 material and v12.0 as compatible with FM9 Original/Turbo, without separately naming Mark II Turbo. Exact model/firmware applicability remains unknown.

TabletFX adds project-authored THRU (default, exact identity while bypassed) and MUTE FX IN (zero new pitch input, preserve the project's dry Mix path and already-stored Quad Chromatic Delay tails) to Pitch ID 112. Input Gain does not change dry signal. The mode is appended at browser/WASM vector index 55; earlier vector lengths remain accepted. No delay memory, fixed latency, or callback allocation is added. Existing Balanced wet latency stays 256 samples / 5.333 ms at 48 kHz; dry is immediate. This is not Fractal control, DSP, setting, or sound parity.

Four sequential AMD Ryzen 9 5950X Linux Release runs used a four-voice Quad Chromatic Delay, 48 kHz stereo, 128-frame callbacks (2.666667 ms budget), 2,000 warmups, and 20,000 measured callbacks per mode. CPU time is divided by the callback budget. The table reports whole-effect CPU time, not the Fractal DSP meter or isolated incremental bypass overhead:

| Mode | p50 range | p95 range | p99 range | p99.9 range | Max range | Wall deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Active | 23.29–23.78% | 29.40–30.08% | 32.33–37.16% | 40.01–45.00% | 45.41–58.73% | 0–2 of 20,000 (2 in one run) |
| MUTE FX IN | 17.40–17.55% | 21.86–22.54% | 23.29–28.01% | 31.16–41.44% | 33.64–50.89% | 0 in all runs |
| THRU | 0.04% | 0.04% | 0.04% | 0.04–0.19% | 0.34–0.71% | 0 in all runs |

The active-minus-MUTE p95 differences across separate runs are 7.16–7.69 points, not a controlled incremental-cost estimate. One active run had two wall-time misses although measured CPU time stayed below one budget; scheduling noise is visible. Native effect memory stayed at 2,777,792 B in all modes (zero measured callback memory delta), processing is allocation-free, and no fixed latency was added. Human listening, physical FM9 confirmation, exact firmware applicability, physical Windows output, and sustained target-device performance remain open.

Sources: [November 2026 Blocks Guide, common Bypass Mode definitions](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=5) · [Pitch Mix page](https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=87) · [FM9 Owner's Manual v3.x, printed p. 59](https://www.fractalaudio.com/downloads/manuals/FM9/FM9-Owners-Manual.pdf#page=64) · [FM9 Downloads and firmware](https://www.fractalaudio.com/fm9-downloads/).

"""


CHECKLIST_SECTION = """\n## Fractal FM9-family Chromatic Pitch Bypass Mode — project-authored (2026-12-14)

- [x] Recheck the November 2026 Blocks Guide common Bypass Mode definitions (printed p. 4 / PDF p. 5), Pitch Mix page (printed p. 86 / PDF p. 87), and the FM9 Owner's Manual v3.x for Original/Turbo (August 17, 2022), printed p. 59. The manual specifically suggests MUTE FX IN or THRU for Pitch depending on type/settings; the exhaustive per-type menu remains unpublished. The Downloads page's guide and v12.0 firmware descriptions do not establish exact Mark II Turbo applicability or installed firmware.
- [x] Implement project-authored THRU and MUTE FX IN on existing Pitch ID 112, THRU default, without changing picker membership. THRU is exact identity; MUTE FX IN zeros new pitch input, keeps the project's dry Mix path and stored Quad Chromatic Delay tails, and leaves dry unaffected by Input Gain. Append the selector at WASM payload index 55 while accepting prior vectors; provide Windows startup mode and bypass options. Add no delay memory, fixed latency, or processing allocation.
- [x] `make -s test-fractal-chromatic-pitch` passes identity, invalid-mode fallback, MUTE FX IN dry Mix and retained tail, Input Gain isolation, stable memory, and zero-allocation checks. HeadlessChrome 151 local Guitar-TECHS DI Play/capture at 48 kHz passes both modes; captured RMS is 0.034828 THRU and 0.022926 MUTE FX IN against a 0.022637 expected dry-Mix result. Browser/native chain comparison passes and active effect memory is unchanged.
- [x] `make -s test-windows-fractal-chromatic-pitch-bypass` passes the focused Windows option/parser and callback test (1/1), with zero callback allocations; `make -s windows-cross-build` builds all 117 MinGW targets. Physical Windows endpoint playback is not verified.
- [x] Four AMD Ryzen 9 5950X Release runs: 48 kHz stereo/128 frames (2.667 ms budget), 2,000 warmups and 20,000 callbacks per mode. Whole-effect p95 CPU-time share ranges: active 29.40–30.08%, MUTE FX IN 21.86–22.54%, THRU 0.04%; one active run had two wall-deadline misses and the other runs had none. Memory is 2,777,792 B in each mode, with no measured memory delta. Existing wet latency is 5.333 ms; dry is immediate. These are desktop CPU shares, not Fractal DSP percentages or an isolated bypass-cost comparison.
- [ ] Run documentation checks after synchronizing the source, comparison, matrix, latency, and checklist views.
- [ ] Apply and verify the Pitch Bypass source/performance record and continuation cursor in `research-state.json` after publishing implementation/docs; preserve the 19 queued items and independent cursors.
- [ ] Publish the validated implementation/docs and research ledger on verified `main`; confirm both remote commits.
- [ ] Human listening, physical FM9 bypass-menu confirmation, exact Mark II Turbo/installed firmware applicability, physical Windows output, and sustained Android/Linux/Windows device timing remain manual or unknown.

"""


MATRIX_PARAGRAPH = (
    "**Fractal Pitch Bypass Mode (project-authored, 2026-12-14):** The November "
    "2026 Blocks Guide defines THRU and MUTE FX IN generally and lists Bypass Mode "
    "on the Pitch Mix page, but does not give an exhaustive Pitch menu. The FM9 "
    "Owner's Manual v3.x (printed p. 59) suggests MUTE FX IN or THRU depending on "
    "type/settings; the guide/firmware applicability to Mark II Turbo and installed "
    "firmware remain unknown. Existing Pitch ID 112 now implements both as "
    "project-authored choices, default THRU. MUTE FX IN keeps the project's dry "
    "Mix path and existing Quad Delay tails; no vendor parity is claimed. Four "
    "Ryzen 9 5950X runs show whole-effect CPU p95 29.40–30.08% active, 21.86–22.54% "
    "MUTE FX IN, and 0.04% THRU; one run had two active wall-deadline misses. "
    "Native memory stayed 2,777,792 B, wet latency stayed 5.333 ms, dry stayed "
    "immediate, and processing remained allocation-free. These values are not "
    "Fractal DSP percentages or a device guarantee. Details and sources are in "
    "`LATENCY_AND_QUALITY.md` and `brand/FRACTAL.md`.\n"
)


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def insert_before(text: str, marker: str, addition: str, label: str) -> str:
    if addition.strip() in text:
        return text
    count = text.count(marker)
    if count != 1:
        raise ValueError(f"{label}: expected one insertion marker, found {count}")
    return text.replace(marker, addition + marker, 1)


def insert_after_prefix(text: str, prefix: str, addition: str, label: str) -> str:
    if addition.strip() in text:
        return text
    lines = text.splitlines(keepends=True)
    indexes = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(indexes) != 1:
        raise ValueError(f"{label}: expected one paragraph prefix, found {len(indexes)}")
    index = indexes[0]
    lines.insert(index + 1, addition)
    return "".join(lines)


def replace_once(text: str, old: str, new: str, label: str) -> str:
    if new in text:
        return text
    count = text.count(old)
    if count != 1:
        raise ValueError(f"{label}: expected one exact phrase, found {count}")
    return text.replace(old, new, 1)


def document_updates(close_docs: bool = False) -> dict[str, str]:
    paths = {
        "brand/FRACTAL.md": (ROOT / "brand/FRACTAL.md").read_text(encoding="utf-8"),
        "FLAGSHIP_EFFECT_COMPARISON.md": (ROOT / "FLAGSHIP_EFFECT_COMPARISON.md").read_text(encoding="utf-8"),
        "EFFECTS_MATRIX.md": (ROOT / "EFFECTS_MATRIX.md").read_text(encoding="utf-8"),
        "LATENCY_AND_QUALITY.md": (ROOT / "LATENCY_AND_QUALITY.md").read_text(encoding="utf-8"),
        "IMPLEMENTATION_CHECKLIST.md": (ROOT / "IMPLEMENTATION_CHECKLIST.md").read_text(encoding="utf-8"),
    }
    paths["brand/FRACTAL.md"] = insert_before(
        paths["brand/FRACTAL.md"],
        "### FM9-family Multi-Delay Low/High Cut slopes — project-authored (2026-12-11)",
        BRAND_SECTION,
        "brand/FRACTAL.md",
    )
    paths["FLAGSHIP_EFFECT_COMPARISON.md"] = replace_once(
        paths["FLAGSHIP_EFFECT_COMPARISON.md"],
        "Pitch Bypass Mode remains unimplemented; Global Mix is now implemented as a project-authored effect-local offset described below.",
        "Pitch Bypass Mode now has two project-authored choices, THRU and MUTE FX IN; the exhaustive Pitch menu remains unknown. Global Mix is implemented as a project-authored effect-local offset described below.",
        "FLAGSHIP_EFFECT_COMPARISON.md current status",
    )
    paths["FLAGSHIP_EFFECT_COMPARISON.md"] = insert_before(
        paths["FLAGSHIP_EFFECT_COMPARISON.md"],
        "## HeadRush Prime Rig Width — project-authored global output control (2026-12-14)",
        FLAGSHIP_SECTION,
        "FLAGSHIP_EFFECT_COMPARISON.md",
    )
    paths["EFFECTS_MATRIX.md"] = insert_after_prefix(
        paths["EFFECTS_MATRIX.md"],
        "**Fractal Pitch Global Mix (project-authored, 2026-12-14):**",
        "\n" + MATRIX_PARAGRAPH,
        "EFFECTS_MATRIX.md",
    )
    paths["LATENCY_AND_QUALITY.md"] = insert_before(
        paths["LATENCY_AND_QUALITY.md"],
        "## HeadRush Prime Rig Width — project-authored global output control (2026-12-14)",
        LATENCY_SECTION,
        "LATENCY_AND_QUALITY.md",
    )
    checklist_heading = "## Fractal FM9-family Chromatic Pitch Bypass Mode — project-authored (2026-12-14)"
    heading_count = paths["IMPLEMENTATION_CHECKLIST.md"].count(checklist_heading)
    if heading_count > 1:
        raise ValueError("IMPLEMENTATION_CHECKLIST.md has duplicate Pitch Bypass sections")
    if heading_count == 0:
        paths["IMPLEMENTATION_CHECKLIST.md"] = (
            paths["IMPLEMENTATION_CHECKLIST.md"].rstrip()
            + "\n\n"
            + CHECKLIST_SECTION.lstrip().rstrip()
            + "\n"
        )
    state_pending = (
        "- [ ] Apply and verify the Pitch Bypass source/performance record and continuation "
        "cursor in `research-state.json` after publishing implementation/docs; preserve "
        "the 19 queued items and independent cursors."
    )
    if (
        state_pending not in paths["IMPLEMENTATION_CHECKLIST.md"]
        and "Apply and verify the Pitch Bypass source/performance record"
        not in paths["IMPLEMENTATION_CHECKLIST.md"]
    ):
        publish_line = "- [ ] Publish the validated implementation/docs and research ledger on verified `main`; confirm both remote commits."
        paths["IMPLEMENTATION_CHECKLIST.md"] = replace_once(
            paths["IMPLEMENTATION_CHECKLIST.md"],
            publish_line,
            state_pending + "\n" + publish_line,
            "IMPLEMENTATION_CHECKLIST.md research-state item",
        )
    paths["IMPLEMENTATION_CHECKLIST.md"] = (
        paths["IMPLEMENTATION_CHECKLIST.md"].rstrip() + "\n"
    )
    if close_docs:
        old = "- [ ] Run documentation checks after synchronizing the source, comparison, matrix, latency, and checklist views."
        new = "- [x] `make -s test-docs` and `git diff --check` pass after synchronizing the source, comparison, matrix, latency, and checklist views."
        previously_closed = "- [x] `make -s test-docs`, `make -s research-verify`, `jq empty research-state.json`, and `git diff --check` pass after synchronizing the source, comparison, matrix, latency, checklist, and research-state views."
        if previously_closed in paths["IMPLEMENTATION_CHECKLIST.md"]:
            paths["IMPLEMENTATION_CHECKLIST.md"] = paths[
                "IMPLEMENTATION_CHECKLIST.md"
            ].replace(previously_closed, new, 1)
        else:
            paths["IMPLEMENTATION_CHECKLIST.md"] = replace_once(
                paths["IMPLEMENTATION_CHECKLIST.md"], old, new,
                "IMPLEMENTATION_CHECKLIST.md docs verification",
            )
    return paths


def write_atomic(path: Path, text: str) -> None:
    mode = path.stat().st_mode & 0o777
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(text)
        temporary_path = Path(temporary.name)
    os.chmod(temporary_path, mode)
    os.replace(temporary_path, path)


def apply_docs(close_docs: bool = False) -> None:
    for relative, planned in document_updates(close_docs).items():
        path = ROOT / relative
        current = path.read_text(encoding="utf-8")
        if current != planned:
            write_atomic(path, planned)
            print(f"updated {relative}")
        else:
            print(f"unchanged {relative}")


def verify_docs(closed: bool = False) -> None:
    expected = document_updates(close_docs=closed)
    for relative, planned in expected.items():
        current = (ROOT / relative).read_text(encoding="utf-8")
        if current != planned:
            raise ValueError(f"{relative} differs from the planned checkpoint record")
    flagship = expected["FLAGSHIP_EFFECT_COMPARISON.md"]
    if "Pitch Bypass Mode remains unimplemented" in flagship:
        raise ValueError("the current Pitch bypass status remains contradictory")
    print("Verified Fractal Pitch Bypass source, comparison, matrix, latency, and checklist edits.")


def upsert(records: list[dict[str, Any]], value: dict[str, Any]) -> None:
    for index, record in enumerate(records):
        if record.get("name") == value["name"]:
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def make_record(implementation_commit: str) -> dict[str, Any]:
    resources = (
        "Four sequential AMD Ryzen 9 5950X Linux Release runs used four-voice "
        "Quad Chromatic Delay at 48 kHz stereo/128 frames (2.666667 ms callback "
        "budget), 2,000 warmups, and 20,000 measured callbacks/mode. Whole-effect "
        "CPU-time p50/p95/p99/p99.9/max ranges: active 23.29–23.78/29.40–30.08/"
        "32.33–37.16/40.01–45.00/45.41–58.73%; MUTE FX IN 17.40–17.55/"
        "21.86–22.54/23.29–28.01/31.16–41.44/33.64–50.89%; THRU 0.04/0.04/"
        "0.04/0.04–0.19/0.34–0.71%. One active run had two wall-time deadline "
        "misses; every other mode/run had zero. The active-minus-MUTE p95 differences "
        "across separate runs are 7.16–7.69 points and do not isolate incremental "
        "bypass cost. Native state is 2,777,792 B in all modes with zero measured "
        "memory delta. Existing Balanced wet latency is 5.333 ms at 48 kHz and dry "
        "is immediate; native tests verify allocation-free processing. These are "
        "desktop processor-call shares, not Fractal DSP-meter percentages or device guarantees."
    )
    status = (
        f"Implementation/docs commit {implementation_commit} is published on "
        "origin/main. Native, local Guitar-TECHS browser/WASM Play/capture, focused "
        "Windows parser/processor, all 117 MinGW targets, and the four-run CPU/memory "
        "benchmark pass. Documentation and research checks pass; the exhaustive "
        "Pitch mode list, exact Mark II Turbo/firmware applicability, and physical/device checks remain open."
    )
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            "Fractal FM9-family Pitch block. The November 2026 Blocks Guide cover "
            "names FM9; the live FM9 Downloads page describes the linked guide as "
            "Axe-Fx III/FM3 material and lists firmware v12.0 for Original/Turbo. "
            "The FM9 Owner's Manual v3.x is dated August 17, 2022 and covers Original/Turbo. "
            "Exact Mark II Turbo applicability and installed firmware are unknown."
        ),
        "feature": (
            "Implement two source-named project-authored Pitch Bypass Mode behaviors "
            "on existing Chromatic Pitch ID 112 without changing picker membership."
        ),
        "category": "Pitch",
        "picker_index": 112,
        "display_number": 113,
        "documented_controls": (
            "The November 2026 Blocks Guide common Bypass Mode definitions (printed "
            "p. 4 / PDF p. 5) describe THRU as a complete shunt and MUTE FX IN as "
            "muting effect inputs while dry and tails continue. The Guide says "
            "available modes vary by block; the Pitch Mix page (printed p. 86 / PDF "
            "p. 87) lists Bypass Mode but not its choices. The FM9 Owner's Manual "
            "v3.x (Original/Turbo, August 17, 2022), printed p. 59, specifically "
            "suggests MUTE FX IN or another option such as THRU for Pitch depending "
            "on type/settings. It does not publish an exhaustive type-specific menu."
        ),
        "project_controls": (
            "Project-authored THRU is the default and passes bypassed audio unchanged. "
            "MUTE FX IN sends zero new samples to the pitch processor while retaining "
            "the project's dry Mix path and stored Quad Chromatic Delay tails; project "
            "Input Gain does not change dry signal. Browser/WASM appends the choice at "
            "index 55 of the 56-value vector and accepts earlier vectors. Windows "
            "startup options select the mode and bypass state. No saved-preset state, "
            "Fractal settings, DSP, or sound parity is claimed."
        ),
        "verification": {
            "native": (
                "make -s test-fractal-chromatic-pitch passes exact THRU identity with "
                "non-neutral controls, invalid enum fallback, 65% dry output at 35% "
                "Mix, retained warmed Quad Delay tail, Input Gain isolation, stable "
                "memory, and zero process allocations."
            ),
            "browser_wasm": (
                "HeadlessChrome 151 make -s -o web-build "
                "web-test-fractal-chromatic-pitch-bypass passes the existing local "
                "Guitar-TECHS stereo DI at 48 kHz through normal Play/capture for both "
                "modes (48,000 frames each). THRU RMS is 0.0348275; MUTE FX IN RMS is "
                "0.0229256 versus expected 0.0226379 at 65% dry, absolute error "
                "0.0002877 within the 5% allowance. Active effect memory is unchanged; "
                "the browser/native chain comparison passes."
            ),
            "windows": (
                "make -s test-windows-fractal-chromatic-pitch-bypass passes the focused "
                "WASAPI parser/startup-route CTest (1/1), including THRU identity, "
                "MUTE FX IN dry Mix, Input Gain isolation, finite output, and zero "
                "callback allocations. This does not test a physical Windows endpoint."
            ),
            "mingw": (
                "make -s windows-cross-build passes all 117 MinGW targets, including "
                "the Windows host, WASAPI processor, and Pitch benchmark."
            ),
            "resources": resources,
            "documentation": (
                "brand/FRACTAL.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, "
                "LATENCY_AND_QUALITY.md, IMPLEMENTATION_CHECKLIST.md, and this ledger "
                "record the evidence, project behavior, resources, and remaining "
                "uncertainties. make -s test-docs, make -s research-verify, jq empty "
                "research-state.json, and git diff --check pass."
            ),
        },
        "remaining": [
            "The exhaustive type-specific Pitch Bypass Mode list and exact behavior across all Pitch types/settings remain unpublished.",
            "Exact FM9 Mark II Turbo applicability and installed firmware remain unknown.",
            "Human listening, physical FM9 menu/mode confirmation, physical Windows endpoint playback, and sustained Android/Linux/Windows device timing remain manual.",
            "No Fractal DSP-meter share, algorithm, settings, or sound parity is established by the project implementation or desktop benchmark.",
        ],
        "official_sources": [
            {
                "title": "Fractal Audio Systems Blocks Guide",
                "url": BLOCKS_GUIDE,
                "revision": (
                    "November 2026; cover names FM9. Common Bypass Mode definitions "
                    "printed p. 4 / PDF p. 5; Pitch Mix page printed p. 86 / PDF p. 87; "
                    "checked 2026-12-14."
                ),
            },
            {
                "title": "FM9 Owner's Manual v3.x",
                "url": FM9_MANUAL,
                "revision": (
                    "August 17, 2022, v3.x, Original/Turbo; Bypass and Level section "
                    "printed p. 59; checked 2026-12-14."
                ),
            },
            {
                "title": "FM9 Downloads and firmware compatibility",
                "url": FM9_DOWNLOADS,
                "revision": (
                    "Live page checked 2026-12-14; linked guide described as Axe-Fx "
                    "III/FM3 material; firmware v12.0 lists FM9 Original/Turbo without "
                    "separately naming Mark II Turbo."
                ),
            },
        ],
        "source_urls": [
            BLOCKS_GUIDE + "#page=5",
            BLOCKS_GUIDE + "#page=87",
            FM9_MANUAL + "#page=64",
            FM9_DOWNLOADS,
        ],
        "qualification": (
            "Fractal's model manual names MUTE FX IN and THRU as possible Pitch "
            "approaches, but the exhaustive type-specific menu and behavior are not "
            "published. The two behaviors, default, path handling, and implementation "
            "are project choices. Do not infer Mark II Turbo applicability, installed "
            "firmware, Fractal DSP usage, hardware behavior, or sound parity."
        ),
        "implementation_commit": implementation_commit,
        "status": status,
    }


def updated_state(state: dict[str, Any], implementation_commit: str) -> dict[str, Any]:
    current = state.get("current_checkpoint")
    cursor = state.get("continuation_cursor")
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    if not isinstance(cursor, dict) or cursor.get("next_feature") != EXPECTED_CURSOR:
        raise ValueError("flagship continuation cursor changed; preserve and review it")
    if not re.fullmatch(r"[0-9a-f]{40}", implementation_commit):
        raise ValueError("implementation commit must be a full 40-character SHA")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    record = make_record(implementation_commit)
    upsert(result["completed_checkpoints"], record)
    upsert(result["active_goal_checkpoints"], record)
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = implementation_commit
    result["current_checkpoint"] = {
        "name": NAME,
        "date": DATE,
        "category": "Pitch",
        "picker_index": 112,
        "display_number": 113,
        "status": record["status"],
    }
    result["latest_audit"] = copy.deepcopy(record)
    result["continuation_cursor"]["next_device"] = (
        "Fractal FM9 Mark II Turbo — Pitch Tracking/Detector Source"
    )
    result["continuation_cursor"]["next_feature"] = NEXT_FEATURE
    result["continuation_cursor"]["qualification"] = (
        f"{NAME} implementation/docs commit {implementation_commit} is published "
        "and recorded. The exhaustive Pitch bypass menu and exact model/firmware "
        "applicability remain unknown. Continue the separate Pitch Tracking/Detector "
        "Source audit only with exact-model evidence; preserve picker membership and "
        "the independent research, expression-volume, footswitch-display, capability-audit, "
        "and XR1 cursors."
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
    current = state.get("current_checkpoint", {})
    latest = state.get("latest_audit", {})
    if current.get("name") != NAME or latest.get("name") != NAME:
        raise ValueError("current_checkpoint/latest_audit do not identify Pitch Bypass Mode")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue was not preserved")
    for list_name in ("completed_checkpoints", "active_goal_checkpoints"):
        matches = [
            item for item in state.get(list_name, [])
            if isinstance(item, dict) and item.get("name") == NAME and item.get("date") == DATE
        ]
        if len(matches) != 1:
            raise ValueError(f"{list_name} must contain one Pitch Bypass checkpoint")
    implementation = latest.get("implementation_commit")
    if not isinstance(implementation, str) or not re.fullmatch(r"[0-9a-f]{40}", implementation):
        raise ValueError("checkpoint is missing its full implementation SHA")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("flagship continuation cursor was not advanced")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", implementation, "origin/main"],
        cwd=ROOT, check=True,
    )
    if git("branch", "--show-current") != "main" or git("rev-parse", "HEAD") != git("rev-parse", "origin/main"):
        raise ValueError("local main must match freshly fetched origin/main")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "mode",
        choices=("plan-docs", "apply-docs", "close-docs", "verify-docs", "plan-state", "apply-state", "verify-state"),
    )
    mode = parser.parse_args().mode
    if mode == "plan-docs":
        planned = document_updates()
        for relative, value in planned.items():
            current = (ROOT / relative).read_text(encoding="utf-8")
            print(f"{'change' if current != value else 'keep'} {relative}")
        print("Plan only; documentation files unchanged")
        return 0
    if mode == "apply-docs":
        apply_docs()
        verify_docs()
        return 0
    if mode == "close-docs":
        apply_docs(close_docs=True)
        verify_docs(closed=True)
        return 0
    if mode == "verify-docs":
        verify_docs(closed=True)
        return 0

    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if mode == "verify-state":
        verify_state(state)
        print(f"Verified published {NAME}: {state['latest_audit']['implementation_commit']}")
        print(f"Completed checkpoints: {len(state['completed_checkpoints'])}; queued: 19")
        return 0
    implementation_commit = git("rev-parse", "HEAD")
    planned = updated_state(state, implementation_commit)
    if mode == "plan-state":
        print(f"Checkpoint: {NAME}")
        print(f"Implementation/docs commit: {implementation_commit}")
        print(f"Completed checkpoints after apply: {len(planned['completed_checkpoints'])}")
        print(f"Independent research items preserved: {len(planned['next_research'])}")
        print(f"Next feature: {NEXT_FEATURE}")
        print("Plan only; research-state.json unchanged")
        return 0
    if git("branch", "--show-current") != "main" or implementation_commit != git("rev-parse", "origin/main"):
        raise ValueError("apply-state requires the published implementation on synchronized main")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", implementation_commit, "origin/main"],
        cwd=ROOT, check=True,
    )
    write_state(planned)
    print("Updated Pitch Bypass source/performance record and continuation cursor.")
    print("Other queues and cursors are preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
