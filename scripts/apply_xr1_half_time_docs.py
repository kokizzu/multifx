#!/usr/bin/env python3
"""Apply the reviewed XR1 Half Time documentation updates exactly once."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def update(path: str, changes: list[tuple[str, str]]) -> None:
    file_path = ROOT / path
    text = file_path.read_text(encoding="utf-8")
    for old, new in changes:
        if new in text:
            continue
        count = text.count(old)
        if count == 1:
            text = text.replace(old, new, 1)
        else:
            raise SystemExit(f"{path}: expected one occurrence of {old[:90]!r}; found {count}")
    file_path.write_text(text, encoding="utf-8")


def main() -> None:
    update("brand/XRECER.md", [
        (
            "V1.1.0 is the manual revision; it does not establish the firmware installed on\n"
            "any particular unit. The exact Looper page URL recorded for this manual is\n"
            "listed below, but it was inaccessible to the current web fetch on 2026-12-02.\n"
            "The official manual portal itself is available.",
            "V1.1.0 is the manual revision; it does not establish the firmware installed on\n"
            "any particular unit. The official Looper page was checked on 2026-12-05 and\n"
            "is currently accessible.",
        ),
        (
            "Sources:\n",
            "### Half Time\n\n"
            "The official XR1 User Manual V1.1.0 Looper page says Half Time plays back and\n"
            "records at half speed. The MIDI reference assigns CC#49 to toggle Half Time.\n"
            "The manual does not identify the affected looper variant, capture/resampling\n"
            "method, numeric controls, default, DSP cost, or latency. Manual revision is\n"
            "not installed-firmware evidence.\n\n"
            "TabletFX Phrase Looper implements an optional, default-off project mode: it\n"
            "captures every other input frame (retaining a final odd endpoint when needed)\n"
            "and uses the existing half-speed interpolated playback. Five input frames\n"
            "produce three stored frames. This is an explicit project interpretation, not\n"
            "a claim about XR1's internal algorithm. Native, focused browser/WASM, and\n"
            "Windows cross-build checks pass with the local prerecorded guitar DI. Fixed\n"
            "effect memory is 3,072,160 B, up 8 B from the prior build; it adds no sample\n"
            "buffer, callback allocation, or fixed latency. The isolated desktop timing\n"
            "and its limitations are recorded in [LATENCY_AND_QUALITY.md](../LATENCY_AND_QUALITY.md).\n\n"
            "Sources:\n",
        ),
        (
            "- [XR1 User Manual V1.1.0 — Looper page](https://wiki.xrecer.com/docs/looper/index.html) — direct page was inaccessible to the current fetch; see the [official manual portal](https://wiki.xrecer.com/).",
            "- [XR1 User Manual V1.1.0 — Looper page](https://wiki.xrecer.com/docs/looper/index.html) — checked 2026-12-05; manual revision, not installed-firmware evidence.",
        ),
        (
            "- [XR1 product page](https://www.xrecer.com/products/xr1) — links to the official manual portal.",
            "- [XR1 MIDI reference](https://wiki.xrecer.com/docs/midi/index.html) — checked 2026-12-05; CC#49 toggles Half Time.\n"
            "- [XR1 product page](https://www.xrecer.com/products/xr1) — links to the official manual portal.",
        ),
    ])

    update("FLAGSHIP_EFFECT_COMPARISON.md", [
        (
            "Phrase Looper remains a four-second single layer. It exposes project-authored quantization",
            "Phrase Looper remains a four-second single layer. Its project-authored Half Time mode is Off by default, captures every other input frame (retaining an odd tail when needed), and uses the existing half-speed playback. XR1 only documents a record/playback Half Time control; its algorithm and defaults are unknown. It exposes project-authored quantization",
        ),
        (
            "The focused Phrase Looper browser/WASM Guitar-TECHS DI Double/Cut smoke passed; native and Windows checks also pass.",
            "The focused Phrase Looper browser/WASM Guitar-TECHS DI Double/Cut and Half Time capture/playback smoke passed; native and Windows checks also pass. See [LATENCY_AND_QUALITY.md](LATENCY_AND_QUALITY.md) for the isolated Half Time CPU and memory measurements.",
        ),
    ])

    update("EFFECTS_MATRIX.md", [
        (
            "Reverse and Half-Speed playback;",
            "Reverse playback; optional Half Time capture samples every other input frame and uses half-speed playback (project-authored interpretation of XR1's documented record/playback toggle);",
        ),
        (
            "callback-cost delta for Phrase Looper quantization is unmeasured.",
            "Half Time adds 8 B of fixed state, no sample buffer, fixed latency, or callback allocation; its isolated callback-cost diagnostic is reported in LATENCY_AND_QUALITY.md.",
        ),
        (
            "The focused browser/WASM smoke passed with the local prerecorded guitar fixture: it checks quantization, Half Time replacement capture/playback, Double, and Short Cut. A time-gated capture produced 18,944 full-speed frames and 6,144 Half Time frames with measurable playback output; frame counts vary with browser-clock timing.",
            "The focused browser/WASM smoke passed with the local prerecorded guitar fixture: it checks quantization, Half Time replacement capture/playback, Double, and Short Cut. The latest time-gated capture produced 11,264 full-speed frames and 4,096 Half Time frames (ratio 0.364; Half Time playback RMS 0.05711); frame counts vary with browser-clock timing.",
        ),
    ])

    checklist_path = ROOT / "IMPLEMENTATION_CHECKLIST.md"
    checklist = checklist_path.read_text(encoding="utf-8")
    anchor = "- [x] **XRecer XR1 — Looper / Doubler Level control-role coverage.**"
    item = (
        "- [x] **XRecer XR1 — Phrase Looper / Half Time capture.** The XR1 V1.1.0 Looper manual says Half Time records and plays at half speed; its MIDI reference assigns CC#49. Firmware on any particular unit and the XR1 capture algorithm/defaults are unknown. TabletFX's optional project mode defaults Off, captures every other input frame (5 frames → 3 stored, preserving an odd endpoint), and uses its existing half-speed playback; this is not XR1 algorithm parity. `make test-phrase-looper`, `make web-test-phrase-looper` with local Guitar-TECHS DI, and `make windows-cross-build` pass. Stereo fixed memory is 3,072,160 B (+8 B); there is no new sample buffer, callback allocation, or fixed latency. The 1,024-callback desktop diagnostic stayed below the 2.666667 ms deadline in both modes; see [LATENCY_AND_QUALITY.md](LATENCY_AND_QUALITY.md). Device latency, installed firmware, and human listening remain manual.\n"
    )
    if item not in checklist:
        if checklist.count(anchor) != 1:
            raise SystemExit("IMPLEMENTATION_CHECKLIST.md: expected exactly one XR1 Doubler Level item")
        checklist = checklist.replace(anchor, item + anchor, 1)
    row_old = "Reverse/half-speed affect playback only."
    row_new = (
        "Reverse affects playback only; project Half Time also captures every other input frame and plays at half speed. "
        "The XR1 manual says both recording and playback are half speed but does not publish its implementation."
    )
    if row_old in checklist:
        if checklist.count(row_old) != 1:
            raise SystemExit("IMPLEMENTATION_CHECKLIST.md: expected exactly one outdated PRC-07 limitation")
        checklist = checklist.replace(row_old, row_new, 1)
    elif row_new not in checklist:
        raise SystemExit("IMPLEMENTATION_CHECKLIST.md: PRC-07 limitation changed unexpectedly")
    stale_manual_access = (
        "the exact [Looper page](https://wiki.xrecer.com/docs/looper/index.html) was inaccessible to this pass's web fetch"
    )
    current_manual_access = (
        "the exact [Looper page](https://wiki.xrecer.com/docs/looper/index.html) was checked 2026-12-05 and is accessible"
    )
    if stale_manual_access in checklist:
        if checklist.count(stale_manual_access) != 1:
            raise SystemExit("IMPLEMENTATION_CHECKLIST.md: duplicated stale XR1 source note")
        checklist = checklist.replace(stale_manual_access, current_manual_access, 1)
    elif current_manual_access not in checklist:
        raise SystemExit("IMPLEMENTATION_CHECKLIST.md: XR1 manual access note changed unexpectedly")
    checklist_path.write_text(checklist, encoding="utf-8")

    latency_path = ROOT / "LATENCY_AND_QUALITY.md"
    latency = latency_path.read_text(encoding="utf-8")
    section = """
## Phrase Looper Half Time capture — 2026-12-05

The XR1 User Manual V1.1.0 says Half Time plays back and records at half speed; it does not publish the capture method, model-specific range/default, DSP, or latency. TabletFX implements a default-off project mode that stores every other input frame (including the final odd endpoint when necessary) and uses the existing half-speed playback. Five input frames produce three stored frames. This is a project interpretation, not an XR1 algorithm claim.

On AMD Ryzen 9 5950X, GCC 13.3.0 Release, 48 kHz stereo with 128-frame callbacks (2.666667 ms budget), the latest diagnostic measured 1,024 callbacks per profile after warmup. Full-speed capture used 3,072,160 B total fixed memory and measured p50/p95/p99/p99.9/max at 0.041625/0.181125/0.318000/0.553913/1.728450% of the callback budget, with 0/1,024 deadline misses. Half Time used the same 3,072,160 B and measured 0.031125/0.033000/0.053625/0.610163/0.840000%, also with 0/1,024 misses. The prior build used 3,072,152 B, so the mode adds 8 B and no sample buffer. Native instrumentation found no `process()` allocations. These are short, isolated desktop diagnostics; run-to-run scheduler outliers vary, and the results are not whole-chain, tablet, or XR1 DSP guarantees.

The focused HeadlessChrome 151 browser/WASM test with local prerecorded Guitar-TECHS DI passed replacement capture and nonzero playback checks. Its time-gated run recorded 18,944 full-speed frames and 6,144 Half Time frames; browser-clock timing makes those counts variable. The mode adds no fixed audio latency. Windows MinGW cross-build and focused native boundary tests passed. Real-device timing and human listening remain unverified.
"""
    section_title = "## Phrase Looper Half Time capture — 2026-12-05"
    if section_title not in latency:
        end_marker = next((marker for marker in (
            "\n*** End of File\n", "\n*** End of File", "*** End of File\n", "*** End of File",
        ) if latency.count(marker) == 1), None)
        if end_marker is None:
            latency = latency.rstrip() + "\n\n" + section.strip() + "\n"
        else:
            latency = latency.replace(end_marker, "\n" + section.strip() + end_marker, 1)
        latency_path.write_text(latency, encoding="utf-8")
    print("Applied the reviewed XR1 Half Time source, implementation, CPU, memory, and checklist updates.")


if __name__ == "__main__":
    main()
