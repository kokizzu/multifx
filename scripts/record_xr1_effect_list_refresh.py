#!/usr/bin/env python3
"""Refresh the exact-model XR1 Effects List inventory and research ledger."""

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
PREVIOUS_COMMIT = "de6b0a5c60f8bf49eb1c0b4064fc0e494c9f050d"
PREVIOUS_NAME = "XRecer XR1 Phrase Looper Double while stopped — project-authored bounded staging"
CHECKPOINT = "XRecer XR1 V1.1.0 Effects List refresh and control-scope audit"
LIST_URL = "https://wiki.xrecer.com/docs/effect-list/index.html"
INTRO_URL = "https://wiki.xrecer.com/docs/intro/index.html"
CHAIN_URL = "https://wiki.xrecer.com/docs/fx-chain/index.html"
LOOPER_URL = "https://wiki.xrecer.com/docs/looper/index.html"
FAQ_URL = "https://www.xrecer.com/pages/faq"

CATEGORIES = [
    ("Vocal", "Harmoniser; X Air; X Comp; X Console EQ; X De-esser; X Enhancer; X Limiter; X Mic Pre"),
    ("EQ", "5 Band EQ; Simple EQ; XEQ; XEQ Pro"),
    ("Filter", "Envelope Filter; Envelope Sweep"),
    ("Delay", "Analog Delay Carbon; Analog Delay Carbon-Stereo; Analog Delay; Analog Delay-Stereo; Analog Delay Modern; Analog Delay Modern-Stereo; BBD Delay; BBD Delay-Stereo; Digital Delay; Digital Delay-Stereo; Digital Delay Modern; Digital Delay Modern-Stereo; Digital Delay Vintage; Digital Delay Vintage-Stereo; Drive Delay; Drive Delay-Stereo; Dual Delay; Dual Delay-Stereo; Ducking Delay; Ducking Delay-Stereo; Ping Pong Delay; Reverse Delay; Reverse Delay-Stereo; Tape Delay; Tape Delay-Stereo; Tape Delay Vintage; Tape Delay Vintage-Stereo; Tape Delay Modern; Tape Delay Modern-Stereo; Ambience Delay; Ambience Delay-Stereo"),
    ("Reverb", "Hall; Plate Pro; Vintage Verb; Holy Verb; Hall Pro; Room Pro; Spring Pro; Spring Pro-Stereo; Studio Verb; Shimmer Verb; Massive Verb; Hyper Verb; Space Verb; Color Cloud; Concert Hall"),
    ("Pitch", "Wham; Octaver; Pitch Shifter; Drop Tuner"),
    ("Modulation", "Big Stone; Big Stone-Stereo; Japanese Dual Chorus; Japanese Dual Chorus-Stereo; JUN Chorus; JUN Chorus-Stereo; Auto Filter; Auto Filter-Stereo; Chorus Engine; Chorus Engine-Stereo; Down Bit Chorus; Down Bit Chorus-Stereo; Ez Flanger; Ez Flanger-Stereo; Flanger; Flanger-Stereo; Harmonic Tremolo; Harmonic Tremolo-Stereo; Modern Flanger; Modern Flanger-Stereo; Modern Phaser; Modern Phaser-Stereo; Modern Tremolo; Modern Tremolo-Stereo; Phaser SS; Phaser SS-Stereo; Pitched Vibrato; Pitched Vibrato-Stereo; Rock Phaser; Rock Phaser-Stereo; Rotary; Rotary-Stereo; Tremolo; Tremolo-Stereo; Unison; Unison-Stereo; Vintage Vibrato; Vintage Vibrato-Stereo; Wow Flutter; Wow Flutter-Stereo; CE Chorus; CE Chorus-Stereo; Resonant Chorus; Resonant Chorus-Stereo; BBD Chorus; BBD Chorus-Stereo; Fuzz Chorus; Fuzz Chorus-Stereo; Dimension Chorus; Dimension Chorus-Stereo; Tri Chorus; Tri Chorus-Stereo; Detune Chorus; Detune Chorus-Stereo"),
    ("Dynamics", "Comp 7611; Comp 7611-Stereo; Comp 2A; Comp 2A-Stereo; EZ Comp; EZ Comp-Stereo; All Comp; All Comp-Stereo; Compressor Pro; ExFET Comp; ExFET Comp-Stereo; Opt Comp; Opt Comp-Stereo; Noise Gate Pro; Noise Gate; Noise Reduction; Simple Gate"),
    ("Parametric Overdrive", "1891 Drive; Golden Ray; Master OD1; Giant Muff; Blues Builder; Pure Booster; Blonde Drive; Horseman Drive"),
    ("Advance Overdrive", "BBreaker Pro; Blues Drive 2; Grey 250; OverDrive 1+; Plex Pro; Screamer 9; Super Drive 1; X - AC Boost; Diode Grunge; Distortion Plus; Fire Box; Fuzz Bender; Master DS1; Metal Tone; Mice Distortion; Race Drive; X - BB Pre; Angry Charles; Evening Glory; Eternal Drive; Face Fuzz; Silver Horse; Jun Ray; KOT Single; OC Drive; Precision Drive; Screamer 8; Screamer 8 Mod; Treble Booster; Riot; X - EP; X - RC"),
    ("Wah", "Crying Wah; Baby Wah; UK Wah; Fassel Wah; Auto Wah"),
    ("Volume", "Volume; Gain"),
    ("IR Loader", "IR Loader"),
    ("FX Loop", "FX LOOP 1; FX LOOP 2; FX LOOP 1/2; SEND 1; SEND 2; SEND 1/2; RETURN 1; RETURN 2; RETURN 1/2"),
]
EFFECT_ROWS = sum(len(names.split("; ")) for _, names in CATEGORIES[:12])
TABLE = "| Category in the manual | Listed model names |\n|---|---|\n" + "".join(
    f"| {category} | {names} |\n" for category, names in CATEGORIES
)

SOURCE_NOTE = (
    "The live Effects List is a name/reference catalogue, not a model-level control table. It identifies some reference products, "
    "but does not publish each model's parameters, numeric bounds/defaults, topology, DSP cost, latency, or firmware applicability. "
    "Mono/stereo rows are listed as named; the page says those versions share an original. This refresh supersedes the table checked "
    "2026-12-09 while retaining its model-specific qualifications below. The current table transcribes 182 effect rows (Vocal through "
    "Volume, including listed variants), plus one IR Loader and nine FX Loop rows. The FAQ separately states 111 effect-model entries, "
    "four IR Loader entries, and nine FX Loop entries. The sources do not define a shared counting method or reconcile those totals; "
    "do not treat either aggregate as a unique-algorithm or confirmed installed-model count. Big Stone/Juno/CE and named drive/reverb "
    "references identify inspirations only, not circuit, algorithm, setting, DSP, or sound parity."
)

COMPARISON_LINE = (
    f"- [ ] Await exact-model XR1 control or algorithm documentation, or device UI evidence, before mapping more named effects. "
    f"The current [V1.1.0 Effects List]({LIST_URL}) (manual dated November 2026; checked 2026-12-13) supplies names and reference "
    "products, not per-model controls, numeric bounds/defaults, topology, DSP, or latency. The manual's generic [Signal Chain "
    f"definitions]({CHAIN_URL}) are not mapped to individual algorithms. The current inventory lists 182 effect rows plus one IR "
    f"Loader and nine FX Loop rows; the [FAQ]({FAQ_URL}) reports 111 effect-model and four IR Loader entries without reconciling "
    "the count method. Simple Looper control applicability, installed firmware, and the count discrepancy remain unknown."
)

CHECKLIST_HEADING = "## XR1 current Effects List refresh and control-scope audit — 2026-12-13"
CHECKLIST_SECTION = f"""{CHECKLIST_HEADING}

- [x] Recheck the exact-model XRecer XR1 User Manual V1.1.0 (dated November 2026), Effects List, generic Signal Chain definitions, Looper chapter, and official FAQ on 2026-12-13. Refresh category names and listed mono/stereo variants from the current page; preserve separate model-specific qualifications.
- [x] Count the current table transcription: 182 named effect rows (including listed mono/stereo variants), plus one IR Loader and nine FX Loop rows. The FAQ's 111 effects/four IR Loader/nine FX Loop totals are not reconciled by the official pages; do not infer unique algorithms or installed contents from either count.
- [x] Search the current manual navigation, Looper controls, generic Signal Chain definitions, and FAQ for Simple Looper control mapping and effect-specific parameter tables. No Simple Looper variant mapping or model-level numeric controls/defaults/topology was located; applicability remains unknown.
- [x] No additional XR1 effect/control is implemented from this source-only audit: names and reference products do not establish algorithms or settings. Existing project effects remain project-authored and must not be presented as XR1 parity.
- [ ] Revisit XR1 only when a model-specific control source or device UI evidence becomes available. Continue with the next independent exact-model flagship control gap; retain Simple Looper, firmware, list-count, listening, and device-timing unknowns.
"""

STATE_PATH = ROOT / "research-state.json"
BRAND_PATH = ROOT / "brand/XRECER.md"
COMPARISON_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
CHECKLIST_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"


def replace_once(text: str, pattern: str, replacement: str, label: str) -> str:
    if replacement in text:
        return text
    updated, count = re.subn(pattern, lambda _: replacement, text, count=1, flags=re.MULTILINE | re.DOTALL)
    if count != 1:
        raise SystemExit(f"expected one {label} block; found {count}")
    return updated


def replace_span(text: str, start_marker: str, end_marker: str, replacement: str, label: str) -> str:
    if replacement in text:
        return text
    if text.count(start_marker) != 1 or text.count(end_marker) != 1:
        raise SystemExit(f"expected one start and end marker for {label}")
    start = text.index(start_marker)
    end = text.index(end_marker, start) + len(end_marker)
    if end < start:
        raise SystemExit(f"invalid source boundaries for {label}")
    return text[:start] + replacement + text[end:]


def sources() -> list[dict[str, str]]:
    return [
        {"title": "XRecer XR1 User Manual V1.1.0 — Effects List", "url": LIST_URL,
         "revision": "V1.1.0 dated November 2026; live page checked 2026-12-13. Lists model names and reference products only; no per-model numeric parameter table, topology, DSP, latency, or installed firmware evidence."},
        {"title": "XRecer XR1 User Manual V1.1.0 — Signal Chain", "url": CHAIN_URL,
         "revision": "V1.1.0 dated November 2026; checked 2026-12-13. Defines generic parameter roles, not mappings/ranges/defaults for each named algorithm."},
        {"title": "XRecer XR1 User Manual V1.1.0 — Looper", "url": LOOPER_URL,
         "revision": "V1.1.0 dated November 2026; checked 2026-12-13. Lists Looper controls but does not map them to Simple Looper."},
        {"title": "XRecer XR1 official FAQ", "url": FAQ_URL,
         "revision": "Checked 2026-12-13. Says one Looper or Simple Looper block per preset and publishes aggregate model counts without a count-method reconciliation."},
        {"title": "XRecer XR1 User Manual — revision", "url": INTRO_URL,
         "revision": "V1.1.0 dated November 2026; checked 2026-12-13. Manual revision only, not installed device firmware."},
    ]


def audit_record() -> dict[str, object]:
    urls = [LIST_URL, CHAIN_URL, LOOPER_URL, FAQ_URL, INTRO_URL]
    status = (
        "The exact-model XR1 Effects List inventory is refreshed from live V1.1.0 manual content. It supplies names/references only, "
        "not model-level parameters or algorithms; no additional XR1 effect is responsibly implementable from this source-only audit. "
        "Simple Looper applicability, installed firmware, and FAQ/list count reconciliation remain unknown."
    )
    verification = {
        "source_scope": (
            f"On 2026-12-13, checked the V1.1.0 manual revision page and current Effects List, Signal Chain, Looper, and official FAQ. "
            f"The inventory has {EFFECT_ROWS} named effect rows through Volume plus one IR Loader and nine FX Loop rows. The FAQ says "
            "111 effect-model entries, four IR Loader entries, and nine FX Loop entries, without defining count method/version or "
            "reconciling the live list. The generic Signal Chain definitions do not provide per-model controls. The Looper chapter "
            "enumerates Looper controls but does not identify their Simple Looper applicability."
        ),
        "implementation": "No DSP, picker, or active model membership changed; no named model behavior was inferred from a reference product.",
        "documentation": (
            "brand/XRECER.md, FLAGSHIP_EFFECT_COMPARISON.md, IMPLEMENTATION_CHECKLIST.md, and research-state.json refresh the exact "
            "current names and preserve model-control, Simple Looper, firmware, and count-method qualifications."
        ),
    }
    return {
        "name": CHECKPOINT,
        "date": "2026-12-13",
        "device": "XRecer XR1 User Manual V1.1.0 dated November 2026; current web pages checked 2026-12-13; installed firmware unknown.",
        "feature": "Refresh the current categorized XR1 model-name inventory and audit the available per-model control evidence; no DSP/model implementation.",
        "category": "Source audit",
        "documented_controls": (
            "Effects List supplies names and reference products only. Generic Signal Chain pages define parameter roles without model mapping. "
            "The Looper page enumerates Looper controls; neither it nor the FAQ specifies whether those controls apply to Simple Looper."
        ),
        "status": status,
        "verification": verification,
        "remaining": [
            "No model-specific controls, defaults, ranges, topology, DSP, or latency were located for the remaining Effects List names; await exact documentation or device UI evidence.",
            "Simple Looper control applicability, installed firmware, and FAQ-versus-Effects-List count reconciliation remain unknown.",
            "Human listening, owned-device comparison, physical Windows playback, and sustained Android/Linux/Windows target-device timing remain manual.",
        ],
        "qualification": (
            "The refreshed list records names and reference products, not proof of feature implementations or model parity. Do not infer "
            "algorithm, parameter range/default, circuit, topology, polyphony, latency, DSP, firmware, or sound behavior from a name or "
            "reference. Treat the FAQ/list count discrepancy and Simple Looper control scope as unknown."
        ),
        "official_sources": sources(),
        "official_source": {"urls": urls},
        "source_urls": urls,
    }


def verify_state(state: dict[str, object]) -> None:
    completed = state.get("completed_checkpoints")
    active = state.get("active_goal_checkpoints")
    if (not isinstance(completed, list) or len(completed) != 224 or completed[-1].get("name") != CHECKPOINT or
            not isinstance(active, list) or len(active) != 103 or
            state.get("current_checkpoint", {}).get("name") != CHECKPOINT or
            state.get("latest_audit", {}).get("name") != CHECKPOINT or
            state.get("previous_checkpoint", {}).get("name") != PREVIOUS_NAME or
            state.get("previous_checkpoint_commit") != PREVIOUS_COMMIT or
            len(state.get("next_research", [])) != 19 or
            state.get("continuation_cursor", {}).get("next_device") != "Line 6 Helix Stadium XL"):
        raise SystemExit("XR1 Effects List inventory research-state checkpoint failed verification")
    latest = state["latest_audit"]
    if not all(url in latest.get("source_urls", []) for url in (LIST_URL, CHAIN_URL, LOOPER_URL, FAQ_URL, INTRO_URL)):
        raise SystemExit("XR1 Effects List primary source links are incomplete")
    if EFFECT_ROWS != 182:
        raise SystemExit("transcribed XR1 effect row count changed; inspect before publication")


def update_state(state: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(state)
    if result.get("current_checkpoint", {}).get("name") == CHECKPOINT:
        verify_state(result)
        return result
    if (result.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or
            result.get("latest_audit", {}).get("name") != PREVIOUS_NAME or
            len(result.get("completed_checkpoints", [])) != 223 or
            len(result.get("active_goal_checkpoints", [])) != 102 or
            len(result.get("next_research", [])) != 19):
        raise SystemExit("research history or independent queue changed; inspect before applying")
    record = audit_record()
    result["previous_checkpoint"] = copy.deepcopy(result["current_checkpoint"])
    result["current_checkpoint"] = {"name": CHECKPOINT, "date": "2026-12-13", "category": "Source audit", "status": record["status"]}
    result["latest_audit"] = record
    result["completed_checkpoints"].append(copy.deepcopy(record))
    result["active_goal_checkpoints"].append(copy.deepcopy(record))
    result["previous_checkpoint_commit"] = PREVIOUS_COMMIT
    result["continuation_cursor"] = {
        "task": "Flagship effects implementation and capability audit",
        "next_device": "Line 6 Helix Stadium XL",
        "next_feature": (
            "Continue the independent flagship audit at the remaining exact-source Stadium Sidechain, synth, reverb, looper, and block "
            "behavior gaps already recorded in research-state.json. Choose the next control with a readable model-level source and no "
            "existing project coverage. XR1's current Effects List names are refreshed, but no additional per-model control is "
            "documented; return only if XRecer publishes model-level settings or device UI evidence."
        ),
        "qualification": (
            "XR1 V1.1.0 Effects List and generic Signal Chain pages were rechecked 2026-12-13: model names/reference products only, no "
            "per-model controls. The FAQ's 111 effect/four IR loader counts do not reconcile with 182 listed effect rows/one IR Loader; "
            "count method is unknown. Simple Looper controls and installed firmware are unknown. Preserve separate expression-volume, "
            "footswitch-display, general research, and manual-check queues."
        ),
    }
    result["updated"] = "2026-12-13"
    verify_state(result)
    return result


def rendered_outputs() -> dict[Path, str]:
    brand = BRAND_PATH.read_text(encoding="utf-8")
    brand = replace_once(brand, r"(?m)^### Effect model inventory and IR Loader \(checked 2026-12-09\)$",
                         "### Effect model inventory and IR Loader (current page checked 2026-12-13; manual V1.1.0)", "XR1 inventory heading")
    brand = replace_once(brand, r"(?m)^\| Category in the manual \| Listed model names \|\n.*?^\| FX Loop \|[^\n]*\n",
                         TABLE, "XR1 inventory table")
    brand = replace_span(brand, "The model list identifies Big Stone as based on Electro-Harmonix Small Stone,",
                         "it is not a count of unique algorithms.", SOURCE_NOTE, "XR1 inventory qualification")

    comparison = replace_once(COMPARISON_PATH.read_text(encoding="utf-8"),
                              r"(?m)^- \[ \](?: Do not infer remaining XR1 algorithms or controls from aggregate category counts| Await exact-model XR1 control or algorithm documentation)[^\n]*$",
                              COMPARISON_LINE, "XR1 unresolved source note")
    checklist = CHECKLIST_PATH.read_text(encoding="utf-8")
    if CHECKLIST_HEADING not in checklist:
        checklist = checklist.rstrip() + "\n\n" + CHECKLIST_SECTION
    elif CHECKLIST_SECTION.strip() not in checklist:
        raise SystemExit("XR1 Effects List checklist heading exists with different content")
    state = update_state(json.loads(STATE_PATH.read_text(encoding="utf-8")))
    return {BRAND_PATH: brand, COMPARISON_PATH: comparison, CHECKLIST_PATH: checklist,
            STATE_PATH: json.dumps(state, ensure_ascii=False, indent=2) + "\n"}


def write_atomically(path: Path, content: str) -> None:
    temporary_path: str | None = None
    try:
        descriptor, temporary_path = tempfile.mkstemp(prefix=f".{path.name}.xr1-list.", suffix=".tmp", dir=path.parent)
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            output.write(content)
            output.flush()
            os.fsync(output.fileno())
        os.chmod(temporary_path, path.stat().st_mode)
        if path == STATE_PATH:
            json.loads(Path(temporary_path).read_text(encoding="utf-8"))
        os.replace(temporary_path, path)
    finally:
        if temporary_path and os.path.exists(temporary_path):
            os.unlink(temporary_path)


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in {"plan", "apply", "verify", "test"}:
        raise SystemExit("usage: make plan-xr1-effect-list-refresh | apply-xr1-effect-list-refresh | verify-xr1-effect-list-refresh | test-xr1-effect-list-refresh")
    mode = sys.argv[1]
    if mode == "test":
        if EFFECT_ROWS != 182 or len(CATEGORIES) != 14 or any(not name for _, names in CATEGORIES for name in names.split("; ")):
            raise SystemExit("XR1 inventory transcription test failed")
        print("XR1 Effects List transcription verified: 182 effect rows, 1 IR Loader, 9 FX Loop entries.")
        return
    subprocess.run(["git", "merge-base", "--is-ancestor", PREVIOUS_COMMIT, "origin/main"], cwd=ROOT, check=True)
    outputs = rendered_outputs()
    changed = [path for path, content in outputs.items() if path.read_text(encoding="utf-8") != content]
    if mode == "plan":
        print(f"Source-audit checkpoint: {CHECKPOINT}")
        print("Research history: 223 -> 224; active records: 102 -> 103; all 19 queued items preserved")
        print(f"Inventory rows: {EFFECT_ROWS} effects + 1 IR Loader + 9 FX Loop; FAQ totals remain unreconciled")
        if changed:
            print("Files to update:")
            for path in changed:
                print(f"  {path.relative_to(ROOT)}")
        else:
            print("Source inventory and research ledger are already synchronized.")
        return
    if mode == "verify":
        verify_state(json.loads(STATE_PATH.read_text(encoding="utf-8")))
        if changed:
            raise SystemExit("source inventory differs from reviewed content: " + ", ".join(path.name for path in changed))
        print("XR1 Effects List inventory and source-scope checkpoint verified.")
        return
    for path, content in outputs.items():
        if path.read_text(encoding="utf-8") != content:
            write_atomically(path, content)
    verify_state(json.loads(STATE_PATH.read_text(encoding="utf-8")))
    print("Applied and verified XR1 Effects List inventory and source-scope checkpoint.")


if __name__ == "__main__":
    main()
