"""Fail-closed exact changed-line selectors for narrowly scoped checkpoints."""

from __future__ import annotations

import re
from collections import Counter
import hashlib


LineSelectorOperation = str | dict[str, object]

PARTIAL_CHECKPOINT_LINE_SELECTORS: dict[
    str, dict[str, tuple[LineSelectorOperation, ...]]
] = {}
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS: dict[
    str, dict[str, tuple[LineSelectorOperation, ...]]
] = {}

PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-plex-bypass"] = {
    "EFFECTS_MATRIX.md": (
        {"span": {"start_prefix": "+**Plex Delay series bypass checkpoint (2026-12-05):**", "line_count": 1}},
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {"span": {"start_prefix": "+- [x] Checked the November 2026 [Blocks Guide]", "line_count": 5}},
    ),
    "LATENCY_AND_QUALITY.md": (
        {"span": {"start_prefix": "+## Fractal Plex MUTE FX IN series bypass", "line_count": 12}},
    ),
    "include/tabletfx/effects/plex_delay.hpp": (
        "+enum class PlexDelayBypassMode : std::uint8_t {",
        "+    thru,",
        "+    mute_fx_in,",
        "+};",
        "+    PlexDelayBypassMode bypass_mode = PlexDelayBypassMode::mute_fx_in;",
        {"span": {"start_prefix": "+    // Project-authored series MUTE FX IN behavior:", "line_count": 44}},
    ),
    "make/effects.mk": (
        {"span": {"start_prefix": "+.PHONY: test-plex-delay-bypass-metrics", "line_count": 3}},
    ),
    "make/publish.mk": (
        "+PUBLISH_CHECKPOINTS += fractal-plex-bypass",
        {"span": {"start_prefix": "+.PHONY: isolated-fractal-plex-bypass-plan isolated-fractal-plex-bypass-publish", "line_count": 6}},
        {"span": {"start_prefix": "+.PHONY: test-fractal-plex-bypass-selector", "line_count": 3}},
        {"span": {"start_prefix": "+.PHONY: test-fractal-plex-bypass-isolated", "line_count": 3}},
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {"start_prefix": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-plex-bypass"] = {', "end": "+}", "end_after_start": True}},
    ),
    "scripts/publish_checkpoint.py": (
        {"span": {"start_prefix": "+FRACTAL_PLEX_BYPASS_CHECKPOINT_PATHS = (", "line_count": 15}},
        {"span": {"start_prefix": '+    "fractal-plex-bypass": (', "line_count": 4}},
    ),
    "scripts/publish_isolated_checkpoint.py": (
        {"span": {"start_prefix": '+    "fractal-plex-bypass": (', "line_count": 15}},
        '+    "fractal-plex-bypass",',
    ),
    "scripts/run_cmake.py": (
        '+            "test-plex-delay-bypass-metrics",',
        {"span": {"start_prefix": "+    elif action == \"test-plex-delay-bypass-metrics\":", "line_count": 3}},
    ),
    "scripts/test_checkpoint_line_selectors.py": (
        {"span": {"start_prefix": "+class FractalPlexBypassSelectorTests(unittest.TestCase):", "end": '+        self.assertNotIn("unrelated future note", selected)', "end_after_start": True}},
    ),
    "tests/test_plex_delay.cpp": (
        "+#include <chrono>",
        "+#include <span>",
        {"span": {"start_prefix": "+void test_mute_fx_in_bypass_passes_dry_and_spills_tail_without_allocations()", "line_count": 58}},
        {"span": {"start_prefix": "+void report_mute_fx_in_bypass_callback_cost()", "line_count": 64}},
        "+        test_mute_fx_in_bypass_passes_dry_and_spills_tail_without_allocations();",
        "+        report_mute_fx_in_bypass_callback_cost();",
    ),
    "web/app.js": (
        {"span": {"start_prefix": "+async function runFractalPlexBypassBrowserSmokeTest(", "line_count": 224}},
        '+        const plexBypassSmoke = await runFractalPlexBypassBrowserSmokeTest(',
        "+          plexBypass: plexBypassSmoke,",
    ),
}

PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"] = {
    "CMakeLists.txt": (
        "+add_executable(tabletfx_multiband_compressor_bench apps/multiband_compressor_bench.cpp)",
        "+target_link_libraries(tabletfx_multiband_compressor_bench PRIVATE tabletfx_core)",
    ),
    "EFFECTS_MATRIX.md": (
        {"range": {
            "hunk_header": "@@ -242 +255 @@ The current categorized browser picker has 116 entries, including Stereo Filter",
            "start_index": 0,
            "end_index": 2,
            "sha256": "d2379532c56c5004964635ffbec50c5de67f607850ce900112a1df66edf6eedb",
        }},
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {"range": {
            "hunk_header": "@@ -688 +699 @@ Latest integrated verification (2026-11-22) covers the 67-entry categorized brow",
            "start_index": 0,
            "end_index": 2,
            "sha256": "cc85c29e88c52fa7542deeede473ad16246e9fa4a58e40a5f30ae2530c1dedb8",
        }},
    ),
    "LATENCY_AND_QUALITY.md": (
        {"range": {
            "hunk_header": "@@ -777 +800 @@ Triple-Double Chorus has no fixed dry-path latency and owns 98,448 B at 48 kHz s",
            "start_index": 0,
            "end_index": 2,
            "sha256": "2c0415c9139addfc6c306dc88a6369943a2a898050f48c64bdf1156e27319510",
        }},
    ),
    "RESEARCH.md": (
        {"span": {
            "start": "+## Multiband Compressor current source and implementation checkpoint (2026-12-01)",
            "line_count": 9,
        }},
    ),
    "research-state.json": (
        '-      "documented_controls": "Three Low/Mid/High bands; Low/Mid crossover 50–5,000 Hz, Mid/High 100–10,000 Hz, 12/24 dB/oct; per-band Threshold, Ratio, Attack, Release, Level, Peak/RMS Detector, Mute, Knee Type, and Auto A/R. The guide says faster transients use faster times but publishes no numeric per-band ranges/defaults or exact Auto law.",',
        '+      "documented_controls": "November 2026 FM9-family Blocks Guide p. 60: three Low/Mid/High bands; Low/Mid crossover 50–5,000 Hz, Mid/High 100–10,000 Hz, 12/24 dB/oct; per-band Threshold, Ratio, Attack, Release, Level, Peak/RMS Detector, Mute, Knee Type, Auto A/R direction; block-level Level, Balance, and Bypass Mode. The guide says faster transients use faster times but publishes no numeric MBC per-band or block-level ranges/defaults, Knee Type choice list, or exact Auto law.",',
        '-      "project_controls": "Picker Dynamics ID 45/display 46. Project-authored 2,500 Hz Mid/High default, numeric ranges, crossover constraints, detector/filter design, stereo-linked gain reduction, and Auto transient law (off by default; 20% minimum time scale). No Fractal DSP/settings/sound parity claim.",',
        '+      "project_controls": "Picker Dynamics ID 45/display 46. Project-authored 2,500 Hz Mid/High default, numeric ranges, crossover constraints, detector/filter design, stereo-linked gain reduction, and Auto transient law (off by default; 20% minimum time scale). Project block choices: Output Level −24…+12 dB (0 default), Balance L100…R100 (center), and bypass Thru/Mute (Thru default). Numeric Knee Width is a separate project-only control, not an asserted Fractal Knee Type equivalent. No Fractal algorithm/DSP/settings/control/sound parity claim.",',
        '-        "browser": "make web-test-multiband-compressor passed local Guitar Techs stereo-DI Play; all-muted RMS/peak 0, distinct Low/Mid/High solo bands, active effect state 1,720 B.",',
        '+        "browser": "make web-test-multiband-compressor passed local Guitar Techs stereo-DI Play; ID45/Dynamics/display46, all-muted RMS/peak 0, Low/Mid/High solo RMS 0.0430037/0.00862635/0.000624969, +6 dB Level RMS ratio 1.99526238, Balance endpoint mapping, bypass Thru RMS 0.04702685/Mute RMS 0, and active effect state 1,732 B.",',
        '-        "benchmark": "make bench-multiband-compressor passed on Ryzen 9 5950X Linux Release, 48 kHz stereo/128 frames, 3,000 warm-up and 20,000 measured callbacks. Native state 1,728 B; zero fixed latency, allocations, and deadline misses. Manual p50/p95/p99/p99.9/max 0.3352/0.3387/0.5993/0.8580/1.7505%; Auto stress 0.6724/0.8412/1.0046/1.2623/3.5360%. Host measurement only."',
        '+        "benchmark": "make bench-multiband-compressor passed on Ryzen 9 5950X Linux Release, 48 kHz stereo/128 frames, 3,000 warm-up and 20,000 measured callbacks. Native state 1,736 B; zero fixed latency, process allocations, and deadline misses. Manual p50/p95/p99/p99.9/max 0.3409/0.3424/0.5655/0.6139/1.6564%; Auto stress 0.6514/0.6574/0.8111/0.9769/2.1867%. Host measurement only."',
        '+        "Fractal documents block-level Level, Balance, and Bypass Mode roles but not their numeric ranges/defaults or bypass choices; MBC Knee Type choices are not listed. The project\'s controls are not claimed as Fractal equivalents.",',
    ),
    "scripts/publish_checkpoint.py": (
        {"range": {
            "hunk_header": "@@ -989,2 +1007,7 @@ MULTIBAND_COMPRESSOR_CHECKPOINT_PATHS = (",
            "start_index": 0,
            "end_index": 9,
            "sha256": "32ba2ab48e09c148a3c7693b967d377651a225fb59d8e5a25a0ac77cc77a11b2",
        }},
        {"range": {
            "hunk_header": "@@ -1008,0 +1023,4 @@ MULTIBAND_COMPRESSOR_CHECKPOINT_PATHS = (",
            "start_index": 0,
            "end_index": 4,
            "sha256": "00535ef4865c20b70d67f0a6e63d190eda024b13c7f371cc021786b9681adcea",
        }},
    ),
    "scripts/web.py": (
        {"range": {
            "hunk_header": "@@ -879 +898,2 @@ def browser_test(*, volume_pan_only: bool = False, stereo_filter_only: bool = Fa",
            "start_index": 0,
            "end_index": 3,
            "sha256": "43acd1562c68d84e137467ccf628474ffa92e329e5fa33fe524be937e78bd8c1",
        }},
        {"range": {
            "hunk_header": "@@ -931 +947 @@ def browser_test(*, volume_pan_only: bool = False, stereo_filter_only: bool = Fa",
            "start_index": 0,
            "end_index": 2,
            "sha256": "70513e9ee0d12917cf305b0d1bb3ec3aad33943ec1fe1d317b931a53b1aeb8ef",
        }},
        {"range": {
            "hunk_header": "@@ -1464,0 +1481,2 @@ def browser_test(*, volume_pan_only: bool = False, stereo_filter_only: bool = Fa",
            "start_index": 0,
            "end_index": 2,
            "sha256": "c20be142ac4ff77bea5dc5132be2b54a846399183443d2d4cfe056aad8dbdab9",
        }},
        {"range": {
            "hunk_header": "@@ -1784 +1802 @@ def browser_test(*, volume_pan_only: bool = False, stereo_filter_only: bool = Fa",
            "start_index": 0,
            "end_index": 2,
            "sha256": "a1162d259669e4b4d3d466071105e367ee2c675f5549a7a4523f0b5016b8c5a6",
        }},
        {"range": {
            "hunk_header": "@@ -2003,0 +2025 @@ def main() -> None:",
            "start_index": 0,
            "end_index": 1,
            "sha256": "414111e3e3ac26323aa11ab9e8032ef7fb5f4be58bc076c6b0c0c0db1e9f3d49",
        }},
        {"range": {
            "hunk_header": "@@ -2049,0 +2072,2 @@ def main() -> None:",
            "start_index": 0,
            "end_index": 2,
            "sha256": "9fba24567faf41e6e6884c452a2cd724bbad55be3b273df38a9fd9336d20d16d",
        }},
    ),
    "src/web/wasm_chain.cpp": (
        {"range": {"hunk_header": "@@ -4333 +4418,5 @@ public:", "start_index": 0, "end_index": 6, "sha256": "aca55a70b64d55ccd4b69843514fdc03cfe0938603b360765a0306a17a517519"}},
        {"range": {"hunk_header": "@@ -4337,0 +4427,5 @@ public:", "start_index": 0, "end_index": 5, "sha256": "5eec550c7e286091258372394433ce6b85421d68d9d4f1116d04043150554ba4"}},
        {"range": {"hunk_header": "@@ -4340,0 +4435 @@ public:", "start_index": 0, "end_index": 1, "sha256": "fc5d1796876becd75d70407602700d0e8a929c70c4c3b5f3f8493234152cde15"}},
        {"range": {"hunk_header": "@@ -4364 +4459 @@ public:", "start_index": 0, "end_index": 2, "sha256": "79acf758d3c8ef072db08eb54191eb4ac4f6d52967d42e0124190721a671a55e"}},
        {"range": {"hunk_header": "@@ -6624,6 +6771,9 @@ TABLETFX_WASM_EXPORT void tf_chain_set_multiband_crossover(", "start_index": 0, "end_index": 4, "sha256": "6a94a0437d59f2dcc7e004f57ee5fea2c36c0c6bc37fd885ca4105a540078378"}},
        {"range": {"hunk_header": "@@ -6627 +6776,2 @@ TABLETFX_WASM_EXPORT void tf_chain_set_multiband_crossover(", "start_index": 0, "end_index": 3, "sha256": "3d6821c33f28403bb63a84670868c465e7678d16b50cbe94fde388b7005f54e5"}},
    ),
    "web/app.js": (
        {"range": {
            "hunk_header": "@@ -541 +572 @@ const DEFAULT_PARAMETERS = {",
            "start_index": 0,
            "end_index": 2,
            "sha256": "56eda4d93143a0343ec1bdcb25e09b03356a6602aadfb9f1c74905f9fd626e6c",
        }},
        {"span": {
            "hunk_header": "@@ -2643,0 +2889,136 @@ async function runCrystalEchoesBrowserSmokeTest(reference, captureView, captureB",
            "start": "+async function runMultibandCompressorBrowserSmokeTest(reference, captureView, captureBuffer) {",
            "line_count": 136,
        }},
        {"range": {
            "hunk_header": "@@ -3813,0 +4193 @@ const multibandSlope = document.querySelector(\"#multiband-crossover-slope\");",
            "start_index": 0,
            "end_index": 1,
            "sha256": "e798b64d259fe8a570d138f3e6b06a523a84679ea7142c9ed72e0b7ba77b9720",
        }},
        {"range": {
            "hunk_header": "@@ -7033,0 +7425 @@ for (const control of [",
            "start_index": 0,
            "end_index": 1,
            "sha256": "4c24c3c97576a219fc69f94ca8a39fc4cae5380a9ba003abc5f1aa3f0b581d85",
        }},
        {"range": {
            "hunk_header": "@@ -10233,0 +10631 @@ function updateMultibandCompressor() {",
            "start_index": 0,
            "end_index": 1,
            "sha256": "113bc600a218d8ad0aadd86349b2d1c756203a185b08c2e5f06832c5189e750d",
        }},
        "+    const multibandCompressorFocusedOnly =",
        "+      new URLSearchParams(location.search).get(\"selftest\") === \"multiband-compressor\";",
        {"replace": {
            "before": "-    if (!focusedEffectOnly && (EFFECT_NAMES.length !== 135 || effectRows.length !== 135 ||",
            "current": "+      if (!focusedEffectOnly && !multibandCompressorFocusedOnly && (EFFECT_NAMES.length !== 139 || effectRows.length !== 139 ||",
            "selected": "+    if (!focusedEffectOnly && !multibandCompressorFocusedOnly && (EFFECT_NAMES.length !== 135 || effectRows.length !== 135 ||",
            "hunk_header": "@@ -24341 +25014,3 @@ async function runBrowserSelfTest() {",
            "allow_intervening_added_lines": True,
        }},
        {"range": {
            "hunk_header": "@@ -26468 +27167 @@ async function runBrowserSelfTest() {",
            "start_index": 0,
            "end_index": 2,
            "sha256": "ba7cc232eac3d8f8ec7f522acb7f6817dcf29f9489771338e65aa274d1f61f89",
        }},
        {"range": {
            "hunk_header": "@@ -26599,0 +27299 @@ async function runBrowserSelfTest() {",
            "start_index": 0,
            "end_index": 1,
            "sha256": "764cfb1bc0a329326fc85c369b5d20f7c5232a07be531d32cd99c86461deaf6d",
        }},
        {"range": {
            "hunk_header": "@@ -26619,2 +27319,4 @@ async function runBrowserSelfTest() {",
            "start_index": 0,
            "end_index": 6,
            "sha256": "ef53e0e9c7403afcf7123e6dac76564813832fcf2e64b8d8667c2c77f8e35e04",
        }},
        {"range": {
            "hunk_header": "@@ -27867,0 +28609,10 @@ async function runBrowserSelfTest() {",
            "start_index": 0,
            "end_index": 10,
            "sha256": "34bd839e62406084fdfb6b110dd43753a4bbcf29d3f9945bb9ef437c5b8e6bba",
        }},
    ),
    "web/audio-worklet.js": (
        {"range": {
            "hunk_header": "@@ -788 +793 @@ class TabletFxProcessor extends AudioWorkletProcessor {",
            "start_index": 0,
            "end_index": 2,
            "sha256": "1fc589f68a9dde44f7ae90a0b8905966e7205965fc6d2704ff3a69c0bc3cf69e",
        }},
        {"range": {
            "hunk_header": "@@ -790 +795,2 @@ class TabletFxProcessor extends AudioWorkletProcessor {",
            "start_index": 0,
            "end_index": 3,
            "sha256": "6ade67b29c780dd08f55e36365a8be08843b8ab9a0d37654595845bbc5978715",
        }},
    ),
    "web/index.html": (
        "+        <p class=\"hint\">Fractal’s November 2026 Blocks Guide says Auto Attack/Release uses faster times for faster transients, but it does not specify the law or numeric defaults. This project uses its own transient detector; enabling Auto scales configured attack and release down to 20% for strong transients. Off preserves the manual times.</p>",
        {"range": {
            "hunk_header": "@@ -559,0 +561 @@",
            "start_index": 0,
            "end_index": 1,
            "sha256": "b0b895fa1defa7fcb8fab4a4a1c5e84842a5780ff1187c8741a9a3358b86242d",
        }},
        {"range": {
            "hunk_header": "@@ -568 +570 @@",
            "start_index": 0,
            "end_index": 2,
            "sha256": "4ba8594b44085ca0750a33429e61ef46461ca4138cf2a1463ca6bb12184ac9a7",
        }},
        {"range": {
            "hunk_header": "@@ -578 +580 @@",
            "start_index": 0,
            "end_index": 2,
            "sha256": "02b84d393b54fb15fd78cf2c810f9fae809adb7fe7b85cb2bcf71e15963bcd40",
        }},
        {"range": {
            "hunk_header": "@@ -588 +590 @@",
            "start_index": 0,
            "end_index": 2,
            "sha256": "ff4035b80a6073e6cde14f3eaefac0cfb4272679c3a5e9bd9a40b98797ecdb86",
        }},
    ),
    "scripts/run_cmake.py": (
        {"span": {
            "hunk_header": "@@ -286,0 +323,22 @@ def bench_crystal_echoes(cmake: str) -> None:",
            "start": "+def bench_multiband_compressor(cmake: str) -> None:",
            "line_count": 10,
        }},
        "+        \"bench-multiband-compressor\",",
        {"range": {
            "hunk_header": "@@ -592,0 +670,2 @@ def main() -> None:",
            "start_index": 0,
            "end_index": 2,
            "sha256": "e40af837963942c077a193be84d116ef3fddc927fefe9578ddfc88b006721157",
        }},
    ),
    "make/effects.mk": (
        {"range": {
            "hunk_header": "@@ -153,0 +166,13 @@ bench-crisscross-delay:",
            "start_index": 0,
            "end_index": 13,
            "sha256": "0a36930b6084397be9dfc15084885bd8647583e04894d02fa5c4980ad194659c",
        }},
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {
            "start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"] = {',
            "end": "+}",
            "end_after_start": True,
        }},
    ),
}


PARTIAL_CHECKPOINT_LINE_SELECTORS["browser-test-stability"] = {
    "IMPLEMENTATION_CHECKLIST.md": (
        "-- [ ] Run one clean complete `make web-test` after the separately assigned Three-Stage Distortion Play/reset failure is resolved; the current full run stopped at that unrelated assertion before reaching the Through-Zero Flanger route.",
        "+- [x] Two consecutive complete `make web-test` runs passed on 2026-12-04, including the Through-Zero Flanger Bass Focus route, after the browser capture-alignment fix. The earlier Three-Stage Distortion Play/reset assertion no longer blocks the full suite.",
        "-- [ ] The earlier browser/WASM Play/reset smoke passed at Modulation ID 124 (RMS difference 0.1674; replay/reset difference 0; 1,124 B effect state; fixed 100,663,296 B heap). A post-optimization focused browser/memory rerun is pending; the latest full `make web-test` stopped on a separate Fractal Surround Delay Global Mix capture assertion.",
        "+- [x] Post-optimization `make web-test-essex-vibe` passed on 2026-12-04 in HeadlessChrome 151 with local prerecorded Guitar-TECHS DI. Wet/dry RMS difference 0.03911394; reset replay 0; tempo difference RMS 0.03918494; tempo reset 0. Active effect state is 1,128 B, chain storage 85,352,616 B, and WASM linear memory 100,663,296 B. Browser/native chain comparison passed.",
    ),
    "make/publish.mk": (
        {"span": {
            "start": "+.PHONY: inspect-browser-test-stability-state-diff",
            "line_count": 3,
        }},
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {
            "start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["browser-test-stability"] = {',
            "line_count": 62,
        }},
    ),
    "scripts/publish_isolated_checkpoint.py": (
        {"span": {
            "start": '+    "browser-test-stability": (',
            "line_count": 9,
        }},
        '+        "browser-test-stability",',
        {"span": {
            "start": '+    if checkpoint == "browser-test-stability":',
            "line_count": 5,
        }},
    ),
    "scripts/web.py": (
        "+            # The full suite performs many sequential, real-time Web Audio",
        "+            # captures. Keep the per-capture timeouts, but allow the expanded",
        "+            # end-to-end sequence to finish before the outer browser deadline.",
        "-            deadline = time.monotonic() + 180",
        "+            deadline = time.monotonic() + 360",
    ),
    "research-state.json": (
        '-    "status": "Focused project implementation verified by native tests, local prerecorded guitar-DI browser/WASM Play, and Windows MinGW cross-build. The complete browser suite is not green: the latest make web-test run stopped before the TZF route at a separately assigned Three-Stage Distortion Play/reset assertion.",',
        '+    "status": "Focused Through-Zero Flanger Bass Focus implementation remains verified by native tests, local prerecorded guitar-DI browser/WASM Play, Windows MinGW cross-build, and desktop callback benchmarks. Two consecutive complete make web-test runs passed on 2026-12-04 after test-only capture alignment within one 128-frame Web Audio render quantum; full-resolution residual thresholds and per-capture timeouts are unchanged. This closes the browser-suite blocker. Exact FM9 Mark II Turbo applicability, installed firmware, hardware behavior, target-device timing, and listening remain open.",',
        '-      "full_suite": "make web-test exited 2 at Three-Stage Distortion Play/reset (peak 0.8765967, 48,000 active samples, wet RMS 0.6282219, reset RMS 0.0035202) before reaching the TZF route; this unrelated failure is tracked separately."',
        '+      "full_suite": "Two consecutive complete make web-test runs passed on 2026-12-04, including all 153 native CTests, categorized local prerecorded Guitar-TECHS DI browser/WASM checks, the Through-Zero Flanger route, looper checks, Studio Pan Delay, and browser/native comparison. Capture comparisons align repeated AudioBufferSourceNode starts by at most 128 frames and retain full-resolution residual thresholds; the outer suite deadline is 360 seconds and per-capture timeouts are unchanged. The 2026-12-03 stop before this route remains recorded in the dated completed-checkpoint history."',
        '-      "Full make web-test must be rerun after the separate Three-Stage Distortion reset failure is resolved.",',
        '-    "status": "Focused project implementation verified by native tests, local prerecorded guitar-DI browser/WASM Play, and Windows MinGW cross-build. The complete browser suite is not green: the latest make web-test run stopped before the TZF route at a separately assigned Three-Stage Distortion Play/reset assertion."',
        '+    "status": "Focused project implementation is verified by native tests, local prerecorded guitar-DI browser/WASM Play, Windows MinGW cross-build, and desktop callback benchmarks. Two consecutive complete make web-test runs passed on 2026-12-04 after bounded test-capture alignment; the browser-suite blocker is closed. Full-resolution residual thresholds and per-capture timeouts are unchanged. Exact FM9 Mark II Turbo applicability, installed firmware, hardware behavior, target-device timing, and listening remain open."',
    ),
    "web/app.js": (
        {"span": {
            "start": "+      // AudioBufferSourceNode.start(0) can begin on adjacent render quanta",
            "start_offset": -10,
            "line_count": 52,
        }},
        {"span": {
            "start": "-      const relativeRmsError = Math.sqrt(",
            "line_count": 13,
        }},
        {"span": {
            "start": "+      // Repeated Play captures may start one Web Audio render quantum apart.",
            "start_offset": -12,
            "line_count": 36,
        }},
        {"range": {
            "hunk_header": "@@ -26353,0 +27361,18 @@ async function runStudioPanDelayBrowserSmokeTest(",
            "start_index": 0,
            "end_index": 18,
            "sha256": "ade2042275f05f1dfb9394cae99c8898e363946dd294fcbc4cd4925104bf97a1",
        }},
    ),
}
PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"] = {
    "EFFECTS_MATRIX.md": ({"range": {
        "hunk_header": "@@ -242 +255 @@ The current categorized browser picker has 116 entries, including Stereo Filter",
        "start_index": 0, "end_index": 2,
        "sha256": "d2379532c56c5004964635ffbec50c5de67f607850ce900112a1df66edf6eedb",
    }},),
    "IMPLEMENTATION_CHECKLIST.md": ({"range": {
        "hunk_header": "@@ -688 +699 @@ Latest integrated verification (2026-11-22) covers the 67-entry categorized brow",
        "start_index": 0, "end_index": 2,
        "sha256": "cc85c29e88c52fa7542deeede473ad16246e9fa4a58e40a5f30ae2530c1dedb8",
    }},),
    "LATENCY_AND_QUALITY.md": ({"range": {
        "hunk_header": "@@ -777 +800 @@ Triple-Double Chorus has no fixed dry-path latency and owns 98,448 B at 48 kHz s",
        "start_index": 0, "end_index": 2,
        "sha256": "2c0415c9139addfc6c306dc88a6369943a2a898050f48c64bdf1156e27319510",
    }},),
    "research-state.json": (
        {"range": {"hunk_header": "@@ -3224,2 +3288,2 @@", "start_index": 0, "end_index": 4,
                    "sha256": "4b74bc7505e933d15a14903b7b74aa77da452ac7a90684448741d20d9647a001"}},
        {"range": {"hunk_header": "@@ -3228 +3292 @@", "start_index": 0, "end_index": 2,
                    "sha256": "7b56ff789506f39fb60804e4a92b11799d79356ac5fed25a4bcb14dd7b3bae1a"}},
        {"range": {"hunk_header": "@@ -3230 +3294 @@", "start_index": 0, "end_index": 2,
                    "sha256": "d9ab8a2395fb0dae39e9391f3d62d0b1fb327d012558b7c8d8c7d4f521b0ea18"}},
        {"range": {"hunk_header": "@@ -3232,0 +3297 @@", "start_index": 0, "end_index": 1,
                    "sha256": "6866216c058b54435c98661a5ae0f1c562f655e9a303c7e55bc0486763bff73a"}},
    ),
    "src/web/wasm_chain.cpp": (
        {"range": {"hunk_header": "@@ -4333 +4418,5 @@ public:", "start_index": 0, "end_index": 6,
                    "sha256": "aca55a70b64d55ccd4b69843514fdc03cfe0938603b360765a0306a17a517519"}},
        {"range": {"hunk_header": "@@ -4337,0 +4427,5 @@ public:", "start_index": 0, "end_index": 5,
                    "sha256": "5eec550c7e286091258372394433ce6b85421d68d9d4f1116d04043150554ba4"}},
        {"range": {"hunk_header": "@@ -4340,0 +4435 @@ public:", "start_index": 0, "end_index": 1,
                    "sha256": "fc5d1796876becd75d70407602700d0e8a929c70c4c3b5f3f8493234152cde15"}},
        {"range": {"hunk_header": "@@ -4364 +4459 @@ public:", "start_index": 0, "end_index": 2,
                    "sha256": "79acf758d3c8ef072db08eb54191eb4ac4f6d52967d42e0124190721a671a55e"}},
        {"range": {"hunk_header": "@@ -6624,0 +6771,3 @@ TABLETFX_WASM_EXPORT void tf_chain_set_multiband_crossover(",
                    "start_index": 0, "end_index": 4,
                    "sha256": "6a94a0437d59f2dcc7e004f57ee5fea2c36c0c6bc37fd885ca4105a540078378"}},
        {"range": {"hunk_header": "@@ -6627 +6776,2 @@ TABLETFX_WASM_EXPORT void tf_chain_set_multiband_crossover(",
                    "start_index": 0, "end_index": 3,
                    "sha256": "3d6821c33f28403bb63a84670868c465e7678d16b50cbe94fde388b7005f54e5"}},
    ),
    "web/audio-worklet.js": (
        {"range": {"hunk_header": "@@ -788 +793 @@ class TabletFxProcessor extends AudioWorkletProcessor {", "start_index": 0, "end_index": 2,
                    "sha256": "1fc589f68a9dde44f7ae90a0b8905966e7205965fc6d2704ff3a69c0bc3cf69e"}},
        {"range": {"hunk_header": "@@ -790 +795,2 @@ class TabletFxProcessor extends AudioWorkletProcessor {", "start_index": 0, "end_index": 3,
                    "sha256": "6ade67b29c780dd08f55e36365a8be08843b8ab9a0d37654595845bbc5978715"}},
    ),
    "web/app.js": (
        {"range": {"hunk_header": "@@ -2777 +3076,6 @@ async function runMultibandCompressorBrowserSmokeTest(reference, captureView, ca", "start_index": 0, "end_index": 7,
                    "sha256": "959fefaf7d51442f86b08c77229ab08a4dcee8b0666d2b71df3caf435e441713"}},
        {"range": {"hunk_header": "@@ -2883,0 +3188,47 @@ async function runMultibandCompressorBrowserSmokeTest(reference, captureView, ca", "start_index": 0, "end_index": 47,
                    "sha256": "0bb7433e035fd4fb8db4ca944a95073eb01566929d5bba18c0eadc8fb2f8d1e6"}},
        {"range": {"hunk_header": "@@ -2893,0 +3245,3 @@ async function runMultibandCompressorBrowserSmokeTest(reference, captureView, ca", "start_index": 0, "end_index": 3,
                    "sha256": "80fc0c3c14a40c57b922f94ca8a39fc4cae5380a9ba003abc5f1aa3f0b581d85"}},
        {"range": {"hunk_header": "@@ -4566,0 +5219,5 @@ const multibandAutoAttackRelease = document.querySelector(\"#multiband-auto-attac", "start_index": 0, "end_index": 5,
                    "sha256": "c16a74ec7dad640342cc330f16f16066d1f31009a4c0607ec4130974aa134aef"}},
        {"range": {"hunk_header": "@@ -7787,0 +8456,3 @@ for (const control of [", "start_index": 0, "end_index": 3,
                    "sha256": "eaf8471c290f21fa332f56c0bb6687493f5983ca5881f0f12a6395a5233e0ca7"}},
        {"range": {"hunk_header": "@@ -11007,0 +11759,6 @@ function updateMultibandCompressor() {", "start_index": 0, "end_index": 6,
                    "sha256": "5515a86218ba577fa33d47938e41002caf0677828415518b90b489010d6fa02f"}},
        {"range": {"hunk_header": "@@ -27408,0 +28959,3 @@ async function runBrowserSelfTest() {", "start_index": 0, "end_index": 3,
                    "sha256": "0449e02e679ec8582d7e74714918b4adefac20f849e423b4e620d5bdbb1acc46"}},
        {"range": {"hunk_header": "@@ -27421,0 +28975,6 @@ async function runBrowserSelfTest() {", "start_index": 0, "end_index": 6,
                    "sha256": "8233622b4de5dcbfe22c9adf7fe38f4fabdfa64715aa7808db525c4d603aa75c"}},
    ),
    "web/index.html": (
        {"range": {"hunk_header": "@@ -564,0 +586,3 @@", "start_index": 0, "end_index": 3,
                    "sha256": "defa0743a2e36b549af7cef5aaa22415a48a0f80d66114c66f5bdd64bbf1dd3e"}},
        {"range": {"hunk_header": "@@ -570 +594 @@", "start_index": 0, "end_index": 2,
                    "sha256": "7b656d2e2e907cbdbe7cdd820609d0886ca13d6f50c84e52938f30c984742071"}},
        {"range": {"hunk_header": "@@ -580 +604 @@", "start_index": 0, "end_index": 2,
                    "sha256": "f55ee5e65c3cabf5402d264e092ee95029283a7dc2613bc11b15b4a83c33e151"}},
        {"range": {"hunk_header": "@@ -590 +614 @@", "start_index": 0, "end_index": 2,
                    "sha256": "402c0626c3be09169678a79bf8f2bc69"}},
    ),
}
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"] = {}

PARTIAL_CHECKPOINT_LINE_SELECTORS["feedback-generator-benchmark-20261203"] = {
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {"span": {
            "start_prefix": "-| Feedback generation | Helix Stadium lists a mono Feedbacker;",
            "line_count": 2,
        }},
    ),
    "RESEARCH.md": (
        {"span": {
            "start_prefix": "-The project now includes feedback-generator as a separately labeled, project-authored Dynamics stage.",
            "line_count": 2,
        }},
        {"span": {
            "start_prefix": "-TabletFX already has a Dynamics-category `feedback-generator` using one monophonic guitar tracker.",
            "line_count": 2,
        }},
    ),
    "LATENCY_AND_QUALITY.md": (
        {"span": {
            "start_prefix": "+### Feedback Generator isolated callback benchmark (2026-12-03)",
            "line_count": 19,
        }},
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {"span": {
            "start_prefix": "+- [x] **2026-12-03 benchmark rerun:**",
            "line_count": 1,
        }},
    ),
}

STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["feedback-generator-benchmark-20261203"] = {}

# Prime BBD shares several long UI/WASM hunks with later uncommitted effects.
# Select only BBD operations; the focused-only list token is merged separately
# into a disposable index from the exact HEAD line.
PARTIAL_CHECKPOINT_LINE_SELECTORS["prime-bbd-delay"] = {
    "web/app.js": (
        '+  "Prime BBD Delay · project-authored",',
        '+  primeBbdDelay: [0, 350, 0.35, 0.25],',
        {"span": {"start": '+const primeBbdDelayMode = document.querySelector("#prime-bbd-delay-mode");', "line_count": 7}},
        {"span": {"start": "+function updatePrimeBbdDelay() {", "line_count": 26}},
        {"span": {"start": "+async function runPrimeBbdDelayBrowserSmokeTest(reference, captureView, captureBuffer) {", "line_count": 191}},
        {
            "replace": {
                "before": "-    const expectedEffectIds = Array.from({ length: 135 }, (_, index) => index);",
                "current": "+        const expectedEffectIds = Array.from({ length: EFFECT_NAMES.length }, (_, index) => index);",
                "selected": "+    const expectedEffectIds = Array.from({ length: EFFECT_NAMES.length }, (_, index) => index);",
                "hunk_header": "@@ -26410,2 +27776,2 @@ async function runBrowserSelfTest() {",
                "allow_intervening_changes": True,
                "allow_cross_hunk_staged": True,
            }
        },
        {
            "span": {
                "start": '-    if (delayIds.join(",") !== "21,38,39,40,41,42,54,55,62,64,66,68,72,75,76,84,91,92,117,118,123,125,134,136" || effectCount.value !== `24 of ${effectRows.length}` ||',
                "line_count": 2,
            }
        },
        {
            "span": {
                "start": '-      throw new Error(`Delay category check failed: expected 26 IDs including Ratchet 134, Heliosphere-Inspired Delay 136, Crisscross Delay 139, and Tesselator Delay 140; actual=${delayIds.join(",")}, count=${effectCount.value}; the chain state must remain unchanged.`);',
                "line_count": 2,
            }
        },
        '+    // Prime BBD Delay has a focused Play/WASM test, not an offline CLI parity stage.',
        '+    parityEnabled[147] = false;',
        '+        if (new URLSearchParams(location.search).get("selftest") !== "prime-bbd-delay" &&',
        {
            "replace": {
                "before": '-     if (parityEnabled.length !== EFFECT_NAMES.length || activeProcessorIndices.length !== 79 ||',
                "current": '+            (parityEnabled.length !== EFFECT_NAMES.length || activeProcessorIndices.length !== 82 ||',
                "selected": '+            (parityEnabled.length !== EFFECT_NAMES.length || activeProcessorIndices.length !== 79 ||',
                "hunk_header": "@@ -28491,3 +29891,4 @@ async function runBrowserSelfTest() {",
                "allow_intervening_changes": True,
                "allow_cross_hunk_staged": True,
            }
        },
        {
            "replace": {
                "before": '-             activeProcessorIndices[0] !== 1 || activeProcessorIndices.at(-1) !== 115) {',
                "current": '+             activeProcessorIndices[0] !== 1 || activeProcessorIndices.at(-1) !== 143)) {',
                "selected": '+             activeProcessorIndices[0] !== 1 || activeProcessorIndices.at(-1) !== 115)) {',
                "hunk_header": "@@ -28491,3 +29891,4 @@ async function runBrowserSelfTest() {",
                "allow_intervening_changes": True,
                "allow_cross_hunk_staged": True,
            }
        },
        {
            "replace": {
                "before": '-               throw new Error("The all-effect chain must contain 79 optional processors between input trim and output utilities.");',
                "current": '+           throw new Error("The all-effect chain must contain 82 optional processors between input trim and output utilities.");',
                "selected": '+           throw new Error("The all-effect chain must contain 79 optional processors between input trim and output utilities.");',
                "hunk_header": "@@ -28491,3 +29891,4 @@ async function runBrowserSelfTest() {",
                "allow_intervening_changes": True,
                "allow_cross_hunk_staged": True,
            }
        },
        {"span": {"start": '+      if (new URLSearchParams(location.search).get("selftest") === "prime-bbd-delay") {', "line_count": 17}},
    ),
    "src/web/wasm_chain.cpp": (
        '+#include "tabletfx/effects/prime_bbd_delay.hpp"',
        {"span": {"start": "+        prime_bbd_delay_ = std::make_unique<tabletfx::PrimeBbdDelay>(", "line_count": 2}},
        "+    bool prime_bbd_delay_enabled_ = false;",
        {
            "line": {
                "operation": "+        if (index == 147U) {",
                "hunk_context": "public:",
                "expected_count": 2,
            }
        },
        {"span": {"start": "+            if (!prime_bbd_delay_) return false;", "line_count": 7}},
        {"span": {"start": "+            if (prime_bbd_delay_ && prime_bbd_delay_enabled_) {", "line_count": 6}},
        "+        if (prime_bbd_delay_) prime_bbd_delay_->reset();",
        "+        if (prime_bbd_delay_) bytes += prime_bbd_delay_->memory_bytes();",
        {"span": {"start": "+        if (index == 147U && prime_bbd_delay_) {", "line_count": 6}},
        "+        case 147U: return prime_bbd_delay_ != nullptr && prime_bbd_delay_enabled_;",
        {"span": {"start": "+    void configure_prime_bbd_delay(const float* values) noexcept {", "line_count": 12}},
        "+    std::unique_ptr<tabletfx::PrimeBbdDelay> prime_bbd_delay_;",
        {"span": {"start": "+TABLETFX_WASM_EXPORT void tf_chain_set_prime_bbd_delay(", "line_count": 8}},
    ),
    "scripts/web.py": (
        '+        "_tf_chain_set_prime_bbd_delay",',
        '+        str(ROOT / "src" / "effects" / "prime_bbd_delay.cpp"),',
        '+                  prime_bbd_delay_only: bool = False,',
        {"span": {"start": "+        if prime_bbd_delay_only and prerecorded_guitar_source is None:", "line_count": 4}},
        '+            url = base_url + "/web/index.html?selftest=prime-bbd-delay"',
        '+        "test-prime-bbd-delay",',
        '+    elif action == "test-prime-bbd-delay":',
        '+        browser_test(prime_bbd_delay_only=True)',
    ),
}
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["prime-bbd-delay"] = {
    # In the filtered index this guard becomes a four-line hunk; the original
    # mixed-file hunk header is unstable after earlier BBD-only inserts are removed.
    "web/app.js": (
        *(
            operation
            for operation in PARTIAL_CHECKPOINT_LINE_SELECTORS["prime-bbd-delay"]["web/app.js"]
            if not (
                isinstance(operation, dict)
                and "replace" in operation
                and "expectedEffectIds" in operation["replace"].get("current", "")
            )
        ),
        {"span": {
            "start": '-    const expectedEffectIds = Array.from({ length: 135 }, (_, index) => index);',
            "line_count": 4,
        }},
    ),
    "scripts/web.py": (
        '+        "_tf_chain_set_prime_bbd_delay",',
        '+        str(ROOT / "src" / "effects" / "prime_bbd_delay.cpp"),',
        '+                  prime_bbd_delay_only: bool = False,',
        {"span": {"start": "+        if prime_bbd_delay_only and prerecorded_guitar_source is None:", "line_count": 4}},
        '+            url = base_url + "/web/index.html?selftest=prime-bbd-delay"',
        '+        "test-prime-bbd-delay",',
        '+    elif action == "test-prime-bbd-delay":',
        '+        browser_test(prime_bbd_delay_only=True)',
    ),
    "src/web/wasm_chain.cpp": (
        '+#include "tabletfx/effects/prime_bbd_delay.hpp"',
        {"span": {"start": "+        prime_bbd_delay_ = std::make_unique<tabletfx::PrimeBbdDelay>(", "line_count": 2}},
        "+    bool prime_bbd_delay_enabled_ = false;",
        {
            "line": {
                "operation": "+        if (index == 147U) {",
                "hunk_context": "public:",
                "expected_count": 2,
            }
        },
        {"span": {"start": "+            if (!prime_bbd_delay_) return false;", "line_count": 7}},
        {"span": {"start": "+            if (prime_bbd_delay_ && prime_bbd_delay_enabled_) {", "line_count": 6}},
        "+        if (prime_bbd_delay_) prime_bbd_delay_->reset();",
        "+        if (prime_bbd_delay_) bytes += prime_bbd_delay_->memory_bytes();",
        {"span": {"start": "+        if (index == 147U && prime_bbd_delay_) {", "line_count": 6}},
        "+        case 147U: return prime_bbd_delay_ != nullptr && prime_bbd_delay_enabled_;",
        {"span": {"start": "+    void configure_prime_bbd_delay(const float* values) noexcept {", "line_count": 12}},
        "+    std::unique_ptr<tabletfx::PrimeBbdDelay> prime_bbd_delay_;",
        {"span": {"start": "+TABLETFX_WASM_EXPORT void tf_chain_set_prime_bbd_delay(", "line_count": 8}},
    ),
}

# Keep the MBC publication limited to the current MBC hunks in mixed files.
# Dedicated MBC implementation files are governed by the publisher allowlist;
# every mixed file uses a hunk-local digest so unrelated pending work fails closed.
PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"] = {
    "EFFECTS_MATRIX.md": (
        {"range": {
            "hunk_header": "@@ -242 +255 @@ The current categorized browser picker has 116 entries, including Stereo Filter",
            "start_index": 0,
            "end_index": 2,
            "sha256": "d2379532c56c5004964635ffbec50c5de67f607850ce900112a1df66edf6eedb",
        }},
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {"range": {
            "hunk_header": "@@ -688 +699 @@ Latest integrated verification (2026-11-22) covers the 67-entry categorized brow",
            "start_index": 0,
            "end_index": 2,
            "sha256": "cc85c29e88c52fa7542deeede473ad16246e9fa4a58e40a5f30ae2530c1dedb8",
        }},
    ),
    "LATENCY_AND_QUALITY.md": (
        {"range": {
            "hunk_header": "@@ -777 +800 @@ Triple-Double Chorus has no fixed dry-path latency and owns 98,448 B at 48 kHz s",
            "start_index": 0,
            "end_index": 2,
            "sha256": "2c0415c9139addfc6c306dc88a6369943a2a898050f48c64bdf1156e27319510",
        }},
    ),
    "research-state.json": (
        {"range": {
            "hunk_header": "@@ -3224,2 +3288,2 @@",
            "start_index": 0,
            "end_index": 4,
            "sha256": "4b74bc7505e933d15a14903b7b74aa77da452ac7a90684448741d20d9647a001",
        }},
        {"range": {
            "hunk_header": "@@ -3228 +3292 @@",
            "start_index": 0,
            "end_index": 2,
            "sha256": "7b56ff789506f39fb60804e4a92b11799d79356ac5fed25a4bcb14dd7b3bae1a",
        }},
        {"range": {
            "hunk_header": "@@ -3230 +3294 @@",
            "start_index": 0,
            "end_index": 2,
            "sha256": "d9ab8a2395fb0dae39e9391f3d62d0b1fb327d012558b7c8d8c7d4f521b0ea18",
        }},
        {"range": {
            "hunk_header": "@@ -3232,0 +3297 @@",
            "start_index": 0,
            "end_index": 1,
            "sha256": "6866216c058b54435c98661a5ae0f1c562f655e9a303c7e55bc0486763bff73a",
        }},
    ),
    "src/web/wasm_chain.cpp": (
        {"range": {"hunk_header": "@@ -4333 +4418,5 @@ public:", "start_index": 0, "end_index": 6, "sha256": "aca55a70b64d55ccd4b69843514fdc03cfe0938603b360765a0306a17a517519"}},
        {"range": {"hunk_header": "@@ -4337,0 +4427,5 @@ public:", "start_index": 0, "end_index": 5, "sha256": "5eec550c7e286091258372394433ce6b85421d68d9d4f1116d04043150554ba4"}},
        {"range": {"hunk_header": "@@ -4340,0 +4435 @@ public:", "start_index": 0, "end_index": 1, "sha256": "fc5d1796876becd75d70407602700d0e8a929c70c4c3b5f3f8493234152cde15"}},
        {"range": {"hunk_header": "@@ -4364 +4459 @@ public:", "start_index": 0, "end_index": 2, "sha256": "79acf758d3c8ef072db08eb54191eb4ac4f6d52967d42e0124190721a671a55e"}},
        {"range": {"hunk_header": "@@ -6624,0 +6771,3 @@ TABLETFX_WASM_EXPORT void tf_chain_set_multiband_crossover(", "start_index": 0, "end_index": 4, "sha256": "6a94a0437d59f2dcc7e004f57ee5fea2c36c0c6bc37fd885ca4105a540078378"}},
        {"range": {"hunk_header": "@@ -6627 +6776,2 @@ TABLETFX_WASM_EXPORT void tf_chain_set_multiband_crossover(", "start_index": 0, "end_index": 3, "sha256": "3d6821c33f28403bb63a84670868c465e7678d16b50cbe94fde388b7005f54e5"}},
    ),
    "web/audio-worklet.js": (
        {"range": {
            "hunk_header": "@@ -788 +793 @@ class TabletFxProcessor extends AudioWorkletProcessor {",
            "start_index": 0,
            "end_index": 2,
            "sha256": "1fc589f68a9dde44f7ae90a0b8905966e7205965fc6d2704ff3a69c0bc3cf69e",
        }},
        {"range": {
            "hunk_header": "@@ -790 +795,2 @@ class TabletFxProcessor extends AudioWorkletProcessor {",
            "start_index": 0,
            "end_index": 3,
            "sha256": "6ade67b29c780dd08f55e36365a8be08843b8ab9a0d37654595845bbc5978715",
        }},
    ),
    "web/app.js": (
        {"range": {"hunk_header": "@@ -2777 +3076,6 @@ async function runMultibandCompressorBrowserSmokeTest(reference, captureView, ca", "start_index": 0, "end_index": 7, "sha256": "959fefaf7d51442f86b08c77229ab08a4dcee8b0666d2b71df3caf435e441713"}},
        {"range": {"hunk_header": "@@ -2883,0 +3188,47 @@ async function runMultibandCompressorBrowserSmokeTest(reference, captureView, ca", "start_index": 0, "end_index": 47, "sha256": "0bb7433e035fd4fb8db4ca944a95073eb01566929d5bba18c0eadc8fb2f8d1e6"}},
        "+    blockLevelPlusSixRmsRatio: plusSix.rms / centerMetrics.rms,",
        "+    balanceValues: { right: rightBalanceValue, left: leftBalanceValue },",
        "+    bypassModes: { thruRms: thruBypass.rms, muteRms: muteBypass.rms },",
        {"range": {"hunk_header": "@@ -4566,0 +5219,5 @@ const multibandAutoAttackRelease = document.querySelector(\"#multiband-auto-attac", "start_index": 0, "end_index": 5, "sha256": "c16a74ec7dad640342cc330f16f16066d1f31009a4c0607ec4130974aa134aef"}},
        {"range": {"hunk_header": "@@ -7787,0 +8456,3 @@ for (const control of [", "start_index": 0, "end_index": 3, "sha256": "eaf8471c290f21fa332f56c0bb6687493f5983ca5881f0f12a6395a5233e0ca7"}},
        {"range": {"hunk_header": "@@ -11007,0 +11759,6 @@ function updateMultibandCompressor() {", "start_index": 0, "end_index": 6, "sha256": "5515a86218ba577fa33d47938e41002caf0677828415518b90b489010d6fa02f"}},
        {"range": {"hunk_header": "@@ -27408,0 +28959,3 @@ async function runBrowserSelfTest() {", "start_index": 0, "end_index": 3, "sha256": "0449e02e679ec8582d7e74714918b4adefac20f849e423b4e620d5bdbb1acc46"}},
        {"range": {"hunk_header": "@@ -27421,0 +28975,6 @@ async function runBrowserSelfTest() {", "start_index": 0, "end_index": 6, "sha256": "8233622b4de5dcbfe22c9adf7fe38f4fabdfa64715aa7808db525c4d603aa75c"}},
    ),
    "web/index.html": (
        '+        <p class="hint">The guide also lists block-level Level, Balance, and Bypass Mode, without numeric ranges, defaults, or bypass choices. The controls below are project-authored. Fractal calls the band control “Knee Type”; its choice list and scope are unresolved here, so the numeric Knee Width is explicitly project-only and is not presented as the same setting.</p>',
        '-            <label class="mix-control" for="multiband-low-knee"><span>Knee</span><output id="multiband-low-knee-value" for="multiband-low-knee">6 dB</output><input id="multiband-low-knee" type="range" min="0" max="18" step="0.1" value="6"></label>',
        '+            <label class="mix-control" for="multiband-low-knee"><span>Knee Width · project-only</span><output id="multiband-low-knee-value" for="multiband-low-knee">6 dB</output><input id="multiband-low-knee" type="range" min="0" max="18" step="0.1" value="6"></label>',
        '-            <label class="mix-control" for="multiband-mid-knee"><span>Knee</span><output id="multiband-mid-knee-value" for="multiband-mid-knee">6 dB</output><input id="multiband-mid-knee" type="range" min="0" max="18" step="0.1" value="6"></label>',
        '+            <label class="mix-control" for="multiband-mid-knee"><span>Knee Width · project-only</span><output id="multiband-mid-knee-value" for="multiband-mid-knee">6 dB</output><input id="multiband-mid-knee" type="range" min="0" max="18" step="0.1" value="6"></label>',
        '-            <label class="mix-control" for="multiband-high-knee"><span>Knee</span><output id="multiband-high-knee-value" for="multiband-high-knee">6 dB</output><input id="multiband-high-knee" type="range" min="0" max="18" step="0.1" value="6"></label>',
        '+            <label class="mix-control" for="multiband-high-knee"><span>Knee Width · project-only</span><output id="multiband-high-knee-value" for="multiband-high-knee">6 dB</output><input id="multiband-high-knee" type="range" min="0" max="18" step="0.1" value="6"></label>',
        '+          <label class="mix-control" for="multiband-output-level"><span>Block output level · project −24…+12 dB</span><output id="multiband-output-level-value" for="multiband-output-level">0 dB</output><input id="multiband-output-level" type="range" min="-24" max="12" step="0.1" value="0"></label>',
        '+          <label class="mix-control" for="multiband-balance"><span>Block balance · project L100…R100</span><output id="multiband-balance-value" for="multiband-balance">Center</output><input id="multiband-balance" type="range" min="-100" max="100" step="1" value="0"></label>',
        '+          <label class="mix-control" for="multiband-bypass-mode"><span>Bypass Mode · project choices</span><select id="multiband-bypass-mode"><option value="0" selected>Thru</option><option value="1">Mute</option></select></label>',
    ),
}

STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"] = {
    "web/index.html": (
        {"range": {"hunk_header": "@@ -559,0 +560 @@",
                    "start_index": 0, "end_index": 1,
                    "sha256": "b0b895fa1defa7fcb8fab4a4a1c5e84842a5780ff1187c8741a9a3358b86242d"}},
        {"range": {"hunk_header": "@@ -568 +569 @@",
                    "start_index": 0, "end_index": 2,
                    "sha256": "4ba8594b44085ca0750a33429e61ef46461ca4138cf2a1463ca6bb12184ac9a7"}},
        {"range": {"hunk_header": "@@ -578 +579 @@",
                    "start_index": 0, "end_index": 2,
                    "sha256": "02b84d393b54fb15fd78cf2c810f9fae809adb7fe7b85cb2bcf71e15963bcd40"}},
        {"range": {"hunk_header": "@@ -588 +589 @@",
                    "start_index": 0, "end_index": 2,
                    "sha256": "ff4035b80a6073e6cde14f3eaefac0cfb4272679c3a5e9bd9a40b98797ecdb86"}},
    ),
    "web/app.js": (
        {"range": {"hunk_header": "@@ -541 +541 @@ const DEFAULT_PARAMETERS = {",
                    "start_index": 0, "end_index": 2,
                    "sha256": "56eda4d93143a0343ec1bdcb25e09b03356a6602aadfb9f1c74905f9fd626e6c"}},
        {"span": {"hunk_header": "@@ -2643,0 +2644,136 @@ async function runCrystalEchoesBrowserSmokeTest(reference, captureView, captureB",
                   "start": "+async function runMultibandCompressorBrowserSmokeTest(reference, captureView, captureBuffer) {",
                   "line_count": 136}},
        {"range": {"hunk_header": "@@ -3813,0 +3950 @@ const multibandSlope = document.querySelector(\"#multiband-crossover-slope\");",
                    "start_index": 0, "end_index": 1,
                    "sha256": "e798b64d259fe8a570d138f3e6b06a523a84679ea7142c9ed72e0b7ba77b9720"}},
        {"range": {"hunk_header": "@@ -7033,0 +7171 @@ for (const control of [",
                    "start_index": 0, "end_index": 1,
                    "sha256": "4c24c3c97576a219fc69f94ca8a39fc4cae5380a9ba003abc5f1aa3f0b581d85"}},
        {"range": {"hunk_header": "@@ -10233,0 +10372 @@ function updateMultibandCompressor() {",
                    "start_index": 0, "end_index": 1,
                    "sha256": "113bc600a218d8ad0aadd86349b2d1c756203a185b08c2e5f06832c5189e750d"}},
        "+    const multibandCompressorFocusedOnly =",
        '+      new URLSearchParams(location.search).get("selftest") === "multiband-compressor";',
        "-    if (!focusedEffectOnly && (EFFECT_NAMES.length !== 135 || effectRows.length !== 135 ||",
        "+    if (!focusedEffectOnly && !multibandCompressorFocusedOnly && (EFFECT_NAMES.length !== 135 || effectRows.length !== 135 ||",
        {"range": {"hunk_header": "@@ -26468 +26609 @@ async function runBrowserSelfTest() {",
                    "start_index": 0, "end_index": 2,
                    "sha256": "ba7cc232eac3d8f8ec7f522acb7f6817dcf29f9489771338e65aa274d1f61f89"}},
        {"range": {"hunk_header": "@@ -26599,0 +26741 @@ async function runBrowserSelfTest() {",
                    "start_index": 0, "end_index": 1,
                    "sha256": "764cfb1bc0a329326fc85c369b5d20f7c5232a07be531d32cd99c86461deaf6d"}},
        {"range": {"hunk_header": "@@ -26619,2 +26761,4 @@ async function runBrowserSelfTest() {",
                    "start_index": 0, "end_index": 6,
                    "sha256": "ef53e0e9c7403afcf7123e6dac76564813832fcf2e64b8d8667c2c77f8e35e04"}},
        {"range": {"hunk_header": "@@ -27867,0 +28012,10 @@ async function runBrowserSelfTest() {",
                    "start_index": 0, "end_index": 10,
                    "sha256": "34bd839e62406084fdfb6b110dd43753a4bbcf29d3f9945bb9ef437c5b8e6bba"}},
    ),
}

PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-resonator-effect"] = {
    "CMakeLists.txt": (
        "+    src/effects/resonator.cpp",
        "+add_executable(tabletfx_resonator_bench apps/resonator_bench.cpp)",
        "+target_link_libraries(tabletfx_resonator_bench PRIVATE tabletfx_core)",
        "+    add_executable(tabletfx_resonator_tests tests/test_resonator.cpp)",
        "+    target_link_libraries(tabletfx_resonator_tests PRIVATE tabletfx_core)",
        "+    add_test(NAME tabletfx_resonator_tests COMMAND tabletfx_resonator_tests)",
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {
            "span": {
                "start": "+## Fractal FM9-family Resonator block (2026-11-27)",
                "line_count": 6,
            }
        },
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {
            "span": {
                "start": "+## Fractal FM9-family Resonator (2026-11-27)",
                "end": "+- [ ] Confirm the target device/installed firmware and measure sustained CPU on the intended runtime; v12.0 lists Original/Turbo but does not name Mark II Turbo.",
                "expected_line_count": 11,
            }
        },
    ),
    "LATENCY_AND_QUALITY.md": (
        {
            "span": {
                "start": "+## Fractal FM9-family Resonator processor-call benchmark (2026-11-27)",
                "line_count": 5,
            }
        },
    ),
    "include/tabletfx/effects.hpp": (
        '+#include "tabletfx/effects/resonator.hpp"',
    ),
    "src/web/wasm_chain.cpp": (
        '+#include "tabletfx/effects/resonator.hpp"',
        {
            "span": {
                "start": "+          resonator_(std::make_unique<tabletfx::Resonator>(",
                "line_count": 2,
            }
        },
        {"replace": {
            "before": "-        return effects_.size() + 27;",
            "current": "+    return effects_.size() + 33;",
            "selected": "+    return effects_.size() + 28;",
            "hunk_header": "@@ -460 +474,3 @@ public:",
            "allow_intervening_added_lines": True,
            "allow_cross_hunk_staged": True,
        }},
        {
            "span": {
                "hunk_headers": [
                    "@@ -621,0 +638,64 @@ public:",
                    "@@ -621,0 +625,4 @@ public:",
                ],
                "start": "+        if (index == 122U) {",
                "line_count": 4,
            }
        },
        {
            "span": {
                "hunk_headers": [
                    "@@ -979,0 +1060,39 @@ public:",
                    "@@ -979,0 +987,9 @@ public:",
                ],
                "start": "+        if (index == 122U) {",
                "line_count": 9,
            }
        },
        "+        resonator_->reset();",
        {
            "span": {
                "start": "+    void configure_resonator(const float* values,",
                "line_count": 48,
            }
        },
        "+        bytes += resonator_->memory_bytes();",
        {
            "span": {
                "hunk_headers": [
                    "@@ -4278,0 +4573,32 @@ public:",
                    "@@ -4278,0 +4345,6 @@ public:",
                ],
                "start": "+        if (index == 122U) {",
                "line_count": 6,
            }
        },
        "+        case 122U: return resonator_enabled_;",
        "+    std::unique_ptr<tabletfx::Resonator> resonator_;",
        "+    bool resonator_enabled_ = false;",
        {
            "span": {
                "start": "+TABLETFX_WASM_EXPORT void tf_chain_set_resonator(",
                "line_count": 6,
            }
        },
    ),
    "web/app.js": (
        '+  "Fractal Resonator · project-authored, not a pitch-tracked synth",',
        {
            "span": {
                "start": "+  // Serialized as the ResonatorParameters fields in the stable worklet ABI order.",
                "end": "+  ],",
                "end_after_start": True,
                "expected_line_count": 10,
            }
        },
        {
            "span": {
                "start": "+const resonatorControls = Array.from(",
                "end": "+);",
                "end_after_start": True,
                "expected_line_count": 6,
            }
        },
        {
            "span": {
                "start": "+function updateResonator() {",
                "end": "+}",
                "end_after_start": True,
                "expected_line_count": 26,
            }
        },
        {
            "span": {
                "start": "+for (const control of resonatorControls) {",
                "end": "+}",
                "end_after_start": True,
                "expected_line_count": 4,
            }
        },
        "+let browserSmokeBarrierSequence = 0;",
        {
            "span": {
                "start": "+function waitForBrowserSmokeWorkletBarrier(expectedActive) {",
                "end": "+}",
                "end_after_start": True,
                "expected_line_count": 28,
            }
        },
        {
            "span": {
                "start": "+async function stopBrowserSmokePlaybackAndWait() {",
                "end": "+}",
                "end_after_start": True,
                "expected_line_count": 4,
            }
        },
        {
            "line": {
                "operation": "+    await stopBrowserSmokePlaybackAndWait();",
                "hunk_context": "async function runMercatorDistortionBrowserSmokeTest",
                "expected_count": 1,
            }
        },
        {
            "line": {
                "operation": "+      await stopBrowserSmokePlaybackAndWait();",
                "hunk_context": "async function runMercatorDistortionBrowserSmokeTest",
                "expected_count": 1,
            }
        },
        "-    const expectedEffectIds = Array.from({ length: 117 }, (_, index) => index);",
        {
            "replace": {
                "current": "+    const expectedEffectIds = Array.from({ length: 127 }, (_, index) => index);",
                "selected": "+    const expectedEffectIds = Array.from({ length: 123 }, (_, index) => index);",
            }
        },
        "-    if (EFFECT_NAMES.length !== 117 || effectRows.length !== 117 ||",
        {
            "replace": {
                "current": "+    if (EFFECT_NAMES.length !== 127 || effectRows.length !== 127 ||",
                "selected": "+    if (EFFECT_NAMES.length !== 123 || effectRows.length !== 123 ||",
            }
        },
        {
            "span": {
                "start": '+                  !EFFECT_NAMES[122]?.startsWith("Fractal Resonator · project-authored, not a pitch-tracked synth") ||',
                "end": '+                  DEFAULT_PARAMETERS.resonator.join(",") !== "0,0,1,110,164.81,220,329.63,110,0.55,0.55,0.55,0.55,2,2,2,2,0.4,0.4,0.4,0.4,-0.75,-0.25,0.25,0.75,1,1,1,1,0,0.8,1,1,1,0.35,0,0,0,0,0" ||',
                "expected_line_count": 4,
            }
        },
        "-                  initialEffectState[118] || initialEffectState[119] ||",
        "+                   initialEffectState[118] || initialEffectState[119] || initialEffectState[120] ||",
        {
            "replace": {
                "current": "+                      initialEffectState[121] || initialEffectState[122] || initialEffectState[123] ||",
                "selected": "+                      initialEffectState[121] || initialEffectState[122] ||",
            }
        },
        {
            "replace": {
                "before": '-                   throw new Error(`The effect picker must list 122 ordered, categorized effects (IDs 0–121), including Fractal Diatonic Harmony, 3D Chorus, Surround Delay, Memory Delay, both Tone Master halls, and Pitch Ring Mod; existing effect IDs and optional-disabled defaults must stay stable. names=${EFFECT_NAMES.length}, rows=${effectRows.length}, ids=${effectIds.length}/${effectIds.at(-1)}, memory=${effectMemory.length}/${effectMemory[121]}, row121=${effectRows[121]?.dataset.category}/${effectRows[121]?.querySelector(".effect-category-tag")?.textContent}, enabled=${initialEffectState[121]}, audio=${audioStatus.textContent}/${audioStatus.dataset.state}.`);',
                "current": '+                     throw new Error(`The effect picker must list 126 ordered, categorized effects (IDs 0–125), including Fractal Diatonic Harmony, 3D Chorus, Surround Delay, both Tone Master halls, Pitch Ring Mod, Fractal Resonator, Studio Pan Delay, Essex Vibe, and Euclidean Delay; existing effect IDs and optional-disabled defaults must stay stable. names=${EFFECT_NAMES.length}, rows=${effectRows.length}, ids=${effectIds.length}/${effectIds.at(-1)}, memory=${effectMemory.length}/${effectMemory[125]}, row125=${effectRows[125]?.dataset.category}/${effectRows[125]?.querySelector(".effect-category-tag")?.textContent}, enabled=${initialEffectState[125]}, audio=${audioStatus.textContent}/${audioStatus.dataset.state}.`);',
                "selected": '+                     throw new Error(`The effect picker must list 123 ordered, categorized effects (IDs 0–122), including Fractal Diatonic Harmony, 3D Chorus, Surround Delay, Memory Delay, both Tone Master halls, Pitch Ring Mod, and Fractal Resonator; existing effect IDs and optional-disabled defaults must stay stable. names=${EFFECT_NAMES.length}, rows=${effectRows.length}, ids=${effectIds.length}/${effectIds.at(-1)}, memory=${effectMemory.length}/${effectMemory[122]}, row122=${effectRows[122]?.dataset.category}/${effectRows[122]?.querySelector(".effect-category-tag")?.textContent}, enabled=${initialEffectState[122]}, audio=${audioStatus.textContent}/${audioStatus.dataset.state}.`);',
            }
        },
        "+    // Fractal Resonator has a focused local guitar Play smoke and no offline CLI stage.",
        "+    parityEnabled[122] = false;",
        {
            "span": {
                "start": '+        if (new URLSearchParams(location.search).get("selftest") === "fractal-resonator") {',
                "end": "+        }",
                "end_after_start": True,
                "expected_line_count": 18,
            }
        },
        {
            "span": {
                "start": '+      testResult.textContent = "Checking Fractal Resonator with local guitar playback…";',
                "end": "+      );",
                "end_after_start": True,
                "expected_line_count": 4,
            }
        },
        "+      resonator: resonatorSmoke,",
    ),
}


PARTIAL_CHECKPOINT_LINE_SELECTORS["fender-studio-delay-pan"] = {
    "CMakeLists.txt": (
        "+    src/effects/studio_pan_delay.cpp",
        "+add_executable(tabletfx_studio_pan_delay_bench apps/studio_pan_delay_bench.cpp)",
        "+target_link_libraries(tabletfx_studio_pan_delay_bench PRIVATE tabletfx_core)",
        "+    add_executable(tabletfx_studio_pan_delay_tests tests/test_studio_pan_delay.cpp)",
        "+    target_link_libraries(tabletfx_studio_pan_delay_tests PRIVATE tabletfx_core)",
        "+    add_test(NAME tabletfx_studio_pan_delay_tests COMMAND tabletfx_studio_pan_delay_tests)",
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {
            "span": {
                "start": "+## Fender Tone Master Pro Studio Delay pan modes (2026-11-28)",
                "line_count": 7,
            }
        },
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        '+- [x] **Fender Tone Master Pro — Studio Pan Delay project-authored block (picker ID 123).** Verified Model Guide v1.1.100 / Rev. A p. 50 and firmware history: Studio Delay names Time, Tap Division, Feedback, Mix, Low/High Cut, Mod Rate/Depth/Mode, Pan Rate/Depth/Mode, and Spillover; v1.6.34 documents Time 30–2,000 ms, and current listed v1.8.87 notes contain no Studio Delay change. Project fixed-time stereo repeats with Sine/Triangle/Envelope pan modes; native tests, local-guitar browser/WASM Play/reset, full browser/native comparison, Windows MinGW cross-build, and benchmark pass. No Fender settings/DSP/sound parity; Android/Windows runtime and physical listening remain manual.',
    ),
    "EFFECTS_MATRIX.md": (
        {
            "span": {
                "hunk_header": "@@ -393,0 +394 @@ The November 2026 Blocks Guide lists Phaser for the shared Global Mix offset up",
                "start": "+| `studio-pan-delay` | Project-authored fixed-time stereo delay with panned repeats. Project controls: Time 30–2,000 ms (350), Feedback 0–0.9 (0.25), Mix 0–100% (25), Pan Rate 0.05–20 Hz (0.5), Pan Depth 0–100% (75), and Sine/Triangle/Envelope mode. Tone Master Pro Model Guide v1.1.100 / Rev. A p. 50 documents Time, Tap Division, Feedback, Mix, Low/High Cut, Mod Rate/Depth/Mode, Pan Rate/Depth/Mode, and Spillover; firmware v1.6.34 gives Time 30–2,000 ms. Later v1.8.87 notes (2026-11-23) list no Studio Delay changes. Other project ranges/defaults and Envelope behavior are project choices; no Fender settings/DSP/sound parity is claimed. | Stereo; two-second delay ring allocated only at activation. Native memory 768,288 B; WASM reports 208 B disabled/unprepared and 768,224 B active, including the 768,016 B ring. Zero fixed algorithmic latency; wet repeats use the Time setting. `process()` allocates nothing. | `make test` passed 13 fixture checks and 129/129 CTests. Full `make web-test` passed browser/WASM Play on local stereo prerecorded Guitar-TECHS DI, deterministic reset replay (zero RMS difference), wet/dry RMS difference 0.227378, and browser/native comparison; active state 768,224 B in a fixed 100,663,296 B WASM heap. `make windows-cross-build` passed the MinGW core/offline renderer, not Windows UI/runtime. Ryzen 9 5950X Release, 48 kHz stereo/128 frames (2.6667 ms), 0/20,000 deadline misses: Sine p50/p95/p99/p99.9/max 0.0979/0.1223/0.1526/0.3761/2.5156%; Triangle 0.0979/0.0990/0.1511/0.3296/0.7181%; Envelope 0.0979/0.0990/0.1005/0.3068/0.4448%. These desktop measurements do not predict target-device timing. |",
                "line_count": 1,
            }
        },
    ),
    "LATENCY_AND_QUALITY.md": (
        {
            "span": {
                "start": "+## Fender Tone Master Pro Studio Pan Delay — 2026-11-28",
                "line_count": 13,
            }
        },
    ),
    "include/tabletfx/effects.hpp": (
        '+#include "tabletfx/effects/studio_pan_delay.hpp"',
    ),
    "scripts/publish_checkpoint.py": (
        {
            "span": {
                "hunk_headers": [
                    "@@ -2350,3 +2374,3 @@ FENDER_STUDIO_DELAY_PAN_CHECKPOINT_PATHS = (",
                    "@@ -2350,3 +2350,3 @@ FENDER_STUDIO_DELAY_PAN_CHECKPOINT_PATHS = (",
                ],
                "start": '-    "apps/stereo_panner_bench.cpp",',
                "line_count": 6,
            }
        },
        {
            "span": {
                "hunk_headers": [
                    "@@ -2354 +2378,2 @@ FENDER_STUDIO_DELAY_PAN_CHECKPOINT_PATHS = (",
                    "@@ -2354 +2354,2 @@ FENDER_STUDIO_DELAY_PAN_CHECKPOINT_PATHS = (",
                ],
                "start": '-    "scripts/run_cmake.py",',
                "line_count": 3,
            }
        },
        {
            "span": {
                "hunk_headers": [
                    "@@ -2356,2 +2381,3 @@ FENDER_STUDIO_DELAY_PAN_CHECKPOINT_PATHS = (",
                    "@@ -2356,2 +2357,3 @@ FENDER_STUDIO_DELAY_PAN_CHECKPOINT_PATHS = (",
                ],
                "start": '-    "src/effects/stereo_panner.cpp",',
                "line_count": 5,
            }
        },
        {
            "span": {
                "hunk_headers": [
                    "@@ -2358,0 +2385 @@ FENDER_STUDIO_DELAY_PAN_CHECKPOINT_PATHS = (",
                    "@@ -2358,0 +2361 @@ FENDER_STUDIO_DELAY_PAN_CHECKPOINT_PATHS = (",
                ],
                "start": '+    "web/audio-worklet.js",',
                "line_count": 1,
            }
        },
    ),
    "scripts/web.py": (
        '+        str(ROOT / "src" / "effects" / "studio_pan_delay.cpp"),',
    ),
    "src/web/wasm_chain.cpp": (
        '+#include "tabletfx/effects/studio_pan_delay.hpp"',
        '-              static_cast<std::uint16_t>(channels))) {',
        '+              static_cast<std::uint16_t>(channels))),',
        '+          studio_pan_delay_(std::make_unique<tabletfx::StudioPanDelay>(',
        '+              static_cast<float>(sample_rate),',
        {
            "replace": {
                "current": "+              tabletfx::StudioPanDelayParameters{.bypass = true})),",
                "selected": "+              tabletfx::StudioPanDelayParameters{.bypass = true})) {",
            }
        },
        "-    return effects_.size() + 28;",
        {
            "replace": {
                "current": "+    return effects_.size() + 33;",
                "selected": "+    return effects_.size() + 29;",
            }
        },
        {
            "span": {
                "hunk_headers": [
                    "@@ -628,0 +642,63 @@ public:",
                    "@@ -628,0 +633,6 @@ public:",
                ],
                "start": "+        if (index == 123U) {",
                "line_count": 6,
            }
        },
        {
            "span": {
                "hunk_headers": [
                    "@@ -995,0 +1072,33 @@ public:",
                    "@@ -995,0 +1006,5 @@ public:",
                ],
                "start": "+        if (index == 123U) {",
                "line_count": 5,
            }
        },
        "+        studio_pan_delay_->reset();",
        {
            "span": {
                "hunk_headers": [
                    "@@ -3933,0 +4078,111 @@ public:",
                    "@@ -3933,0 +3950,15 @@ public:",
                ],
                "start": "+    void configure_studio_pan_delay(float delay_time_ms, float feedback,",
                "line_count": 15,
            }
        },
        "+        bytes += studio_pan_delay_->memory_bytes();",
        {
            "span": {
                "hunk_headers": [
                    "@@ -4350,0 +4609,26 @@ public:",
                    "@@ -4350,0 +4383,6 @@ public:",
                ],
                "start": "+        if (index == 123U) {",
                "line_count": 6,
            }
        },
        "+        case 123U: return studio_pan_delay_enabled_;",
        "+    std::unique_ptr<tabletfx::StudioPanDelay> studio_pan_delay_;",
        "+    bool studio_pan_delay_enabled_ = false;",
        {
            "span": {
                "hunk_headers": [
                    "@@ -6386,0 +6715,39 @@ TABLETFX_WASM_EXPORT void tf_chain_set_resonator(",
                    "@@ -6386,0 +6428,8 @@ TABLETFX_WASM_EXPORT void tf_chain_set_resonator(",
                ],
                "start": "+TABLETFX_WASM_EXPORT void tf_chain_set_studio_pan_delay(",
                "line_count": 8,
            }
        },
    ),
    "web/audio-worklet.js": (
        '+EFFECTS.push("studio-pan-delay");',
        {
            "span": {
                "hunk_headers": [
                    "@@ -651,0 +679,10 @@ class TabletFxProcessor extends AudioWorkletProcessor {",
                    "@@ -651,0 +653,3 @@ class TabletFxProcessor extends AudioWorkletProcessor {",
                ],
                "start": "+      this.configureStudioPanDelay(",
                "line_count": 3,
            }
        },
        {
            "span": {
                "hunk_headers": [
                    "@@ -1288,0 +1336,32 @@ class TabletFxProcessor extends AudioWorkletProcessor {",
                    "@@ -1288,0 +1293,8 @@ class TabletFxProcessor extends AudioWorkletProcessor {",
                ],
                "start": "+  configureStudioPanDelay(values) {",
                "line_count": 8,
            }
        },
        {
            "span": {
                "hunk_headers": [
                    "@@ -1365,0 +1461,30 @@ class TabletFxProcessor extends AudioWorkletProcessor {",
                    "@@ -1365,0 +1378,10 @@ class TabletFxProcessor extends AudioWorkletProcessor {",
                ],
                "start": '+        } else if (index === EFFECTS.indexOf("studio-pan-delay")) {',
                "line_count": 10,
            }
        },
        '+    } else if (message.type === "studio-pan-delay" && this.ready) {',
        "+      this.configureStudioPanDelay(message.value);",
    ),
    "web/app.js": (
        '+  "Studio Pan Delay · project-authored",',
        '+  studioPanDelay: [350, 0.25, 0.25, 0.5, 0.75, 0],',
        {
            "span": {
                "hunk_headers": [
                    "@@ -2454,0 +2541,37 @@ const pitchRingModControls = [",
                    "@@ -2454,0 +2457,8 @@ const pitchRingModControls = [",
                ],
                "start": "+const studioPanDelayControls = [",
                "line_count": 8,
            }
        },
        {
            "span": {
                "hunk_headers": [
                    "@@ -8232,0 +8444,130 @@ function updatePitchRingMod() {",
                    "@@ -8232,0 +8243,27 @@ function updatePitchRingMod() {",
                ],
                "start": "+function updateStudioPanDelay() {",
                "line_count": 27,
            }
        },
        {
            "span": {
                "hunk_headers": [
                    "@@ -8490,0 +8837,20 @@ for (const control of pitchRingModControls) {",
                    "@@ -8490,0 +8528,4 @@ for (const control of pitchRingModControls) {",
                ],
                "start": "+for (const control of studioPanDelayControls) {",
                "line_count": 4,
            }
        },
        {
            "span": {
                "hunk_headers": [
                    "@@ -18526,11 +19485,9 @@ async function runPitchRingModBrowserSmokeTest(",
                    "@@ -18537,0 +18579,9 @@ async function runBrowserSelfTest() {",
                ],
                "start": "+async function runStudioPanDelayBrowserSmokeTest(",
                "line_count": 9,
            }
        },
        {
            "span": {
                "hunk_headers": [
                    "@@ -18538,2 +19495,4 @@ async function runBrowserSelfTest() {",
                    "@@ -18540,0 +18591,4 @@ async function runBrowserSelfTest() {",
                ],
                "start": "+    await processorReady;",
                "line_count": 4,
            }
        },
        {
            "span": {
                "hunk_headers": [
                    "@@ -18541,23 +19500,1068 @@ async function runBrowserSelfTest() {",
                    "@@ -18564,0 +18617,149 @@ async function runBrowserSelfTest() {",
                ],
                "start": "+    const row = document.querySelector(`[data-effect=\"${effectIndex}\"]`)?.closest(\".effect-row\");",
                "line_count": 147,
                "start_occurrence": 1,
                "expected_start_count": [1, 3],
            }
        },
        {
            "replace": {
                "before": "-        EFFECT_NAMES.length !== 122 || effectMemory.length !== EFFECT_NAMES.length ||",
                "current": "+        EFFECT_NAMES.length <= effectIndex || effectMemory.length !== EFFECT_NAMES.length ||",
                "selected": "+        EFFECT_NAMES.length <= effectIndex || effectMemory.length !== EFFECT_NAMES.length ||",
                "hunk_headers": [
                    "@@ -18425 +19384 @@ async function runPitchRingModBrowserSmokeTest(",
                    "@@ -18425 +18466 @@ async function runPitchRingModBrowserSmokeTest(",
                ],
                "allow_cross_hunk_staged": True,
            }
        },
        {
            "replace": {
                "before": "-      stopSource(false);",
                "current": "+      await stopBrowserSmokePlaybackAndWait();",
                "selected": "+      await stopBrowserSmokePlaybackAndWait();",
                "hunk_headers": [
                    "@@ -18468 +19427 @@ async function runPitchRingModBrowserSmokeTest(",
                    "@@ -18468 +18509 @@ async function runPitchRingModBrowserSmokeTest(",
                ],
                "allow_cross_hunk_staged": True,
            }
        },
        {
            "replace": {
                "before": "-    const expectedEffectIds = Array.from({ length: 123 }, (_, index) => index);",
                "current": "+    const expectedEffectIds = Array.from({ length: 127 }, (_, index) => index);",
                "selected": "+    const expectedEffectIds = Array.from({ length: 124 }, (_, index) => index);",
                "hunk_headers": [
                    "@@ -18541,23 +19500,1068 @@ async function runBrowserSelfTest() {",
                    "@@ -18564,0 +18617,149 @@ async function runBrowserSelfTest() {",
                ],
                "allow_intervening_changes": True,
                "allow_cross_hunk_staged": True,
            }
        },
        {
            "replace": {
                "before": "-    if (EFFECT_NAMES.length !== 123 || effectRows.length !== 123 ||",
                "current": "+    if (EFFECT_NAMES.length !== 127 || effectRows.length !== 127 ||",
                "selected": "+    if (EFFECT_NAMES.length !== 124 || effectRows.length !== 124 ||",
                "hunk_headers": [
                    "@@ -18541,23 +19500,1068 @@ async function runBrowserSelfTest() {",
                    "@@ -18564,0 +18617,149 @@ async function runBrowserSelfTest() {",
                ],
                "allow_intervening_changes": True,
                "allow_cross_hunk_staged": True,
            }
        },
        {
            "span": {
                "hunk_headers": [
                    "@@ -18680,0 +20685,9 @@ async function runBrowserSelfTest() {",
                    "@@ -18680,0 +18882,4 @@ async function runBrowserSelfTest() {",
                ],
                "start": '+                   !EFFECT_NAMES[123]?.startsWith("Studio Pan Delay · project-authored") ||',
                "line_count": 4,
            }
        },
        {
            "replace": {
                "before": '-                     throw new Error(`The effect picker must list 123 ordered, categorized effects (IDs 0–122), including Fractal Diatonic Harmony, 3D Chorus, Surround Delay, Memory Delay, both Tone Master halls, Pitch Ring Mod, and Fractal Resonator; existing effect IDs and optional-disabled defaults must stay stable. names=${EFFECT_NAMES.length}, rows=${effectRows.length}, ids=${effectIds.length}/${effectIds.at(-1)}, memory=${effectMemory.length}/${effectMemory[122]}, row122=${effectRows[122]?.dataset.category}/${effectRows[122]?.querySelector(".effect-category-tag")?.textContent}, enabled=${initialEffectState[122]}, audio=${audioStatus.textContent}/${audioStatus.dataset.state}.`);',
                "current": '+                     throw new Error(`The effect picker must list 126 ordered, categorized effects (IDs 0–125), including Fractal Diatonic Harmony, 3D Chorus, Surround Delay, both Tone Master halls, Pitch Ring Mod, Fractal Resonator, Studio Pan Delay, Essex Vibe, and Euclidean Delay; existing effect IDs and optional-disabled defaults must stay stable. names=${EFFECT_NAMES.length}, rows=${effectRows.length}, ids=${effectIds.length}/${effectIds.at(-1)}, memory=${effectMemory.length}/${effectMemory[125]}, row125=${effectRows[125]?.dataset.category}/${effectRows[125]?.querySelector(".effect-category-tag")?.textContent}, enabled=${initialEffectState[125]}, audio=${audioStatus.textContent}/${audioStatus.dataset.state}.`);',
                "selected": '+                     throw new Error(`The effect picker must list 124 ordered, categorized effects (IDs 0–123), including Fractal Diatonic Harmony, 3D Chorus, Surround Delay, both Tone Master halls, Pitch Ring Mod, Fractal Resonator, and Studio Pan Delay; existing effect IDs and optional-disabled defaults must stay stable. names=${EFFECT_NAMES.length}, rows=${effectRows.length}, ids=${effectIds.length}/${effectIds.at(-1)}, memory=${effectMemory.length}/${effectMemory[123]}, row123=${effectRows[123]?.dataset.category}/${effectRows[123]?.querySelector(".effect-category-tag")?.textContent}, enabled=${initialEffectState[123]}, audio=${audioStatus.textContent}/${audioStatus.dataset.state}.`);',
                "hunk_headers": [
                    "@@ -18722 +20744 @@ async function runBrowserSelfTest() {",
                    "@@ -18722 +18927 @@ async function runBrowserSelfTest() {",
                ],
                "allow_cross_hunk_staged": True,
            }
        },
        "+    parityEnabled[123] = false;",
        {
            "span": {
                "hunk_headers": [
                    "@@ -22168,0 +24443,12 @@ async function runBrowserSelfTest() {",
                    "@@ -22168,0 +22375,4 @@ async function runBrowserSelfTest() {",
                ],
                "start": '+      testResult.textContent = "Checking Studio Pan Delay with local guitar playback…";',
                "line_count": 4,
            }
        },
        '+      studioPanDelay: studioPanDelaySmoke,',
    ),
    "research-state.json": (
        {
            "span": {
                "hunk_headers": [
                    "@@ -37,0 +49,39 @@",
                    "@@ -37,0 +38,24 @@",
                ],
                "start": "+    {",
                "line_count": 24,
                "start_occurrence": 1,
                "expected_start_count": [1, 3],
            }
        },
        {
            "replace": {
                "before": "-    \"next_feature\": \"Audit the existing Multitap Delay at category Delay against the November 2026 Blocks Guide, then implement its documented Global Mix-eligible controls as a project-only feature where semantics are clear. Continue Phaser, Pitch, Plex Delay, Resonator, Reverb, Synth, and Ten-Tap Delay one at a time. Verify each model-specific Mix law and algorithm before implementing; do not infer Fractal settings or parity. Then continue exact-model HeadRush Prime, Melofty AXOM MAX, Fender Tone Master Pro, Line 6 Helix Stadium XL, and XRecer XR1 gaps. Do not add Prime Global EQ before independent output routes exist or XR1 FX loops before a real routing host exists.\",",
                "current": "+    \"next_feature\": \"After publishing the verified Studio Pan Delay ID 123 checkpoint, publish the already-integrated Essex Vibe ID 124, Helix Stadium Euclidean Delay ID 125, and Fender Cirrostratus Synthverb ID 126 in stable picker order, one tested checkpoint at a time. Do not start another picker entry until the current commit is on main.\",",
                "selected": "+    \"next_feature\": \"After this Studio Pan Delay ID 123 checkpoint reaches main, publish the local Essex Vibe at ID 124 as the next standalone checkpoint; continue stable picker order only after each commit is on main.\",",
                "hunk_header": "@@ -33,3 +44,3 @@",
                "allow_intervening_changes": True,
                "allow_cross_hunk_staged": True,
            }
        },
    ),
    "web/index.html": (
        '+        <label class="effect-row" data-category="delay"><input type="checkbox" data-effect="123"><span class="effect-number">124</span><span class="effect-name">Studio Pan Delay · project-authored</span><span class="effect-default">350 ms · 25% wet · 0.5 Hz pan · disabled by default</span><span class="effect-category-tag">Delay</span></label>',
        {
            "span": {
                "hunk_headers": [
                    "@@ -662,0 +675,53 @@",
                    "@@ -662,0 +664,12 @@",
                ],
                "start": '+      <div class="effect-parameter-group" aria-label="Studio Pan Delay controls">',
                "line_count": 12,
            }
        },
    ),
}


class LineSelectionError(ValueError):
    """Raised when an exact checkpoint line operation is missing or ambiguous."""


_HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(.*)$")


def hunk_header_matches(actual: str, expected: str | None) -> bool:
    """Match a diff hunk by stable context while tolerating coordinate drift."""
    if expected is None:
        return False
    actual_header = actual.rstrip("\n")
    expected_header = expected.rstrip("\n")
    if actual_header == expected_header:
        return True

    def context(header: str) -> str | None:
        if not header.startswith("@@"):
            return None
        pieces = header.split("@@", 2)
        if len(pieces) != 3:
            return None
        suffix = pieces[2].strip()
        return suffix or None

    actual_context = context(actual_header)
    expected_context = context(expected_header)
    return actual_context is not None and actual_context == expected_context


def select_exact_line_operations(
    diff: str, operations: tuple[LineSelectorOperation, ...]
) -> str:
    """Select exact +/- lines and bounded marker-to-marker spans.

    A string operation is the complete diff line, including ``+`` or ``-``.
    A marker span is ``{"span": {"start": "+...", "end": "+..."}}``;
    both markers must occur exactly once in one zero-context hunk. A span can
    instead use ``line_count`` to select a fixed number of diff operations
    beginning with its unique start marker. A bounded span can also name an
    exact ``hunk_header`` or stable ``hunk_context`` prefix and a 1-based
    ``end_occurrence`` for a repeated closing line. Every selected line must be an added/deleted operation;
    ``end_exclusive`` may leave the end marker out of the selected range. An
    optional ``expected_line_count`` makes marker boundaries fail closed if
    the block changes. Missing, ambiguous, overlapping, or stale selectors
    fail closed.
    """
    if not operations:
        raise LineSelectionError("line selector has no operations")
    exact_operations = tuple(operation for operation in operations if isinstance(operation, str))
    replacements = tuple(
        operation["replace"] for operation in operations
        if isinstance(operation, dict) and "replace" in operation
    )
    scoped_lines = tuple(
        operation["line"] for operation in operations
        if isinstance(operation, dict) and "line" in operation
    )
    spans = tuple(
        operation["span"] for operation in operations
        if isinstance(operation, dict) and "span" in operation
    )
    ranges = tuple(
        operation["range"] for operation in operations
        if isinstance(operation, dict) and "range" in operation
    )
    if (
        len(exact_operations) + len(spans) + len(ranges) + len(replacements)
        + len(scoped_lines) != len(operations)
    ):
        raise LineSelectionError("unsupported selector operation")
    if any(not operation.startswith(("+", "-")) or operation.startswith(("+++", "---"))
           for operation in exact_operations):
        raise LineSelectionError("operations must be complete added/deleted diff lines")
    for span in spans:
        if not isinstance(span, dict):
            raise LineSelectionError("span selector must be an object")
        start_marker = span.get("start")
        start_prefix = span.get("start_prefix")
        if (
            (start_marker is None) == (start_prefix is None)
            or not isinstance(start_marker if start_prefix is None else start_prefix, str)
            or not (start_marker if start_prefix is None else start_prefix).startswith(("+", "-"))
        ):
            raise LineSelectionError("span selectors require exactly one added/deleted start marker or prefix")
        start_occurrence = span.get("start_occurrence", 1)
        expected_start_count = span.get("expected_start_count")
        if not isinstance(start_occurrence, int) or start_occurrence < 1:
            raise LineSelectionError("span start_occurrence must be a positive integer")
        valid_start_counts = (
            expected_start_count if isinstance(expected_start_count, (list, tuple))
            else (expected_start_count,)
        )
        if expected_start_count is not None and (
            not valid_start_counts
            or any(not isinstance(count, int) or count < 1 for count in valid_start_counts)
            or len(set(valid_start_counts)) != len(valid_start_counts)
        ):
            raise LineSelectionError("span expected_start_count must be a positive integer")
        if (
            "start_occurrence" in span or expected_start_count is not None
        ) and span.get("hunk_header") is None and span.get("hunk_headers") is None:
            raise LineSelectionError("repeated span starts require an exact hunk scope")
        line_count = span.get("line_count")
        line_count_by_header = span.get("line_count_by_header")
        has_header_line_count = line_count_by_header is not None
        if has_header_line_count and (
            not isinstance(line_count_by_header, dict)
            or not line_count_by_header
            or span.get("hunk_headers") is None
            or set(line_count_by_header) != set(span.get("hunk_headers", ()))
            or any(
                not isinstance(header, str)
                or not isinstance(count, int)
                or count < 1
                for header, count in line_count_by_header.items()
            )
        ):
            raise LineSelectionError(
                "span line_count_by_header must match its exact hunk_headers"
            )
        if line_count is not None and has_header_line_count:
            raise LineSelectionError(
                "span cannot combine line_count with line_count_by_header"
            )
        if line_count is not None or has_header_line_count:
            if line_count is not None and (
                not isinstance(line_count, int) or line_count < 1
            ):
                raise LineSelectionError("span line_count must be a positive integer")
            if any(key in span for key in (
                "end", "end_occurrence", "end_after_start", "end_exclusive",
                "expected_line_count",
            )):
                raise LineSelectionError("line-count spans cannot use end-marker options")
        elif (
            not isinstance(span.get("end"), str)
            or not span["end"].startswith(("+", "-"))
        ):
            raise LineSelectionError("marker spans require an exact added/deleted end line")
        occurrence = span.get("end_occurrence")
        if occurrence is None and line_count is None and not has_header_line_count:
            occurrence = 1
        if occurrence is not None and (not isinstance(occurrence, int) or occurrence < 1):
            raise LineSelectionError("span end_occurrence must be a positive integer")
        end_after_start = span.get("end_after_start", False)
        if not isinstance(end_after_start, bool):
            raise LineSelectionError("span end_after_start must be boolean")
        if end_after_start and "end_occurrence" in span:
            raise LineSelectionError(
                "span cannot combine end_after_start with end_occurrence"
            )
        expected_count = span.get("expected_line_count")
        if expected_count is not None and (
            not isinstance(expected_count, int) or expected_count < 1
        ):
            raise LineSelectionError("span expected_line_count must be a positive integer")
        expected_sha256 = span.get("sha256")
        if expected_sha256 is not None and (
            not isinstance(expected_sha256, str)
            or len(expected_sha256) != 64
            or any(ch not in "0123456789abcdef" for ch in expected_sha256)
        ):
            raise LineSelectionError("span sha256 must be a lowercase 64-character hex digest")
        if "end_exclusive" in span and not isinstance(span["end_exclusive"], bool):
            raise LineSelectionError("span end_exclusive must be boolean")
        if span.get("hunk_header") is not None and not isinstance(span["hunk_header"], str):
            raise LineSelectionError("span hunk_header must be a string")
        hunk_headers = span.get("hunk_headers")
        if hunk_headers is not None and (
            not isinstance(hunk_headers, (tuple, list))
            or not hunk_headers
            or any(not isinstance(header, str) for header in hunk_headers)
            or len(set(hunk_headers)) != len(hunk_headers)
            or span.get("hunk_header") is not None
        ):
            raise LineSelectionError("span hunk_headers must be a unique non-empty list")
        hunk_context = span.get("hunk_context")
        if hunk_context is not None and (
            not isinstance(hunk_context, str)
            or not hunk_context
            or span.get("hunk_header") is not None
            or hunk_headers is not None
        ):
            raise LineSelectionError("span hunk_context must be non-empty and exclusive")
    for selected_range in ranges:
        if (
            not isinstance(selected_range, dict)
            or not isinstance(selected_range.get("hunk_header"), str)
            or not isinstance(selected_range.get("start_index"), int)
            or not isinstance(selected_range.get("end_index"), int)
            or selected_range["start_index"] < 0
            or selected_range["end_index"] <= selected_range["start_index"]
            or not isinstance(selected_range.get("sha256"), str)
            or len(selected_range["sha256"]) != 64
            or any(ch not in "0123456789abcdef" for ch in selected_range["sha256"])
        ):
            raise LineSelectionError("range selectors require a hunk, indices, and SHA-256")
    for replacement in replacements:
        if (
            not isinstance(replacement, dict)
            or not isinstance(replacement.get("current"), str)
            or not isinstance(replacement.get("selected"), str)
            or not replacement["current"].startswith("+")
            or not replacement["selected"].startswith("+")
            or replacement["current"].startswith("+++")
            or replacement["selected"].startswith("+++")
            or (
                "before" in replacement
                and (
                    not isinstance(replacement["before"], str)
                    or not replacement["before"].startswith("-")
                    or replacement["before"].startswith("---")
                )
            )
            or (
                "hunk_header" in replacement
                and not isinstance(replacement["hunk_header"], str)
            )
            or (
                "hunk_headers" in replacement
                and (
                    not isinstance(replacement["hunk_headers"], (tuple, list))
                    or not replacement["hunk_headers"]
                    or any(not isinstance(header, str) for header in replacement["hunk_headers"])
                    or len(set(replacement["hunk_headers"])) != len(replacement["hunk_headers"])
                    or "hunk_header" in replacement
                )
            )
            or (
                "current_occurrence" in replacement
                and (
                    not isinstance(replacement["current_occurrence"], int)
                    or replacement["current_occurrence"] < 1
                )
            )
            or (
                "expected_current_count" in replacement
                and (
                    not isinstance(replacement["expected_current_count"], int)
                    or replacement["expected_current_count"] < 1
                )
            )
            or (
                ("scope_start" in replacement) != ("scope_end" in replacement)
                or (
                    "scope_start" in replacement
                    and (
                        not isinstance(replacement["scope_start"], str)
                        or not replacement["scope_start"].startswith(("+", "-"))
                        or not isinstance(replacement["scope_end"], str)
                        or not replacement["scope_end"].startswith(("+", "-"))
                    )
                )
            )
            or (
                "allow_intervening_added_lines" in replacement
                and not isinstance(replacement["allow_intervening_added_lines"], bool)
            )
            or (
                "allow_intervening_changes" in replacement
                and not isinstance(replacement["allow_intervening_changes"], bool)
            )
            or (
                "allow_cross_hunk_staged" in replacement
                and not isinstance(replacement["allow_cross_hunk_staged"], bool)
            )
            or (
                "allow_staged_value_without_scope" in replacement
                and not isinstance(replacement["allow_staged_value_without_scope"], bool)
            )
            or (
                replacement.get("allow_cross_hunk_staged", False)
                and (
                    "before" not in replacement
                    or ("hunk_header" not in replacement and "hunk_headers" not in replacement)
                )
            )
            or (
                replacement.get("allow_intervening_added_lines", False)
                and (
                    "before" not in replacement
                    or ("hunk_header" not in replacement and "hunk_headers" not in replacement)
                )
            )
            or (
                replacement.get("allow_intervening_changes", False)
                and (
                    "before" not in replacement
                    or ("hunk_header" not in replacement and "hunk_headers" not in replacement)
                )
            )
        ):
            raise LineSelectionError(
                "replacement selectors require an exact added line and optional deletion"
            )
    for scoped_line in scoped_lines:
        if (
            not isinstance(scoped_line, dict)
            or not isinstance(scoped_line.get("operation"), str)
            or not scoped_line["operation"].startswith(("+", "-"))
            or scoped_line["operation"].startswith(("+++", "---"))
            or not isinstance(scoped_line.get("hunk_context"), str)
            or not scoped_line["hunk_context"]
            or not isinstance(scoped_line.get("expected_count"), int)
            or scoped_line["expected_count"] < 1
        ):
            raise LineSelectionError(
                "scoped line selectors require an exact operation, hunk context, and positive count"
            )

    header: list[str] = []
    hunks: list[tuple[str, list[str]]] = []
    current_header: str | None = None
    current_body: list[str] = []
    for line in diff.splitlines(keepends=True):
        if line.startswith("@@"):
            if current_header is not None:
                hunks.append((current_header, current_body))
            current_header = line
            current_body = []
        elif current_header is None:
            header.append(line)
        else:
            current_body.append(line)
    if current_header is not None:
        hunks.append((current_header, current_body))
    if not hunks:
        raise LineSelectionError("diff contains no change hunks")

    wanted = Counter(exact_operations)
    observed = Counter()
    selected_coordinates: set[tuple[int, int]] = set()
    for hunk_index, (_, body) in enumerate(hunks):
        for line_index, line in enumerate(body):
            operation = line.rstrip("\n")
            if operation in wanted:
                observed[operation] += 1
                selected_coordinates.add((hunk_index, line_index))
    invalid = {
        operation: {"expected": count, "found": observed.get(operation, 0)}
        for operation, count in wanted.items()
        if observed.get(operation, 0) != count
    }
    if invalid:
        raise LineSelectionError(
            "each exact line operation must occur at its listed multiplicity; counts=" + repr(invalid)
        )
    exact_selected_coordinates = set(selected_coordinates)

    for scoped_line in scoped_lines:
        matches = [
            (hunk_index, line_index)
            for hunk_index, (header_line, body) in enumerate(hunks)
            if scoped_line["hunk_context"] in header_line
            for line_index, line in enumerate(body)
            if line.rstrip("\n") == scoped_line["operation"]
        ]
        if len(matches) != scoped_line["expected_count"]:
            raise LineSelectionError(
                "scoped line multiplicity changed; "
                f"context={scoped_line['hunk_context']!r}, "
                f"expected={scoped_line['expected_count']}, found={len(matches)}"
            )
        selected_coordinates.update(matches)

    replacement_by_coordinate: dict[tuple[int, int], str] = {}
    replacement_coordinates: set[tuple[int, int]] = set()
    for replacement in replacements:
        scoped_header = replacement.get("hunk_header")
        scoped_headers = replacement.get("hunk_headers", ())
        scope_bounds: tuple[int, int, int] | None = None
        if "scope_start" in replacement:
            current_value_present = any(
                line.rstrip("\n") == replacement["current"]
                for header_line, body in hunks
                if (
                    (scoped_header is None and not scoped_headers)
                    or hunk_header_matches(header_line, scoped_header)
                    or any(hunk_header_matches(header_line, expected) for expected in scoped_headers)
                )
                for line in body
            )
            if not (
                not current_value_present
                and replacement.get("allow_staged_value_without_scope", False)
            ):
                scope_markers = []
                for marker in (replacement["scope_start"], replacement["scope_end"]):
                    marker_matches = [
                        (hunk_index, line_index)
                        for hunk_index, (header_line, body) in enumerate(hunks)
                        if (
                            (scoped_header is None and not scoped_headers)
                            or hunk_header_matches(header_line, scoped_header)
                            or any(hunk_header_matches(header_line, expected) for expected in scoped_headers)
                        )
                        for line_index, line in enumerate(body)
                        if line.rstrip("\n") == marker
                    ]
                    if len(marker_matches) != 1:
                        raise LineSelectionError(
                            "replacement scope markers must each occur exactly once; "
                            f"marker={marker!r}, found={len(marker_matches)}"
                        )
                    scope_markers.append(marker_matches[0])
                if (
                    scope_markers[0][0] != scope_markers[1][0]
                    or scope_markers[0][1] > scope_markers[1][1]
                ):
                    raise LineSelectionError(
                        "replacement scope markers must bound one ordered hunk span"
                    )
                scope_bounds = (
                    scope_markers[0][0], scope_markers[0][1], scope_markers[1][1]
                )

        def in_replacement_scope(hunk_index: int, line_index: int) -> bool:
            return scope_bounds is None or (
                hunk_index == scope_bounds[0]
                and scope_bounds[1] <= line_index <= scope_bounds[2]
            )

        current_matches = [
            (hunk_index, line_index)
            for hunk_index, (header_line, body) in enumerate(hunks)
            if (
                (scoped_header is None and not scoped_headers)
                or hunk_header_matches(header_line, scoped_header)
                or any(hunk_header_matches(header_line, expected) for expected in scoped_headers)
            )
            for line_index, line in enumerate(body)
            if line.rstrip("\n") == replacement["current"]
            and in_replacement_scope(hunk_index, line_index)
        ]
        if not current_matches:
            # Verification receives the staged, already-selected value. Accept
            # that exact value idempotently so plan, stage, and verify share
            # one selector without broadening its whitelist.
            allow_cross_hunk_staged = replacement.get(
                "allow_cross_hunk_staged", False
            )
            selected_matches = [
                (hunk_index, line_index)
                for hunk_index, (header_line, body) in enumerate(hunks)
                if allow_cross_hunk_staged
                or (scoped_header is None and not scoped_headers)
                or hunk_header_matches(header_line, scoped_header)
                or any(hunk_header_matches(header_line, expected) for expected in scoped_headers)
                for line_index, line in enumerate(body)
                if line.rstrip("\n") == replacement["selected"]
                and in_replacement_scope(hunk_index, line_index)
            ]
            if (
                replacement.get("allow_staged_value_without_scope", False)
                and "scope_start" in replacement
                and not current_matches
                and len(selected_matches) != 1
            ):
                raise LineSelectionError(
                    "staged replacement value must occur exactly once without its scope markers; "
                    f"found={len(selected_matches)}"
                )
            if allow_cross_hunk_staged and len(selected_matches) != 1:
                raise LineSelectionError(
                    "staged replacement value must occur exactly once; "
                    f"found={len(selected_matches)}"
                )
            if len(selected_matches) == 1:
                selected_coordinate = selected_matches[0]
                if "before" in replacement:
                    before_matches = [
                        (hunk_index, line_index)
                        for hunk_index, (header_line, body) in enumerate(hunks)
                        if allow_cross_hunk_staged
                        or (scoped_header is None and not scoped_headers)
                        or hunk_header_matches(header_line, scoped_header)
                        or any(hunk_header_matches(header_line, expected) for expected in scoped_headers)
                        for line_index, line in enumerate(body)
                        if line.rstrip("\n") == replacement["before"]
                    ]
                    if len(before_matches) != 1:
                        raise LineSelectionError(
                            "replacement deleted line must occur exactly once"
                        )
                    before_coordinate = before_matches[0]
                    if before_coordinate[0] != selected_coordinate[0]:
                        if not allow_cross_hunk_staged:
                            raise LineSelectionError(
                                "replacement lines must be in the same diff hunk"
                            )
                        if selected_coordinate[0] != before_coordinate[0] + 1:
                            raise LineSelectionError(
                                "cross-hunk staged replacement must use adjacent hunks"
                            )
                    elif abs(before_coordinate[1] - selected_coordinate[1]) != 1:
                        raise LineSelectionError(
                            "staged replacement lines must be adjacent in the same diff hunk"
                        )
                    replacement_coordinates.add(before_coordinate)
                replacement_by_coordinate[selected_coordinate] = replacement["selected"]
                replacement_coordinates.add(selected_coordinate)
                continue
        expected_current_count = replacement.get("expected_current_count")
        if expected_current_count is not None and len(current_matches) != expected_current_count:
            raise LineSelectionError(
                "replacement current-line multiplicity changed; "
                f"expected={expected_current_count}, found={len(current_matches)}"
            )
        current_occurrence = replacement.get("current_occurrence", 1)
        if len(current_matches) < current_occurrence:
            raise LineSelectionError(
                "replacement current line occurrence is missing; "
                f"current={replacement['current']!r}; hunk={scoped_header or scoped_headers!r}"
            )
        if (
            len(current_matches) > 1
            and "current_occurrence" not in replacement
            and expected_current_count is None
        ):
            raise LineSelectionError(
                "replacement current line must occur exactly once unless occurrence is scoped"
            )
        if current_occurrence > 1 and expected_current_count is None and scoped_header is None:
            raise LineSelectionError(
                "repeated replacement current lines require a hunk scope or expected count"
            )
        current_coordinate = current_matches[current_occurrence - 1]
        if "before" in replacement:
            before_matches = [
                (hunk_index, line_index)
                for hunk_index, (header_line, body) in enumerate(hunks)
                if (
                    (scoped_header is None and not scoped_headers)
                    or hunk_header_matches(header_line, scoped_header)
                    or any(hunk_header_matches(header_line, expected) for expected in scoped_headers)
                )
                for line_index, line in enumerate(body)
                if line.rstrip("\n") == replacement["before"]
            ]
            if len(before_matches) != 1:
                raise LineSelectionError(
                    "replacement deleted line must occur exactly once"
                )
            before_coordinate = before_matches[0]
            same_hunk = before_coordinate[0] == current_coordinate[0]
            adjacent = abs(before_coordinate[1] - current_coordinate[1]) == 1
            if not same_hunk:
                if not replacement.get("allow_cross_hunk_staged", False):
                    raise LineSelectionError(
                        "replacement lines must be in the same diff hunk"
                    )
                if current_coordinate[0] != before_coordinate[0] + 1:
                    raise LineSelectionError(
                        "cross-hunk staged replacement must use adjacent hunks"
                    )
            elif not adjacent:
                allow_added_only = replacement.get("allow_intervening_added_lines", False)
                allow_any_changes = replacement.get("allow_intervening_changes", False)
                if not allow_added_only and not allow_any_changes:
                    raise LineSelectionError(
                        "replacement lines must be adjacent in the same diff hunk"
                    )
                first = min(before_coordinate[1], current_coordinate[1])
                last = max(before_coordinate[1], current_coordinate[1])
                intervening = hunks[before_coordinate[0]][1][first + 1:last]
                if allow_added_only and (not intervening or any(
                    not line.startswith("+") or line.startswith("+++")
                    for line in intervening
                )):
                    raise LineSelectionError(
                        "intervening replacement lines must be additions"
                    )
            replacement_coordinates.add(before_coordinate)
        if current_coordinate in replacement_by_coordinate:
            raise LineSelectionError("replacement targets overlap")
        replacement_by_coordinate[current_coordinate] = replacement["selected"]
        replacement_coordinates.add(current_coordinate)

    for span in spans:
        start_marker = span.get("start")
        eligible_hunks = [
            (hunk_index, header_line, body)
            for hunk_index, (header_line, body) in enumerate(hunks)
            if (
                span.get("hunk_header") is None
                and span.get("hunk_headers") is None
                and span.get("hunk_context") is None
            )
            or hunk_header_matches(header_line, span.get("hunk_header"))
            or any(
                hunk_header_matches(header_line, expected)
                for expected in span.get("hunk_headers", ())
            )
            or (
                span.get("hunk_context") is not None
                and header_line.rstrip("\n").startswith(span["hunk_context"])
            )
        ]
        has_hunk_scope = (
            span.get("hunk_header") is not None
            or span.get("hunk_headers") is not None
            or span.get("hunk_context") is not None
        )
        if has_hunk_scope and len(eligible_hunks) > 1:
            marker = span.get("start")
            prefix = span.get("start_prefix")
            if (marker is None) != (prefix is None):
                marker_hunks = [
                    hunk
                    for hunk in eligible_hunks
                    if any(
                        line.rstrip("\n") == marker
                        if prefix is None
                        else line.rstrip("\n").startswith(prefix)
                        for line in hunk[2]
                    )
                ]
                if len(marker_hunks) == 1:
                    eligible_hunks = marker_hunks
        if has_hunk_scope and len(eligible_hunks) != 1:
            raise LineSelectionError(f"span hunk header must occur once; found={len(eligible_hunks)}")
        start_prefix = span.get("start_prefix")
        if (start_marker is None) == (start_prefix is None):
            raise LineSelectionError("span must specify exactly one of start or start_prefix")
        start_matches = [
            (hunk_index, line_index)
            for hunk_index, _, body in eligible_hunks
            for line_index, line in enumerate(body)
            if (
                line.rstrip("\n") == start_marker
                if start_prefix is None
                else line.rstrip("\n").startswith(start_prefix)
            )
        ]
        expected_start_count = span.get("expected_start_count")
        expected_start_counts = (
            set(expected_start_count)
            if isinstance(expected_start_count, (list, tuple))
            else {expected_start_count}
        ) if expected_start_count is not None else None
        if expected_start_counts is not None and len(start_matches) not in expected_start_counts:
            raise LineSelectionError(
                "span start marker multiplicity changed; "
                f"expected={sorted(expected_start_counts)}, found={len(start_matches)}"
            )
        start_occurrence = span.get("start_occurrence", 1)
        if len(start_matches) < start_occurrence or (
            start_occurrence == 1 and expected_start_count is None and len(start_matches) != 1
        ):
            raise LineSelectionError(f"span start marker must occur once; found={len(start_matches)}")
        start_hunk, marker_index = start_matches[start_occurrence - 1]
        start_index = marker_index + span.get("start_offset", 0)
        if start_index < 0 or start_index >= len(hunks[start_hunk][1]):
            raise LineSelectionError("span start offset leaves its zero-context hunk")
        line_count = span.get("line_count")
        if line_count is None and "line_count_by_header" in span:
            if len(eligible_hunks) != 1:
                raise LineSelectionError(
                    "header-specific line-count span requires one matching hunk"
                )
            selected_header = eligible_hunks[0][1].rstrip("\n")
            line_count = span["line_count_by_header"].get(selected_header)
            if line_count is None:
                raise LineSelectionError(
                    f"header-specific line count missing for {selected_header!r}"
                )
        if line_count is not None:
            end_hunk = start_hunk
            end_index = start_index + line_count - 1
            if end_index >= len(hunks[start_hunk][1]):
                offending_header = hunks[start_hunk][0].rstrip("\n")
                raise LineSelectionError(
                    "line-count span extends beyond its zero-context hunk: "
                    f"start={span.get('start', span.get('start_prefix'))!r}, requested_count={line_count}, "
                    f"start_index={start_index}, hunk_operations={len(hunks[start_hunk][1])}, "
                    f"hunk={offending_header!r}"
                )
        else:
            end_marker = span["end"]
            end_matches = [
                (hunk_index, line_index)
                for hunk_index, _, body in eligible_hunks
                for line_index, line in enumerate(body)
                if line.rstrip("\n") == end_marker
            ]
            if span.get("end_after_start", False):
                following_ends = [
                    (hunk_index, line_index)
                    for hunk_index, line_index in end_matches
                    if hunk_index == start_hunk and line_index > start_index
                ]
                if not following_ends:
                    raise LineSelectionError(
                        "span end marker missing after its start marker in the same hunk"
                    )
                end_hunk, end_index = following_ends[0]
            else:
                has_explicit_end_occurrence = "end_occurrence" in span
                end_occurrence = span.get("end_occurrence", 1)
                if not has_explicit_end_occurrence and len(end_matches) != 1:
                    raise LineSelectionError(
                        "span markers must each occur once; "
                        f"start=1, end={len(end_matches)}"
                    )
                if len(end_matches) < end_occurrence:
                    raise LineSelectionError(
                        f"span end marker missing; found={len(end_matches)}, "
                        f"requested occurrence={end_occurrence}"
                    )
                end_hunk, end_index = end_matches[end_occurrence - 1]
        if start_hunk != end_hunk or end_index < start_index:
            raise LineSelectionError("span markers must be ordered within the same hunk")
        end_exclusive = span.get("end_exclusive", False)
        selected_end = end_index if end_exclusive else end_index + 1
        if selected_end <= start_index:
            raise LineSelectionError("span contains no selected change lines")
        expected_count = span.get("expected_line_count")
        if expected_count is not None and selected_end - start_index != expected_count:
            raise LineSelectionError(
                f"span length changed; expected={expected_count}, found={selected_end - start_index}"
            )
        body = hunks[start_hunk][1]
        expected_sha256 = span.get("sha256")
        if expected_sha256 is not None:
            actual_sha256 = hashlib.sha256(
                "".join(body[start_index:selected_end]).encode("utf-8")
            ).hexdigest()
            if actual_sha256 != expected_sha256:
                raise LineSelectionError("span contents do not match their SHA-256 whitelist")
        for line_index in range(start_index, selected_end):
            line = body[line_index]
            if not line.startswith(("+", "-")) or line.startswith(("+++", "---")):
                raise LineSelectionError("span includes a non-change diff line")
            coordinate = (start_hunk, line_index)
            if coordinate in selected_coordinates:
                raise LineSelectionError(
                    "selector operations overlap: "
                    f"start={span.get('start', span.get('start_prefix'))!r}, "
                    f"hunk={hunks[start_hunk][0].rstrip()!r}, "
                    f"operation_index={line_index}"
                )
            selected_coordinates.add(coordinate)

    for selected_range in ranges:
        matching_hunks = [
            (hunk_index, body)
            for hunk_index, (header_line, body) in enumerate(hunks)
            if hunk_header_matches(header_line, selected_range["hunk_header"])
        ]
        if len(matching_hunks) != 1:
            raise LineSelectionError(
                f"range hunk header must match once; found={len(matching_hunks)}"
            )
        hunk_index, body = matching_hunks[0]
        start_index = selected_range["start_index"]
        end_index = selected_range["end_index"]
        if end_index > len(body):
            raise LineSelectionError("range extends beyond its zero-context hunk")
        selected_lines = body[start_index:end_index]
        if any(
            not line.startswith(("+", "-")) or line.startswith(("+++", "---"))
            for line in selected_lines
        ):
            raise LineSelectionError("range includes a non-change diff line")
        actual_hash = hashlib.sha256("".join(selected_lines).encode("utf-8")).hexdigest()
        if actual_hash != selected_range["sha256"]:
            raise LineSelectionError("range contents do not match their SHA-256 whitelist")
        for line_index in range(start_index, end_index):
            coordinate = (hunk_index, line_index)
            if coordinate in selected_coordinates:
                raise LineSelectionError("selector operations overlap")
            selected_coordinates.add(coordinate)

    if replacement_coordinates & exact_selected_coordinates:
        raise LineSelectionError("replacement overlaps an exact line operation")
    selected_coordinates.update(replacement_coordinates)

    selected_hunks: list[str] = []
    selected_line_delta = 0

    def format_range(start: int, count: int) -> str:
        return str(start) if count == 1 else f"{start},{count}"

    for hunk_index, (hunk_header, body) in enumerate(hunks):
        match = _HUNK_RE.match(hunk_header.rstrip("\n"))
        if match is None:
            raise LineSelectionError("cannot parse unified diff hunk header")
        old_cursor = int(match.group(1))
        new_cursor = int(match.group(3))
        suffix = match.group(5)
        groups: list[tuple[int, int, list[str], int, int]] = []
        group_lines: list[str] = []
        group_old_start = 0
        group_delta_before = 0
        group_first_sign = ""
        group_deleted = 0
        group_added = 0

        def flush_group() -> None:
            nonlocal group_lines, group_deleted, group_added, group_first_sign
            if group_lines:
                if group_first_sign == "+":
                    group_new_start = group_old_start + group_delta_before + 1
                else:
                    group_new_start = (
                        group_old_start + group_delta_before - (0 if group_added else 1)
                    )
                groups.append((group_old_start, group_new_start, group_lines,
                               group_deleted, group_added))
            group_lines = []
            group_deleted = 0
            group_added = 0
            group_first_sign = ""

        for line_index, line in enumerate(body):
            if line.startswith("\\"):
                if group_lines:
                    group_lines.append(line)
                continue
            is_added = line.startswith("+") and not line.startswith("+++")
            is_deleted = line.startswith("-") and not line.startswith("---")
            if is_added or is_deleted:
                selected = (hunk_index, line_index) in selected_coordinates
                if selected:
                    if not group_lines:
                        group_old_start = old_cursor
                        group_delta_before = selected_line_delta
                        group_first_sign = "+" if is_added else "-"
                    selected_line = replacement_by_coordinate.get(
                        (hunk_index, line_index), line
                    )
                    if line.endswith("\n") and not selected_line.endswith("\n"):
                        selected_line += "\n"
                    group_lines.append(selected_line)
                    if is_added:
                        group_added += 1
                        selected_line_delta += 1
                    else:
                        group_deleted += 1
                        selected_line_delta -= 1
                else:
                    flush_group()
                if is_added:
                    new_cursor += 1
                else:
                    old_cursor += 1
                continue
            flush_group()
            if line.startswith(" "):
                old_cursor += 1
                new_cursor += 1

        flush_group()
        for old_start, new_start, lines, deleted, added in groups:
            selected_hunks.append(
                f"@@ -{format_range(old_start, deleted)} "
                f"+{format_range(new_start, added)} @@{suffix}\n"
                + "".join(lines)
            )

    if not selected_hunks:
        raise LineSelectionError("no exact selector operations matched")
    return "".join(header + selected_hunks)


PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-resonator-effect"].update({
    "web/audio-worklet.js": (
        '+EFFECTS.push("resonator");',
        {"span": {
            "start": "+      this.configureResonator(",
            "line_count": 11,
        }},
        {"span": {
            "start": "+  configureResonator(values) {",
            "line_count": 16,
        }},
        '+    } else if (message.type === "resonator" && this.ready) {',
        "+      this.configureResonator(message.value);",
        {
            "span": {
                "start": '-      this.port.postMessage({ type: "test-barrier-ack", token: message.token });',
                "line_count": 7,
            }
        },
    ),
    "web/index.html": (
        '+        <label class="effect-row" data-category="filter"><input type="checkbox" data-effect="122"><span class="effect-number">123</span><span class="effect-name">Fractal Resonator · project-authored, not a pitch-tracked synth</span><span class="effect-default">Four feedback-fed band-pass voices · disabled by default</span><span class="effect-category-tag">Filters &amp; wah</span></label>',
        {"span": {
            "start": "+      <div class=\"effect-parameter-group\" aria-label=\"Fractal Resonator controls\">",
            "line_count": 60,
        }},
    ),
    "research-state.json": (
        {
            "span": {
                "start": '+      "name": "Fractal FM9-family Resonator block — project-authored four-voice filter",',
                "line_count": 23,
            }
        },
    ),
    "make/publish.mk": (
        "+.PHONY: publish-fractal-resonator-effect-plan stage-fractal-resonator-effect publish-fractal-resonator-effect",
        "+publish-fractal-resonator-effect-plan:",
        '+\t$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint "fractal-resonator-effect"',
        "+stage-fractal-resonator-effect:",
        '+\t$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint "fractal-resonator-effect"',
        "+publish-fractal-resonator-effect:",
        '+\t$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint "fractal-resonator-effect"',
    ),
    "scripts/publish_checkpoint.py": (
        {
            "span": {
                "start": "+FRACTAL_RESONATOR_EFFECT_CHECKPOINT_PATHS = (",
                "end": "+)",
                "end_occurrence": 1,
                "expected_line_count": 21,
            }
        },
        {
            "span": {
                "start": '+CHECKPOINTS["fractal-resonator-effect"] = (',
                "end": "+)  # publish this feature as one bounded primary-branch checkpoint",
                "expected_line_count": 4,
            }
        },
    ),
})



PARTIAL_CHECKPOINT_LINE_SELECTORS["essex-vibe"] = {
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {"span": {"start": "+## Line 6 Helix Stadium XL — Essex Vibe implementation checkpoint (2026-11-27)", "line_count": 5}},
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {"span": {"start": "+## Line 6 Helix Stadium XL — Essex Vibe (2026-11-27)", "line_count": 8}},
    ),
    "LATENCY_AND_QUALITY.md": (
        {"span": {"start": "+## Line 6 Helix Stadium Essex Vibe — 2026-11-27", "line_count": 3}},
        {"span": {"start": "+## Essex Vibe browser/WASM playback checkpoint (2026-11-27)", "line_count": 3}},
        {"span": {"start": "+## Essex Vibe processor optimization rerun (2026-11-28)", "line_count": 3}},
    ),
    "make/publish.mk": (
        "+PUBLISH_CHECKPOINTS += essex-vibe",
    ),
    "research-state.json": (
        {"span": {"start": '+      "feature": "Essex Vibe categorized browser/WASM processor",', "line_count": 30}},
    ),
    "scripts/publish_checkpoint.py": (
        {"span": {"start": "+ESSEX_VIBE_CHECKPOINT_PATHS = (", "end": "+)", "end_after_start": True}},
        {"span": {"start": '+CHECKPOINTS["essex-vibe"] = (', "end": "+)", "end_after_start": True}},
        {"span": {"start": '+PARTIAL_CHECKPOINT_HUNKS["essex-vibe"] = {', "end": "+}", "end_after_start": True}},
    ),
    "scripts/run_cmake.py": (
        '+            "bench-essex-vibe",',
        '+    elif action == "bench-essex-vibe":',
        "+        bench_essex_vibe(cmake)",
    ),
    "scripts/web.py": (
        '+        "_tf_chain_set_essex_vibe",',
        '+        str(ROOT / "src" / "effects" / "essex_vibe.cpp"),',
    ),
    "src/web/wasm_chain.cpp": (
        '+#include "tabletfx/effects/essex_vibe.hpp"',
        {"span": {"start": "+          essex_vibe_(std::make_unique<tabletfx::EssexVibe>(", "line_count": 2}},
        {"span": {"hunk_headers": ["@@ -638,0 +648,57 @@ public:", "@@ -638,0 +642,5 @@ public:"], "start": "+        if (index == 124U) {", "line_count": 5}},
        {"span": {"hunk_headers": ["@@ -1010,0 +1077,28 @@ public:", "@@ -1010,0 +1019,5 @@ public:"], "start": "+        if (index == 124U) {", "line_count": 5}},
        "+        essex_vibe_->reset();",
        "+        essex_vibe_->reset_modulation_phase();",
        {"span": {"start": "+    void configure_essex_vibe(float rate_hz, float depth, float trem,", "line_count": 12}},
        "+        bytes += essex_vibe_->memory_bytes();",
        {"span": {"hunk_headers": ["@@ -4388,0 +4615,20 @@ public:", "@@ -4388,0 +4417,5 @@ public:"], "start": "+        if (index == 124U) {", "line_count": 5}},
        "+        case 124U: return essex_vibe_enabled_;",
        "+    std::unique_ptr<tabletfx::EssexVibe> essex_vibe_;",
        "+    bool essex_vibe_enabled_ = false;",
        {"span": {"start": "+TABLETFX_WASM_EXPORT void tf_chain_set_essex_vibe(", "line_count": 7}},
    ),
    "web/app.js": (
        {"span": {"start": "+const essexVibeControls = [", "line_count": 8}},
        {"span": {"start": "+function updateEssexVibe() {", "line_count": 26}},
        {"span": {"start": "+async function runEssexVibeBrowserSmokeTest(", "line_count": 129}},
        {
            "replace": {
                "current": "+        EFFECT_NAMES.length !== 127 || effectMemory.length !== EFFECT_NAMES.length ||",
                "selected": "+        EFFECT_NAMES.length !== 125 || effectMemory.length !== EFFECT_NAMES.length ||",
                "hunk_headers": [
                    "@@ -18764,2 +19647,922 @@ async function runStudioPanDelayBrowserSmokeTest(",
                    "@@ -18764,2 +18798,129 @@ async function runStudioPanDelayBrowserSmokeTest(",
                ],
                "scope_start": "+async function runEssexVibeBrowserSmokeTest(",
                "scope_end": "+      throw new Error(\"Essex Vibe must offer the one-stage and two-stage choices.\");",
                "current_occurrence": 1,
                "expected_current_count": 1,
            }
        },
        {
            "replace": {
                "before": "-    const expectedEffectIds = Array.from({ length: 124 }, (_, index) => index);",
                "current": "+    const expectedEffectIds = Array.from({ length: 127 }, (_, index) => index);",
                "selected": "+    const expectedEffectIds = Array.from({ length: 125 }, (_, index) => index);",
                "hunk_header": "@@ -18764,2 +19647,922 @@ async function runStudioPanDelayBrowserSmokeTest(",
                "allow_intervening_changes": True,
                "allow_cross_hunk_staged": True,
            }
        },
        {
            "replace": {
                "before": "-    if (EFFECT_NAMES.length !== 124 || effectRows.length !== 124 ||",
                "current": "+    if (EFFECT_NAMES.length !== 127 || effectRows.length !== 127 ||",
                "selected": "+    if (EFFECT_NAMES.length !== 125 || effectRows.length !== 125 ||",
                "hunk_header": "@@ -18764,2 +19647,922 @@ async function runStudioPanDelayBrowserSmokeTest(",
                "allow_intervening_changes": True,
                "allow_cross_hunk_staged": True,
            }
        },
        "+  let essexVibeSmoke = null;",
        {"span": {"start": '+      testResult.textContent = "Checking Essex Vibe with local guitar playback…";', "line_count": 4}},
    ),
    "web/audio-worklet.js": (
        '+EFFECTS.push("essex-vibe");',
        '+    } else if (message.type === "essex-vibe" && this.ready) {',
        "+      this.configureEssexVibe(message.value);",
    ),
    "web/index.html": (
        '+        <label class="effect-row" data-category="modulation"><input type="checkbox" data-effect="124"><span class="effect-number">125</span><span class="effect-name">Essex Vibe · project-authored controls</span><span class="effect-default">0.8 Hz · 2 stages · disabled by default</span><span class="effect-category-tag">Modulation</span></label>',
        {"span": {"start": '+      <div class="effect-parameter-group" aria-label="Essex Vibe controls">', "line_count": 12}},
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {"hunk_header": "@@ -801,0 +802,12 @@ def select_exact_line_operations(", "start": "+            or (", "line_count": 12}},
        {"span": {"hunk_header": "@@ -913,0 +926,38 @@ def select_exact_line_operations(", "start": "+        scope_bounds: tuple[int, int, int] | None = None", "line_count": 38}},
        "+            and in_replacement_scope(hunk_index, line_index)",
        "+                and in_replacement_scope(hunk_index, line_index)",
        {"span": {"start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["essex-vibe"] = {', "end": "+}", "end_after_start": True}},
    ),
}


PARTIAL_CHECKPOINT_LINE_SELECTORS["euclidean-delay"] = {
    "CMakeLists.txt": (
        "+    src/effects/euclidean_delay.cpp",
        "+add_executable(tabletfx_euclidean_delay_bench apps/euclidean_delay_bench.cpp)",
        "+target_link_libraries(tabletfx_euclidean_delay_bench PRIVATE tabletfx_core)",
        "+    add_executable(tabletfx_euclidean_delay_tests tests/test_euclidean_delay.cpp)",
        "+    target_link_libraries(tabletfx_euclidean_delay_tests PRIVATE tabletfx_core)",
        "+    add_test(NAME tabletfx_euclidean_delay_tests COMMAND tabletfx_euclidean_delay_tests)",
    ),
    "EFFECTS_MATRIX.md": (
        {"span": {"start": "+## Line 6 Helix Stadium Euclidean Delay — project-authored implementation", "line_count": 3}},
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {"span": {"start": "+## Line 6 Helix Stadium XL — Euclidean Delay (2026-11-28)", "line_count": 9}},
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {"span": {"start": "+## Line 6 Helix Stadium XL — Euclidean Delay (2026-11-28)", "line_count": 12}},
    ),
    "LATENCY_AND_QUALITY.md": (
        {"span": {"start": "+## Line 6 Helix Stadium Euclidean Delay processor-call benchmark (2026-11-27)", "line_count": 12}},
    ),
    "Makefile": (
        "+include make/effects.mk",
        "+include make/research.mk",
    ),
    "RESEARCH.md": (
        {"span": {"start": "+## Line 6 Helix Stadium Euclidean Delay (2026-11-27)", "line_count": 5}},
    ),
    "include/tabletfx/effects.hpp": (
        '+#include "tabletfx/effects/euclidean_delay.hpp"',
    ),
    "make/publish.mk": (
        "+PUBLISH_CHECKPOINTS += euclidean-delay",
    ),
    "scripts/publish_checkpoint.py": (
        {"span": {"start": "+EUCLIDEAN_DELAY_CHECKPOINT_PATHS = (", "end": "+)", "end_after_start": True, "expected_line_count": 29}},
        {"span": {"start": '+CHECKPOINTS["euclidean-delay"] = (', "end": "+)", "end_after_start": True, "expected_line_count": 4}},
        {"span": {"start": '+PARTIAL_CHECKPOINT_HUNKS["euclidean-delay"] = {', "end": "+}", "end_after_start": True, "expected_line_count": 23}},
    ),
    "research-state.json": (
        '+  "previous_checkpoint_commit": "0d5804262e69d43a8a191dc353488cd1dfe71549",',
        {
            "span": {
                "hunk_context": "@@ -9,",
                "start": '-    "name": "Fractal FM9-family Global Mix — Phaser subset",',
                "line_count": 2,
            }
        },
        {"span": {"hunk_context": "@@ -9,", "start": '+    "name": "Line 6 Helix Stadium XL — Euclidean Delay",', "line_count": 1}},
        {"span": {"hunk_context": "@@ -12 ", "start": '-    "picker_index": 68,', "line_count": 1}},
        {"span": {"hunk_context": "@@ -13,", "start": '+    "picker_index": 125,', "line_count": 1}},
        {"span": {"hunk_headers": ["@@ -15,5 +14,9 @@", "@@ -15,8 +15,13 @@"], "start": '-      "title": "Fractal Audio Systems Blocks Guide and FM9 downloads",', "line_count_by_header": {"@@ -15,5 +14,9 @@": 5, "@@ -15,8 +15,13 @@": 6}}},
        {"span": {"hunk_headers": ["@@ -15,5 +14,9 @@", "@@ -15,8 +15,13 @@"], "start": '+      "title": "Helix Stadium model catalogue, Effects manual, Blocks manual, and 1.4 release notes",', "line_count_by_header": {"@@ -15,5 +14,9 @@": 9, "@@ -15,8 +15,13 @@": 10}}},
        {"span": {"hunk_headers": ["@@ -21,2 +24,3 @@", "@@ -15,8 +15,13 @@"], "start": '-    "documented_controls": "Global Mix is an opt-in to the shared Effects Mix offset, up to ±50%. Megatap also lists Mix, Level, Balance, Bypass/Bypass Mode, Input Select/Gain, Kill Dry, and spillover. The guide does not state how Global Mix combines with Megatap Mix.",', "line_count": 2}},
        {"span": {"hunk_headers": ["@@ -21,2 +24,3 @@", "@@ -15,8 +15,13 @@"], "start": '+    "documented_controls": "Mono/Stereo listing and category identity only; exact model-specific controls and numeric values are not published in the checked manual.",', "line_count": 3}},
        {
            "span": {
                "hunk_context": "@@ -24,",
                "start": '-      "native": "make test-fractal-megatap-global-mix passes focused defaults, disabled identity, offset, clamps, storage, and zero-process-allocation coverage; make test passes all 123 CTest cases.",',
                "end": '+    },',
                "end_after_start": True,
            }
        },
        {"span": {"hunk_context": "@@ -33,", "start": '-    "next_device": "Fractal FM9 Mark II Turbo",', "line_count": 2}},
        {"span": {"hunk_context": "@@ -33,", "start": '+    "next_device": "HeadRush Prime",', "line_count": 3}},
        '-    "next_feature": "After this Studio Pan Delay ID 123 checkpoint reaches main, publish the local Essex Vibe at ID 124 as the next standalone checkpoint; continue stable picker order only after each commit is on main.",',
        {
            "span": {
                "hunk_context": "@@ -1713,",
                "start": '+      "name": "Line 6 Helix Stadium XL — Euclidean Delay",',
                "end": "+      }",
                "end_after_start": True,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -1740,",
                "start": '-    "name": "Fractal FM9-family Global Mix — Phaser subset",',
                "end": '+    "name": "Line 6 Helix Stadium XL — Euclidean Delay",',
                "end_after_start": True,
            }
        },
        {"span": {"hunk_context": "@@ -1743 ", "start": '-    "picker_index": 68,', "line_count": 1}},
        {"span": {"hunk_context": "@@ -1744,", "start": '+    "picker_index": 125,', "line_count": 1}},
        {"span": {"hunk_headers": ["@@ -1746,5 +1873,9 @@", "@@ -1746,8 +1789,13 @@"], "start": '-      "title": "Fractal Audio Systems Blocks Guide and FM9 downloads",', "line_count_by_header": {"@@ -1746,5 +1873,9 @@": 5, "@@ -1746,8 +1789,13 @@": 6}}},
        {"span": {"hunk_headers": ["@@ -1746,5 +1873,9 @@", "@@ -1746,8 +1789,13 @@"], "start": '+      "title": "Helix Stadium model catalogue, Effects manual, Blocks manual, and 1.4 release notes",', "line_count_by_header": {"@@ -1746,5 +1873,9 @@": 9, "@@ -1746,8 +1789,13 @@": 10}}},
        {"span": {"hunk_headers": ["@@ -1752,2 +1883,3 @@", "@@ -1746,8 +1789,13 @@"], "start": '-    "documented_controls": "Global Mix is an opt-in to the shared Effects Mix offset, up to ±50%. Megatap also lists Mix, Level, Balance, Bypass/Bypass Mode, Input Select/Gain, Kill Dry, and spillover. The guide does not state how Global Mix combines with Megatap Mix.",', "line_count": 2}},
        {"span": {"hunk_headers": ["@@ -1752,2 +1883,3 @@", "@@ -1746,8 +1789,13 @@"], "start": '+    "documented_controls": "Mono/Stereo listing and category identity only; exact model-specific controls and numeric values are not published in the checked manual.",', "line_count": 3}},
        {
            "span": {
                "hunk_context": "@@ -1755,",
                "start": '-      "native": "make test-fractal-megatap-global-mix passes focused defaults, disabled identity, offset, clamps, storage, and zero-process-allocation coverage; make test passes all 123 CTest cases.",',
                "end": '+    }',
                "end_after_start": True,
            }
        },
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {"hunk_context": "@@ -825,", "start": "+            or (", "line_count": 4}},
        {"span": {"hunk_context": "@@ -928,", "start": "-            scope_markers = []", "line_count": 51}},
        {"span": {"hunk_context": "@@ -993,", "start": "+            if (", "line_count": 10}},
        {
            "span": {
                "start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["euclidean-delay"] = {',
                "end": "+}",
                "end_after_start": True,
            }
        },
        '-    exact ``hunk_header`` and a 1-based ``end_occurrence`` for a repeated',
        '+    exact ``hunk_header`` or stable ``hunk_context`` prefix and a 1-based',
        '+    ``end_occurrence`` for a repeated closing line. Every selected line must be an added/deleted operation;',
        {
            "span": {
                "start": '+        hunk_context = span.get("hunk_context")',
                "end": '+            raise LineSelectionError("span hunk_context must be non-empty and exclusive")',
                "end_after_start": True,
            }
        },
        '+                and span.get("hunk_context") is None',
        '+                span.get("hunk_context") is not None',
        '+                and header_line.rstrip("\\n").startswith(span["hunk_context"])',
        '+            or span.get("hunk_context") is not None',
    ),
    "scripts/test_checkpoint_line_selectors.py": (
        {
            "span": {
                "start": '+class EuclideanDelaySelectorTests(unittest.TestCase):',
                "end": '+        self.assertNotIn("HeadRush Prime current catalog", selected)',
                "end_after_start": True,
            }
        },
        {"span": {"hunk_context": "@@ -116,", "start": "+    def test_scoped_replacement_accepts_unique_staged_value_without_scope_markers(self) -> None:", "line_count": 23}},
    ),
    "src/web/wasm_chain.cpp": (
        '+#include "tabletfx/effects/euclidean_delay.hpp"',
        {
            "span": {
                "hunk_context": "@@ -646,",
                "start": "+        if (index == 125U) {",
                "end": "+        }",
                "end_after_start": True,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -1023,",
                "start": "+        if (index == 125U) {",
                "end": "+            return;",
                "end_after_start": True,
            }
        },
        "+        if (euclidean_delay_) euclidean_delay_->reset();",
        {
            "span": {
                "hunk_context": "@@ -3991,",
                "start": "+    void configure_euclidean_delay_filters(float low_cut_hz,",
                "end": "+    }",
                "end_after_start": True,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -3991,",
                "start": "+    void configure_euclidean_delay(float step_time_ms, float steps,",
                "end": "+    }",
                "end_after_start": True,
            }
        },
        "+        if (euclidean_delay_) bytes += euclidean_delay_->memory_bytes();",
        {
            "span": {
                "hunk_context": "@@ -4421,",
                "start": "+        if (index == 125U) {",
                "end": "+        }",
                "end_after_start": True,
            }
        },
        "+        case 125U: return euclidean_delay_enabled_ && euclidean_delay_ != nullptr;",
        "+    std::unique_ptr<tabletfx::EuclideanDelay> euclidean_delay_;",
        "+    tabletfx::EuclideanDelayParameters euclidean_delay_parameters_{};",
        "+    bool euclidean_delay_enabled_ = false;",
        {
            "span": {
                "hunk_context": "@@ -6478,",
                "start": "+TABLETFX_WASM_EXPORT void tf_chain_set_euclidean_delay(",
                "end": "+}",
                "end_after_start": True,
            }
        },
    ),
    "scripts/run_cmake.py": (
        '+            "bench-euclidean-delay",',
        '+    elif action == "bench-euclidean-delay":',
        "+        bench_euclidean_delay(cmake)",
        {"span": {"start": "+def bench_euclidean_delay(cmake: str) -> None:", "line_count": 10}},
    ),
    "scripts/web.py": (
        '+        "_tf_chain_set_euclidean_delay",',
        '+        str(ROOT / "src" / "effects" / "euclidean_delay.cpp"),',
        "+                 euclidean_delay_only: bool = False,",
        "+        if euclidean_delay_only:",
        '+            url = base_url + "/web/index.html?selftest=euclidean-delay"',
        '+        "test-euclidean-delay",',
        '+    elif action == "test-euclidean-delay":',
        "+        browser_test(euclidean_delay_only=True)",
    ),
    "web/audio-worklet.js": (
        '+EFFECTS.push("euclidean-delay");',
        {"span": {"start": "+      this.configureEuclideanDelay(", "line_count": 4}},
        {"span": {"start": "+  configureEuclideanDelay(values) {", "line_count": 7}},
        {"span": {"start": '+        } else if (index === EFFECTS.indexOf("euclidean-delay")) {', "line_count": 10}},
        '+    } else if (message.type === "euclidean-delay" && this.ready) {',
        "+      this.configureEuclideanDelay(message.value);",
    ),
    "web/app.js": (
        '+  "Euclidean Delay · project-authored controls",',
        "+  euclideanDelay: [125, 8, 3, 0, 0.25, 0.25, 0, 20, 20000, 0],",
        {"span": {"start": "+const euclideanDelayControls = [", "line_count": 12}},
        {"span": {"start": "+function updateEuclideanDelay() {", "line_count": 46}},
        {"span": {"start": "+for (const control of euclideanDelayControls) {", "line_count": 4}},
        {"span": {"start": "+async function runEuclideanDelayBrowserSmokeTest(", "line_count": 38}},
        {"replace": {
            "current": "+        EFFECT_NAMES.length !== 127 || effectMemory.length !== EFFECT_NAMES.length ||",
            "selected": "+        EFFECT_NAMES.length !== 126 || effectMemory.length !== EFFECT_NAMES.length ||",
            "scope_start": "+async function runEuclideanDelayBrowserSmokeTest(",
            "scope_end": '+      throw new Error(`Euclidean Delay picker/default/memory check failed: category=${row?.dataset.category}, parameters=${DEFAULT_PARAMETERS.euclideanDelay.join(",")}, memory=${effectMemory.length}/${effectMemory[effectIndex]}.`);',
            "allow_staged_value_without_scope": True,
        }},
        "+  let euclideanDelaySmoke = null;",
        {"replace": {
            "current": "+    const expectedEffectIds = Array.from({ length: 127 }, (_, index) => index);",
            "selected": "+    const expectedEffectIds = Array.from({ length: 126 }, (_, index) => index);",
        }},
        {"replace": {
            "current": "+    if (EFFECT_NAMES.length !== 127 || effectRows.length !== 127 ||",
            "selected": "+    if (EFFECT_NAMES.length !== 126 || effectRows.length !== 126 ||",
        }},
        "+    // Euclidean Delay has a focused local guitar Play smoke and no offline CLI stage.",
        "+    parityEnabled[125] = false;",
        {"span": {"start": '+        if (new URLSearchParams(location.search).get("selftest") === "euclidean-delay") {', "line_count": 16}},
        {"span": {"start": '+      testResult.textContent = "Checking Euclidean Delay with local guitar playback…";', "line_count": 4}},
    ),
    "web/index.html": (
        '+        <label class="effect-row" data-category="delay"><input type="checkbox" data-effect="125"><span class="effect-number">126</span><span class="effect-name">Euclidean Delay · project-authored controls</span><span class="effect-default">125 ms · 8 steps · 3 pulses · disabled by default</span><span class="effect-category-tag">Delay</span></label>',
        {"span": {"start": '+      <div class="effect-parameter-group" aria-label="Euclidean Delay controls">', "line_count": 16}},
    ),
}


PARTIAL_CHECKPOINT_LINE_SELECTORS["synth-texture-reverb"] = {
    "CMakeLists.txt": (
        "+    src/effects/synth_texture_reverb.cpp",
        "+add_executable(tabletfx_synth_texture_reverb_bench",
        "+    apps/synth_texture_reverb_bench.cpp)",
        "+target_link_libraries(tabletfx_synth_texture_reverb_bench PRIVATE tabletfx_core)",
        "+    add_executable(tabletfx_synth_texture_reverb_tests",
        "+        tests/test_synth_texture_reverb.cpp)",
        "+    target_link_libraries(tabletfx_synth_texture_reverb_tests PRIVATE tabletfx_core)",
        "+    add_test(NAME tabletfx_synth_texture_reverb_tests",
        "+        COMMAND tabletfx_synth_texture_reverb_tests)",
    ),
    "make/publish.mk": (
        "+PUBLISH_CHECKPOINTS += synth-texture-reverb",
    ),
    "scripts/web.py": (
        '+        "_tf_chain_set_synth_texture_reverb",',
        '+        str(ROOT / "src" / "effects" / "synth_texture_reverb.cpp"),',
        "+                 synth_texture_reverb_only: bool = False) -> None:",
        "+    compiler = emscripten_cpp()",
        "+        elif synth_texture_reverb_only:",
        '+            url = base_url + "/web/index.html?selftest=synth-texture-reverb"',
        '+        "test-synth-texture-reverb",',
        '+    elif action == "test-synth-texture-reverb":',
        "+        browser_test(synth_texture_reverb_only=True)",
    ),
    "scripts/run_cmake.py": (
        '+            "bench-synth-texture-reverb",',
        '+    elif action == "bench-synth-texture-reverb":',
        "+        bench_synth_texture_reverb(cmake)",
        {
            "span": {
                "hunk_headers": [
                    "@@ -411,0 +487,62 @@ def bench_fractal_phaser_global_mix(cmake: str) -> None:",
                    "@@ -411,0 +415,10 @@ def bench_fractal_phaser_global_mix(cmake: str) -> None:",
                ],
                "start": "+def bench_synth_texture_reverb(cmake: str) -> None:",
                "line_count": 10,
            }
        },
    ),
    "scripts/checkpoint_line_selectors.py": (
        {
            "span": {
                "start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["synth-texture-reverb"] = {',
                "line_count": 196,
            }
        },
    ),
    "src/web/wasm_chain.cpp": (
        '+#include "tabletfx/effects/synth_texture_reverb.hpp"',
        {
            "replace": {
                "before": "-    return effects_.size() + 29;",
                "current": "+    return effects_.size() + 33;",
                "selected": "+    return effects_.size() + 30;",
                "hunk_headers": [
                    "@@ -471 +474 @@ public:",
                    "@@ -471 +472 @@ public:",
                ],
                "allow_intervening_added_lines": True,
            }
        },
        {
            "span": {
                "hunk_headers": [
                    "@@ -672,0 +676,27 @@ public:",
                    "@@ -672,0 +674,27 @@ public:",
                ],
                "start": "+        if (index == 126U) {",
                "line_count": 27,
            }
        },
        {
            "span": {
                "hunk_headers": [
                    "@@ -1058,0 +1091,12 @@ public:",
                    "@@ -1058,0 +1087,11 @@ public:",
                ],
                "start": "+        if (index == 126U) {",
                "line_count": 11,
            }
        },
        {
            "span": {
                "hunk_headers": [
                    "@@ -4050,0 +4128,23 @@ public:",
                    "@@ -4050,0 +4090,21 @@ public:",
                ],
                "start": "+    void configure_synth_texture_reverb(",
                "line_count": 21,
            }
        },
        {
            "span": {
                "hunk_headers": [
                    "@@ -4523,0 +4626,7 @@ public:",
                    "@@ -4523,0 +4584,7 @@ public:",
                ],
                "start": "+        if (index == 126U) {",
                "line_count": 7,
            }
        },
        "+        case 126U: return synth_texture_reverb_enabled_ && synth_texture_reverb_ != nullptr;",
        "+    std::unique_ptr<tabletfx::effects::SynthTextureReverb> synth_texture_reverb_;",
        "+    tabletfx::effects::SynthTextureReverbParameters synth_texture_reverb_parameters_{};",
        "+    bool synth_texture_reverb_enabled_ = false;",
        {
            "span": {
                "hunk_headers": [
                    "@@ -6596,0 +6742,10 @@ TABLETFX_WASM_EXPORT void tf_chain_set_euclidean_delay(",
                    "@@ -6596,0 +6668,10 @@ TABLETFX_WASM_EXPORT void tf_chain_set_euclidean_delay(",
                ],
                "start": "+TABLETFX_WASM_EXPORT void tf_chain_set_synth_texture_reverb(",
                "line_count": 10,
            }
        },
    ),
    "web/app.js": (
        '+  "Synth Texture Reverb · project-authored controls",',
        "+  synthTextureReverb: [0.25, 0.45, 4.5, 7200, 0, 240, 0],",
        {
            "span": {
                "hunk_headers": [
                    "@@ -2474,0 +2557,9 @@ const essexVibeControls = [",
                    "@@ -2474,0 +2477,9 @@ const essexVibeControls = [",
                ],
                "start": "+const synthTextureReverbControls = [",
                "line_count": 9,
            }
        },
        {
            "span": {
                "hunk_headers": [
                    "@@ -8317,0 +8497,30 @@ function updateEssexVibe() {",
                    "@@ -8317,0 +8329,28 @@ function updateEssexVibe() {",
                ],
                "start": "+function updateSynthTextureReverb() {",
                "line_count": 28,
            }
        },
        {
            "span": {
                "hunk_headers": [
                    "@@ -8629,0 +8849,8 @@ for (const control of euclideanDelayControls) {",
                    "@@ -8629,0 +8669,4 @@ for (const control of euclideanDelayControls) {",
                ],
                "start": "+for (const control of synthTextureReverbControls) {",
                "line_count": 4,
            }
        },
        {
            "replace": {
                "before": "-    const expectedEffectIds = Array.from({ length: 126 }, (_, index) => index);",
                "current": "+    const expectedEffectIds = Array.from({ length: 127 }, (_, index) => index);",
                "selected": "+    const expectedEffectIds = Array.from({ length: 127 }, (_, index) => index);",
                "hunk_header": "@@ -19031,2 +20540,29 @@ async function runEuclideanDelayBrowserSmokeTest(",
                "allow_intervening_changes": True,
                "allow_cross_hunk_staged": True,
            }
        },
        {
            "replace": {
                "before": "-    if (EFFECT_NAMES.length !== 126 || effectRows.length !== 126 ||",
                "current": "+    if (EFFECT_NAMES.length !== 127 || effectRows.length !== 127 ||",
                "selected": "+    if (EFFECT_NAMES.length !== 127 || effectRows.length !== 127 ||",
                "hunk_header": "@@ -19031,2 +20540,29 @@ async function runEuclideanDelayBrowserSmokeTest(",
                "allow_intervening_changes": True,
                "allow_cross_hunk_staged": True,
            }
        },
        {
            "replace": {
                "before": '-    if (reverbIds.join(",") !== "28,29,30,31,57,58,77,79,119,120" || effectCount.value !== `10 of ${effectRows.length}` ||',
                "current": '+      if (reverbIds.join(",") !== "28,29,30,31,57,58,77,79,119,120,126" || effectCount.value !== `11 of ${effectRows.length}` ||',
                "selected": '+      if (reverbIds.join(",") !== "28,29,30,31,57,58,77,79,119,120,126" || effectCount.value !== `11 of ${effectRows.length}` ||',
                "hunk_headers": [
                    "@@ -20594 +22145 @@ async function runEuclideanDelayBrowserSmokeTest(",
                    "@@ -20594 +20637 @@ async function runEuclideanDelayBrowserSmokeTest(",
                ],
            }
        },
        "+        // Synth Texture Reverb has a focused local guitar Play smoke and no offline CLI stage.",
        "+        parityEnabled[126] = false;",
        {
            "span": {
                "hunk_headers": [
                    "@@ -21410,0 +22968,205 @@ async function runEuclideanDelayBrowserSmokeTest(",
                    "@@ -21410,0 +21456,205 @@ async function runEuclideanDelayBrowserSmokeTest(",
                ],
                "start": '+      if (new URLSearchParams(location.search).get("selftest") === "synth-texture-reverb") {',
                "line_count": 205,
            }
        },
    ),
}

PARTIAL_CHECKPOINT_LINE_SELECTORS["prime-drum-machine"] = {
    "CMakeLists.txt": (
        "+    src/effects/prime_drum_machine.cpp",
        "+add_executable(tabletfx_prime_drum_machine_bench",
        "+    apps/prime_drum_machine_bench.cpp)",
        "+target_link_libraries(tabletfx_prime_drum_machine_bench PRIVATE tabletfx_core)",
        "+    add_executable(tabletfx_prime_drum_machine_tests",
        "+        tests/test_prime_drum_machine.cpp)",
        "+    target_link_libraries(tabletfx_prime_drum_machine_tests PRIVATE tabletfx_core)",
        "+    add_test(NAME tabletfx_prime_drum_machine_tests",
        "+        COMMAND tabletfx_prime_drum_machine_tests)",
    ),
    "LATENCY_AND_QUALITY.md": (
        {
            "span": {
                "start": "+## HeadRush Prime Drum Machine project-authored generator (2026-11-28)",
                "line_count": 8,
            }
        },
    ),
    "scripts/run_cmake.py": (
        '+            "bench-prime-drum-machine",',
        "+    elif action == \"bench-prime-drum-machine\":",
        "+        bench_prime_drum_machine(cmake)",
        {
            "span": {
                "start": "+def bench_prime_drum_machine(cmake: str) -> None:",
                "end": "+    run([str(executable)])",
                "end_after_start": True,
            }
        },
    ),
    "web/app.js": (
        '+  primeDrumMachine: [120, 0.25, 1, 0.65, 0, 0.75, 0.65, 0.35, 0.30, 0, 0.5, 0, 0.12, 0, 1, 0],',
        {
            "span": {
                "start": "+const primeDrumMachineControls = [",
                "end": '+const primeDrumMachineStatus = document.querySelector("#prime-drum-machine-status");',
                "end_after_start": True,
            }
        },
        {
            "span": {
                "start": "+function updatePrimeDrumMachine() {",
                "end": "+}",
                "end_after_start": True,
            }
        },
        {
            "span": {
                "start": "+function sendPrimeDrumMachineCommand(control, value = 1) {",
                "end": "+}",
                "end_after_start": True,
            }
        },
        {
            "span": {
                "start": "+for (const control of primeDrumMachineControls) {",
                "end": "+  sendPrimeDrumMachineCommand(4, 1));",
                "end_after_start": True,
            }
        },
        {
            "span": {
                "start": "-                      initialEffectState[121] || initialEffectState[122] ||",
                "line_count": 16,
            }
        },
        "-                    if (loopIds.join(\",\") !== \"60,65,98\" || effectCount.value !== `3 of ${effectRows.length}` ||",
        "+    if (loopIds.join(\",\") !== \"60,65,98,127\" || effectCount.value !== `4 of ${effectRows.length}` ||",
        "+    // Prime Drum Machine is a generator with no offline CLI parity stage.",
        "+    parityEnabled[127] = false;",
        {
            "span": {
                "start": '+      if (new URLSearchParams(location.search).get("selftest") === "prime-drum-machine") {',
                "line_count": 149,
            }
        },
    ),
    "web/audio-worklet.js": (
        '+EFFECTS.push("prime-drum-machine");',
        {
            "span": {
                "start": "+      this.configurePrimeDrumMachine(",
                "end": "+      );",
                "end_after_start": True,
            }
        },
        {
            "span": {
                "start": '+    } else if (message.type === "prime-drum-machine" && this.ready) {',
                "end": "+      this.configurePrimeDrumMachine(message.value);",
                "end_after_start": True,
            }
        },
        {
            "span": {
                "start": '+    } else if (message.type === "prime-drum-machine-control" && this.ready) {',
                "end": "+      );",
                "end_after_start": True,
            }
        },
    ),
    "web/index.html": (
        '+        <label class="effect-row" data-category="loop"><input type="checkbox" data-effect="127"><span class="effect-number">128</span><span class="effect-name">Drum Machine · project-authored patterns</span><span class="effect-default">Stopped · 120 BPM · disabled by default</span><span class="effect-category-tag">Loop &amp; performance</span></label>',
        "+      </div>",
        {
            "span": {
                "start": '+      <div class="effect-parameter-group" aria-label="Project-authored Drum Machine controls">',
                "line_count": 29,
            }
        },
    ),
}


PARTIAL_CHECKPOINT_LINE_SELECTORS["fender-memory-delay"] = {
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "-- [x] Fender Tone Master Pro Memory Delay: categorized Delay picker ID 118, native/WASM tests and local-DI Play captures, Windows build, bounded memory, and isolated CPU report complete; human listening/device checks remain.",
        "+- [x] Fender Tone Master Pro Memory Delay: categorized Delay picker ID 118, default-linked and optional independent L/R times/tap divisions, native/WASM tests and local-DI Play captures, Windows build, bounded memory, and isolated CPU report complete; human listening/device checks remain.",
    ),
    "src/web/wasm_chain.cpp": (
        "-        std::uint32_t mode, std::uint32_t spillover) noexcept {",
        "+        std::uint32_t mode, std::uint32_t spillover, float right_time_ms,",
        "+        std::uint32_t independent_stereo_times) noexcept {",
        "+        parameters.right_time_ms = right_time_ms;",
        "+        parameters.independent_stereo_times = independent_stereo_times != 0U;",
        {
            "span": {
                "hunk_context": "@@ -5472",
                "start": "+TABLETFX_WASM_EXPORT void tf_chain_set_fender_memory_delay(",
                "line_count": 15,
            }
        },
    ),
    "web/app.js": (
        "+  memoryDelay: [350, 0.25, 0.25, 0.8, 2, 0, 0, -24, 0, 0, 0, 0, 350, 0],",
        {
            "span": {
                "hunk_context": "@@ -2407",
                "start": "+const fenderMemoryDelayIndependent = document.querySelector(\"#fender-memory-delay-independent-stereo\");",
                "line_count": 4,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -2427",
                "start": "-  fenderMemoryDelayTimeMode, fenderMemoryDelayTime, fenderMemoryDelayTempo,",
                "line_count": 11,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -8171",
                "start": "-  const division = Number(fenderMemoryDelayDivision.value);",
                "line_count": 4,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -8176",
                "start": "-  const timeMs = Math.max(1, Math.min(2000, requestedTimeMs));",
                "line_count": 8,
            }
        },
        "+  fenderMemoryDelayRightTime.disabled = !independentStereoTimes || timeMode === 1;",
        {
            "span": {
                "hunk_context": "@@ -8180",
                "start": "-  fenderMemoryDelayTimeValue.value = `${timeMs.toFixed(0)} ms${timeMs < requestedTimeMs ? \" · capped\" : \"\"}`;",
                "line_count": 4,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -8731",
                "start": "-for (const input of [fenderMemoryDelayTime, fenderMemoryDelayTempo,",
                "line_count": 3,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -8737",
                "start": "-for (const input of [fenderMemoryDelayTimeMode, fenderMemoryDelayDivision,",
                "line_count": 3,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -16659",
                "start": "+    if (!fenderMemoryDelayRightTime.disabled ||",
                "line_count": 15,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -18323",
                "start": "-        !checkbox || checkbox.checked || fenderMemoryDelayControls.length !== 13 ||",
                "line_count": 4,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -18362",
                "start": "-        fenderMemoryDelayTempo.value, fenderMemoryDelayDivision.value,",
                "line_count": 3,
            }
        },
        "+      fenderMemoryDelayIndependent.checked = independentStereoTimes;",
        {
            "span": {
                "hunk_context": "@@ -18370",
                "start": "+      if (independentStereoTimes !== !fenderMemoryDelayRightTime.disabled) {",
                "line_count": 4,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -18401",
                "start": "-    if (peak < 1.0e-5 || inputDifferenceRms < 1.0e-4 || modeDifferenceRms < 1.0e-5) {",
                "line_count": 6,
            }
        },
        "+  let fenderMemoryDelaySmoke = null;",
        '+                  DEFAULT_PARAMETERS.memoryDelay.join(",") !== "350,0.25,0.25,0.8,2,0,0,-24,0,0,0,0,350,0" ||',
    ),
    "research-state.json": (
        '-    "next_device": "Fender Tone Master Pro",',
        '+    "next_device": "Fractal FM9 Mark II Turbo",',
        '-    "next_feature": "Continue with the documented Fender gaps, prioritizing independent left/right timing and tap divisions for the existing Memory Delay; preserve linked timing as its default and do not copy Studio Delay bounds. Then continue source-backed Line 6 Stadium, Fractal, Melofty, and XRecer gaps one tested feature checkpoint at a time.",',
        '+    "next_feature": "Memory Delay\'s optional independent left/right times and tap divisions are implemented and browser-tested. Next integrate the documented Fractal FM9-family Flanger Auto Depth choices into the existing Modulation row, with project-authored mappings, default OFF, and a callback CPU measurement; then continue only with exact-source gaps that publish enough model-specific control behavior.",',
        '-      "status": "Verified exact-model controls; project-authored categorized Delay picker ID 118 and automated native/browser/Windows/performance checks complete; human and device checks remain.",',
        '+      "status": "Verified exact-model controls; project-authored categorized Delay picker ID 118 now supports optional independent L/R times/tap divisions, with native/browser/Windows/performance checks complete; human and device checks remain.",',
        '-      "date": "2026-11-26",',
        {"line": {"operation": '+      "date": "2026-11-28",', "hunk_context": "@@ -1372", "expected_count": 1}},
        '-        "qualification": "Most numeric bounds/defaults, modulation rate/waveform, DSP, latency, and memory are not published. Stereo has independent L/R times/tap divisions; the project links them."',
        '+        "qualification": "Most numeric bounds/defaults, modulation rate/waveform, DSP, latency, and memory are not published. Stereo has independent L/R times/tap divisions; the project links them by default and offers an opt-in independent mode."',
        '-      "project_controls": "Project-authored Delay ID 118 with linked stereo delay time, wet-path Gain/Grit, Chorus/Vibrato, two-second storage cap, immediate dry path, and Spillover tail behavior. Not Fender settings, DSP, or sound parity.",',
        '+      "project_controls": "Project-authored Delay ID 118 with linked stereo time by default and optional separate right time/tap division under shared tempo, wet-path Gain/Grit, Chorus/Vibrato, two-second storage cap, immediate dry path, and Spillover tail behavior. Not Fender settings, DSP, or sound parity.",',
        '-        "native": "make test passes 119/119 CTests and 13 fixture-safety tests.",',
        '+        "native": "make test passes 130/130 CTests and 13 fixture-safety tests; focused stereo regression proves identical left-channel output and different right-channel timing for identical stereo input.",',
        '-        "browser": "make web-build and make web-browser-test pass; full HeadlessChrome browser/native run and local prerecorded stereo Guitar-TECHS DI Play captures pass.",',
        '+        "browser": "make web-build and full HeadlessChrome browser/native run pass; local prerecorded stereo Guitar-TECHS DI Play captures verify the categorized picker, input path, Chorus/Vibrato distinction, and independent-right-time response.",',
        '-        "benchmark": "Native state 768,256 B (768,024 B ring), browser state 768,216 B; zero process allocations and deadline misses. Ryzen 9 5950X Release, 48 kHz stereo/128 frames: default Chorus p50/p95/p99/max 0.264/0.284/0.431/4.236%, Gain+Grit Chorus 0.240/0.318/0.362/1.236%, Gain+Grit Vibrato 0.240/0.329/0.381/1.759% of 2.667 ms callback.",',
        '+        "benchmark": "Native state 768,272 B (768,024 B ring), browser state 768,236 B; zero process allocations and deadline misses. Ryzen 9 5950X Release, 48 kHz stereo/128 frames: default Chorus p50/p95/p99/max 0.221/0.222/0.284/1.474%, Gain+Grit Chorus 0.231/0.235/0.299/0.600%, Gain+Grit Vibrato 0.231/0.294/0.324/1.014%, linked stereo 0.231/0.235/0.297/2.219%, independent stereo 0.231/0.235/0.310/1.092% of the 2.667 ms callback; 0/20,000 misses.",',
    ),
    "web/audio-worklet.js": (
        {
            "span": {
                "hunk_context": "@@ -616",
                "start": "+      const fenderMemoryDelay = parameters.memoryDelay ||",
                "line_count": 5,
            }
        },
    ),
}


PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-flanger-auto-depth"] = {
    "web/app.js": (
        {
            "span": {
                "hunk_context": "@@ -23192 +23572,8 @@",
                "start": "-        !manualTzfHint.includes(\"384 frames of path latency at 48 kHz\")) {",
                "line_count": 9,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -16401,0 +16741 @@",
                "start": "+      await waitForWorkletBarrier();",
                "line_count": 1,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -16399,0 +16738 @@",
                "start": "+      await waitForWorkletBarrier();",
                "line_count": 1,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -16383,0 +16704,18 @@",
                "start": "+    let barrierSequence = 0;",
                "line_count": 18,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -12583,0 +12834,6 @@",
                "start": "+    if (!autoDepthControl.disabled) {",
                "line_count": 6,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -12582,0 +12830,3 @@",
                "start": "+    if (!autoDepthControl.disabled) {",
                "line_count": 3,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -12581,0 +12826,3 @@",
                "start": "+    if (autoDepthControl.disabled) {",
                "line_count": 3,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -12488,0 +12712,18 @@",
                "start": "+    const bypassResetControl = manualThruZeroFlangerControls[16];",
                "line_count": 18,
            }
        },
    ),
}

STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-tremolo-start-phase"] = {
    "web/index.html": (
        {"span": {"hunk_header": "@@ -1689,0 +1690,8 @@", "start": "+        <label class=\"mix-control\" for=\"tremolo-start-phase-degrees\">", "line_count": 8}},
        {"span": {"hunk_header": "@@ -1690,0 +1699 @@", "start": "+      <p class=\"hint\">Fractal Audio’s November 2026 Blocks Guide, printed p. 106, says Start Phase fixes the LFO cycle point when the effect is engaged; it publishes no numeric range, default, or implementation details. The 0–360° control is project-authored, and its engage reset defaults off to preserve free-running behavior. Trigger Threshold is a separate feature and is not implemented here.</p>", "line_count": 1}},
    ),
}

STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-tremolo-start-phase"] = {
    "web/index.html": (
        {"span": {"hunk_header": "@@ -1689,0 +1690,8 @@", "start": "+        <label class=\"mix-control\" for=\"tremolo-start-phase-degrees\">", "line_count": 8}},
        {"span": {"hunk_header": "@@ -1690,0 +1699 @@", "start": "+      <p class=\"hint\">Fractal Audio’s November 2026 Blocks Guide, printed p. 106, says Start Phase fixes the LFO cycle point when the effect is engaged; it publishes no numeric range, default, or implementation details. The 0–360° control is project-authored, and its engage reset defaults off to preserve free-running behavior. Trigger Threshold is a separate feature and is not implemented here.</p>", "line_count": 1}},
    ),
}

STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-global-mix-flanger"] = {
    "web/app.js": (
        {
            "span": {
                "hunk_context": "@@ -1916",
                "start": '+const flangerGlobalMixEnabled = document.querySelector("#flanger-global-mix-enabled");',
                "line_count": 3,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -7273",
                "start": "+  const globalMixEnabled = flangerGlobalMixEnabled.checked;",
                "line_count": 3,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -7318",
                "start": "-  flangerGlobalMixEnabled, flangerGlobalMixOffset]) {",
                "line_count": 2,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -15360",
                "start": "-  const previousControls = [flangerMix.value, flangerGlobalMixEnabled.checked,",
                "line_count": 4,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -15448",
                "start": "-      effectId: 15,",
                "line_count": 60,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -22218",
                "start": '-        if (new URLSearchParams(location.search).get("selftest") === "fractal-chorus-tempo") {',
                "line_count": 6,
            }
        },
    ),
}

STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-flanger-auto-depth"] = {
    "web/app.js": (
        {
            "span": {
                "hunk_context": "@@ -12488,0 +12489,18 @@",
                "start": "+    const bypassResetControl = manualThruZeroFlangerControls[16];",
                "line_count": 18,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -12581,0 +12600,3 @@",
                "start": "+    if (autoDepthControl.disabled) {",
                "line_count": 3,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -12582,0 +12604,3 @@",
                "start": "+    if (!autoDepthControl.disabled) {",
                "line_count": 3,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -12583,0 +12608,6 @@",
                "start": "+    if (!autoDepthControl.disabled) {",
                "line_count": 6,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -16383,0 +16414,18 @@",
                "start": "+    let barrierSequence = 0;",
                "line_count": 18,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -16399,0 +16448 @@",
                "start": "+      await waitForWorkletBarrier();",
                "line_count": 1,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -16401,0 +16451 @@",
                "start": "+      await waitForWorkletBarrier();",
                "line_count": 1,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -23192 +23242,8 @@",
                "start": "-        !manualTzfHint.includes(\"384 frames of path latency at 48 kHz\")) {",
                "line_count": 9,
            }
        },
    ),
}



PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-chromatic-pitch"] = {
    "web/app.js": (
        "-updateFractalChromaticHarmonizer();",
        "+updateFractalChromaticPitch();",
        "-async function runFractalChromaticHarmonizerBrowserSmokeTest(reference, captureView, captureBuffer) {",
        "+async function runFractalChromaticPitchBrowserSmokeTest(reference, captureView, captureBuffer) {",
    ),
    "web/audio-worklet.js": (
        '-EFFECTS.push("fractal-chromatic-harmonizer");',
        '+EFFECTS.push("fractal-chromatic-pitch");',
        '-  configureFractalChromaticHarmonizer(values) {',
        '+  configureFractalChromaticPitch(values) {',
        '-    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 24) {',
        '+    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 40) {',
        '-    this.module._tf_chain_set_fractal_chromatic_harmonizer(',
        '+    this.module._tf_chain_set_fractal_chromatic_pitch(',
        {
            "span": {
                "start": '+    const index = EFFECTS.indexOf("fractal-chromatic-pitch");',
                "line_count": 10,
            }
        },
        "+                   index === EFFECTS.indexOf(\"fractal-chromatic-pitch\") ||",
        '-    } else if (message.type === "fractal-chromatic-harmonizer" && this.ready) {',
        '+    } else if (message.type === "fractal-chromatic-pitch" && this.ready) {',
        '+      this.configureFractalChromaticPitch(message.value);',
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {
            "span": {
                "start": "+- [x] **Fractal FM9-family Dual/Quad/Quad Chromatic Delay pitch:** project-authored fixed-interval modes are integrated at Pitch picker ID 112. Each voice has Shift, Detune, Level, Pan, Delay, Feedback, and a project-authored tempo-division menu. Dual feedback is pre-shifter and cross-fed; plain Quad has no feedback; Quad Chromatic Delay has separate post-shifter feedback lines per active voice. Native tests verify cumulative Dual pitch repeats, Quad's lack of feedback, tempo/manual-time equivalence, bounds, and no `process()` allocations. The focused HeadlessChrome/WASM test verifies the categorized picker and actual Play output using local prerecorded guitar DI. `make windows-cross-build` passes. At 48 kHz stereo/128-frame callbacks on Ryzen 9 5950X, p50/p95/p99/p99.9/max CPU use is Dual 0.20/0.39/0.52/0.85/2.92%, Quad 0.34/0.59/0.72/0.97/2.24%, and 60 ms/four-voice Quad Chromatic Delay 0.46/0.69/0.94/1.38/12.44% of the 2.667 ms callback; no deadline misses were observed. Native memory is 822,384 B (four 60 ms lines), and focused browser memory is 787,692 B (one 60 ms line). FM9-family guide applicability remains unconfirmed: the official FM9 Downloads page says the Blocks Guide covers Axe-Fx III/FM3, and firmware downloads name Original/Turbo but not Mark II Turbo; installed firmware is unknown. Manual listening, physical-unit comparison, verified input-note tracking, Detector Source, Formant Correction/Shift, Pitch Mix-page controls, and exact model/firmware applicability remain open. No Fractal DSP, control-law, or sound parity is claimed.",
                "line_count": 1,
            }
        },
    ),
    "CMakeLists.txt": (
        "+    src/effects/fractal_chromatic_pitch.cpp",
        "+    add_executable(tabletfx_fractal_chromatic_pitch_tests",
        "+        tests/test_fractal_chromatic_pitch.cpp)",
        "+    target_link_libraries(tabletfx_fractal_chromatic_pitch_tests PRIVATE tabletfx_core)",
        "+    add_test(NAME tabletfx_fractal_chromatic_pitch_tests",
        "+        COMMAND tabletfx_fractal_chromatic_pitch_tests)",
        "+add_executable(tabletfx_fractal_chromatic_pitch_bench",
        "+    apps/fractal_chromatic_pitch_bench.cpp)",
        "+target_link_libraries(tabletfx_fractal_chromatic_pitch_bench PRIVATE tabletfx_core)",
    ),
    "include/tabletfx/effects.hpp": (
        '+#include "tabletfx/effects/fractal_chromatic_pitch.hpp"',
    ),
    "research-state.json": (
        {"span": {
            "start": '+      "name": "Fractal FM9 Mark II Turbo — Chromatic Pitch",',
            "start_offset": -1,
            "end": "+    },",
            "end_after_start": True,
        }},
    ),
    "scripts/checkpoint_line_selectors.py": (
        {
            "span": {
                "start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-chromatic-pitch"] = {',
                "end": "+}",
                "end_after_start": True,
            }
        },
    ),
    "scripts/publish_checkpoint.py": (
        {"span": {
            "start": "+FRACTAL_CHROMATIC_PITCH_CHECKPOINT_PATHS = (",
            "line_count": 49,
        }},
    ),
    "scripts/test_checkpoint_line_selectors.py": (
        {"span": {
            "start": "+class FractalChromaticPitchSelectorTests(unittest.TestCase):",
            "end": '+        self.assertNotIn("fractal-flanger-auto-depth", selected)',
            "end_after_start": True,
        }},
    ),
    "scripts/run_cmake.py": (
        '+              "bench-fractal-chromatic-pitch",',
        '+    elif action == "bench-fractal-chromatic-pitch":',
        "+        bench_fractal_chromatic_pitch(cmake)",
        {"span": {
            "start": "+def bench_fractal_chromatic_pitch(cmake: str) -> None:",
            "end": "+    run([str(executable)])",
            "end_after_start": True,
        }},
    ),
    "apps/offline_render.cpp": (
        "+    bool fractal_chromatic_pitch_enabled = false;",
        "+    tabletfx::FractalChromaticPitchParameters fractal_chromatic_pitch{};",
        '+        if (key == "--fractal-chromatic-pitch") {',
        "+            options.fractal_chromatic_pitch_enabled = true;",
        "+            continue;",
        "+        }",
        '+        if (key == "--fractal-chromatic-pitch-mode") {',
        "+            if (i + 1 >= argc) {",
        "+                throw std::invalid_argument(\"Missing value for \" + std::string(key));",
        "+            }",
        "+            const std::string_view value(argv[++i]);",
        '+            if (value == "dual") {',
        "+                options.fractal_chromatic_pitch.mode =",
        "+                    tabletfx::FractalChromaticPitchMode::Dual;",
        '+            } else if (value == "quad") {',
        "+                options.fractal_chromatic_pitch.mode =",
        "+                    tabletfx::FractalChromaticPitchMode::Quad;",
        '+            } else if (value == "quad-delay") {',
        "+                options.fractal_chromatic_pitch.mode =",
        "+                    tabletfx::FractalChromaticPitchMode::QuadDelay;",
        "+            } else {",
        "+                throw std::invalid_argument(",
        '+                    "Fractal Chromatic Pitch mode must be dual, quad, or quad-delay");',
        "+            }",
        "+            options.fractal_chromatic_pitch_enabled = true;",
        "+            continue;",
        "+        }",
        "+    if (options.fractal_chromatic_pitch_enabled) {",
        "+        effects.push_back(std::make_unique<tabletfx::FractalChromaticPitch>(",
        "+            static_cast<float>(sample_rate), options.fractal_chromatic_pitch));",
        "+    }",
        '+                   " [--fractal-chromatic-pitch (project-authored pitch shifter)]"',
        '+                   " [--fractal-chromatic-pitch-mode dual|quad|quad-delay]"',
    ),
    "brand/FRACTAL.md": (
        "-Tracking choices, Formant Correction, or the distinct Quad Chromatic Delay",
        "-feedback-after-shift topology. Per-voice delay controls do not establish that",
        "-missing Quad Chromatic Delay behavior. Tracking quality and formant behavior",
        "-remain unverified.",
        "+Tracking choices, or Formant Correction. The existing",
        "+`FractalChromaticHarmonizer` implements Quad Chromatic Delay's feedback-after-",
        "+shift topology, with a separate post-shift feedback path per voice. The new",
        "+`FractalChromaticPitch` implementation adds Dual mode's cross-coupled",
        "+pre-shifter feedback path. Native tests exercise both project-authored feedback",
        "+behaviors. They do not establish Fractal DSP, settings, tracking quality, or",
        "+sound parity. Formant behavior and tracking quality remain unverified.",
    ),
    "make/effects.mk": (
        {"span": {
            "start": "+.PHONY: test-fractal-chromatic-pitch web-test-fractal-chromatic-pitch web-smoke-fractal-chromatic-pitch bench-fractal-chromatic-pitch",
            "line_count": 12,
        }},
    ),
    "make/publish.mk": (
        "+PUBLISH_CHECKPOINTS += fractal-chromatic-pitch",
        {"span": {
            "start": "+.PHONY: test-fractal-chromatic-pitch-selector publish-fractal-chromatic-pitch-safe-plan",
            "line_count": 4,
        }},
        {"span": {
            "start": "+.PHONY: isolated-fractal-chromatic-pitch-plan isolated-fractal-chromatic-pitch-publish",
            "line_count": 5,
        }},
    ),
    "scripts/test_offline_cli.py": (
        {"span": {
            "start": "+def check_fractal_chromatic_pitch(executable: Path) -> None:",
            "line_count": 84,
        }},
        "+    check_fractal_chromatic_pitch(args.executable.resolve())",
    ),
}


PARTIAL_CHECKPOINT_LINE_SELECTORS["effect-runtime-142-145"] = {
    "src/web/wasm_chain.cpp": (
        {"span": {"start": '+#include "tabletfx/effects/prime_eleven_reverb.hpp"', "line_count": 3}},
        {"span": {"start": "-        return effects_.size() + 48; // Optional IDs 140–141 include Acoustic Simulator.", "line_count": 1}},
        {"span": {"start": "+        return effects_.size() + 52; // Optional IDs 140–145 are exposed in this runtime checkpoint.", "line_count": 1}},
        {"span": {"start": "+TABLETFX_WASM_EXPORT void tf_chain_set_prime_eleven_reverb(", "line_count": 9}},
        {"span": {"start": "+TABLETFX_WASM_EXPORT void tf_chain_set_reverse_reverb(", "line_count": 12}},
        {"span": {"start": "+TABLETFX_WASM_EXPORT void tf_chain_set_barber_pole_phaser(", "line_count": 11}},
    ),
    "web/app.js": (
        {"span": {"start": "+  \"Heliosphere-Inspired Delay · project-authored\",", "line_count": 1}},
        {"span": {"start": "+  \"Eleven Reverb · project-authored HeadRush Prime control-role coverage\",", "line_count": 3}},
        '-  if (EFFECT_NAMES.length !== 144 || effectRows.length !== 144) {',
        '-    throw new Error(`Expected 144 effect entries in the current picker; got ${EFFECT_NAMES.length}/${effectRows.length}.`);',
        '-  if (EFFECT_NAMES.length !== 146 || effectRows.length !== 146) {',
        '-  if (EFFECT_NAMES.length !== 146 || effectRows.length !== 146) {',
        '-  if (EFFECT_NAMES.length !== 146 || effectRows.length !== 146) {',
        '-    throw new Error(`Expected 146 effect entries in the current picker; got ${EFFECT_NAMES.length}/${effectRows.length}.`);',
        '-    throw new Error(`Expected 146 effect entries in the current picker; got ${EFFECT_NAMES.length}/${effectRows.length}.`);',
        '-    throw new Error(`Expected 146 effect entries in the current picker; got ${EFFECT_NAMES.length}/${effectRows.length}.`);',
        '+  const expectedEffectCount = EFFECT_NAMES.length;',
        '+  const expectedEffectCount = EFFECT_NAMES.length;',
        '+  const expectedEffectCount = EFFECT_NAMES.length;',
        '+  const expectedEffectCount = EFFECT_NAMES.length;',
        '+  if (effectRows.length !== expectedEffectCount || effectMemory.length !== expectedEffectCount) {',
        '+  if (effectRows.length !== expectedEffectCount || effectMemory.length !== expectedEffectCount) {',
        '+  if (effectRows.length !== expectedEffectCount || effectMemory.length !== expectedEffectCount) {',
        '+  if (effectRows.length !== expectedEffectCount || effectMemory.length !== expectedEffectCount) {',
        '+    throw new Error(`Effect registry, rendered picker, and WASM counts differ: names=${expectedEffectCount}, rows=${effectRows.length}, wasm=${effectMemory.length}.`);',
        '+    throw new Error(`Effect registry, rendered picker, and WASM counts differ: names=${expectedEffectCount}, rows=${effectRows.length}, wasm=${effectMemory.length}.`);',
        '+    throw new Error(`Effect registry, rendered picker, and WASM counts differ: names=${expectedEffectCount}, rows=${effectRows.length}, wasm=${effectMemory.length}.`);',
        '+    throw new Error(`Effect registry, rendered picker, and WASM counts differ: names=${expectedEffectCount}, rows=${effectRows.length}, wasm=${effectMemory.length}.`);',
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {"start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["effect-runtime-142-145"] = {', "line_count": 37}},
    ),
    "scripts/publish_checkpoint.py": (
        {"span": {"start": "+EFFECT_RUNTIME_142_145_CHECKPOINT_PATHS = (", "end": "+)", "end_after_start": True}},
        {"span": {"start": '+    "effect-runtime-142-145": (', "end": "+    ),", "end_after_start": True}},
    ),
    "scripts/publish_isolated_checkpoint.py": (
        {"span": {"start": '+    "effect-runtime-142-145": (', "end": "+    ),", "end_after_start": True}},
        '+    "effect-runtime-142-145",',
    ),
    "make/publish.mk": (
        "+PUBLISH_CHECKPOINTS += effect-runtime-142-145",
        "+.PHONY: isolated-effect-runtime-142-145-plan isolated-effect-runtime-142-145-publish",
        "+isolated-effect-runtime-142-145-plan:",
        "+\t$(PYTHON) scripts/publish_isolated_checkpoint.py plan effect-runtime-142-145",
        "+isolated-effect-runtime-142-145-publish:",
        "+\t$(PYTHON) scripts/publish_isolated_checkpoint.py publish effect-runtime-142-145",
    ),
}

PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-custom-shifter"] = {
    "web/index.html": (
        {"range": {"hunk_header": "@@ -271,0 +273 @@", "start_index": 0, "end_index": 1, "sha256": "08fc2eb69d2ddc28769454a7e00331a9c86ef60d1887e01331b9d5d8d1c4c61f"}},
        {"range": {"hunk_header": "@@ -342,0 +363,6 @@", "start_index": 0, "end_index": 6, "sha256": "48dd21776ee90926a123cfb90f351213a2699689e20025211ecbae47e34a30bc"}},
    ),
    "tests/test_fractal_custom_shifter.cpp": (
        {"range": {"hunk_header": "@@ -0,0 +1,245 @@", "start_index": 0, "end_index": 245, "sha256": "5f0e1d50510e139009ba9e195477e02826a524947be864b9a97e682a16b1839d"}},
    ),
    "src/effects/fractal_custom_shifter.cpp": (
        {"range": {"hunk_header": "@@ -0,0 +1,284 @@", "start_index": 0, "end_index": 284, "sha256": "e598585dc5a053b964e2e21cefc712b4cf42716b8f86e2be00b8f6db0ae3b8e0"}},
    ),
    "src/web/wasm_chain.cpp": (
        {"range": {"hunk_header": "@@ -50,0 +51 @@", "start_index": 0, "end_index": 1, "sha256": "1e00c55feddbd3771bef140d68d1f0a31d7ea265cc743c91fcd11b964d882f27"}},
        {"range": {"hunk_header": "@@ -516,0 +518 @@ public:", "start_index": 0, "end_index": 1, "sha256": "befa37a0684d59c6e60152052b37ac6d98be3159db300df5e74236dd096ff520"}},
        {"range": {"hunk_header": "@@ -946,0 +960,8 @@ public:", "start_index": 0, "end_index": 8, "sha256": "e395f4f97065a2916e9e32db4a0f5560e27967f103733d1be82ed212ae11f03b"}},
        {"range": {"hunk_header": "@@ -1501,0 +1528,7 @@ public:", "start_index": 0, "end_index": 7, "sha256": "4a5e7157c5bff62cd23a6506c21af43c336b41c5e6c5d2540726b4fef8251ed6"}},
        {"range": {"hunk_header": "@@ -1642,0 +1676,3 @@ public:", "start_index": 0, "end_index": 3, "sha256": "192a143b2786a85b759851865094ba4be10b8c743c5ef3eea77cdc8e3270d3f2"}},
        {"span": {"start": "+    void configure_fractal_custom_shifter(", "line_count": 40}},
        {"span": {"start": "+            fractal_custom_shifter_ =", "line_count": 3}},
        {"span": {"start": "+        return fractal_custom_shifter_->configure(", "line_count": 3}},
        {"range": {"hunk_header": "@@ -5056,0 +5198 @@ public:", "start_index": 0, "end_index": 1, "sha256": "aaaf1a8e538790638c3060ba0ce5160ad07eea74c94397101ec823aba81931e1"}},
        {"range": {"hunk_header": "@@ -5385,0 +5533,6 @@ public:", "start_index": 0, "end_index": 6, "sha256": "d798b8570c3e4cf77eee3786f32af6d717dd61e41c809003df54919a616bae81"}},
        {"span": {"start": "+    std::unique_ptr<tabletfx::effects::FractalCustomShifter>", "line_count": 4}},
        {"range": {"hunk_header": "@@ -7152,0 +7359,7 @@ TABLETFX_WASM_EXPORT void tf_chain_set_fractal_diatonic_voice(", "start_index": 0, "end_index": 7, "sha256": "8104c64b6f375be5eea95620940a46f2b0dd2b009f487bb5a5ec7acba0bf2207"}},
    ),
    "scripts/web.py": (
        {"range": {"hunk_header": "@@ -186,0 +190 @@ def build_web() -> None:", "start_index": 0, "end_index": 1, "sha256": "428373d2694552dbc9401a0a3cd4f2f21be43dd43db5091f5f9d2a21304a406e"}},
        {"range": {"hunk_header": "@@ -357,0 +369 @@ def build_web() -> None:", "start_index": 0, "end_index": 1, "sha256": "80bfa37a22de3cde2c65bba7dbe9ce855652e864557e8c8ce59bf9e3044d208a"}},
        {"range": {"hunk_header": "@@ -858,0 +891 @@ def browser_test(*, volume_pan_only: bool = False, stereo_filter_only: bool = Fa", "start_index": 0, "end_index": 1, "sha256": "23e71e83fcf490aa903fbb9e5aae970b11cc0ba6dbaaf3b073bd9ae49fffbd48"}},
        {"range": {"hunk_header": "@@ -919 +953,3 @@ def browser_test(*, volume_pan_only: bool = False, stereo_filter_only: bool = Fa", "start_index": 2, "end_index": 3, "sha256": "cec42a441c619efd85f731e2fd14041e31cd4f914ff4dcb880f3b096cd713156"}},
        {"range": {"hunk_header": "@@ -933 +973,2 @@ def browser_test(*, volume_pan_only: bool = False, stereo_filter_only: bool = Fa", "start_index": 1, "end_index": 2, "sha256": "d4291e02cb94dde22a6f0781ebf80f94be047ffa1a1d1a44c0170bae645dc40f"}},
        {"range": {"hunk_header": "@@ -1591,0 +1638,2 @@ def browser_test(*, volume_pan_only: bool = False, stereo_filter_only: bool = Fa", "start_index": 0, "end_index": 2, "sha256": "32be5eb95df62a81f73d9c0298ab353c9f84d391952bec7f6f765fef58d086dd"}},
        {"range": {"hunk_header": "@@ -1915,0 +1968,3 @@ def browser_test(*, volume_pan_only: bool = False, stereo_filter_only: bool = Fa", "start_index": 0, "end_index": 3, "sha256": "5e37584c933901f96f6f2c5f16a648c86e67825e2898b94f94c5d1d0809feeb3"}},
        {"range": {"hunk_header": "@@ -2023,0 +2087 @@ def main() -> None:", "start_index": 0, "end_index": 1, "sha256": "a04463828fad8ad3bd6769740313ad3ad99d79b374b033f16d36a34b86a5f555"}},
        {"range": {"hunk_header": "@@ -2188,0 +2263,2 @@ def main() -> None:", "start_index": 0, "end_index": 2, "sha256": "47161be68094c86694916da82e0647af6152a40930cd0342b84b5abe28076cc4"}},
    ),
    "scripts/test_fractal_custom_shifter_publish_selector.py": (
        {"span": {"start": "+#!/usr/bin/env python3", "line_count": 197}},
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {"start": "+PARTIAL_CHECKPOINT_LINE_SELECTORS[\"fractal-custom-shifter\"] = {", "line_count": 201}},
    ),
    "scripts/benchmark_fractal_custom_shifter.py": (
        {"range": {"hunk_header": "@@ -0,0 +1,22 @@", "start_index": 0, "end_index": 22, "sha256": "7344ab391e75ceaea8c56eb6102d74ddc3e4f47c5f99deb0cf18a23cac65cd4f"}},
    ),
    "make/publish.mk": (
        {"span": {"start": "+PUBLISH_CHECKPOINTS += fractal-custom-shifter", "line_count": 1}},
    ),
    "make/effects.mk": (
        {"span": {"start": "+.PHONY: test-fractal-custom-shifter", "line_count": 1}},
        {"span": {"start": "+test-fractal-custom-shifter:", "line_count": 2}},
    ),
    "include/tabletfx/effects/fractal_custom_shifter.hpp": (
        {"range": {"hunk_header": "@@ -0,0 +1,114 @@", "start_index": 0, "end_index": 114, "sha256": "954cf3cfa0ba43e93895bb91bb615d53f340598d8d1f19790617045d8025375f"}},
    ),
    "brand/FRACTAL.md": (
        {"span": {"start": "-### Custom Shifter — documented gap, not implemented", "line_count": 43}},
    ),
    "scripts/publish_isolated_checkpoint.py": (
        {"span": {"start": "+    \"fractal-custom-shifter\": (", "line_count": 28}},
        {"span": {"start": "+    \"fractal-custom-shifter\",", "line_count": 1}},
        {"span": {"start": "+    if checkpoint in ISOLATED_CHECKPOINT_PATHS:", "line_count": 10}},
    ),
    "scripts/publish_checkpoint.py": (
        {"span": {"start": '+    "fractal-custom-shifter": (', "line_count": 4}},
        {"span": {"start": '+FRACTAL_CUSTOM_SHIFTER_NAME = "Fractal FM9 Mark II Turbo — Custom Shifter"', "line_count": 171}},
        {"span": {"start": "+            if checkpoint == \"fractal-custom-shifter\" and path == \"research-state.json\":", "line_count": 6}},
        {"span": {"start": "+        if checkpoint == \"fractal-custom-shifter\" and path == \"research-state.json\":", "line_count": 3}},
    ),
    "Makefile": (
        {"range": {"hunk_header": "@@ -99,0 +101,12 @@ web-test-mercator-distortion: test web-build", "start_index": 4, "end_index": 5, "sha256": "01c34704d194ebbc2f5b275baff4754ab1586ba961f0274d708ac58333abf87a"}},
        {"range": {"hunk_header": "@@ -99,0 +101,12 @@ web-test-mercator-distortion: test web-build", "start_index": 5, "end_index": 6, "sha256": "a31b99ed8a675162b997de9505a7eb28882968088d05a6058140a54bd8ed16f6"}},
        {"range": {"hunk_header": "@@ -99,0 +101,12 @@ web-test-mercator-distortion: test web-build", "start_index": 6, "end_index": 7, "sha256": "2534eb12b0998884df21b3209b6e463e629de73ed2efe4e66cc43331e38a8dda"}},
        {"range": {"hunk_header": "@@ -99,0 +101,12 @@ web-test-mercator-distortion: test web-build", "start_index": 7, "end_index": 8, "sha256": "4e3cf60495dca6411d155372c42aa62f07a6f0c5792f016cff361dd7a3965b20"}},
        {"range": {"hunk_header": "@@ -99,0 +101,12 @@ web-test-mercator-distortion: test web-build", "start_index": 8, "end_index": 9, "sha256": "02124492b84a3fd37c4af6fee3d66c3956feab950ac62d8df41942e75a15db74"}},
        {"range": {"hunk_header": "@@ -99,0 +101,12 @@ web-test-mercator-distortion: test web-build", "start_index": 9, "end_index": 10, "sha256": "090d521a7bcb50df51135ad81bfb482b1ebca1d90399b852cb166156ee62dc46"}},
        {"range": {"hunk_header": "@@ -99,0 +101,12 @@ web-test-mercator-distortion: test web-build", "start_index": 10, "end_index": 11, "sha256": "1dcc288e0523a46a843eb15cc671b0b619f459b777cffa0026569d03ee3b57c8"}},
    ),
    "CMakeLists.txt": (
        {"range": {"hunk_header": "@@ -73,0 +75 @@ add_library(tabletfx_core", "start_index": 0, "end_index": 1, "sha256": "f0922977e966ddfbb44c5bd204de30aea7483120e212500164621e9324561b59"}},
        {"range": {"hunk_header": "@@ -689,0 +719,6 @@ add_test(NAME tabletfx_prime_global_eq_tests COMMAND tabletfx_prime_global_eq_te", "start_index": 0, "end_index": 6, "sha256": "815104a576c4a9fa10affb2c61de3d6a81208f2cc89194bcc5286039635024b0"}},
    ),
    "EFFECTS_MATRIX.md": (
        {"range": {"hunk_header": "@@ -5 +4 @@", "start_index": 0, "end_index": 2, "sha256": "f8d796062b043927a25db7bc724db2b3f9b77276c6d00b3766a54a046a4d5a6e"}},
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {"range": {"hunk_header": "@@ -1232,0 +1258,8 @@ The six records below compare named effect capabilities and exposed controls. Th", "start_index": 0, "end_index": 8, "sha256": "a7233c4d90bf18aa367a7bee8ab489ad83e5f84f65b2aaa9ee7da303a969ca03"}},
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {"range": {"hunk_header": "@@ -14,0 +15,8 @@ Project-wide completion remains open until documented high-priority gaps are eit", "start_index": 0, "end_index": 8, "sha256": "de523204febdf1c0e88de02e3afd9e7984e6797ec44eb5e4c5791d65e554a7c0"}},
    ),
    "LATENCY_AND_QUALITY.md": (
        {"range": {"hunk_header": "@@ -1467,5 +1508 @@ At 48 kHz stereo, the native effect reports 1,536,376 B of state and the prepare", "start_index": 5, "end_index": 6, "sha256": "7ed6f672e91c62d519cd5fa52fe9e0433add37da08947974e0c453e25169846b"}},
        {"range": {"hunk_header": "@@ -1473 +1510 @@ Tone Master Pro Model Guide v1.1.100 / Rev. A, printed p. 34, names Rate, Intens", "start_index": 1, "end_index": 2, "sha256": "6170499742400eb6bb74d653c61560f7066c172f5fdb4bc1865b00ef634f941f"}},
        {"range": {"hunk_header": "@@ -1475,10 +1512 @@ Tone Master Pro Model Guide v1.1.100 / Rev. A, printed p. 34, names Rate, Intens", "start_index": 10, "end_index": 11, "sha256": "61894b6ec23328ab78388fa9a73a6ceb5d0c9dfcba61bbf8e838cbb0385f402d"}},
        {"range": {"hunk_header": "@@ -1487,0 +1516 @@ The highest measured maximum was 1.5964% of the desktop callback deadline. These", "start_index": 0, "end_index": 1, "sha256": "5d854cab6016b9eb3c5e32ca9554e1270d432f297dabfb7108155126b03d938f"}},
    ),
    "RESEARCH.md": (
        {"range": {"hunk_header": "@@ -1007,0 +1019,12 @@ Sources: [Tone Master Pro Model Guide v1.1.100 / Rev. A](https://www.fmicassets.", "start_index": 0, "end_index": 12, "sha256": "82f1e4071c0dc4c2530ca0ec369b25bf59480a49a392be371cefef84c29b0d4d"}},
    ),
    "web/app.js": (
        {"span": {"start": "+const fractalCustomShifterRoot = document.querySelector(", "line_count": 159}},
        {"span": {"start": "+    if (new URLSearchParams(location.search).get(\"selftest\") ===", "line_count": 4}},
        {"span": {"start": "+      if (new URLSearchParams(location.search).get(\"selftest\") === \"fractal-custom-shifter\") {", "line_count": 18}},
    ),
    "web/audio-worklet.js": (
        {"range": {
            "hunk_header": '@@ -69,0 +70 @@ EFFECTS.push("acoustic-simulator");',
            "start_index": 0, "end_index": 1,
            "sha256": "7cc72a11f9d38b88c941a57653e8f2a2cb0a8914ca5dc03be1f8f9a727e6c412",
        }},
        {"range": {
            "hunk_header": "@@ -1548 +1595,3 @@ class TabletFxProcessor extends AudioWorkletProcessor {",
            "start_index": 0, "end_index": 1,
            "sha256": "1922597a0bd12124d0c4a1c9232a6ea3cd43c1b6b52e410c3daf21c3cde48a44",
        }},
        {"range": {
            "hunk_header": "@@ -1548 +1595,3 @@ class TabletFxProcessor extends AudioWorkletProcessor {",
            "start_index": 2, "end_index": 3,
            "sha256": "3b7ac7537afb67559e2bc22265968de712c094d810fe63e44d0a4414096b43c5",
        }},
        {"range": {
            "hunk_header": "@@ -1548 +1595,3 @@ class TabletFxProcessor extends AudioWorkletProcessor {",
            "start_index": 3, "end_index": 4,
            "sha256": "4423b7712336ad00c75de72d772add874975b6f86bd9db69e5b1651a3391d7e2",
        }},
        {"range": {
            "hunk_header": "@@ -2065,0 +2121,16 @@ class TabletFxProcessor extends AudioWorkletProcessor {",
            "start_index": 0, "end_index": 16,
            "sha256": "c0c0e2f5b78727da0db0a39d0d565d2304d750009bcdf69e22cedd4a8abf85be",
        }},
    ),
}


STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-custom-shifter"] = {
    "EFFECTS_MATRIX.md": (
        {"range": {"hunk_header": "@@ -5 +5 @@", "start_index": 0, "end_index": 2, "sha256": "f8d796062b043927a25db7bc724db2b3f9b77276c6d00b3766a54a046a4d5a6e"}},
    ),
    "LATENCY_AND_QUALITY.md": (
        {"range": {"hunk_header": "@@ -1472,0 +1473 @@ Tone Master Pro Model Guide v1.1.100 / Rev. A, printed p. 34, names Rate, Intens", "start_index": 0, "end_index": 1, "sha256": "7ed6f672e91c62d519cd5fa52fe9e0433add37da08947974e0c453e25169846b"}},
        {"range": {"hunk_header": "@@ -1474,0 +1476 @@ Tone Master Pro Model Guide v1.1.100 / Rev. A, printed p. 34, names Rate, Intens", "start_index": 0, "end_index": 1, "sha256": "6170499742400eb6bb74d653c61560f7066c172f5fdb4bc1865b00ef634f941f"}},
        {"range": {"hunk_header": "@@ -1485,0 +1488 @@ Tone Master Pro Model Guide v1.1.100 / Rev. A, printed p. 34, names Rate, Intens", "start_index": 0, "end_index": 1, "sha256": "61894b6ec23328ab78388fa9a73a6ceb5d0c9dfcba61bbf8e838cbb0385f402d"}},
        {"range": {"hunk_header": "@@ -1487,0 +1491 @@ The highest measured maximum was 1.5964% of the desktop callback deadline. These", "start_index": 0, "end_index": 1, "sha256": "5d854cab6016b9eb3c5e32ca9554e1270d432f297dabfb7108155126b03d938f"}},
    ),
    "Makefile": (
        {"span": {"start": "+.PHONY: web-test-fractal-custom-shifter", "line_count": 7}},
    ),
    "scripts/web.py": (
        {"range": {"hunk_header": "@@ -186,0 +187 @@ def build_web() -> None:", "start_index": 0, "end_index": 1, "sha256": "428373d2694552dbc9401a0a3cd4f2f21be43dd43db5091f5f9d2a21304a406e"}},
        {"range": {"hunk_header": "@@ -357,0 +359 @@ def build_web() -> None:", "start_index": 0, "end_index": 1, "sha256": "80bfa37a22de3cde2c65bba7dbe9ce855652e864557e8c8ce59bf9e3044d208a"}},
        {"range": {"hunk_header": "@@ -858,0 +861 @@ def browser_test(*, volume_pan_only: bool = False, stereo_filter_only: bool = Fa", "start_index": 0, "end_index": 1, "sha256": "23e71e83fcf490aa903fbb9e5aae970b11cc0ba6dbaaf3b073bd9ae49fffbd48"}},
        {"range": {"hunk_header": "@@ -920,0 +924 @@ def browser_test(*, volume_pan_only: bool = False, stereo_filter_only: bool = Fa", "start_index": 0, "end_index": 1, "sha256": "cec42a441c619efd85f731e2fd14041e31cd4f914ff4dcb880f3b096cd713156"}},
        {"range": {"hunk_header": "@@ -934,0 +939 @@ def browser_test(*, volume_pan_only: bool = False, stereo_filter_only: bool = Fa", "start_index": 0, "end_index": 1, "sha256": "d4291e02cb94dde22a6f0781ebf80f94be047ffa1a1d1a44c0170bae645dc40f"}},
        {"range": {"hunk_header": "@@ -1591,0 +1597,2 @@ def browser_test(*, volume_pan_only: bool = False, stereo_filter_only: bool = Fa", "start_index": 0, "end_index": 2, "sha256": "32be5eb95df62a81f73d9c0298ab353c9f84d391952bec7f6f765fef58d086dd"}},
        {"range": {"hunk_header": "@@ -1915,0 +1923,3 @@ def browser_test(*, volume_pan_only: bool = False, stereo_filter_only: bool = Fa", "start_index": 0, "end_index": 3, "sha256": "5e37584c933901f96f6f2c5f16a648c86e67825e2898b94f94c5d1d0809feeb3"}},
        {"range": {"hunk_header": "@@ -2023,0 +2034 @@ def main() -> None:", "start_index": 0, "end_index": 1, "sha256": "a04463828fad8ad3bd6769740313ad3ad99d79b374b033f16d36a34b86a5f555"}},
        {"range": {"hunk_header": "@@ -2188,0 +2200,2 @@ def main() -> None:", "start_index": 0, "end_index": 2, "sha256": "47161be68094c86694916da82e0647af6152a40930cd0342b84b5abe28076cc4"}},
    ),
    "web/audio-worklet.js": (
        {"range": {"hunk_header": "@@ -69,0 +70 @@ EFFECTS.push(\"acoustic-simulator\");", "start_index": 0, "end_index": 1, "sha256": "7cc72a11f9d38b88c941a57653e8f2a2cb0a8914ca5dc03be1f8f9a727e6c412"}},
        {"range": {"hunk_header": "@@ -1548 +1548,0 @@ class TabletFxProcessor extends AudioWorkletProcessor {", "start_index": 0, "end_index": 1, "sha256": "1922597a0bd12124d0c4a1c9232a6ea3cd43c1b6b52e410c3daf21c3cde48a44"}},
        {"range": {"hunk_header": "@@ -1549,0 +1550,2 @@ class TabletFxProcessor extends AudioWorkletProcessor {", "start_index": 0, "end_index": 1, "sha256": "3b7ac7537afb67559e2bc22265968de712c094d810fe63e44d0a4414096b43c5"}},
        {"range": {"hunk_header": "@@ -1549,0 +1550,2 @@ class TabletFxProcessor extends AudioWorkletProcessor {", "start_index": 1, "end_index": 2, "sha256": "4423b7712336ad00c75de72d772add874975b6f86bd9db69e5b1651a3391d7e2"}},
        {"range": {"hunk_header": "@@ -2065,0 +2068,16 @@ class TabletFxProcessor extends AudioWorkletProcessor {", "start_index": 0, "end_index": 16, "sha256": "c0c0e2f5b78727da0db0a39d0d565d2304d750009bcdf69e22cedd4a8abf85be"}},
    ),
    "web/index.html": (
        {"range": {"hunk_header": "@@ -271,0 +272 @@", "start_index": 0, "end_index": 1, "sha256": "08fc2eb69d2ddc28769454a7e00331a9c86ef60d1887e01331b9d5d8d1c4c61f"}},
        {"range": {"hunk_header": "@@ -342,0 +344,6 @@", "start_index": 0, "end_index": 6, "sha256": "48dd21776ee90926a123cfb90f351213a2699689e20025211ecbae47e34a30bc"}},
    ),
}


def select_checkpoint_line_patch(
    checkpoint: str, path: str, diff: str,
) -> str | None:
    """Apply a checkpoint/path exact-line selector, or return None if absent."""
    operations = PARTIAL_CHECKPOINT_LINE_SELECTORS.get(checkpoint, {}).get(path)
    if operations is None:
        return None
    try:
        return select_exact_line_operations(diff, operations)
    except ValueError:
        staged_operations = STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS.get(
            checkpoint, {}
        ).get(path)
        if staged_operations is None:
            raise
        return select_exact_line_operations(diff, staged_operations)


def select_staged_checkpoint_line_patch(
    checkpoint: str, path: str, diff: str,
) -> str | None:
    """Validate a staged exact-line patch, using staged-specific hunks if needed."""
    operations = STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS.get(checkpoint, {}).get(path)
    if operations is None:
        return select_checkpoint_line_patch(checkpoint, path, diff)
    return select_exact_line_operations(diff, operations)
PARTIAL_CHECKPOINT_LINE_SELECTORS["porta-box424-effect"] = {
    "CMakeLists.txt": (
        "+    src/effects/porta_box424.cpp",
        {"span": {"start": "+add_executable(tabletfx_porta_box424_bench apps/porta_box424_bench.cpp)", "line_count": 2}},
        {"span": {"start": "+    add_executable(tabletfx_porta_box424_tests tests/test_porta_box424.cpp)", "line_count": 3}},
    ),
    "EFFECTS_MATRIX.md": (
        "+**Current picker additions and classifications (2026-12-01):** the categorized browser picker contains 143 effects (stable IDs 0–142). PortaBox 424 Inspired is project-authored at ID 142 / display number 143 in **Drive & fuzz**, disabled by default; it adds a distinct two-stage distortion implementation without claiming Line 6/JHS DSP, circuit, or sound parity. The earlier Porta Preamp remains at ID 73 / display 74 as separate control-role coverage and is not replaced. Acoustic Simulator is project-authored at ID 141 / display number 142 in **Instrument simulation**, disabled by default; its project-authored controls provide functional electric-to-acoustic-style coverage without HeadRush Prime/BOSS settings, DSP, or sound parity. Tesselator Delay is project-authored at ID 140 / display number 141 in **Delay**, disabled by default. Crisscross Delay is project-authored at ID 139 / display number 140 in **Delay**, disabled by default and web-only. Crystal Echoes is project-authored at ID 138 / display number 139 in **Pitch**, disabled by default. Dynamic Bloom Reverb is project-authored at ID 137 / display number 138 in **Reverb**, disabled by default. Heliosphere-Inspired Delay is project-authored at ID 136 / display number 137 in **Delay**, disabled by default. Nonlinear Reverb is project-authored at ID 135 / display number 136 in **Reverb**, disabled by default. Ratchet is project-authored at ID 134 / display number 135 in **Delay**, disabled by default. Stereo Harmonic Tremolo is project-authored at ID 133 / display number 134 in **Modulation**, disabled by default. The Fractal-family Ladder Filter / Touch-Ladder is project-authored at ID 132 / display number 133 in **Filters & wah**, disabled by default. The project-authored Two-Lane Glooper-Inspired Looper is ID 131 / display number 132 in **Loop & performance**, disabled by default; Two-Stage Fuzz is ID 130 / display number 131 in **Drive & fuzz**; Fractal-inspired Plex Verb is ID 129 / display number 130 in **Reverb**.",
        "+| `porta-box424-inspired` | Drive & fuzz | Line 6 Stadium v1.4 lists PortaBox 424 as a Mono/Stereo Distortion based on the JHS Pedals 424 Gain Stage; it names Gain 1, Gain 2, Bass, Treble, and Level, but publishes no numeric ranges/defaults, DSP, or latency. Project-authored second implementation at picker ID 142 / display 143, disabled by default: Gain 1/2 0–36 dB (defaults 8/4 dB), Bass/Treble −12…+12 dB (0 dB), Level −24…+12 dB (0 dB). Two soft-clipping stages and 220 Hz / 3 kHz tone shelves are project choices, not a modeled JHS circuit. Existing Porta Preamp ID 73 remains unchanged as separate control-role coverage. Native state 144 B, browser/WASM effect storage 136 B, zero added fixed latency; native allocation test, local DI browser Play/reset/bypass, Windows MinGW build, and isolated CPU benchmark are documented in `LATENCY_AND_QUALITY.md`. |",
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {"span": {"start": "+## Six-model effect audit and implementation checklist (2026-12-01)", "line_count": 40}},
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "+- [x] **Line 6 Stadium PortaBox 424:** record manufacturer controls and absent numeric specifications; keep the existing Porta Preamp ID 73 unchanged and register the separate project-authored two-stage variant at Drive & fuzz ID 142. Focused native tests, local prerecorded-DI browser Play/reset/bypass test, Windows MinGW build, memory reporting, and CPU benchmark pass. Hardware listening and target-device timing remain.",
        {"span": {"start": "+## Line 6 Helix Stadium XL — PortaBox 424 Inspired (2026-12-01)", "line_count": 6}},
    ),
    "LATENCY_AND_QUALITY.md": (
        {"span": {"start": "+## Line 6 Helix Stadium XL — PortaBox 424 Inspired (2026-12-01)", "line_count": 26}},
    ),
    "RESEARCH.md": (
        {"span": {"start": "+## Line 6 Helix Stadium XL — PortaBox 424 Inspired (2026-12-01)", "line_count": 7}},
    ),
    "make/effects.mk": (
        {"span": {"start": "+.PHONY: test-porta-box424 bench-porta-box424", "line_count": 13}},
    ),
    "make/publish.mk": (
        {"span": {"start": "+.PHONY: isolated-porta-box424-effect-plan isolated-porta-box424-effect-publish", "line_count": 5}},
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {"start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["porta-box424-effect"] = {', "end": "+}", "end_after_start": True}},
    ),
    "scripts/publish_checkpoint.py": (
        {"span": {"start": "+PORTA_BOX424_EFFECT_CHECKPOINT_PATHS = (", "line_count": 23}},
        {"span": {"start": '+CHECKPOINTS["porta-box424-effect"] = (', "line_count": 4}},
        {"span": {"start": '+PARTIAL_CHECKPOINT_CONTEXT["porta-box424-effect"] = {', "line_count": 3}},
    ),
    "scripts/run_cmake.py": (
        {"span": {"start": "+def bench_porta_box424(cmake: str) -> None:", "line_count": 11}},
        '+             "bench-porta-box424",',
        {"span": {"start": '+    elif action == "bench-porta-box424":', "line_count": 2}},
    ),
    "scripts/web.py": (
        '+        "_tf_chain_set_porta_box424",',
        '+        str(ROOT / "src" / "effects" / "porta_box424.cpp"),',
        '+                      porta_box424_only: bool = False,',
        '+                              or porta_box424_only',
        {"span": {"start": "+        elif porta_box424_only:", "line_count": 2}},
        '+        "test-porta-box424",',
        {"span": {"start": '+    elif action == "test-porta-box424":', "line_count": 2}},
    ),
    "src/web/wasm_chain.cpp": (
        '+#include "tabletfx/effects/porta_box424.hpp"',
        {"span": {"start": "+        porta_box424_ = std::make_unique<tabletfx::PortaBox424>(", "line_count": 2}},
        "+    bool porta_box424_enabled_ = false;",
        {"span": {"hunk_context": "@@ -909,0 +", "start": "+        if (index == 142U) {", "line_count": 5}},
        {"span": {"hunk_context": "@@ -1428,0 +", "start": "+        if (index == 142U) {", "line_count": 7}},
        "+        if (porta_box424_) porta_box424_->reset();",
        "+        if (porta_box424_) bytes += porta_box424_->memory_bytes();",
        {"span": {"hunk_context": "@@ -5264,0 +", "start": "+        if (index == 142U && porta_box424_) {", "line_count": 6}},
        "+        case 142U: return porta_box424_ != nullptr && porta_box424_enabled_;",
        {"span": {"start": "+    void configure_porta_box424(const float* values) noexcept {", "line_count": 10}},
        "+    std::unique_ptr<tabletfx::PortaBox424> porta_box424_;",
        {"span": {"start": "+TABLETFX_WASM_EXPORT void tf_chain_set_porta_box424(", "line_count": 9}},
    ),
    "web/app.js": (
        '+  "PortaBox 424 Inspired · project-authored two-stage distortion",',
        "+  portaBox424: [8, 4, 0, 0, 0],",
        {"span": {"start": '+  bassDb: document.querySelector("#porta-box424-bass"),', "line_count": 22}},
        {"span": {"hunk_context": "@@ -297", "start": "+async function runPortaBox424BrowserSmokeTest(reference, captureView, captureBuffer) {", "line_count": 126}},
        {"span": {"hunk_context": "@@ -27060,0 +", "start": '+    if (new URLSearchParams(location.search).get("selftest") === "porta-box424") {', "line_count": 3}},
        {"span": {"hunk_context": "@@ -2753", "start": "+      // PortaBox 424 local-DI browser route.", "line_count": 10}},
    ),
    "web/audio-worklet.js": (
        '+  EFFECTS.push("porta-box424");',
        '+                    index === EFFECTS.indexOf("porta-box424") ||',
        {"span": {"start": '+    } else if (message.type === "porta-box424" && this.ready) {', "line_count": 2}},
    ),
    "web/index.html": (
        '+        <label class="effect-row" data-category="drive"><input type="checkbox" data-effect="142"><span class="effect-number">143</span><span class="effect-name">PortaBox 424 Inspired · project-authored two-stage distortion</span><span class="effect-default">Gain 1 8 dB · Gain 2 4 dB · flat tone · 0 dB level · disabled by default</span><span class="effect-category-tag">Drive &amp; fuzz</span></label>',
        {"span": {"start": '+      <div class="effect-parameter-group" aria-label="PortaBox 424 controls">', "line_count": 11}},
    ),
}

PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-synth-bass-latency"] = {
    "make/effects.mk": (
        "+.PHONY: bench-fractal-three-voice-synth-bass",
        "+bench-fractal-three-voice-synth-bass:",
        "+\t$(PYTHON) scripts/run_cmake.py bench-fractal-three-voice-synth-bass",
        "+.PHONY: inspect-fractal-synth-bass-benchmark",
        "+inspect-fractal-synth-bass-benchmark:",
        "+\t$(PYTHON) scripts/inspect_fractal_synth_bass_benchmark.py",
    ),
    "make/publish.mk": (
        "+PUBLISH_CHECKPOINTS += fractal-synth-bass-latency",
        "+.PHONY: fractal-synth-bass-latency-plan fractal-synth-bass-latency-stage fractal-synth-bass-latency-publish",
        "+fractal-synth-bass-latency-plan:",
        "+\t$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint fractal-synth-bass-latency",
        "+fractal-synth-bass-latency-stage:",
        "+\t$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint fractal-synth-bass-latency",
        "+fractal-synth-bass-latency-publish:",
        "+\t$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint fractal-synth-bass-latency",
    ),
    "scripts/run_cmake.py": (
        {
            "span": {
                "hunk_context": "@@ -325,0 +339",
                "start": '+                 "bench-fractal-three-voice-synth-bass",',
                "line_count": 1,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -481,0 +499,2",
                "start": '+    elif action == "bench-fractal-three-voice-synth-bass":',
                "line_count": 2,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -615,0 +635,14",
                "start": "+def bench_fractal_three_voice_synth_bass(cmake: str) -> None:",
                "line_count": 14,
            }
        },
    ),
    "scripts/publish_checkpoint.py": (
        {
            "span": {
                "start": "+FRACTAL_SYNTH_BASS_LATENCY_CHECKPOINT_PATHS = (",
                "line_count": 18,
            }
        },
        {
            "span": {
                "start": '+PARTIAL_CHECKPOINT_HUNKS["fractal-synth-bass-latency"] = {',
                "line_count": 36,
            }
        },
        {
            "span": {
                "start": '+CHECKPOINTS["fractal-synth-bass-latency"] = (',
                "line_count": 4,
            }
        },
    ),
    "scripts/checkpoint_line_selectors.py": (
        {
            "span": {
                "start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-synth-bass-latency"] = {',
                "end": "+}",
                "end_after_start": True,
            }
        },
        {
            "span": {
                "start": '+STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-synth-bass-latency"] = {',
                "end": "+}",
                "end_after_start": True,
            }
        },
    ),
    "scripts/publish_checkpoint.py": (
        {
            "span": {
                "start": "+FRACTAL_SYNTH_BASS_LATENCY_CHECKPOINT_PATHS = (",
                "line_count": 18,
            }
        },
        {
            "span": {
                "start": '+PARTIAL_CHECKPOINT_HUNKS["fractal-synth-bass-latency"] = {',
                "line_count": 36,
            }
        },
        {
            "span": {
                "start": '+CHECKPOINTS["fractal-synth-bass-latency"] = (',
                "line_count": 4,
            }
        },
    ),
    "src/effects/fractal_three_voice_synth.cpp": (
        "-    bass_detector_count_ = std::min(",
        "-        bass_detector_count_ + 1U, kBassDetectorFrame);",
        "+        ++bass_detector_count_;",
        "+        if (bass_detector_count_ < kBassDetectorFrame) {",
        "+            return;",
        "+        }",
        "+        // Use the first complete window immediately. Waiting for an additional",
        "+        // hop before the first estimate adds avoidable onset latency, especially",
        "+        // for the lowest bass notes. Later estimates still follow the same hop.",
        "+        bass_detector_hop_count_ = 0U;",
        "+        bass_detected_frequency_hz_ = detect_bass_pitch();",
    ),
}
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-synth-bass-latency"] = {
    "scripts/run_cmake.py": (
        {
            "span": {
                "hunk_context": "@@ -325,0 +326",
                "start": '+                 "bench-fractal-three-voice-synth-bass",',
                "line_count": 1,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -481,0 +483,2",
                "start": '+    elif action == "bench-fractal-three-voice-synth-bass":',
                "line_count": 2,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -615,0 +619,14",
                "start": "+def bench_fractal_three_voice_synth_bass(cmake: str) -> None:",
                "line_count": 14,
            }
        },
    ),
}

PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-source-audit"] = {
    "make/publish.mk": (
        "+PUBLISH_CHECKPOINTS += fractal-source-audit",
        "+.PHONY: fractal-source-audit-plan fractal-source-audit-stage fractal-source-audit-publish",
        "+fractal-source-audit-plan:",
        "+\t$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint fractal-source-audit",
        "+fractal-source-audit-stage:",
        "+\t$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint fractal-source-audit",
        "+fractal-source-audit-publish:",
        "+\t$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint fractal-source-audit",
        "+.PHONY: inspect-fractal-source-audit-diff",
        "+inspect-fractal-source-audit-diff:",
        "+\t$(PYTHON) scripts/inspect_fractal_source_audit_diff.py",
    ),
    "scripts/publish_checkpoint.py": (
        {
            "span": {
                "start": "+FRACTAL_SOURCE_AUDIT_CHECKPOINT_PATHS = (",
                "end": "+    path: 0 for path in FRACTAL_SOURCE_AUDIT_CHECKPOINT_PATHS",
                "end_after_start": True,
            }
        },
    ),
    "scripts/checkpoint_line_selectors.py": (
        {
            "span": {
                "start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-source-audit"] = {',
                "end": "+}",
                "end_after_start": True,
            }
        },
        '+STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-source-audit"] = PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-source-audit"]',
    ),
    "scripts/test_checkpoint_line_selectors.py": (
        {
            "span": {
                "start": "+class FractalSourceAuditSelectorTests(unittest.TestCase):",
                "end": '+        self.assertNotIn("unrelated-note", selected)',
                "end_after_start": True,
            }
        },
    ),
}
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-source-audit"] = PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-source-audit"]


PARTIAL_CHECKPOINT_LINE_SELECTORS["prime-global-eq"] = {
    "make/effects.mk": (
        {"span": {"start": "+.PHONY: bench-prime-global-eq", "line_count": 3}},
        {"span": {"start": "+.PHONY: web-test-prime-global-eq", "line_count": 3}},
    ),
    "CMakeLists.txt": (
        "+    src/effects/prime_global_eq.cpp",
        "+add_executable(tabletfx_prime_global_eq_bench apps/prime_global_eq_bench.cpp)",
        "+target_link_libraries(tabletfx_prime_global_eq_bench PRIVATE tabletfx_core)",
        "+add_executable(tabletfx_prime_global_eq_tests tests/test_prime_global_eq.cpp)",
        "+target_link_libraries(tabletfx_prime_global_eq_tests PRIVATE tabletfx_core)",
        "+add_test(NAME tabletfx_prime_global_eq_tests COMMAND tabletfx_prime_global_eq_tests)",
    ),
    "make/publish.mk": (
        "+PUBLISH_CHECKPOINTS += prime-global-eq",
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {"start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["prime-global-eq"] = {', "line_count": 82}},
    ),
    "scripts/publish_checkpoint.py": (
        {"span": {"start": "+PRIME_GLOBAL_EQ_CHECKPOINT_PATHS = (", "line_count": 26}},
    ),
    "scripts/web.py": (
        "+                 prime_global_eq_only: bool = False,",
        '+        "_tf_chain_set_prime_global_eq_bus",',
        '+        "_tf_chain_set_prime_global_eq_output_bus",',
        '+        "_tf_chain_process_prime_global_eq",',
        '+        str(ROOT / "src" / "effects" / "prime_global_eq.cpp"),',
        {"span": {"start": "+        if prime_global_eq_only and prerecorded_guitar_source is None:", "line_count": 4}},
        "+        elif prime_global_eq_only:",
        '+            url = base_url + "/web/index.html?selftest=prime-global-eq"',
        "+        \"test-prime-global-eq\",",
        {"span": {"start": "+    elif action == \"test-prime-global-eq\":", "line_count": 2}},
    ),
    "scripts/run_cmake.py": (
        {"span": {"hunk_context": "@@ -235,0 +236,9 @@ def bench_fractal_flanger_vco(cmake: str) -> None:", "start": "+def bench_prime_global_eq(cmake: str) -> None:", "line_count": 9}},
        '-                   "bench-fractal-flanger-vco",',
        '+                  "bench-fractal-flanger-vco", "bench-prime-global-eq",',
        "+    elif action == \"bench-prime-global-eq\":",
        "+        bench_prime_global_eq(cmake)",
    ),
    "src/web/wasm_chain.cpp": (
        '+#include "tabletfx/effects/prime_global_eq.hpp"',
        "+          prime_global_eq_(static_cast<float>(sample_rate)),",
        {"span": {"hunk_context": "@@ -1197", "start": "+    void process_prime_global_eq() noexcept {", "line_count": 19}},
        "+        prime_global_eq_.reset();",
        {"span": {"hunk_context": "@@ -2384", "start": "+    void configure_prime_global_eq_bus(", "line_count": 27}},
        "+    tabletfx::effects::PrimeGlobalEq prime_global_eq_;",
        "+    std::uint32_t prime_global_eq_output_bus_ = 1U;",
        {"span": {"hunk_context": "@@ -5057", "start": "+TABLETFX_WASM_EXPORT void tf_chain_set_prime_global_eq_bus(", "line_count": 22}},
        {"span": {"hunk_context": "@@ -5093", "start": "+TABLETFX_WASM_EXPORT void tf_chain_process_prime_global_eq(void* opaque) noexcept {", "line_count": 6}},
    ),
    "web/app.js": (
        {"span": {"start": "+function makeDefaultPrimeGlobalEqParameters() {", "line_count": 17}},
        "+  primeGlobalEq: makeDefaultPrimeGlobalEqParameters(),",
        {"span": {"start": "+const primeGlobalEqBrowserProfile = document.querySelector(\"#prime-global-eq-browser-profile\");", "line_count": 4}},
        {"span": {"start": "+function appendPrimeGlobalEqRange(parent, id, title, min, max, step, initial, format) {", "line_count": 418}},
        {"span": {"start": "+      if (new URLSearchParams(location.search).get(\"selftest\") === \"prime-global-eq\") {", "line_count": 16}},
    ),
    "web/audio-worklet.js": (
        {"span": {"start": "+function configurePrimeGlobalEq(module, chain, parameters = {}) {", "line_count": 30}},
        "+      configurePrimeGlobalEq(module, this.chain, parameters.primeGlobalEq || {});",
        {"span": {"start": "+    } else if (message.type === \"prime-global-eq\" && this.ready) {", "line_count": 2}},
        {"span": {"hunk_context": "@@ -2089", "start": "+      module._tf_chain_process_prime_global_eq(chain);", "line_count": 1}},
        {"span": {"hunk_context": "@@ -2331", "start": "+    this.module._tf_chain_process_prime_global_eq(this.chain);", "line_count": 1}},
    ),
    "web/index.html": (
        {"span": {"start": "+      <section class=\"effect-parameter-group global-output-setting\" aria-labelledby=\"prime-global-eq-title\">", "line_count": 16}},
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "-| HeadRush Prime | Prime's product page lists PARA EQ and identifies it as inspired by Avid Custom Parametric EQ. Its Prime v5.0.0 User Guide separately documents a four-band Global EQ with EQ On, output Level, Low/High shelf-or-cut choices, and Low, Low Mid, High Mid, and High bands with frequency, gain, and quality/Q controls. | The reviewed Prime-specific sources do not provide the Para EQ block's control table/ranges or the Global EQ numeric limits. Do not substitute Global EQ settings for the effect block or use the detailed Pedalboard/Gigboard/MX5 effect list. [Prime product page](https://www.headrushfx.com/products/prime/) · [Prime User Guide v5.0.0](https://cdn.inmusicbrands.com/Software/SGEE/5/HeadRush%20Prime%20-%20User%20Guide%20-%20v5.0.0.pdf) |",
        "+| HeadRush Prime | The product page lists PARA EQ, inspired by Avid Custom Parametric EQ. Prime User Guide v5.0.0 §4.21 (p. 63) separately documents global four-band profiles for XLR and 1/4-inch outputs: EQ On, output Level, Low/High Shelf-or-Cut, and Low, Low Mid, High Mid, and High Frequency/Gain/Quality(Q) controls. The profiles apply globally across presets. | Numeric limits/defaults are unpublished. TabletFX implements two project-authored profiles as a browser output setting; the browser has one stereo output and applies the selected profile only. This is separate from the in-chain effect picker and does not model physical jack routing or headphone EQ. An official 2023 FAQ said there were no separate output EQs, but that predates and conflicts with Prime v1.0/v4.0/v5.0 manuals; the FAQ is stale for this feature. HeadRush lists a v5.2 guide, but its PDF was not readable in this review and v5.2-specific control continuity remains unverified. [Prime product page and downloads](https://www.headrushfx.com/products/prime/) · [Prime User Guide v5.0.0](https://cdn.inmusicbrands.com/Software/SGEE/5/HeadRush%20Prime%20-%20User%20Guide%20-%20v5.0.0.pdf) · [Older Prime FAQ, modified 2023-06-02](https://support.headrushfx.com/en/support/solutions/articles/69000839264-headrush-prime-faq-why-is-my-xlr-output-louder-than-my-1-4-) |",
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "-- [x] Classified Global EQ and Drum Machine outside the in-chain effect picker. Prime Global EQ is a four-band parametric EQ per XLR and 1/4-inch output set, with EQ On, Level, Low/High Shelf-or-Cut, and per-band Frequency/Gain/Quality controls; ranges/defaults are unstated. TabletFX ID 113 is an in-chain EQ, so independent output routing remains uncovered. Prime's Drum Machine is a separate rhythm source, not an effect; firmware v5.0 notes 16 kits and 134 styles/15 genres, and its guide documents transition, fill, accent, kit, and style controls without numeric ranges/defaults. v5.1 adds Remote control. Do not add it to the effect picker as part of this audit.",
        "+- [x] Classified Global EQ and Drum Machine outside the in-chain effect picker. Prime Global EQ is a four-band parametric EQ per XLR and 1/4-inch output set, with EQ On, Level, Low/High Shelf-or-Cut, and per-band Frequency/Gain/Quality controls; ranges/defaults are unstated. TabletFX ID 113 remains an in-chain EQ. Prime's Drum Machine is a separate rhythm source, not an effect; firmware v5.0 notes 16 kits and 134 styles/15 genres, and its guide documents transition, fill, accent, kit, and style controls without numeric ranges/defaults. v5.1 adds Remote control. Do not add it to the effect picker as part of this audit.",
        "-- [ ] Separate XLR/1/4-inch Global EQ routing remains a project gap distinct from in-chain EQ ID 113. Treat a future Drum Machine as a separate-source feature only, not an effect implementation.",
        "+- [x] Implemented separate project-authored XLR and 1/4-inch Prime Global EQ profiles as a browser output setting, outside the in-chain ID 113 EQ and effect picker. Each profile exposes four bands, EQ On, output Level, per-band Frequency/Gain/Q, and Low/High Shelf-or-Cut controls. Native `make test` passed 131/131 CTests; focused HeadlessChrome 151 Play/browser checks on local prerecorded Guitar-TECHS DI passed profile separation, −6 dB gain, reset, and zero-added-latency assertions. `make windows-cross-build` passed. On Ryzen 9 5950X, 48 kHz stereo/128 frames: state is 420 B, fixed latency is 0 frames, and enabled four-band EQ p95/p99 uses 0.106%/0.188% of the 2.667 ms callback; disabled p95/p99 is 0.025%/0.026%. Project ranges/defaults are not Prime specifications.",
    ),
    "research-state.json": (
        '-    "next_device": "Line 6 Helix Stadium XL",',
        '+    "next_device": "Fractal FM9 Mark II Turbo",',
        '-    "next_feature": "Continue with the Fractal FM9 Mark II Turbo three-oscillator Synth comparison and verify the existing project implementation against current manufacturer documentation. Then select the next exact-source gap that can add useful, accurately qualified model-specific controls.",',
        '+    "next_feature": "Finish the documented Tremolo Ducking control at the existing Modulation ID 15 by wiring its tested native implementation to the categorized browser/WASM control and validating Windows; then continue the exact-source gap audit. Do not duplicate the already-covered four-voice chromatic pitch function.",',
        {"span": {"hunk_context": "@@ -40,0 +41,5 @@", "start": "+    {", "line_count": 5}},
    ),
}


PARTIAL_CHECKPOINT_LINE_SELECTORS["fender-studio-delay-modulation"] = {
    "EFFECTS_MATRIX.md": (
        {"span": {"start_prefix": "-| `studio-pan-delay` | Project-authored fixed-time stereo delay with panned repeats.", "line_count": 2}},
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {"span": {"start_prefix": "-Its fixed 2-second stereo ring is allocated only when enabled:", "line_count": 2}},
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {"span": {"start_prefix": "-- [x] **Fender Tone Master Pro — Studio Delay Mod Rate/Depth/Mode and Spillover (project-authored, picker ID 123).**", "line_count": 2}},
    ),
    "LATENCY_AND_QUALITY.md": (
        {"span": {"start": "-## Fender Tone Master Pro Studio Pan Delay Modulation and Spillover — 2026-11-29", "line_count": 1}},
        {"span": {"start_prefix": "-The older Model Guide v1.1.100 / Rev. A, printed p. 50, names Mod Rate, Mod Depth, Mod Mode, and Spillover;", "line_count": 2}},
        {"span": {"start_prefix": "-The new state is held in the existing processor object and uses the existing two-second stereo ring.", "line_count": 4}},
        {"span": {"start_prefix": "-| Sine, depth 0 ms (baseline) |", "line_count": 7}},
        {"span": {"start_prefix": "+| Sine, depth 0 ms (baseline) |", "line_count": 9}},
        {"span": {"start_prefix": "-The active processor profiles show no clear modulation CPU increase above host timing variability at these percentiles;", "line_count": 1}},
    ),
    "include/tabletfx/effects/studio_pan_delay.hpp": (
        {"span": {"start_prefix": "- * range, or defaults. Triggered mode restarts its modulation phase on an input", "line_count": 6}},
        {"span": {"start_prefix": "-    float triggered_mod_sine_phase_ = 0.0F;", "line_count": 2}},
    ),
    "research-state.json": (
        {"span": {"hunk_context": "@@ -3463", "start_prefix": "-      \"project_controls\": \"Existing Delay picker ID 123 adds project-authored", "line_count": 2}},
        {"span": {"hunk_context": "@@ -3465", "start_prefix": "-        \"native\": \"make test passed", "line_count": 4}},
        {"span": {"hunk_context": "@@ -3468", "start_prefix": "-        \"benchmark\": \"Fresh make bench-studio-pan-delay", "line_count": 2}},
    ),
    "src/effects/studio_pan_delay.cpp": (
        {"span": {"start_prefix": "-            triggered_mod_sine_phase_ = 0.0F;", "line_count": 2}},
        {"span": {"start_prefix": "-    triggered_mod_sine_phase_ = 0.0F;", "line_count": 2}},
        {"span": {"start_prefix": "-           mod_mode_weights_[3U] * triggered_mod_sine_phase_;", "line_count": 2}},
        {"span": {"start_prefix": "-    const float next_triggered_sine =", "line_count": 8}},
        {"span": {"start_prefix": "-        normalize(triggered_mod_sine_phase_, triggered_mod_cosine_phase_);", "line_count": 1}},
    ),
    "tests/test_studio_pan_delay.cpp": (
        {"span": {"hunk_context": "@@ -538", "start_prefix": "+    const auto first_echo_frame = [](StudioDelayModMode mode) {", "line_count": 25}},
    ),
    "web/app.js": (
        {"span": {"start_prefix": "-                     DEFAULT_PARAMETERS.studioPanDelay.join(\",\") !==", "line_count": 2}},
        {"span": {"start_prefix": "+       if (new URLSearchParams(location.search).get(\"selftest\") === \"studio-pan-delay\") {", "line_count": 2}},
    ),
}
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fender-studio-delay-modulation"] = PARTIAL_CHECKPOINT_LINE_SELECTORS["fender-studio-delay-modulation"]

# Re-diffing the selected latency-table changes can express the removed blank
# separator as a deletion. Accept that exact blank line only in the staged
# verification view; it is absent from the worktree selection pass.
_studio_delay_staged_selectors = dict(
    PARTIAL_CHECKPOINT_LINE_SELECTORS["fender-studio-delay-modulation"]
)
_studio_delay_staged_latency = list(
    _studio_delay_staged_selectors["LATENCY_AND_QUALITY.md"]
)
_studio_delay_staged_latency.append(
    {"span": {"hunk_context": "@@ -1755", "start": "-", "line_count": 1}}
)
_studio_delay_staged_latency.append(
    {
        "span": {
            "hunk_header": "@@ -1755,9 +1756,10 @@ The new state is held in the existing processor object and uses the existing two",
            "start": "+",
            "start_occurrence": 2,
            "expected_start_count": 2,
            "line_count": 1,
        }
    }
)
_studio_delay_staged_selectors["LATENCY_AND_QUALITY.md"] = tuple(
    _studio_delay_staged_latency
)
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS[
    "fender-studio-delay-modulation"
] = _studio_delay_staged_selectors


PARTIAL_CHECKPOINT_LINE_SELECTORS["fender-prismatic-evidence"] = {
    "IMPLEMENTATION_CHECKLIST.md": (
        {"span": {"start_prefix": "-- [x] **Fender Tone Master Pro — Filter / Step Filter and Delay / Step Filter Delay.**", "line_count": 1}},
        {"span": {"start_prefix": "+- [x] **Fender Tone Master Pro — Filter / Step Filter and Delay / Step Filter Delay.**", "line_count": 1}},
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {"span": {"start_prefix": "-| [ ] | Delay / pitch / reverb | Tone Master Pro v1.8.45 Prismatic Delay, Cirrostratus Synthverb, and Spectral Reverb; current listed firmware v1.8.85", "line_count": 1}},
        {"span": {"start_prefix": "+| [ ] | Delay / pitch / reverb | Tone Master Pro v1.8.45 Prismatic Delay, Cirrostratus Synthverb, and Spectral Reverb; current listed firmware v1.8.87 (2026-11-23)", "line_count": 1}},
    ),
    "make/publish.mk": (
        {"span": {"start_prefix": "+.PHONY: isolated-fender-prismatic-evidence-plan test-fender-prismatic-evidence-selector", "end": "+\t$(PYTHON) scripts/test_checkpoint_line_selectors.py FenderPrismaticEvidenceSelectorTests", "end_after_start": True}},
    ),
    "research-state.json": (
        {"span": {"start_prefix": '-  "updated": "', "line_count": 1}},
        {"span": {"start_prefix": '+  "updated": "', "line_count": 1}},
        {
            "span": {
                "hunk_header": "@@ -48,0 +49,34 @@",
                "start_prefix": "+    {",
                "end": "+    },",
                "end_after_start": True,
            }
        },
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {"start_prefix": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["fender-prismatic-evidence"] = {', "end": "+}", "end_after_start": True}},
    ),
    "scripts/publish_checkpoint.py": (
        {"span": {"start_prefix": "+FENDER_PRISMATIC_EVIDENCE_CHECKPOINT_PATHS = (", "end": "+}", "end_after_start": True}},
    ),
    "scripts/publish_isolated_checkpoint.py": (
        {"span": {"start_prefix": '+    "fender-prismatic-evidence": (', "end": "+    ),", "end_after_start": True}},
    ),
    "scripts/test_checkpoint_line_selectors.py": (
        {"span": {"start_prefix": "+class FenderPrismaticEvidenceSelectorTests(unittest.TestCase):", "end": '+        self.assertEqual(state_patch.count("+    {"), 1)', "end_after_start": True}},
    ),
}


PARTIAL_CHECKPOINT_LINE_SELECTORS["fast-hard-gate"] = {
    "CMakeLists.txt": (
        "+    src/effects/fast_hard_gate.cpp",
        {"span": {"start": "+add_executable(tabletfx_fast_hard_gate_bench apps/fast_hard_gate_bench.cpp)", "line_count": 3}},
        {"span": {"start": "+    add_executable(tabletfx_fast_hard_gate_tests tests/test_fast_hard_gate.cpp)", "line_count": 4}},
    ),
    "EFFECTS_MATRIX.md": (
        "-**Current picker addition (2026-11-28):** the categorized browser picker contains 128 effects. The older 116-entry count in the snapshot paragraph below predates later additions. HeadRush Prime's project-authored Drum Machine is ID 127 / display number 128 in **Loop & performance**, disabled by default.",
        "+**Current picker addition (2026-11-29):** the categorized browser picker contains 129 effects. The older counts in the snapshot paragraphs below predate later additions. HeadRush Prime's project-authored Drum Machine is ID 127 / display number 128 in **Loop & performance**, disabled by default; the project-authored Fast Hard Gate is Dynamics ID 128 / display number 129, also disabled by default.",
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "-Research snapshot: **2026-11-28**. This compares manufacturer-documented categories and representative features for the named flagship processors. It is a focused documentation check, not a fresh audit of every algorithm in every firmware or of the whole effects catalogue. Product names below identify documented examples; TabletFX implementations should use project-authored names, controls, and signal paths rather than copy proprietary presets or imply circuit emulation.",
        "+Research snapshot: **2026-11-29**. This compares manufacturer-documented categories and representative features for the named flagship processors. It is a focused documentation check, not a fresh audit of every algorithm in every firmware or of the whole effects catalogue. Product names below identify documented examples; TabletFX implementations should use project-authored names, controls, and signal paths rather than copy proprietary presets or imply circuit emulation.",
        {"span": {"start": "+## Line 6 Helix Stadium XL Hard Gate and project fast gate (2026-11-29)", "line_count": 5}},
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "-| [ ] | `DYN-02` | P1 | Fast hard gate for high-gain rhythms. | [ ] | [ ] | [ ] | Not started |",
        "+| [x] | `DYN-02` | P1 | Fast hard gate for high-gain rhythms. | [x] | [x] | [ ] | Project-authored Fast Hard Gate at Dynamics ID 128; linked peak detector, hysteresis, hold, smoothed transitions, safe project defaults, finite-input handling, bounded fixed state, and zero process allocations. Focused CTest and HeadlessChrome local Guitar-TECHS DI Play/capture pass; MinGW Windows shared-core/offline build passes. Ryzen 9 5950X Release at 48 kHz stereo/128 frames reports 0.0191/0.0251/0.0289/0.1024/0.6139% p50/p95/p99/p99.9/max under transition stress, 0/20,000 misses, 88 B native state, and 0 added latency. Stadium's Hard Gate-specific controls/ranges/defaults are unpublished; project values do not claim Line 6 parity. Human listening and device checks remain open. |",
    ),
    "LATENCY_AND_QUALITY.md": (
        {"span": {"start": "+## Line 6 Helix Stadium Hard Gate — project-authored fast gate (2026-11-29)", "line_count": 8}},
    ),
    "RESEARCH.md": (
        {"span": {"start": "+## Line 6 Helix Stadium XL Hard Gate source boundary (2026-11-29)", "line_count": 6}},
    ),
    "include/tabletfx/effects.hpp": (
        '+#include "tabletfx/effects/fast_hard_gate.hpp"',
    ),
    "make/effects.mk": (
        {"span": {"hunk_headers": ["@@ -50,0 +59,10 @@ web-test-prime-global-eq: web-build", "@@ -50,0 +51,10 @@ web-test-prime-global-eq: web-build"], "start": "+", "start_occurrence": 1, "expected_start_count": 3, "line_count": 10}},
    ),
    "make/publish.mk": (
        "+PUBLISH_CHECKPOINTS += fast-hard-gate",
        "+.PHONY: publish-fast-hard-gate-plan stage-fast-hard-gate publish-fast-hard-gate",
        "+publish-fast-hard-gate-plan:",
        '+\t$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint "fast-hard-gate"',
        "+stage-fast-hard-gate:",
        '+\t$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint "fast-hard-gate"',
        "+publish-fast-hard-gate:",
        '+\t$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint "fast-hard-gate"',
        '+\t$(PYTHON) scripts/publish_checkpoint.py diff --checkpoint "fast-hard-gate" --path web/app.js --match fastHardGate --match "Fast Hard Gate" --match "length !== 129" --match "length: 129" --match "length, 129" --match "parityEnabled[128] = false"',
        '+\t$(PYTHON) scripts/publish_checkpoint.py diff --checkpoint "fast-hard-gate" --path research-state.json --match "Line 6 Helix Stadium XL Hard Gate audit"',
    ),
    "research-state.json": (
        {"span": {"hunk_header": "@@ -2039,0 +2073,64 @@", "start": "+    {", "start_occurrence": 2, "expected_start_count": 2, "line_count": 36}},
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {"start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["fast-hard-gate"] = {', "end": "+}", "end_after_start": True}},
        {"span": {"start": '+STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fast-hard-gate"] = {', "end": "+}", "end_after_start": True}},
    ),
    "scripts/publish_checkpoint.py": (
        {"span": {"start": "+def filter_diff_hunks(diff: str, markers: tuple[str, ...]) -> str:", "end": '+    return "".join(output)', "end_after_start": True}},
        {"span": {"start": "+FAST_HARD_GATE_CHECKPOINT_PATHS = (", "end": "+)", "end_after_start": True}},
        {"span": {"start": '+CHECKPOINTS["fast-hard-gate"] = (', "end": "+)", "end_after_start": True}},
        {"span": {"start": '+PARTIAL_CHECKPOINT_HUNKS["fast-hard-gate"] = {', "end": "+}", "end_after_start": True}},
        {"span": {"start": '+PARTIAL_CHECKPOINT_CONTEXT["fast-hard-gate"] = {', "end": "+}", "end_after_start": True}},
        '-    diff = git("diff", "--no-ext-diff", f"--unified={context}", "--", path)',
        {"span": {"start": '+    diff_args = ["diff", "--no-ext-diff", f"--unified={context}"]', "line_count": 5}},
        {"span": {"start": '+            diff_options = ["--no-ext-diff", "--unified=0"]', "line_count": 4}},
        {"span": {"start": '+        diff_options = ["--no-ext-diff", f"--unified={context}"]', "line_count": 7}},
        '+    parser.add_argument("--match", action="append", default=[],',
        '+                        help="Show only diff hunks containing a marker; repeat as needed")',
        {"span": {"start": '+        diff_command = ["git", "diff", "--no-ext-diff", "--unified=0"]', "line_count": 3}},
        '+            [*diff_command, "HEAD", "--", *paths],',
        '+            print("Diff marker filter:", ", ".join(args.match))',
        '+        print(filter_diff_hunks(result.stdout, tuple(args.match)), end="")',
    ),
    "scripts/run_cmake.py": (
        {"span": {"start": "+def bench_fast_hard_gate(cmake: str) -> None:", "line_count": 11}},
        '+            "bench-fast-hard-gate",',
        '+    elif action == "bench-fast-hard-gate":',
        '+        bench_fast_hard_gate(cmake)',
    ),
    "scripts/web.py": (
        '+        "_tf_chain_set_fast_hard_gate",',
        '+        str(ROOT / "src" / "effects" / "fast_hard_gate.cpp"),',
        '-                  studio_pan_delay_only: bool = False) -> None:',
        '+                 studio_pan_delay_only: bool = False,',
        '+                 fast_hard_gate_only: bool = False) -> None:',
        '+                    or fast_hard_gate_only',
        '+        if fast_hard_gate_only:',
        '+            url = base_url + "/web/index.html?selftest=fast-hard-gate"',
        '-        if studio_pan_delay_only:',
        '+        elif studio_pan_delay_only:',
        '+        elif fast_hard_gate_only:',
        '+            print("Focused Fast Hard Gate browser/WASM local-guitar Play and reset smoke passed.")',
        '+            print(json.dumps(report, indent=2))',
        '+        "test-fast-hard-gate",',
        '+    elif action == "test-fast-hard-gate":',
        '+        browser_test(fast_hard_gate_only=True)',
    ),
    "src/web/wasm_chain.cpp": (
        '+        fast_hard_gate_ = std::make_unique<tabletfx::FastHardGate>(',
        '+            static_cast<float>(sample_rate));',
        {"span": {"hunk_header": "@@ -728,0 +731,5 @@ public:", "start": "+        if (index == 128U) {", "line_count": 5}},
        {"span": {"hunk_header": "@@ -1138,0 +1146,7 @@ public:", "start": "+        if (index == 128U) {", "line_count": 7}},
        '+        fast_hard_gate_->reset();',
        {"span": {"start": "+    void configure_fast_hard_gate(float threshold_db, float floor_db,", "line_count": 13}},
        '+        bytes += fast_hard_gate_->memory_bytes();',
        {"span": {"hunk_headers": ["@@ -4812,0 +4850,6 @@ public:", "@@ -4812,0 +4842,6 @@ public:"], "start": "+        if (index == 128U) {", "line_count": 6}},
        '+        case 128U: return fast_hard_gate_enabled_;',
        '+    std::unique_ptr<tabletfx::FastHardGate> fast_hard_gate_;',
        '+    bool fast_hard_gate_enabled_ = false;',
        {"span": {"start": "+TABLETFX_WASM_EXPORT void tf_chain_set_fast_hard_gate(", "line_count": 10}},
    ),
    "web/app.js": (
        '+  "Fast Hard Gate · project-authored peak detector",',
        '+  fastHardGate: [-55, -96, 4, 0.2, 35, 30],',
        {"span": {"start": '+const fastHardGateThreshold = document.querySelector("#fast-hard-gate-threshold-db");', "line_count": 14}},
        {
            "line": {
                "operation": "-        decodedAudio.numberOfChannels !== 2 || effectRows.length !== 128) {",
                "hunk_context": "async function runPrimeGlobalEqBrowserSmokeTest",
                "expected_count": 1,
            }
        },
        {
            "line": {
                "operation": "+        decodedAudio.numberOfChannels !== 2 || effectRows.length !== 129) {",
                "hunk_context": "async function runPrimeGlobalEqBrowserSmokeTest",
                "expected_count": 1,
            }
        },
        {"span": {"start": "+function updateFastHardGate() {", "line_count": 27}},
        {"span": {"start": "+async function runFastHardGateBrowserSmokeTest(reference, captureView, captureBuffer) {", "line_count": 142}},
        {
            "line": {
                "operation": "-        EFFECT_NAMES.length !== 128 || effectMemory.length !== EFFECT_NAMES.length ||",
                "hunk_context": "async function runEssexVibeBrowserSmokeTest",
                "expected_count": 1,
            }
        },
        {
            "line": {
                "operation": "+        EFFECT_NAMES.length !== 129 || effectMemory.length !== EFFECT_NAMES.length ||",
                "hunk_context": "async function runEssexVibeBrowserSmokeTest",
                "expected_count": 1,
            }
        },
        {
            "line": {
                "operation": "-        EFFECT_NAMES.length !== 128 || effectMemory.length !== EFFECT_NAMES.length ||",
                "hunk_context": "async function runResonatorBrowserSmokeTest",
                "expected_count": 1,
            }
        },
        {
            "line": {
                "operation": "+        EFFECT_NAMES.length !== 129 || effectMemory.length !== EFFECT_NAMES.length ||",
                "hunk_context": "async function runResonatorBrowserSmokeTest",
                "expected_count": 1,
            }
        },
        {
            "line": {
                "operation": "-        EFFECT_NAMES.length !== 128 || effectMemory.length !== EFFECT_NAMES.length ||",
                "hunk_context": "async function runEuclideanDelayBrowserSmokeTest",
                "expected_count": 1,
            }
        },
        {
            "line": {
                "operation": "+        EFFECT_NAMES.length !== 129 || effectMemory.length !== EFFECT_NAMES.length ||",
                "hunk_context": "async function runEuclideanDelayBrowserSmokeTest",
                "expected_count": 1,
            }
        },
        '-    const expectedEffectIds = Array.from({ length: 128 }, (_, index) => index);',
        '+    const expectedEffectIds = Array.from({ length: 129 }, (_, index) => index);',
        '-    const focusedEffectOnly = ["studio-pan-delay", "stadium-dynamics-sidechain"].includes(',
        '+    const focusedEffectOnly = ["studio-pan-delay", "stadium-dynamics-sidechain", "fast-hard-gate"].includes(',
        '-    if (!focusedEffectOnly && (EFFECT_NAMES.length !== 128 || effectRows.length !== 128 ||',
        '+    if (!focusedEffectOnly && (EFFECT_NAMES.length !== 129 || effectRows.length !== 129 ||',
        {"span": {"start": '+                      !EFFECT_NAMES[128]?.startsWith("Fast Hard Gate · project-authored peak detector") ||', "line_count": 5}},
        {"span": {"start": "+    // Fast Hard Gate is covered by its focused browser test, not the offline renderer.", "line_count": 2}},
        '+        fastHardGate: [-55, -96, 4, 0.2, 35, 30],',
        {"span": {"start": '+    fastHardGateThreshold.value = "-55";', "line_count": 6}},
        {"line": {"operation": "+    updateFastHardGate();", "hunk_context": "async function runBrowserSelfTest()", "expected_count": 1}},
        {"span": {"start": '+       if (new URLSearchParams(location.search).get("selftest") === "fast-hard-gate") {', "line_count": 18}},
        {
            "line": {
                "operation": "-          if (effectRows.length !== 128 || row?.dataset.category !== \"reverb\" ||",
                "hunk_context": "async function runBrowserSelfTest()",
                "expected_count": 1,
            }
        },
        {
            "line": {
                "operation": "+          if (effectRows.length !== 129 || row?.dataset.category !== \"reverb\" ||",
                "hunk_context": "async function runBrowserSelfTest()",
                "expected_count": 1,
            }
        },
    ),
    "web/audio-worklet.js": (
        '+EFFECTS.push("fast-hard-gate");',
        '+      const fastHardGate = parameters.fastHardGate || [-55, -96, 4, 0.2, 35, 30];',
        '+      module._tf_chain_set_fast_hard_gate(this.chain, ...fastHardGate);',
        '+    } else if (message.type === "fast-hard-gate" && this.ready) {',
        '+      this.module._tf_chain_set_fast_hard_gate(this.chain, ...message.value);',
    ),
    "web/index.html": (
        {"span": {"start": '+      <div class="gain-controls">', "line_count": 27}},
    ),
}

STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fast-hard-gate"] = {
    "research-state.json": (
        {"span": {"hunk_header": "@@ -2039,0 +2040,36 @@", "start": "+    {", "line_count": 36}},
    ),
}

PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-plex-verb"] = {
    "make/publish.mk": (
        "+\tpython3 scripts/test_checkpoint_patch_rebase.py",
        "+PUBLISH_CHECKPOINTS += fractal-plex-verb",
    ),
    "scripts/publish_checkpoint.py": (
        "+import re",
        "+            patch = rebase_zero_context_patch(patch)",
        {
            "span": {
                "start": "+def rebase_zero_context_patch(patch: str) -> str:",
                "line_count": 57,
            }
        },
        {
            "span": {
                "start": "+FRACTAL_PLEX_VERB_CHECKPOINT_PATHS = (",
                "line_count": 60,
            }
        },
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {
            "span": {
                "start": "- | [~] | Modulation / Flanger | Fractal FM9-family Manual Thru-Zero Flanger; November 2026 Blocks Guide pp. 44, 48–50 and 111. The FM9 Downloads page links the guide but describes its scope as Axe-Fx III/FM3; v12.0 is listed for Original/Turbo, not Mark II Turbo separately; installed firmware is unknown. | The existing Modulation row at index 81 implements project-authored Off/Auto/Manual and a sine/triangle Auto LFO, plus Manual position, Dry Delay midpoint, feedback, phase reverse, and project VCO Response curves. Auto mode exposes the same project-authored Off/Low/Medium/High Auto Depth mapping as generic Flanger ID 17, default Off; the setting is inactive outside Auto. The map is calculated on parameter changes only, with no per-sample Auto Depth work, extra audio buffer/state, or added fixed latency. The guide describes Auto Depth's Rate/Depth role but publishes neither Flanger values nor the equation; the project profile names/mapping are not Fractal settings. Off uses immediate dry on the Through-Zero row; Auto/Manual buffer both paths. Manual 0–10 is a position, not milliseconds. LFO High Cut, Quantize, Bypass Reset, Tempo sync, low/high cut, Bass Focus, Drive, and other Fractal Flanger types remain gaps; numeric limits and per-type seeds remain unverified. No Fractal DSP or sound parity is claimed.",
                "line_count": 2,
            }
        },
        {
            "span": {
                "start": "- | Flanger | 31 | 2 | Generic Flanger and project-authored Through-Zero Flanger are categorized under Modulation. Through-Zero Off/Auto/Manual, basic Auto LFO, and project VCO Response curves are implemented at ID 81; its Auto mode shares generic Flanger ID 17's project-only Off/Low/Medium/High Auto Depth map, default Off. The control is inactive outside Auto, evaluated only on changes, and adds no per-sample work, audio buffer/state, or fixed latency. The current Blocks Guide describes Auto Depth scaling Depth with Rate but gives no Flanger values or curve; exact FM9 Mark II Turbo applicability remains unknown. LFO filtering/quantize/reset, Tempo, tone controls, and remaining Fractal types stay open. |",
                "line_count": 2,
            }
        },
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {
            "span": {
                "start": "+## Fractal FM9-family Plex Verb role coverage (2026-11-30)",
                "line_count": 10,
            }
        },
    ),
    "LATENCY_AND_QUALITY.md": (
        {
            "span": {
                "hunk_header": "@@ -2,0 +3,8 @@",
                "start": "+## Fractal FM9-family Plex Verb role coverage — project-authored feedback reverb (2026-11-30)",
                "line_count": 8,
            }
        },
    ),
    "web/app.js": (
        "+  plexVerb: [0.5, 3, 25],",
        {"span": {"start": "+const plexVerbSize = document.querySelector(\"#plex-verb-size\");", "line_count": 7}},
        {"span": {"start": "+function updatePlexVerb() {", "line_count": 15}},
        {"span": {"start": "+async function runFractalPlexVerbBrowserSmokeTest(reference, captureView, captureBuffer) {", "line_count": 164}},
        "-    const expectedEffectIds = Array.from({ length: 129 }, (_, index) => index);",
        "+    const expectedEffectIds = Array.from({ length: 130 }, (_, index) => index);",
        '-    const focusedEffectOnly = ["studio-pan-delay", "stadium-dynamics-sidechain", "fast-hard-gate"].includes(',
        '+    const focusedEffectOnly = ["studio-pan-delay", "stadium-dynamics-sidechain", "fast-hard-gate", "fractal-plex-verb"].includes(',
        {"span": {"start": '+                       !EFFECT_NAMES[129]?.startsWith("Four-Line Feedback Reverb · project-authored") ||', "line_count": 5}},
        {"span": {"start": "+    // Fractal Plex Verb has a focused browser test and no offline CLI parity stage.", "line_count": 2}},
        {"span": {"start": '+        if (new URLSearchParams(location.search).get("selftest") === "fractal-plex-verb") {', "line_count": 18}},
    ),
    "scripts/web.py": (
        '+        str(ROOT / "src" / "effects" / "plex_verb.cpp"),',
        {"span": {"start": "-                 fast_hard_gate_only: bool = False) -> None:", "line_count": 3}},
        "+                     or fractal_plex_verb_only",
        {"span": {"start": "-        if fast_hard_gate_only:", "line_count": 4}},
        "+                or fractal_surround_delay_only or fractal_plex_verb_only",
        {"span": {"start": "+        elif fractal_plex_verb_only:", "line_count": 3}},
        '+        "test-fractal-plex-verb",',
        {"span": {"start": '+    elif action == "test-fractal-plex-verb":', "line_count": 2}},
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {"start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-plex-verb"] = {', "end": "+}", "end_after_start": True}},
    ),
}

PARTIAL_CHECKPOINT_LINE_SELECTORS["muff-fuzz"] = {
    "CMakeLists.txt": (
        "+    src/effects/muff_fuzz.cpp",
        "+add_executable(tabletfx_muff_fuzz_bench apps/muff_fuzz_bench.cpp)",
        "+target_link_libraries(tabletfx_muff_fuzz_bench PRIVATE tabletfx_core)",
        "+    add_executable(tabletfx_muff_fuzz_tests tests/test_muff_fuzz.cpp)",
        "+    target_link_libraries(tabletfx_muff_fuzz_tests PRIVATE tabletfx_core)",
        "+    add_test(NAME tabletfx_muff_fuzz_tests COMMAND tabletfx_muff_fuzz_tests)",
    ),
    "src/web/wasm_chain.cpp": (
        {"span": {"start": "+                muff_fuzz_ = std::make_unique<tabletfx::MuffFuzz>(", "line_count": 7}},
        {"span": {"start": "+                muff_fuzz_->process(", "line_count": 5}},
        {"span": {"start": "+                             float clean_blend, float mids) noexcept {", "line_count": 9}},
        {"span": {"start": "+            const std::size_t bytes = muff_fuzz_->memory_bytes();", "line_count": 5}},
        {"span": {"start": "+    bool muff_fuzz_enabled_ = false;", "line_count": 1}},
        {"span": {"start": "+    void* opaque, float sustain, float level_db, float tone,", "line_count": 8}},
    ),
    "research-state.json": (
        {"span": {"start": '-  "previous_checkpoint_commit": "e26214f2baaa482b483f95fe316baa30e87ef586",', "line_count": 2}},
        {"span": {"hunk_context": "@@ -9", "start": '-    "name": "Fractal FM9-family Plex Verb role coverage",', "line_count": 2}},
        {"span": {"hunk_context": "@@ -2134", "start": "+    },", "line_count": 31}},
        {"span": {"hunk_context": "@@ -2152", "start": '-    "name": "Fractal FM9-family Plex Verb role coverage",', "line_count": 2}},
    ),
    "scripts/test_checkpoint_line_selectors.py": (
        {"span": {
            "start": "+class MuffFuzzResearchStateMergeTests(unittest.TestCase):",
            "line_count": 119,
        }},
    ),
    "LATENCY_AND_QUALITY.md": (
        {"line": {"operation": "+## Fender Big Green / Big Horn Fuzz control-role coverage — project-authored Two-Stage Fuzz (remeasured 2026-11-30)", "hunk_context": "The new state is held in the existing processor object and uses the existing two", "expected_count": 1}},
        {"span": {"start": "-| Default controls | 0.0368% | 0.0461% | 0.0626% | 0.1980% | 1.4513% | 0/20,000 |", "line_count": 4}},
    ),
    "web/audio-worklet.js": (
        "+EFFECTS.push(\"muff-fuzz\");",
        "+      const muffFuzz = parameters.muffFuzz || [0.65, 0, 0.5, 0, 0.5];",
        "+      module._tf_chain_set_muff_fuzz(this.chain, ...muffFuzz);",
        "+    } else if (message.type === \"muff-fuzz\" && this.ready) {",
        "+      this.module._tf_chain_set_muff_fuzz(this.chain, ...message.value);",
    ),
    "web/index.html": (
        "+        <label class=\"effect-row\" data-category=\"drive\"><input type=\"checkbox\" data-effect=\"130\"><span class=\"effect-number\">131</span><span class=\"effect-name\">Two-Stage Fuzz · project-authored</span><span class=\"effect-default\">0.65 Sustain · 0 dB Level · disabled by default</span><span class=\"effect-category-tag\">Drive &amp; fuzz</span></label>",
        {"span": {"start": "+      <p class=\"hint\">Two-Stage Fuzz is a project-authored processor, not a Tone Master Pro model or a circuit/sound match. Its bounds and defaults are project choices. Tone 0–1 maps approximately 350 Hz–12 kHz (sample-rate limited); Mids 0–1 maps −9…+9 dB. Clean signal Blend direction: 0% = fuzz only, 100% = clean only. This direction is not the Big Horn Blend knob mapping.</p>", "line_count": 23}},
    ),
    "web/app.js": (
        '+  "Four-Line Feedback Reverb · project-authored",',
        '+  "Two-Stage Fuzz · project-authored",',
        "+  muffFuzz: [0.65, 0, 0.5, 0, 0.5],",
        {"span": {"start": '+const muffFuzzSustain = document.querySelector("#muff-fuzz-sustain");', "line_count": 10}},
        {"span": {"start": "+const muffFuzzControls = [", "line_count": 20}},
        {"span": {"start": "+async function runMuffFuzzBrowserSmokeTest(reference, captureView, captureBuffer) {", "line_count": 17}},
        {"span": {"start": '+                        !EFFECT_NAMES[130]?.startsWith("Two-Stage Fuzz · project-authored") ||', "line_count": 5}},
        {"line": {"operation": "-    const expectedEffectIds = Array.from({ length: 130 }, (_, index) => index);", "hunk_context": "async function runBrowserSelfTest()", "expected_count": 1}},
        {"line": {"operation": "+    const expectedEffectIds = Array.from({ length: 131 }, (_, index) => index);", "hunk_context": "async function runBrowserSelfTest()", "expected_count": 1}},
        {"line": {"operation": '-    const focusedEffectOnly = ["studio-pan-delay", "stadium-dynamics-sidechain", "fast-hard-gate", "fractal-plex-verb", "cabinet-ir-filters"].includes(', "hunk_context": "async function runBrowserSelfTest()", "expected_count": 1}},
        {"line": {"operation": '+    const focusedEffectOnly = ["studio-pan-delay", "stadium-dynamics-sidechain", "fast-hard-gate", "fractal-plex-verb", "cabinet-ir-filters", "muff-fuzz"].includes(', "hunk_context": "async function runBrowserSelfTest()", "expected_count": 1}},
        {"line": {"operation": '-    if (!focusedEffectOnly && (EFFECT_NAMES.length !== 129 || effectRows.length !== 129 ||', "hunk_context": "async function runBrowserSelfTest()", "expected_count": 1}},
        {"line": {"operation": '+    if (!focusedEffectOnly && (EFFECT_NAMES.length !== 131 || effectRows.length !== 131 ||', "hunk_context": "async function runBrowserSelfTest()", "expected_count": 1}},
        {"line": {"operation": '-         if (driveIds.join(",") !== "9,10,11,12,13,14,46,70,80,82,85,88,89" ||', "hunk_context": "async function runBrowserSelfTest()", "expected_count": 1}},
        {"line": {"operation": '+         if (driveIds.join(",") !== "9,10,11,12,13,14,46,70,80,82,85,88,89,130" ||', "hunk_context": "async function runBrowserSelfTest()", "expected_count": 1}},
        {"line": {"operation": '-                      effectCount.value !== `13 of ${effectRows.length}` ||', "hunk_context": "async function runBrowserSelfTest()", "expected_count": 1}},
        {"line": {"operation": '+                      effectCount.value !== `14 of ${effectRows.length}` ||', "hunk_context": "async function runBrowserSelfTest()", "expected_count": 1}},
        {"line": {"operation": '-      if (reverbIds.join(",") !== "28,29,30,31,57,58,77,79,119,120,126" || effectCount.value !== `11 of ${effectRows.length}` ||', "hunk_context": "async function runBrowserSelfTest()", "expected_count": 1}},
        {"line": {"operation": '+      if (reverbIds.join(",") !== "28,29,30,31,57,58,77,79,119,120,126,129" || effectCount.value !== `12 of ${effectRows.length}` ||', "hunk_context": "async function runBrowserSelfTest()", "expected_count": 1}},
        {"span": {"start": "+    // Two-Stage Fuzz has a focused browser test and no offline CLI parity stage.", "line_count": 2}},
        {"span": {"start": '+       if (new URLSearchParams(location.search).get("selftest") === "muff-fuzz") {', "line_count": 17}},
        {"line": {"operation": '-          if (effectRows.length !== 129 || row?.dataset.category !== "reverb" ||', "hunk_context": "async function runBrowserSelfTest()", "expected_count": 1}},
        {"line": {"operation": '+           if (effectRows.length !== 131 || row?.dataset.category !== "reverb" ||', "hunk_context": "async function runBrowserSelfTest()", "expected_count": 1}},
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {"start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["muff-fuzz"] = {', "end": "+}", "end_after_start": True}},
    ),
}

PARTIAL_CHECKPOINT_LINE_SELECTORS["xr1-cabinet-ir"] = {
    "CMakeLists.txt": (
        "+add_executable(tabletfx_cabinet_ir_filter_bench",
        "+    apps/cabinet_ir_filter_bench.cpp)",
        "+target_link_libraries(tabletfx_cabinet_ir_filter_bench PRIVATE tabletfx_core)",
    ),
    "EFFECTS_MATRIX.md": (
        {"replace": {
            "before": "-| cabinet-ir | Project-authored mono cabinet convolution for a local user-supplied IR. Input file contract follows the XR1 FAQ shape: integer PCM WAV, mono, 24-bit, 48 kHz, exactly 2,048 frames; the mono-only rule is a conservative project limit because the FAQ does not document channel count or dual-loader semantics. The loaded response is resampled off the audio callback when the host rate differs. | Mono or stereo host input, one independent mono kernel per channel; fixed 64-frame latency (1.333 ms at 48 kHz). 54,248 B owned state for the measured stereo configuration. | make test passed native IR format/load/convolution/stereo/reset/bypass/no-allocation coverage. make web-test verified category, local-file validation and playback with prerecorded guitar DI; Windows MinGW core build passed. Desktop Ryzen 9 5950X, Release, 48 kHz stereo/128 frames p50/p95/p99/p99.9/max = 1.1652/1.4802/2.2793/3.1640/4.4071% of the callback budget. These measurements do not establish XR1 latency/DSP, real-time device performance, or audibility; human listening and hardware checks remain open. |",
            "current": "+| cabinet-ir | Project-authored mono cabinet convolution for a local user-supplied IR. XR1 User Manual V1.1.0 “Single IR - Cab” names HPF and LPF, but gives no numeric ranges/defaults, slopes, placement, DSP, or latency. Project-authored controls: HPF Off / 80 Hz (20–2,000 Hz); LPF Off / 12 kHz (1,000–20,000 Hz); each is independently switchable. First-order 6 dB/octave filters run after convolution; cutoffs are capped below 0.45×sample rate. All numbers, filter design, and placement are project choices. The input contract remains the XR1 FAQ shape (mono 24-bit/48 kHz PCM WAV, 2,048 frames); XR1 channel and “dual” behavior remain unspecified. | Mono/stereo host input with one independent mono kernel per channel; the existing 64-frame partition is 1.333 ms at 48 kHz. Native owned stereo state is 54,296 B, including 48 B fixed filter state; browser reports 54,248 B filter-effect state. No dynamic filter storage or process-time allocation. Filters add no further samples of latency. | Native tests cover default-Off compatibility, project bounds, frequency response, non-finite values, stereo, reset, and zero allocation. HeadlessChrome 151 Play/capture on the existing local Guitar-TECHS stereo DI verifies category/ID 100, audible filter changes (filtered output RMS difference 0.0199885 from filter-off; total chain difference 0.0492539), and exact default-Off replay (RMS error 0); 64-frame IR latency is unchanged. Browser processor state is 81,752,784 B and WASM heap 100,663,296 B. MinGW Windows core/offline build passes; native Windows runtime remains untested. Ryzen 9 5950X Release, 48 kHz stereo/128 frames, 10,000 measured callbacks: filters off 1.2657/1.4959/1.6932/2.0160/5.0409%; HPF 1.2792/1.4963/1.7430/2.0393/3.9320%; LPF 1.1592/1.4393/1.4910/2.0022/3.1730%; both 1.2780/1.4610/1.7262/2.1083/4.8369% p50/p95/p99/p99.9/max, each 0/10,000 deadline misses. Earlier LPF profiling had a single >deadline outlier; this repeat did not, so treat the desktop maximum as host-sensitive and verify on target hardware. These are project processor-call measurements, not XR1 DSP or device guarantees. Listening, physical hardware, installed firmware, and target-device timing remain open. |",
            "selected": "+| cabinet-ir | Project-authored mono cabinet convolution for a local user-supplied IR. XR1 User Manual V1.1.0 “Single IR - Cab” names HPF and LPF, but gives no numeric ranges/defaults, slopes, placement, DSP, or latency. Project-authored controls: HPF Off / 80 Hz (20–2,000 Hz); LPF Off / 12 kHz (1,000–20,000 Hz); each is independently switchable. First-order 6 dB/octave filters run after convolution; cutoffs are capped below 0.45×sample rate. All numbers, filter design, and placement are project choices. The input contract remains the XR1 FAQ shape (mono 24-bit/48 kHz PCM WAV, 2,048 frames); XR1 channel and “dual” behavior remain unspecified. | Mono/stereo host input with one independent mono kernel per channel; the existing 64-frame partition is 1.333 ms at 48 kHz. Native owned stereo state is 54,296 B, including 48 B fixed filter state; browser reports 54,248 B filter-effect state. No dynamic filter storage or process-time allocation. Filters add no further samples of latency. | Native tests cover default-Off compatibility, project bounds, frequency response, non-finite values, stereo, reset, and zero allocation. HeadlessChrome 151 Play/capture on the existing local Guitar-TECHS stereo DI verifies category/ID 100, audible filter changes (filtered output RMS difference 0.0199885 from filter-off; total chain difference 0.0492539), and exact default-Off replay (RMS error 0); 64-frame IR latency is unchanged. Browser processor state is 81,752,784 B and WASM heap 100,663,296 B. MinGW Windows core/offline build passes; native Windows runtime remains untested. Ryzen 9 5950X Release, 48 kHz stereo/128 frames, 10,000 measured callbacks: filters off 1.2657/1.4959/1.6932/2.0160/5.0409%; HPF 1.2792/1.4963/1.7430/2.0393/3.9320%; LPF 1.1592/1.4393/1.4910/2.0022/3.1730%; both 1.2780/1.4610/1.7262/2.1083/4.8369% p50/p95/p99/p99.9/max, each 0/10,000 deadline misses. Earlier LPF profiling had a single >deadline outlier; this repeat did not, so treat the desktop maximum as host-sensitive and verify on target hardware. These are project processor-call measurements, not XR1 DSP or device guarantees. Listening, physical hardware, installed firmware, and target-device timing remain open. |",
            "hunk_header": "@@ -187,2 +196,2 @@ The current categorized browser picker has 116 entries, including Stereo Filter",
            "allow_intervening_changes": True,
            "allow_cross_hunk_staged": True,
        }},
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {"span": {"start": "+## XRecer XR1 Single IR - Cab HPF/LPF controls (2026-11-30)", "line_count": 6}},
        {"replace": {
            "before": "-| [~] | XRecer XR1 — exact model controls remain source-blocked by the unreadable manual portal. | The project-authored single-mono Cabinet IR loader is implemented at picker index 100 for the FAQ-specified 24-bit/48 kHz/2,048-frame file shape; channel count and dual semantics remain unknown. No XR1 DSP, timing, or device parity is claimed; the physical send/return path and other model-level controls remain unverified. |",
            "current": "+| [~] | XRecer XR1 — V1.1.0 “Single IR - Cab” lists HPF and LPF, without numeric bounds/defaults, slopes, placement, DSP, or latency; the FAQ file shape is confirmed, while channel and dual-loader semantics remain unspecified. | Cabinet IR ID 100 has project-authored HPF/LPF controls Off by default (HPF 80 Hz, project range 20–2,000 Hz; LPF 12 kHz, 1,000–20,000 Hz), first-order 6 dB/octave after convolution. They add 48 B fixed state, no callback allocation or extra latency; the existing 64-frame (1.333 ms at 48 kHz) latency remains. These are project choices, not XR1 parity. Listening, hardware, installed firmware, target-device timing, and physical send/return remain open. |",
            "selected": "+| [~] | XRecer XR1 — V1.1.0 “Single IR - Cab” lists HPF and LPF, without numeric bounds/defaults, slopes, placement, DSP, or latency; the FAQ file shape is confirmed, while channel and dual-loader semantics remain unspecified. | Cabinet IR ID 100 has project-authored HPF/LPF controls Off by default (HPF 80 Hz, project range 20–2,000 Hz; LPF 12 kHz, 1,000–20,000 Hz), first-order 6 dB/octave after convolution. They add 48 B fixed state, no callback allocation or extra latency; the existing 64-frame (1.333 ms at 48 kHz) latency remains. These are project choices, not XR1 parity. Listening, hardware, installed firmware, target-device timing, and physical send/return remain open. |",
            "hunk_header": "@@ -433 +444 @@ Implementation order for verified gaps: Poly Sustain has a project-authored parti",
            "allow_intervening_changes": True,
            "allow_cross_hunk_staged": True,
        }},
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {"span": {"start": "+## XRecer XR1 Single IR - Cab HPF/LPF control roles (2026-11-30)", "line_count": 8}},
        {"replace": {
            "before": "-- [~] **XRecer XR1 — Cabinet IR and external routing.** A single-mono Cabinet IR effect is integrated in the native core, IR Loader picker at ID 100, browser/WASM local-file path, focused automated tests, and Windows core cross-build. It accepts the FAQ-specified 24-bit/48 kHz WAV with exactly 2,048 samples and resamples after load to the host rate. The FAQ does not state IR channel count or “dual” behavior, so only mono IR import is supported; no XR1 latency/DSP parity is claimed. The 64-frame partition adds 1.333 ms at 48 kHz. The separate project Convolution Reverb remains a room IR path with 1,024-frame latency. The physical FX Loop Send/Return/Mix path remains unimplemented; FAQ two-loop count conflicts with the product-page graphic’s three.",
            "current": "+- [~] **XRecer XR1 — Cabinet IR and external routing.** Cabinet IR picker ID 100 now has source-backed, project-authored HPF/LPF controls, both Off by default, with first-order 6 dB/octave filters after convolution and no added latency; HPF/LPF bounds and cutoffs are project choices because the V1.1.0 “Single IR - Cab” section publishes no numeric values, slopes, placement, DSP, or latency. The FAQ file shape is 24-bit/48 kHz WAV, 2,048 samples, but channel count and “dual” behavior are unspecified; only mono IR import is supported. The existing 64-frame partition adds 1.333 ms at 48 kHz. Native/browser prerecorded-DI tests and Windows MinGW core/offline build pass; isolated filter CPU, state, browser capture, and target limitations are in EFFECTS_MATRIX.md and LATENCY_AND_QUALITY.md. The separate project Convolution Reverb remains a room IR path with 1,024-frame latency. Physical FX Loop Send/Return/Mix remains unimplemented; the FAQ’s two-loop count conflicts with the product I/O graphic’s three.",
            "selected": "+- [~] **XRecer XR1 — Cabinet IR and external routing.** Cabinet IR picker ID 100 now has source-backed, project-authored HPF/LPF controls, both Off by default, with first-order 6 dB/octave filters after convolution and no added latency; HPF/LPF bounds and cutoffs are project choices because the V1.1.0 “Single IR - Cab” section publishes no numeric values, slopes, placement, DSP, or latency. The FAQ file shape is 24-bit/48 kHz WAV, 2,048 samples, but channel count and “dual” behavior are unspecified; only mono IR import is supported. The existing 64-frame partition adds 1.333 ms at 48 kHz. Native/browser prerecorded-DI tests and Windows MinGW core/offline build pass; isolated filter CPU, state, browser capture, and target limitations are in EFFECTS_MATRIX.md and LATENCY_AND_QUALITY.md. The separate project Convolution Reverb remains a room IR path with 1,024-frame latency. Physical FX Loop Send/Return/Mix remains unimplemented; the FAQ’s two-loop count conflicts with the product I/O graphic’s three.",
            "hunk_header": "@@ -501 +525 @@ This is a focused, source-backed backlog for the six named processors, not a new",
            "allow_intervening_changes": True,
            "allow_cross_hunk_staged": True,
        }},
    ),
    "LATENCY_AND_QUALITY.md": (
        {"span": {"start": "+make bench-xr1-cabinet-ir-filters on an AMD Ryzen 9 5950X, Release, 48 kHz stereo/128-frame blocks (2.667 ms deadline), 2,000 warm-up and 10,000 measured callbacks reports p50/p95/p99/p99.9/max as a percent of the deadline: filters off 1.2657/1.4959/1.6932/2.0160/5.0409; HPF only 1.2792/1.4963/1.7430/2.0393/3.9320; LPF only 1.1592/1.4393/1.4910/2.0022/3.1730; both 1.2780/1.4610/1.7262/2.1083/4.8369. Each repeat had 0/10,000 deadline misses. One earlier LPF-only sample had a single >deadline callback, absent from this rerun; desktop maxima are host-sensitive and should be checked on target hardware. The focused HeadlessChrome 151 test uses the existing local Guitar-TECHS stereo DI: filtering changes captured audio, explicit Off exactly reproduces the default-Off capture, and the convolver retains 64-frame latency. Native tests cover bounds, response, invalid values, stereo, reset, and zero allocation; the Windows MinGW core cross-build passes. This is not an XR1 latency/DSP or real-device guarantee. Manual listening, physical hardware, installed firmware, and target-device timing remain open. [XR1 User Manual V1.1.0](https://wiki.xrecer.com/docs/intro/index.html) · [XR1 Effects List](https://wiki.xrecer.com/docs/effect-list/index.html) · [XR1 FAQ](https://www.xrecer.com/pages/faq)", "line_count": 1}},
    ),
    "research-state.json": (
        {"span": {"hunk_header": "@@ -3 +3 @@", "start": "-  \"updated\": \"2026-11-29\",", "line_count": 2}},
        {"span": {"hunk_header": "@@ -7 +7 @@", "start": "-  \"previous_checkpoint_commit\": \"e26214f2baaa482b483f95fe316baa30e87ef586\",", "line_count": 6}},
        {"span": {"hunk_header": "@@ -11,3 +11,2 @@", "start": "-    \"category\": \"Reverb\",", "line_count": 5}},
        {"span": {"hunk_header": "@@ -15,2 +14,2 @@", "start": "-      \"title\": \"Fractal Audio Blocks Guide and FM9 Downloads page\",", "line_count": 4}},
        {"span": {"hunk_header": "@@ -18,3 +17,3 @@", "start": "-        \"https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf\",", "line_count": 6}},
        {"span": {"hunk_header": "@@ -22 +21 @@", "start": "-      \"qualification\": \"The FM9 Downloads page links the Blocks Guide but its scope description names Axe-Fx III/FM3. The FM9 manual's Auto Depth example is for Chorus, not Flanger. The guide documents Flanger Auto Depth's purpose but not values/equation; exact Mark II Turbo applicability and installed firmware remain unknown.\",", "line_count": 2}},
        {"span": {"hunk_header": "@@ -24,3 +23,3 @@", "start": "-    \"documented_controls\": \"The Blocks Guide lists Auto Depth Off/Low/Med/High and says it scales Depth with Rate to maintain consistency; it recommends Off for precise or extreme sounds. It publishes no profile curves/equation, numeric bounds, or default.\",", "line_count": 6}},
        {"span": {"hunk_header": "@@ -28,9 +27,4 @@", "start": "-      \"native\": \"`make test` passed documentation validation, fixture checks, and 131/131 CTests. Focused Flanger assertions cover Off/default, rate scaling, Filter-mode scope, output change, bounds, invalid fallback, block behavior, and zero process allocation.\",", "line_count": 13}},
        {"span": {"hunk_header": "@@ -39,5 +33,7 @@", "start": "-      \"Human listening and physical FM9 comparison\",", "line_count": 12}},
        {"span": {"hunk_header": "@@ -47,3 +43,3 @@", "start": "-    \"next_device\": \"Fractal FM9 Mark II Turbo\",", "line_count": 6}},
        {"span": {"hunk_header": "@@ -51,0 +48,65 @@", "start": "+    {", "line_count": 65}},
        {"span": {"hunk_header": "@@ -2151 +2208 @@", "start": "-  \"current_checkpoint\": {", "line_count": 4}},
        {"span": {"hunk_header": "@@ -2154,3 +2211,2 @@", "start": "-    \"category\": \"Reverb\",", "line_count": 5}},
        {"span": {"hunk_header": "@@ -2158,2 +2214,2 @@", "start": "-      \"title\": \"Fractal Audio Blocks Guide and FM9 Downloads page\",", "line_count": 4}},
        {"span": {"hunk_header": "@@ -2161,3 +2217,3 @@", "start": "-        \"https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf\",", "line_count": 6}},
        {"span": {"hunk_header": "@@ -2165 +2221 @@", "start": "-      \"qualification\": \"The FM9 Downloads page links the Blocks Guide but describes its scope as Axe-Fx III/FM3. The FM9 manual's Auto Depth example is for Chorus, not Flanger. Exact Mark II Turbo applicability and installed firmware are unknown.\",", "line_count": 2}},
        {"span": {"hunk_header": "@@ -2167,3 +2223,3 @@", "start": "-    \"documented_controls\": \"The Blocks Guide lists Auto Depth Off/Low/Med/High and says it scales Depth with Rate to maintain consistency; it recommends Off for precise or extreme sounds. It publishes no profile curves/equation, numeric bounds, or default.\",", "line_count": 6}},
        {"span": {"hunk_header": "@@ -2171,9 +2227,4 @@", "start": "-      \"native\": \"`make test` passed documentation validation, fixture checks, and 131/131 CTests. Focused Flanger assertions cover Off/default, rate scaling, Filter-mode scope, output change, bounds, invalid fallback, block behavior, and zero process allocation.\",", "line_count": 13}},
        {"span": {"hunk_header": "@@ -2182,5 +2233,7 @@", "start": "-      \"Human listening and physical FM9 comparison\",", "line_count": 12}},
    ),
    "include/tabletfx/effects/cabinet_ir.hpp": (
        {"span": {"start": "+// Project-authored cabinet-output filters. The XR1 V1.1.0 Single IR - Cab", "line_count": 11}},
        {"span": {"start": "+    // Project-selected HPF/LPF settings affect only the convolved output.", "line_count": 9}},
        "+    [[nodiscard]] float filter_convolved_sample(float sample,",
        "+                                                std::uint16_t channel) noexcept;",
        {"span": {"start": "+    CabinetIrFilterParameters filter_parameters_{};", "line_count": 6}},
    ),
    "scripts/publish_checkpoint.py": (
        '-    "research-state.json",',
        {"span": {"hunk_headers": [
            "@@ -2552 +2553 @@ XR1_CABINET_IR_CHECKPOINT_PATHS = (",
            "@@ -2552 +2552 @@ XR1_CABINET_IR_CHECKPOINT_PATHS = (",
        ], "start": "+    \"apps/cabinet_ir_filter_bench.cpp\",", "line_count": 1}},
        {"span": {"hunk_headers": [
            "@@ -2555 +2556,2 @@ XR1_CABINET_IR_CHECKPOINT_PATHS = (",
            "@@ -2555 +2555,2 @@ XR1_CABINET_IR_CHECKPOINT_PATHS = (",
        ], "start": "-    \"make/publish.mk\",", "line_count": 3}},
        {"span": {"hunk_headers": [
            "@@ -2556,0 +2559 @@ XR1_CABINET_IR_CHECKPOINT_PATHS = (",
            "@@ -2556,0 +2558 @@ XR1_CABINET_IR_CHECKPOINT_PATHS = (",
        ], "start": "+    \"scripts/run_cmake.py\",", "line_count": 1}},
        {"replace": {
            "before": "-    verify_partial_staging(checkpoint)",
            "current": "+    verify_partial_staging(checkpoint, staged_paths)",
            "selected": "+    verify_partial_staging(checkpoint, staged_paths)",
            "hunk_headers": [
                "@@ -5027 +5015 @@ def publish(checkpoint: str) -> None:",
                "@@ -5027 +5029 @@ def publish(checkpoint: str) -> None:",
            ],
        }},
        {"replace": {
            "before": "-    verify_partial_staging(checkpoint)",
            "current": "+    verify_partial_staging(checkpoint, staged_paths)",
            "selected": "+    verify_partial_staging(checkpoint, staged_paths)",
            "hunk_headers": [
                "@@ -5062 +5050 @@ def stage(checkpoint: str) -> None:",
                "@@ -5062 +5064 @@ def stage(checkpoint: str) -> None:",
            ],
        }},
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {
            "start": "+PARTIAL_CHECKPOINT_LINE_SELECTORS[\"xr1-cabinet-ir\"] = {",
            "end": "+STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS[\"xr1-cabinet-ir\"] = PARTIAL_CHECKPOINT_LINE_SELECTORS[\"xr1-cabinet-ir\"]",
            "end_after_start": True,
        }},
    ),
    "scripts/test_checkpoint_line_selectors.py": (
        {"span": {
            "start": "+    def test_xr1_cabinet_ir_selector_scopes_processor_changes(self):",
            "end": "+        self.assertNotIn(\"unrelatedFutureGuard\", selected)",
            "end_after_start": True,
        }},
    ),
    "scripts/run_cmake.py": (
        '+            "bench-xr1-cabinet-ir-filters",',
        {"span": {"start": '+    elif action == "bench-xr1-cabinet-ir-filters":', "line_count": 2}},
    ),
    "scripts/web.py": (
        '+        "test-xr1-cabinet-ir-filters",',
        {"span": {"start": '+    elif action == "test-xr1-cabinet-ir-filters":', "line_count": 2}},
    ),
    "make/effects.mk": (
        {"span": {"start": "+.PHONY: test-xr1-cabinet-ir test-xr1-cabinet-ir-filters web-test-xr1-cabinet-ir-filters bench-xr1-cabinet-ir-filters", "line_count": 10}},
    ),
    "src/effects/cabinet_ir.cpp": (
        {"span": {"start": "+float bounded_filter_frequency(float value, float fallback, float minimum,", "line_count": 7}},
        {"span": {"start": "+void CabinetIr::configure_filters(", "line_count": 30}},
        {"span": {"start": "+float CabinetIr::filter_convolved_sample(float sample,", "line_count": 33}},
        "+            output_block_[index] = filter_convolved_sample(convolved, channel);",
    ),
    "src/web/wasm_chain.cpp": (
        {"span": {"start": "+    void configure_cabinet_ir_filters(", "line_count": 11}},
        {"span": {"start": "+TABLETFX_WASM_EXPORT void tf_chain_set_cabinet_ir_filters(", "line_count": 9}},
    ),
    "tests/test_cabinet_ir.cpp": (
        {"span": {"start": "+float steady_sine_rms(float frequency_hz, bool hpf_enabled, float hpf_hz,", "line_count": 91}},
        "+    effect.configure_filters({true, 250.0F, true, 10000.0F});",
        "+    const tabletfx::CabinetIrFilterParameters filters{",
        "+    single.configure_filters(filters);",
        "+    chunked.configure_filters(filters);",
        "+    project_authored_filter_defaults_bounds_and_sample_rate_limit();",
        "+    project_authored_filters_have_independent_high_and_low_cut_response();",
    ),
    "web/app.js": (
        "+  cabinetIrFilters: [0, 80, 0, 12000],",
        {"span": {"start": '+const cabinetIrHpfEnabled = document.querySelector("#cabinet-ir-hpf-enabled");', "line_count": 8}},
        {"span": {"start": "+function updateCabinetIRFilters() {", "line_count": 17}},
        {"span": {"start": "+for (const control of [cabinetIrHpfEnabled, cabinetIrLpfEnabled]) {", "line_count": 9}},
        {"span": {"start": "+  const previousCabinetIRFilterControls = [", "line_count": 8}},
        {"span": {"hunk_headers": [
            "@@ -14075,14 +14417,70 @@ async function runCabinetIrBrowserSmokeTest(",
            "@@ -14075,14 +14118,70 @@ async function runCabinetIrBrowserSmokeTest(",
        ], "start": "-    workletNode.port.postMessage({ type: \"reset\" });", "line_count": 84}},
        "-    const actual = new Float32Array(captureBuffer);",
        {"span": {"start": "+    let filterDifferenceSquares = 0;", "line_count": 2}},
        {"span": {"start": "-    for (let frame = 0; frame < decodedAudio.length; frame += 1) {", "line_count": 22}},
        {"span": {"start": "+      peak = Math.max(peak, Math.abs(value));", "line_count": 8}},
        {"span": {"start": "-    const differenceRms = Math.sqrt(", "line_count": 7}},
        {"span": {"start": "+    if (filterDifferenceRms < 1e-5 || disabledDifferenceRms > 1e-7) {", "line_count": 4}},
        {"span": {"start": "+      cabinetIrFilters: {", "line_count": 7}},
        {"span": {"start": "+      cabinetIrHpfEnabled.checked = previousCabinetIRFilterControls[0];", "line_count": 10}},
        {"replace": {
            "before": '-    const focusedEffectOnly = ["studio-pan-delay", "stadium-dynamics-sidechain", "fast-hard-gate", "fractal-plex-verb"].includes(',
            "current": '+    const focusedEffectOnly = ["studio-pan-delay", "stadium-dynamics-sidechain", "fast-hard-gate", "fractal-plex-verb", "cabinet-ir-filters"].includes(',
            "selected": '+    const focusedEffectOnly = ["studio-pan-delay", "stadium-dynamics-sidechain", "fast-hard-gate", "fractal-plex-verb", "cabinet-ir-filters"].includes(',
        }},
        {"span": {"start": '+     if (new URLSearchParams(location.search).get("selftest") === "cabinet-ir-filters") {', "line_count": 18}},
    ),
    "web/audio-worklet.js": (
        {"span": {"start": "+      const cabinetIrFilters = parameters.cabinetIrFilters || [0, 80, 0, 12000];", "line_count": 8}},
    ),
    "web/index.html": (
        {"span": {"start": '+        <p class="hint">Optional HPF and LPF are project-authored first-order controls after the IR convolution. Their ranges, cutoff defaults, and slopes are not specified by XRecer; both filters start Off so the original Cabinet IR sound is preserved.</p>', "line_count": 7}},
    ),
}

STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["xr1-cabinet-ir"] = PARTIAL_CHECKPOINT_LINE_SELECTORS["xr1-cabinet-ir"]

PARTIAL_CHECKPOINT_LINE_SELECTORS["tesselator-delay"] = {
    "brand/LINE6.md": (
        {
            "span": {
                "start": "+### Tesselator — Delay",
                "line_count": 47,
            }
        },
    ),
}
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["tesselator-delay"] = (
    PARTIAL_CHECKPOINT_LINE_SELECTORS["tesselator-delay"]
)

PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-crystal-echoes"] = {
    "brand/FRACTAL.md": (
        {
            "span": {
                "start": "+## FM9 Mark II Turbo — Crystal Echoes source audit (2026-12-02)",
                "line_count": 15,
            }
        },
    ),
}
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-crystal-echoes"] = (
    PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-crystal-echoes"]
)

PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-plex-detune"] = {
    "EFFECTS_MATRIX.md": (
        {"span": {"start": "+**Plex Detune subset addendum (2026-12-03):** The same Delay ID 76 now offers a project-authored Detune mode alongside separately selectable Plex Delay and Plex Shift modes. It fixes semitone shifts at zero and exposes per-line cents, Master Detune, and project Granule Length using project bounds/defaults. Native, local prerecorded-guitar browser/WASM, Windows MinGW, and CPU/memory checks pass. This updates effect coverage only; no picker row is added, and Fractal algorithm parity remains unverified.", "line_count": 2}},
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {"span": {"start": "+**Plex Detune subset addendum (2026-12-03):** The November 2026 official Blocks Guide (pp. 87–90) distinguishes Plex Detune from Plex Delay and Plex Shift. Detune names eight per-line ±50-cent controls, Master Detune, and Granule Length; the manual describes shorter/longer grains qualitatively but provides no Granule Length numeric range/default, DSP, latency, or guitar-input tracking limit. TabletFX now adds a project-authored Detune-only mode at existing Delay ID 76, with semitone shifts fixed at zero and project bounds/defaults. Native, local prerecorded-guitar browser/WASM, Windows MinGW, and isolated benchmark checks pass. It measures 1,312,400 B native state and p95 0.3968/0.9934/1.8139% of a 2.6667 ms callback at one/four/eight voices on Ryzen 9 5950X. These are isolated desktop calls, not tablet or whole-chain measurements. No Fractal algorithm/settings/DSP/sound parity is claimed; listening and target-device checks remain open.", "line_count": 2}},
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {"span": {"start": "+## Fractal FM9-family Plex Detune subset (2026-12-03)", "line_count": 10}},
    ),
    "LATENCY_AND_QUALITY.md": (
        {"span": {"start": "+## Fractal Plex Detune subset — 2026-12-03", "start_offset": -1, "line_count": 15}},
    ),
    "RESEARCH.md": (
        {"span": {"start": "+## Fractal FM9-family Plex Detune (2026-12-03)", "start_offset": -1, "line_count": 8}},
    ),
    "research-state.json": (
        {"span": {"start": "+      \"name\": \"Fractal FM9-family Plex Detune subset\",", "start_offset": -1, "line_count": 29}},
    ),
    "apps/fractal_plex_shift_bench.cpp": (
        {"span": {"start": "+    parameters.pitch_granule_length_ms = granule_length_ms;", "line_count": 1}},
        {"span": {"start": "+              << \" mode=\" << (detune_only ? \"detune-only\" : \"shift\")", "line_count": 1}},
        {"span": {"start": "+              << \" granule_length_ms=\" << parameters.pitch_granule_length_ms", "line_count": 1}},
    ),
    "include/tabletfx/effects/plex_delay.hpp": (
        {"span": {"start": "+    // Project-authored Granule Length for the optional Plex Detune subset.", "line_count": 10}},
        {"span": {"start": "- * 256 KiB fixed cap. The remaining Filter-block types, delay-line modulation,", "line_count": 10}},
        {"span": {"start": "-    static constexpr float kPitchGranuleMilliseconds = 5.3333333F;", "line_count": 3}},
        {"span": {"start": "+    std::size_t pitch_granule_target_frames_ = 0U;", "line_count": 1}},
    ),
    "src/effects/plex_delay.cpp": (
        {"span": {"start": "-        static_cast<double>(kPitchGranuleMilliseconds) / 1000.0);", "line_count": 12}},
        {"span": {"start": "-        maximum_pitch_history_frames,", "line_count": 9}},
        {"span": {"start": "+    const std::size_t maximum_pitch_granule_frames = std::max<std::size_t>(", "line_count": 19}},
        {"span": {"start": "+    pitch_granule_target_frames_ = target_pitch_granule_frames;", "line_count": 6}},
        {"span": {"start": "-        if (pitch_granule_phase_ >= 1.0F) pitch_granule_phase_ -= 1.0F;", "line_count": 9}},
        {"span": {"start": "+    pitch_granule_frames_ = pitch_granule_target_frames_;", "line_count": 3}},
    ),
    "scripts/run_cmake.py": (
        {"span": {"start": "+            \"bench-fractal-plex-detune\",", "line_count": 1}},
        {"span": {"start": "+    elif action == \"bench-fractal-plex-detune\":", "line_count": 2}},
        {"span": {"start": "+def bench_fractal_plex_detune(cmake: str) -> None:", "line_count": 14}},
    ),
    "src/web/wasm_chain.cpp": (
        {"span": {"start": "+        parameters.pitch_granule_length_ms = granule_length_ms;", "line_count": 1}},
    ),
    "web/audio-worklet.js": (
        {"span": {"start": "+    Number(parameters.pitchGranuleLengthMs ?? 5.333),", "line_count": 1}},
    ),
    "Makefile": (
        {"span": {"start": "+.PHONY: web-test-fractal-plex-detune", "line_count": 4}},
        {"span": {"start": "+.PHONY: bench-fractal-plex-detune", "start_offset": -1, "line_count": 5}},
    ),
    "web/index.html": (
        {"span": {"start": '-        <p class="hint">The <a href="https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf" target="_blank" rel="noreferrer">November 2026 Fractal Audio Blocks Guide</a> documents FM9-family Plex Delay as a 1–8-line feedback matrix with line timing, level/pan, master controls, decay, matrix diffusion, separate input Diffusion Mix/Time, Low/High Cut, Pre-Delay, Stack/Hold, Stereo Spread, a wet Filter Type/Frequency/Q/Gain plus LFO, input envelope Threshold/Attack/Release, a ducker, and Mix-page controls including Input Select (LEFT, RIGHT, or L+R default), Kill Dry, and spillover. It distinguishes Plex Delay (no pitch), Plex Detune (eight voices, ±50 cents), and Plex Shift (eight voices, ±24 semitones, per-voice ±50-cent detune, independent Master Pitch/Master Detune, and forward/reverse granules). TabletFX adds an optional project-authored Plex Shift subset to this Delay block: the existing 1–8 matrix lines can use bounded per-line pitch and detune, separate master scales, and forward/reverse two-grain crossfading. At unison, the existing Plex Delay output is preserved. The guide gives no numeric bounds/defaults for these Plex Shift parameters; all controls, scales, grain length, and DSP here are project choices, not Fractal settings or parity. The project pitch history is preallocated and capped at 256 KiB, with no fixed dry-path latency or process allocation. Six other Filter-block types, delay-line modulation, Plex Detune/Verb and Shimmer Verb, Bypass, Bypass Mode, Global Mix, and spillover remain unimplemented. The FM9 downloads page lists v12.0 for Original/Turbo but does not separately state Mark II Turbo firmware applicability. Installed firmware is unknown.</p>', "line_count": 2}},
        {"span": {"start": '-          <label class="mix-control" for="plex-delay-type"><span>Plex block type</span><output data-plex-output="pitchShiftEnabled">Plex Delay</output><select id="plex-delay-type" data-plex-global="pitchShiftEnabled"><option value="0" selected>Plex Delay · default</option><option value="1">Plex Shift · project-authored</option></select></label>', "line_count": 4}},
    ),
    "tests/test_plex_delay.cpp": (
        {"span": {"start": "+void test_plex_detune_only_uses_cents_without_semitone_shift() {", "line_count": 46}},
        {"span": {"start": "+void test_plex_shift_granule_length_default_bounds_and_audio() {", "line_count": 128}},
        {"span": {"start": "+        test_plex_detune_only_uses_cents_without_semitone_shift();", "line_count": 2}},
    ),
    "web/app.js": (
        {"span": {"start": "+    pitchMode: \"delay\",", "line_count": 2}},
        {"span": {"start": "-  const pitchShiftEnabled = value(\"pitchShiftEnabled\");", "line_count": 10}},
        {"span": {"start": "-    masterPitch: value(\"masterPitch\") / 100,", "line_count": 4}},
        {"span": {"start": "-    pitchShiftEnabled: parameters.pitchShiftEnabled ? \"Plex Shift\" : \"Plex Delay\",", "line_count": 5}},
        {"span": {"start": "-      (control) => control.dataset.plexGlobal === \"pitchShiftEnabled\");", "line_count": 4}},
        {"span": {"start": "-      pitchShiftEnabled: 0, masterPitch: 100, masterDetune: 100,", "line_count": 3}},
        {"span": {"start": "-      '[data-plex-line-param=\"pitchShiftSemitones\"]').value = \"12\";", "start_offset": -1, "line_count": 24}},
        {"span": {"start": "-        () => reject(new Error(\"Timed out starting Plex Shift playback.\")), 5000,", "start_offset": -9, "line_count": 47}},
        {"span": {"start": "+      plexDetune: { category: \"Delay\", activeVoices: 1, cents: 25,", "line_count": 2}},
        {"span": {"start": "+      if (new URLSearchParams(location.search).get(\"selftest\") === \"fractal-plex-detune\") {", "line_count": 18}},
    ),
    "scripts/web.py": (
        {"span": {"start": "+                  fractal_plex_detune_only: bool = False,", "line_count": 1}},
        {"span": {"start": "+                fractal_plex_detune_only or", "line_count": 1}},
        {"span": {"start": "+                     or fractal_plex_detune_only", "line_count": 1}},
        {"span": {"start": '+            url = base_url + "/web/index.html?selftest=fractal-plex-detune"', "start_offset": -1, "line_count": 2}},
        {"span": {"start": '+            print("Focused Fractal Plex Detune/Shift browser/WASM local-guitar Play and Granule Length capture passed.")', "start_offset": -1, "line_count": 3}},
        {"span": {"start": "+        \"test-fractal-plex-detune\",", "line_count": 1}},
        {"span": {"start": "+    elif action == \"test-fractal-plex-detune\":", "line_count": 2}},
    ),
    "scripts/publish_checkpoint.py": (
        {"span": {"start": "+FRACTAL_PLEX_DETUNE_CHECKPOINT_PATHS = (", "end": "+)", "end_after_start": True}},
        {"span": {"start": '+    "fractal-plex-detune": (', "end": '+    ),', "end_after_start": True}},
    ),
    "scripts/publish_isolated_checkpoint.py": (
        {"span": {"start": '+    "fractal-plex-detune": (', "end": '+    ),', "end_after_start": True}},
        '+    "fractal-plex-detune",',
    ),
    "make/publish.mk": (
        "+PUBLISH_CHECKPOINTS += fractal-plex-detune",
        {"span": {"start": "+.PHONY: isolated-fractal-plex-detune-plan isolated-fractal-plex-detune-publish", "end": "+\t$(PYTHON) scripts/publish_isolated_checkpoint.py publish fractal-plex-detune", "end_after_start": True}},
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {"start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-plex-detune"] = {', "end": "+}", "end_after_start": True}},
        {"span": {"start": '+STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-plex-detune"] = (', "end": "+)", "end_after_start": True}},
    ),
}
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-plex-detune"] = (
    PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-plex-detune"]
)

PARTIAL_CHECKPOINT_LINE_SELECTORS["glooper"] = {
    "CMakeLists.txt": (
        "+    src/effects/glooper.cpp",
        "+add_executable(tabletfx_glooper_bench apps/glooper_bench.cpp)",
        "+target_link_libraries(tabletfx_glooper_bench PRIVATE tabletfx_core)",
        "+    add_executable(tabletfx_glooper_tests tests/test_glooper.cpp)",
        "+    target_link_libraries(tabletfx_glooper_tests PRIVATE tabletfx_core)",
        "+    add_test(NAME tabletfx_glooper_tests COMMAND tabletfx_glooper_tests)",
    ),
    "include/tabletfx/effects.hpp": (
        '+#include "tabletfx/effects/glooper.hpp"',
    ),
    "make/effects.mk": (
        {"span": {"start": "+.PHONY: test-glooper web-test-glooper bench-glooper", "line_count": 1}},
        {"span": {"start": "+test-glooper:", "line_count": 2}},
        {"span": {"start": "+web-test-glooper: test-glooper web-build", "line_count": 2}},
        {"span": {"start": "+bench-glooper:", "line_count": 2}},
    ),
    "make/publish.mk": (
        "+PUBLISH_CHECKPOINTS += glooper",
    ),
    "scripts/checkpoint_line_selectors.py": (
        {
            "span": {
                "start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["glooper"] = {',
                "end": "+}",
                "end_after_start": True,
            }
        },
        '+STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["glooper"] = PARTIAL_CHECKPOINT_LINE_SELECTORS["glooper"]',
    ),
        "scripts/publish_checkpoint.py": (
            '+GLOOPER_CHECKPOINT_PATHS = (',
            '+    "CMakeLists.txt",',
            '+    "apps/glooper_bench.cpp",',
            '+    "include/tabletfx/effects.hpp",',
            '+    "include/tabletfx/effects/glooper.hpp",',
            '+    "make/effects.mk",',
            '+    "make/publish.mk",',
            '+    "scripts/checkpoint_line_selectors.py",',
            '+    "scripts/publish_checkpoint.py",',
            '+    "scripts/run_cmake.py",',
            '+    "scripts/test_checkpoint_line_selectors.py",',
            '+    "scripts/web.py",',
            '+    "src/effects/glooper.cpp",',
            '+    "src/web/wasm_chain.cpp",',
            '+    "tests/test_glooper.cpp",',
            '+    "web/app.js",',
            '+    "web/audio-worklet.js",',
            '+    "web/index.html",',
            '+)',
            '+CHECKPOINTS["glooper"] = (',
            '+    GLOOPER_CHECKPOINT_PATHS,',
            '+    "feat: add project-authored Glooper-inspired two-lane looper",',
            '+)',
        ),
    "scripts/run_cmake.py": (
        '+            "bench-glooper",',
        {"span": {"start": "+def bench_glooper(cmake: str) -> None:", "line_count": 12}},
        '+    elif action == "bench-glooper":',
        "+        bench_glooper(cmake)",
    ),
    "scripts/test_checkpoint_line_selectors.py": (
        {
            "span": {
                "start": "+class GlooperCheckpointSelectorTests(unittest.TestCase):",
                "end": '+        self.assertNotIn("unrelatedGlooperRow", selected)',
                "end_after_start": True,
            }
        },
    ),
    "scripts/web.py": (
        '+        "_tf_chain_set_glooper", "_tf_chain_glooper_command",',
        '+        str(ROOT / "src" / "effects" / "glooper.cpp"),',
        '-                  muff_fuzz_only: bool = False) -> None:',
        '+                  muff_fuzz_only: bool = False,',
        '+                  glooper_only: bool = False) -> None:',
        '-                    or muff_fuzz_only',
        '+                    or muff_fuzz_only or glooper_only',
        {"span": {"hunk_context": "@@ -1399,0 +1407,2 @@ def browser_test(*, volume_pan_only: bool = False, stereo_filter_only: bool = Fa", "start": "+        elif glooper_only:", "line_count": 2}},
        '+                or glooper_only',
        {"span": {"hunk_context": "@@ -1735,0 +1749,3 @@ def browser_test(*, volume_pan_only: bool = False, stereo_filter_only: bool = Fa", "start": "+        elif glooper_only:", "line_count": 3}},
        '+        "test-glooper",',
        '+    elif action == "test-glooper":',
        '+        browser_test(glooper_only=True)',
    ),
    "src/web/wasm_chain.cpp": (
        '+#include "tabletfx/effects/glooper.hpp"',
        {
            "span": {
                "hunk_context": "@@ -748,0 +751,22 @@ public:",
                "start": "+        if (index == 131U) {",
                "line_count": 15,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -1173,0 +1199,12 @@ public:",
                "start": "+        if (index == 131U) {",
                "line_count": 7,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -4910,0 +4965,11 @@ public:",
                "start": "+        if (index == 131U && glooper_) {",
                "line_count": 6,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -4966,0 +5032,35 @@ private:",
                "start": "+        case 131U: return glooper_enabled_ && glooper_ != nullptr;",
                "line_count": 35,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -5032,0 +5134,6 @@ private:",
                "start": "+    std::unique_ptr<tabletfx::effects::Glooper> glooper_;",
                "line_count": 5,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -5645,0 +5753,31 @@ TABLETFX_WASM_EXPORT void tf_chain_set_muff_fuzz(",
                "start": "+TABLETFX_WASM_EXPORT void tf_chain_set_glooper(",
                "line_count": 22,
            }
        },
    ),
    "web/app.js": (
        '+  "Two-Lane Glooper-Inspired Looper · project-authored",',
        '+  glooper: [1, 0.5, 0, 0, 0, 1, 0.5, 0, 0, 0],',
        {
            "span": {
                "hunk_context": "@@ -1462,0 +1499,10 @@ const muffFuzzMidsValue = document.querySelector(\"#muff-fuzz-mids-value\");",
                "start": "+const glooperLaneControls = [0, 1].map((lane) => ({",
                "line_count": 10,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -7070,0 +7133,47 @@ for (const control of muffFuzzControls) {",
                "start": "+function updateGlooperParameters() {",
                "line_count": 47,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -17723,0 +18083,121 @@ async function runMuffFuzzBrowserSmokeTest(reference, captureView, captureBuffer",
                "start": "+async function runGlooperBrowserSmokeTest(reference, captureView, captureBuffer) {",
                "line_count": 121,
            }
        },
        '-    const expectedEffectIds = Array.from({ length: 131 }, (_, index) => index);',
        '+    const expectedEffectIds = Array.from({ length: 132 }, (_, index) => index);',
        '-    const focusedEffectOnly = ["studio-pan-delay", "stadium-dynamics-sidechain", "fast-hard-gate", "fractal-plex-verb", "cabinet-ir-filters", "muff-fuzz", "fractal-tremolo-start-phase"].includes(',
        '+    const focusedEffectOnly = ["studio-pan-delay", "stadium-dynamics-sidechain", "fast-hard-gate", "fractal-plex-verb", "cabinet-ir-filters", "muff-fuzz", "glooper", "fractal-tremolo-start-phase"].includes(',
        '-    if (!focusedEffectOnly && (EFFECT_NAMES.length !== 131 || effectRows.length !== 131 ||',
        '+    if (!focusedEffectOnly && (EFFECT_NAMES.length !== 132 || effectRows.length !== 132 ||',
        '+                         !EFFECT_NAMES[131]?.startsWith("Two-Lane Glooper-Inspired Looper · project-authored") ||',
        '+                         effectRows[131]?.dataset.category !== "loop" ||',
        '+                         effectRows[131]?.querySelector(".effect-category-tag")?.textContent !== "Loop & performance" ||',
        '+                         DEFAULT_PARAMETERS.glooper.join(",") !== "1,0.5,0,0,0,1,0.5,0,0,0" ||',
        '+                         glooperLaneControls.length !== 2 || initialEffectState[131] ||',
        '-          !row.querySelector(".effect-category-tag"))) {',
        '+           !row.querySelector(".effect-category-tag")))) {',
        '+    // The Glooper-inspired looper has a focused Play/capture browser test and no offline CLI parity stage.',
        '+    parityEnabled[131] = false;',
        {
            "line": {
                "operation": "+       }",
                "hunk_context": "@@ -25206,0 +25733,21 @@ async function runBrowserSelfTest() {",
                "expected_count": 1,
            }
        },
        {
            "span": {
                "hunk_context": "@@ -25206,0 +25733,21 @@ async function runBrowserSelfTest() {",
                "start": '+        if (new URLSearchParams(location.search).get("selftest") === "glooper") {',
                "end": '+         document.title = "PASS · TabletFX Glooper-inspired looper browser test";',
                "end_after_start": True,
            }
        },
    ),
    "web/audio-worklet.js": (
        '+EFFECTS.push("glooper");',
        '+      const glooper = parameters.glooper || [1, 0.5, 0, 0, 0, 1, 0.5, 0, 0, 0];',
        '+      module._tf_chain_set_glooper(this.chain, ...glooper);',
        {
            "span": {
                "hunk_context": "@@ -1867,0 +1878,12 @@ class TabletFxProcessor extends AudioWorkletProcessor {",
                "start": '+    } else if (message.type === "glooper-parameters" && this.ready) {',
                "line_count": 12,
            }
        },
    ),
    "web/index.html": (
        '+        <label class="effect-row" data-category="loop"><input type="checkbox" data-effect="131"><span class="effect-number">132</span><span class="effect-name">Two-Lane Glooper-Inspired Looper · project-authored</span><span class="effect-default">2 s per lane · 0.25–4× playback · disabled by default</span><span class="effect-category-tag">Loop &amp; performance</span></label>',
        {
            "span": {
                "hunk_context": "@@ -1725,0 +1728,45 @@",
                "start": "+      <p class=\"hint\">Two-Lane Glooper-Inspired Looper is a project-authored design. Fender's Tone Master Pro firmware v1.4.71 announcement says Glooper can use multiple loops at different speeds, adjust, pitch-shift, freeze, and reverse; Fender does not publish its lane count, controls, numeric ranges, defaults, loop limits, or DSP. This implementation chooses two independent lanes, up to two seconds per lane, playback rate 0.25–4×, and zero fixed latency. Variable-rate playback changes pitch; it does not preserve pitch while changing speed. These are not Fender settings or parity claims.</p>",
                "line_count": 45,
            }
        },
    ),
    "EFFECTS_MATRIX.md": (
        {
            "replace": {
                "before": "-**Current picker additions (2026-11-30):** the categorized browser picker contains 131 effects. The older counts in the snapshot paragraphs below predate later additions. Project-authored Two-Stage Fuzz is ID 130 / display number 131 in **Drive & fuzz**, disabled by default; Fractal-inspired Plex Verb is ID 129 / display number 130 in **Reverb**.",
                "current": "+**Current picker additions (2026-11-30):** the categorized browser picker contains 132 effects. The older counts in the snapshot paragraphs below predate later additions. The project-authored Two-Lane Glooper-Inspired Looper is ID 131 / display number 132 in **Loop & performance**, disabled by default; Two-Stage Fuzz is ID 130 / display number 131 in **Drive & fuzz**; Fractal-inspired Plex Verb is ID 129 / display number 130 in **Reverb**.",
                "selected": "+**Current picker additions (2026-11-30):** the categorized browser picker contains 132 effects. The older counts in the snapshot paragraphs below predate later additions. The project-authored Two-Lane Glooper-Inspired Looper is ID 131 / display number 132 in **Loop & performance**, disabled by default; Project-authored Two-Stage Fuzz is ID 130 / display number 131 in **Drive & fuzz**, disabled by default; Fractal-inspired Plex Verb is ID 129 / display number 130 in **Reverb**.",
                "hunk_header": "@@ -3 +3 @@",
            }
        },
        {
            "span": {
                "start": "+| `glooper` | Loop & performance | Two-Lane Glooper-Inspired Looper · project-authored; not Fender control, algorithm, DSP, or sound parity. Each lane has a 2-second buffer, Playback Rate 0.25–4× (1× default), Level 0–1 (0.5 default), Reverse/Freeze/Overdub Off by default. Rate changes use linear resampling and therefore change pitch; this is not pitch-preserving shifting. Disabled by default. At 48 kHz stereo native state is 1,536,096 B; processing adds zero fixed latency and performs no allocations. Focused native/browser UI Play-capture and Windows MinGW builds pass. Ryzen 9 5950X benchmark profiles all had 0/5,000 callback misses; detailed measurements are in `LATENCY_AND_QUALITY.md`. Browser memory report is for the whole 81,907,896 B chain, not the standalone effect. Human listening, physical-device comparison, and target-device timing remain open. Fender's feature article describes multiple loops at different speeds, adjustable, pitch-shifted, frozen, and reversed, but publishes no control table or loop limit. |",
                "line_count": 1,
            }
        },
        {
            "span": {
                "start": "+### Fender Tone Master Pro Glooper-inspired two-lane looper (2026-11-30)",
                "line_count": 8,
            }
        },
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {
            "span": {
                "start_prefix": "+| Looper / performance | — | [~] Glooper was introduced in v1.4.71; Fender's feature article describes multiple loops at different speeds that can be adjusted, pitch-shifted, frozen, and reversed. The current official Model Guide-H PDF is linked but its body could not be inspected.",
                "line_count": 1,
                "line_count": 1,
            }
        },
    ),
    "brand/FENDER.md": (
        {
            "span": {
                "start": "+## Glooper — source audit (2026-12-02)",
                "line_count": 10,
            }
        },
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {
            "span": {
                "start": "+## Fender Tone Master Pro Glooper-inspired two-lane looper (2026-11-30)",
                "line_count": 19,
            }
        },
    ),
    "LATENCY_AND_QUALITY.md": (
        {
            "span": {
                "start": "+## Fender Tone Master Pro Glooper-inspired two-lane looper (2026-11-30)",
                "line_count": 19,
            }
        },
    ),
}

PARTIAL_CHECKPOINT_LINE_SELECTORS["glooper-time"] = {
    "include/tabletfx/effects/glooper.hpp": (
        "-    // Project-authored controls. Fender does not publish Glooper control",
        "-    // names, numeric ranges, defaults, or buffer limits.",
        "+    // Project-authored controls. A v1.4 / Rev E guide mirror lists Time, but",
        "+    // Fender's current Guide H PDF could not be inspected to confirm this.",
        "+    // Fender publishes no numeric range, default, or buffer limit here.",
        "+    float time_seconds = 2.0F;  // [0.25, 2.0], max capture duration per take.",
        "-    // Non-finite rates/levels retain their previous value; finite values clamp",
        "-    // to the project-authored bounds.",
        "+    // Time controls the maximum capture length for the next take. During an",
        "+    // active take, changing it updates the cap immediately; shortening below",
        "+    // the already-recorded frame count finalizes that take. Existing loops are",
        "+    // not truncated by later Time edits. All bounds/defaults are project",
        "+    // choices; selected Time does not resize the fixed two-second buffers.",
        "+    void set_time_seconds(std::size_t lane, float seconds) noexcept;",
        "+    // Non-finite values retain their previous setting; finite values clamp to",
        "+    // the project-authored bounds.",
        "+    [[nodiscard]] std::size_t time_limit_frames(float seconds) const noexcept;",
    ),
    "src/effects/glooper.cpp": (
        {"span": {"start_prefix": "+    current.recording_limit_frames =", "line_count": 2}},
        {"span": {"start_prefix": "+void Glooper::set_time_seconds(const std::size_t lane,", "line_count": 15}},
        {"span": {"start_prefix": "+std::size_t Glooper::time_limit_frames(const float seconds)", "line_count": 10}},
    ),
    "tests/test_glooper.cpp": (
        {"span": {"start_prefix": "+void test_time_control_shortens_capture_without_resizing_storage()", "line_count": 50}},
        "+    require(looper.parameters(0U).time_seconds == 2.0F &&",
        "+                looper.parameters(1U).time_seconds == 2.0F,",
        "+    looper.set_time_seconds(0U, 0.1F);",
        "+    looper.set_time_seconds(1U, 5.0F);",
        "+    require(looper.parameters(0U).time_seconds == Glooper::kMinimumTimeSeconds &&",
        "+                looper.parameters(1U).time_seconds == Glooper::kMaximumTimeSeconds,",
    ),
    "src/web/wasm_chain.cpp": (
        "+            glooper_->set_time_seconds(lane, values[10U + lane]);",
        "-    std::array<float, 10> glooper_parameters_{",
        "+    std::array<float, 12> glooper_parameters_{",
        "-    float lane1_frozen, float lane1_overdub) noexcept {",
        "+    float lane1_frozen, float lane1_overdub,",
        "+    float lane0_time_seconds, float lane1_time_seconds) noexcept {",
        "-            lane1_frozen, lane1_overdub};",
        "+            lane1_frozen, lane1_overdub,",
        "+            lane0_time_seconds, lane1_time_seconds};",
    ),
    "web/app.js": (
        "-  glooper: [1, 0.5, 0, 0, 0, 1, 0.5, 0, 0, 0],",
        "+  glooper: [1, 0.5, 0, 0, 0, 1, 0.5, 0, 0, 0, 2, 2],",
        {"span": {"start_prefix": "+  time: document.querySelector(`#glooper-lane-${lane}-time`),", "line_count": 1}},
        {"span": {"start_prefix": "+  timeValue: document.querySelector(`#glooper-lane-${lane}-time-value`),", "line_count": 1}},
        "-function updateGlooperParameters() {",
        "+function updateGlooperParameters(requestId = undefined) {",
        "+  values.push(...glooperLaneControls.map((lane) => Number(lane.time.value)));",
        "-    workletNode.port.postMessage({ type: \"glooper-parameters\", value: values });",
        "+    workletNode.port.postMessage({",
        "+      type: \"glooper-parameters\", value: values, requestId,",
        "+    });",
        "-        document.querySelectorAll(\".effect-row\").length !== 132 || EFFECT_NAMES[131] !== \"Two-Lane Glooper-Inspired Looper · project-authored\" ||",
        "+        document.querySelectorAll(\".effect-row\").length !== EFFECT_NAMES.length || EFFECT_NAMES[131] !== \"Two-Lane Glooper-Inspired Looper · project-authored\" ||",
        "-        DEFAULT_PARAMETERS.glooper.join(\",\") !== \"1,0.5,0,0,0,1,0.5,0,0,0\") {",
        "+        DEFAULT_PARAMETERS.glooper.join(\",\") !== \"1,0.5,0,0,0,1,0.5,0,0,0,2,2\" ||",
        "+        glooperLaneControls.some((lane) =>",
        "+          lane.time.min !== \"0.25\" || lane.time.max !== \"2\" || lane.time.value !== \"2\")) {",
        "-      throw new Error(\"Glooper browser test requires the categorized 132-effect picker and local prerecorded stereo guitar DI.\");",
        "+        throw new Error(\"Glooper browser test requires the current categorized picker and local prerecorded stereo guitar DI.\");",
        {"span": {"start_prefix": "+    glooperLaneControls[0].time.value = \"0.25\";", "line_count": 1}},
        {"span": {"start_prefix": "+    glooperLaneControls[1].time.value = \"1.25\";", "line_count": 28}},
        {"span": {"start_prefix": "+      timeBounds: glooperLaneControls.map((lane) => [", "line_count": 5}},
    ),
    "web/audio-worklet.js": (
        "-      const glooper = parameters.glooper || [1, 0.5, 0, 0, 0, 1, 0.5, 0, 0, 0];",
        "+      const glooper = parameters.glooper || [1, 0.5, 0, 0, 0, 1, 0.5, 0, 0, 0, 2, 2];",
        "-      this.module._tf_chain_set_glooper(this.chain, ...message.value);",
        "+      const values = message.value;",
        "+      this.module._tf_chain_set_glooper(this.chain, ...values);",
        "+      if (message.requestId !== undefined) {",
        "+        this.port.postMessage({",
        "+          type: \"glooper-parameters-applied\",",
        "+          requestId: message.requestId,",
        "+          values,",
        "+        });",
        "+      }",
    ),
    "web/index.html": (
        {"span": {"start_prefix": "+        <label class=\"mix-control\" for=\"glooper-lane-0-time\">", "line_count": 4}},
        {"span": {"start_prefix": "+        <label class=\"mix-control\" for=\"glooper-lane-1-time\">", "line_count": 4}},
    ),
    "EFFECTS_MATRIX.md": (
        {"span": {"start_prefix": "+| `glooper` | Loop & performance |", "line_count": 1}},
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {"span": {"start_prefix": "+| Looper / performance | — | [~] Glooper was introduced in v1.4.71; Fender's feature article describes multiple loops at different speeds that can be adjusted, pitch-shifted, frozen, and reversed.", "line_count": 1}},
    ),
    "LATENCY_AND_QUALITY.md": (
        {"span": {"start_prefix": "+Fender's [feature article](https://www.fender.com/articles/instruments/tone-master-pro-firmware-update) describes Glooper as multiple loops at different speeds", "line_count": 1}},
        {"span": {"start_prefix": "+The standalone native Glooper state is 1,536,128 B", "line_count": 1}},
        {"span": {"start_prefix": "+### Time cap follow-up (2026-12-05)", "line_count": 19}},
    ),
}

def _glooper_staged_spans(
    path: str,
    headers: tuple[str, ...],
    *,
    line_headers: tuple[str, ...] = (),
) -> tuple[object, ...]:
    selectors = list(PARTIAL_CHECKPOINT_LINE_SELECTORS["glooper"][path])
    span_indices = [
        index for index, selector in enumerate(selectors)
        if isinstance(selector, dict) and "span" in selector
    ]
    if len(span_indices) != len(headers):
        raise RuntimeError(f"staged Glooper span count changed for {path}")
    for index, header in zip(span_indices, headers):
        span = dict(selectors[index]["span"])
        span["hunk_context"] = header
        selectors[index] = {"span": span}
    line_indices = [
        index for index, selector in enumerate(selectors)
        if isinstance(selector, dict) and "line" in selector
    ]
    if len(line_indices) != len(line_headers):
        raise RuntimeError(f"staged Glooper line-selector count changed for {path}")
    for index, header in zip(line_indices, line_headers):
        line = dict(selectors[index]["line"])
        line["hunk_context"] = header
        selectors[index] = {"line": line}
    return tuple(selectors)


STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["glooper"] = {
    **PARTIAL_CHECKPOINT_LINE_SELECTORS["glooper"],
    "EFFECTS_MATRIX.md": (
        {
            "replace": {
                "before": "-**Current picker additions (2026-11-30):** the categorized browser picker contains 131 effects. The older counts in the snapshot paragraphs below predate later additions. Project-authored Two-Stage Fuzz is ID 130 / display number 131 in **Drive & fuzz**, disabled by default; Fractal-inspired Plex Verb is ID 129 / display number 130 in **Reverb**.",
                "current": "+**Current picker additions (2026-11-30):** the categorized browser picker contains 132 effects. The older counts in the snapshot paragraphs below predate later additions. The project-authored Two-Lane Glooper-Inspired Looper is ID 131 / display number 132 in **Loop & performance**, disabled by default; Project-authored Two-Stage Fuzz is ID 130 / display number 131 in **Drive & fuzz**, disabled by default; Fractal-inspired Plex Verb is ID 129 / display number 130 in **Reverb**.",
                "selected": "+**Current picker additions (2026-11-30):** the categorized browser picker contains 132 effects. The older counts in the snapshot paragraphs below predate later additions. The project-authored Two-Lane Glooper-Inspired Looper is ID 131 / display number 132 in **Loop & performance**, disabled by default; Project-authored Two-Stage Fuzz is ID 130 / display number 131 in **Drive & fuzz**, disabled by default; Fractal-inspired Plex Verb is ID 129 / display number 130 in **Reverb**.",
                "hunk_header": "@@ -3 +3 @@",
            }
        },
        *PARTIAL_CHECKPOINT_LINE_SELECTORS["glooper"]["EFFECTS_MATRIX.md"][1:],
    ),
    "scripts/web.py": _glooper_staged_spans(
        "scripts/web.py",
        (
            "@@ -1399,0 +1403,2 @@ def browser_test(*, volume_pan_only: bool = False, stereo_filter_only: bool = Fa",
            "@@ -1735,0 +1742,3 @@ def browser_test(*, volume_pan_only: bool = False, stereo_filter_only: bool = Fa",
        ),
    ),
    "src/web/wasm_chain.cpp": _glooper_staged_spans(
        "src/web/wasm_chain.cpp",
        (
            "@@ -748,0 +750,15 @@ public:",
            "@@ -1173,0 +1190,7 @@ public:",
            "@@ -4910,0 +4934,6 @@ public:",
            "@@ -4966,0 +4996,35 @@ private:",
            "@@ -5032,0 +5097,5 @@ private:",
            "@@ -5645,0 +5715,22 @@ TABLETFX_WASM_EXPORT void tf_chain_set_muff_fuzz(",
        ),
    ),
    "web/app.js": _glooper_staged_spans(
        "web/app.js",
        (
            "@@ -1462,0 +1465,10 @@ const muffFuzzMidsValue = document.querySelector(\"#muff-fuzz-mids-value\");",
            "@@ -7070,0 +7083,47 @@ for (const control of muffFuzzControls) {",
            "@@ -17723,0 +17783,121 @@ async function runMuffFuzzBrowserSmokeTest(reference, captureView, captureBuffer",
            "@@ -25206,0 +25394,17 @@ async function runBrowserSelfTest() {",
        ),
        line_headers=(
            "@@ -25206,0 +25394,17 @@ async function runBrowserSelfTest() {",
        ),
    ),
    "web/audio-worklet.js": _glooper_staged_spans(
        "web/audio-worklet.js",
        (
            "@@ -1867,0 +1871,12 @@ class TabletFxProcessor extends AudioWorkletProcessor {",
        ),
    ),
    "web/index.html": _glooper_staged_spans(
        "web/index.html",
        (
            "@@ -1725,0 +1727,45 @@",
        ),
    ),
}


PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-tremolo-trigger-threshold-browser"] = {
    "research-state.json": (
        {"span": {
            "hunk_headers": ["@@ -46,0 +47,65 @@", "@@ -46,0 +47,33 @@"],
            "start": "+    {",
            "start_occurrence": 2,
            "expected_start_count": [2],
            "end": "+    },",
            "end_occurrence": 2,
        }},
    ),
    "scripts/publish_checkpoint.py": (
        {"span": {"start": "+FRACTAL_TREMOLO_TRIGGER_THRESHOLD_BROWSER_CHECKPOINT_PATHS = (", "line_count": 11}},
        {"span": {"start": '+CHECKPOINTS["fractal-tremolo-trigger-threshold-browser"] = (', "line_count": 4}},
        {"span": {"start": '+PARTIAL_CHECKPOINT_HUNKS["fractal-tremolo-trigger-threshold-browser"] = {', "line_count": 26}},
        {"span": {"start": '+PARTIAL_CHECKPOINT_CONTEXT["fractal-tremolo-trigger-threshold-browser"] = {', "line_count": 3}},
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {"start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-tremolo-trigger-threshold-browser"] = {', "end": "+}", "end_after_start": True}},
        {"span": {"start": '+STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-tremolo-trigger-threshold-browser"] = {', "end": "+}", "end_after_start": True}},
    ),
}

STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-tremolo-trigger-threshold-browser"] = {
    "scripts/checkpoint_line_selectors.py": (
        {"span": {"start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-tremolo-trigger-threshold-browser"] = {', "end": "+}", "end_after_start": True}},
        {"span": {"start": '+STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-tremolo-trigger-threshold-browser"] = {', "end": "+}", "end_after_start": True}},
    ),
    "research-state.json": (
        {"span": {
            "hunk_header": "@@ -46,0 +47,33 @@",
            "start": "+    {",
            "start_occurrence": 1,
            "expected_start_count": [1],
            "end": "+    },",
            "end_occurrence": 1,
        }},
    ),
}
PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-ladder-filter-effect"] = {
    "research-state.json": (
        {
            "span": {
                "hunk_headers": [
                    "@@ -2822,0 +2839,33 @@",
                    "@@ -2822,0 +2823,33 @@",
                ],
                "start": "+    },",
                "start_occurrence": 1,
                "expected_start_count": [1],
                "line_count": 33,
            }
        },
    ),
    "web/app.js": (
        '+  "Ladder Filter / Touch-Ladder · project-authored",',
        '+  ladderFilter: [0, 1, 0, 0, 1000, 220, 2400, 0.2, 0, 0, 1, 0.5, 0, 50, 0.5, 5, 80, 0.2, 5, 10],',
        {"span": {"start": "+const ladderFilterControls = [", "line_count": 22}},
        {"span": {"start": "+function updateLadderFilter() {", "line_count": 39}},
        {
            "span": {
                "start": "+async function runLadderFilterBrowserSmokeTest(reference, captureView, captureBuffer) {",
                "line_count": 161,
            }
        },
        {
            "span": {
                "start": '+                          !EFFECT_NAMES[132]?.startsWith("Ladder Filter / Touch-Ladder · project-authored") ||',
                "line_count": 5,
            }
        },
        {
            "line": {
                "operation": "-    const expectedEffectIds = Array.from({ length: 132 }, (_, index) => index);",
                "hunk_context": "async function runBrowserSelfTest()",
                "expected_count": 1,
            }
        },
        {
            "line": {
                "operation": "+    const expectedEffectIds = Array.from({ length: 133 }, (_, index) => index);",
                "hunk_context": "async function runBrowserSelfTest()",
                "expected_count": 1,
            }
        },
        {
            "line": {
                "operation": '-    const focusedEffectOnly = ["studio-pan-delay", "stadium-dynamics-sidechain", "fast-hard-gate", "fractal-plex-verb", "cabinet-ir-filters", "muff-fuzz", "glooper", "fractal-tremolo-start-phase"].includes(',
                "hunk_context": "async function runBrowserSelfTest()",
                "expected_count": 1,
            }
        },
        {
            "line": {
                "operation": '+    const focusedEffectOnly = ["studio-pan-delay", "stadium-dynamics-sidechain", "fast-hard-gate", "fractal-plex-verb", "cabinet-ir-filters", "muff-fuzz", "glooper", "fractal-tremolo-start-phase", "ladder-filter"].includes(',
                "hunk_context": "async function runBrowserSelfTest()",
                "expected_count": 1,
            }
        },
        {
            "span": {
                "start": '+         if (new URLSearchParams(location.search).get("selftest") === "ladder-filter") {',
                "line_count": 18,
            }
        },
    ),
}
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-ladder-filter-effect"] = PARTIAL_CHECKPOINT_LINE_SELECTORS[
    "fractal-ladder-filter-effect"
]

PARTIAL_CHECKPOINT_LINE_SELECTORS["porta-box424-classification"] = {
    "CMakeLists.txt": (
        "+add_executable(tabletfx_porta_preamp_bench apps/porta_preamp_bench.cpp)",
        "+target_link_libraries(tabletfx_porta_preamp_bench PRIVATE tabletfx_core)",
    ),
    "EFFECTS_MATRIX.md": (
        {
            "replace": {
                "before": "-**Current picker additions (2026-11-30):** the categorized browser picker contains 132 effects. The older counts in the snapshot paragraphs below predate later additions. The project-authored Two-Lane Glooper-Inspired Looper is ID 131 / display number 132 in **Loop & performance**, disabled by default; Project-authored Two-Stage Fuzz is ID 130 / display number 131 in **Drive & fuzz**, disabled by default; Fractal-inspired Plex Verb is ID 129 / display number 130 in **Reverb**.",
                "current": "+**Current picker additions and classifications (2026-11-30):** the categorized browser picker contains 132 effects; this PortaBox 424 correction changes no inventory count or stable index. The project-authored Two-Lane Glooper-Inspired Looper is ID 131 / display number 132 in **Loop & performance**, disabled by default; Two-Stage Fuzz is ID 130 / display number 131 in **Drive & fuzz**; Fractal-inspired Plex Verb is ID 129 / display number 130 in **Reverb**. The existing Porta Preamp at picker ID 73 / display 74 is now correctly listed under **Drive & fuzz** as PortaBox 424-inspired role coverage; it was not duplicated.",
                "selected": "+**Current picker additions and classifications (2026-11-30):** the categorized browser picker contains 132 effects; this PortaBox 424 correction changes no inventory count or stable index. The project-authored Two-Lane Glooper-Inspired Looper is ID 131 / display number 132 in **Loop & performance**, disabled by default; Two-Stage Fuzz is ID 130 / display number 131 in **Drive & fuzz**; Fractal-inspired Plex Verb is ID 129 / display number 130 in **Reverb**. The existing Porta Preamp at picker ID 73 / display 74 is now correctly listed under **Drive & fuzz** as PortaBox 424-inspired role coverage; it was not duplicated.",
                "hunk_header": "@@ -3 +3 @@",
            }
        },
    ),
    "make/effects.mk": (
        {
            "span": {
                "start": "+.PHONY: bench-porta-preamp",
                "line_count": 3,
            }
        },
    ),
    "make/publish.mk": (
        "+PUBLISH_CHECKPOINTS += porta-box424-classification",
    ),
    "scripts/checkpoint_line_selectors.py": (
        {
            "span": {
                "start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["porta-box424-classification"] = {',
                "end": '+STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["porta-box424-classification"] = PARTIAL_CHECKPOINT_LINE_SELECTORS["porta-box424-classification"]',
                "end_after_start": True,
            }
        },
    ),
    "scripts/publish_checkpoint.py": (
        {
            "span": {
                "start": "+PORTA_BOX424_CLASSIFICATION_CHECKPOINT_PATHS = (",
                "line_count": 17,
            }
        },
        {
            "span": {
                "start": '+CHECKPOINTS["porta-box424-classification"] = (',
                "line_count": 4,
            }
        },
        {
            "span": {
                "start": '+PARTIAL_CHECKPOINT_HUNKS["porta-box424-classification"] = {',
                "line_count": 16,
            }
        },
        {
            "span": {
                "start": '+PARTIAL_CHECKPOINT_CONTEXT["porta-box424-classification"] = {',
                "line_count": 3,
            }
        },
    ),
    "scripts/run_cmake.py": (
        '+            "bench-porta-preamp",',
        {
            "span": {
                "start": "+def bench_porta_preamp(cmake: str) -> None:",
                "line_count": 12,
            }
        },
        '+    elif action == "bench-porta-preamp":',
        "+        bench_porta_preamp(cmake)",
    ),
    "scripts/web.py": (
        '+        "test-porta-preamp",',
        '+    elif action == "test-porta-preamp":',
        "+        browser_test(porta_preamp_only=True)",
    ),
    "web/app.js": (
        '+  "PortaBox 424-inspired drive · project-authored",',
    ),
}
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["porta-box424-classification"] = (
    PARTIAL_CHECKPOINT_LINE_SELECTORS["porta-box424-classification"]
)
PARTIAL_CHECKPOINT_LINE_SELECTORS["porta-box424-classification"] = {
    "make/publish.mk": (
        "+PUBLISH_CHECKPOINTS += porta-box424-classification",
        "+.PHONY: publish-porta-box424-classification-plan stage-porta-box424-classification publish-porta-box424-classification",
        "+publish-porta-box424-classification-plan:",
        '+\t$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint "porta-box424-classification"',
        "+stage-porta-box424-classification:",
        '+\t$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint "porta-box424-classification"',
        "+publish-porta-box424-classification:",
        '+\t$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint "porta-box424-classification"',
    ),
    "scripts/web.py": (
        '+            "const portaPreampWasmBytes=module._tf_chain_effect_memory_bytes(chain,73);"',
        '+            "portaPreamp:{category:\'Drive & fuzz\',effectIndex:73,memoryBytes:portaPreampWasmBytes},"',
    ),
}
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["porta-box424-classification"] = (
    PARTIAL_CHECKPOINT_LINE_SELECTORS["porta-box424-classification"]
)
PARTIAL_CHECKPOINT_LINE_SELECTORS["fender-stereo-harmonic-tremolo"] = {
    "make/publish.mk": (
        "+.PHONY: publish-fender-stereo-harmonic-tremolo-plan stage-fender-stereo-harmonic-tremolo publish-fender-stereo-harmonic-tremolo",
        "+publish-fender-stereo-harmonic-tremolo-plan:",
        "+\t$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint fender-stereo-harmonic-tremolo",
        "+stage-fender-stereo-harmonic-tremolo:",
        "+\t$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint fender-stereo-harmonic-tremolo",
        "+publish-fender-stereo-harmonic-tremolo:",
        "+\t$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint fender-stereo-harmonic-tremolo",
    ),
    "scripts/run_cmake.py": (
        {"span": {
            "start": "+def bench_stereo_harmonic_tremolo(cmake: str) -> None:",
            "line_count": 6,
        }},
        '+            "bench-stereo-harmonic-tremolo",',
        '+    elif action == "bench-stereo-harmonic-tremolo":',
        "+        bench_stereo_harmonic_tremolo(cmake)",
    ),
    "web/app.js": (
        '+  "Stereo Harmonic Tremolo · project-authored",',
        "+  stereoHarmonicTremolo: [3, 0.55, 800, 0.7, 0.65, 10],",
        {"span": {
            "start": '+const stereoHarmonicTremoloRate = document.querySelector("#stereo-harmonic-tremolo-rate-hz");',
            "line_count": 154,
        }},
        "-    const expectedEffectIds = Array.from({ length: 133 }, (_, index) => index);",
        "+    const expectedEffectIds = Array.from({ length: 134 }, (_, index) => index);",
        '-    const focusedEffectOnly = ["studio-pan-delay", "stadium-dynamics-sidechain", "fast-hard-gate", "fractal-plex-verb", "cabinet-ir-filters", "muff-fuzz", "glooper", "fractal-tremolo-start-phase", "ladder-filter"].includes(',
        '+    const focusedEffectOnly = ["studio-pan-delay", "stadium-dynamics-sidechain", "fast-hard-gate", "fractal-plex-verb", "cabinet-ir-filters", "muff-fuzz", "glooper", "fractal-tremolo-start-phase", "ladder-filter", "stereo-harmonic-tremolo"].includes(',
        "+     // Stereo Harmonic Tremolo has its own local-guitar Play smoke, not an offline CLI reference stage.",
        "+     parityEnabled[133] = false;",
        {"span": {
            "start": '+        if (new URLSearchParams(location.search).get("selftest") === "stereo-harmonic-tremolo") {',
            "line_count": 18,
        }},
    ),
}
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fender-stereo-harmonic-tremolo"] = PARTIAL_CHECKPOINT_LINE_SELECTORS[
    "fender-stereo-harmonic-tremolo"
]

PARTIAL_CHECKPOINT_LINE_SELECTORS["stadium-ratchet"] = {
    "CMakeLists.txt": (
        "+    src/effects/ratchet.cpp",
        "+add_executable(tabletfx_ratchet_bench apps/ratchet_bench.cpp)",
        "+target_link_libraries(tabletfx_ratchet_bench PRIVATE tabletfx_core)",
        "+    add_executable(tabletfx_ratchet_tests tests/test_ratchet.cpp)",
        "+    target_link_libraries(tabletfx_ratchet_tests PRIVATE tabletfx_core)",
        "+    add_test(NAME tabletfx_ratchet_tests COMMAND tabletfx_ratchet_tests)",
    ),
    "EFFECTS_MATRIX.md": (
        "-**Current picker additions and classifications (2026-11-30):** the categorized browser picker contains 134 effects. Stereo Harmonic Tremolo is project-authored at ID 133 / display number 134 in **Modulation**, disabled by default. The Fractal-family Ladder Filter / Touch-Ladder is project-authored at ID 132 / display number 133 in **Filters & wah**, disabled by default. The project-authored Two-Lane Glooper-Inspired Looper is ID 131 / display number 132 in **Loop & performance**, disabled by default; Two-Stage Fuzz is ID 130 / display number 131 in **Drive & fuzz**; Fractal-inspired Plex Verb is ID 129 / display number 130 in **Reverb**. The existing Porta Preamp at picker ID 73 / display 74 is correctly listed under **Drive & fuzz** as PortaBox 424-inspired role coverage; it was not duplicated.",
        "+**Current picker additions and classifications (2026-11-30):** the categorized browser picker contains 135 effects. Ratchet is project-authored at ID 134 / display number 135 in **Delay**, disabled by default. Stereo Harmonic Tremolo is project-authored at ID 133 / display number 134 in **Modulation**, disabled by default. The Fractal-family Ladder Filter / Touch-Ladder is project-authored at ID 132 / display number 133 in **Filters & wah**, disabled by default. The project-authored Two-Lane Glooper-Inspired Looper is ID 131 / display number 132 in **Loop & performance**, disabled by default; Two-Stage Fuzz is ID 130 / display number 131 in **Drive & fuzz**; Fractal-inspired Plex Verb is ID 129 / display number 130 in **Reverb**. The existing Porta Preamp at picker ID 73 / display 74 is correctly listed under **Drive & fuzz** as PortaBox 424-inspired role coverage; it was not duplicated.",
        "+| `ratchet` | Delay | Line 6 Helix Stadium Ratchet: post-engage audio-snippet capture/repeat; documented Time examples 1/1, 1/16, 1/32; Normal/Dry Kill/Mute All, FX Level, Level. Project-authored parameters (1–2000 ms, 0–100% FX Level, 0–200% Level) because Line 6 publishes no numeric ranges/defaults beyond Normal. Mono/stereo role coverage only; no Line 6 DSP/settings/sound parity. Picker ID 134 / display 135; disabled by default. Native/WASM state and desktop benchmark, browser Play/reset/operation checks, and Windows cross-build are in `LATENCY_AND_QUALITY.md`; human listening and device timing remain open. |",
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "+| Delay | **Ratchet:** post-engage captured audio snippet loops; Time examples 1/1, 1/16, 1/32; Operation Normal/Dry Kill/Mute All; FX Level and Level. | Project-authored Ratchet is categorized at Delay ID 134 / display 135. Its values are independent choices because Line 6 publishes no numeric bounds/defaults for these controls beyond Normal as the Operation default. See the dated implementation/checklist entry below. |",
        {"span": {"start": "+### Line 6 Helix Stadium XL Ratchet — project-authored (2026-11-30)", "line_count": 6}},
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {"span": {"start": "+## Line 6 Helix Stadium XL Ratchet (2026-11-30)", "line_count": 9}},
    ),
    "LATENCY_AND_QUALITY.md": (
        {"span": {"start": "+## Line 6 Helix Stadium Ratchet — project-authored (2026-11-30)", "line_count": 6}},
    ),
    "RESEARCH.md": (
        {"span": {"start": "+## Line 6 Helix Stadium XL Ratchet (2026-11-30)", "line_count": 8}},
    ),
    "research-state.json": (
        {"span": {"hunk_header": "@@ -2856,0 +2857,43 @@", "start": "+    {", "line_count": 43}},
    ),
    "make/effects.mk": (
        {"span": {"start": "+.PHONY: test-ratchet web-test-ratchet bench-ratchet", "line_count": 9}},
    ),
    "make/publish.mk": (
        "+.PHONY: publish-stadium-ratchet-plan stage-stadium-ratchet publish-stadium-ratchet",
        "+publish-stadium-ratchet-plan:",
        "+\t$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint stadium-ratchet",
        "+stage-stadium-ratchet:",
        "+\t$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint stadium-ratchet",
        "+publish-stadium-ratchet:",
        "+\t$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint stadium-ratchet",
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {"start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["stadium-ratchet"] = {', "line_count": 118}},
    ),
    "scripts/publish_checkpoint.py": (
        {"span": {"start": "+STADIUM_RATCHET_CHECKPOINT_PATHS = (", "line_count": 52}},
    ),
    "scripts/run_cmake.py": (
        {"span": {"start": "+def bench_ratchet(cmake: str) -> None:", "line_count": 9}},
        '+             "bench-ratchet",',
        '+    elif action == "bench-ratchet":',
        "+        bench_ratchet(cmake)",
    ),
    "scripts/web.py": (
        '+        "_tf_chain_set_ratchet",',
        '+        str(ROOT / "src" / "effects" / "ratchet.cpp"),',
        "-                  stereo_harmonic_tremolo_only: bool = False) -> None:",
        "+                  stereo_harmonic_tremolo_only: bool = False,",
        "+                  ratchet_only: bool = False) -> None:",
        "-                     or stereo_harmonic_tremolo_only",
        "+                      or stereo_harmonic_tremolo_only or ratchet_only",
        "+        elif ratchet_only:",
        '+            url = base_url + "/web/index.html?selftest=ratchet"',
        "+                or ratchet_only",
        '+        "test-ratchet",',
        '+    elif action == "test-ratchet":',
        "+        browser_test(ratchet_only=True)",
    ),
    "include/tabletfx/effects.hpp": (
        '+#include "tabletfx/effects/ratchet.hpp"',
    ),
    "src/web/wasm_chain.cpp": (
        {"span": {"hunk_header": "@@ -82,0 +83 @@", "start": '+#include "tabletfx/effects/ratchet.hpp"', "line_count": 1}},
        {"span": {"hunk_header": "@@ -799,0 +801,13 @@ public:", "start": "+        if (index == 134U) {", "line_count": 13}},
        {"span": {"hunk_header": "@@ -1246,0 +1261,7 @@ public:", "start": "+        if (index == 134U) {", "line_count": 7}},
        {"span": {"hunk_header": "@@ -1342,0 +1364,5 @@ public:", "start": "+        if (ratchet_) {", "line_count": 5}},
        {"span": {"hunk_header": "@@ -4751,0 +4778 @@ public:", "start": "+        if (ratchet_) bytes += ratchet_->memory_bytes();", "line_count": 1}},
        {"span": {"hunk_header": "@@ -5008,0 +5036,6 @@ public:", "start": "+        if (index == 134U && ratchet_) {", "line_count": 6}},
        {"span": {"hunk_header": "@@ -5068,0 +5102 @@ private:", "start": "+        case 134U: return ratchet_ != nullptr && ratchet_->enabled();", "line_count": 1}},
        {"span": {"hunk_header": "@@ -5145,0 +5180,14 @@ public:", "start": "+    void configure_ratchet(const float* values) noexcept {", "line_count": 14}},
        {"span": {"hunk_header": "@@ -5241,0 +5290,2 @@ public:", "start": "+    std::unique_ptr<tabletfx::effects::Ratchet> ratchet_;", "line_count": 2}},
        {"span": {"hunk_header": "@@ -5898,0 +5949,10 @@ TABLETFX_WASM_EXPORT void tf_chain_set_stereo_harmonic_tremolo(", "start": "+TABLETFX_WASM_EXPORT void tf_chain_set_ratchet(", "line_count": 10}},
    ),
    "web/audio-worklet.js": (
        '+EFFECTS.push("ratchet");',
        {"span": {"start": '+        } else if (index === EFFECTS.indexOf("ratchet")) {', "line_count": 10}},
        {"span": {"start": '+    } else if (message.type === "ratchet" && this.ready) {', "line_count": 2}},
    ),
    "web/app.js": (
        '+  "Ratchet · project-authored buffer sampler",',
        "+  ratchet: [0.125, 0.5, 1, 0],",
        {"span": {"start": '+const ratchetTime = document.querySelector("#ratchet-time-ms");', "line_count": 25}},
        {"span": {"start": "+async function runRatchetBrowserSmokeTest(reference, captureView, captureBuffer) {", "line_count": 136}},
        {"line": {"operation": "+    const expectedEffectIds = Array.from({ length: 135 }, (_, index) => index);", "hunk_context": "async function runBrowserSelfTest()", "expected_count": 1}},
        "-    const expectedEffectIds = Array.from({ length: 134 }, (_, index) => index);",
        "-    if (!focusedEffectOnly && (EFFECT_NAMES.length !== 132 || effectRows.length !== 132 ||",
        {"line": {"operation": "+    if (!focusedEffectOnly && (EFFECT_NAMES.length !== 135 || effectRows.length !== 135 ||", "hunk_context": "async function runBrowserSelfTest()", "expected_count": 1}},
        '+                           !EFFECT_NAMES[134]?.startsWith("Ratchet · project-authored buffer sampler") ||',
        '+                           effectRows[134]?.dataset.category !== "delay" ||',
        '+                           effectRows[134]?.querySelector(".effect-category-tag")?.textContent !== "Delay" ||',
        '+                           DEFAULT_PARAMETERS.ratchet.join(",") !== "0.125,0.5,1,0" ||',
        "+                           initialEffectState[134] ||",
        {"span": {"hunk_header": "@@ -23454,0 +23623,2 @@ async function runBrowserSelfTest() {", "start": "+                           throw new Error(`The effect picker must list 135 ordered, categorized effects (IDs 0–134), including the existing Fractal and Stadium entries, project-authored effects through Ladder Filter, Stereo Harmonic Tremolo ID 133, and Ratchet ID 134; existing IDs and optional-disabled defaults must stay stable. names=${EFFECT_NAMES.length}, rows=${effectRows.length}, ids=${effectIds.length}/${effectIds.at(-1)}, memory=${effectMemory.length}/${effectMemory[134]}, enabled=${initialEffectState[134]}, audio=${audioStatus.textContent}/${audioStatus.dataset.state}.`);", "line_count": 2}},
        "-      throw new Error(`Delay category check failed: expected 22 IDs 21,38,39,40,41,42,54,55,62,64,66,68,72,75,76,84,91,92,117,118,123,125; actual=${delayIds.join(\",\")}, count=${effectCount.value}; the chain state must remain unchanged.`);",
        "+      throw new Error(`Delay category check failed: expected 23 IDs including Ratchet 134; actual=${delayIds.join(\",\")}, count=${effectCount.value}; the chain state must remain unchanged.`);",
        "+      // Ratchet has its own local-guitar Play smoke, not an offline CLI reference stage.",
        "+      parityEnabled[134] = false;",
        {"span": {"start": '+        if (new URLSearchParams(location.search).get("selftest") === "ratchet") {', "line_count": 18}},
    ),
    "web/index.html": (
        '+        <label class="effect-row" data-category="delay"><input type="checkbox" data-effect="134"><span class="effect-number">135</span><span class="effect-name">Ratchet Buffer Sampler · project-authored</span><span class="effect-default">125 ms · Normal · 50% FX Level · disabled by default</span><span class="effect-category-tag">Delay</span></label>',
        {"span": {"start": '+      <div class="effect-parameter-group" aria-label="Ratchet controls">', "line_count": 10}},
    ),
}
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["stadium-ratchet"] = PARTIAL_CHECKPOINT_LINE_SELECTORS[
    "stadium-ratchet"
]

PARTIAL_CHECKPOINT_LINE_SELECTORS["stadium-nonlinear-reverb"] = {
    "CMakeLists.txt": (
        "+    src/effects/nonlinear_reverb.cpp",
        "+add_executable(tabletfx_nonlinear_reverb_bench apps/nonlinear_reverb_bench.cpp)",
        "+target_link_libraries(tabletfx_nonlinear_reverb_bench PRIVATE tabletfx_core)",
        "+    add_executable(tabletfx_nonlinear_reverb_tests",
        "+        tests/test_nonlinear_reverb.cpp)",
        "+    target_link_libraries(tabletfx_nonlinear_reverb_tests PRIVATE tabletfx_core)",
        "+    add_test(NAME tabletfx_nonlinear_reverb_tests",
        "+        COMMAND tabletfx_nonlinear_reverb_tests)",
    ),
    "EFFECTS_MATRIX.md": (
        "-**Current picker additions and classifications (2026-11-30):** the categorized browser picker contains 135 effects. Ratchet is project-authored at ID 134 / display number 135 in **Delay**, disabled by default. Stereo Harmonic Tremolo is project-authored at ID 133 / display number 134 in **Modulation**, disabled by default. The Fractal-family Ladder Filter / Touch-Ladder is project-authored at ID 132 / display number 133 in **Filters & wah**, disabled by default. The project-authored Two-Lane Glooper-Inspired Looper is ID 131 / display number 132 in **Loop & performance**, disabled by default; Two-Stage Fuzz is ID 130 / display number 131 in **Drive & fuzz**; Fractal-inspired Plex Verb is ID 129 / display number 130 in **Reverb**. The existing Porta Preamp at picker ID 73 / display 74 is correctly listed under **Drive & fuzz** as PortaBox 424-inspired role coverage; it was not duplicated.",
        "+**Current picker additions and classifications (2026-12-01):** the categorized browser picker contains 136 effects. Nonlinear Reverb is project-authored at ID 135 / display number 136 in **Reverb**, disabled by default. Ratchet is project-authored at ID 134 / display number 135 in **Delay**, disabled by default. Stereo Harmonic Tremolo is project-authored at ID 133 / display number 134 in **Modulation**, disabled by default. The Fractal-family Ladder Filter / Touch-Ladder is project-authored at ID 132 / display number 133 in **Filters & wah**, disabled by default. The project-authored Two-Lane Glooper-Inspired Looper is ID 131 / display number 132 in **Loop & performance**, disabled by default; Two-Stage Fuzz is ID 130 / display number 131 in **Drive & fuzz**; Fractal-inspired Plex Verb is ID 129 / display number 130 in **Reverb**. The existing Porta Preamp at picker ID 73 / display 74 is correctly listed under **Drive & fuzz** as PortaBox 424-inspired role coverage; it was not duplicated.",
        {"span": {"start": "+## Line 6 Helix Stadium XL Nonlinear Reverb (2026-12-01)", "line_count": 5}},
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {"span": {"start": "+## Line 6 Helix Stadium XL — Nonlinear Reverb (2026-12-01)", "line_count": 9}},
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {"span": {"start": "+## Line 6 Helix Stadium XL Nonlinear Reverb (2026-12-01)", "line_count": 10}},
    ),
    "LATENCY_AND_QUALITY.md": (
        {"span": {"start": "+## Line 6 Helix Stadium XL Nonlinear Reverb (2026-12-01)", "line_count": 7}},
    ),
    "RESEARCH.md": (
        {"span": {"hunk_header": "@@ -926,0 +927,10 @@ TabletFX implements its own opt-in ±50 percentage-point offset on existing Pitc", "start": "+", "start_occurrence": 1, "expected_start_count": [5], "line_count": 10}},
    ),
    "research-state.json": (
        {"span": {"hunk_header": "@@ -2258,0 +2259,45 @@", "start": "+    },", "line_count": 45}},
    ),
    "make/effects.mk": (
        {"span": {"start": "+.PHONY: test-nonlinear-reverb", "line_count": 14}},
    ),
    "make/publish.mk": (
        {"span": {"start": "+PUBLISH_CHECKPOINTS += stadium-nonlinear-reverb", "line_count": 10}},
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {"start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["stadium-nonlinear-reverb"] = {', "line_count": 72}},
    ),
    "scripts/publish_checkpoint.py": (
        {"span": {"start": "+STADIUM_NONLINEAR_REVERB_CHECKPOINT_PATHS = (", "line_count": 52}},
    ),
    "scripts/run_cmake.py": (
        '+             "bench-nonlinear-reverb",',
        '+    elif action == "bench-nonlinear-reverb":',
        "+        bench_nonlinear_reverb(cmake)",
    ),
    "scripts/web.py": (
        '+        "_tf_chain_set_nonlinear_reverb",',
        '+        str(ROOT / "src" / "effects" / "nonlinear_reverb.cpp"),',
        "-                  ratchet_only: bool = False) -> None:",
        "+                  ratchet_only: bool = False,",
        "+                  nonlinear_reverb_only: bool = False) -> None:",
        "-                      or stereo_harmonic_tremolo_only or ratchet_only",
        "+                       or stereo_harmonic_tremolo_only or ratchet_only",
        "+                       or nonlinear_reverb_only",
        "+        if nonlinear_reverb_only:",
        "+            append_pcm_silence(input_path, 24000)",
        '+            print("Nonlinear Reverb tail check: appended 24,000 zero PCM frames (500 ms) after the 48,000-frame DI.")',
        "+        elif nonlinear_reverb_only:",
        '+            url = base_url + "/web/index.html?selftest=nonlinear-reverb"',
        "-                or ratchet_only",
        "+                or ratchet_only or nonlinear_reverb_only",
        '+        "test-nonlinear-reverb",',
        '+    elif action == "test-nonlinear-reverb":',
        "+        browser_test(nonlinear_reverb_only=True)",
    ),
    "include/tabletfx/effects.hpp": (
        '+#include "tabletfx/effects/nonlinear_reverb.hpp"',
    ),
    "src/web/wasm_chain.cpp": (
        {"span": {"hunk_header": "@@ -813,0 +814,16 @@ public:", "start": "+        if (index == 135U) {", "line_count": 16}},
        {"span": {"hunk_header": "@@ -1267,0 +1284,11 @@ public:", "start": "+        if (index == 135U) {", "line_count": 11}},
        {"span": {"hunk_header": "@@ -1368,0 +1396 @@ public:", "start": "+        if (nonlinear_reverb_) nonlinear_reverb_->reset();", "line_count": 1}},
        {"span": {"hunk_header": "@@ -4778,0 +4807 @@ public:", "start": "+        if (nonlinear_reverb_) bytes += nonlinear_reverb_->memory_bytes();", "line_count": 1}},
        {"span": {"hunk_header": "@@ -5041,0 +5071,6 @@ public:", "start": "+        if (index == 135U && nonlinear_reverb_) {", "line_count": 6}},
        {"span": {"hunk_header": "@@ -5102,0 +5138 @@ private:", "start": "+        case 135U: return nonlinear_reverb_enabled_ && nonlinear_reverb_ != nullptr;", "line_count": 1}},
        {"span": {"hunk_header": "@@ -5193,0 +5230,27 @@ public:", "start": "+    void configure_nonlinear_reverb(const float* values) noexcept {", "line_count": 27}},
        {"span": {"hunk_header": "@@ -5291,0 +5355,5 @@ public:", "start": "+    std::unique_ptr<tabletfx::effects::NonlinearReverb> nonlinear_reverb_;", "line_count": 5}},
        {"span": {"hunk_header": "@@ -5958,0 +6027,13 @@ TABLETFX_WASM_EXPORT void tf_chain_set_ratchet(", "start": "+TABLETFX_WASM_EXPORT void tf_chain_set_nonlinear_reverb(", "line_count": 13}},
    ),
    "web/audio-worklet.js": (
        '+EFFECTS.push("nonlinear-reverb");',
        {"span": {"start": '+        } else if (index === EFFECTS.indexOf("nonlinear-reverb")) {', "line_count": 10}},
        {"span": {"start": '+    } else if (message.type === "nonlinear-reverb" && this.ready) {', "line_count": 2}},
    ),
    "web/app.js": (
        '+  "Nonlinear Reverb · project-authored Helix Stadium-inspired",',
        "+  nonlinearReverb: [1.2, 15, 3, 0, 0.35, 0, 0.55, 80, 12000, 0.15, 0.5, 0.7, 1],",
        {"span": {"start": "+const nonlinearReverbControls = {", "line_count": 62}},
        {"span": {"start": "+async function runNonlinearReverbBrowserSmokeTest(", "line_count": 240}},
        "-                           effectRows[134]?.dataset.category !== \"delay\" ||",
        "-                           effectRows[134]?.querySelector(\".effect-category-tag\")?.textContent !== \"Delay\" ||",
        "+                            effectRows[134]?.dataset.category !== \"delay\" ||",
        "+                            effectRows[134]?.querySelector(\".effect-category-tag\")?.textContent !== \"Delay\" ||",
        "+                            !EFFECT_NAMES[135]?.startsWith(\"Nonlinear Reverb · project-authored Helix Stadium-inspired\") ||",
        "+                            effectRows[135]?.dataset.category !== \"reverb\" ||",
        "+                            effectRows[135]?.querySelector(\".effect-category-tag\")?.textContent !== \"Reverb\" ||",
        "-                           throw new Error(`The effect picker must list 135 ordered, categorized effects (IDs 0–134), including the existing Fractal and Stadium entries, project-authored effects through Ladder Filter, Stereo Harmonic Tremolo ID 133, and Ratchet ID 134; existing IDs and optional-disabled defaults must stay stable. names=${EFFECT_NAMES.length}, rows=${effectRows.length}, ids=${effectIds.length}/${effectIds.at(-1)}, memory=${effectMemory.length}/${effectMemory[134]}, enabled=${initialEffectState[134]}, audio=${audioStatus.textContent}/${audioStatus.dataset.state}.`);",
        "+                            throw new Error(`The effect picker must list 136 ordered, categorized effects (IDs 0–135), including the existing Fractal and Stadium entries, project-authored effects through Ladder Filter, Stereo Harmonic Tremolo ID 133, Ratchet ID 134, and Nonlinear Reverb ID 135; existing IDs and optional-disabled defaults must stay stable. names=${EFFECT_NAMES.length}, rows=${effectRows.length}, ids=${effectIds.length}/${effectIds.at(-1)}, memory=${effectMemory.length}/${effectMemory[135]}, ratchetEnabled=${initialEffectState[134]}, enabled=${initialEffectState[135]}, audio=${audioStatus.textContent}/${audioStatus.dataset.state}.`);",
        {"span": {"hunk_header": "@@ -26835,0 +27143,18 @@ async function runBrowserSelfTest() {", "start": "+        if (new URLSearchParams(location.search).get(\"selftest\") === \"nonlinear-reverb\") {", "line_count": 18}},
    ),
    "web/index.html": (
        '+        <label class="effect-row" data-category="reverb"><input type="checkbox" data-effect="135"><span class="effect-number">136</span><span class="effect-name">Nonlinear Reverb · project-authored Helix Stadium-inspired</span><span class="effect-default">1.2 s · Gaussian · 35% mix · disabled by default</span><span class="effect-category-tag">Reverb</span></label>',
        {"span": {"start": '+      <div class="effect-parameter-group" aria-label="Nonlinear Reverb controls">', "line_count": 19}},
    ),
}
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["stadium-nonlinear-reverb"] = PARTIAL_CHECKPOINT_LINE_SELECTORS[
    "stadium-nonlinear-reverb"
]

PARTIAL_CHECKPOINT_LINE_SELECTORS["stadium-heliosphere-delay"] = {
    "IMPLEMENTATION_CHECKLIST.md": (
        {"span": {"start": "+- [x] A subsequent `make bench-heliosphere-delay` run on 2026-12-01 again measured 830,688 B native state, zero fixed latency, and zero deadline misses. p50/p95/p99/p99.9/max percentages of the 2.66667 ms callback budget: default 0.26925/0.27379/0.41400/0.56363/1.04029%; maximum controls 0.27075/0.38250/0.41550/0.59250/86.47211%. The maximum-controls profile had one high maximum in this run; its cause is unknown. These isolated desktop numbers do not predict target-device timing.", "line_count": 1}},
    ),
    "LATENCY_AND_QUALITY.md": (
        {"span": {"start": "+A subsequent `make bench-heliosphere-delay` run on 2026-12-01, using the same machine and callback setup, again reported 830,688 B native state, zero fixed latency, and zero deadline misses. Callback-budget percentages were: default p50/p95/p99/p99.9/max 0.26925/0.27379/0.41400/0.56363/1.04029%; maximum controls 0.27075/0.38250/0.41550/0.59250/86.47211%. The maximum-controls profile had one high maximum in this run; no cause is inferred. These isolated desktop measurements do not predict target-device timing.", "line_count": 2}},
    ),
    "research-state.json": (
        {"span": {"start": '+        "benchmark_rerun_2026_12_01": "Subsequent make bench-heliosphere-delay run on AMD Ryzen 9 5950X Release, 48 kHz stereo/128 frames, 2,000 warmups and 20,000 callbacks/profile, 2.66667 ms deadline. Native memory 830,688 B, fixed latency 0, zero deadline misses. Default p50/p95/p99/p99.9/max callback-budget percentages 0.26925/0.27379/0.41400/0.56363/1.04029%; maximum controls 0.27075/0.38250/0.41550/0.59250/86.47211%. One high maximum occurred in the maximum-controls profile; cause is unknown. Desktop host timing does not predict target-device performance.",', "line_count": 1}},
    ),
    "make/publish.mk": (
        {"span": {"start": "+.PHONY: isolated-stadium-heliosphere-delay-plan isolated-stadium-heliosphere-delay-publish", "end": "+\t$(PYTHON) scripts/publish_isolated_checkpoint.py publish stadium-heliosphere-delay"}},
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {"start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["stadium-heliosphere-delay"] = {', "end": "+}", "end_after_start": True}},
    ),
}
PARTIAL_CHECKPOINT_LINE_SELECTORS["stadium-heliosphere-delay"]["web/app.js"] = (
    '-                            throw new Error(`The effect picker must list 136 ordered, categorized effects (IDs 0–135), including the existing Fractal and Stadium entries, project-authored effects through Ladder Filter, Stereo Harmonic Tremolo ID 133, Ratchet ID 134, and Nonlinear Reverb ID 135; existing IDs and optional-disabled defaults must stay stable. names=${EFFECT_NAMES.length}, rows=${effectRows.length}, ids=${effectIds.length}/${effectIds.at(-1)}, memory=${effectMemory.length}/${effectMemory[135]}, ratchetEnabled=${initialEffectState[134]}, enabled=${initialEffectState[135]}, audio=${audioStatus.textContent}/${audioStatus.dataset.state}.`);',
    '+                             throw new Error(`The effect picker must list 137 ordered, categorized effects (IDs 0–136), including the existing Fractal and Stadium entries, project-authored effects through Ladder Filter, Stereo Harmonic Tremolo ID 133, Ratchet ID 134, Nonlinear Reverb ID 135, and Heliosphere-Inspired Delay ID 136; existing IDs and optional-disabled defaults must stay stable. names=${EFFECT_NAMES.length}, rows=${effectRows.length}, ids=${effectIds.length}/${effectIds.at(-1)}, memory=${effectMemory.length}/${effectMemory[136]}, ratchetEnabled=${initialEffectState[134]}, nonlinearEnabled=${initialEffectState[135]}, heliosphereEnabled=${initialEffectState[136]}, audio=${audioStatus.textContent}/${audioStatus.dataset.state}.`);',
    '-    if (delayIds.join(",") !== "21,38,39,40,41,42,54,55,62,64,66,68,72,75,76,84,91,92,117,118,123,125" || effectCount.value !== `22 of ${effectRows.length}` ||',
    '+    if (delayIds.join(",") !== "21,38,39,40,41,42,54,55,62,64,66,68,72,75,76,84,91,92,117,118,123,125,134,136" || effectCount.value !== `24 of ${effectRows.length}` ||',
    '-      throw new Error(`Delay category check failed: expected 23 IDs including Ratchet 134; actual=${delayIds.join(",")}, count=${effectCount.value}; the chain state must remain unchanged.`);',
    '+      throw new Error(`Delay category check failed: expected 24 IDs including Ratchet 134 and Heliosphere-Inspired Delay 136; actual=${delayIds.join(",")}, count=${effectCount.value}; the chain state must remain unchanged.`);',
)
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["stadium-heliosphere-delay"] = {**PARTIAL_CHECKPOINT_LINE_SELECTORS["stadium-heliosphere-delay"],
    "scripts/checkpoint_line_selectors.py": ({"span": {"hunk_headers": ["@@ -3764,0 +3765,85 @@ PARTIAL_CHECKPOINT_LINE_SELECTORS[\"stadium-nonlinear-reverb\"] = {", "@@ -3764,0 +3765,100 @@ PARTIAL_CHECKPOINT_LINE_SELECTORS[\"stadium-nonlinear-reverb\"] = {"], "start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["stadium-heliosphere-delay"] = {', "line_count_by_header": {"@@ -3764,0 +3765,85 @@ PARTIAL_CHECKPOINT_LINE_SELECTORS[\"stadium-nonlinear-reverb\"] = {": 85, "@@ -3764,0 +3765,100 @@ PARTIAL_CHECKPOINT_LINE_SELECTORS[\"stadium-nonlinear-reverb\"] = {": 100}}},),
    "scripts/web.py": ('+        "_tf_chain_set_heliosphere_delay",', '+        str(ROOT / "src" / "effects" / "heliosphere_delay.cpp"),', {"line": {"hunk_context": "def browser_test(", "operation": "+                  heliosphere_delay_only: bool = False) -> None:", "expected_count": 1}}, {"line": {"hunk_context": "def browser_test(", "operation": "+                        or nonlinear_reverb_only or heliosphere_delay_only", "expected_count": 1}}, {"span": {"hunk_context": "@@ -933,0 +938,3 @@ def browser_test(", "start": "+        if heliosphere_delay_only:", "line_count": 3}}, {"span": {"hunk_context": "@@ -1426,0 +1434,2 @@ def browser_test(", "start": "+        elif heliosphere_delay_only:", "line_count": 2}}, '+        "test-heliosphere-delay",', '+    elif action == "test-heliosphere-delay":', '+        browser_test(heliosphere_delay_only=True)'),
    "src/web/wasm_chain.cpp": ({"span": {"hunk_header": "@@ -829,0 +830,16 @@ public:", "start": "+        if (index == 136U) {", "line_count": 16}}, {"span": {"hunk_header": "@@ -1294,0 +1311,11 @@ public:", "start": "+        if (index == 136U) {", "line_count": 11}}, {"span": {"hunk_header": "@@ -1396,0 +1424 @@ public:", "start": "+        if (heliosphere_delay_) heliosphere_delay_->reset();", "line_count": 1}}, {"span": {"hunk_header": "@@ -4807,0 +4836 @@ public:", "start": "+        if (heliosphere_delay_) bytes += heliosphere_delay_->memory_bytes();", "line_count": 1}}, {"span": {"hunk_header": "@@ -5076,0 +5106,6 @@ public:", "start": "+        if (index == 136U && heliosphere_delay_) {", "line_count": 6}}, {"span": {"hunk_header": "@@ -5138,0 +5174 @@ private:", "start": "+        case 136U: return heliosphere_delay_enabled_ && heliosphere_delay_ != nullptr;", "line_count": 1}}, {"span": {"hunk_header": "@@ -5256,0 +5293,20 @@ public:", "start": "+    void configure_heliosphere_delay(const float* values) noexcept {", "line_count": 20}}, {"span": {"hunk_header": "@@ -5359,0 +5416,5 @@ public:", "start": "+    std::unique_ptr<tabletfx::effects::HeliosphereDelay> heliosphere_delay_;", "line_count": 5}}, {"span": {"hunk_header": "@@ -6039,0 +6101,13 @@ TABLETFX_WASM_EXPORT void tf_chain_set_nonlinear_reverb(", "start": "+TABLETFX_WASM_EXPORT void tf_chain_set_heliosphere_delay(", "line_count": 13}}),
    "web/audio-worklet.js": ('+EFFECTS.push("heliosphere-delay");', {"span": {"hunk_header": "@@ -1615,0 +1617,10 @@ class TabletFxProcessor extends AudioWorkletProcessor {", "start": '+        } else if (index === EFFECTS.indexOf("heliosphere-delay")) {', "line_count": 10}}, {"span": {"hunk_header": "@@ -1956,0 +1968,2 @@ class TabletFxProcessor extends AudioWorkletProcessor {", "start": '+    } else if (message.type === "heliosphere-delay" && this.ready) {', "line_count": 2}}),
    "web/index.html": ('+        <label class="effect-row" data-category="delay"><input type="checkbox" data-effect="136"><span class="effect-number">137</span><span class="effect-name">Heliosphere-Inspired Delay · project-authored</span><span class="effect-default">380 ms · 35% feedback · 30% feedback-loop reverb · disabled by default</span><span class="effect-category-tag">Delay</span></label>', {"span": {"hunk_header": "@@ -1957,0 +1959,17 @@", "start": '+      <div class="effect-parameter-group" aria-label="Heliosphere-Inspired Delay controls">', "line_count": 17}}),
}
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["stadium-heliosphere-delay"]["FLAGSHIP_EFFECT_COMPARISON.md"] = (
    {"span": {"hunk_context": "@@ -1111,0 +1112,7 @@ Focused native and categorized browser Play/capture tests", "start": "+## Line 6 Helix Stadium XL Heliosphere-Inspired Delay (2026-12-01)", "line_count": 7}},
)
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["stadium-heliosphere-delay"]["IMPLEMENTATION_CHECKLIST.md"] = (
    {"span": {"hunk_context": "@@ -1223,0 +1224,6 @@ Total source requirements: 327; approved additions: 12.", "start": "+## Line 6 Helix Stadium XL Heliosphere-Inspired Delay (2026-12-01)", "line_count": 6}},
)
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["stadium-heliosphere-delay"]["LATENCY_AND_QUALITY.md"] = ({"span": {"hunk_context": "@@ -1305,0 +1306,7 @@ The project-authored Reverb picker ID 135 / display 136 uses a fixed, preallocat", "start": "+## Line 6 Helix Stadium XL Heliosphere-Inspired Delay (2026-12-01)", "line_count": 7}},)
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["stadium-heliosphere-delay"]["RESEARCH.md"] = ({"span": {"hunk_context": "@@ -936,0 +937,7 @@ TabletFX adds a project-authored eight-shape wet-tail reverb at Reverb picker ID", "start": "+## Line 6 Helix Stadium XL Heliosphere-Inspired Delay (2026-12-01)", "line_count": 7}},)
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["stadium-heliosphere-delay"]["make/publish.mk"] = ({"span": {"hunk_context": "@@ -887,0 +888,10 @@ publish-stadium-nonlinear-reverb:", "start": "+PUBLISH_CHECKPOINTS += stadium-heliosphere-delay", "line_count": 10}},)
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["stadium-heliosphere-delay"]["research-state.json"] = ({"span": {"hunk_header": "@@ -2303,0 +2304,41 @@", "start": "+    },", "line_count": 41}},)

PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-chromatic-pitch"]["web/audio-worklet.js"] = (
    "-      this.configureFractalChromaticHarmonizer(",
    "-        parameters.fractalChromaticHarmonizer || [",
    "-          -12, 0, 0.20, -0.65, 0, 0,",
    "-          7, 0, 0.20, -0.20, 0, 0,",
    "-          12, 0, 0.20, 0.20, 0, 0,",
    "-          -5, 0, 0.20, 0.65, 0, 0,",
    "+       this.configureFractalChromaticPitch(",
    "+         parameters.fractalChromaticPitch || [",
    "+           -12, 0, 0.20, -0.65, 0, 0, 0,",
    "+           7, 0, 0.20, -0.20, 0, 0, 0,",
    "+           12, 0, 0.20, 0.20, 0, 0, 0,",
    "+           -5, 0, 0.20, 0.65, 0, 0, 0,",
    "+           1, 0, 0.35, 0, 0.5, 120, 0, 0,",
    "+            1, 1, 1, 1,",
)

PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-chromatic-pitch"]["LATENCY_AND_QUALITY.md"] = (
    {"span": {
        "start": "+Repeat benchmark (2026-12-03, AMD Ryzen 9 5950X, Release; 48 kHz stereo,",
        "end": "+are isolated desktop-host measurements and do not predict tablet DSP use.",
    }},
)

DYNAMIC_BLOOM_LINE_SELECTORS = {
    "CMakeLists.txt": (
        "+    src/effects/dynamic_bloom.cpp",
        "+add_executable(tabletfx_dynamic_bloom_bench apps/dynamic_bloom_bench.cpp)",
        "+target_link_libraries(tabletfx_dynamic_bloom_bench PRIVATE tabletfx_core)",
        "+    add_executable(tabletfx_dynamic_bloom_tests tests/test_dynamic_bloom.cpp)",
        "+    target_link_libraries(tabletfx_dynamic_bloom_tests PRIVATE tabletfx_core)",
        "+    add_test(NAME tabletfx_dynamic_bloom_tests COMMAND tabletfx_dynamic_bloom_tests)",
    ),
    "EFFECTS_MATRIX.md": (
        {"range": {"hunk_header": "@@ -3 +3 @@", "start_index": 0, "end_index": 2, "sha256": "be00cba4b9f64f2eca4119465a85850adffb4aa8b9f9a231166adeb33c3534ab"}},
        {"range": {"hunk_header": "@@ -6,0 +7 @@", "start_index": 0, "end_index": 1, "sha256": "aa11d7262932b1121deeff229b9c9bc8450e513d7cbc9a8feb67dedc1f24e7b1"}},
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {"span": {"start": "+## Line 6 Helix Stadium XL Dynamic Bloom Reverb (2026-12-01)", "line_count": 7}},
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {"span": {"start": "+## Line 6 Helix Stadium XL Dynamic Bloom Reverb (2026-12-01)", "line_count": 6}},
    ),
    "LATENCY_AND_QUALITY.md": (
        {"span": {"start": "+## Line 6 Helix Stadium XL Dynamic Bloom Reverb (2026-12-01)", "line_count": 7}},
    ),
    "RESEARCH.md": (
        {"span": {"start": "+## Line 6 Helix Stadium XL Dynamic Bloom Reverb (2026-12-01)", "line_count": 7}},
    ),
    "research-state.json": (
        {"line": {"operation": "+    },", "hunk_context": "@@ -3017,0", "expected_count": 1}},
        {"span": {"hunk_context": "@@ -3017,0", "start": "+    {", "line_count": 39}},
    ),
    "make/effects.mk": (
        {"span": {"start": "+.PHONY: test-dynamic-bloom web-test-dynamic-bloom web-smoke-dynamic-bloom bench-dynamic-bloom", "end": "+\t$(PYTHON) scripts/run_cmake.py bench-dynamic-bloom", "end_after_start": True}},
    ),
    "make/publish.mk": (
        {"span": {"start": "+PUBLISH_CHECKPOINTS += stadium-dynamic-bloom", "end": "+\t$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint stadium-dynamic-bloom", "end_after_start": True}},
    ),
    "scripts/publish_checkpoint.py": (
        {"span": {"start": "+STADIUM_DYNAMIC_BLOOM_CHECKPOINT_PATHS = (", "end": "+    path: 0 for path in STADIUM_DYNAMIC_BLOOM_CHECKPOINT_PATHS", "end_after_start": True}},
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {"start": "+DYNAMIC_BLOOM_LINE_SELECTORS = {", "line_count": 114}},
    ),
    "scripts/run_cmake.py": (
        {"span": {"start": "+def bench_dynamic_bloom(cmake: str) -> None:", "end": "+def bench_fractal_ladder_filter(cmake: str) -> None:", "end_after_start": True, "end_exclusive": True}},
        '+             "bench-dynamic-bloom",',
        '+    elif action == "bench-dynamic-bloom":',
        '+        bench_dynamic_bloom(cmake)',
    ),
    "scripts/web.py": (
        '+        "_tf_chain_set_dynamic_bloom",',
        '+        str(ROOT / "src" / "effects" / "dynamic_bloom.cpp"),',
        '-                  nonlinear_reverb_only: bool = False) -> None:',
        '+                  nonlinear_reverb_only: bool = False,',
        '+                  dynamic_bloom_only: bool = False) -> None:',
        '+                        or dynamic_bloom_only',
        '+        if dynamic_bloom_only:',
        '+            append_pcm_silence(input_path, 96000)',
        '+            print("Dynamic Bloom tail check: appended 96,000 zero PCM frames (2 s) after the 48,000-frame prerecorded DI.")',
        '+        elif dynamic_bloom_only:',
        '+            url = base_url + "/web/index.html?selftest=dynamic-bloom"',
        '+        "test-dynamic-bloom",',
        '+    elif action == "test-dynamic-bloom":',
        '+        browser_test(dynamic_bloom_only=True)',
    ),
    "include/tabletfx/effects.hpp": (
        '+#include "tabletfx/effects/dynamic_bloom.hpp"',
    ),
    "src/web/wasm_chain.cpp": (
        '+#include "tabletfx/effects/dynamic_bloom.hpp"',
        {"span": {"hunk_context": "@@ -845,0", "start": "+        if (index == 137U) {", "line_count": 15}},
        {"span": {"hunk_context": "@@ -1321,0", "start": "+        if (index == 137U) {", "line_count": 11}},
        '+        if (dynamic_bloom_) dynamic_bloom_->reset();',
        '+        if (dynamic_bloom_) bytes += dynamic_bloom_->memory_bytes();',
        {"span": {"hunk_context": "@@ -5111,0", "start": "+        if (index == 137U && dynamic_bloom_) {", "line_count": 6}},
        '+        case 137U: return dynamic_bloom_enabled_ && dynamic_bloom_ != nullptr;',
        {"span": {"hunk_context": "@@ -5312,0", "start": "+    void configure_dynamic_bloom(const float* values) noexcept {", "line_count": 28}},
        {"span": {"hunk_context": "@@ -5420,0", "start": "+    std::unique_ptr<tabletfx::effects::DynamicBloomReverb> dynamic_bloom_;", "line_count": 5}},
        {"span": {"hunk_context": "@@ -6113,0", "start": "+TABLETFX_WASM_EXPORT void tf_chain_set_dynamic_bloom(", "line_count": 17}},
    ),
    "web/app.js": (
        '+  "Dynamic Bloom Reverb · project-authored",',
        '+  dynamicBloom: [2.4, 0, 1, 0.65, -24, 8, 180, 12, 8000, 0.35, 250, 0, 0, 0, 0.75, 0.25, 0, 1],',
        {"span": {"start": "+const dynamicBloomControls = {", "end": '+  control.addEventListener("change", updateDynamicBloom);', "end_after_start": True}},
        {"span": {"start": "+async function runDynamicBloomBrowserSmokeTest(", "end": "+}", "end_after_start": True}},
        '+                              !EFFECT_NAMES[137]?.startsWith("Dynamic Bloom Reverb · project-authored") ||',
        '+                              effectRows[137]?.dataset.category !== "reverb" ||',
        '+                              effectRows[137]?.querySelector(".effect-category-tag")?.textContent !== "Reverb" ||',
        '+                              DEFAULT_PARAMETERS.dynamicBloom.join(",") !== "2.4,0,1,0.65,-24,8,180,12,8000,0.35,250,0,0,0,0.75,0.25,0,1" ||',
        '+                              Object.values(dynamicBloomControls).length !== 18 ||',
        '-                             throw new Error(`The effect picker must list 137 ordered, categorized effects (IDs 0–136), including the existing Fractal and Stadium entries, project-authored effects through Ladder Filter, Stereo Harmonic Tremolo ID 133, Ratchet ID 134, Nonlinear Reverb ID 135, and Heliosphere-Inspired Delay ID 136; existing IDs and optional-disabled defaults must stay stable. names=${EFFECT_NAMES.length}, rows=${effectRows.length}, ids=${effectIds.length}/${effectIds.at(-1)}, memory=${effectMemory.length}/${effectMemory[136]}, ratchetEnabled=${initialEffectState[134]}, nonlinearEnabled=${initialEffectState[135]}, heliosphereEnabled=${initialEffectState[136]}, audio=${audioStatus.textContent}/${audioStatus.dataset.state}.`);',
        '+                              throw new Error(`The effect picker must list 138 ordered, categorized effects (IDs 0–137), including the existing Fractal and Stadium entries, project-authored effects through Dynamic Bloom Reverb ID 137; existing IDs and optional-disabled defaults must stay stable. names=${EFFECT_NAMES.length}, rows=${effectRows.length}, ids=${effectIds.length}/${effectIds.at(-1)}, memory=${effectMemory.length}/${effectMemory[137]}, ratchetEnabled=${initialEffectState[134]}, nonlinearEnabled=${initialEffectState[135]}, heliosphereEnabled=${initialEffectState[136]}, dynamicBloomEnabled=${initialEffectState[137]}, audio=${audioStatus.textContent}/${audioStatus.dataset.state}.`);',
        {"span": {"start": '+        if (new URLSearchParams(location.search).get("selftest") === "dynamic-bloom") {', "line_count": 18}},
        '+    parityEnabled[137] = false;',
    ),
    "web/audio-worklet.js": (
        '+  EFFECTS.push("dynamic-bloom");',
        {"span": {"start": '+        } else if (index === EFFECTS.indexOf("dynamic-bloom")) {', "line_count": 10}},
        '+    } else if (message.type === "dynamic-bloom" && this.ready) {',
        '+      this.module._tf_chain_set_dynamic_bloom(this.chain, ...message.value);',
    ),
    "web/index.html": (
        {"span": {"start": '+        <label class="effect-row" data-category="reverb"><input type="checkbox" data-effect="137"><span class="effect-number">138</span><span class="effect-name">Dynamic Bloom Reverb · project-authored</span><span class="effect-default">2.4 s · Medium rise · 25% mix · disabled by default</span><span class="effect-category-tag">Reverb</span></label>', "line_count": 1}},
        {"span": {"start": '+      <div class="effect-parameter-group" aria-label="Dynamic Bloom Reverb controls">', "line_count": 24}},
    ),
}
PARTIAL_CHECKPOINT_LINE_SELECTORS["stadium-dynamic-bloom"] = DYNAMIC_BLOOM_LINE_SELECTORS
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["stadium-dynamic-bloom"] = {
    **DYNAMIC_BLOOM_LINE_SELECTORS,
    "scripts/run_cmake.py": (
        {"span": {"hunk_context": "@@ -250,0 +251,11", "start": "+def bench_dynamic_bloom(cmake: str) -> None:", "line_count": 11}},
        '+             "bench-dynamic-bloom",',
        '+    elif action == "bench-dynamic-bloom":',
        '+        bench_dynamic_bloom(cmake)',
    ),
}

PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-tzf-auto-depth-reset"] = {
    "make/publish.mk": (
        {
            "span": {
                "start": "+PUBLISH_CHECKPOINTS += fractal-tzf-auto-depth-reset",
                "end": "+\t$(PYTHON) scripts/publish_isolated_checkpoint.py publish fractal-tzf-auto-depth-reset",
            }
        },
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {
            "span": {
                "start": "+- [x] `make bench-fractal-flanger-vco` on AMD Ryzen 9 5950X Release, 48 kHz stereo/128-frame callbacks (2.667 ms budget), with 20,000 measured callbacks per profile, reports ID 81 Auto Depth Off/High p50/p95/p99/p99.9/max of 0.182/0.188/0.284/0.415/0.734% and 0.182/0.187/0.284/0.424/1.562%. Native state is 15,696 B; the configured 8 ms maximum path latency is 384 frames at 48 kHz. These isolated desktop measurements do not establish tablet or full-chain performance; manual listening and device validation remain open.",
                "line_count": 1,
            }
        },
    ),
    "LATENCY_AND_QUALITY.md": (
        {
            "span": {
                "start": "+### Auto Depth — project-authored profiles (2026-11-29)",
                "end": "+These are isolated desktop measurements, not tablet or full-chain performance. Human listening, device timing, exact FM9 Mark II Turbo applicability, and installed firmware remain unverified; no Fractal profile values, settings, DSP, or sound parity are claimed.",
                "end_after_start": True,
            }
        },
    ),
    "research-state.json": (
        {
            "span": {
                "start": '+    "id81_benchmark": "`make bench-fractal-flanger-vco` on AMD Ryzen 9 5950X Release, 48 kHz stereo/128-frame callbacks (2.667 ms deadline), with 20,000 measured callbacks per profile. ID 81 Auto Depth Off p50/p95/p99/p99.9/max: 0.182/0.188/0.284/0.415/0.734%; High: 0.182/0.187/0.284/0.424/1.562%. Native state 15,696 B; configured 8 ms maximum path latency is 384 frames at 48 kHz. Isolated desktop timing does not establish target-device or full-chain performance; human listening and device checks remain open.",',
                "line_count": 1,
            }
        },
    ),
    "scripts/publish_checkpoint.py": (
        {
            "span": {
                "start": "+FRACTAL_TZF_AUTO_DEPTH_RESET_CHECKPOINT_PATHS = (",
                "line_count": 64,
            }
        },
    ),
    "scripts/checkpoint_line_selectors.py": (
        {
            "span": {
                "start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-tzf-auto-depth-reset"] = {',
                "end": "+}",
                "end_after_start": True,
            }
        },
    ),
}

PARTIAL_CHECKPOINT_LINE_SELECTORS["poly-sustain"] = {
    "CMakeLists.txt": (
        "+add_executable(tabletfx_poly_sustain_bench apps/poly_sustain_bench.cpp)",
        "+target_link_libraries(tabletfx_poly_sustain_bench PRIVATE tabletfx_core)",
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {
            "span": {
                "start": "+## Line 6 Helix Stadium Poly Sustain — project-authored chord hold (2026-12-02)",
                "end": "+Sources establish the effect family and control roles, not the current Stadium implementation details or the project's sound quality. Human listening, physical-device behavior, installed firmware, latency/tracking quality and target-device performance remain open.",
                "end_after_start": True,
            }
        },
        "+| Sustain / freeze | [x] The existing project Poly Sustain uses a bounded loop at Delay ID 91. Focused native lifecycle/allocation/partition tests, local guitar-DI browser Play, Windows MinGW cross-build, and phase benchmarks pass. State is 552,816 B native / 548,132 B WASM after a 57,344 B scratch-buffer reduction; dry-path added latency is zero. Wet shifter latency and callback percentiles are recorded in `LATENCY_AND_QUALITY.md`. No Line 6 DSP or sound parity is claimed. | [?] The selected post-guide model records do not establish sustained-chord behavior or controls. | — No sustain/freeze entry in this selected audit. | — No sustain/freeze entry in this selected audit. | [?] The selected AXOM sources do not establish a named sustain/freeze model. | [?] The selected XR1 sources do not establish a named sustain/freeze model. |",
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {
            "replace": {
                "before": "-- [~] **Line 6 Helix Stadium XL — Delay / Poly Sustain.** A project-authored hold now occupies Delay picker index 91 and passes native and prerecorded-browser playback checks. It reuses an 80 ms time-domain loop and the project pitch shifter; project interval, attack, decay, level, and operation controls are not Line 6 values or DSP parity. Stadium-specific numeric ranges/defaults, Mod Freq/Depth, RandDpth/RandSpeed, Auto EQ, and spectral processing remain open. Poly Detune has a separate project-authored Modulation row at index 109; exact Line 6 controls and behavior remain undocumented.",
                "current": "+- [~] **Line 6 Helix Stadium XL — Delay / Poly Sustain.** The default-disabled project-authored hold at Delay picker ID 91 passes native and local-DI browser/WASM lifecycle checks for capture, silent-input hold, bypass decay, reset, bounded output, zero callback allocations, and bit-exact large-buffer partitioning. A scratch-chunk cap change reduced native/WASM effect memory from 610,160 / 605,476 B to 552,816 / 548,132 B. The dry branch adds 0 fixed frames; the wet shifter reports 256 frames / 5.333 ms, while an impulse probe's first nonzero and peak occur at 196 and 512 frames, respectively, so whole-effect wet onset is not a single fixed number. Desktop callback percentiles for capture, hold, and release at default and maximum project bounds are recorded in `LATENCY_AND_QUALITY.md`; all profiles completed without deadline misses. Project controls and the 80 ms time-domain loop are not Stadium settings or spectral DSP parity. Stadium-specific ranges/defaults, Mod Freq/Depth, RandDpth/RandSpeed, Auto EQ, human listening and target-device behavior remain open. Poly Detune remains a separate project-authored Modulation row at ID 109; exact Line 6 controls remain undocumented.",
                "selected": "+- [~] **Line 6 Helix Stadium XL — Delay / Poly Sustain.** The default-disabled project-authored hold at Delay picker ID 91 passes native and local-DI browser/WASM lifecycle checks for capture, silent-input hold, bypass decay, reset, bounded output, zero callback allocations, and bit-exact large-buffer partitioning. A scratch-chunk cap change reduced native/WASM effect memory from 610,160 / 605,476 B to 552,816 / 548,132 B. The dry branch adds 0 fixed frames; the wet shifter reports 256 frames / 5.333 ms, while an impulse probe's first nonzero and peak occur at 196 and 512 frames, respectively, so whole-effect wet onset is not a single fixed number. Desktop callback percentiles for capture, hold, and release at default and maximum project bounds are recorded in `LATENCY_AND_QUALITY.md`; all profiles completed without deadline misses. Project controls and the 80 ms time-domain loop are not Stadium settings or spectral DSP parity. Stadium-specific ranges/defaults, Mod Freq/Depth, RandDpth/RandSpeed, Auto EQ, human listening and target-device behavior remain open. Poly Detune remains a separate project-authored Modulation row at ID 109; exact Line 6 controls remain undocumented."
            }
        },
    ),
    "LATENCY_AND_QUALITY.md": (
        {
            "span": {
                "start": "+## Line 6 Helix Stadium Poly Sustain-inspired hold — project-authored (2026-12-02)",
                "end": "+Each event/profile reports 552,816 B native state. An earlier run recorded a 62.56% maximum-bound silent-hold callback while p99.9 was 19.73%; this run's maximum was 22.73%. Host timing maxima vary and the cause is unverified; neither run missed a deadline. The previously reported 18.03% maximum came from steady active-hold timing, not capture. These desktop timings do not predict Android, Linux, or Windows target-device behavior. Windows MinGW shared-core/offline-renderer/benchmark cross-build passed; native Windows UI/audio-device runtime and physical Stadium listening remain untested.",
                "end_after_start": True,
            }
        },
    ),
    "include/tabletfx/effects/poly_sustain.hpp": (
        "+    // Small fixed scratch chunk; larger host buffers are processed in pieces.",
        "-    static constexpr std::size_t kMaximumFrames = 8192U;",
        "+    static constexpr std::size_t kMaximumFrames = 1024U;",
    ),
    "make/effects.mk": (
        {
            "span": {
                "start": "+.PHONY: web-test-poly-sustain web-smoke-poly-sustain bench-poly-sustain",
                "line_count": 10,
            }
        },
    ),
    "make/publish.mk": (
        {
            "span": {
                "start": "+.PHONY: inspect-poly-sustain-publish-selection",
                "end": "+\t$(PYTHON) scripts/publish_checkpoint.py diff --checkpoint poly-sustain --path research-state.json --match \"Poly Sustain\"",
                "end_after_start": True,
            }
        },
        {
            "span": {
                "start": "+.PHONY: isolated-poly-sustain-plan isolated-poly-sustain-publish test-poly-sustain-publish-selectors",
                "end": "+\t$(PYTHON) scripts/test_checkpoint_line_selectors.py PolySustainIsolatedCheckpointTests",
                "end_after_start": True,
            }
        },
    ),
    "scripts/checkpoint_line_selectors.py": (
        {
            "span": {
                "start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["poly-sustain"] = {',
                "end": "+}",
                "end_after_start": True,
            }
        },
    ),
    "scripts/publish_checkpoint.py": (
        {
            "span": {
                "start": "+def merge_poly_sustain_research_state(base_text: str, local_text: str) -> str:",
                "end": "+    return serialized",
                "end_after_start": True,
            }
        },
        {
            "span": {
                "start": "+POLY_SUSTAIN_ISOLATED_CHECKPOINT_PATHS = (",
                "end": '+    path: 0 for path in POLY_SUSTAIN_ISOLATED_CHECKPOINT_PATHS',
                "end_after_start": True,
            }
        },
    ),
    "scripts/run_cmake.py": (
        "+    elif action == \"bench-poly-sustain\":",
        "+        bench_poly_sustain(cmake)",
        {
            "span": {
                "start": "+def bench_poly_sustain(cmake: str) -> None:",
                "end": "+    run([str(executable)])",
                "end_after_start": True,
            }
        },
    ),
    "scripts/test_checkpoint_line_selectors.py": (
        {
            "span": {
                "start": "+class PolySustainIsolatedCheckpointTests(unittest.TestCase):",
                "end": "+        self.assertEqual(merged, expected)",
                "end_after_start": True,
            }
        },
    ),
}
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"] = {}

PARTIAL_CHECKPOINT_LINE_SELECTORS["feedback-generator-docs"] = {
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {"range": {
            "hunk_header": "@@ -597 +636 @@ This checklist summarizes the six source-backed model sections above; it does no",
            "start_index": 0,
            "end_index": 2,
        }},
    ),
    "RESEARCH.md": (
        {"range": {
            "hunk_header": "@@ -392 +414 @@ The current [Helix Stadium model catalogue](https://line6.com/helix-stadium-models/)",
            "start_index": 0,
            "end_index": 2,
        }},
        {"range": {
            "hunk_header": "@@ -879 +903 @@ The older [Helix 3.80 owner manual](https://line6.com/data/6/0a00051afdbe673cc8bdcf2d/application/pdf/Helix%20Effects%203.80%20Owner%27s%20Manual%20-%20English%20.pdf) says Feedbacker uses polyphonic pitch shifting and may consume up to half of a Helix path's DSP.",
            "start_index": 0,
            "end_index": 2,
        }},
    ),
    "LATENCY_AND_QUALITY.md": (
        {"span": {
            "start": "+### Feedback Generator isolated callback benchmark (2026-12-03)",
            "line_count": 19,
        }},
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "+- [x] **2026-12-03 benchmark rerun:** the 10-profile isolated benchmark on Ryzen 9 5950X Release measured p50/p95/p99/p99.9/maximum ranges of 11.184–11.505% / 16.718–19.991% / 23.013–25.784% / 27.603–41.564% / 32.156–71.272% of the 2.667 ms callback deadline, with 0/3,000 misses per profile and 1,028,992 B native stereo state. The tracker response remains 21.333 ms. Full profile values and test limits are in `LATENCY_AND_QUALITY.md`; measurements are isolated desktop processor-call timing, not full-chain or device performance.",
    ),
}

STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["feedback-generator-docs"] = {
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {"range": {
            "hunk_header": "@@ -597 +597 @@ This checklist summarizes the six source-backed model sections above; it does no",
            "start_index": 0,
            "end_index": 2,
        }},
    ),
    "RESEARCH.md": (
        {"range": {
            "hunk_header": "@@ -392 +392 @@ The current [Helix Stadium model catalogue](https://line6.com/helix-stadium-models/)",
            "start_index": 0,
            "end_index": 2,
        }},
        {"range": {
            "hunk_header": "@@ -879 +879 @@ The older [Helix 3.80 owner manual](https://line6.com/data/6/0a00051afdbe673cc8bdcf2d/application/pdf/Helix%20Effects%203.80%20Owner%27s%20Manual%20-%20English%20.pdf) says Feedbacker uses polyphonic pitch shifting and may consume up to half of a Helix path's DSP.",
            "start_index": 0,
            "end_index": 2,
        }},
    ),
    "LATENCY_AND_QUALITY.md": (
        {"span": {
            "start": "+### Feedback Generator isolated callback benchmark (2026-12-03)",
            "line_count": 19,
        }},
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "+- [x] **2026-12-03 benchmark rerun:** the 10-profile isolated benchmark on Ryzen 9 5950X Release measured p50/p95/p99/p99.9/maximum ranges of 11.184–11.505% / 16.718–19.991% / 23.013–25.784% / 27.603–41.564% / 32.156–71.272% of the 2.667 ms callback deadline, with 0/3,000 misses per profile and 1,028,992 B native stereo state. The tracker response remains 21.333 ms. Full profile values and test limits are in `LATENCY_AND_QUALITY.md`; measurements are isolated desktop processor-call timing, not full-chain or device performance.",
    ),
}

# The isolated index rewrites the research-state hunks to zero-context patches.
# Select their exact changed lines so verification is stable before and after staging.
PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"] = {
    **PARTIAL_CHECKPOINT_LINE_SELECTORS["multiband-compressor"],
    "research-state.json": (
        '-      "documented_controls": "Three Low/Mid/High bands; Low/Mid crossover 50–5,000 Hz, Mid/High 100–10,000 Hz, 12/24 dB/oct; per-band Threshold, Ratio, Attack, Release, Level, Peak/RMS Detector, Mute, Knee Type, and Auto A/R. The guide says faster transients use faster times but publishes no numeric per-band ranges/defaults or exact Auto law.",',
        '+      "documented_controls": "November 2026 FM9-family Blocks Guide p. 60: three Low/Mid/High bands; Low/Mid crossover 50–5,000 Hz, Mid/High 100–10,000 Hz, 12/24 dB/oct; per-band Threshold, Ratio, Attack, Release, Level, Peak/RMS Detector, Mute, Knee Type, Auto A/R direction; block-level Level, Balance, and Bypass Mode. The guide says faster transients use faster times but publishes no numeric MBC per-band or block-level ranges/defaults, Knee Type choice list, or exact Auto law.",',
        '-      "project_controls": "Picker Dynamics ID 45/display 46. Project-authored 2,500 Hz Mid/High default, numeric ranges, crossover constraints, detector/filter design, stereo-linked gain reduction, and Auto transient law (off by default; 20% minimum time scale). No Fractal DSP/settings/sound parity claim.",',
        '+      "project_controls": "Picker Dynamics ID 45/display 46. Project-authored 2,500 Hz Mid/High default, numeric ranges, crossover constraints, detector/filter design, stereo-linked gain reduction, and Auto transient law (off by default; 20% minimum time scale). Project block choices: Output Level −24…+12 dB (0 default), Balance L100…R100 (center), and bypass Thru/Mute (Thru default). Numeric Knee Width is a separate project-only control, not an asserted Fractal Knee Type equivalent. No Fractal algorithm/DSP/settings/control/sound parity claim.",',
        '-        "browser": "make web-test-multiband-compressor passed local Guitar Techs stereo-DI Play; all-muted RMS/peak 0, distinct Low/Mid/High solo bands, active effect state 1,720 B.",',
        '+        "browser": "make web-test-multiband-compressor passed local Guitar Techs stereo-DI Play; ID45/Dynamics/display46, all-muted RMS/peak 0, Low/Mid/High solo RMS 0.0430037/0.00862635/0.000624969, +6 dB Level RMS ratio 1.99526238, Balance endpoint mapping, bypass Thru RMS 0.04702685/Mute RMS 0, and active effect state 1,732 B.",',
        '-        "benchmark": "make bench-multiband-compressor passed on Ryzen 9 5950X Linux Release, 48 kHz stereo/128 frames, 3,000 warm-up and 20,000 measured callbacks. Native state 1,728 B; zero fixed latency, allocations, and deadline misses. Manual p50/p95/p99/p99.9/max 0.3352/0.3387/0.5993/0.8580/1.7505%; Auto stress 0.6724/0.8412/1.0046/1.2623/3.5360%. Host measurement only."',
        '+        "benchmark": "make bench-multiband-compressor passed on Ryzen 9 5950X Linux Release, 48 kHz stereo/128 frames, 3,000 warm-up and 20,000 measured callbacks. Native state 1,736 B; zero fixed latency, process allocations, and deadline misses. Manual p50/p95/p99/p99.9/max 0.3409/0.3424/0.5655/0.6139/1.6564%; Auto stress 0.6514/0.6574/0.8111/0.9769/2.1867%. Host measurement only."',
        '+        "Fractal documents block-level Level, Balance, and Bypass Mode roles but not their numeric ranges/defaults or bypass choices; MBC Knee Type choices are not listed. The project\'s controls are not claimed as Fractal equivalents.",',
    ),
}
XR1_PHRASE_LOOPER_DOUBLE_CUT_SELECTORS = {
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {"span": {
            "start_prefix": "-| **Loop & performance / routing**",
            "line_count": 1,
        }},
        {"span": {
            "start_prefix": "+| **Loop & performance / routing**",
            "line_count": 1,
        }},
        {"span": {
            "start_prefix": "-**Evidence:** XRecer's official product page, FAQ, November 2026 founder letter",
            "line_count": 1,
        }},
        {"span": {
            "start_prefix": "+**Evidence:** XRecer's official product page, FAQ, November 2026 founder letter",
            "line_count": 1,
        }},
        {"span": {
            "start_prefix": "-- [ ] Do not infer named XR1 algorithms or controls from category counts",
            "line_count": 1,
        }},
        {"span": {
            "start_prefix": "+- [x] **Looper / documented transport controls.**",
            "line_count": 1,
        }},
        {"span": {
            "start_prefix": "+- [ ] Do not infer remaining XR1 algorithms or controls from aggregate category counts",
            "line_count": 1,
        }},
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {"span": {
            "start_prefix": "-| **Loop & performance / routing**",
            "line_count": 1,
        }},
        {"span": {
            "start_prefix": "+| **Loop & performance / routing**",
            "line_count": 1,
        }},
        {"span": {
            "start_prefix": "-- [x] **XRecer XR1 — Looper / Double, quantized boundaries, and project-authored Short Cut.**",
            "line_count": 1,
        }},
        {"span": {
            "start_prefix": "+- [x] **XRecer XR1 — Looper / Double, transport gestures, and project-authored Short Cut.**",
            "line_count": 1,
        }},
        {"span": {
            "start_prefix": "-| [ ] | `PRC-07`",
            "line_count": 1,
        }},
        {"span": {
            "start_prefix": "+| [ ] | `PRC-07`",
            "line_count": 1,
        }},
    ),
    "research-state.json": (
        {"span": {
            "start_prefix": '-      "status": "project implementation, automated native/browser/Windows checks',
            "line_count": 2,
            "sha256": "752fd8974e40d6dbdeb81a35dd9c8b50bfaf0c268b65793528982e3b3ac4c634",
        }},
        {"span": {
            "start_prefix": '-        "title": "XRecer XR1 official FAQ",',
            "line_count": 4,
            "sha256": "c459dcc6bb70228e013291bdfa927d5cbcc5924c12dfb1b9c4a1a5f5f337e65f",
        }},
        {"span": {
            "start_prefix": '-        "qualification": "FAQ confirms Quantize aligns recording start/end',
            "line_count": 2,
            "sha256": "32c71ec5b73ef0a18fd0f8d781c8b1a2cc055447350ca3f92ed5e355d092400e",
        }},
        {"span": {
            "start_prefix": '-      "documented_controls": "Quantize and selected beat for record start/end',
            "line_count": 4,
            "sha256": "e7d38809c64f8de9e29097ca4f9fda8a1dd26eb78bbe6ea0bea4db6931c2a04a",
        }},
        {"span": {
            "start_prefix": '-        "native": "make test passed documentation validation, 11/11 fixture checks',
            "line_count": 8,
            "sha256": "8bc43b9d571b9c5dfb978de79311fb418d2dbddb6f3702713ac913114aa8ae99",
        }},
        {"span": {
            "start_prefix": '-      "remaining": "Human listening, live-device timing, and physical footswitch mapping',
            "line_count": 2,
            "sha256": "b5da62ba9614293d515879dcb77943d497637739642dc0608d4cbb14f6305e9e",
        }},
    ),
}
PARTIAL_CHECKPOINT_LINE_SELECTORS["xr1-phrase-looper-double-cut"] = (
    XR1_PHRASE_LOOPER_DOUBLE_CUT_SELECTORS
)

PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-tzf-bass-focus"] = {
    "CMakeLists.txt": (
        {"span": {
            "start": "+add_executable(tabletfx_fractal_tzf_bass_focus_bench",
            "line_count": 3,
        }},
    ),
    "include/tabletfx/effects/manual_thru_zero_flanger.hpp": (
        {"span": {
            "start": "+    // Project-authored Bass Focus amount: 0 is an exact legacy bypass; 1.0 is",
            "line_count": 5,
        }},
        "+    void reset_bass_focus_state() noexcept;",
        "+    std::array<float, 2U> bass_focus_wet_low_state_{};",
        "+    std::array<float, 2U> bass_focus_dry_low_state_{};",
        "+    float bass_focus_lowpass_alpha_ = 0.0F;",
    ),
    "make/publish.mk": (
        {"span": {
            "start": "+.PHONY: bench-fractal-tzf-bass-focus",
            "line_count": 4,
        }},
        {"span": {
            "start": "+.PHONY: isolated-fractal-tzf-bass-focus-publish",
            "line_count": 3,
        }},
    ),
    "src/effects/manual_thru_zero_flanger.cpp": (
        {"span": {
            "start": "+    constexpr float kBassFocusCutoffHz = 120.0F;",
            "line_count": 5,
        }},
        {"span": {
            "start": "+    parameters.bass_focus_amount = bounded(",
            "line_count": 2,
        }},
        {"span": {
            "start": "+    if (parameters_.bass_focus_amount <= 0.0F ||",
            "line_count": 4,
        }},
        {"span": {
            "start": "-            const float output = dry_gain * dry + current_mix_ * wet_sign * wet;",
            "line_count": 32,
        }},
        {"span": {
            "start": "+void ManualThruZeroFlanger::reset_bass_focus_state() noexcept {",
            "line_count": 3,
        }},
    ),
    "src/web/wasm_chain.cpp": (
        "+        parameters.bass_focus_amount = values[18];",
    ),
    "web/audio-worklet.js": (
        "+      : values.length === 15 ? [...values, 50, 0, 0, 0]",
        "+        : values.length === 16 ? [...values, 0, 0, 0]",
    ),
    "web/app.js": (
        "-    if (!autoDepthControl || manualThruZeroFlangerControls.length !== 18 ||",
        "+    const bassFocusControl = manualThruZeroFlangerControls[18];",
        "+    if (!autoDepthControl || manualThruZeroFlangerControls.length !== 19 ||",
        {"span": {
            "start": "+    if (!bassFocusControl || bassFocusControl.type !== \"range\" ||",
            "line_count": 7,
        }},
        "+      bassFocusAmount = 0, mix = 0.55, phaseReverse = 1,",
        "-        autoDepthProfile];",
        "+        autoDepthProfile, bassFocusAmount];",
        "-    const captureBypassReenable = async (resetOnReenable) => {",
        {"span": {
            "start": "+    const captureBypassReenable = async (",
            "line_count": 3,
        }},
        "-      const values = [0.34, 8, 5.25, 0.46, 30, 1, 0.55, 0, 1, 0.8, 10, 1, 180,",
        "-        0, 1, 50, Number(resetOnReenable)];",
        {"span": {
            "start": "+      const values = [0.34, 8, 5.25, 0.46, 30, 1, mix, 0, 1, 0.8, 10, 1, 180,",
            "line_count": 2,
        }},
        "+      // Keep the comparison inside the one-second fixture; 0.35 s of bypass",
        "+      // still advances the free-running 0.8 Hz LFO by about 101 degrees.",
        "-      await captureContinuation(0.41, { startPlayback: true, stopAfterCapture: false });",
        "+      await captureContinuation(0.1, { startPlayback: true, stopAfterCapture: false });",
        "-      await captureContinuation(0.71, { startPlayback: false, stopAfterCapture: false });",
        "+      await captureContinuation(0.35, { startPlayback: false, stopAfterCapture: false });",
        "-      return captureContinuation(0.75, { startPlayback: false, stopAfterCapture: true });",
        "+      return captureContinuation(0.35, { startPlayback: false, stopAfterCapture: true });",
        {"span": {
            "start": "+    const bassFocusDryReference = await captureMode(",
            "line_count": 83,
        }},
        {"span": {
            "start": "+      bassFocus: {",
            "line_count": 21,
        }},
        "-    const manualTzfHint = document.querySelector(",
        "-      '.gain-controls[aria-label=\"Manual Through-Zero Flanger project-authored controls\"] .hint',",
        "-    ).textContent;",
        {"span": {
            "start": "+     const manualTzfHints = document.querySelectorAll(",
            "line_count": 5,
        }},
        "-    if (manualThruZeroFlangerControls.length !== 16 ||",
        {"span": {
            "start": "+       if (manualThruZeroFlangerControls.length !== 19 ||",
            "line_count": 9,
        }},
    ),
    "web/index.html": (
        {"span": {
            "start": "+        <label class=\"mix-control\" for=\"manual-tzf-bass-focus\">",
            "line_count": 5,
        }},
    ),
}

PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-tzf-bass-focus"].update({
    "scripts/checkpoint_line_selectors.py": (
        {"span": {
            "start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-tzf-bass-focus"] = {',
            "line_count": 26,
        }},
    ),
    "scripts/publish_checkpoint.py": (
        {"span": {
            "start": "+FRACTAL_TZF_BASS_FOCUS_CHECKPOINT_PATHS = (",
            "end": "+}",
            "end_after_start": True,
        }},
    ),
    "scripts/publish_isolated_checkpoint.py": (
        {"span": {
            "start_prefix": "+FRACTAL_TZF_BASS_FOCUS_NAME = ",
            "line_count": 154,
        }},
        {"span": {
            "start": '+ISOLATED_CHECKPOINT_PATHS["fractal-tzf-bass-focus"] = (',
            "end": "+)",
            "end_after_start": True,
        }},
        {"span": {
            "start": '+                    plan["research_state_repair"] = (',
            "line_count": 6,
        }},
        "-    publisher.verify_partial_staging(checkpoint, staged_paths)",
        "+    paths_for_marker_verification = staged_paths",
        '+    if checkpoint == "fractal-tzf-bass-focus":',
        '+        # The staged state file is generated from a repaired base plus the exact',
        '+        # Bass Focus merge above, then byte-compared there. Its semantic merge',
        '+        # cannot be expressed as ordinary source-diff markers.',
        '+        paths_for_marker_verification = staged_paths - {"research-state.json"}',
        "+    publisher.verify_partial_staging(checkpoint, paths_for_marker_verification)",
        '+                current["research_state_repair"] = (',
        '+                    "One unique malformed span was repaired: the Custom Shifter close was "',
        '+                    "relocated as `},` before Chromatic Pitch and removed from after the "',
        '+                    "Chromatic Pitch object. The repaired base parsed as JSON before only "',
        '+                    "Bass Focus pointers/records were merged."',
        "+                )",
        "+            original_verifier = publisher.verify_partial_staging",
        "+            def verify_partial_staging_without_merged_state(name, staged_paths=None):",
        '+                if name == "fractal-tzf-bass-focus" and staged_paths is not None:',
        '+                    # This checkpoint validates and byte-compares its semantic state merge above.',
        '+                    staged_paths = set(staged_paths) - {"research-state.json"}',
        "+                original_verifier(name, staged_paths)",
        "+            publisher.verify_partial_staging = verify_partial_staging_without_merged_state",
    ),
    "scripts/validate_research_state.py": (
        "+import os",
        '-STATE_PATH = ROOT / "research-state.json"',
        '+STATE_PATH = Path(os.environ.get("RESEARCH_STATE_PATH", ROOT / "research-state.json"))',
    ),
})


PARTIAL_CHECKPOINT_LINE_SELECTORS["feedbacker-effect"] = {
    "CMakeLists.txt": (
        "+    src/effects/feedbacker.cpp",
        {"span": {"start": "+add_executable(tabletfx_feedbacker_bench apps/feedbacker_bench.cpp)", "line_count": 2}},
        {"span": {"start": "+    add_executable(tabletfx_feedbacker_tests tests/test_feedbacker.cpp)", "line_count": 3}},
    ),
    "include/tabletfx/effects.hpp": (
        '+#include "tabletfx/effects/feedbacker.hpp"',
    ),
    "make/effects.mk": (
        {"span": {"start": "+.PHONY: test-feedbacker web-test-feedbacker bench-feedbacker", "line_count": 7}},
    ),
    "make/publish.mk": (
        {"span": {"start": "+.PHONY: isolated-feedbacker-effect-plan isolated-feedbacker-effect-publish", "line_count": 5}},
    ),
    "scripts/publish_isolated_checkpoint.py": (
        {"span": {"start": '+    "feedbacker-effect": (', "line_count": 27}},
        '+    "feedbacker-effect",',
        {"span": {"start": "+    elif checkpoint == \"feedbacker-effect\":", "line_count": 4}},
        {"span": {"start": "+def _stage_feedbacker_research_state(publisher, base_commit: str) -> None:", "line_count": 52}},
    ),
}

PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-multitap-ring-mod"] = {
    "apps/fractal_multitap_global_mix_bench.cpp": (
        {"span": {"hunk_header": "@@ -70,0 +71,3 @@ void run_profile(std::string_view label,", "start": '+              << " ring_mod_master_mix=" << parameters.master_ring_mod_mix', "line_count": 3}},
        {"span": {"hunk_header": "@@ -85 +88 @@ int main() {", "start": '-              << "Project-authored Multitap Delay Global Mix benchmark; 48 kHz, "', "line_count": 2}},
    ),
    "include/tabletfx/effects/multi_delay.hpp": (
        {"span": {"hunk_context": "@@ -207,0 +208,3 @@ private:", "start": "+    static constexpr float kMinimumRingModFrequencyHz = 20.0F;", "line_count": 3}},
        {"span": {"hunk_context": "@@ -278,0 +282,8 @@ private:", "start": "+    std::array<float, multi_delay_line_count> ring_mod_sine_{};", "line_count": 8}},
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {"hunk_context": '@@ -4972,2 +6390,3 @@ PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-multitap-ring-mod"] = {', "start": '-    "EFFECTS_MATRIX.md": (', "line_count": 5}},
        {"span": {"hunk_context": '@@ -4975,15 +6394,3 @@ PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-multitap-ring-mod"] = {', "start": '-    "FLAGSHIP_EFFECT_COMPARISON.md": (', "line_count": 18}},
        {"span": {"hunk_context": '@@ -4992,5 +6399,7 @@ PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-multitap-ring-mod"] = {', "start": '-        {"span": {', "line_count": 12}},
        {"span": {"hunk_context": '@@ -4999,4 +6408,3 @@ PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-multitap-ring-mod"] = {', "start": '-        {"span": {"start": "+FRACTAL_MULTITAP_RING_MOD_CHECKPOINT_PATHS = (", "line_count": 20}},', "line_count": 7}},
        {"span": {"hunk_context": '@@ -5006 +6414 @@ PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-multitap-ring-mod"] = {', "start": '-        {"span": {"start": \'+ISOLATED_CHECKPOINT_PATHS["fractal-multitap-ring-mod"] = (\', "line_count": 20}},', "line_count": 2}},
        {"span": {"hunk_context": '@@ -5025,0 +6434,12 @@ PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-multitap-ring-mod"] = {', "start": '+    "web/fractal_multitap_global_mix_test.js": (', "line_count": 12}},
        {"span": {"hunk_context": '@@ -5026,0 +6447 @@ PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-multitap-ring-mod"] = {', "start_prefix": "+", "line_count": 1}},
    ),
    "scripts/publish_checkpoint.py": (
        {"span": {"hunk_context": "@@ -8489,5 +9629,0 @@ FRACTAL_MULTITAP_RING_MOD_CHECKPOINT_PATHS = (", "start": '-    "EFFECTS_MATRIX.md",', "line_count": 5}},
        {"span": {"hunk_context": "@@ -8496 +9631,0 @@ FRACTAL_MULTITAP_RING_MOD_CHECKPOINT_PATHS = (", "start": '-    "make/publish.mk",', "line_count": 1}},
        {"span": {"hunk_context": "@@ -8505,0 +9641 @@ FRACTAL_MULTITAP_RING_MOD_CHECKPOINT_PATHS = (", "start": '+    "web/fractal_multitap_global_mix_test.js",', "line_count": 1}},
    ),
    "scripts/publish_isolated_checkpoint.py": (
        {"span": {"start": '+    elif checkpoint == "fractal-multitap-ring-mod":', "line_count": 4}},
        {"span": {"start": '+ISOLATED_CHECKPOINT_PATHS["fractal-multitap-ring-mod"] = (', "line_count": 15}},
        {"span": {
            "start": '+    ISOLATED_PLAN_CHECKPOINTS | {"fractal-multitap-ring-mod"}',
            "start_offset": -1,
            "line_count": 3,
        }},
        {"span": {"start": "+def _stage_fractal_multitap_ring_mod_research_state(publisher, base_commit: str) -> None:", "line_count": 59}},
    ),
    "web/index.html": (
        {"span": {"start_prefix": '-        <p class="hint"><a href="https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf"', "line_count": 2}},
        {"span": {"start": '+        <div id="multi-delay-ring-mod-controls" class="gain-controls is-hidden">', "line_count": 5}},
        '+            <label class="mix-control"><span>Ring Mod Frequency · project range</span><output></output><input data-control="ringModFrequencyHz" type="range" min="20" max="20000" step="1" value="440"></label>',
        '+            <label class="mix-control"><span>Ring Mod Frequency · project range</span><output></output><input data-control="ringModFrequencyHz" type="range" min="20" max="20000" step="1" value="440"></label>',
        '+            <label class="mix-control"><span>Ring Mod Frequency · project range</span><output></output><input data-control="ringModFrequencyHz" type="range" min="20" max="20000" step="1" value="440"></label>',
        '+            <label class="mix-control"><span>Ring Mod Frequency · project range</span><output></output><input data-control="ringModFrequencyHz" type="range" min="20" max="20000" step="1" value="440"></label>',
        '+            <label class="mix-control"><span>Ring Mod Mix · project range</span><output></output><input data-control="ringModMix" type="range" min="0" max="100" step="1" value="0"></label>',
        '+            <label class="mix-control"><span>Ring Mod Mix · project range</span><output></output><input data-control="ringModMix" type="range" min="0" max="100" step="1" value="0"></label>',
        '+            <label class="mix-control"><span>Ring Mod Mix · project range</span><output></output><input data-control="ringModMix" type="range" min="0" max="100" step="1" value="0"></label>',
        '+            <label class="mix-control"><span>Ring Mod Mix · project range</span><output></output><input data-control="ringModMix" type="range" min="0" max="100" step="1" value="0"></label>',
    ),
    "web/fractal_multitap_global_mix_test.js": (
        {"span": {"hunk_context": "@@ -42 +42,29 @@ export async function runFractalMultitapGlobalMixBrowserSmokeTest(context) {", "start": "-  const rmsDifference = (left, right) => {", "line_count": 30}},
        {"span": {"hunk_context": "@@ -44,3 +72,7 @@ export async function runFractalMultitapGlobalMixBrowserSmokeTest(context) {", "start": "-    for (let i = 0; i < left.length; i += 1) {", "line_count": 10}},
        {"span": {"hunk_context": "@@ -48 +80,4 @@ export async function runFractalMultitapGlobalMixBrowserSmokeTest(context) {", "start": "-    return Math.sqrt(squared / Math.max(1, left.length));", "line_count": 5}},
        {"span": {"hunk_context": "@@ -66,2 +101,20 @@ export async function runFractalMultitapGlobalMixBrowserSmokeTest(context) {", "start": "-        defaults.globalMixEnabled !== false || defaults.globalMixOffset !== 0) {", "line_count": 22}},
        {"span": {"hunk_context": "@@ -86,0 +140,2 @@ export async function runFractalMultitapGlobalMixBrowserSmokeTest(context) {", "start": "+        line.ringModFrequencyHz.value = \"440\";", "line_count": 2}},
        {"span": {"hunk_context": "@@ -108,0 +164,2 @@ export async function runFractalMultitapGlobalMixBrowserSmokeTest(context) {", "start": "+      controls.ringModMasterFrequency.value = \"1\";", "line_count": 2}},
        {"span": {"hunk_context": "@@ -110 +167 @@ export async function runFractalMultitapGlobalMixBrowserSmokeTest(context) {", "start": "-    const captureAt = async (enabled, offsetPoints) => {", "line_count": 2}},
        {"span": {"hunk_context": "@@ -113,0 +171,6 @@ export async function runFractalMultitapGlobalMixBrowserSmokeTest(context) {", "start": "+      if (ringModEnabled) {", "line_count": 6}},
        {"span": {"hunk_context": "@@ -142,4 +205,12 @@ export async function runFractalMultitapGlobalMixBrowserSmokeTest(context) {", "start": "-    const disabledRms = rmsDifference(baseline, storedDisabled);", "line_count": 16}},
        {"span": {"hunk_context": "@@ -152,2 +223,6 @@ export async function runFractalMultitapGlobalMixBrowserSmokeTest(context) {", "start": "-      disabledOffsetRms: disabledRms,", "line_count": 8}},
    ),
}

PARTIAL_CHECKPOINT_LINE_SELECTORS["sweep-delay-goose"] = {
    "CMakeLists.txt": (
        "-project(TabletFX VERSION 0.1.0 LANGUAGES CXX)",
        "+project(TabletFX VERSION 0.1.0 LANGUAGES C CXX)",
        "+set(CMAKE_C_STANDARD 11)",
        "+set(CMAKE_C_STANDARD_REQUIRED ON)",
        "+set(CMAKE_C_EXTENSIONS OFF)",
        "+ src/effects/generated/fractal_sweep_delay_goose.c",
        "-    add_executable(tabletfx_sweep_delay_tests tests/test_sweep_delay.cpp)",
        "+add_executable(tabletfx_sweep_delay_tests",
        "+ tests/test_sweep_delay.cpp",
        "+ tests/support/sweep_delay_cpp_reference.cpp)",
        "+target_include_directories(tabletfx_sweep_delay_tests PRIVATE tests/support)",
        "+add_executable(tabletfx_sweep_delay_goose_parity_tests",
        "+ tests/test_sweep_delay_goose_parity.cpp",
        "+ tests/support/sweep_delay_cpp_reference.cpp)",
        "+target_include_directories(tabletfx_sweep_delay_goose_parity_tests PRIVATE tests/support)",
        "+target_link_libraries(tabletfx_sweep_delay_goose_parity_tests PRIVATE tabletfx_core)",
        "+add_test(NAME tabletfx_sweep_delay_goose_parity_tests",
        "+ COMMAND tabletfx_sweep_delay_goose_parity_tests)",
    ),
    "DSP_PERFORMANCE_REQUIREMENTS.md": (
        "+- [x] **Sweep Delay ID42 production Goose kernel:** latest 20,000-callback 48 kHz stereo/128-frame run measured p50/p95/p99/p99.9/max at 0.319/0.394/0.476/0.674/1.087% of the 2.667 ms callback budget at defaults and 0.369/0.497/0.562/0.783/0.803% at maximum bounds. Zero allocations over 128 callbacks; production memory 768,312 B default and 2,304,312 B maximum. Native/static profiles, lifecycle tolerance, local-DI browser playback, and Windows cross-build are recorded in `LATENCY_AND_QUALITY.md`.",
        "+- [ ] Run the audio path on Android and Windows devices and complete human listening; no physical-device performance claim yet.",
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "+- [x] **Sweep Delay production kernel:** switched picker ID 42 to the generated Goose implementation after native 23-profile parity, lifecycle/reconfiguration comparison, no-allocation checks, local guitar-DI browser/WASM capture, and Windows MinGW cross-build passed. CPU budget percentiles, memory, and exact qualifications are in `LATENCY_AND_QUALITY.md`.",
        "+- [ ] **Sweep Delay device review:** run on Android hardware and Windows audio hardware, then do manual listening for noise, tails, modulation feel, and bypass behavior.",
    ),
    "LATENCY_AND_QUALITY.md": (
        {"span": {"start": "+## Sweep Delay Goose kernel checkpoint (2026-12-04)", "line_count": 14}},
    ),
    "Makefile": (
        {"span": {"start": "+test-sweep-delay-browser: test web-build", "line_count": 3}},
    ),
    "cmake/toolchains/mingw-w64.cmake": (
        "+set(CMAKE_C_COMPILER x86_64-w64-mingw32-gcc)",
    ),
    "make/performance.mk": (
        "+.PHONY: test-sweep-delay-goose bench-sweep-delay-goose",
        {"span": {"start_prefix": "+test-sweep-delay-goose:", "line_count": 2}},
        {"span": {"start_prefix": "+bench-sweep-delay-goose:", "line_count": 2}},
    ),
    "include/tabletfx/effects.hpp": (
        {"span": {"start": "-    struct BiquadState {", "line_count": 18}},
        {"span": {"start": "-    Delay delay_;", "line_count": 4}},
        {"span": {"start": "-    std::array<BiquadState, 2> filter_state_{};", "line_count": 16}},
    ),
    "make/publish.mk": (
        "+PUBLISH_CHECKPOINTS += sweep-delay-goose",
        "+.PHONY: test-sweep-delay-goose-selectors isolated-sweep-delay-goose-plan isolated-sweep-delay-goose-verify isolated-sweep-delay-goose-publish",
        "+test-sweep-delay-goose-selectors:",
        "+\t$(PYTHON) scripts/test_checkpoint_line_selectors.py SweepDelayGooseSelectorTests",
        "+isolated-sweep-delay-goose-plan:",
        "+\t$(PYTHON) scripts/publish_isolated_checkpoint.py plan sweep-delay-goose",
        "+isolated-sweep-delay-goose-verify: test-sweep-delay-goose-selectors isolated-sweep-delay-goose-plan",
        "+isolated-sweep-delay-goose-publish:",
        "+\t$(PYTHON) scripts/publish_isolated_checkpoint.py publish sweep-delay-goose",
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {
            "start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["sweep-delay-goose"] = {',
            "end": "+}",
            "end_after_start": True,
        }},
        {"span": {"start": '+STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["sweep-delay-goose"] = (', "line_count": 3}},
    ),
    "scripts/publish_checkpoint.py": (
        {"span": {"start": "+SWEEP_DELAY_GOOSE_CHECKPOINT_PATHS = (", "end": "+)", "end_after_start": True}},
        {"span": {"start": '+CHECKPOINTS["sweep-delay-goose"] = (', "end": "+)", "end_after_start": True}},
        {"span": {
            "start": '+PARTIAL_CHECKPOINT_HUNKS["sweep-delay-goose"] = {',
            "end": "+}",
            "end_after_start": True,
        }},
        {"span": {"start": '+PARTIAL_CHECKPOINT_CONTEXT["sweep-delay-goose"] = {', "line_count": 3}},
    ),
    "scripts/publish_isolated_checkpoint.py": (
        {"span": {"start": '+ISOLATED_CHECKPOINT_PATHS["sweep-delay-goose"] = (', "end": "+)", "end_after_start": True}},
        {"span": {"start": '+ISOLATED_PLAN_CHECKPOINTS = (', "line_count": 3}},
    ),
    "scripts/test_checkpoint_line_selectors.py": (
        {"span": {
            "start": "+class SweepDelayGooseSelectorTests(unittest.TestCase):",
            "end": '+        self.assertEqual(len(selectors["DSP_PERFORMANCE_REQUIREMENTS.md"]), 2)',
            "end_after_start": True,
        }},
    ),
    "scripts/web.py": (
        '+    str(ROOT / "src" / "effects" / "generated" / "fractal_sweep_delay_goose.c"),',
        '+                  sweep_delay_only: bool = False,',
        {"span": {"start": "+            renderer_command = [", "start_offset": -1, "line_count": 9}},
        {"span": {"start": '+            url = base_url + "/web/index.html?selftest=sweep-delay"', "start_offset": -1, "line_count": 2}},
        {"span": {"start": "+        elif sweep_delay_only:", "line_count": 2}},
        '+        "test-sweep-delay",',
        {"span": {"start": '+    elif action == "test-sweep-delay":', "line_count": 2}},
    ),
    "web/app.js": (
        {"span": {"start_prefix": "+async function runSweepDelayBrowserSmokeTestIsolated(", "line_count": 117}},
        {"span": {"start": '+      if (new URLSearchParams(location.search).get("selftest") === "sweep-delay") {', "line_count": 18}},
    ),
}
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["sweep-delay-goose"] = (
    PARTIAL_CHECKPOINT_LINE_SELECTORS["sweep-delay-goose"]
)

PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-multitap-chorus"] = {
    "make/publish.mk": (
        "+.PHONY: isolated-fractal-multitap-chorus-plan isolated-fractal-multitap-chorus-publish test-fractal-multitap-chorus-publisher",
        "+isolated-fractal-multitap-chorus-plan:",
        "+\t$(PYTHON) scripts/publish_isolated_checkpoint.py plan fractal-multitap-chorus",
        "+isolated-fractal-multitap-chorus-publish:",
        "+\t$(PYTHON) scripts/publish_isolated_checkpoint.py publish fractal-multitap-chorus",
        "+test-fractal-multitap-chorus-publisher: isolated-fractal-multitap-chorus-plan",
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {
            "start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-multitap-chorus"] = {',
            "end": "+}",
            "end_after_start": True,
        }},
    ),
    "scripts/publish_checkpoint.py": (
        {"span": {"start": "+FRACTAL_MULTITAP_CHORUS_CHECKPOINT_PATHS = (", "end": "+)", "end_after_start": True}},
        {"span": {"start": '+CHECKPOINTS["fractal-multitap-chorus"] = (', "line_count": 4}},
        {"span": {
            "start": '+PARTIAL_CHECKPOINT_HUNKS["fractal-multitap-chorus"] = {',
            "end": "+}",
            "end_after_start": True,
        }},
        {"span": {
            "start": '+PARTIAL_CHECKPOINT_CONTEXT["fractal-multitap-chorus"] = {',
            "end": "+}",
            "end_after_start": True,
        }},
    ),
}

PARTIAL_CHECKPOINT_LINE_SELECTORS["standard-delay-tempo-divisions"] = {
    "IMPLEMENTATION_CHECKLIST.md": (
        {"span": {"start_prefix": "-| [ ] | `DLY-01`", "line_count": 2}},
    ),
    "make/publish.mk": (
        {"span": {
            "start": "+PUBLISH_CHECKPOINTS += standard-delay-tempo-divisions",
            "end": "+\t$(PYTHON) scripts/publish_isolated_checkpoint.py publish standard-delay-tempo-divisions",
            "end_after_start": True,
        }},
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {
            "start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["standard-delay-tempo-divisions"] = {',
            "end": "+}",
            "end_after_start": True,
        }},
    ),
    "scripts/publish_checkpoint.py": (
        {"span": {
            "start": "+STANDARD_DELAY_TEMPO_DIVISIONS_CHECKPOINT_PATHS = (",
            "end": "+)",
            "end_after_start": True,
        }},
        {"span": {
            "start": '+CHECKPOINTS["standard-delay-tempo-divisions"] = (',
            "end": "+)",
            "end_after_start": True,
        }},
    ),
    "scripts/publish_isolated_checkpoint.py": (
        {"span": {
            "start": '+ISOLATED_CHECKPOINT_PATHS["standard-delay-tempo-divisions"] = (',
            "end": "+)",
            "end_after_start": True,
        }},
        {"span": {
            "start": '+ISOLATED_PLAN_CHECKPOINTS = ISOLATED_PLAN_CHECKPOINTS | {"standard-delay-tempo-divisions"}',
            "line_count": 1,
        }},
    ),
    "src/web/wasm_chain.cpp": (
        "-        const auto safe_division = division <= 11U",
        "+        const auto safe_division = division <= 13U",
    ),
    "web/app.js": (
        {"span": {
            "start": "+async function runStandardDelayTempoDivisionBrowserSmokeTest(",
            "line_count": 192,
        }},
        {"span": {
            "start": '+         testResult.textContent = "Checking standard Delay 1/32 and 1/64 tempo divisions with local guitar playback…";',
            "line_count": 4,
        }},
        "+           standardDelayTempoDivisions,",
    ),
    "web/index.html": (
        {"span": {
            "start": '+            <option value="12">Thirty-second</option>',
            "line_count": 2,
        }},
    ),
}

PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-notes-chords-tracking-audit"] = {
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {"span": {
            "start_prefix": "+- [x] **Pitch Tracking mode audit:**",
            "line_count": 1,
        }},
    ),
    "brand/FRACTAL.md": (
        {"span": {
            "start": "+**Notes/Chords tracking audit:** The Guide describes this as a tracking mode for",
            "line_count": 9,
        }},
    ),
    "make/publish.mk": (
        {"span": {
            "start": "+PUBLISH_CHECKPOINTS += fractal-notes-chords-tracking-audit",
            "end": "+\t$(PYTHON) scripts/publish_isolated_checkpoint.py publish fractal-notes-chords-tracking-audit",
            "end_after_start": True,
        }},
    ),
    "research-state.json": (
        {"span": {
            "start_prefix": '-      "project_controls": "One disabled-by-default project-authored Pitch row at picker ID 112',
            "line_count": 2,
        }},
        {"span": {
            "start_prefix": '-        "Detector Source, Chromatic Pitch Tracking, and Formant Correction remain unimplemented',
            "line_count": 2,
        }},
        {"span": {
            "start_prefix": '-    "next_feature": "Check whether Detector Source, Chromatic Pitch Tracking, and Formant Correction',
            "line_count": 2,
        }},
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {
            "start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-notes-chords-tracking-audit"] = {',
            "end": "+}",
            "end_after_start": True,
        }},
    ),
    "scripts/publish_checkpoint.py": (
        {"span": {
            "start": '+FRACTAL_NOTES_CHORDS_TRACKING_AUDIT_PATHS = (',
            "end": "+)",
            "end_after_start": True,
        }},
        {"span": {
            "start": '+CHECKPOINTS["fractal-notes-chords-tracking-audit"] = (',
            "end": "+)",
            "end_after_start": True,
        }},
    ),
    "scripts/publish_isolated_checkpoint.py": (
        {"span": {
            "start": '+ISOLATED_CHECKPOINT_PATHS["fractal-notes-chords-tracking-audit"] = (',
            "end": "+)",
            "end_after_start": True,
        }},
        {"span": {
            "start": '+ISOLATED_PLAN_CHECKPOINTS = ISOLATED_PLAN_CHECKPOINTS | {"fractal-notes-chords-tracking-audit"}',
            "line_count": 1,
        }},
    ),
}
