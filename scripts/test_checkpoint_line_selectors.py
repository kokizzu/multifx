import hashlib
import json
import re
import unittest
from pathlib import Path

from checkpoint_line_selectors import (
    LineSelectionError,
    PARTIAL_CHECKPOINT_LINE_SELECTORS,
    STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS,
    select_exact_line_operations,
    select_checkpoint_line_patch,
    select_staged_checkpoint_line_patch,
)


class FractalPlexBypassSelectorTests(unittest.TestCase):
    def test_checkpoint_scope_and_matrix_selector_are_narrow(self):
        from checkpoint_line_selectors import (
            PARTIAL_CHECKPOINT_LINE_SELECTORS,
            select_checkpoint_line_patch,
        )

        expected_paths = {
            "EFFECTS_MATRIX.md", "IMPLEMENTATION_CHECKLIST.md",
            "LATENCY_AND_QUALITY.md", "include/tabletfx/effects/plex_delay.hpp",
            "make/effects.mk", "make/publish.mk",
            "scripts/checkpoint_line_selectors.py", "scripts/publish_checkpoint.py",
            "scripts/publish_isolated_checkpoint.py", "scripts/run_cmake.py",
            "scripts/test_checkpoint_line_selectors.py", "tests/test_plex_delay.cpp",
            "web/app.js",
        }
        selectors = PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-plex-bypass"]
        self.assertEqual(set(selectors), expected_paths)
        self.assertNotIn("src/effects/plex_delay.cpp", selectors)

        diff = "\n".join((
            "diff --git a/EFFECTS_MATRIX.md b/EFFECTS_MATRIX.md",
            "--- a/EFFECTS_MATRIX.md", "+++ b/EFFECTS_MATRIX.md",
            "@@ -190 +190,3 @@",
            "+**Plex Delay series bypass checkpoint (2026-12-05):** verified paragraph",
            "+unrelated future note",
        ))
        selected = select_checkpoint_line_patch(
            "fractal-plex-bypass", "EFFECTS_MATRIX.md", diff,
        )
        self.assertIn("Plex Delay series bypass checkpoint", selected)
        self.assertNotIn("unrelated future note", selected)


class ExactLineSelectorTests(unittest.TestCase):
    def test_replacement_can_select_unique_lines_across_other_hunk_changes(self):
        diff = """diff --git a/example.js b/example.js
index 1234567..7654321 100644
--- a/example.js
+++ b/example.js
@@ -1,2 +1,3 @@ fixture
-const count = 123;
-const obsolete = true;
+const unrelatedFutureGuard = true;
+const count = 127;
+const anotherFutureGuard = true;
"""
        selected = select_exact_line_operations(
            diff,
            (
                {
                    "replace": {
                        "before": "-const count = 123;",
                        "current": "+const count = 127;",
                        "selected": "+const count = 124;",
                        "hunk_header": "@@ -1,2 +1,3 @@ fixture",
                        "allow_intervening_changes": True,
                    }
                },
            ),
        )
        self.assertIn("-const count = 123;", selected)
        self.assertIn("+const count = 124;", selected)
        self.assertNotIn("const count = 127;", selected)
        self.assertNotIn("obsolete", selected)
        self.assertNotIn("unrelatedFutureGuard", selected)
        self.assertNotIn("anotherFutureGuard", selected)

class SynthTextureReverbSelectorTests(unittest.TestCase):
    def test_cmake_selector_excludes_the_adjacent_fractal_benchmark(self):
        diff = """diff --git a/CMakeLists.txt b/CMakeLists.txt
index 1234567..7654321 100644
--- a/CMakeLists.txt
+++ b/CMakeLists.txt
@@ -155,4 +156,9 @@ target_link_libraries(tabletfx_euclidean_delay_bench PRIVATE tabletfx_core)
+add_executable(tabletfx_fractal_three_voice_synth_mix_bench
+    apps/fractal_three_voice_synth_mix_bench.cpp)
+target_link_libraries(tabletfx_fractal_three_voice_synth_mix_bench PRIVATE tabletfx_core)
+
+add_executable(tabletfx_synth_texture_reverb_bench
+    apps/synth_texture_reverb_bench.cpp)
+target_link_libraries(tabletfx_synth_texture_reverb_bench PRIVATE tabletfx_core)
"""
        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "synth-texture-reverb"
        ]["CMakeLists.txt"][1:4]
        selected = select_exact_line_operations(diff, operations)
        self.assertIn("tabletfx_synth_texture_reverb_bench", selected)
        self.assertNotIn("fractal_three_voice_synth_mix_bench", selected)

    def test_run_cmake_selector_excludes_neighboring_benchmarks(self):
        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "synth-texture-reverb"
        ]["scripts/run_cmake.py"]
        diff = """diff --git a/scripts/run_cmake.py b/scripts/run_cmake.py
index 1234567..7654321 100644
--- a/scripts/run_cmake.py
+++ b/scripts/run_cmake.py
@@ -236,0 +268,16 @@ def main() -> None:
+            "bench-fractal-three-voice-synth-mix",
+            "bench-synth-texture-reverb",
+            "bench-fractal-mix",
@@ -352,0 +424,4 @@ def main() -> None:
+    elif action == "bench-synth-texture-reverb":
+        bench_synth_texture_reverb(cmake)
+    elif action == "bench-fractal-three-voice-synth-mix":
+        bench_fractal_three_voice_synth_mix(cmake)
@@ -411,0 +487,62 @@ def bench_fractal_phaser_global_mix(cmake: str) -> None:
+def bench_fractal_phaser_global_mix(cmake: str) -> None:
+    existing_neighbor()
+
+def bench_synth_texture_reverb(cmake: str) -> None:
+    build(cmake)
+    print(f"CPU: {cpu_name()}")
+    executable = BUILD_DIR / (
+        "tabletfx_synth_texture_reverb_bench.exe"
+        if os.name == "nt"
+        else "tabletfx_synth_texture_reverb_bench"
+    )
+    run([str(executable)])
+
+def bench_fractal_three_voice_synth_mix(cmake: str) -> None:
+    existing_neighbor()
"""
        selected = select_exact_line_operations(diff, operations)
        self.assertIn('"bench-synth-texture-reverb"', selected)
        self.assertIn("def bench_synth_texture_reverb", selected)
        self.assertNotIn("bench-fractal-three-voice-synth-mix", selected)
        self.assertNotIn("bench-fractal-mix", selected)

    def test_wasm_count_selector_adds_only_the_new_effect_slot(self):
        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "synth-texture-reverb"
        ]["src/web/wasm_chain.cpp"]
        replacement_operation = next(
            operation
            for operation in operations
            if isinstance(operation, dict) and "replace" in operation
        )
        diff = """diff --git a/src/web/wasm_chain.cpp b/src/web/wasm_chain.cpp
index 1234567..7654321 100644
--- a/src/web/wasm_chain.cpp
+++ b/src/web/wasm_chain.cpp
@@ -471 +474 @@ public:
-    return effects_.size() + 29;
+    return effects_.size() + 33;
"""
        selected = select_exact_line_operations(
            diff, (replacement_operation,)
        )
        self.assertIn("return effects_.size() + 30;", selected)
        self.assertNotIn("return effects_.size() + 33;", selected)
        self.assertNotIn("return effects_.size() + 35;", selected)

        staged = """diff --git a/src/web/wasm_chain.cpp b/src/web/wasm_chain.cpp
index 1234567..7654321 100644
--- a/src/web/wasm_chain.cpp
+++ b/src/web/wasm_chain.cpp
@@ -471 +472 @@ public:
-    return effects_.size() + 29;
+    return effects_.size() + 30;
"""
        selected_staged = select_exact_line_operations(
            staged, (replacement_operation,)
        )
        self.assertIn("+    return effects_.size() + 30;", selected_staged)
        self.assertNotIn("+    return effects_.size() + 33;", selected_staged)

    def test_picker_count_selector_stops_at_the_synth_checkpoint(self):
        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "synth-texture-reverb"
        ]["web/app.js"]
        replacement_operation = next(
            operation
            for operation in operations
            if isinstance(operation, dict)
            and "replace" in operation
            and operation["replace"]["before"].startswith(
                "-    const expectedEffectIds ="
            )
        )
        diff = """diff --git a/web/app.js b/web/app.js
index 1234567..7654321 100644
--- a/web/app.js
+++ b/web/app.js
@@ -19031,2 +20540,29 @@ async function runEuclideanDelayBrowserSmokeTest(
-    const expectedEffectIds = Array.from({ length: 126 }, (_, index) => index);
+-    const obsoleteCheckpointGuard = false;
+    const futureModelGuard = true;
+    const expectedEffectIds = Array.from({ length: 127 }, (_, index) => index);
+    const anotherFutureModelGuard = true;
+    const thirdFutureModelGuard = true;
"""
        selected = select_exact_line_operations(diff, (replacement_operation,))
        self.assertIn("length: 127", selected)
        self.assertNotIn("futureModelGuard", selected)
        self.assertNotIn("obsoleteCheckpointGuard", selected)

    def test_picker_count_selector_accepts_its_adjacent_staged_hunks(self):
        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "synth-texture-reverb"
        ]["web/app.js"]
        replacement_operation = next(
            operation
            for operation in operations
            if isinstance(operation, dict)
            and "replace" in operation
            and operation["replace"]["before"].startswith(
                "-    const expectedEffectIds ="
            )
        )
        staged = """diff --git a/web/app.js b/web/app.js
index 1234567..7654321 100644
--- a/web/app.js
+++ b/web/app.js
@@ -19031,2 +19073,0 @@ async function runEuclideanDelayBrowserSmokeTest(
-    const expectedEffectIds = Array.from({ length: 126 }, (_, index) => index);
@@ -19033,0 +19075,2 @@ async function runEuclideanDelayBrowserSmokeTest(
+    const expectedEffectIds = Array.from({ length: 127 }, (_, index) => index);
"""
        selected = select_exact_line_operations(
            staged, (replacement_operation,)
        )
        self.assertIn("length: 127", selected)
        self.assertNotIn("+    const expectedEffectIds = Array.from({ length: 126 }, (_, index) => index);", selected)
        self.assertIn("-    const expectedEffectIds = Array.from({ length: 126 }, (_, index) => index);", selected)

    def select(self, body: str, operations: tuple[str, ...]) -> str:
        return select_exact_line_operations(
            "diff --git a/shared.txt b/shared.txt\n"
            "index 1111111..2222222 100644\n"
            "--- a/shared.txt\n"
            "+++ b/shared.txt\n"
            + body,
            operations,
        )

    def test_shared_hunk_keeps_only_whitelisted_addition(self) -> None:
        patch = self.select(
            "@@ -4,0 +5,3 @@ section\n"
            "+unrelated neighboring effect\n"
            "+feature-specific line\n"
            "+another neighboring effect\n",
            ("+feature-specific line",),
        )
        self.assertIn("@@ -4,0 +5 @@ section", patch)
        self.assertIn("+feature-specific line\n", patch)
        self.assertNotIn("unrelated neighboring effect", patch)

    def test_replacement_keeps_exact_delete_and_add(self) -> None:
        patch = self.select(
            "@@ -8 +8 @@ control\n"
            "-old project-only default\n"
            "+new project-only default\n",
            ("-old project-only default", "+new project-only default"),
        )
        self.assertIn("@@ -8 +8 @@ control", patch)
        self.assertIn("-old project-only default\n", patch)
        self.assertIn("+new project-only default\n", patch)

    def test_scoped_replacement_excludes_repeated_lines_and_is_idempotent(self) -> None:
        operation = {
            "replace": {
                "current": "+count = 127;",
                "selected": "+count = 125;",
                "hunk_headers": ["@@ -1,0 +1,7 @@ controls"],
                "scope_start": "+target effect starts",
                "scope_end": "+target effect ends",
                "current_occurrence": 1,
                "expected_current_count": 1,
            }
        }
        source = self.select(
            "@@ -1,0 +1,7 @@ controls\n"
            "+other effect starts\n"
            "+count = 127;\n"
            "+target effect starts\n"
            "+count = 127;\n"
            "+target effect ends\n"
            "+other effect ends\n"
            "+count = 127;\n",
            (operation,),
        )
        self.assertEqual(source.count("+count = 127;"), 0)
        self.assertEqual(source.count("+count = 125;"), 1)
        staged = self.select(
            "@@ -1,0 +1,7 @@ controls\n"
            "+other effect starts\n"
            "+count = 127;\n"
            "+target effect starts\n"
            "+count = 125;\n"
            "+target effect ends\n"
            "+other effect ends\n"
            "+count = 127;\n",
            (operation,),
        )
        self.assertEqual(staged.count("+count = 127;"), 0)
        self.assertEqual(staged.count("+count = 125;"), 1)

    def test_scoped_replacement_accepts_unique_staged_value_without_scope_markers(self) -> None:
        operation = {
            "replace": {
                "current": "+count = 127;",
                "selected": "+count = 125;",
                "scope_start": "+target effect starts",
                "scope_end": "+target effect ends",
                "allow_staged_value_without_scope": True,
            }
        }
        staged = self.select(
            "@@ -3,0 +3 @@ another staged hunk\n+count = 125;\n",
            (operation,),
        )
        self.assertEqual(staged.count("+count = 125;"), 1)

        with self.assertRaisesRegex(LineSelectionError, "exactly once"):
            self.select(
                "@@ -3,0 +3 @@ first staged hunk\n+count = 125;\n"
                "@@ -9,0 +10 @@ second staged hunk\n+count = 125;\n",
                (operation,),
            )

    def test_duplicate_exact_line_is_ambiguous(self) -> None:
        with self.assertRaisesRegex(LineSelectionError, "listed multiplicity"):
            self.select(
                "@@ -0,0 +1,2 @@\n+same feature line\n+same feature line\n",
                ("+same feature line",),
            )

    def test_deletion_only_operation(self) -> None:
        patch = self.select(
            "@@ -11 +10,0 @@\n-unwanted feature line\n",
            ("-unwanted feature line",),
        )
        self.assertIn("@@ -11 +10,0 @@", patch)
        self.assertIn("-unwanted feature line\n", patch)

    def test_missing_operation_fails_closed(self) -> None:
        with self.assertRaisesRegex(LineSelectionError, "listed multiplicity"):
            self.select(
                "@@ -2,0 +3,1 @@\n+other line\n",
                ("+expected feature line",),
            )

    def test_selector_rejects_non_diff_operations(self) -> None:
        with self.assertRaisesRegex(LineSelectionError, "complete added/deleted"):
            self.select("@@ -0,0 +1,0 @@\n", ("feature line",))

    def test_exact_span_excludes_adjacent_additions(self) -> None:
        patch = self.select(
            "@@ -4,0 +5,4 @@ section\n"
            "+unrelated neighboring effect\n"
            "+feature block starts\n"
            "+feature block ends\n"
            "+another neighboring effect\n",
            ({"span": {"start": "+feature block starts", "end": "+feature block ends"}},),
        )
        self.assertIn("@@ -4,0 +5,2 @@ section", patch)
        self.assertIn("+feature block starts\n", patch)
        self.assertIn("+feature block ends\n", patch)
        self.assertNotIn("neighboring effect", patch)

    def test_ambiguous_span_marker_fails_closed(self) -> None:
        with self.assertRaisesRegex(LineSelectionError, "markers must each occur once"):
            self.select(
                "@@ -4,0 +5,3 @@ section\n"
                "+feature starts\n"
                "+feature ends\n"
                "+feature ends\n",
                ({"span": {"start": "+feature starts", "end": "+feature ends"}},),
            )


    def test_span_accepts_reviewed_start_multiplicity_alternatives(self) -> None:
        operation = {
            "span": {
                "hunk_headers": ["@@ -9,0 +9,1 @@", "@@ -10,0 +10,3 @@"],
                "start": "+    {",
                "line_count": 1,
                "start_occurrence": 1,
                "expected_start_count": [1, 3],
            }
        }
        for header, count in (
            ("@@ -9,0 +9,1 @@", 1),
            ("@@ -10,0 +10,3 @@", 3),
        ):
            diff = (
                "diff --git a/state.json b/state.json\n"
                "index 1111111..2222222 100644\n"
                "--- a/state.json\n"
                "+++ b/state.json\n"
                f"{header}\n"
                + "+    {\n" * count
            )
            selected = self.select(diff, (operation,))
            self.assertEqual(selected.count("+    {\n"), 1)

    def test_studio_app_selector_has_exact_id123_scope(self) -> None:
        app_operations = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fender-studio-delay-pan"
        ]["web/app.js"]
        studio_spans = [
            operation["span"]
            for operation in app_operations
            if isinstance(operation, dict)
            and operation.get("span", {}).get("start") in {
                "+async function runStudioPanDelayBrowserSmokeTest(",
                "+    await processorReady;",
                '+    const row = document.querySelector(`[data-effect="${effectIndex}"]`)?.closest(".effect-row");',
            }
        ]
        self.assertEqual([span["line_count"] for span in studio_spans], [9, 4, 147])
        span_lengths = {
            operation["span"]["start"]: operation["span"]["line_count"]
            for operation in app_operations
            if isinstance(operation, dict)
            and "span" in operation
            and "line_count" in operation["span"]
        }
        self.assertEqual(span_lengths["+const studioPanDelayControls = ["], 8)
        replacements = [
            operation["replace"]
            for operation in app_operations
            if isinstance(operation, dict) and "replace" in operation
        ]
        expected_ids = next(
            replacement
            for replacement in replacements
            if "expectedEffectIds" in replacement["selected"]
        )
        self.assertIn("length: 123", expected_ids["before"])
        self.assertIn("length: 127", expected_ids["current"])
        self.assertIn("length: 124", expected_ids["selected"])
        picker_error = next(
            replacement
            for replacement in replacements
            if "effect picker must list 124" in replacement["selected"]
        )
        self.assertIn("IDs 0–123", picker_error["selected"])
        self.assertIn("Studio Pan Delay", picker_error["selected"])
        self.assertNotIn("Essex Vibe", picker_error["selected"])
        self.assertNotIn("Euclidean Delay", picker_error["selected"])
        self.assertNotIn("Synth Texture Reverb", picker_error["selected"])
        exact_lines = {
            operation
            for operation in app_operations
            if isinstance(operation, str)
        }
        self.assertIn("+    parityEnabled[123] = false;", exact_lines)
        self.assertIn("+      studioPanDelay: studioPanDelaySmoke,", exact_lines)
        self.assertTrue(
            any(
                isinstance(operation, dict)
                and operation.get("span", {}).get("start")
                == '+      testResult.textContent = "Checking Studio Pan Delay with local guitar playback…";'
                and operation["span"].get("line_count") == 4
                for operation in app_operations
            )
        )

        for operation in app_operations:
            if isinstance(operation, str):
                selected = operation
            elif "span" in operation:
                selected = str(operation["span"])
            elif "replace" in operation:
                selected = operation["replace"]["selected"]
            else:
                self.fail(f"unsupported Studio app selector operation: {operation!r}")
            self.assertNotIn("Essex Vibe", selected)
            self.assertNotIn("Euclidean Delay", selected)
            self.assertNotIn("Synth Texture Reverb", selected)

    def test_studio_checklist_and_state_select_only_id123(self) -> None:
        selectors = PARTIAL_CHECKPOINT_LINE_SELECTORS["fender-studio-delay-pan"]
        checklist_line = selectors["IMPLEMENTATION_CHECKLIST.md"][0]
        self.assertIn("picker ID 123", checklist_line)
        self.assertTrue(checklist_line.endswith("physical listening remain manual."))
        state_span = selectors["research-state.json"][0]["span"]
        self.assertEqual(state_span["start"], "+    {")
        self.assertEqual(state_span["line_count"], 24)
        self.assertEqual(state_span["start_occurrence"], 1)
        self.assertEqual(state_span["expected_start_count"], [1, 3])
        self.assertIn("2026-11-28", selectors["FLAGSHIP_EFFECT_COMPARISON.md"][0]["span"]["start"])
        self.assertIn("2026-11-28", selectors["LATENCY_AND_QUALITY.md"][0]["span"]["start"])

        state_body = [
            state_span["start"],
            '+      "name": "Fender Tone Master Pro Studio Delay — project-authored Studio Pan Delay",',
        ]
        state_body.extend(f"+      \"field_{index}\": {index}," for index in range(1, 22))
        state_body.extend((
            "+    },",
            "+    {",
            '+      "name": "Fender Tone Master Pro Cirrostratus Synthverb — ID 126",',
        ))
        state_body.extend(f"+      \"future_{index}\": {index}," for index in range(1, 13))
        state_body.append("+    {")
        selected_state = self.select(
            "@@ -37,0 +49,39 @@\n"
            + "\n".join(state_body)
            + "\n@@ -100,0 +140,1 @@\n"
            + '+      "name": "Fender Tone Master Pro Cirrostratus Synthverb — ID 126",\n',
            (selectors["research-state.json"][0],),
        )
        self.assertIn("Studio Pan Delay", selected_state)
        self.assertNotIn("Cirrostratus", selected_state)

        cursor_selector = selectors["research-state.json"][1]
        cursor_replacement = cursor_selector["replace"]
        self.assertIn("Essex Vibe", cursor_replacement["selected"])
        self.assertNotIn("already-integrated", cursor_replacement["selected"])
        cursor_diff = (
            "diff --git a/research-state.json b/research-state.json\n"
            "index 1111111..2222222 100644\n"
            "--- a/research-state.json\n"
            "+++ b/research-state.json\n"
            "@@ -33,3 +44,3 @@\n"
            + cursor_replacement["before"]
            + "\n-    \"next_device\": \"Unrelated device\",\n"
            + "+    \"next_device\": \"Line 6 Helix Stadium XL\",\n"
            + cursor_replacement["current"]
            + "\n"
        )
        selected_cursor = self.select(cursor_diff, (cursor_selector,))
        self.assertIn(cursor_replacement["selected"], selected_cursor)
        self.assertNotIn("Unrelated device", selected_cursor)
        self.assertNotIn("already-integrated", selected_cursor)

    def test_studio_function_span_excludes_neighboring_future_smokes(self) -> None:
        app_operations = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fender-studio-delay-pan"
        ]["web/app.js"]
        spans = [
            operation["span"]
            for operation in app_operations
            if isinstance(operation, dict) and "span" in operation
            and operation["span"].get("start") in {
                "+async function runStudioPanDelayBrowserSmokeTest(",
                "+    await processorReady;",
                '+    const row = document.querySelector(`[data-effect="${effectIndex}"]`)?.closest(".effect-row");',
            }
        ]
        self.assertEqual([span["line_count"] for span in spans], [9, 4, 147])
        body_span = next(span for span in spans if span["start"] == "+    await processorReady;")
        self.assertEqual(body_span["line_count"], 4)
        row_span = next(span for span in spans if span["start"].startswith("+    const row = document.querySelector("))
        self.assertEqual(row_span["start_occurrence"], 1)
        self.assertEqual(row_span["expected_start_count"], [1, 3])
        body = [spans[0]["start"]]
        body.extend(f"+  // Studio Pan Delay setup {index}" for index in range(2, 10))
        body.extend((
            "@@ -18538,2 +19495,4 @@ async function runBrowserSelfTest() {",
            spans[1]["start"],
        ))
        body.extend(f"+  // Studio Pan Delay guard {index}" for index in range(2, 5))
        body.extend((
            "@@ -18541,23 +19500,1068 @@ async function runBrowserSelfTest() {",
            spans[2]["start"],
        ))
        body.extend((spans[2]["start"], spans[2]["start"]))
        body.extend(f"+  // Studio Pan Delay test {index}" for index in range(2, 148))
        body.append("+async function runEssexVibeBrowserSmokeTest(")
        patch = self.select(
            "diff --git a/shared.txt b/shared.txt\n"
            "index 1111111..2222222 100644\n"
            "--- a/shared.txt\n"
            "+++ b/shared.txt\n"
            "@@ -18526,11 +19485,9 @@ async function runPitchRingModBrowserSmokeTest(\n"
            + "\n".join(body)
            + "\n",
            tuple({"span": span} for span in spans),
        )
        self.assertIn("+async function runStudioPanDelayBrowserSmokeTest(\n", patch)
        self.assertIn("+    await processorReady;\n", patch)
        self.assertIn(row_span["start"] + "\n", patch)
        self.assertNotIn("runEssexVibeBrowserSmokeTest", patch)


class BoundedSpanSelectorTests(unittest.TestCase):
    def effect_count_replacement(self):
        return ({
            "replace": {
                "before": "-        return effects_.size() + 27;",
                "current": "+    return effects_.size() + 33;",
                "selected": "+    return effects_.size() + 28;",
                "hunk_header": "@@ -460 +474,3 @@ public:",
                "allow_intervening_added_lines": True,
                "allow_cross_hunk_staged": True,
            }
        },)

    def test_hunk_bounded_span_selects_repeated_end_by_occurrence(self) -> None:
        diff = (
            "diff --git a/a.cpp b/a.cpp\n"
            "--- a/a.cpp\n"
            "+++ b/a.cpp\n"
            "@@ -4,0 +4,6 @@\n"
            "+unrelated begin\n"
            "+}\n"
            "+feature begin\n"
            "+feature body\n"
            "+}\n"
            "+unrelated end\n"
        )
        operations = ({
            "span": {
                "hunk_header": "@@ -4,0 +4,6 @@",
                "start": "+feature begin",
                "end": "+}",
                "end_occurrence": 2,
                "expected_line_count": 3,
            },},)
        selected = select_exact_line_operations(diff, operations)
        self.assertIn("+feature begin\n+feature body\n+}\n", selected)
        self.assertNotIn("+unrelated", selected)

    def test_hunk_bounded_span_rejects_changed_length(self) -> None:
        diff = (
            "diff --git a/a.cpp b/a.cpp\n"
            "--- a/a.cpp\n"
            "+++ b/a.cpp\n"
            "@@ -4,0 +4,3 @@\n"
            "+feature begin\n"
            "+feature body\n"
            "+}\n"
        )
        operations = ({
            "span": {
                "hunk_header": "@@ -4,0 +4,3 @@",
                "start": "+feature begin",
                "end": "+}",
                "expected_line_count": 4,
            },},)
        with self.assertRaises(LineSelectionError):
            select_exact_line_operations(diff, operations)

    def test_hashed_range_selects_exact_change_lines(self) -> None:
        selected_lines = "+feature begin\n+feature body\n"
        diff = (
            "diff --git a/a.cpp b/a.cpp\n"
            "--- a/a.cpp\n"
            "+++ b/a.cpp\n"
            "@@ -4,0 +4,3 @@\n"
            "+feature begin\n"
            "+feature body\n"
            "+unrelated\n"
        )
        operations = ({
            "range": {
                "hunk_header": "@@ -4,0 +4,3 @@",
                "start_index": 0,
                "end_index": 2,
                "sha256": hashlib.sha256(selected_lines.encode()).hexdigest(),
            },},)
        selected = select_exact_line_operations(diff, operations)
        self.assertIn(selected_lines, selected)
        self.assertNotIn("+unrelated", selected)

    def test_hashed_range_rejects_changed_line(self) -> None:
        diff = (
            "diff --git a/a.cpp b/a.cpp\n"
            "--- a/a.cpp\n"
            "+++ b/a.cpp\n"
            "@@ -4,0 +4,1 @@\n"
            "+changed\n"
        )
        operations = ({
            "range": {
                "hunk_header": "@@ -4,0 +4,1 @@",
                "start_index": 0,
                "end_index": 1,
                "sha256": hashlib.sha256(b"+original\n").hexdigest(),
            },},)
        with self.assertRaisesRegex(LineSelectionError, "SHA-256 whitelist"):
            select_exact_line_operations(diff, operations)

    def test_start_relative_line_count_selects_only_reviewed_operations(self) -> None:
        diff = (
            "diff --git a/FLAGSHIP_EFFECT_COMPARISON.md b/FLAGSHIP_EFFECT_COMPARISON.md\n"
            "--- a/FLAGSHIP_EFFECT_COMPARISON.md\n"
            "+++ b/FLAGSHIP_EFFECT_COMPARISON.md\n"
            "@@ -4,0 +5,7 @@\n"
            "+feature heading\n"
            "+\n"
            "+feature evidence\n"
            "+\n"
            "+feature summary\n"
            "+\n"
            "+later effect heading\n"
        )
        selected = select_exact_line_operations(
            diff,
            ({"span": {"start": "+feature heading", "line_count": 6}},),
        )
        self.assertIn("+feature summary\n+\n", selected)
        self.assertNotIn("later effect heading", selected)

    def test_start_relative_line_count_rejects_truncated_hunk(self) -> None:
        diff = (
            "diff --git a/FLAGSHIP_EFFECT_COMPARISON.md b/FLAGSHIP_EFFECT_COMPARISON.md\n"
            "--- a/FLAGSHIP_EFFECT_COMPARISON.md\n"
            "+++ b/FLAGSHIP_EFFECT_COMPARISON.md\n"
            "@@ -4,0 +5,2 @@\n"
            "+feature heading\n"
            "+feature evidence\n"
        )
        with self.assertRaises(LineSelectionError) as raised:
            select_exact_line_operations(
                diff,
                ({"span": {"start": "+feature heading", "line_count": 3}},),
            )
        self.assertEqual(
            str(raised.exception),
            "line-count span extends beyond its zero-context hunk: "
            "start='+feature heading', requested_count=3, "
            "start_index=0, hunk_operations=2, "
            "hunk='@@ -4,0 +5,2 @@'",
        )

    def test_start_prefix_relative_line_count_reports_the_prefix(self) -> None:
        diff = (
            "diff --git a/FLAGSHIP_EFFECT_COMPARISON.md b/FLAGSHIP_EFFECT_COMPARISON.md\n"
            "--- a/FLAGSHIP_EFFECT_COMPARISON.md\n"
            "+++ b/FLAGSHIP_EFFECT_COMPARISON.md\n"
            "@@ -4,0 +5,2 @@\n"
            "+feature heading\n"
            "+feature evidence\n"
        )
        with self.assertRaises(LineSelectionError) as raised:
            select_exact_line_operations(
                diff,
                ({"span": {"start_prefix": "+feature heading", "line_count": 3}},),
            )
        self.assertIn("start='+feature heading'", str(raised.exception))

    def test_start_relative_line_count_accepts_exact_hunk_header_variants(self):
        diff = (
            "diff --git a/wasm.cpp b/wasm.cpp\n"
            "--- a/wasm.cpp\n"
            "+++ b/wasm.cpp\n"
            "@@ -10,0 +12,2 @@ staged insertion\n"
            "+if (index == 122U) {\n"
            "+  resonator_only();\n"
            "@@ -20,0 +24,2 @@ unrelated insertion\n"
            "+if (index == 122U) {\n"
            "+  unrelated_effect();\n"
        )
        selected = select_exact_line_operations(
            diff,
            ({
                "span": {
                    "start": "+if (index == 122U) {",
                    "line_count": 2,
                    "hunk_headers": [
                        "@@ -10,0 +12,2 @@ staged insertion",
                        "@@ -11,0 +13,3 @@ worktree insertion",
                    ],
                }
            },),
        )
        self.assertIn("+  resonator_only();", selected)
        self.assertNotIn("unrelated_effect", selected)

    def test_header_specific_line_count_handles_staged_hunk_merge(self):
        original_header = "@@ -1,0 +1,3 @@"
        merged_header = "@@ -1,0 +1,4 @@"
        operations = ({
            "span": {
                "hunk_headers": [original_header, merged_header],
                "start": "+feature start",
                "line_count_by_header": {
                    original_header: 2,
                    merged_header: 3,
                },
            },
        },)
        fixtures = (
            (original_header, "+feature start\n+feature verified\n+later feature\n"),
            (merged_header, "+feature start\n+merged adjacent\n+feature verified\n+later feature\n"),
        )
        for header, body in fixtures:
            diff = (
                "diff --git a/a.cpp b/a.cpp\n"
                "--- a/a.cpp\n"
                "+++ b/a.cpp\n"
                f"{header}\n"
                + body
            )
            selected = select_exact_line_operations(diff, operations)
            self.assertIn("+feature verified", selected)
            self.assertNotIn("+later feature", selected)

    def test_staged_replacement_accepts_unique_values_across_adjacent_hunks(self):
        staged = (
            "diff --git a/src/web/wasm_chain.cpp b/src/web/wasm_chain.cpp\n"
            "--- a/src/web/wasm_chain.cpp\n"
            "+++ b/src/web/wasm_chain.cpp\n"
            "@@ -460 +462,0 @@ public:\n"
            "-        return effects_.size() + 27;\n"
            "@@ -461,0 +464 @@ public:\n"
            "+    return effects_.size() + 28;\n"
        )
        selected = select_exact_line_operations(staged, self.effect_count_replacement())
        self.assertIn("-        return effects_.size() + 27;", selected)
        self.assertIn("+    return effects_.size() + 28;", selected)
        self.assertEqual(
            select_exact_line_operations(selected, self.effect_count_replacement()),
            selected,
        )

    def test_unstaged_replacement_keeps_original_hunk_scope(self):
        worktree = (
            "diff --git a/src/web/wasm_chain.cpp b/src/web/wasm_chain.cpp\n"
            "--- a/src/web/wasm_chain.cpp\n"
            "+++ b/src/web/wasm_chain.cpp\n"
            "@@ -460 +474,3 @@ public:\n"
            "-        return effects_.size() + 27;\n"
            "+    // adjacent selector context\n"
            "+    return effects_.size() + 33;\n"
        )
        selected = select_exact_line_operations(
            worktree, self.effect_count_replacement()
        )
        self.assertIn("+    return effects_.size() + 28;", selected)
        self.assertNotIn("+33;", selected)

    def test_cross_hunk_staged_replacement_rejects_duplicate_selected_value(self):
        staged = (
            "diff --git a/src/web/wasm_chain.cpp b/src/web/wasm_chain.cpp\n"
            "--- a/src/web/wasm_chain.cpp\n"
            "+++ b/src/web/wasm_chain.cpp\n"
            "@@ -460 +462,0 @@ public:\n"
            "-        return effects_.size() + 27;\n"
            "@@ -461,0 +464 @@ public:\n"
            "+    return effects_.size() + 28;\n"
            "@@ -700,0 +704 @@ public:\n"
            "+    return effects_.size() + 28;\n"
        )
        with self.assertRaisesRegex(
            LineSelectionError,
            "staged replacement value must occur exactly once",
        ):
            select_exact_line_operations(staged, self.effect_count_replacement())

    def test_cross_hunk_staged_replacement_rejects_duplicate_deleted_value(self):
        staged = (
            "diff --git a/src/web/wasm_chain.cpp b/src/web/wasm_chain.cpp\n"
            "--- a/src/web/wasm_chain.cpp\n"
            "+++ b/src/web/wasm_chain.cpp\n"
            "@@ -460 +462,0 @@ public:\n"
            "-        return effects_.size() + 27;\n"
            "@@ -500 +502,0 @@ public:\n"
            "-        return effects_.size() + 27;\n"
            "@@ -461,0 +464 @@ public:\n"
            "+    return effects_.size() + 28;\n"
        )
        with self.assertRaisesRegex(
            LineSelectionError,
            "replacement deleted line must occur exactly once",
        ):
            select_exact_line_operations(staged, self.effect_count_replacement())


class AppCheckpointSelectorTests(unittest.TestCase):
    def test_stage_resume_skips_only_preverified_line_selected_paths(self):
        from checkpoint_line_selectors import PARTIAL_CHECKPOINT_LINE_SELECTORS
        from publish_checkpoint import already_verified_line_selected_path

        line_selected = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fractal-resonator-effect"
        ]
        staged = {"CMakeLists.txt", "apps/resonator_bench.cpp"}
        self.assertTrue(
            already_verified_line_selected_path(
                "CMakeLists.txt", staged, line_selected
            )
        )
        self.assertFalse(
            already_verified_line_selected_path(
                "FLAGSHIP_EFFECT_COMPARISON.md", staged, line_selected
            )
        )
        self.assertFalse(
            already_verified_line_selected_path(
                "apps/resonator_bench.cpp", staged, line_selected
            )
        )

    def test_single_line_hunk_header_matches_git_omission(self):
        diff = (
            "diff --git a/CMakeLists.txt b/CMakeLists.txt\n"
            "--- a/CMakeLists.txt\n"
            "+++ b/CMakeLists.txt\n"
            "@@ -21,0 +22 @@ add_library(tabletfx_core\n"
            "+    src/effects/resonator.cpp\n"
        )
        selected = select_exact_line_operations(
            diff, ("+    src/effects/resonator.cpp",)
        )
        self.assertIn("@@ -21,0 +22 @@", selected)
        self.assertNotIn("@@ -21,0 +22,1 @@", selected)

    def test_resonator_checklist_selector_excludes_trailing_blank_line(self):
        from checkpoint_line_selectors import (
            PARTIAL_CHECKPOINT_LINE_SELECTORS,
    STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS,
            select_checkpoint_line_patch,
    select_staged_checkpoint_line_patch,
        )

        span = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fractal-resonator-effect"
        ]["IMPLEMENTATION_CHECKLIST.md"][0]["span"]
        changed = [span["start"]]
        changed.extend(f"+  checklist item {index}" for index in range(9))
        changed.append(span["end"])
        changed.append("+")
        diff = (
            "diff --git a/IMPLEMENTATION_CHECKLIST.md b/IMPLEMENTATION_CHECKLIST.md\n"
            "--- a/IMPLEMENTATION_CHECKLIST.md\n"
            "+++ b/IMPLEMENTATION_CHECKLIST.md\n"
            f"@@ -1,0 +1,{len(changed)} @@\n"
            + "".join(line + "\n" for line in changed)
        )
        selected = select_staged_checkpoint_line_patch(
            "fractal-resonator-effect", "IMPLEMENTATION_CHECKLIST.md", diff
        )
        self.assertIn(span["end"], selected)
        self.assertNotIn("+\n", selected)

    def test_resonator_flagship_selector_uses_six_line_start_span(self):
        from checkpoint_line_selectors import (
            PARTIAL_CHECKPOINT_LINE_SELECTORS,
            select_checkpoint_line_patch,
        )

        span = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fractal-resonator-effect"
        ]["FLAGSHIP_EFFECT_COMPARISON.md"][0]["span"]
        changed = [span["start"]]
        changed.extend(f"+  Resonator detail {index}" for index in range(4))
        changed.append("+")
        changed.append("+## Unstaged later effect")
        diff = (
            "diff --git a/FLAGSHIP_EFFECT_COMPARISON.md b/FLAGSHIP_EFFECT_COMPARISON.md\n"
            "--- a/FLAGSHIP_EFFECT_COMPARISON.md\n"
            "+++ b/FLAGSHIP_EFFECT_COMPARISON.md\n"
            f"@@ -4,0 +5,{len(changed)} @@\n"
            + "".join(line + "\n" for line in changed)
        )
        selected = select_checkpoint_line_patch(
            "fractal-resonator-effect", "FLAGSHIP_EFFECT_COMPARISON.md", diff
        )
        self.assertEqual(
            sum(line.startswith("+") and not line.startswith("+++") for line in selected.splitlines()),
            6,
        )
        self.assertNotIn("Unstaged later effect", selected)

    def test_resonator_worklet_spans_match_staged_and_worktree_hunks(self):
        from checkpoint_line_selectors import PARTIAL_CHECKPOINT_LINE_SELECTORS

        worklet_operations = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fractal-resonator-effect"
        ]["web/audio-worklet.js"]
        spans = [
            operation["span"]
            for operation in worklet_operations
            if isinstance(operation, dict) and "span" in operation
        ]
        self.assertEqual([span["line_count"] for span in spans], [11, 16, 7])
        for span_index, span in enumerate(spans):
            for phase, new_start in (("staged", 20), ("worktree", 200)):
                changed = [span["start"]]
                changed.extend(
                    f"+  Resonator block {span_index} line {line_index}"
                    for line_index in range(span["line_count"] - 1)
                )
                changed.append("+following unrelated effect")
                deleted_count = sum(line.startswith("-") for line in changed)
                added_count = sum(line.startswith("+") for line in changed)
                diff = (
                    "diff --git a/web/audio-worklet.js b/web/audio-worklet.js\n"
                    "--- a/web/audio-worklet.js\n"
                    "+++ b/web/audio-worklet.js\n"
                    f"@@ -10,{deleted_count} +{new_start},{added_count} @@ {phase}\n"
                    + "".join(line + "\n" for line in changed)
                )
                selected = select_exact_line_operations(diff, ({"span": span},))
                selected_changes = [
                    line for line in selected.splitlines()
                    if line.startswith(("+", "-"))
                    and not line.startswith(("+++", "---"))
                ]
                self.assertEqual(len(selected_changes), span["line_count"])
                self.assertNotIn("following unrelated effect", selected)

    def test_resonator_index_controls_span_matches_staged_hunk(self):
        from checkpoint_line_selectors import (
            PARTIAL_CHECKPOINT_LINE_SELECTORS,
            select_checkpoint_line_patch,
        )

        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fractal-resonator-effect"
        ]["web/index.html"]
        row = next(operation for operation in operations if isinstance(operation, str))
        span = next(operation["span"] for operation in operations if isinstance(operation, dict))
        changed = [row, span["start"]]
        changed.extend(f"+      control line {index}" for index in range(span["line_count"] - 1))
        changed.append('+      <div aria-label="later effect controls">')
        diff = (
            "diff --git a/web/index.html b/web/index.html\n"
            "--- a/web/index.html\n"
            "+++ b/web/index.html\n"
            f"@@ -672,0 +674,{len(changed)} @@\n"
            + "".join(line + "\n" for line in changed)
        )
        selected = select_checkpoint_line_patch(
            "fractal-resonator-effect", "web/index.html", diff
        )
        selected_changes = [
            line for line in selected.splitlines()
            if line.startswith(("+", "-")) and not line.startswith(("+++", "---"))
        ]
        self.assertEqual(len(selected_changes), 61)
        self.assertNotIn("later effect controls", selected)

    def test_resonator_worklet_span_rejects_truncation(self):
        from checkpoint_line_selectors import PARTIAL_CHECKPOINT_LINE_SELECTORS

        span = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fractal-resonator-effect"
        ]["web/audio-worklet.js"][1]["span"]
        changed = [span["start"]]
        changed.extend(
            f"+  partial line {index}"
            for index in range(span["line_count"] - 2)
        )
        diff = (
            "diff --git a/web/audio-worklet.js b/web/audio-worklet.js\n"
            "--- a/web/audio-worklet.js\n"
            "+++ b/web/audio-worklet.js\n"
            f"@@ -1,0 +1,{len(changed)} @@\n"
            + "".join(line + "\n" for line in changed)
        )
        with self.assertRaisesRegex(LineSelectionError, "extends beyond"):
            select_exact_line_operations(diff, ({"span": span},))

    def test_scoped_line_rejects_duplicate_calls_in_target_function(self):
        diff = (
            "diff --git a/web/app.js b/web/app.js\n"
            "--- a/web/app.js\n"
            "+++ b/web/app.js\n"
            "@@ -10,0 +11,2 @@ async function runMercatorDistortionBrowserSmokeTest(reference)\n"
            "+    await stopBrowserSmokePlaybackAndWait();\n"
            "+    await stopBrowserSmokePlaybackAndWait();\n"
        )
        with self.assertRaisesRegex(LineSelectionError, "scoped line multiplicity changed"):
            select_exact_line_operations(
                diff,
                ({
                    "line": {
                        "operation": "+    await stopBrowserSmokePlaybackAndWait();",
                        "hunk_context": "async function runMercatorDistortionBrowserSmokeTest",
                        "expected_count": 1,
                    }
                },),
            )

    def test_start_relative_span_selects_the_first_closing_operation(self):
        diff = (
            "diff --git a/web/app.js b/web/app.js\n"
            "--- a/web/app.js\n"
            "+++ b/web/app.js\n"
            "@@ -10,0 +11,5 @@\n"
            "+}\n"
            "+function updateResonator() {\n"
            "+  call();\n"
            "+}\n"
            "+}\n"
        )
        selected = select_exact_line_operations(
            diff,
            ({
                "span": {
                    "start": "+function updateResonator() {",
                    "end": "+}",
                    "end_after_start": True,
                    "expected_line_count": 3,
                }
            },),
        )
        self.assertIn("+function updateResonator() {", selected)
        self.assertIn("+  call();", selected)
        self.assertEqual(selected.count("+}\n"), 1)
        self.assertNotIn("+}\n+function", selected)

    def test_replacement_selector_accepts_its_staged_value(self):
        operations = ({
            "replace": {
                "before": "-  const rows = 117;",
                "current": "+  const rows = 127;",
                "selected": "+  const rows = 123;",
            }
        },)
        diff = (
            "diff --git a/web/app.js b/web/app.js\n"
            "--- a/web/app.js\n"
            "+++ b/web/app.js\n"
            "@@ -10,1 +10,1 @@\n"
            "-  const rows = 117;\n"
            "+  const rows = 127;\n"
        )
        planned = select_exact_line_operations(diff, operations)
        self.assertIn("+  const rows = 123;", planned)
        self.assertEqual(select_exact_line_operations(planned, operations), planned)

    def test_resonator_app_selector_excludes_future_rows_and_smokes(self):
        from checkpoint_line_selectors import (
            PARTIAL_CHECKPOINT_LINE_SELECTORS,
            select_checkpoint_line_patch,
        )

        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fractal-resonator-effect"
        ]["web/app.js"]
        changed_lines = []
        for index, operation in enumerate(operations):
            if isinstance(operation, str):
                changed_lines.append(operation)
            elif "span" in operation:
                span = operation["span"]
                count = span["expected_line_count"]
                changed_lines.append(span["start"])
                changed_lines.extend(
                    f"+/* span filler {index}:{line_index} */"
                    for line_index in range(count - 2)
                )
                changed_lines.append(span["end"])
            elif "line" in operation:
                changed_lines.append(operation["line"]["operation"])
            elif "replace" in operation:
                replacement = operation["replace"]
                if "before" in replacement:
                    changed_lines.append(replacement["before"])
                changed_lines.append(replacement["current"])
            else:
                self.fail(f"unsupported synthetic selector operation: {operation}")

        excluded = [
            '+          const laterRow = document.querySelector(\'[data-effect="123"]\');',
            "+          await runEuclideanDelayBrowserSmokeTest(reference);",
            "+          if (EFFECT_NAMES.length !== 126) return;",
            '+  "Studio Pan Delay · project-authored",',
            '+  "Euclidean Delay · project-authored controls",',
            '+  "Synth Texture Reverb · project-authored controls",',
        ]
        changed_lines.extend(excluded)
        deleted_count = sum(line.startswith("-") for line in changed_lines)
        added_count = sum(line.startswith("+") for line in changed_lines)
        synthetic_diff = (
            "diff --git a/web/app.js b/web/app.js\n"
            "--- a/web/app.js\n"
            "+++ b/web/app.js\n"
            f"@@ -1,{deleted_count} +1,{added_count} @@ async function runMercatorDistortionBrowserSmokeTest\n"
            + "".join(line + "\n" for line in changed_lines)
        )
        selected = select_checkpoint_line_patch(
            "fractal-resonator-effect", "web/app.js", synthetic_diff
        )
        self.assertIn('"Fractal Resonator · project-authored', selected)
        self.assertIn("length !== 123", selected)
        self.assertIn("effectRows[122]", selected)
        for forbidden in (
            'data-effect="123"',
            "runEuclideanDelayBrowserSmokeTest",
            "EFFECT_NAMES.length !== 126",
            "Studio Pan Delay",
            "Euclidean Delay",
            "Synth Texture Reverb",
        ):
            self.assertNotIn(forbidden, selected)


class EssexVibeSelectorTests(unittest.TestCase):
    def test_essex_picker_panel_excludes_adjacent_effects(self) -> None:
        from checkpoint_line_selectors import select_checkpoint_line_patch

        essex_row = '+        <label class="effect-row" data-category="modulation"><input type="checkbox" data-effect="124"><span class="effect-number">125</span><span class="effect-name">Essex Vibe · project-authored controls</span><span class="effect-default">0.8 Hz · 2 stages · disabled by default</span><span class="effect-category-tag">Modulation</span></label>'
        diff = "\n".join((
            "diff --git a/web/index.html b/web/index.html",
            "--- a/web/index.html",
            "+++ b/web/index.html",
            "@@ -233,2 +233,5 @@",
            essex_row,
            '+        <label class="effect-row" data-category="delay"><input type="checkbox" data-effect="125"><span class="effect-number">126</span><span class="effect-name">Euclidean Delay · project-authored controls</span><span class="effect-default">125 ms · 8 steps · disabled by default</span><span class="effect-category-tag">Delay</span></label>',
            '+        <label class="effect-row" data-category="reverb"><input type="checkbox" data-effect="126"><span class="effect-number">127</span><span class="effect-name">Synth Texture Reverb · project-authored</span><span class="effect-default">25% mix · disabled by default</span><span class="effect-category-tag">Reverb</span></label>',
            "@@ -675,2 +686,43 @@",
            '+      <div class="effect-parameter-group" aria-label="Essex Vibe controls">',
            "+        <h3>Essex Vibe · project-authored control mapping</h3>",
            "+        <div class=\"gain-controls\">",
            "+          <label>Rate</label>",
            "+          <label>Depth</label>",
            "+          <label>Trem</label>",
            "+          <label>Stages</label>",
            "+          <label>Stereo Spread</label>",
            "+          <label>Level</label>",
            "+        </div>",
            "+        <p class=\"hint\">Project-authored control bounds and no parity claim.</p>",
            "+      </div>",
            '+      <div class="effect-parameter-group" aria-label="Euclidean Delay controls">',
            "+        <h3>Euclidean Delay</h3>",
            '+      <div class="effect-parameter-group" aria-label="Synth Texture Reverb controls">',
            "+        <h3>Synth Texture Reverb</h3>",
        )) + "\n"

        selected = select_checkpoint_line_patch("essex-vibe", "web/index.html", diff)

        self.assertIsNotNone(selected)
        self.assertIn(essex_row, selected)
        self.assertIn('aria-label="Essex Vibe controls"', selected)
        self.assertNotIn("Euclidean Delay", selected)
        self.assertNotIn("Synth Texture Reverb", selected)
        self.assertNotIn('data-effect="125"', selected)
        self.assertNotIn('data-effect="126"', selected)

    def test_essex_comparison_selects_refreshed_record_only(self):
        from checkpoint_line_selectors import select_checkpoint_line_patch

        diff = """diff --git a/FLAGSHIP_EFFECT_COMPARISON.md b/FLAGSHIP_EFFECT_COMPARISON.md
--- a/FLAGSHIP_EFFECT_COMPARISON.md
+++ b/FLAGSHIP_EFFECT_COMPARISON.md
@@ -1,0 +1,7 @@
+## Line 6 Helix Stadium XL — Essex Vibe implementation checkpoint (2026-11-27)
+
+Official source paragraph with current Essex Vibe documentation.
+
+Refreshed TabletFX browser result; target-device timing remain manual.
+## Fender Orbit
+Adjacent comparison content.
"""
        selected = select_checkpoint_line_patch(
            "essex-vibe", "FLAGSHIP_EFFECT_COMPARISON.md", diff
        )
        self.assertIn(
            "+Refreshed TabletFX browser result; target-device timing remain manual.",
            selected,
        )
        self.assertNotIn("+## Fender Orbit", selected)
        self.assertEqual(sum(line.startswith("+") and not line.startswith("+++")
                             for line in selected.splitlines()), 5)

    def test_essex_checklist_selects_all_entries_only(self):
        from checkpoint_line_selectors import select_checkpoint_line_patch

        diff = """diff --git a/IMPLEMENTATION_CHECKLIST.md b/IMPLEMENTATION_CHECKLIST.md
--- a/IMPLEMENTATION_CHECKLIST.md
+++ b/IMPLEMENTATION_CHECKLIST.md
@@ -1,0 +1,10 @@
+## Line 6 Helix Stadium XL — Essex Vibe (2026-11-27)
+
+- [x] Verify the exact model controls.
+- [x] Keep project choices labeled.
+- [x] Register the native processor.
+- [x] Add categorized browser controls.
+- [x] Run native and browser checks.
+- [x] No Line 6 circuit, algorithm, parameter, or sound parity is claimed.
+## Fender Orbit
+Adjacent checklist content.
"""
        selected = select_checkpoint_line_patch(
            "essex-vibe", "IMPLEMENTATION_CHECKLIST.md", diff
        )
        self.assertIn(
            "+- [x] No Line 6 circuit, algorithm, parameter, or sound parity is claimed.",
            selected,
        )
        self.assertNotIn("+## Fender Orbit", selected)
        self.assertEqual(sum(line.startswith("+") and not line.startswith("+++")
                             for line in selected.splitlines()), 8)


class EuclideanDelaySelectorTests(unittest.TestCase):
    def test_stable_hunk_context_survives_staged_count_changes(self):
        operations = (
            {
                "span": {
                    "hunk_context": "@@ -20,",
                    "start": "+shared block starts",
                    "end": "+Euclidean-only body",
                }
            },
        )
        before = (
            "diff --git a/shared.cpp b/shared.cpp\n"
            "--- a/shared.cpp\n+++ b/shared.cpp\n"
            "@@ -10,0 +10,3 @@ first\n"
            "+shared block starts\n+wrong block\n+Euclidean-only body\n"
            "@@ -20,0 +20,4 @@ second\n"
            "+Synth Texture Reverb\n+shared block starts\n"
            "+Euclidean-only body\n+adjacent future code\n"
        )
        selected = select_exact_line_operations(before, operations)
        self.assertIn("+Euclidean-only body", selected)
        self.assertNotIn("Synth Texture Reverb", selected)
        self.assertNotIn("wrong block", selected)

        staged = before.replace("@@ -20,0 +20,4 @@", "@@ -20,0 +20,2 @@")
        staged = staged.replace(
            "+Synth Texture Reverb\n+shared block starts\n"
            "+Euclidean-only body\n+adjacent future code\n",
            "+Synth Texture Reverb\n+shared block starts\n"
            "+Euclidean-only body\n",
        )
        selected_staged = select_exact_line_operations(staged, operations)
        self.assertIn("+Euclidean-only body", selected_staged)
        self.assertNotIn("Synth Texture Reverb", selected_staged)

    def test_euclidean_wasm_selector_excludes_adjacent_synth(self):
        from checkpoint_line_selectors import select_checkpoint_line_patch

        hunks = {
            "@@ -3,2 +3,4 @@": (
                '+#include "tabletfx/effects/euclidean_delay.hpp"',
                '+#include "tabletfx/effects/synth_texture_reverb.hpp"',
            ),
            "@@ -646,2 +652,54 @@ public:": (
                "+        if (index == 125U) {",
                "+            if (!enabled) {",
                "+                euclidean_delay_enabled_ = false;",
                "+            }",
                "+            return true;",
                "+        }",
                "+        if (index == 126U) {",
                "+            synth_texture_reverb_enabled_ = true;",
                "+        }",
            ),
            "@@ -1023,2 +1081,25 @@ public:": (
                "+        if (index == 125U) {",
                "+            euclidean_delay_->process(",
                "+            return;",
                "+        }",
                "+        if (index == 126U) {",
                "+            synth_texture_reverb_->process(",
                "+        }",
            ),
            "@@ -1099,2 +1180,3 @@ public:": (
                "+        if (euclidean_delay_) euclidean_delay_->reset();",
            ),
            "@@ -3991,2 +4105,85 @@ public:": (
                "+    void configure_euclidean_delay_filters(float low_cut_hz,",
                "+        euclidean_delay_parameters_ = parameters;",
                "+    }",
                "+    void configure_synth_texture_reverb(",
                "+        synth_texture_reverb_parameters_ = parameters;",
                "+    }",
                "+    void configure_euclidean_delay(float step_time_ms, float steps,",
                "+        euclidean_delay_parameters_ = parameters;",
                "+    }",
            ),
            "@@ -4224,2 +4421,3 @@ public:": (
                "+        if (euclidean_delay_) bytes += euclidean_delay_->memory_bytes();",
            ),
            "@@ -4421,2 +4619,17 @@ public:": (
                "+        if (index == 125U) {",
                "+            if (!euclidean_delay_) return 0U;",
                "+        }",
                "+        if (index == 126U) {",
                "+            if (!synth_texture_reverb_) return 0U;",
                "+        }",
            ),
            "@@ -4471,2 +4684,4 @@ private:": (
                "+        case 125U: return euclidean_delay_enabled_ && euclidean_delay_ != nullptr;",
                "+        case 126U: return synth_texture_reverb_enabled_ && synth_texture_reverb_ != nullptr;",
            ),
            "@@ -4521,2 +4736,7 @@ private:": (
                "+    std::unique_ptr<tabletfx::EuclideanDelay> euclidean_delay_;",
                "+    tabletfx::EuclideanDelayParameters euclidean_delay_parameters_{};",
                "+    std::unique_ptr<tabletfx::effects::SynthTextureReverb> synth_texture_reverb_;",
            ),
            "@@ -4557,2 +4777,3 @@ private:": (
                "+    bool euclidean_delay_enabled_ = false;",
            ),
            "@@ -6478,2 +6729,26 @@ TABLETFX_WASM_EXPORT void tf_chain_set_essex_vibe(": (
                "+TABLETFX_WASM_EXPORT void tf_chain_set_euclidean_delay(",
                "+        chain->configure_euclidean_delay(",
                "+}",
                "+TABLETFX_WASM_EXPORT void tf_chain_set_synth_texture_reverb(",
            ),
        }
        diff = [
            "diff --git a/src/web/wasm_chain.cpp b/src/web/wasm_chain.cpp",
            "--- a/src/web/wasm_chain.cpp",
            "+++ b/src/web/wasm_chain.cpp",
        ]
        for header, lines in hunks.items():
            diff.append(header)
            diff.extend(lines)
        selected = select_checkpoint_line_patch(
            "euclidean-delay", "src/web/wasm_chain.cpp", "\n".join(diff) + "\n"
        )
        self.assertIn('+#include "tabletfx/effects/euclidean_delay.hpp"', selected)
        self.assertIn("+        case 125U:", selected)
        self.assertIn("+TABLETFX_WASM_EXPORT void tf_chain_set_euclidean_delay(", selected)
        self.assertNotIn("synth_texture_reverb", selected)

    def test_euclidean_research_selector_keeps_cursor_and_delay_only(self):
        from checkpoint_line_selectors import select_checkpoint_line_patch

        diff = "\n".join((
            "diff --git a/research-state.json b/research-state.json",
            "--- a/research-state.json",
            "+++ b/research-state.json",
            "@@ -7 +7 @@",
            '+  "previous_checkpoint_commit": "0d5804262e69d43a8a191dc353488cd1dfe71549",',
            "@@ -9,2 +9 @@",
            '-    "name": "Fractal FM9-family Global Mix — Phaser subset",',
            '-    "status": "previous status",',
            '+    "name": "Line 6 Helix Stadium XL — Euclidean Delay",',
            "@@ -12 +10,0 @@",
            '-    "picker_index": 68,',
            "@@ -13,0 +12 @@",
            '+    "picker_index": 125,',
            "@@ -15,5 +14,9 @@",
            '-      "title": "Fractal Audio Systems Blocks Guide and FM9 downloads",',
            '-      "revision": "old revision",',
            '-      "url": "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf",',
            '-      "firmware_url": "https://www.fractalaudio.com/fm9-downloads/",',
            '-      "qualification": "old qualification",',
            '+      "title": "Helix Stadium model catalogue, Effects manual, Blocks manual, and 1.4 release notes",',
            '+      "revision": "reviewed revision",',
            '+      "urls": [',
            '+        "https://line6.com/helix-stadium-models/",',
            '+        "https://manuals.line6.com/en/helix-stadium/live/effect-blocks",',
            '+        "https://manuals.line6.com/en/helix-stadium/live/the-blocks",',
            '+        "https://kb.line6.com/helix-stadium-1-4-release-notes"',
            '+      ],',
            '+      "qualification": "The catalogue identifies a Mono/Stereo Line 6 Original Euclidean Delay, first appearing in 1.0. The accessible manual provides common Delay controls but no model-specific parameter table, ranges, defaults, topology, CPU cost, or latency. No settings or parity are inferred.",',
            "@@ -21,2 +24,3 @@",
            '-    "documented_controls": "Global Mix is an opt-in to the shared Effects Mix offset, up to ±50%. Megatap also lists Mix, Level, Balance, Bypass/Bypass Mode, Input Select/Gain, Kill Dry, and spillover. The guide does not state how Global Mix combines with Megatap Mix.",',
            '-    "project_controls": "Old controls",',
            '+    "documented_controls": "Mono/Stereo listing and category identity only; exact model-specific controls and numeric values are not published in the checked manual.",',
            '+    "project_controls": "Project controls",',
            '+    "status": "Implemented as default-disabled Delay picker ID 125/display number 126. Project-authored functional coverage only; no Line 6 settings, DSP, or sound parity.",',
            "@@ -24,6 +28,13 @@",
            '-      "native": "make test-fractal-megatap-global-mix passes focused defaults, disabled identity, offset, clamps, storage, and zero-process-allocation coverage; make test passes all 123 CTest cases.",',
            '+      "native": "make test-euclidean-delay passed focused defaults and bounds.",',
            '+    },',
            "@@ -33,6 +44,6 @@",
            '-    "next_device": "Fractal FM9 Mark II Turbo",',
            '-    "qualification": "Preserve exact-model and firmware qualifications, source URLs, categorized picker placement, project-authored control semantics, and no-parity claims. Keep browser/WASM and Windows cross-build checks separate from native Windows UI/runtime; hardware listening and target-device timing remain open. Do not touch expression-volume, footswitch-display, or general-research cursors.",',
            '+    "next_device": "HeadRush Prime",',
            '+    "next_feature": "Integrate and validate the project-authored Prime Drum Machine prototype under Loop & performance, then continue the ordered source-backed Prime, Fender, Line 6 Stadium, Fractal, Melofty, and XRecer gaps. Complete, test, and publish one feature checkpoint at a time.",',
            '+    "qualification": "Maintain exact-model and firmware qualifications, source URLs, categorized placement, project-authored control labels, CPU/memory/latency measurements, and manual-test remainder. The full browser suite has historical intermittent Global Mix capture failures; a successful run does not eliminate them. Keep expression-volume, footswitch-display, and general-research cursors untouched.",',
            "@@ -36 +47,0 @@",
            '-    "next_feature": "After this Studio Pan Delay ID 123 checkpoint reaches main, publish the local Essex Vibe at ID 124 as the next standalone checkpoint; continue stable picker order only after each commit is on main.",',
            "@@ -1713,0 +1727,8 @@",
            '+      "name": "unrelated prior audit",',
            '+      "name": "unrelated prior audit tail",',
            '+      "name": "unrelated future audit",',
            '+      "name": "Line 6 Helix Stadium XL — Euclidean Delay",',
            '+      "date": "2026-11-27",',
            '+      "qualification": "no parity",',
            '+      "verification": {',
            '+        "smoke": true',
            '+      }',
            '+    }',
            "@@ -1740,2 +1868 @@",
            '-    "name": "Fractal FM9-family Global Mix — Phaser subset",',
            '+    "name": "Line 6 Helix Stadium XL — Euclidean Delay",',
            "@@ -1743 +1869,0 @@",
            '-    "picker_index": 68,',
            "@@ -1744,0 +1871 @@",
            '+    "picker_index": 125,',
            "@@ -1746,5 +1873,9 @@",
            '-      "title": "Fractal Audio Systems Blocks Guide and FM9 downloads",',
            '-      "revision": "old revision",',
            '-      "url": "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf",',
            '-      "firmware_url": "https://www.fractalaudio.com/fm9-downloads/",',
            '-      "qualification": "old qualification",',
            '+      "title": "Helix Stadium model catalogue, Effects manual, Blocks manual, and 1.4 release notes",',
            '+      "revision": "reviewed revision",',
            '+      "urls": [',
            '+        "https://line6.com/helix-stadium-models/",',
            '+        "https://manuals.line6.com/en/helix-stadium/live/effect-blocks",',
            '+        "https://manuals.line6.com/en/helix-stadium/live/the-blocks",',
            '+        "https://kb.line6.com/helix-stadium-1-4-release-notes"',
            '+      ],',
            '+      "qualification": "The catalogue identifies a Mono/Stereo Line 6 Original Euclidean Delay, first appearing in 1.0. The accessible manual provides common Delay controls but no model-specific parameter table, ranges, defaults, topology, CPU cost, or latency. No settings or parity are inferred.",',
            "@@ -1752,2 +1883,3 @@",
            '-    "documented_controls": "Global Mix is an opt-in to the shared Effects Mix offset, up to ±50%. Megatap also lists Mix, Level, Balance, Bypass/Bypass Mode, Input Select/Gain, Kill Dry, and spillover. The guide does not state how Global Mix combines with Megatap Mix.",',
            '-    "project_controls": "Old controls",',
            '+    "documented_controls": "Mono/Stereo listing and category identity only; exact model-specific controls and numeric values are not published in the checked manual.",',
            '+    "project_controls": "Project controls",',
            '+    "status": "Implemented as default-disabled Delay picker ID 125/display number 126. Project-authored functional coverage only; no Line 6 settings, DSP, or sound parity.",',
            "@@ -1755,7 +1887,13 @@",
            '-      "native": "make test-fractal-megatap-global-mix passes focused defaults, disabled identity, offset, clamps, storage, and zero-process-allocation coverage; make test passes all 123 CTest cases.",',
            '+      "native": "make test-euclidean-delay passed focused defaults and bounds.",',
            '+    }',
            "@@ -1987,2 +2129,23 @@",
            '+      "name": "HeadRush Prime current catalog and controls audit",',
        )) + "\n"
        selected = select_checkpoint_line_patch(
            "euclidean-delay", "research-state.json", diff
        )
        self.assertIn('"name": "Line 6 Helix Stadium XL — Euclidean Delay"', selected)
        self.assertIn('"next_device": "HeadRush Prime"', selected)
        self.assertIn('-    "next_device": "Fractal FM9 Mark II Turbo",', selected)
        self.assertNotIn("unrelated prior audit", selected)
        self.assertNotIn("unrelated future audit", selected)
        self.assertNotIn("HeadRush Prime current catalog", selected)


class CachedFractalFlangerSelectorTests(unittest.TestCase):
    def test_global_mix_and_auto_depth_cached_maps_are_independent(self):
        self.assertIn(
            "fractal-global-mix-flanger",
            STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS,
        )
        self.assertIn(
            "fractal-flanger-auto-depth",
            STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS,
        )

        def synthetic_diff(checkpoint):
            operations = STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint]["web/app.js"]
            blocks = [
                "diff --git a/web/app.js b/web/app.js",
                "--- a/web/app.js",
                "+++ b/web/app.js",
            ]
            for operation in operations:
                span = operation["span"]
                context = span["hunk_context"]
                marker = span["start"]
                line_count = span["line_count"]
                full_header = re.match(
                    r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@$",
                    context,
                )
                if full_header:
                    old_count = int(full_header.group(2) or 1)
                    new_count = int(full_header.group(4) or 1)
                    self.assertEqual(old_count + new_count, line_count)
                    header = context + " fixture"
                else:
                    position_match = re.match(r"^@@ -(\d+)", context)
                    self.assertIsNotNone(position_match)
                    old_start = int(position_match.group(1))
                    if marker.startswith("+"):
                        old_count, new_count = 0, line_count
                        new_start = old_start + 1
                    else:
                        old_count, new_count = line_count, 0
                        new_start = old_start
                    header = f"@@ -{old_start},{old_count} +{new_start},{new_count} @@ fixture"

                blocks.append(header)
                if full_header:
                    deletions = old_count - int(marker.startswith("-"))
                    additions = new_count - int(marker.startswith("+"))
                    blocks.append(marker)
                    blocks.extend("-fixture-delete" for _ in range(deletions))
                    blocks.extend("+fixture-add" for _ in range(additions))
                else:
                    blocks.append(marker)
                    sign = marker[0]
                    blocks.extend(sign + "fixture-line" for _ in range(line_count - 1))
            return "\n".join(blocks) + "\n"

        for checkpoint in (
            "fractal-global-mix-flanger",
            "fractal-flanger-auto-depth",
        ):
            diff = synthetic_diff(checkpoint)
            selected = select_staged_checkpoint_line_patch(
                checkpoint, "web/app.js", diff,
            )
            expected_count = sum(
                operation["span"]["line_count"]
                for operation in STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS[checkpoint]["web/app.js"]
            )
            selected_changes = [
                line for line in selected.splitlines()
                if line.startswith(("+", "-")) and not line.startswith(("+++", "---"))
            ]
            self.assertEqual(expected_count, len(selected_changes), checkpoint)


class FractalSynthBassLatencySelectorTests(unittest.TestCase):
    def test_make_effects_selects_only_the_synth_bass_benchmark_targets(self):
        diff = """diff --git a/make/effects.mk b/make/effects.mk
index 0000000..1111111 100644
--- a/make/effects.mk
+++ b/make/effects.mk
@@ -31,0 +32,14 @@ bench-prime-drum-machine:
+
+.PHONY: bench-fractal-three-voice-synth-bass
+bench-fractal-three-voice-synth-bass:
+\t$(PYTHON) scripts/run_cmake.py bench-fractal-three-voice-synth-bass
+
+.PHONY: inspect-fractal-synth-bass-benchmark
+inspect-fractal-synth-bass-benchmark:
+\t$(PYTHON) scripts/inspect_fractal_synth_bass_benchmark.py
+
+.PHONY: bench-step-tremolo
+bench-step-tremolo:
+\t$(PYTHON) scripts/run_cmake.py bench-step-tremolo
"""
        selected = select_staged_checkpoint_line_patch(
            "fractal-synth-bass-latency", "make/effects.mk", diff,
        )
        self.assertIsNotNone(selected)
        self.assertIn("bench-fractal-three-voice-synth-bass", selected)
        self.assertIn("inspect-fractal-synth-bass-benchmark", selected)
        self.assertNotIn("step-tremolo", selected)

    def test_make_publish_selects_only_the_synth_bass_registration(self):
        diff = """diff --git a/make/publish.mk b/make/publish.mk
index 0000000..1111111 100644
--- a/make/publish.mk
+++ b/make/publish.mk
@@ -219,0 +220,9 @@
+PUBLISH_CHECKPOINTS += fractal-synth-bass-latency
+PUBLISH_CHECKPOINTS += fractal-source-audit
+.PHONY: fractal-synth-bass-latency-plan fractal-synth-bass-latency-stage fractal-synth-bass-latency-publish
+fractal-synth-bass-latency-plan:
+\t$(PYTHON) scripts/publish_checkpoint.py plan --checkpoint fractal-synth-bass-latency
+fractal-synth-bass-latency-stage:
+\t$(PYTHON) scripts/publish_checkpoint.py stage --checkpoint fractal-synth-bass-latency
+fractal-synth-bass-latency-publish:
+\t$(PYTHON) scripts/publish_checkpoint.py publish --checkpoint fractal-synth-bass-latency
"""
        selected = select_staged_checkpoint_line_patch(
            "fractal-synth-bass-latency", "make/publish.mk", diff,
        )
        self.assertIsNotNone(selected)
        self.assertIn("fractal-synth-bass-latency-plan", selected)
        self.assertNotIn("fractal-source-audit", selected)


class FractalSynthBassSourcePatchSelectionTests(unittest.TestCase):
    def test_count_update_and_first_window_replacement_apply_together(self):
        import subprocess
        import tempfile
        from pathlib import Path

        relative_path = "src/effects/fractal_three_voice_synth.cpp"
        selectors = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fractal-synth-bass-latency"
        ][relative_path]
        baseline = "\n".join(
            [
                "namespace {",
                "void process_bass_detector() {",
                "    bass_detector_count_ = std::min(",
                "        bass_detector_count_ + 1U, kBassDetectorFrame);",
                "",
                "    if (bass_detector_count_ < kBassDetectorFrame) {",
                "        return;",
                "    }",
                "    ++bass_detector_hop_count_;",
                "}",
                "}",
                "",
            ]
        )
        expected = "\n".join(
            [
                "namespace {",
                "void process_bass_detector() {",
                "",
                "    if (bass_detector_count_ < kBassDetectorFrame) {",
                "        ++bass_detector_count_;",
                "        if (bass_detector_count_ < kBassDetectorFrame) {",
                "            return;",
                "        }",
                "        // Use the first complete window immediately. Waiting for an additional",
                "        // hop before the first estimate adds avoidable onset latency, especially",
                "        // for the lowest bass notes. Later estimates still follow the same hop.",
                "        bass_detector_hop_count_ = 0U;",
                "        bass_detected_frequency_hz_ = detect_bass_pitch();",
                "        return;",
                "    }",
                "    ++bass_detector_hop_count_;",
                "}",
                "}",
                "",
            ]
        )
        source_diff = "\n".join(
            [
                f"diff --git a/{relative_path} b/{relative_path}",
                "index 1234567..89abcde 100644",
                f"--- a/{relative_path}",
                f"+++ b/{relative_path}",
                "@@ -3,2 +3,0 @@ void FractalThreeVoiceSynth::process_bass_detector(",
                "-    bass_detector_count_ = std::min(",
                "-        bass_detector_count_ + 1U, kBassDetectorFrame);",
                "@@ -6,0 +4,9 @@ void FractalThreeVoiceSynth::process_bass_detector(",
                "+        ++bass_detector_count_;",
                "+        if (bass_detector_count_ < kBassDetectorFrame) {",
                "+            return;",
                "+        }",
                "+        // Use the first complete window immediately. Waiting for an additional",
                "+        // hop before the first estimate adds avoidable onset latency, especially",
                "+        // for the lowest bass notes. Later estimates still follow the same hop.",
                "+        bass_detector_hop_count_ = 0U;",
                "+        bass_detected_frequency_hz_ = detect_bass_pitch();",
                "+        return;",
                "+    }",
            ]
        )
        selected = select_checkpoint_line_patch(
            "fractal-synth-bass-latency",
            relative_path,
            source_diff,
        )

        with tempfile.TemporaryDirectory() as temporary_directory:
            target = Path(temporary_directory) / relative_path
            target.parent.mkdir(parents=True)
            target.write_text(baseline, encoding="utf-8")
            applied = subprocess.run(
                ["git", "apply", "--unidiff-zero", "-"],
                cwd=temporary_directory,
                input=selected,
                text=True,
                capture_output=True,
            )
            self.assertEqual(applied.returncode, 0, applied.stderr)
            self.maxDiff = None
            self.assertEqual(target.read_text(encoding="utf-8"), expected)


class FractalSourceAuditSelectorTests(unittest.TestCase):
    def test_mapping_selects_only_source_audit_registrations(self):
        expected_paths = {
            "make/publish.mk",
            "scripts/publish_checkpoint.py",
            "scripts/checkpoint_line_selectors.py",
            "scripts/test_checkpoint_line_selectors.py",
        }
        self.assertEqual(
            set(PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-source-audit"]),
            expected_paths,
        )
        self.assertEqual(
            set(STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-source-audit"]),
            expected_paths,
        )
        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fractal-source-audit"
        ]["make/publish.mk"]
        diff = "\n".join((
            "diff --git a/make/publish.mk b/make/publish.mk",
            "index 1234567..7654321 100644",
            "--- a/make/publish.mk",
            "+++ b/make/publish.mk",
            f"@@ -1,0 +1,{len(operations) + 1} @@ fixture",
            *operations,
            "+unrelated-note: keep this out",
            "",
        ))
        selected = select_staged_checkpoint_line_patch(
            "fractal-source-audit", "make/publish.mk", diff,
        )
        self.assertIn("PUBLISH_CHECKPOINTS += fractal-source-audit", selected)
        self.assertIn("fractal-source-audit-plan:", selected)
        self.assertNotIn("unrelated-note", selected)

class FractalSynthBassLatencySelectorMappingTests(unittest.TestCase):
    def test_mapping_registers_only_synth_bass_targets(self):
        selectors = PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-synth-bass-latency"]
        expected_paths = {
            "make/effects.mk",
            "make/publish.mk",
            "scripts/checkpoint_line_selectors.py",
            "scripts/publish_checkpoint.py",
            "scripts/run_cmake.py",
            "src/effects/fractal_three_voice_synth.cpp",
        }
        self.assertEqual(set(selectors), expected_paths)
        self.assertTrue(
            {"+bench-fractal-three-voice-synth-bass:", "+fractal-synth-bass-latency-plan:"}
            .issubset(set(selectors["make/effects.mk"]) | set(selectors["make/publish.mk"]))
        )

    def test_run_cmake_selects_one_synth_benchmark_registration(self):
        from pathlib import Path

        path = "scripts/run_cmake.py"
        source = (Path(__file__).parent / "run_cmake.py").read_text(encoding="utf-8")
        expected_markers = (
            '                 "bench-fractal-three-voice-synth-bass",',
            '    elif action == "bench-fractal-three-voice-synth-bass":',
            "def bench_fractal_three_voice_synth_bass(cmake: str) -> None:",
        )
        for marker in expected_markers:
            matching_lines = [line for line in source.splitlines() if line == marker]
            self.assertEqual(matching_lines, [marker], marker)
        staged_selectors = STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fractal-synth-bass-latency"
        ]
        self.assertEqual(set(staged_selectors), {path})

        function_lines = [
            "+def bench_fractal_three_voice_synth_bass(cmake: str) -> None:",
            "+    configure(cmake)",
            '+    run([cmake, "--build", str(BUILD_DIR), "--target",',
            '+         "tabletfx_fractal_three_voice_synth_bass_latency_bench", "--parallel",',
            "+         str(min(4, os.cpu_count() or 1))])",
            '+    print(f"CPU: {cpu_name()}")',
            "+    executable = BUILD_DIR / (",
            '+        "tabletfx_fractal_three_voice_synth_bass_latency_bench.exe"',
            '+        if os.name == "nt"',
            '+        else "tabletfx_fractal_three_voice_synth_bass_latency_bench"',
            "+    )",
            "+    run([str(executable)])",
            "+",
            "+",
        ]
        worktree_diff = "\n".join(
            [
                "diff --git a/scripts/run_cmake.py b/scripts/run_cmake.py",
                "index 1234567..89abcde 100644",
                "--- a/scripts/run_cmake.py",
                "+++ b/scripts/run_cmake.py",
                "@@ -325,0 +339 @@ def main() -> None:",
                "+                 \"bench-fractal-three-voice-synth-bass\",",
                "@@ -325,0 +340 @@ unrelated parser WIP:",
                "+                 \"bench-fractal-three-voice-synth-bass\",",
                "@@ -481,0 +499,2 @@ def main() -> None:",
                '+    elif action == "bench-fractal-three-voice-synth-bass":',
                "+        bench_fractal_three_voice_synth_bass(cmake)",
                "@@ -481,0 +501,2 @@ unrelated dispatcher WIP:",
                '+    elif action == "bench-fractal-three-voice-synth-bass":',
                "+        bench_fractal_three_voice_synth_bass(cmake)",
                "@@ -615,0 +635,14 @@ def bench_fractal_three_voice_synth_mix(cmake: str) -> None:",
                *function_lines,
                "@@ -615,0 +650,3 @@ def bench_headrush_bbd_mode(cmake: str) -> None:",
                "+def bench_headrush_bbd_mode(cmake: str) -> None:",
                "+    configure(cmake)",
                "+    # Keep this neighboring HeadRush benchmark outside the Synth selector.",
            ]
        )

        staged_diff = worktree_diff.replace(
            "@@ -325,0 +339 @@", "@@ -325,0 +326,1 @@"
        ).replace(
            "@@ -325,0 +340 @@ unrelated parser WIP:",
            "@@ -325,0 +327,1 @@ unrelated parser WIP:",
        ).replace(
            "@@ -481,0 +499,2 @@", "@@ -481,0 +483,2 @@"
        ).replace(
            "@@ -481,0 +501,2 @@ unrelated dispatcher WIP:",
            "@@ -481,0 +485,2 @@ unrelated dispatcher WIP:",
        ).replace(
            "@@ -615,0 +635,14 @@", "@@ -615,0 +619,14 @@"
        ).replace(
            "@@ -615,0 +650,3 @@", "@@ -615,0 +633,3 @@"
        )

        cases = (
            (select_checkpoint_line_patch, worktree_diff),
            (select_checkpoint_line_patch, staged_diff),
            (select_staged_checkpoint_line_patch, staged_diff),
        )
        for selector, diff in cases:
            selected = selector("fractal-synth-bass-latency", path, diff)
            self.assertIsNotNone(selected)
            assert selected is not None
            self.assertEqual(selected.count(expected_markers[0]), 1)
            self.assertEqual(selected.count(expected_markers[1]), 1)
            self.assertEqual(selected.count(expected_markers[2]), 1)
            self.assertNotIn("headrush", selected.lower())
            self.assertNotIn("bbd", selected.lower())

        from checkpoint_line_selectors import select_exact_line_operations

        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fractal-synth-bass-latency"
        ][path]
        with self.assertRaises(ValueError):
            select_exact_line_operations(worktree_diff, (operations[0], operations[0]))
    def test_publisher_spans_exclude_adjacent_source_audit(self):
        selectors = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fractal-synth-bass-latency"
        ]["scripts/publish_checkpoint.py"]
        self.assertEqual(
            [operation["span"]["line_count"] for operation in selectors],
            [18, 36, 4],
        )
        blocks = [
            "diff --git a/scripts/publish_checkpoint.py b/scripts/publish_checkpoint.py",
            "index 0000000..1111111 100644",
            "--- a/scripts/publish_checkpoint.py",
            "+++ b/scripts/publish_checkpoint.py",
        ]
        selected_count = 0
        for index, operation in enumerate(selectors):
            span = operation["span"]
            count = span["line_count"]
            selected_count += count
            hunk_count = count + (1 if index == 1 else 0)
            blocks.append(f"@@ -{100 + index},0 +{101 + index},{hunk_count} @@ fixture")
            blocks.append(span["start"])
            blocks.extend(
                f"+fixture-{index}-{line}" for line in range(count - 1)
            )
            if index == 1:
                blocks.append("+FRACTAL_SOURCE_AUDIT_CHECKPOINT_PATHS = (")
        selected = select_checkpoint_line_patch(
            "fractal-synth-bass-latency",
            "scripts/publish_checkpoint.py",
            "\n".join(blocks) + "\n",
        )
        self.assertNotIn("FRACTAL_SOURCE_AUDIT_CHECKPOINT_PATHS", selected)
    # End of the Fractal Synth selector mapping regression block.
        selected_lines = [
            line for line in selected.splitlines()
            if line.startswith("+") and not line.startswith("+++")
        ]
        self.assertEqual(selected_count, len(selected_lines))


    def _assert_publish_plan_app_diff_is_limited_to_id129_repair_and_fuzz(self):
        import subprocess
        from pathlib import Path

        repo = Path(__file__).resolve().parents[1]
        plan = subprocess.run(
            ["python3", "scripts/publish_checkpoint.py", "plan", "--checkpoint", "muff-fuzz"],
            cwd=repo,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(plan.returncode, 0, plan.stdout + plan.stderr)
        output = plan.stdout + plan.stderr
        start = output.rfind("diff --git a/web/app.js b/web/app.js\n")
        self.assertGreaterEqual(start, 0, output[-2000:])
        end = output.find("\ndiff --git ", start + 1)
        app_patch = output[start:end if end >= 0 else None]
        changed = [
            line for line in app_patch.splitlines()
            if (line.startswith("+") and not line.startswith("+++"))
            or (line.startswith("-") and not line.startswith("---"))
        ]
        changed_text = "\n".join(changed)

        required = (
            '"Four-Line Feedback Reverb · project-authored"',
            '"Two-Stage Fuzz · project-authored"',
            "muffFuzz: [0.65, 0, 0.5, 0, 0.5]",
            "function updateMuffFuzz()",
            "async function runMuffFuzzBrowserSmokeTest(",
            "EFFECT_NAMES[130]?.startsWith(\"Two-Stage Fuzz · project-authored\")",
            'driveIds.join(",") !== "9,10,11,12,13,14,46,70,80,82,85,88,89,130"',
            'reverbIds.join(",") !== "28,29,30,31,57,58,77,79,119,120,126,129"',
            "parityEnabled[130] = false",
            'get("selftest") === "muff-fuzz"',
        )
        for signature in required:
            self.assertIn(signature, changed_text)

        allowed_fragments = (
            "Four-Line Feedback Reverb · project-authored",
            "Two-Stage Fuzz",
            "MuffFuzz",
            "muffFuzz",
            "muff-fuzz",
            "expectedEffectIds",
            "focusedEffectOnly",
            "EFFECT_NAMES.length",
            "effectRows.length",
            "effectRows[130]",
            "driveIds.join",
            "effectCount.value",
            "reverbIds.join",
            "The Reverb filter must include Room, Hall, Plate, Spring, Shimmer, Convolution, Celestial, Cloud Reverb",
            "The Reverb filter must include all existing Reverb processors and Four-Line Feedback Reverb",
            "parityEnabled[130]",
            "];",
        )
        in_fuzz_function = False
        for line in changed:
            content = line[1:]
            if content == "":
                continue
            lowered = content.lower()
            self.assertNotIn("tremolo", lowered, line)
            self.assertNotIn("looper", lowered, line)
            self.assertNotIn("phaseinvert", lowered, line)
            self.assertNotIn("phase-invert", lowered, line)
            self.assertFalse(
                "BrowserSmokeTest" in content and "runMuffFuzzBrowserSmokeTest" not in content,
                f"Unexpected adjacent browser smoke selected: {line}",
            )
            if (
                content.startswith("function updateMuffFuzz() {")
                or content.startswith("for (const control of muffFuzzControls) {")
                or content.startswith("async function runMuffFuzzBrowserSmokeTest(")
                or content.lstrip().startswith(
                    'if (new URLSearchParams(location.search).get("selftest") === "muff-fuzz") {'
                )
            ):
                in_fuzz_function = True
            if in_fuzz_function:
                if content.strip() == "}":
                    in_fuzz_function = False
                continue
            self.assertTrue(
                any(fragment in content for fragment in allowed_fragments),
                f"Unexpected selected web/app.js operation: {line}",
            )


class FenderPrismaticEvidenceSelectorTests(unittest.TestCase):
    def test_selects_only_reviewed_firmware_rows_and_plex_state_object(self):
        from checkpoint_line_selectors import (
            PARTIAL_CHECKPOINT_LINE_SELECTORS,
            select_checkpoint_line_patch,
        )

        expected_paths = {
            "FLAGSHIP_EFFECT_COMPARISON.md",
            "IMPLEMENTATION_CHECKLIST.md",
            "make/publish.mk",
            "research-state.json",
            "scripts/checkpoint_line_selectors.py",
            "scripts/publish_checkpoint.py",
            "scripts/publish_isolated_checkpoint.py",
            "scripts/test_checkpoint_line_selectors.py",
        }
        selectors = PARTIAL_CHECKPOINT_LINE_SELECTORS["fender-prismatic-evidence"]
        self.assertEqual(set(selectors), expected_paths)

        checklist_patch = select_checkpoint_line_patch(
            "fender-prismatic-evidence",
            "IMPLEMENTATION_CHECKLIST.md",
            "\n".join((
                "diff --git a/IMPLEMENTATION_CHECKLIST.md b/IMPLEMENTATION_CHECKLIST.md",
                "@@ -681,1 +681,1 @@",
                "-- [x] **Fender Tone Master Pro — Filter / Step Filter and Delay / Step Filter Delay.** Firmware v1.8.45; current v1.8.85.",
                "+- [x] **Fender Tone Master Pro — Filter / Step Filter and Delay / Step Filter Delay.** Firmware v1.8.45; current v1.8.87.",
                "@@ -700,1 +700,1 @@",
                "- unrelated historical text",
                "+ unrelated future text",
            )),
        )
        self.assertIn("current v1.8.85", checklist_patch)
        self.assertIn("current v1.8.87", checklist_patch)
        self.assertNotIn("unrelated", checklist_patch)

        flagship_patch = select_checkpoint_line_patch(
            "fender-prismatic-evidence",
            "FLAGSHIP_EFFECT_COMPARISON.md",
            "\n".join((
                "diff --git a/FLAGSHIP_EFFECT_COMPARISON.md b/FLAGSHIP_EFFECT_COMPARISON.md",
                "@@ -690,1 +690,1 @@",
                "-| [ ] | Delay / pitch / reverb | Tone Master Pro v1.8.45 Prismatic Delay, Cirrostratus Synthverb, and Spectral Reverb; current listed firmware v1.8.85 | ...",
                "+| [ ] | Delay / pitch / reverb | Tone Master Pro v1.8.45 Prismatic Delay, Cirrostratus Synthverb, and Spectral Reverb; current listed firmware v1.8.87 (2026-11-23) | ...",
                "@@ -700,1 +700,1 @@",
                "- unrelated historical row",
                "+ unrelated future row",
            )),
        )
        self.assertIn("current listed firmware v1.8.85", flagship_patch)
        self.assertIn("current listed firmware v1.8.87", flagship_patch)
        self.assertNotIn("unrelated", flagship_patch)

        state_patch = select_checkpoint_line_patch(
            "fender-prismatic-evidence",
            "research-state.json",
            "\n".join((
                "diff --git a/research-state.json b/research-state.json",
                "@@ -3 +3 @@",
                '-  "updated": "2026-11-30",',
                '+  "updated": "2026-12-05",',
                "@@ -48,0 +49,34 @@",
                '+    {',
                '+      "name": "Fractal FM9-family Plex Delay MUTE FX IN bypass",',
                '+      "date": "2026-12-05",',
                '+    },',
                "@@ -100,0 +135,3 @@",
                '+    {',
                '+      "name": "unrelated later checkpoint",',
                '+    },',
                "@@ -200,0 +238,3 @@",
                '+    {',
                '+      "name": "another unrelated checkpoint",',
                '+    },',
                '   "continuation_cursor": {',
            )),
        )
        self.assertIn('"updated": "2026-12-05"', state_patch)
        self.assertIn("Fractal FM9-family Plex Delay MUTE FX IN bypass", state_patch)
        self.assertNotIn("unrelated", state_patch)
        self.assertEqual(state_patch.count("+    {"), 1)


class StudioDelayModulationSelectorTests(unittest.TestCase):
    def test_mapping_is_exact_and_excludes_unrelated_sidechain_hunks(self):
        expected_paths = {
            "EFFECTS_MATRIX.md",
            "FLAGSHIP_EFFECT_COMPARISON.md",
            "IMPLEMENTATION_CHECKLIST.md",
            "LATENCY_AND_QUALITY.md",
            "include/tabletfx/effects/studio_pan_delay.hpp",
            "research-state.json",
            "src/effects/studio_pan_delay.cpp",
            "tests/test_studio_pan_delay.cpp",
            "web/app.js",
        }
        selectors = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fender-studio-delay-modulation"
        ]
        self.assertEqual(set(selectors), expected_paths)
        state_spans = selectors["research-state.json"]
        self.assertEqual(len(state_spans), 3)
        self.assertEqual(
            [operation["span"]["hunk_context"] for operation in state_spans],
            ["@@ -3463", "@@ -3465", "@@ -3468"],
        )
        app_spans = selectors["web/app.js"]
        self.assertTrue(all("span" in operation for operation in app_spans))
        self.assertFalse(
            any("sidechain" in str(operation).lower() for operation in app_spans)
        )

        blocks = [
            "diff --git a/web/app.js b/web/app.js",
            "index 1234567..7654321 100644",
            "--- a/web/app.js",
            "+++ b/web/app.js",
        ]
        expected_operations = 0
        for index, span_operation in enumerate(app_spans):
            span = span_operation["span"]
            old_start = 100 + index
            start = span.get("start", span.get("start_prefix"))
            count = span["line_count"]
            old_count = 1 if start.startswith("-") else 0
            new_count = count - old_count
            blocks.append(
                f"@@ -{old_start},{old_count} +{old_start + 1},{new_count} @@ fixture"
            )
            blocks.append(start)
            blocks.extend(
                f"+studio-fixture-{old_start}-{index}"
                for index in range(count - 1)
            )
            expected_operations += count
        blocks.extend([
            "@@ -99999,0 +100000,1 @@ unrelated Sidechain guard",
            "+const sidechainOnly = true;",
        ])
        selected = select_checkpoint_line_patch(
            "fender-studio-delay-modulation",
            "web/app.js",
            "\n".join(blocks) + "\n",
        )
        selected_operations = [
            line for line in selected.splitlines()
            if (line.startswith("+") and not line.startswith("+++"))
            or (line.startswith("-") and not line.startswith("---"))
        ]
        self.assertEqual(len(selected_operations), expected_operations)
        self.assertNotIn("sidechain", selected.lower())

    def test_browser_selector_targets_only_the_current_studio_followup(self):
        selectors = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fender-studio-delay-modulation"
        ]
        app_operations = selectors["web/app.js"]
        self.assertEqual(len(app_operations), 2)
        self.assertEqual(
            [operation["span"]["start_prefix"] for operation in app_operations],
            [
                '-                     DEFAULT_PARAMETERS.studioPanDelay.join(",") !==',
                '+       if (new URLSearchParams(location.search).get("selftest") === "studio-pan-delay") {',
            ],
        )
        self.assertEqual(
            app_operations[1]["span"]["line_count"],
            2,
        )
        self.assertFalse(
            {"src/web/wasm_chain.cpp", "web/audio-worklet.js", "web/index.html"}
            & set(selectors)
        )


class FractalPlexVerbSelectorTests(unittest.TestCase):
    def test_web_editor_selector_excludes_adjacent_unrelated_changes(self):
        selector = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fractal-plex-verb"
        ]["web/app.js"][2]
        diff = """diff --git a/web/app.js b/web/app.js
index 1234567..7654321 100644
--- a/web/app.js
+++ b/web/app.js
@@ -10,0 +11,15 @@ for (const control of fastHardGateControls) {
+function updatePlexVerb() {
+  const values = [Number(plexVerbSize.value), Number(plexVerbDecay.value),
+    Number(plexVerbMix.value)];
+  DEFAULT_PARAMETERS.plexVerb = values;
+  plexVerbSizeValue.value = Number(plexVerbSize.value).toFixed(2);
+  plexVerbDecayValue.value = `${Number(plexVerbDecay.value).toFixed(1)} s`;
+  plexVerbMixValue.value = `${plexVerbMix.value}%`;
+  if (workletNode) workletNode.port.postMessage({ type: "plex-verb", value: values });
+}
+
+for (const control of plexVerbControls) {
+  control.addEventListener("input", updatePlexVerb);
+  control.addEventListener("change", updatePlexVerb);
+}
+
@@ -900,0 +916,1 @@ unrelated preset editor
+const unrelatedControl = true;
"""
        selected = select_exact_line_operations(diff, (selector,))
        self.assertIn("+function updatePlexVerb() {", selected)
        self.assertEqual(
            len([
                line for line in selected.splitlines()
                if line.startswith("+") and not line.startswith("+++")
            ]),
            15,
        )
        self.assertNotIn("unrelatedControl", selected)


    def test_xr1_cabinet_ir_selector_scopes_processor_changes(self):
        selectors = PARTIAL_CHECKPOINT_LINE_SELECTORS["xr1-cabinet-ir"]
        diff = """diff --git a/CMakeLists.txt b/CMakeLists.txt
index 1234567..7654321 100644
--- a/CMakeLists.txt
+++ b/CMakeLists.txt
@@ -229,0 +232,4 @@ target_link_libraries(tabletfx_plex_verb_bench PRIVATE tabletfx_core)
+add_executable(tabletfx_cabinet_ir_filter_bench
+    apps/cabinet_ir_filter_bench.cpp)
+target_link_libraries(tabletfx_cabinet_ir_filter_bench PRIVATE tabletfx_core)
+unrelatedFutureGuard = true
"""
        selected = select_exact_line_operations(diff, selectors["CMakeLists.txt"])
        self.assertIn("tabletfx_cabinet_ir_filter_bench", selected)
        self.assertNotIn("unrelatedFutureGuard", selected)
        matrix = selectors["EFFECTS_MATRIX.md"][0]["replace"]
        matrix_diff = (
            "diff --git a/EFFECTS_MATRIX.md b/EFFECTS_MATRIX.md\n"
            "--- a/EFFECTS_MATRIX.md\n+++ b/EFFECTS_MATRIX.md\n"
            "@@ -187,2 +196,2 @@ The current categorized browser picker has 116 entries, including Stereo Filter\n"
            + matrix["before"] + "\n" + matrix["current"] + "\n"
        )
        selected_matrix = select_exact_line_operations(
            matrix_diff, selectors["EFFECTS_MATRIX.md"],
        )
        self.assertIn("HPF Off / 80 Hz", selected_matrix)
        state_selectors = selectors["research-state.json"]
        self.assertTrue(any(
            operation.get("span", {}).get("hunk_header") == "@@ -51,0 +48,65 @@"
            for operation in state_selectors
            if isinstance(operation, dict)
        ))


class GlooperCheckpointSelectorTests(unittest.TestCase):
    def test_glooper_time_wasm_selector_excludes_adjacent_effect_changes(self):
        from checkpoint_line_selectors import (
            PARTIAL_CHECKPOINT_LINE_SELECTORS,
            select_exact_line_operations,
        )

        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "glooper-time"
        ]["src/web/wasm_chain.cpp"]
        diff_lines = [
            "diff --git a/src/web/wasm_chain.cpp b/src/web/wasm_chain.cpp",
            "--- a/src/web/wasm_chain.cpp",
            "+++ b/src/web/wasm_chain.cpp",
            "@@ -1,0 +1,4 @@ unrelated effect setter",
            "+            glooper_->set_time_seconds(lane, values[10U + lane]);",
            "+            unrelated_effect_->set_mix(values[0]);",
            "@@ -10,1 +11,2 @@ Glooper parameter storage",
            "-    std::array<float, 10> glooper_parameters_{",
            "+    std::array<float, 12> glooper_parameters_{",
            "+    std::array<float, 8> unrelated_parameters_{",
            "@@ -20,1 +22,2 @@ Glooper exported setter",
            "-    float lane1_frozen, float lane1_overdub) noexcept {",
            "+    float lane1_frozen, float lane1_overdub,",
            "+    float lane0_time_seconds, float lane1_time_seconds) noexcept {",
            "@@ -30,1 +33,2 @@ Glooper setter values",
            "-            lane1_frozen, lane1_overdub};",
            "+            lane1_frozen, lane1_overdub,",
            "+            lane0_time_seconds, lane1_time_seconds};",
            "+            unrelated_effect_->set_mix(values[1]);",
        ]
        selected = select_exact_line_operations(
            "\n".join(diff_lines) + "\n", operations,
        )
        self.assertIn("set_time_seconds(lane, values[10U + lane])", selected)
        self.assertIn("std::array<float, 12> glooper_parameters_", selected)
        self.assertIn("lane0_time_seconds, float lane1_time_seconds", selected)
        self.assertNotIn("unrelated_effect_", selected)
        self.assertNotIn("unrelated_parameters_", selected)

    def test_cmake_registration_excludes_neighboring_effect_targets(self):
        from checkpoint_line_selectors import (
            PARTIAL_CHECKPOINT_LINE_SELECTORS,
            select_exact_line_operations,
        )

        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS["glooper"]["CMakeLists.txt"]
        diff_lines = [
            "diff --git a/CMakeLists.txt b/CMakeLists.txt",
            "--- a/CMakeLists.txt",
            "+++ b/CMakeLists.txt",
            "@@ -1,0 +1,7 @@ add_library(tabletfx_core",
            *operations,
            "+add_executable(tabletfx_unrelated_bench apps/unrelated_bench.cpp)",
        ]
        selected = select_exact_line_operations("\n".join(diff_lines) + "\n", operations)
        self.assertIn("src/effects/glooper.cpp", selected)
        self.assertIn("tabletfx_glooper_tests", selected)
        self.assertNotIn("tabletfx_unrelated_bench", selected)

    def test_wasm_state_span_excludes_neighboring_effect_state(self):
        from checkpoint_line_selectors import (
            PARTIAL_CHECKPOINT_LINE_SELECTORS,
            select_exact_line_operations,
        )

        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS["glooper"]["src/web/wasm_chain.cpp"]
        state_span = next(
            operation["span"]
            for operation in operations
            if isinstance(operation, dict)
            and operation.get("span", {}).get("start")
            == "+    std::unique_ptr<tabletfx::effects::Glooper> glooper_;"
        )
        diff_lines = [
            "diff --git a/src/web/wasm_chain.cpp b/src/web/wasm_chain.cpp",
            "--- a/src/web/wasm_chain.cpp",
            "+++ b/src/web/wasm_chain.cpp",
            state_span["hunk_context"],
            "+    bool unrelated_effect_enabled_ = false;",
            "+    std::unique_ptr<tabletfx::effects::Glooper> glooper_;",
            "+    bool glooper_enabled_ = false;",
            "+    std::array<float, 10> glooper_parameters_{",
            "+        1.0F, 0.5F, 0.0F, 0.0F, 0.0F,",
            "+        1.0F, 0.5F, 0.0F, 0.0F, 0.0F};",
        ]
        selected = select_exact_line_operations(
            "\n".join(diff_lines) + "\n",
            (next(operation for operation in operations if isinstance(operation, dict)
                 and operation.get("span") == state_span),),
        )
        self.assertIn("glooper_parameters_", selected)
        self.assertNotIn("unrelated_effect_enabled_", selected)

    def test_app_controls_span_excludes_neighboring_effect_controls(self):
        from checkpoint_line_selectors import (
            PARTIAL_CHECKPOINT_LINE_SELECTORS,
            select_exact_line_operations,
        )

        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS["glooper"]["web/app.js"]
        controls_span = next(
            operation["span"]
            for operation in operations
            if isinstance(operation, dict)
            and operation.get("span", {}).get("start")
            == "+const glooperLaneControls = [0, 1].map((lane) => ({"
        )
        diff_lines = [
            "diff --git a/web/app.js b/web/app.js",
            "--- a/web/app.js",
            "+++ b/web/app.js",
            controls_span["hunk_context"],
            "+const glooperLaneControls = [0, 1].map((lane) => ({",
            "+  rate: document.querySelector(`#glooper-lane-${lane}-rate`),",
            "+  level: document.querySelector(`#glooper-lane-${lane}-level`),",
            "+  reverse: document.querySelector(`#glooper-lane-${lane}-reverse`),",
            "+  frozen: document.querySelector(`#glooper-lane-${lane}-frozen`),",
            "+  overdub: document.querySelector(`#glooper-lane-${lane}-overdub`),",
            "+  status: document.querySelector(`#glooper-lane-${lane}-status`),",
            "+  rateValue: document.querySelector(`#glooper-lane-${lane}-rate-value`),",
            "+  levelValue: document.querySelector(`#glooper-lane-${lane}-level-value`),",
            "+}));",
            "@@ -9000,0 +9000,1 @@ unrelated control insertion",
            "+const unrelatedEffectControls = [];",
        ]
        selected = select_exact_line_operations(
            "\n".join(diff_lines) + "\n",
            (next(operation for operation in operations if isinstance(operation, dict)
                 and operation.get("span") == controls_span),),
        )
        self.assertIn("glooperLaneControls", selected)
        self.assertNotIn("unrelatedEffectControls", selected)

    def test_flagship_comparison_span_selects_current_glooper_row_only(self):
        from checkpoint_line_selectors import (
            PARTIAL_CHECKPOINT_LINE_SELECTORS,
            select_exact_line_operations,
        )

        selector = PARTIAL_CHECKPOINT_LINE_SELECTORS["glooper"]["FLAGSHIP_EFFECT_COMPARISON.md"][0]
        current_row = (
            "+| Looper / performance | — | [~] Glooper was introduced in v1.4.71; Fender's feature article "
            "describes multiple loops at different speeds that can be adjusted, pitch-shifted, frozen, and reversed. "
            "The current official Model Guide-H PDF is linked but its body could not be inspected. Rev-E mirror claims "
            "are qualified. Project Capture Time 0.25–2.00 s. | other table cells |"
        )
        neighbor_row = "+| Neighbor category | unrelatedGlooperRow |"
        diff_lines = [
            "diff --git a/FLAGSHIP_EFFECT_COMPARISON.md b/FLAGSHIP_EFFECT_COMPARISON.md",
            "--- a/FLAGSHIP_EFFECT_COMPARISON.md",
            "+++ b/FLAGSHIP_EFFECT_COMPARISON.md",
            "@@ -100,0 +101,2 @@ comparison table",
            current_row,
            neighbor_row,
        ]
        selected = select_exact_line_operations("\n".join(diff_lines) + "\n", (selector,))
        self.assertIn("Capture Time 0.25–2.00 s", selected)
        self.assertNotIn("unrelatedGlooperRow", selected)





class FractalChromaticPitchSelectorTests(unittest.TestCase):
    def test_worklet_selector_keeps_only_chromatic_pitch_defaults(self):
        from checkpoint_line_selectors import select_checkpoint_line_patch

        diff = "\n".join((
            "diff --git a/web/audio-worklet.js b/web/audio-worklet.js",
            "index 1111111..2222222 100644",
            "--- a/web/audio-worklet.js",
            "+++ b/web/audio-worklet.js",
            "@@ -36 +36 @@ EFFECTS.push(\"mutant-filter\");",
            "-EFFECTS.push(\"fractal-chromatic-harmonizer\");",
            "+EFFECTS.push(\"fractal-chromatic-pitch\");",
            "@@ -1315,2 +1319,2 @@ class TabletFxProcessor extends AudioWorkletProcessor {",
            "-  configureFractalChromaticHarmonizer(values) {",
            "+  configureFractalChromaticPitch(values) {",
            "-    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 24) {",
            "+    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 40) {",
            "@@ -1322 +1326 @@ class TabletFxProcessor extends AudioWorkletProcessor {",
            "-    this.module._tf_chain_set_fractal_chromatic_harmonizer(",
            "+    this.module._tf_chain_set_fractal_chromatic_pitch(",
            "@@ -1325,0 +1330,10 @@ class TabletFxProcessor extends AudioWorkletProcessor {",
            '+    const index = EFFECTS.indexOf("fractal-chromatic-pitch");',
            "+    const effectMemoryBytes = this.module._tf_chain_effect_memory_bytes(",
            "+      this.chain, index,",
            "+    );",
            "+    this.port.postMessage({",
            '+      type: "effect-memory",',
            "+      index,",
            "+      effectMemoryBytes,",
            "+      memoryBytes: this.module._tf_chain_memory_bytes(this.chain),",
            "+    });",
            "@@ -1550 +1596 @@ class TabletFxProcessor extends AudioWorkletProcessor {",
            "+                   index === EFFECTS.indexOf(\"fractal-chromatic-pitch\") ||",
            "@@ -649,6 +664,8 @@ class TabletFxProcessor extends AudioWorkletProcessor {",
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
            "@@ -2065,2 +2118,2 @@ class TabletFxProcessor extends AudioWorkletProcessor {",
            '-    } else if (message.type === "fractal-chromatic-harmonizer" && this.ready) {',
            '+    } else if (message.type === "fractal-chromatic-pitch" && this.ready) {',
            "+      this.configureFractalChromaticPitch(message.value);",
        )) + "\n"
        selected = select_checkpoint_line_patch(
            "fractal-chromatic-pitch", "web/audio-worklet.js", diff,
        )

        self.assertIsNotNone(selected)
        self.assertIn('parameters.fractalChromaticPitch || [', selected)
        self.assertIn('1, 0, 0.35, 0, 0.5, 120, 0, 0,', selected)
        self.assertNotIn("fractal-custom-shifter", selected)

    def test_research_state_span_selects_only_the_qcd_record(self):
        from checkpoint_line_selectors import (
            PARTIAL_CHECKPOINT_LINE_SELECTORS,
            select_checkpoint_line_patch,
        )

        diff = "\n".join((
            "diff --git a/research-state.json b/research-state.json",
            "--- a/research-state.json",
            "+++ b/research-state.json",
            "@@ -100,0 +101,13 @@",
            '+      "name": "PortaBox 424",',
            '+    },',
            '+    {',
            '+      "name": "Fractal FM9 Mark II Turbo — Chromatic Pitch",',
            '+      "picker_index": 112,',
            '+      "remaining": [',
            '+        "firmware check"',
            '+      ]',
            '+    },',
            '+    {',
            '+      "name": "Fractal FM9 Mark II Turbo — Custom Shifter",',
            '+    },',
        ))
        selected = select_checkpoint_line_patch(
            "fractal-chromatic-pitch", "research-state.json", diff,
        )
        self.assertIn('"Fractal FM9 Mark II Turbo — Chromatic Pitch"', selected)
        self.assertIn('"picker_index": 112', selected)
        self.assertNotIn('"PortaBox 424"', selected)
        self.assertNotIn('"Fractal FM9 Mark II Turbo — Custom Shifter"', selected)
        paths = PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-chromatic-pitch"]
        self.assertEqual(set(paths), {
            "apps/offline_render.cpp",
            "brand/FRACTAL.md",
            "web/app.js",
            "web/audio-worklet.js",
            "LATENCY_AND_QUALITY.md",
            "IMPLEMENTATION_CHECKLIST.md",
            "CMakeLists.txt",
            "include/tabletfx/effects.hpp",
            "make/effects.mk",
            "make/publish.mk",
            "research-state.json",
            "scripts/checkpoint_line_selectors.py",
            "scripts/publish_checkpoint.py",
            "scripts/run_cmake.py",
            "scripts/test_offline_cli.py",
            "scripts/test_checkpoint_line_selectors.py",
        })
        self.assertNotIn("FLAGSHIP_EFFECT_COMPARISON.md", paths)
        self.assertIn("IMPLEMENTATION_CHECKLIST.md", paths)

    def test_checklist_selector_keeps_only_the_fractal_completion(self):
        from checkpoint_line_selectors import (
            PARTIAL_CHECKPOINT_LINE_SELECTORS,
            select_checkpoint_line_patch,
        )

        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fractal-chromatic-pitch"
        ]["IMPLEMENTATION_CHECKLIST.md"]
        marker = operations[0]["span"]["start"]
        diff = "\n".join((
            "diff --git a/IMPLEMENTATION_CHECKLIST.md b/IMPLEMENTATION_CHECKLIST.md",
            "--- a/IMPLEMENTATION_CHECKLIST.md",
            "+++ b/IMPLEMENTATION_CHECKLIST.md",
            "@@ -1309,0 +1331,3 @@",
            "+- [x] **Unrelated model completion:** keep out of this checkpoint.",
            marker,
            "+- [x] **Another unrelated model:** keep out of this checkpoint.",
        )) + "\n"
        selected = select_checkpoint_line_patch(
            "fractal-chromatic-pitch", "IMPLEMENTATION_CHECKLIST.md", diff,
        )

        self.assertIn(marker, selected)
        self.assertNotIn("Unrelated model completion", selected)
        self.assertNotIn("Another unrelated model", selected)

    def _legacy_selector_registration_exact_lines_ignore_neighbor_deletions(self):
        diff = '''diff --git a/scripts/checkpoint_line_selectors.py b/scripts/checkpoint_line_selectors.py
index 74e07fe..b3bad82 100644
--- a/scripts/checkpoint_line_selectors.py
+++ b/scripts/checkpoint_line_selectors.py
@@ -2685,9 +2985 @@ def select_checkpoint_line_patch(
-def select_staged_checkpoint_line_patch(
-    checkpoint: str, path: str, diff: str,
-) -> str | None:
-    """Validate a staged exact-line patch, using staged-specific hunks if needed."""
-    operations = STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS.get(checkpoint, {}).get(path)
-    if operations is None:
-        return select_checkpoint_line_patch(checkpoint, path, diff)
-    return select_exact_line_operations(diff, operations)
+PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-chromatic-pitch"] = {
@@ -2723 +3017,5 @@ PARTIAL_CHECKPOINT_LINE_SELECTORS["porta-box424-effect"] = {
-        {"span": {"start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["porta-box424-effect"] = {', "end": "+}", "end_after_start": True}},
+        {"span": {
+            "start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-chromatic-pitch"] = {',
+            "end": "+}",
+            "end_after_start": True,
+        }},
'''
        selected = select_checkpoint_line_patch(
            "fractal-chromatic-pitch",
            "scripts/checkpoint_line_selectors.py",
            diff,
        )
        self.assertIn(
            '+PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-chromatic-pitch"] = {',
            selected,
        )
        self.assertIn(
            """-        {\"span\": {\"start\": '+PARTIAL_CHECKPOINT_LINE_SELECTORS[\"porta-box424-effect\"] = {', \"end\": \"+}\", \"end_after_start\": True}},""",
            selected,
        )
        self.assertIn('+            "end_after_start": True,', selected)
        self.assertNotIn("-def select_staged_checkpoint_line_patch(", selected)

    def test_selector_registration_span_excludes_neighbor_blocks(self):
        diff = '''diff --git a/scripts/checkpoint_line_selectors.py b/scripts/checkpoint_line_selectors.py
index 74e07fe..07fcef8 100644
--- a/scripts/checkpoint_line_selectors.py
+++ b/scripts/checkpoint_line_selectors.py
@@ -2705,0 +2706,9 @@ PARTIAL_CHECKPOINT_LINE_SELECTORS["porta-box424-effect"] = {
+PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-chromatic-pitch"] = {
+    "scripts/checkpoint_line_selectors.py": (
+        {
+            "span": {
+                "start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-chromatic-pitch"] = {',
+                "end": "+}",
+                "end_after_start": True,
+            }
+        },
+}
+PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-custom-shifter"] = {
+}
'''
        selected = select_checkpoint_line_patch(
            "fractal-chromatic-pitch",
            "scripts/checkpoint_line_selectors.py",
            diff,
        )
        self.assertIn(
            '+PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-chromatic-pitch"] = {',
            selected,
        )
        self.assertIn('"scripts/checkpoint_line_selectors.py"', selected)
        self.assertIn('"end_after_start": True', selected)
        self.assertNotIn("fractal-custom-shifter", selected)
        self.assertNotIn("-def select_staged_checkpoint_line_patch(", selected)

    def _legacy_selector_registration_span_is_bounded_to_fractal_map(self):
        from checkpoint_line_selectors import select_checkpoint_line_patch

        diff = "\n".join((
            "diff --git a/scripts/checkpoint_line_selectors.py b/scripts/checkpoint_line_selectors.py",
            "--- a/scripts/checkpoint_line_selectors.py",
            "+++ b/scripts/checkpoint_line_selectors.py",
            "@@ -1,0 +1,5 @@",
            '+PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-chromatic-pitch"] = {',
            '+    "CMakeLists.txt": (),',
            "+}",
            '+PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-custom-shifter"] = {',
            "+}",
        ))
        selected = select_checkpoint_line_patch(
            "fractal-chromatic-pitch", "scripts/checkpoint_line_selectors.py", diff,
        )
        self.assertIn('PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-chromatic-pitch"]', selected)
        self.assertIn('"CMakeLists.txt"', selected)
        self.assertNotIn("fractal-custom-shifter", selected)

    def test_selector_test_class_span_excludes_trailing_blank_and_neighbor(self):
        from checkpoint_line_selectors import select_checkpoint_line_patch

        diff = "\n".join((
            "diff --git a/scripts/test_checkpoint_line_selectors.py b/scripts/test_checkpoint_line_selectors.py",
            "--- a/scripts/test_checkpoint_line_selectors.py",
            "+++ b/scripts/test_checkpoint_line_selectors.py",
            "@@ -1,0 +2,5 @@",
            "+class FractalChromaticPitchSelectorTests(unittest.TestCase):",
            "+    def test_scope(self):",
            '+        self.assertIn("IMPLEMENTATION_CHECKLIST.md", paths)',
            '+        self.assertNotIn("fractal-flanger-auto-depth", selected)',
            "+",
            "+class FractalLadderFilterSelectorTests(unittest.TestCase):",
        ))
        selected = select_checkpoint_line_patch(
            "fractal-chromatic-pitch", "scripts/test_checkpoint_line_selectors.py", diff,
        )
        self.assertNotIn("FractalLadderFilterSelectorTests", selected)
        self.assertNotIn("\n+\n", selected)

    def test_make_effects_effect_targets_are_in_checkpoint(self):
        from checkpoint_line_selectors import PARTIAL_CHECKPOINT_LINE_SELECTORS
        from publish_checkpoint import FRACTAL_CHROMATIC_PITCH_CHECKPOINT_PATHS

        self.assertIn("make/effects.mk", FRACTAL_CHROMATIC_PITCH_CHECKPOINT_PATHS)
        self.assertIn(
            "make/effects.mk",
            PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-chromatic-pitch"],
        )

    def _legacy_effects_make_span_excludes_neighbor_targets(self):
        from checkpoint_line_selectors import select_checkpoint_line_patch

        diff = "\n".join((
            "diff --git a/make/effects.mk b/make/effects.mk",
            "--- a/make/effects.mk",
            "+++ b/make/effects.mk",
            "@@ -318,1 +318,16 @@",
            "+.PHONY: test-fractal-chromatic-pitch web-test-fractal-chromatic-pitch web-smoke-fractal-chromatic-pitch bench-fractal-chromatic-pitch",
            "+test-fractal-chromatic-pitch:",
            "+\t$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_fractal_chromatic_pitch_tests --test-filter tabletfx_fractal_chromatic_pitch_tests --verbose",
            "+",
            "+web-test-fractal-chromatic-pitch: test-fractal-chromatic-pitch web-build",
            "+\t$(PYTHON) scripts/web.py test-fractal-chromatic-pitch",
            "+",
            "+web-smoke-fractal-chromatic-pitch: web-build",
            "+\t$(PYTHON) scripts/web.py test-fractal-chromatic-pitch",
            "+",
            "+bench-fractal-chromatic-pitch:",
            "+\t$(PYTHON) scripts/run_cmake.py bench-fractal-chromatic-pitch",
            "+.PHONY: bench-tesselator-delay",
            "+bench-tesselator-delay:",
        ))
        selected = select_checkpoint_line_patch(
            "fractal-chromatic-pitch", "make/effects.mk", diff,
        )
        self.assertEqual(
            sum(line.startswith("+") and not line.startswith("+++")
                for line in selected.splitlines()),
            12,
        )
        self.assertNotIn("bench-tesselator-delay", selected)

    def test_run_cmake_selector_keeps_only_pitch_dispatch_and_bench(self):
        from checkpoint_line_selectors import select_checkpoint_line_patch

        diff = "\n".join((
            "diff --git a/scripts/run_cmake.py b/scripts/run_cmake.py",
            "--- a/scripts/run_cmake.py",
            "+++ b/scripts/run_cmake.py",
            "@@ -10,1 +10,2 @@",
            '+              "bench-fractal-chromatic-pitch",',
            '+              "bench-tesselator-delay",',
            "@@ -20,1 +21,3 @@",
            '+    elif action == "bench-fractal-chromatic-pitch":',
            "+        bench_fractal_chromatic_pitch(cmake)",
            '+    elif action == "bench-tesselator-delay":',
            "@@ -30,1 +34,6 @@",
            "+def bench_fractal_chromatic_pitch(cmake: str) -> None:",
            "+    build(cmake)",
            '+    print(f"CPU: {cpu_name()}")',
            "+    executable = BUILD_DIR / \"tabletfx_fractal_chromatic_pitch_bench\"",
            "+    run([str(executable)])",
        ))
        selected = select_checkpoint_line_patch(
            "fractal-chromatic-pitch", "scripts/run_cmake.py", diff,
        )
        self.assertIn("bench_fractal_chromatic_pitch", selected)
        self.assertNotIn("bench-tesselator-delay", selected)

    def test_offline_renderer_selector_keeps_only_chromatic_pitch_lines(self):
        from checkpoint_line_selectors import (
            PARTIAL_CHECKPOINT_LINE_SELECTORS,
            select_checkpoint_line_patch,
        )

        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fractal-chromatic-pitch"
        ]["apps/offline_render.cpp"]
        diff = "\n".join((
            "diff --git a/apps/offline_render.cpp b/apps/offline_render.cpp",
            "--- a/apps/offline_render.cpp",
            "+++ b/apps/offline_render.cpp",
            "@@ -1,0 +2,40 @@",
            "+    parameters.multiband_crossover = true;",
            *operations,
        )) + "\n"
        selected = select_checkpoint_line_patch(
            "fractal-chromatic-pitch", "apps/offline_render.cpp", diff,
        )

        self.assertIn("--fractal-chromatic-pitch-mode", selected)
        self.assertIn("FractalChromaticPitch", selected)
        self.assertNotIn("multiband_crossover", selected)

    def test_brand_selector_excludes_adjacent_fractal_records(self):
        from checkpoint_line_selectors import (
            PARTIAL_CHECKPOINT_LINE_SELECTORS,
            select_checkpoint_line_patch,
        )

        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fractal-chromatic-pitch"
        ]["brand/FRACTAL.md"]
        diff = "\n".join((
            "diff --git a/brand/FRACTAL.md b/brand/FRACTAL.md",
            "--- a/brand/FRACTAL.md",
            "+++ b/brand/FRACTAL.md",
            "@@ -61,6 +61,9 @@",
            *operations,
            "+## FM9 Mark II Turbo — Crystal Echoes source audit",
            "+Unrelated following brand record.",
        )) + "\n"
        selected = select_checkpoint_line_patch(
            "fractal-chromatic-pitch", "brand/FRACTAL.md", diff,
        )

        self.assertIn("Dual mode's cross-coupled", selected)
        self.assertNotIn("Crystal Echoes", selected)
        self.assertNotIn("Plex Detune", selected)

    def test_offline_cli_selector_excludes_convolution_edits(self):
        from checkpoint_line_selectors import (
            PARTIAL_CHECKPOINT_LINE_SELECTORS,
            select_checkpoint_line_patch,
        )

        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fractal-chromatic-pitch"
        ]["scripts/test_offline_cli.py"]
        span = operations[0]["span"]
        additions = [span["start"]]
        additions.extend(
            f"+    # chromatic regression body {index}"
            for index in range(span["line_count"] - 1)
        )
        diff = "\n".join((
            "diff --git a/scripts/test_offline_cli.py b/scripts/test_offline_cli.py",
            "--- a/scripts/test_offline_cli.py",
            "+++ b/scripts/test_offline_cli.py",
            "@@ -120,0 +121,90 @@",
            "+        raise AssertionError(\"unrelated convolution edit\")",
            *additions,
            operations[1],
        )) + "\n"
        selected = select_checkpoint_line_patch(
            "fractal-chromatic-pitch", "scripts/test_offline_cli.py", diff,
        )

        self.assertIn("check_fractal_chromatic_pitch", selected)
        self.assertNotIn("unrelated convolution", selected)

    def test_make_publish_selector_keeps_isolated_fractal_wrapper_targets(self):
        from checkpoint_line_selectors import (
            PARTIAL_CHECKPOINT_LINE_SELECTORS,
            select_checkpoint_line_patch,
        )

        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fractal-chromatic-pitch"
        ]["make/publish.mk"]
        diff = "\n".join((
            "diff --git a/make/publish.mk b/make/publish.mk",
            "--- a/make/publish.mk",
            "+++ b/make/publish.mk",
            "@@ -200,0 +201,12 @@",
            operations[0],
            operations[1]["span"]["start"],
            "+test-fractal-chromatic-pitch-selector:",
            "+\t$(PYTHON) scripts/test_checkpoint_line_selectors.py FractalChromaticPitchSelectorTests",
            "+\t$(PYTHON) scripts/test_fractal_chromatic_pitch_publish_guard.py",
            operations[2]["span"]["start"],
            "+isolated-fractal-chromatic-pitch-plan:",
            "+\t$(PYTHON) scripts/publish_fractal_chromatic_pitch_checkpoint.py plan",
            "+isolated-fractal-chromatic-pitch-publish:",
            "+\t$(PYTHON) scripts/publish_fractal_chromatic_pitch_checkpoint.py publish",
            "+isolated-fractal-flanger-auto-depth-plan:",
            "+\t$(PYTHON) scripts/publish_isolated_checkpoint.py plan fractal-flanger-auto-depth",
        )) + "\n"
        selected = select_checkpoint_line_patch(
            "fractal-chromatic-pitch", "make/publish.mk", diff,
        )

        self.assertIn("publish_fractal_chromatic_pitch_checkpoint.py plan", selected)
        self.assertIn("publish_fractal_chromatic_pitch_checkpoint.py publish", selected)
        self.assertNotIn("fractal-flanger-auto-depth", selected)


class FractalLadderFilterSelectorTests(unittest.TestCase):
    def test_web_app_selector_excludes_adjacent_glooper_changes(self):
        from checkpoint_line_selectors import select_exact_line_operations
        from publish_checkpoint import PARTIAL_CHECKPOINT_LINE_SELECTORS

        app_selectors = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fractal-ladder-filter-effect"
        ]["web/app.js"]
        guard_selector = next(
            operation
            for operation in app_selectors
            if isinstance(operation, dict)
            and operation.get("span", {}).get("start", "").startswith(
                '+                          !EFFECT_NAMES[132]'
            )
        )
        route_selector = next(
            operation
            for operation in app_selectors
            if isinstance(operation, dict)
            and operation.get("span", {}).get("start", "").startswith(
                '+         if (new URLSearchParams(location.search).get("selftest") === "ladder-filter")'
            )
        )
        patch = "\n".join(
            (
                "diff --git a/web/app.js b/web/app.js",
                "--- a/web/app.js",
                "+++ b/web/app.js",
                "@@ -1,2 +1,7 @@",
                "-                         DEFAULT_PARAMETERS.glooper.join(\",\") !== \"1,0.5,0,0,0,1,0.5,0,0,0\" ||",
                "+                          DEFAULT_PARAMETERS.glooper.join(\",\") !== \"1,0.5,0,0,0,1,0.5,0,0,0\" ||",
                "+                          glooperLaneControls.length !== 2 || initialEffectState[131] ||",
                '+                          !EFFECT_NAMES[132]?.startsWith("Ladder Filter / Touch-Ladder · project-authored") ||',
                '+                          effectRows[132]?.dataset.category !== "filter" ||',
                '+                          effectRows[132]?.querySelector(".effect-category-tag")?.textContent !== "Filters & wah" ||',
                '+                          DEFAULT_PARAMETERS.ladderFilter.join(",") !== "0,1,0,0,1000,220,2400,0.2,0,0,1,0.5,0,50,0.5,5,80,0.2,5,10" ||',
                "+                          ladderFilterControls.length !== 20 || initialEffectState[132] ||",
                "@@ -10,1 +15,19 @@ async function runBrowserSelfTest() {",
                '-        if (new URLSearchParams(location.search).get("selftest") === "glooper") {',
                '+         if (new URLSearchParams(location.search).get("selftest") === "ladder-filter") {',
                '+           testResult.textContent = "Checking Ladder Filter controls, local-guitar Play/capture, reset, and memory reporting…";',
                "+           const ladderFilterSmoke = await runLadderFilterBrowserSmokeTest(",
                "+             reference, captureView, captureBuffer,",
                "+           );",
                "+           const focusedReport = {",
                '+             result: "passed",',
                "+             browser: navigator.userAgent,",
                "+             sampleRate: audioContext.sampleRate,",
                "+             channels: reference.channels,",
                "+             frames: reference.frames,",
                "+             ladderFilter: ladderFilterSmoke,",
                "+           };",
                '+           testResult.dataset.status = "passed";',
                "+           testResult.textContent = JSON.stringify(focusedReport);",
                '+           document.title = "PASS · TabletFX project-authored Ladder Filter browser test";',
                "+           return;",
                "+         }",
                '+         if (new URLSearchParams(location.search).get("selftest") === "glooper") {',
            )
        )
        selected = select_exact_line_operations(
            patch, (guard_selector, route_selector)
        )

        self.assertIn('+                          !EFFECT_NAMES[132]', selected)
        self.assertIn('get("selftest") === "ladder-filter"', selected)
        self.assertNotIn("DEFAULT_PARAMETERS.glooper", selected)
        self.assertNotIn('get("selftest") === "glooper"', selected)


class MuffFuzzResearchStateMergeTests(unittest.TestCase):
    @staticmethod
    def local_fuzz_state_text():
        from publish_checkpoint import MUFF_FUZZ_NAME, ROOT

        local = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
        history = next(
            record for record in local["completed_checkpoints"]
            if record.get("name") == MUFF_FUZZ_NAME
        )
        local["latest_audit"] = dict(history)
        local["current_checkpoint"] = dict(history)
        return json.dumps(local, ensure_ascii=False, indent=2)

    def test_remote_base_merge_preserves_cursor_history_and_full_fuzz_records(self):
        from publish_checkpoint import (
            MUFF_FUZZ_BASE_COMMIT,
            MUFF_FUZZ_NAME,
            MUFF_FUZZ_PREDECESSOR,
            _muff_fuzz_repair_remote_state,
            _root_json_members,
            git,
            merge_muff_fuzz_research_state,
        )

        remote_text = git(
            "show", f"{MUFF_FUZZ_BASE_COMMIT}:research-state.json",
        )
        # The live state has advanced since Fuzz; present the completed Fuzz
        # history as the current audit while preserving the later cursor/history.
        local_text = self.local_fuzz_state_text()
        remote = json.loads(_muff_fuzz_repair_remote_state(remote_text))
        merged_text = merge_muff_fuzz_research_state(
            remote_text, local_text, MUFF_FUZZ_BASE_COMMIT,
        )
        merged = json.loads(merged_text)
        local = json.loads(local_text)
        local_fuzz_history = next(
            record for record in local["completed_checkpoints"]
            if record["name"] == MUFF_FUZZ_NAME
        )
        expected_latest = dict(local["latest_audit"])
        expected_current = dict(local["current_checkpoint"])
        for record in (expected_latest, expected_current):
            record["official_source"] = local_fuzz_history["official_source"]
            record["documented_controls"] = local_fuzz_history["documented_controls"]

        self.assertEqual(merged["latest_audit"], expected_latest)
        self.assertEqual(merged["current_checkpoint"], expected_current)
        self.assertEqual(merged["continuation_cursor"], remote["continuation_cursor"])
        self.assertEqual(merged["previous_checkpoint"]["name"], MUFF_FUZZ_PREDECESSOR)
        self.assertEqual(
            merged["previous_checkpoint_commit"], MUFF_FUZZ_BASE_COMMIT,
        )
        expected_history = [*remote["completed_checkpoints"], local_fuzz_history]
        self.assertEqual(merged["completed_checkpoints"], expected_history)
        self.assertEqual(
            len(merged["completed_checkpoints"]),
            len(remote["completed_checkpoints"]) + 1,
        )
        self.assertEqual(
            merged["completed_checkpoints"][-1]["name"], MUFF_FUZZ_NAME,
        )
        self.assertIn("v1.8.87", merged["completed_checkpoints"][-1]["official_source"]["revision"])
        self.assertEqual(
            len([m for m in _root_json_members(merged_text) if m["key"] == "current_checkpoint"]),
            2,
        )
        self.assertNotIn(
            '    {\n    {\n      "name": "Fractal FM9-family Tremolo Start Phase project-authored engage reset"',
            merged_text,
        )

    def test_rejects_unexpected_base_and_unrelated_invalid_json(self):
        from publish_checkpoint import (
            MUFF_FUZZ_BAD_BRACE_MARKER,
            MUFF_FUZZ_BASE_COMMIT,
            MUFF_FUZZ_NAME,
            _muff_fuzz_repair_remote_state,
            git,
            merge_muff_fuzz_research_state,
        )

        remote_text = git(
            "show", f"{MUFF_FUZZ_BASE_COMMIT}:research-state.json",
        )
        remote = json.loads(_muff_fuzz_repair_remote_state(remote_text))
        local_text = self.local_fuzz_state_text()
        with self.assertRaisesRegex(ValueError, "unexpected Fuzz predecessor commit"):
            merge_muff_fuzz_research_state(
                remote_text, local_text, "0" * 40,
            )
        malformed = remote_text.replace(
            f'    {{\n    {{\n      {MUFF_FUZZ_BAD_BRACE_MARKER}',
            '    {\n    {\n      "name": "Unrecognized malformed checkpoint opener",',
            1,
        )
        self.assertNotEqual(malformed, remote_text)
        with self.assertRaises(json.JSONDecodeError):
            json.loads(malformed)
        with self.assertRaisesRegex(ValueError, "does not contain exactly one known duplicate"):
            merge_muff_fuzz_research_state(
                malformed,
                local_text,
                MUFF_FUZZ_BASE_COMMIT,
            )

    def test_staged_blob_must_equal_deterministic_fuzz_merge(self):
        from unittest.mock import patch

        from publish_checkpoint import (
            MUFF_FUZZ_BASE_COMMIT,
            ROOT,
            git,
            merge_muff_fuzz_research_state,
            verify_partial_staging,
        )
        from pathlib import Path

        remote_text = git(
            "show", f"{MUFF_FUZZ_BASE_COMMIT}:research-state.json",
        )
        local_text = self.local_fuzz_state_text()
        merged_text = merge_muff_fuzz_research_state(
            remote_text, local_text, MUFF_FUZZ_BASE_COMMIT,
        )

        for staged_text, should_fail in ((merged_text, False), (merged_text + "\n", True)):
            def fake_git(*args):
                responses = {
                    ("rev-parse", "HEAD"): MUFF_FUZZ_BASE_COMMIT,
                    ("show", "HEAD:research-state.json"): remote_text,
                    ("show", ":research-state.json"): staged_text,
                }
                if args not in responses:
                    raise AssertionError(f"Unexpected git query in staged-state regression: {args!r}")
                return responses[args]

            original_read_text = Path.read_text

            def fake_read_text(path, *args, **kwargs):
                if path == ROOT / "research-state.json":
                    return local_text
                return original_read_text(path, *args, **kwargs)

            with patch.object(Path, "read_text", fake_read_text):
                with patch("publish_checkpoint.git", side_effect=fake_git):
                    if should_fail:
                        with self.assertRaisesRegex(
                            SystemExit, "Staged research-state.json differs from the deterministic Fuzz merge",
                        ):
                            verify_partial_staging("muff-fuzz", {"research-state.json"})
                    else:
                        verify_partial_staging("muff-fuzz", {"research-state.json"})


class MuffFuzzBrowserInsertionGuardTests(unittest.TestCase):
    def test_old_fuzz_browser_lines_are_already_published(self):
        from publish_checkpoint import ROOT, git

        base_app = git("show", "HEAD:web/app.js")
        local_app = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
        app_diff = git("diff", "--no-ext-diff", "--unified=0", "--", "web/app.js")
        added_lines = [
            line[1:] for line in app_diff.splitlines()
            if line.startswith("+") and not line.startswith("+++")
        ]
        expected_markers = (
            '"Four-Line Feedback Reverb · project-authored"',
            '"Two-Stage Fuzz · project-authored"',
            "muffFuzz: [0.65, 0, 0.5, 0, 0.5],",
        )
        for marker in expected_markers:
            with self.subTest(marker=marker):
                self.assertIn(marker, base_app)
                self.assertIn(marker, local_app)
                self.assertFalse(any(marker in line for line in added_lines))

    def setUp(self):
        from publish_checkpoint import validate_muff_fuzz_browser_smoke_patch

        self.validate = validate_muff_fuzz_browser_smoke_patch
        self.base = "const earlier = true;\nasync function runFastHardGateBrowserSmokeTest() {}\n"

    def test_accepts_smoke_wrapper_at_stable_insertion_anchor(self):
        patch = """diff --git a/web/app.js b/web/app.js
--- a/web/app.js
+++ b/web/app.js
@@ -1,0 +2 @@
+async function runMuffFuzzBrowserSmokeTest() {}
"""
        self.validate(patch, self.base)

    def test_rejects_wrapper_inserted_at_an_unrelated_anchor(self):
        patch = """diff --git a/web/app.js b/web/app.js
--- a/web/app.js
+++ b/web/app.js
@@ -0,0 +1 @@
+async function runMuffFuzzBrowserSmokeTest() {}
"""
        with self.assertRaisesRegex(SystemExit, "immediately before"):
            self.validate(patch, self.base)

    def test_rejects_replacement_hunk_even_at_expected_anchor(self):
        patch = """diff --git a/web/app.js b/web/app.js
--- a/web/app.js
+++ b/web/app.js
@@ -1,1 +1,2 @@
-async function runFractalTremoloDuckingBrowserSmokeTest() {}
+async function runMuffFuzzBrowserSmokeTest() {}
"""
        with self.assertRaisesRegex(SystemExit, "immediately before"):
            self.validate(patch, self.base)

    def test_rejects_patch_with_another_file_header(self):
        patch = """diff --git a/src/web/wasm_chain.cpp b/src/web/wasm_chain.cpp
--- a/src/web/wasm_chain.cpp
+++ b/src/web/wasm_chain.cpp
@@ -1,0 +2 @@
+async function runMuffFuzzBrowserSmokeTest() {}
"""
        with self.assertRaisesRegex(SystemExit, "scoped to web/app.js"):
            self.validate(patch, self.base)


class SweepDelayGooseSelectorTests(unittest.TestCase):
    def test_allowlist_is_complete_and_excludes_parallel_work(self):
        from publish_checkpoint import SWEEP_DELAY_GOOSE_CHECKPOINT_PATHS
        from publish_isolated_checkpoint import ISOLATED_CHECKPOINT_PATHS
        from checkpoint_line_selectors import PARTIAL_CHECKPOINT_LINE_SELECTORS

        paths = set(SWEEP_DELAY_GOOSE_CHECKPOINT_PATHS)
        selectors = PARTIAL_CHECKPOINT_LINE_SELECTORS["sweep-delay-goose"]
        self.assertEqual(paths, set(ISOLATED_CHECKPOINT_PATHS["sweep-delay-goose"]))
        self.assertIn("dsp/fractal_sweep_delay.goose", paths)
        self.assertIn("web/app.js", paths)
        self.assertIn("make/performance.mk", paths)
        self.assertIn("cmake/toolchains/mingw-w64.cmake", paths)
        self.assertNotIn("include/tabletfx/effects/fractal_sweep_delay_cpp.hpp", paths)
        self.assertNotIn("src/effects/fractal_sweep_delay_cpp.cpp", paths)
        self.assertNotIn("tests/test_fractal_sweep_delay_cpp.cpp", paths)
        self.assertNotIn("apps/fractal_sweep_delay_cpp_bench.cpp", paths)
        performance = selectors["make/performance.mk"]
        self.assertEqual(len(performance), 3)
        self.assertIn("+.PHONY: test-sweep-delay-goose bench-sweep-delay-goose", performance)
        self.assertIn(
            {"span": {"start_prefix": "+test-sweep-delay-goose:", "line_count": 2}},
            performance,
        )
        self.assertIn(
            {"span": {"start_prefix": "+bench-sweep-delay-goose:", "line_count": 2}},
            performance,
        )
        self.assertIn("+set(CMAKE_C_COMPILER x86_64-w64-mingw32-gcc)",
                      selectors["cmake/toolchains/mingw-w64.cmake"])
        self.assertNotIn("+include make/performance.mk", selectors["Makefile"])
        for line in (
            "-project(TabletFX VERSION 0.1.0 LANGUAGES CXX)",
            "+project(TabletFX VERSION 0.1.0 LANGUAGES C CXX)",
            "+set(CMAKE_C_STANDARD 11)",
            "+set(CMAKE_C_STANDARD_REQUIRED ON)",
            "+set(CMAKE_C_EXTENSIONS OFF)",
        ):
            self.assertIn(line, selectors["CMakeLists.txt"])
        self.assertNotIn("src/web/wasm_chain.cpp", paths)
        self.assertNotIn("web/audio-worklet.js", paths)
        self.assertNotIn("web/index.html", paths)
        self.assertFalse(any("inspect_sweep_delay" in path for path in paths))

    def test_web_exact_line_selector_drops_adjacent_effect_changes(self):
        from checkpoint_line_selectors import (
            PARTIAL_CHECKPOINT_LINE_SELECTORS,
            select_exact_line_operations,
        )

        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS["sweep-delay-goose"]["scripts/web.py"]
        sweep_parameter = '+                  sweep_delay_only: bool = False,'
        diff = "\n".join((
            "diff --git a/scripts/web.py b/scripts/web.py",
            "--- a/scripts/web.py",
            "+++ b/scripts/web.py",
            "@@ -1,0 +2,3 @@",
            sweep_parameter,
            "+                  fractal_custom_shifter_only: bool = False,",
            "+                  fractal_plex_detune_only: bool = False,",
        )) + "\n"
        self.assertIn(sweep_parameter, operations)
        selected = select_exact_line_operations(diff, (sweep_parameter,))
        self.assertIn(sweep_parameter, selected)
        self.assertNotIn("fractal_custom_shifter_only", selected)
        self.assertNotIn("fractal_plex_detune_only", selected)

    def test_document_selectors_are_limited_to_the_three_goose_notes(self):
        from checkpoint_line_selectors import PARTIAL_CHECKPOINT_LINE_SELECTORS

        selectors = PARTIAL_CHECKPOINT_LINE_SELECTORS["sweep-delay-goose"]
        self.assertEqual(set(selectors) & {
            "LATENCY_AND_QUALITY.md",
            "IMPLEMENTATION_CHECKLIST.md",
            "DSP_PERFORMANCE_REQUIREMENTS.md",
        }, {
            "LATENCY_AND_QUALITY.md",
            "IMPLEMENTATION_CHECKLIST.md",
            "DSP_PERFORMANCE_REQUIREMENTS.md",
        })
        self.assertEqual(
            selectors["LATENCY_AND_QUALITY.md"][0]["span"]["line_count"], 14,
        )
        self.assertEqual(len(selectors["IMPLEMENTATION_CHECKLIST.md"]), 2)
        self.assertEqual(len(selectors["DSP_PERFORMANCE_REQUIREMENTS.md"]), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
