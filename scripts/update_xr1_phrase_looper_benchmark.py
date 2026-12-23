#!/usr/bin/env python3
"""Update only the existing XR1 Phrase Looper benchmark passages."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

REPLACEMENTS = {
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "The focused Phrase Looper browser/WASM Guitar-TECHS DI Double/Cut smoke passed; native and Windows checks also pass.",
        "The focused Phrase Looper browser/WASM Guitar-TECHS DI Double/Cut smoke passed; native and Windows checks also pass. The separate desktop `process()` callback test used the maximum loop at 48 kHz stereo/128 frames, with 30,000 callbacks per profile; p50/p95/p99/p99.9/max were 0.000750/0.001125/0.001125/0.001125/0.279000% stopped, 0.022875/0.044625/0.051000/0.257625/0.992287% playing, and 0.027375/0.055500/0.062250/0.335250/8.849475% overdubbing of the 2.666667 ms budget, with zero deadline misses per profile. Setup was outside timing; full results and desktop limitations are in [LATENCY_AND_QUALITY.md](LATENCY_AND_QUALITY.md).",
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "Native and focused local Guitar-TECHS DI browser/WASM checks pass. Multi-layer recording remains absent; none of these project controls claim XR1 settings or parity.",
        "Native and focused local Guitar-TECHS DI browser/WASM checks pass. The 2026-12-03 desktop Phrase Looper callback benchmark is summarized in [LATENCY_AND_QUALITY.md](LATENCY_AND_QUALITY.md). Multi-layer recording remains absent; none of these project controls claim XR1 settings or parity.",
    ),
}

CHECKLIST_BENCHMARK_OLD = (
    "Native 4 s/192,000-frame stereo memory is 3,072,152 B total (3,072,000 B samples); one-time Double p50/p95/p99/max is 0.0279/0.0388/0.0402/0.0415 ms with 0/101 over the 2.667 ms callback deadline. This desktop control-call measurement is not steady-state DSP or a device guarantee."
)
CHECKLIST_BENCHMARK_NEW = (
    "Native 4 s/192,000-frame stereo memory is 3,072,152 B total (3,072,000 B samples); the latest one-time Double run measured p50/p95/p99/max 0.0279/0.0463/0.0503/0.0546 ms (0/101 above the 2.666667 ms budget). The separate desktop `process()` timing used 30,000 maximum-loop callbacks/profile; p50/p95/p99/p99.9/max budget shares were 0.000750/0.001125/0.001125/0.001125/0.279000% stopped, 0.022875/0.044625/0.051000/0.257625/0.992287% playback, and 0.027375/0.055500/0.062250/0.335250/8.849475% overdub, with 0/30,000 deadline misses in each profile. See [LATENCY_AND_QUALITY.md](LATENCY_AND_QUALITY.md) for setup exclusions and the desktop-only qualification."
)
CHECKLIST_BROWSER_OLD = (
    "HeadlessChrome 151/WASM with prerecorded Guitar-TECHS DI passed: 14,336 frames recorded, 28,672 doubled, 14,336 kept at 50%, 5,734 kept after 40% recut, Play RMS 0.08369, and WASM effect memory 3,072,112 B."
)
CHECKLIST_BROWSER_NEW = (
    "HeadlessChrome 151/WASM with prerecorded Guitar-TECHS DI passed: 9,216 frames recorded, 18,432 doubled, 9,216 kept at 50%, 3,686 after 40% recut, 100% safe-default Keep, Play RMS 0.08894536, and WASM effect memory 3,072,112 B."
)

RESEARCH_BENCHMARK_OLD = (
    "No Phrase Looper-specific enabled-vs-disabled callback benchmark is available; do not transfer Shuffling Looper figures to it. Phrase Looper Double was measured separately on Ryzen 9 5950X Release at 48 kHz stereo: 192,000 frames / 4 s, 3,072,152 B total fixed memory (3,072,000 B sample storage). One-time double_loop() p50/p95/p99/max was 0.0279/0.0388/0.0402/0.0415 ms; 0/101 operations exceeded the 2.667 ms callback deadline. This is a control-call timing check, not steady-state process() CPU or device performance."
)
RESEARCH_BENCHMARK_NEW = (
    "Phrase Looper was measured separately on AMD Ryzen 9 5950X, GCC 13.3.0, CMake Release at 48 kHz stereo/128 frames (2.666667 ms budget), with a 192,000-frame/4 s maximum loop and 3,072,152 B fixed total memory (3,072,000 B sample storage). The desktop `process()` timing used 256 warm-up and 30,000 measured callbacks/profile; recording/setup, control calls, and deterministic input-block regeneration were outside timed intervals. p50/p95/p99/p99.9/max shares of the callback budget were stopped/idle 0.000750/0.001125/0.001125/0.001125/0.279000%, playback 0.022875/0.044625/0.051000/0.257625/0.992287%, and overdub 0.027375/0.055500/0.062250/0.335250/8.849475%; each had 0/30,000 deadline misses. Stopped measures the no-auto-record pass-through early return; there is no separate Phrase Looper bypass control. The latest separate one-time double_loop() run measured p50/p95/p99/max 0.0279/0.0463/0.0503/0.0546 ms with 0/101 operations above budget. These are isolated desktop processor-call timings, not device or whole-chain load. Full results and method are in LATENCY_AND_QUALITY.md."
)
RESEARCH_BROWSER_OLD = (
    "make web-test-phrase-looper passed HeadlessChrome 151 with the prerecorded Guitar-TECHS DI: 14,336 frames recorded, 28,672 doubled, 14,336 retained at 50%, 5,734 after 40% recut, 100% safe-default no-op, and stored-loop Play RMS 0.08369. Browser-reported WASM effect memory was 3,072,112 B."
)
RESEARCH_BROWSER_NEW = (
    "make web-test-phrase-looper passed HeadlessChrome 151 with the prerecorded Guitar-TECHS DI: 9,216 frames recorded, 18,432 doubled, 9,216 retained at 50%, 3,686 after 40% recut, 100% safe-default no-op, and stored-loop Play RMS 0.08894536. Browser-reported WASM effect memory was 3,072,112 B."
)


def main() -> int:
    replacements = {
        "FLAGSHIP_EFFECT_COMPARISON.md": [REPLACEMENTS["FLAGSHIP_EFFECT_COMPARISON.md"]],
        "IMPLEMENTATION_CHECKLIST.md": [
            REPLACEMENTS["IMPLEMENTATION_CHECKLIST.md"],
            (CHECKLIST_BENCHMARK_OLD, CHECKLIST_BENCHMARK_NEW),
            (CHECKLIST_BROWSER_OLD, CHECKLIST_BROWSER_NEW),
        ],
        "research-state.json": [
            (RESEARCH_BENCHMARK_OLD, RESEARCH_BENCHMARK_NEW),
            (RESEARCH_BROWSER_OLD, RESEARCH_BROWSER_NEW),
        ],
    }
    loaded: dict[str, str] = {}
    for relative, pairs in replacements.items():
        text = (ROOT / relative).read_text(encoding="utf-8")
        for old, new in pairs:
            old_count = text.count(old)
            new_count = text.count(new)
            if new_count == 1:
                continue
            if old_count != 1:
                raise SystemExit(
                    f"expected one exact old passage in {relative}, found {old_count}"
                )
            text = text.replace(old, new, 1)
        loaded[relative] = text

    for relative, text in loaded.items():
        (ROOT / relative).write_text(text, encoding="utf-8")
        print(f"updated {relative}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
