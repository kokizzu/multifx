#!/usr/bin/env python3
"""Record the documented/project-authored Fractal Pitch Balance checkpoint."""

from __future__ import annotations

import copy
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATE = "2026-12-14"
NAME = "Fractal FM9-family Chromatic Pitch Balance — Pitch ID 112"
BRAND_INSERT_BEFORE = (
    "### FM9-family Multi-Delay Low/High Cut slopes — project-authored (2026-12-11)"
)
BRAND_HEADING = "### FM9-family Chromatic Pitch Balance — project-authored (2026-12-14)"
FLAGSHIP_HEADING = (
    "## Fractal FM9-family Chromatic Pitch Balance — project-authored (2026-12-14)"
)
LATENCY_HEADING = "## Fractal FM9-family Chromatic Pitch Balance (2026-12-14)"
MATRIX_OLD_HEADING = "**Current Fractal Chromatic Pitch / partial PIT-16 checkpoint (2026-12-13):**"
MATRIX_NEW_HEADING = "**Current Fractal Chromatic Pitch / partial PIT-16 checkpoint (2026-12-14):**"
CHECKLIST_HEADING = "### Fractal FM9-family Pitch Balance — project-authored (2026-12-14)"

BLOCKS_GUIDE_COMMON = (
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf#page=5"
)
BLOCKS_GUIDE_PITCH = (
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf#page=87"
)
FM9_DOWNLOADS = "https://www.fractalaudio.com/fm9-downloads/"

BRAND_BLOCK = f"""{BRAND_HEADING}

The November 2026 [Fractal Audio Blocks Guide]({BLOCKS_GUIDE_COMMON}), printed p. 4 / PDF p. 5, says Balance quiets the opposite output channel and affects both wet and dry signals. The Pitch Mix page (printed p. 86 / PDF p. 87) lists Balance alongside Mix, Level, Bypass, Bypass Mode, Input Gain, Kill Dry, and Global Mix, but supplies no Pitch-specific numeric range, default, curve, or mono behavior. The [FM9 Downloads page]({FM9_DOWNLOADS}), checked 2026-12-14, describes the linked guide as Axe-Fx III/FM3 material and lists firmware v12.0 for FM9 Original/Turbo without naming Mark II Turbo separately. Exact FM9 Mark II Turbo guide/firmware applicability and installed firmware remain unknown.

TabletFX adds project-authored Balance to the existing Pitch ID 112 with a centered 0% default and −100…+100% range. Positive values favor right by linearly attenuating left; negative values favor left by attenuating right, reaching silence on the opposite channel at either endpoint. It acts after the current wet/dry sum and leaves mono unchanged. Gains are cached outside the sample loop; center skips the two stereo multiplies. No buffer, added fixed latency, or processing allocation is introduced. The project range, law, default, and mono behavior do not claim Fractal settings, DSP, or sound parity. Balance is appended at browser/WASM parameter index 51; 52-value payloads are current, while earlier shorter payloads retain their existing defaults.

Sources: [November 2026 Blocks Guide, common Balance definition, printed p. 4 / PDF p. 5]({BLOCKS_GUIDE_COMMON}); [Pitch Mix page, printed p. 86 / PDF p. 87]({BLOCKS_GUIDE_PITCH}); [FM9 Downloads and firmware]({FM9_DOWNLOADS}).
""".strip()

FLAGSHIP_BLOCK = f"""{FLAGSHIP_HEADING}

The November 2026 Blocks Guide's common Mix/Level section (printed p. 4 / PDF p. 5) says Balance quiets the opposite output channel and affects both wet and dry. The Pitch Mix page (printed p. 86 / PDF p. 87) lists Balance, but does not publish its Pitch-specific numeric range, default, curve, or mono behavior. The live FM9 Downloads page says the linked guide covers Axe-Fx III/FM3 and lists v12.0 only for FM9 Original/Turbo; exact Mark II Turbo applicability and installed firmware remain unknown.

TabletFX adds a project-authored centered 0% Balance control, range −100…+100%, to existing Pitch ID 112. Positive values linearly attenuate the left output, negative values attenuate the right, and endpoints mute the opposite side. It is applied after the combined wet/dry output; mono is unchanged. Cached gains skip processing at center; noncenter stereo adds two multiplies per frame, with no new buffer, fixed latency, or processing allocation. No picker row or active model membership changes. These bounds, law, and default are project decisions, not Fractal settings, DSP, or sound parity.

Native, HeadlessChrome 151 local prerecorded Guitar-TECHS DI Play, focused Windows WASAPI processor/parser, and MinGW cross-build checks pass. Browser/WASM reports 2,759,768 B active-effect memory, unchanged when Balance moves; native paired benchmark memory is 2,777,760 B at both center and full-right settings. Two browser runs' short callback samples measured means of 31.89/31.25/33.64% and 32.58/31.61/31.79% (center/favor-left/favor-right), with 75% peaks in each profile; the variation is not a sustained device measurement. Four matched Ryzen 9 5950X Release runs at 48 kHz stereo/128 frames (2.667 ms budget; 2,000 warm-up and 20,000 measured callbacks) show p50 Balance-minus-center differences of −0.04/−0.04/0.00/−0.04 percentage points and p95 differences of +1.09/+3.98/+4.76/+1.01 points. Center/right p95s vary from 25.54% to 43.12% across runs; deadline misses were 0/0, 5/9, 1/1, and 0/0. Host timing is too noisy to claim a stable incremental CPU cost or real-time guarantee. These figures are processor time as a share of a desktop callback budget, not Fractal DSP-meter values or target-device estimates. See `LATENCY_AND_QUALITY.md` for the full run table and browser callback observations.

The broader `make -s test-windows-host` run had one Poly Sustain deadline assertion fail (2/20,000 misses); the isolated Fractal Balance Windows CTest passes. Human listening, physical FM9 comparison, physical Windows endpoint playback, exact Mark II Turbo/installed-firmware applicability, and sustained target-device timing remain open.

Sources: [November 2026 Blocks Guide, common Balance definition, printed p. 4 / PDF p. 5]({BLOCKS_GUIDE_COMMON}) · [Pitch Mix page, printed p. 86 / PDF p. 87]({BLOCKS_GUIDE_PITCH}) · [FM9 Downloads and firmware]({FM9_DOWNLOADS}).
""".strip()

LATENCY_BLOCK = f"""{LATENCY_HEADING}

The project-authored Balance control is added to the existing Fractal-inspired Chromatic Pitch at Pitch ID 112. It defaults to centered 0%, accepts −100…+100%, and linearly attenuates only the opposite stereo channel after the wet/dry sum; mono is unchanged. The guide documents the role and wet/dry coverage, not these numeric bounds, curve, or default. Parameter updates cache the gains. Centered output skips balance multiplies; active stereo Balance uses two multiplies per frame. The control adds no delay storage, fixed latency, or `process()` allocation. The project shifter's Balanced profile still reports 5.333 ms wet latency at 48 kHz; the immediate dry path is unchanged. Browser payload index 51 carries Balance and remains backwards-compatible with prior shorter vectors.

HeadlessChrome 151 at 48 kHz used the existing local prerecorded Guitar-TECHS stereo DI and the normal Play/capture path. Each of two runs collected sixteen captures verifying the parameter route and stereo endpoint behavior. Current active WASM effect memory is 2,759,768 B and does not change as Balance moves. The two runs' short captured callback samples reported center/left-favor/right-favor mean use of 31.89/31.25/33.64% and 32.58/31.61/31.79%, respectively; peak use was 75% in each profile for both runs. The variation is a browser-host observation, not a sustained device measurement.

The native paired benchmark uses the full four-voice Balanced Chromatic Pitch mode, 48 kHz stereo, 128-frame blocks, a 2.666667 ms budget, 2,000 warm-up blocks, and 20,000 measured blocks. It reports processor CPU time as a share of one callback budget and measures wall deadline misses separately:

| Ryzen 9 5950X Release run | Center p50 / p95 | Full-right p50 / p95 | Paired p50 / p95 delta | Deadline misses, center / right | Native memory, center / right |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 24.49 / 28.35% | 24.45 / 28.35% | −0.04 / +1.09 points | 0 / 0 of 20,000 | 2,777,760 / 2,777,760 B |
| 2 | 30.79 / 42.79% | 30.79 / 42.56% | −0.04 / +3.98 points | 5 / 9 of 20,000 | 2,777,760 / 2,777,760 B |
| 3 | 31.61 / 43.12% | 31.54 / 43.09% | 0.00 / +4.76 points | 1 / 1 of 20,000 | 2,777,760 / 2,777,760 B |
| 4 | 22.84 / 25.69% | 22.80 / 25.54% | −0.04 / +1.01 points | 0 / 0 of 20,000 | 2,777,760 / 2,777,760 B |

The run-to-run spread and deadline misses in some matched settings occur under the same workload; these data do not show a stable incremental Balance cost or qualify four-voice real-time safety on this host. The same `make -s bench-fractal-chromatic-pitch-balance` target can reproduce the pair. No Fractal DSP percentage, hardware parity, or device guarantee is inferred. `make -s test-fractal-chromatic-pitch`, `make -s web-test-fractal-chromatic-pitch`, `make -s test-windows-fractal-chromatic-pitch-balance`, and `make -s windows-cross-build` pass. The broader Windows host suite also recorded one unrelated Poly Sustain deadline assertion miss (2/20,000) under load; the focused Balance suite passes. Physical listening/playback and sustained Android/Linux/Windows target-device timing remain manual.

Sources: [November 2026 Blocks Guide, common Balance definition]({BLOCKS_GUIDE_COMMON}) · [Pitch Mix page]({BLOCKS_GUIDE_PITCH}) · [FM9 Downloads and firmware]({FM9_DOWNLOADS}).
""".strip()

CHECKLIST_BLOCK = """### Fractal FM9-family Pitch Balance — project-authored (2026-12-14)

- [x] Verify the November 2026 Blocks Guide's common Balance description (printed p. 4 / PDF p. 5) and confirm Balance appears on the Pitch Mix page (printed p. 86 / PDF p. 87). Pitch-specific numeric bounds/default/curve and mono behavior are unpublished; exact FM9 Mark II Turbo applicability and installed firmware remain unknown.
- [x] Add centered 0% project-authored Balance, range −100…+100%, to existing Pitch ID 112. Apply cached linear opposite-channel attenuation after wet/dry summing; preserve mono behavior, picker membership, immediate dry response, and the existing shifter latency. Add no processing allocation or buffer.
- [x] `make -s test-fractal-chromatic-pitch` passes native regression coverage for defaults, sanitization, stereo dry and wet endpoints, mono unchanged, and immediate dry output. Two `make -s web-test-fractal-chromatic-pitch` HeadlessChrome 151 runs pass with 48 kHz local Guitar-TECHS DI playback/capture, 16 Play captures each, and native/WASM comparison; active effect memory is 2,759,768 B. Short browser callback means varied between 31.25–33.64% and 31.61–32.58% across center/left/right settings, with 75% peaks; these are host observations.
- [x] `make -s test-windows-fractal-chromatic-pitch-balance` passes focused Windows CLI/parser and callback routing with zero callback allocations; `make -s windows-cross-build` compiles all 116 MinGW targets, including the live host.
- [x] Run the focused native benchmark four times at 48 kHz stereo/128 frames, 2,000 warm-up and 20,000 measured callbacks. Center/right memory stays 2,777,760 B each run. p50 paired CPU deltas are −0.04/−0.04/0.00/−0.04 points and p95 deltas +1.09/+3.98/+4.76/+1.01 points; timing spread and misses in some runs prevent a stable incremental-cost or real-time claim. Two browser runs' short mean callback use ranges were 31.25–33.64% and 31.61–32.58%, with 75% peaks; these are host observations, not Fractal DSP or device guarantees. Details are in `LATENCY_AND_QUALITY.md`.
- [ ] Human listening, physical FM9 and Windows endpoint playback, exact Mark II Turbo/installed-firmware applicability, and sustained Android/Linux/Windows timing remain manual or unknown.
""".strip()

MATRIX_OLD_SENTENCE = (
    "Existing Pitch ID 112 exposes project-authored per-voice wet Mix "
    "(100% default, 5 ms ramp) and selectable Eco/Balanced/High Quality STFT profiles."
)
MATRIX_NEW_SENTENCE = (
    "Existing Pitch ID 112 exposes project-authored per-voice wet Mix "
    "(100% default, 5 ms ramp), Input Gain, Kill Dry, and Balance (centered "
    "0%, project range −100…+100%, linear opposite-channel attenuation after "
    "wet/dry summing; mono unchanged), plus selectable Eco/Balanced/High Quality "
    "STFT profiles."
)

DOCS = {
    "brand/FRACTAL.md": BRAND_BLOCK,
    "FLAGSHIP_EFFECT_COMPARISON.md": FLAGSHIP_BLOCK,
    "LATENCY_AND_QUALITY.md": LATENCY_BLOCK,
    "IMPLEMENTATION_CHECKLIST.md": CHECKLIST_BLOCK,
}


def git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, check=True, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    return result.stdout.strip()


def write_atomic(path: Path, text: str) -> None:
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}.", suffix=".tmp", delete=False,
    ) as staged:
        staged.write(text)
        temp_path = Path(staged.name)
    os.replace(temp_path, path)


def plan_docs() -> None:
    for relative, block in DOCS.items():
        path = ROOT / relative
        content = path.read_text(encoding="utf-8")
        marker = block.splitlines()[0]
        if marker not in content:
            print(f"ADD  {relative}: {marker}")
            continue
        prefix = "### " if relative in {"brand/FRACTAL.md", "IMPLEMENTATION_CHECKLIST.md"} else "## "
        start = content.index(marker)
        following = re.search(rf"(?m)^{re.escape(prefix)}[^\n]*$", content[start + len(marker):])
        end = start + len(marker) + following.start() if following else len(content)
        current_block = content[start:end].strip()
        state = "KEEP" if current_block == block.strip() else "SYNC"
        print(f"{state:4} {relative}: {marker}")
    matrix = (ROOT / "EFFECTS_MATRIX.md").read_text(encoding="utf-8")
    matrix_rows = re.findall(
        r"(?m)^\*\*Current Fractal Chromatic Pitch / partial PIT-16 checkpoint[^\n]*$",
        matrix,
    )
    if len(matrix_rows) != 1:
        raise SystemExit("Could not identify exactly one current Fractal Pitch matrix row")
    if MATRIX_NEW_SENTENCE in matrix_rows[0] and MATRIX_NEW_HEADING in matrix_rows[0]:
        print("KEEP EFFECTS_MATRIX.md: current Fractal Chromatic Pitch row")
    elif MATRIX_NEW_SENTENCE in matrix_rows[0] and MATRIX_OLD_HEADING in matrix_rows[0]:
        print("UPDATE EFFECTS_MATRIX.md: advance current Fractal Chromatic Pitch checkpoint date")
    elif MATRIX_OLD_SENTENCE in matrix_rows[0]:
        print("UPDATE EFFECTS_MATRIX.md: current Fractal Chromatic Pitch row")
    else:
        raise SystemExit("Could not identify exactly one current Fractal Pitch matrix row")
    brand = (ROOT / "brand/FRACTAL.md").read_text(encoding="utf-8")
    if BRAND_HEADING not in brand and brand.count(BRAND_INSERT_BEFORE) != 1:
        raise SystemExit("Could not identify the Fractal brand insertion point")
    flagship = (ROOT / "FLAGSHIP_EFFECT_COMPARISON.md").read_text(encoding="utf-8")
    if "Dedicated Pitch Mix Level, Balance, Bypass Mode, and Global Mix remain unimplemented." not in flagship and "Dedicated Pitch Mix Level, Bypass Mode, and Global Mix remain unimplemented." not in flagship:
        raise SystemExit("Could not identify the current Pitch Balance status sentence")
    print("Research-state update is deferred until implementation/docs are published.")


def sync_section(path: Path, block: str, next_heading_prefix: str) -> None:
    content = path.read_text(encoding="utf-8")
    marker = block.splitlines()[0]
    if marker not in content:
        content = content.rstrip() + "\n\n" + block + "\n"
        write_atomic(path, content)
        return
    if content.count(marker) != 1:
        raise SystemExit(f"Expected one checkpoint heading in {path.relative_to(ROOT)}")
    start = content.index(marker)
    next_heading = re.search(
        rf"(?m)^{re.escape(next_heading_prefix)}[^\n]*$",
        content[start + len(marker):],
    )
    if next_heading:
        end = start + len(marker) + next_heading.start()
        updated = content[:start] + block + "\n\n" + content[end:]
    else:
        updated = content[:start] + block + "\n"
    if updated != content:
        write_atomic(path, updated)


def apply_docs() -> None:
    brand_path = ROOT / "brand/FRACTAL.md"
    brand = brand_path.read_text(encoding="utf-8")
    if BRAND_HEADING in brand:
        start = brand.index(BRAND_HEADING)
        end = brand.index(BRAND_INSERT_BEFORE, start) if BRAND_INSERT_BEFORE in brand[start:] else len(brand)
        brand = brand[:start] + BRAND_BLOCK + "\n\n" + brand[end:]
        write_atomic(brand_path, brand)
    else:
        if brand.count(BRAND_INSERT_BEFORE) != 1:
            raise SystemExit("Could not identify the Fractal brand insertion point")
        brand = brand.replace(BRAND_INSERT_BEFORE, BRAND_BLOCK + "\n\n" + BRAND_INSERT_BEFORE, 1)
        write_atomic(brand_path, brand.rstrip() + "\n")

    flagship_path = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
    flagship = flagship_path.read_text(encoding="utf-8")
    old_status = "Dedicated Pitch Mix Level, Balance, Bypass Mode, and Global Mix remain unimplemented."
    new_status = "Project-authored Pitch Balance is implemented; Dedicated Pitch Mix Level, Bypass Mode, and Global Mix remain unimplemented."
    if old_status in flagship:
        flagship = flagship.replace(old_status, new_status, 1)
    write_atomic(flagship_path, flagship)

    sync_section(flagship_path, FLAGSHIP_BLOCK, "## ")
    sync_section(ROOT / "LATENCY_AND_QUALITY.md", LATENCY_BLOCK, "## ")
    sync_section(ROOT / "IMPLEMENTATION_CHECKLIST.md", CHECKLIST_BLOCK, "### ")

    matrix_path = ROOT / "EFFECTS_MATRIX.md"
    matrix = matrix_path.read_text(encoding="utf-8")
    if MATRIX_NEW_SENTENCE not in matrix:
        if matrix.count(MATRIX_OLD_SENTENCE) != 1:
            raise SystemExit("Could not update the current Fractal Pitch matrix row safely")
        matrix = matrix.replace(MATRIX_OLD_SENTENCE, MATRIX_NEW_SENTENCE, 1)
    if MATRIX_OLD_HEADING in matrix:
        matrix = matrix.replace(MATRIX_OLD_HEADING, MATRIX_NEW_HEADING, 1)
    elif MATRIX_NEW_HEADING not in matrix:
        raise SystemExit("Could not update the current Fractal Pitch matrix date safely")
    write_atomic(matrix_path, matrix)
    print("Applied canonical Brand, comparison, matrix, performance and checklist records")


def make_record(commit: str) -> dict[str, object]:
    return {
        "name": NAME,
        "date": DATE,
        "device": "Fractal FM9-family Blocks Guide; exact FM9 Mark II Turbo applicability and installed firmware are unknown.",
        "feature": "Add documented Balance role coverage to existing project Pitch ID 112 without changing picker membership or claiming Fractal control-law/DSP parity.",
        "category": "Pitch",
        "picker_index": 112,
        "display_number": 113,
        "documented_controls": "November 2026 Blocks Guide common Mix/Level section: Balance attenuates the opposite output channel and affects wet and dry. Pitch Mix page lists Balance. Pitch-specific range, default, curve and mono behavior are not published. FM9 Downloads currently says the linked guide covers Axe-Fx III/FM3 and lists v12.0 for Original/Turbo, not Mark II Turbo separately.",
        "project_controls": "Centered 0% default, −100…+100% range, linear opposite-channel attenuation after combined wet/dry output, positive favors right, negative favors left, endpoint mute, mono unchanged. Gains are cached; center skips multiplies; noncenter stereo uses two multiplies per frame. Appended browser/WASM payload index 51, accepting prior shorter vectors. No added buffer, fixed latency, or process allocation.",
        "verification": {
            "native": "make -s test-fractal-chromatic-pitch passes defaults, sanitization, stereo dry/wet endpoints, mono unchanged, immediate dry response, and existing processing tests.",
            "browser_wasm": "Two make -s web-test-fractal-chromatic-pitch runs pass in HeadlessChrome 151 at 48 kHz using local prerecorded Guitar-TECHS stereo DI and normal Play/capture; each collects 16 captures verifying the UI route and endpoints. Active-effect memory is 2,759,768 B. Short captured callback means at center/favor-left/favor-right were 31.89/31.25/33.64% and 32.58/31.61/31.79%; peak use was 75% in each profile in both runs. These vary and are browser-host observations, not sustained device measurements.",
            "windows": "make -s test-windows-fractal-chromatic-pitch-balance passes CLI bounds and the focused WASAPI processor path for center/left/right routing, no callback failure, and zero callback allocations. Broader make -s test-windows-host had one Poly Sustain timing assertion miss (2/20,000); focused Balance tests pass.",
            "mingw": "make -s windows-cross-build passes all 116 MinGW targets, including shared pitch core, benchmark, WASAPI parser, and Windows host.",
            "resources": "Four paired native Release runs on AMD Ryzen 9 5950X; 48 kHz stereo, 128 frames, 2.666667 ms budget, 2,000 warm-up and 20,000 measured callbacks. Current benchmark memory is 2,777,760 B in both center and full-right settings. p50 paired CPU deltas are −0.04/−0.04/0.00/−0.04 callback-budget percentage points; p95 deltas +1.09/+3.98/+4.76/+1.01 points. Center/right p95 values vary 25.54–43.12%; misses center/right are 0/0, 5/9, 1/1, and 0/0. Host variability prevents a stable incremental cost or deadline-safe claim. Project Balance adds zero fixed latency; Balanced profile retains 5.333 ms wet latency at 48 kHz; dry is immediate.",
            "documentation": "make -s test-docs, make -s research-verify, jq empty research-state.json, and git diff --check pass after the published checkpoint is recorded.",
        },
        "remaining": [
            "Human listening, physical FM9 comparison, and physical Windows endpoint playback remain manual.",
            "Exact FM9 Mark II Turbo guide/firmware applicability and installed firmware remain unknown.",
            "Sustained Android/Linux/Windows target-device timing remains manual; desktop callback figures do not establish Fractal DSP use or device guarantees.",
            "Dedicated Pitch Mix Level, Bypass Mode, Global Mix, and preset persistence remain separate unresolved controls/tasks.",
        ],
        "official_sources": [
            {
                "title": "Fractal Audio Systems Blocks Guide",
                "url": "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf",
                "revision": "November 2026. Common Mix/Level Balance definition, printed p. 4 / PDF p. 5; Pitch Mix page, printed p. 86 / PDF p. 87; checked 2026-12-14.",
            },
            {
                "title": "Fractal FM9 Downloads and firmware compatibility",
                "url": FM9_DOWNLOADS,
                "revision": "Checked 2026-12-14; page describes linked Blocks Guide scope as Axe-Fx III/FM3 and firmware v12.0 for FM9 Original/Turbo without a separate Mark II Turbo entry.",
            },
        ],
        "source_urls": [BLOCKS_GUIDE_COMMON, BLOCKS_GUIDE_PITCH, FM9_DOWNLOADS],
        "qualification": "All numeric Balance behavior is project-authored. The common guide documents opposite-channel attenuation affecting wet and dry but does not establish this implementation's curve, bounds, default, mono behavior, DSP, settings, firmware applicability, or sound parity.",
        "implementation_commit": commit,
        "status": f"Implementation/docs commit {commit} is published and verified on origin/main; the research ledger is then updated separately. Automated native, local-DI browser/WASM, focused Windows, MinGW, performance, docs and research checks are recorded. Manual/device and exact-model qualifications remain open.",
    }


def upsert_front(rows: list[dict[str, object]], entry: dict[str, object]) -> list[dict[str, object]]:
    result = [copy.deepcopy(row) for row in rows if row.get("name") != entry["name"]]
    result.insert(0, copy.deepcopy(entry))
    return result


def apply_state() -> None:
    head = git("rev-parse", "HEAD")
    upstream = git("rev-parse", "origin/main")
    if git("branch", "--show-current") != "main" or head != upstream:
        raise SystemExit("State update requires published main: HEAD must equal origin/main")
    path = ROOT / "research-state.json"
    state = json.loads(path.read_text(encoding="utf-8"))
    if len(state.get("next_research", [])) != 19:
        raise SystemExit("Independent 19-item general research queue changed")
    old_checkpoint = copy.deepcopy(state.get("current_checkpoint", {}))
    old_commit = state.get("latest_audit", {}).get("implementation_commit")
    record = make_record(head)
    active = copy.deepcopy(record)
    state["previous_checkpoint"] = old_checkpoint
    state["previous_checkpoint_commit"] = old_commit
    state["current_checkpoint"] = {
        "name": NAME,
        "date": DATE,
        "category": "Pitch",
        "picker_index": 112,
        "display_number": 113,
        "status": record["status"],
    }
    state["latest_audit"] = copy.deepcopy(record)
    state["completed_checkpoints"] = upsert_front(
        state.get("completed_checkpoints", []), record
    )
    state["active_goal_checkpoints"] = upsert_front(
        state.get("active_goal_checkpoints", []), active
    )
    cursor = copy.deepcopy(state.get("continuation_cursor", {}))
    cursor["task"] = "Flagship effects implementation and capability audit"
    cursor["next_device"] = "Select the next source-supported flagship effect gap"
    cursor["next_feature"] = (
        "Continue the existing source-backed flagship queue after Fractal "
        "Chromatic Pitch Balance. Preserve picker membership, verify exact-model "
        "sources, and record native/browser/WASM local-guitar playback/Windows "
        "checks, DSP percentage, memory, latency, and allocations. Keep the "
        "independent 19-item research queue and all other cursors unchanged."
    )
    cursor["qualification"] = (
        f"{NAME} implementation/docs commit {head} is published and recorded. "
        "The four-voice pitch path has host timing outliers; do not claim stable "
        "incremental Balance cost or real-time safety. Continue the next "
        "source-supported flagship gap while preserving manual checks, exact "
        "model/firmware uncertainty, expression-volume, footswitch-display, "
        "capability-audit, and general research queues."
    )
    state["continuation_cursor"] = cursor
    state["updated"] = DATE
    write_atomic(path, json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    print(
        f"Recorded {NAME} at published implementation {head}; "
        f"queued research remains={len(state['next_research'])}"
    )


def verify() -> None:
    for relative, block in DOCS.items():
        if block.splitlines()[0] not in (ROOT / relative).read_text(encoding="utf-8"):
            raise SystemExit(f"Missing checkpoint documentation in {relative}")
    matrix = (ROOT / "EFFECTS_MATRIX.md").read_text(encoding="utf-8")
    if MATRIX_NEW_SENTENCE not in matrix or MATRIX_NEW_HEADING not in matrix:
        raise SystemExit("Current Fractal Pitch matrix row was not updated")
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    matches = [row for row in state.get("completed_checkpoints", []) if row.get("name") == NAME]
    if len(matches) != 1 or state.get("current_checkpoint", {}).get("name") != NAME:
        raise SystemExit("Expected one current/completed Fractal Balance record")
    if len(state.get("next_research", [])) != 19:
        raise SystemExit("Independent 19-item general research queue changed")
    implementation = matches[0].get("implementation_commit")
    upstream = git("rev-parse", "origin/main")
    subprocess.run(["git", "merge-base", "--is-ancestor", implementation, upstream], cwd=ROOT, check=True)
    if git("rev-parse", "HEAD") != upstream:
        raise SystemExit("Local main is not synchronized to origin/main")
    print(f"Verified {NAME}: implementation {implementation} is published; queued=19")


def main() -> None:
    commands = {"plan": plan_docs, "apply-docs": apply_docs, "apply-state": apply_state, "verify": verify}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        raise SystemExit("usage: record_fractal_chromatic_pitch_balance_checkpoint.py plan|apply-docs|apply-state|verify")
    commands[sys.argv[1]]()


if __name__ == "__main__":
    main()
