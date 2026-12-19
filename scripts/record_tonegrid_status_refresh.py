#!/usr/bin/env python3
"""Reconcile the ToneGrid crosswalk and roadmap with published Multifx work."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
README_PATH = ROOT / "README.md"
CHECKLIST_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-19"
BASE_COMMIT = "5244a080d1e62c037f4c7b9ec624e1df07783f9b"
SOURCE_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
RECORD_NAME = "ToneGrid branch snapshots and MIDI controller boundaries"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}"
USER_PEDAL_LIBRARY_SOURCE = f"{SOURCE_BASE}/Source/UserPedalLibrary.h"
USER_PEDAL_LIBRARY_BLOB_SHA = "9a8311fecacd08078c80b7ac994e9b47a0fed3b1"

USER_PEDAL_LIBRARY_ROW = (
    "| Per-slot user NAM pedal library | The pinned [UserPedalLibrary.h]"
    f"({USER_PEDAL_LIBRARY_SOURCE}) provides a personal library of NAM pedal captures, "
    "content-hash identity, 48 kHz mono validation, calibration/provenance sidecars, "
    "asynchronous index refresh, atomic pack import, and safe handling of changed, "
    "missing, or deleted captures. | Multifx has opt-in, hash-verified user A2 model "
    "attachments for presets, but not the separate personal capture library and "
    "per-slot assignment flow. Track this as an open project-authored feature; do not "
    "copy ToneGrid code or capture assets. |"
)

README_REPLACEMENTS = (
    (
        (
            "the bounded LEARN plan is a local notebook containing only text a user "
            "enters themselves (song/artist labels, personal practice notes, and "
            "self-reported progress)"
        ),
        (
            "the bounded LEARN notebook is implemented as a browser-local feature "
            "for user-entered song/artist labels, optional external lesson URLs, "
            "parts/timestamps, personal notes, and self-reported progress"
        ),
    ),
    (
        "### ToneGrid reverb-mode crosswalk",
        "### ToneGrid source-to-project crosswalk",
    ),
    (
        "The pinned README reports distributed builds for Windows x64 and macOS Apple Silicon, Linux build support without a validated released Linux binary, and explicitly cautions that this public source snapshot does not establish exact correspondence with distributed binaries or later ToneBank editorial changes.",
        "ToneGrid's pinned README lists Windows x64 and macOS Apple Silicon distributions and Linux build support without a validated Linux release, while cautioning that the public snapshot may not match its distributed binaries or later ToneBank editorial changes. Multifx currently targets browser/WASM, Windows, Android, and Linux; it has no native macOS app or host target.",
    ),
    (
        "a general recording module. Its README describes PLAY/JAM/LEARN/RECORD app modules.",
        (
            "a general recording module. The pinned [UserPedalLibrary.h]"
            f"({USER_PEDAL_LIBRARY_SOURCE}) also defines the personal per-slot NAM "
            "pedal-capture library: content-hash identity, 48 kHz mono validation, "
            "calibration/provenance sidecars, asynchronous index refresh, atomic pack "
            "imports, and safe handling of changed, missing, or deleted captures. Its "
            "README describes PLAY/JAM/LEARN/RECORD app modules."
        ),
    ),
    (
        "| MIDI learn and controllers | Assignable controller learning for live pedalboard parameters. | Preset v2 contains controller data fields, but the partial runtime rejects unsupported controllers. No end-to-end learn/assign/store/recall route is implemented yet. |",
        (
            "| MIDI and controller behavior | The pinned [MidiController.h]"
            f"({SOURCE_BASE}/Source/MidiController.h) maps MIDI Program Change to a "
            "preset slot and a CC rising edge at value ≥64 to pedal-bypass toggle; "
            "bindings are global in `midi.xml`. It does not map continuous CC values "
            "to parameters or assign controllers to scenes. | Preset v2 has controller "
            "fields, but the partial runtime rejects unsupported controllers. No "
            "end-to-end learn/assign/store/recall route is implemented. |"
        ),
    ),
)

BASSV1_REVISION = "a148f8d77df108d98e5be14ebc354c0a29e05820"
MULTIBAND_COMPRESSOR_REVISION = "d37e80a8acfa8de8151a287241f48f205c21da70"
BRANCH_AUDIT_PARAGRAPH = (
    "Public source refs were checked on 2026-12-19: `main` remains at "
    f"`{SOURCE_REVISION}` (tree `{SOURCE_TREE}`). The `feature/bassv1` head "
    f"`{BASSV1_REVISION}` is three commits ahead of main and is unmerged/not shipped "
    "on main; its branch adds Guitar/Bass mode, a Bass Rack view, TRI-COMP and "
    "TRI-DRIVE, three-band splitter/dynamics code, preset serialization, and tests. "
    f"The `feature/multiband_compressor` head `{MULTIBAND_COMPRESSOR_REVISION}` is "
    "one commit ahead and likewise unmerged/not shipped on main; its "
    "`docs/feature-requests/lowend-sculptor/` material is a draft proposal, not an "
    "implemented compressor. These branch-only snapshots are recorded for scope; "
    "they are excluded from pinned-main parity claims and are not adopted as shipped "
    "Multifx behavior. Separate checklist and research items track comparison and "
    "any independently authored follow-up; they are not main-branch features. "
    "See the [bassv1 diff]"
    f"(https://github.com/gbenselum/tonegrid-source/compare/{SOURCE_REVISION}..."
    f"{BASSV1_REVISION}) and [multiband-compressor diff]"
    f"(https://github.com/gbenselum/tonegrid-source/compare/{SOURCE_REVISION}..."
    f"{MULTIBAND_COMPRESSOR_REVISION})."
)

MIDI_SCOPE = {
    "source_path": f"{SOURCE_BASE}/Source/MidiController.h",
    "program_change": "Selects a preset/rig slot.",
    "control_change": "A rising edge at value >=64 toggles pedal bypass.",
    "binding_scope": "Bindings are global in midi.xml.",
    "not_provided": [
        "continuous CC-to-parameter mapping",
        "scene-specific controller assignment",
    ],
}

BRANCH_SNAPSHOTS = {
    "verified_at": DATE,
    "main": {
        "revision": SOURCE_REVISION,
        "tree": SOURCE_TREE,
        "scope": "Pinned source revision used for current-source comparisons.",
    },
    "feature/bassv1": {
        "revision": BASSV1_REVISION,
        "commits_ahead_of_main": 3,
        "status": "unmerged/not shipped on main; excluded from pinned-main claims",
        "adds": [
            "Guitar/Bass instrument mode",
            "Bass Rack view",
            "TRI-COMP and TRI-DRIVE",
            "three-band splitter/dynamics",
            "preset serialization and tests",
        ],
        "paths": [
            "Source/InstrumentMode.h",
            "Source/Effects/Multiband/DynamicsCore.h",
            "Source/Effects/Multiband/Saturators.h",
            "Source/Effects/Multiband/SpectrumFifo.h",
            "Source/Effects/Multiband/ThreeBandSplitter.h",
            "Source/Effects/TriComp/TriCompProcessor.h",
            "Source/Effects/TriDrive/TriDriveProcessor.h",
            "Source/Modules/Play/UI/BassRackView.h",
            "Tests/BassModeTests.h",
        ],
        "comparison": f"https://github.com/gbenselum/tonegrid-source/compare/{SOURCE_REVISION}...{BASSV1_REVISION}",
    },
    "feature/multiband_compressor": {
        "revision": MULTIBAND_COMPRESSOR_REVISION,
        "commits_ahead_of_main": 1,
        "status": "unmerged/not shipped on main; proposal only",
        "adds": ["Draft Low-End Sculptor feature proposal; no implementation"],
        "paths": ["docs/feature-requests/lowend-sculptor/"],
        "comparison": f"https://github.com/gbenselum/tonegrid-source/compare/{SOURCE_REVISION}...{MULTIBAND_COMPRESSOR_REVISION}",
    },
}

CHECKLIST_AUDIT_ENTRY = (
    "- [x] 2026-12-19 02:30 (0:20) Verify the pinned ToneGrid main revision and "
    "both public feature-branch snapshots; record bassv1's Bass Rack/TRI-COMP/"
    "TRI-DRIVE work and the proposal-only multiband-compressor branch as "
    "unmerged/not shipped. Correct the pinned MIDI boundary to Program Change → "
    "preset slot and CC rising edge ≥64 → pedal-bypass toggle, with no continuous "
    "parameter or scene mapping. Branch content is excluded from main parity claims."
)
CHECKLIST_AUDIT_PREFIX = "- [x] 2026-12-19 "
CHECKLIST_AUDIT_MATCH = "Verify the pinned ToneGrid main revision and both public feature-branch snapshots"
CHECKLIST_BASS_FOLLOWUP = (
    "- [ ] Compare the unmerged ToneGrid `feature/bassv1` head "
    f"`{BASSV1_REVISION}` with Multifx's existing instrument-mode, bass, and "
    "multiband DSP. Review Bass Rack interaction, TRI-COMP/TRI-DRIVE behavior, "
    "three-band processing, preset/state serialization, and tests; implement only "
    "verified project gaps as independent code with automated tests, CPU/memory "
    "measurements, and gapless switching. This branch is not shipped on ToneGrid main."
)
CHECKLIST_MBC_FOLLOWUP = (
    "- [ ] Review the unmerged ToneGrid `feature/multiband_compressor` head "
    f"`{MULTIBAND_COMPRESSOR_REVISION}` against Multifx's existing multiband and "
    "compressor effects. Its Low-End Sculptor material is a proposal only, with no "
    "source implementation; identify unique requirements and independently "
    "implement only a verified useful gap. This branch is not shipped on ToneGrid main."
)
PREVIOUS_CHECKPOINT_DOCUMENTATION = (
    "README.md records the pinned main revision, both branch heads/statuses, exact MIDI "
    "mapping/limits, and the implemented browser-local LEARN notebook. "
    "IMPLEMENTATION_CHECKLIST.md keeps one consolidated project-feasible implementation "
    "item, removes a duplicate and a stale completed placement item, and records this "
    "branch/MIDI audit."
)
STALE_STATUS_HISTORY_MARKER = (
    "This remains independent project DSP with no ToneGrid parity claim. "
    "Linux host, saved state, and physical listening remain open."
)

OLD_DUPLICATE_UMBRELLA = "- [ ] Implement every project-feasible capability in the pinned ToneGrid source crosswalk"
CURRENT_UMBRELLA = "- [ ] Implement the remaining project-feasible capabilities listed in the pinned-main ToneGrid crosswalk"
CURRENT_UMBRELLA_LINE = (
    CURRENT_UMBRELLA
    + ", using the detailed effect-bank, signal-placement, saved-state, host, and app-workflow items above. Keep one input decode, Float32 through the shared graph, and one final output encode; require automated tests, gapless switching, and measured CPU, memory, allocations, and latency. Leave rights/API-gated integrations and physical device/listening checks explicitly open. The audit is complete; implementation and manual validation remain."
)
OLD_AUDIT_UMBRELLA = "- [ ] Complete the pinned ToneGrid source-to-project audit and implement every project-feasible DSP"
OLD_PLACEMENT_ITEM = "- [ ] Complete remaining ToneGrid placement parity: native preset v7 and the supported browser importer persist per-NAM Tone Tilt"

CHECKLIST_REPLACEMENTS = (
    (
        "The browser imports a supported native v2/v3 subset,",
        "The browser imports a supported native v2–v8 subset,",
    ),
    (
        "a strict native v2/v3 importer are implemented below",
        "a strict native v2–v8 importer are implemented below",
    ),
    (
        "The strict browser importer supports native v2–v7,",
        "The strict browser importer supports native v2–v8,",
    ),
    (
        "while local library persistence now includes v7.",
        "while the browser-local preset library now persists native v2–v8.",
    ),
    (
        "Native preset persistence and the combined-transition step limit remain open.",
        "At this checkpoint native preset persistence remained open; it is implemented and verified in the later v8 checkpoint below, and the combined transition was fixed below.",
    ),
)

OLD_NAM_GRAPH_PREFIX = "- [ ] Complete full NAM graph and saved-asset/library parity"
CURRENT_NAM_GRAPH_TASK = (
    "- [ ] Complete NAM graph/preset/library integration across browser/WASM, Windows, Linux, Android, and native. "
    "The native graph supports up to nine NAM model slots; browser preset import currently supports one final exact-hash A2 stage, "
    "while its IndexedDB attachment can store up to nine user models. Windows and Linux load supported saved-preset assets from "
    "canonical roots. Full browser multi-model graph editing, the separate per-slot UserPedalLibrary flow, broader model-shape "
    "coverage, safe live replacement, Android app integration, and cross-host asset/library parity remain open. Keep provenance, "
    "callback safety, overlap memory/CPU, rollback, and no-gap transitions verified."
)
OLD_PEAK_MAXIMIZE_PREFIX = "- [ ] Add Peak Maximize to strict versioned native preset serialization/import"
PEAK_MAXIMIZE_COMPLETED = (
    "- [x] 2026-12-19 13:12 (0:19) Verify native v8 persistence for MBC Peak Maximize; v1–v7 migration defaults it Off. "
    "Native validation rejects misplaced/wrong-type parameters, and Windows/Linux saved-preset graph paths retain and switch it "
    "without losing the prepared 256-frame transition. `test-preset-document`, `test-preset-graph-runtime`, `test-windows-preset-host`, "
    "and `test-linux-jack-preset-graph` pass. Implementation commit `bcea859` is published on upstream main."
)
OLD_ENDPOINT_BOUNDARY_PREFIX = "- [x] Checked TabletFX hosts:"
CURRENT_ENDPOINT_BOUNDARY = (
    "- [x] Host-scope correction: the browser AudioWorklet retains one input/output with up to two channels, and Windows uses its "
    "WASAPI capture/render boundary. Since the earlier audit, Multifx added a Linux JACK/PipeWire-compatible CLI preset host and an "
    "Android Oboe callback adapter. Automated local-guitar and boundary tests cover these paths; live Linux server/device routing and "
    "Android app/SDK integration remain open."
)
USER_PEDAL_LIBRARY_TASK = (
    "- [ ] Implement a project-authored personal NAM pedal-capture library assignable per board slot. Track hash identity, 48 kHz mono "
    "validation, calibration/provenance sidecars, asynchronous indexing, atomic import, fail-closed changed/missing/deleted asset handling, "
    "and supported host/library integration. Multifx's exact-hash NAM A2 preset attachments are a distinct, narrower feature; do not copy "
    "ToneGrid code or capture assets."
)

OPERATIONS_ROW = (
    "| Build, installer, signing and publication operations | The pinned source repository includes [BUILDING.md]("
    f"{SOURCE_BASE}/BUILDING.md), [Windows installer notes](https://github.com/gbenselum/tonegrid-source/tree/{SOURCE_REVISION}/installer/windows), "
    f"[PREPARATION-VALIDATION.md]({SOURCE_BASE}/PREPARATION-VALIDATION.md), [CODE_SIGNING_POLICY.md]({SOURCE_BASE}/CODE_SIGNING_POLICY.md), "
    f"[SECURITY.md]({SOURCE_BASE}/SECURITY.md), and third-party license/source manifests ([index]({SOURCE_BASE}/THIRD-PARTY-LICENSE-INDEX.json), "
    f"[preparation]({SOURCE_BASE}/SOURCE-PREPARATION.json), [publication status]({SOURCE_BASE}/PUBLICATION-STATUS.json)). | "
    "These are repository release practices, not pedalboard features. Multifx retains its own build, license, security, and release policies; "
    "do not import ToneGrid installer/signing configuration, release metadata, or `.github` workflows. GitHub Actions changes remain out of scope. |"
)

OPERATIONS_ROW_LEGACY = (
    "| Build, installer, signing and publication operations | The pinned source repository includes CMake build instructions, Windows installer notes, preparation/validation records, signing/security guidance, and third-party license/source manifests. | These are repository release practices, not pedalboard features. Multifx retains its own build, license, security, and release policies; do not import ToneGrid installer/signing configuration, release metadata, or `.github` workflows. GitHub Actions changes remain out of scope. |"
)

OPERATIONS_ROW_BEFORE = "| VST3 and TONE3000 |"

REMAINING = [
    (
        f"Compare the unmerged ToneGrid feature/bassv1 head {BASSV1_REVISION} with "
        "Multifx's existing instrument-mode, Bass, and multiband DSP. Review Bass Rack "
        "interaction, TRI-COMP/TRI-DRIVE behavior, three-band processing, preset/state "
        "serialization, and tests; implement only verified project gaps as independent "
        "code with automated tests, CPU/memory measurements, and gapless switching. "
        "This branch is not shipped on ToneGrid main."
    ),
    (
        f"Review the proposal-only, unmerged ToneGrid feature/multiband_compressor head "
        f"{MULTIBAND_COMPRESSOR_REVISION} against Multifx's existing multiband and "
        "compressor effects. Its Low-End Sculptor material has no source implementation; "
        "identify unique requirements and independently implement only a verified useful "
        "gap. This branch is not shipped on ToneGrid main."
    ),
    "Implement a project-authored per-slot user NAM pedal-capture library corresponding to the pinned UserPedalLibrary source behavior: content-hash identity, documented-format validation, calibration/provenance sidecars, asynchronous indexing, atomic imports, and fail-closed changed/missing/deleted asset handling. Integrate it with the supported saved graph/library paths without copying ToneGrid source or capture assets.",
    "Complete cross-host NAM preset/library integration: native, Windows, and Linux saved graphs resolve supported user assets under canonical roots, and browser IndexedDB can persist exact-hash A2 attachments for its supported native-v2–v8 subset. Full graph editing, broader model-shape coverage, post-import edit persistence, asset-copy/portable packaging, safe live replacement, Android integration, and cross-host library parity remain incomplete. Keep loading/retirement off callback and measure overlap memory/CPU and no-gap transitions.",
    "Complete the 13-slot preset graph and supported stage/parameter coverage across native, browser/WASM, Windows, Linux, and Android. The fixed capacity is 13, while the runtime supports only a subset of stage types; browser editing, arbitrary routing/parameters, strict host-specific migration, off-callback preparation, bounded tails, rejection-without-mutation, and measured no-gap transitions remain open.",
    "Complete controller assignments and cross-platform NAM asset lifecycle after safe loading, strict persistence, review, and each host's library path are implemented; keep canonical path confinement, exact-file hashes, and creator provenance. The pinned ToneGrid MIDI behavior itself maps Program Change to a slot and CC rising-edge bypass only; Multifx MIDI Learn remains separate work.",
    "Complete device-profile calibration beyond existing offline recorded-reference creation in Windows and Linux. Windows can match the opened capture endpoint/channel; Linux requires explicitly selected session ports and does not provide durable device identity. Live electrical measurement, Android profile creation/route identity, and durable Android/Linux identity remain open. Keep this separate from model compensation, static normalization, and Amp EQ.",
    "Implement MIDI Learn end to end: control discovery, explicit learn/assignment, bounded parameter routing, and preset/scene save/restore without callback allocation or control-thread stalls.",
    "Continue RECORD expansion beyond the published browser pair of frame-aligned dry-DI/processed WAVs, sample-accurate shared-range export, and recording-start tone snapshot. Multi-track guitar/backing, punch/overdub editing, broader formats, and Windows/Android/Linux session recording remain open.",
    "Build an Android application around the published Oboe callback adapter, with SDK/NDK configuration, permissions, foreground lifecycle, route selection, diagnostics, full graph support, and real-device verification.",
    "Verify Linux JACK/PipeWire live-server routing, physical Windows endpoint playback, Android app/device routing, device-clock drift, physical round-trip latency, and sustained target-device callback budgets; portable tests do not replace these device checks.",
    "Repeat the PitchEngine callback benchmark during a controlled quiet-host window; the previous desktop run recorded one down-only deadline outlier under shared-host load.",
    "Audit and, if useful, implement a user-triggered update notice with bounded and integrity-checked metadata, compatibility, cancellation, stale/offline behavior, privacy, and no automatic install or ToneBank/catalog mirroring.",
    "Keep VST3 hosting disabled until SDK licensing/notices, native supported Windows builds, plugin trust/isolation, crash recovery, and bounded CPU/memory gates are satisfied; never load a plugin without explicit user selection.",
    "Keep TONE3000 disabled until developer credentials, user-authorized OAuth PKCE, per-user download limits, creator attribution, upload consent, privacy/retention, and written terms are satisfied; never scrape, mirror, preload, rehost, or bundle its catalog.",
    "Keep the nine ToneGrid NAM identities, captures, IRs, lesson media, partner logos, presets, and other third-party content under their separate rights. Do not bundle them or claim generic effects reproduce capture identities; review AGPL compatibility before any direct source-code reuse.",
    "Complete manual phone/tablet layout, screen-reader, live guitar/tuner, physical audio-route, and human listening checks after the automated work is complete.",
]

STATUS = (
    f"Refreshed {DATE} against pinned ToneGrid main revision {SOURCE_REVISION} "
    f"(tree {SOURCE_TREE}) and current upstream branch snapshots. Pinned MIDI maps "
    "Program Change to a preset/rig slot and a CC rising edge at value >=64 to a "
    "pedal-bypass toggle; bindings are global in midi.xml, without continuous "
    "CC-to-parameter or scene assignment. The bassv1 branch adds Guitar/Bass mode, "
    "Bass Rack, TRI-COMP, TRI-DRIVE, and three-band DSP but is unmerged/not shipped "
    "on main; the one-commit multiband_compressor branch is an unmerged draft "
    "proposal without implementation. Neither is treated as pinned-main behavior; "
    "separate comparison and possible independent implementation remain open. "
    "The browser publishes paired frame-aligned dry-DI/processed recording, shared "
    "range export, and a recording-start tone snapshot. The per-slot "
    "UserPedalLibrary remains a separate project-feasible gap: current Multifx "
    "hash-attached user A2 model assets do not provide that personal NAM pedal-capture "
    "library/assignment flow. Multifx has no native macOS app or host target; the "
    "pinned ToneGrid README's macOS Apple Silicon support does not transfer to this "
    "project. Project-authored effects and app workflows remain independent, with no "
    "ToneGrid source code or licensed assets copied. Cross-host graph/library coverage, "
    "calibration, MIDI Learn, further recording, Android/live-device integration, "
    "update notices, and optional VST3/TONE3000 remain open or gated. Earlier status, "
    "citations, license/content qualifications, independent checkpoint, cursors, and "
    "queued research are preserved."
)

OPERATIONS = {
    "source_files": [
        f"{SOURCE_BASE}/BUILDING.md",
        f"{SOURCE_BASE}/installer/windows",
        f"{SOURCE_BASE}/PREPARATION-VALIDATION.md",
        f"{SOURCE_BASE}/CODE_SIGNING_POLICY.md",
        f"{SOURCE_BASE}/SECURITY.md",
        f"{SOURCE_BASE}/THIRD-PARTY-LICENSE-INDEX.json",
        f"{SOURCE_BASE}/PUBLICATION-STATUS.json",
    ],
    "status": (
        "Build, installer, signing, security, and publication records are "
        "repository-maintenance practices rather than guitar-audio features. "
        "They are inventoried in README.md but not imported; Multifx keeps its "
        "own build/release policy and does not adopt ToneGrid .github workflows."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_base() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize origin/main before status reconciliation")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", BASE_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def require_clean_targets() -> None:
    for path in ("README.md", "IMPLEMENTATION_CHECKLIST.md", "research-state.json"):
        worktree = subprocess.run(
            ["git", "diff", "--quiet", "--", path],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        if worktree.returncode not in (0, 1):
            raise ValueError(f"could not inspect worktree status for {path}")
        subprocess.run(
            ["git", "diff", "--cached", "--quiet", "--", path],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        if worktree.returncode == 1:
            current = (ROOT / path).read_text(encoding="utf-8")
            if path == "README.md":
                recognized = all(
                    marker in current
                    for marker in (
                        SOURCE_REVISION,
                        BASSV1_REVISION,
                        MULTIBAND_COMPRESSOR_REVISION,
                        "Source/MidiController.h",
                        "the bounded LEARN notebook is implemented as a browser-local feature",
                    )
                )
            elif path == "IMPLEMENTATION_CHECKLIST.md":
                recognized = CHECKLIST_AUDIT_MATCH in current and CURRENT_UMBRELLA_LINE in current
            else:
                state = json.loads(current)
                target = roadmap(state)
                inventory = target.get("source_inventory", {})
                recognized = (
                    any(record.get("name") == RECORD_NAME for record in records(state))
                    and inventory.get("branch_snapshots") == BRANCH_SNAPSHOTS
                    and inventory.get("midi_controller_scope") == MIDI_SCOPE
                )
            if not recognized:
                raise ValueError(f"{path} has unrelated dirty work; preserve and inspect before apply")


def replace_once_or_verify(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count == 1:
        return text.replace(old, new, 1)
    if count == 0 and new in text:
        return text
    raise ValueError(f"expected exactly one old or current {label} fragment; found {count}")


def build_updated_readme(source: str) -> str:
    if SOURCE_REVISION not in source or SOURCE_TREE not in source:
        raise ValueError("README source pin/tree changed; inspect before reconciliation")
    result = source
    for index, (old, new) in enumerate(README_REPLACEMENTS, start=1):
        result = replace_once_or_verify(result, old, new, f"README replacement {index}")

    marker = "| ToneGrid area | Source behavior | Multifx status and remaining work |"
    if BRANCH_AUDIT_PARAGRAPH not in result:
        if result.count(marker) != 1:
            raise ValueError("expected one ToneGrid crosswalk table marker")
        result = result.replace(marker, BRANCH_AUDIT_PARAGRAPH + "\n\n" + marker, 1)

    if USER_PEDAL_LIBRARY_ROW not in result:
        library_marker = "| NAM and cabinet library |"
        if result.count(library_marker) != 1:
            raise ValueError("expected one NAM/cabinet library row")
        result = result.replace(library_marker, USER_PEDAL_LIBRARY_ROW + "\n" + library_marker, 1)

    if OPERATIONS_ROW in result:
        return result
    if OPERATIONS_ROW_LEGACY in result:
        return result.replace(OPERATIONS_ROW_LEGACY, OPERATIONS_ROW, 1)
    if result.count(OPERATIONS_ROW_BEFORE) != 1:
        raise ValueError("expected one VST3/TONE3000 row for the repository-operations entry")
    return result.replace(OPERATIONS_ROW_BEFORE, OPERATIONS_ROW + "\n" + OPERATIONS_ROW_BEFORE, 1)


def build_updated_checklist(source: str) -> str:
    result = source
    for index, (old, new) in enumerate(CHECKLIST_REPLACEMENTS, start=1):
        result = replace_once_or_verify(result, old, new, f"checklist replacement {index}")
    lines = result.splitlines(keepends=True)

    def transform(prefix: str, label: str, replacement: str | None = None) -> None:
        matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
        if len(matches) > 1:
            raise ValueError(f"multiple checklist entries match {label}")
        if matches:
            if replacement is None:
                del lines[matches[0]]
            else:
                lines[matches[0]] = replacement + "\n"
        elif replacement is not None and not any(
            line.startswith(replacement) for line in lines
        ):
            raise ValueError(f"missing checklist entry for {label}")

    transform(OLD_DUPLICATE_UMBRELLA, "older duplicate adoption umbrella")
    transform(OLD_AUDIT_UMBRELLA, "pinned-main implementation umbrella", CURRENT_UMBRELLA_LINE)
    transform(OLD_PLACEMENT_ITEM, "already-completed Tone Tilt/Spread placement item")

    audit_matches = [
        index for index, line in enumerate(lines)
        if line.startswith(CHECKLIST_AUDIT_PREFIX) and CHECKLIST_AUDIT_MATCH in line
    ]
    if len(audit_matches) > 1:
        raise ValueError("duplicate completed branch/MIDI audit entries")
    if audit_matches:
        lines[audit_matches[0]] = CHECKLIST_AUDIT_ENTRY + "\n"
        audit_index = audit_matches[0]
    else:
        heading = "## ToneGrid browser NAM normalization and Amp EQ (2026-12-18)"
        heading_matches = [index for index, line in enumerate(lines) if line.rstrip("\n") == heading]
        if len(heading_matches) != 1:
            raise ValueError("expected one following ToneGrid checklist section")
        audit_index = heading_matches[0]
        lines.insert(audit_index, "\n")
        lines.insert(audit_index, CHECKLIST_AUDIT_ENTRY + "\n")

    for prefix, item, label in (
        ("- [ ] Compare the unmerged ToneGrid `feature/bassv1` head", CHECKLIST_BASS_FOLLOWUP, "bassv1 follow-up"),
        ("- [ ] Review the unmerged ToneGrid `feature/multiband_compressor` head", CHECKLIST_MBC_FOLLOWUP, "proposal follow-up"),
    ):
        matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
        if len(matches) > 1:
            raise ValueError(f"duplicate checklist {label}")
        if matches:
            lines[matches[0]] = item + "\n"
        else:
            lines.insert(audit_index + 1, item + "\n")
            audit_index += 1

    for prefix, item, label in (
        (OLD_NAM_GRAPH_PREFIX, CURRENT_NAM_GRAPH_TASK, "current NAM graph status"),
        (OLD_PEAK_MAXIMIZE_PREFIX, PEAK_MAXIMIZE_COMPLETED, "MBC preset persistence"),
        (OLD_ENDPOINT_BOUNDARY_PREFIX, CURRENT_ENDPOINT_BOUNDARY, "current host boundaries"),
    ):
        matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
        if len(matches) > 1:
            raise ValueError(f"multiple checklist entries match {label}")
        if matches:
            lines[matches[0]] = item + "\n"
        elif not any(line.startswith(item) for line in lines):
            raise ValueError(f"missing checklist entry for {label}")

    if not any(line.startswith(USER_PEDAL_LIBRARY_TASK) for line in lines):
        heading = "## ToneGrid browser NAM normalization and Amp EQ (2026-12-18)"
        heading_matches = [index for index, line in enumerate(lines) if line.rstrip("\n") == heading]
        if len(heading_matches) != 1:
            raise ValueError("expected one ToneGrid NAM section for the pedal-library task")
        lines.insert(heading_matches[0] + 1, USER_PEDAL_LIBRARY_TASK + "\n")

    result = "".join(lines)
    if OLD_DUPLICATE_UMBRELLA in result or OLD_AUDIT_UMBRELLA in result or OLD_PLACEMENT_ITEM in result:
        raise ValueError("stale duplicate ToneGrid checklist work remains")
    if (
        result.count(CURRENT_UMBRELLA_LINE) != 1
        or result.count(CHECKLIST_AUDIT_ENTRY) != 1
        or result.count(CHECKLIST_BASS_FOLLOWUP) != 1
        or result.count(CHECKLIST_MBC_FOLLOWUP) != 1
        or result.count(USER_PEDAL_LIBRARY_TASK) != 1
        or result.count(PEAK_MAXIMIZE_COMPLETED) != 1
    ):
        raise ValueError("expected one umbrella, audit record, branch follow-ups, and library task")
    return result


def records(state: dict[str, object]) -> list[dict[str, object]]:
    value = state.get("completed_checkpoints")
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return value


def roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [item for item in records(state) if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one full-source ToneGrid roadmap")
    return matches[0]


def validate_independent_state(state: dict[str, object]) -> None:
    current = state.get("current_checkpoint")
    latest = state.get("latest_audit")
    if not isinstance(current, dict) or not isinstance(latest, dict):
        raise ValueError("current checkpoint and latest audit must remain objects")
    if not current.get("name") or current.get("name") != latest.get("name"):
        raise ValueError("current checkpoint and latest audit must identify the same item")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")


def checkpoint_record() -> dict[str, object]:
    return {
        "name": RECORD_NAME,
        "date": DATE,
        "source_revision": {
            "commit": SOURCE_REVISION,
            "tree": SOURCE_TREE,
            "branches": copy.deepcopy(BRANCH_SNAPSHOTS),
        },
        "feature": (
            "Record current ToneGrid main and unmerged branch heads, distinguish "
            "implemented bass DSP from the proposal-only multiband-compressor branch, "
            "and correct the pinned MIDI Program Change/CC behavior and limits."
        ),
        "verification": {
            "documentation": "README.md records the pinned main revision, both branch heads/statuses, exact MIDI mapping/limits, and the implemented browser-local LEARN notebook. IMPLEMENTATION_CHECKLIST.md keeps one consolidated pinned-main implementation item, tracks the two branch-specific comparisons separately, removes a duplicate and stale completed placement item, and records this branch/MIDI audit.",
            "source_boundary": "The bassv1 additions and proposal-only multiband_compressor branch are not merged into main and are excluded from pinned-main parity. No ToneGrid source code or assets are copied.",
            "research_state": "research-state.json records exact branch refs and MIDI semantics while preserving source history, qualifications, independent checkpoint/cursors, and all 19 queued items.",
        },
        "qualification": (
            "The comparison remains pinned to ToneGrid main. Branch-only code is "
            "recorded as unmerged/not shipped, not adopted. ToneGrid application code "
            "is AGPL-3.0-only and third-party assets/content have separate terms; no "
            "source code, licensed content, assets, or workflows are copied or imported."
        ),
        "source_urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{SOURCE_REVISION}",
            f"https://github.com/gbenselum/tonegrid-source/compare/{SOURCE_REVISION}...{BASSV1_REVISION}",
            f"https://github.com/gbenselum/tonegrid-source/compare/{SOURCE_REVISION}...{MULTIBAND_COMPRESSOR_REVISION}",
            f"{SOURCE_BASE}/Source/MidiController.h",
        ],
    }


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_independent_state(source)
    old_roadmap = roadmap(source)
    inventory = old_roadmap.get("source_inventory")
    if not isinstance(inventory, dict):
        raise ValueError("ToneGrid source_inventory must remain an object")
    if inventory.get("revision") != SOURCE_REVISION or inventory.get("tree") != SOURCE_TREE:
        raise ValueError("pinned ToneGrid source revision/tree changed")

    old_remaining = old_roadmap.get("remaining")
    if not isinstance(old_remaining, list) or any(not isinstance(item, str) for item in old_remaining):
        raise ValueError("ToneGrid roadmap remaining items must remain strings")
    old_status = old_roadmap.get("status")
    if not isinstance(old_status, str):
        raise ValueError("ToneGrid roadmap status must remain text")

    prior_status_history = old_roadmap.get("status_history", [])
    if not isinstance(prior_status_history, list):
        raise ValueError("ToneGrid status_history must remain a list")

    result = copy.deepcopy(source)
    target = roadmap(result)
    history = target.setdefault("status_history", [])
    if not isinstance(history, list):
        raise ValueError("ToneGrid status_history must remain a list")
    if old_status != STATUS:
        archive_date = target.get("status_checked_at", target.get("date", "unknown"))
        archived = {"date": archive_date, "status": old_status}
        previous_date_record = {"date": target.get("date", "unknown"), "status": old_status}
        if previous_date_record != archived and previous_date_record in history:
            history.remove(previous_date_record)
        if archived not in history:
            history.append(archived)
    else:
        checked_at = target.get("status_checked_at")
        original_date = target.get("date")
        if checked_at and original_date and checked_at != original_date:
            for entry in history:
                if (
                    isinstance(entry, dict)
                    and entry.get("date") == original_date
                    and isinstance(entry.get("status"), str)
                    and entry["status"].endswith(STALE_STATUS_HISTORY_MARKER)
                ):
                    entry["date"] = checked_at

    inventory_target = target.get("source_inventory")
    if not isinstance(inventory_target, dict):
        raise ValueError("ToneGrid source_inventory changed during reconciliation")
    inventory_target["repository_operations"] = copy.deepcopy(OPERATIONS)
    inventory_target["verified_at"] = DATE
    inventory_target["branch_snapshots"] = copy.deepcopy(BRANCH_SNAPSHOTS)
    inventory_target["midi_controller_scope"] = copy.deepcopy(MIDI_SCOPE)
    sources = inventory_target.get("sources")
    if not isinstance(sources, list) or any(not isinstance(source, str) for source in sources):
        raise ValueError("ToneGrid source_inventory.sources must remain a string list")
    if USER_PEDAL_LIBRARY_SOURCE not in sources:
        sources.append(USER_PEDAL_LIBRARY_SOURCE)
    inventory_target["user_pedal_library"] = {
        "source_path": "Source/UserPedalLibrary.h",
        "source_url": USER_PEDAL_LIBRARY_SOURCE,
        "source_blob_sha": USER_PEDAL_LIBRARY_BLOB_SHA,
        "source_behavior": (
            "Personal NAM pedal-capture library with content-hash identity, 48 kHz mono "
            "validation, calibration/provenance sidecars, asynchronous index refresh, "
            "atomic pack imports, and safe rejection/handling for changed, missing, or "
            "deleted capture files."
        ),
        "multifx_status": (
            "Opt-in exact-hash NAM A2 model attachments exist for saved presets, but "
            "they are not a personal NAM pedal-capture library assignable per board slot."
        ),
        "next_step": "Implement the useful project-authored per-slot library behavior and host integration without copying source code or capture assets.",
    }
    inventory_target["platform_boundary"] = {
        "tonegrid_pinned_readme": "Windows x64 and macOS Apple Silicon distributions; Linux build support without a validated released Linux binary.",
        "multifx": "Browser/WASM, Windows, Android, and Linux targets; no native macOS application or host target.",
    }

    verification = target.setdefault("verification", {})
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    verification["full_source_status_reconciliation"] = (
        "Crosswalk and implementation status reconciled on "
        f"{DATE}; source revision {SOURCE_REVISION} is unchanged."
    )
    verification["branch_and_midi_scope"] = (
        f"Current main remains pinned at {SOURCE_REVISION}; bassv1 {BASSV1_REVISION} "
        "is three commits ahead and unmerged/not shipped, while multiband_compressor "
        f"{MULTIBAND_COMPRESSOR_REVISION} is one commit ahead and proposal-only. "
        "Pinned MIDI maps Program Change to a preset slot and CC rising edge >=64 "
        "to pedal bypass; no continuous parameter or scene mapping. Separate branch "
        "review/adaptation items remain open."
    )
    verification["user_pedal_library"] = (
        "The pinned Source/UserPedalLibrary.h behavior and platform boundary are recorded in README.md and source_inventory. "
        "Current exact-hash NAM A2 preset attachments are not treated as the separate per-slot user pedal-capture library."
    )
    target["status"] = STATUS
    target["status_checked_at"] = DATE
    target["remaining"] = copy.deepcopy(REMAINING)

    record = checkpoint_record()
    matches = [item for item in records(result) if item.get("name") == RECORD_NAME]
    if len(matches) > 1:
        raise ValueError("duplicate ToneGrid status reconciliation records")
    if matches and matches[0] != record:
        previous = copy.deepcopy(record)
        previous["verification"]["documentation"] = PREVIOUS_CHECKPOINT_DOCUMENTATION
        if matches[0] != previous:
            raise ValueError("an existing status reconciliation record differs")
        index = records(result).index(matches[0])
        records(result)[index] = copy.deepcopy(record)
    elif not matches:
        records(result).insert(0, copy.deepcopy(record))
    result["updated"] = DATE
    return result


def write_atomic(path: Path, content: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=f".{path.name}-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(content)
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()

    require_published_base()
    if args.action == "apply":
        require_clean_targets()

    readme_text = README_PATH.read_text(encoding="utf-8")
    checklist_text = CHECKLIST_PATH.read_text(encoding="utf-8")
    state_text = STATE_PATH.read_text(encoding="utf-8")
    updated_readme = build_updated_readme(readme_text)
    updated_checklist = build_updated_checklist(checklist_text)
    state = json.loads(state_text)
    updated_state = build_updated_state(state)

    if args.action == "verify":
        if updated_readme != readme_text or updated_checklist != checklist_text or updated_state != state:
            raise ValueError("ToneGrid source status crosswalk is not fully reconciled")
        print(
            f"Verified ToneGrid status reconciliation; remaining={len(REMAINING)}, "
            f"queued research={len(state['next_research'])}, cursors preserved."
        )
        return 0

    if updated_readme == readme_text and updated_checklist == checklist_text and updated_state == state:
        print("ToneGrid status reconciliation is already applied.")
        return 0

    if args.action == "plan":
        print(f"base source commit: {BASE_COMMIT}")
        print(f"ToneGrid source pin: {SOURCE_REVISION} / {SOURCE_TREE}")
        print(f"ToneGrid branch heads: bassv1={BASSV1_REVISION}; multiband_compressor={MULTIBAND_COMPRESSOR_REVISION} (both unmerged/not shipped)")
        print("README changes: correct LEARN/MIDI scope, add the per-slot UserPedalLibrary row, and state the macOS platform boundary")
        print("checklist changes: reconcile active schema/host/NAM/Peak Maximize claims and track the per-slot library gap")
        print(f"research record count: {len(records(state))} -> {len(records(updated_state))}")
        print(f"roadmap remaining items: {len(roadmap(state)['remaining'])} -> {len(REMAINING)}")
        print("research changes: record UserPedalLibrary source behavior and platform scope; refresh the source roadmap")
        print("older roadmap status is archived; source citations, qualifications, current checkpoint, cursors, and 19 queued items are preserved")
        return 0

    write_atomic(README_PATH, updated_readme)
    write_atomic(CHECKLIST_PATH, updated_checklist)
    write_atomic(STATE_PATH, json.dumps(updated_state, ensure_ascii=False, indent=2) + "\n")
    print("Applied ToneGrid README, checklist, and research-state reconciliation")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
