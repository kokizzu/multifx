#!/usr/bin/env python3
"""Focused safety tests for Prime BBD's isolated-index token merge."""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish_isolated_checkpoint as isolated  # noqa: E402
import checkpoint_line_selectors as selectors  # noqa: E402
import publish_checkpoint as publisher  # noqa: E402


BASE_LINE = (
    '    const focusedEffectOnly = '
    '["studio-pan-delay", "fast-hard-gate", "fractal-plex-verb"].includes('
)
WORKTREE_LINE = (
    '        const focusedEffectOnly = '
    '["studio-pan-delay", "unrelated-effect", "fast-hard-gate", '
    '"fractal-plex-verb", "prime-bbd-delay"].includes('
)
MERGED_LINE = (
    '    const focusedEffectOnly = '
    '["studio-pan-delay", "fast-hard-gate", "fractal-plex-verb", '
    '"prime-bbd-delay"].includes('
)
BASE_EXPECTED_IDS = (
    "    const expectedEffectIds = Array.from({ length: 135 }, (_, index) => index);"
)
WORKTREE_EXPECTED_IDS = (
    "        const expectedEffectIds = Array.from({ length: EFFECT_NAMES.length }, "
    "(_, index) => index);"
)
SELECTED_EXPECTED_IDS = (
    "    const expectedEffectIds = Array.from({ length: EFFECT_NAMES.length }, "
    "(_, index) => index);"
)
KNOWN_CATEGORIES_LINE = (
    "    const knownCategories = new Set([...effectCategoryFilter.options].map((option) => option.value));"
)
SELFTEST_QUERY_LINE = "      new URLSearchParams(location.search).get(\"selftest\"),"
SELFTEST_CLOSE_LINE = "    );"
MULTIBAND_MARKER = "    const multibandCompressorFocusedOnly = true;"
BASE_DELAY_CONDITION = (
    '    if (delayIds.join(",") !== '
    '"21,38,39,40,41,42,54,55,62,64,66,68,72,75,76,84,91,92,117,118,123,125,134,136" '
    '|| effectCount.value !== `24 of ${effectRows.length}` ||'
)
BASE_DELAY_ERROR = (
    '      throw new Error(`Delay category check failed: expected 26 IDs including Ratchet 134, '
    'Heliosphere-Inspired Delay 136, Crisscross Delay 139, and Tesselator Delay 140; '
    'actual=${delayIds.join(",")}, count=${effectCount.value}; the chain state must remain unchanged.`);'
)
CURRENT_DELAY_CONDITION = (
    '    if (delayIds.join(",") !== '
    '"21,38,39,40,41,42,54,55,62,64,66,68,72,75,76,84,91,92,117,118,123,125,134,136,139,140,147" '
    '|| effectCount.value !== `27 of ${effectRows.length}` ||'
)
CURRENT_DELAY_ERROR = (
    '      throw new Error(`Delay category check failed: expected 27 IDs including Ratchet 134, '
    'Heliosphere-Inspired Delay 136, Crisscross Delay 139, Tesselator Delay 140, and Prime BBD Delay 147; '
    'actual=${delayIds.join(",")}, count=${effectCount.value}; the chain state must remain unchanged.`);'
)
EXPECTED_DELAY_IDS = (
    "21,38,39,40,41,42,54,55,62,64,66,68,72,75,76,84,91,92,117,118,123,125,134,136,139,140,147"
)


def effect_registry(count: int, *, include_bbd: bool = False) -> str:
    names = [f'  "Effect {index}",' for index in range(count)]
    if include_bbd:
        names.append('  "Prime BBD Delay · project-authored",')
    return "const EFFECT_NAMES = [\n" + "\n".join(names) + "\n];\n"


def run_git(root: Path, *args: str, env=None, input_text: str | None = None) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=root,
        env=env,
        input=input_text,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


class PrimeBbdIsolatedMergeTests(unittest.TestCase):
    def test_atomic_parity_guard_keeps_head_79_115_and_bypasses_only_focused_route(self):
        base_lines, current_lines, selected_lines = isolated.prime_bbd_parity_blocks()
        base_text = "before\n" + "\n".join(base_lines) + "\n"
        disabled_flag = "    parityEnabled[147] = false;\n"
        staged_text = (
            "before\n" + disabled_flag
            + "    // Prime BBD Delay has a focused Play/WASM test, not an offline CLI parity stage.\n"
            + "\n".join(current_lines) + "\nafter\n"
        )
        merged_text = isolated.merge_prime_bbd_parity_guard(base_text, staged_text)
        self.assertEqual(merged_text, "before\n" + disabled_flag + "\n".join(selected_lines) + "\nafter\n")
        self.assertNotIn("Prime BBD Delay has a focused Play/WASM test", merged_text)
        self.assertEqual(
            isolated.merge_prime_bbd_parity_guard(base_text, base_text),
            "before\n" + "\n".join(selected_lines) + "\n",
        )
        self.assertEqual(
            isolated.merge_prime_bbd_parity_guard(
                base_text,
                "before\n" + "\n".join(selected_lines) + "\nafter\n",
            ),
            "before\n" + "\n".join(selected_lines) + "\nafter\n",
        )
        self.assertNotIn("activeProcessorIndices.length !== 82", merged_text)
        self.assertNotIn("activeProcessorIndices.at(-1) !== 143", merged_text)
        self.assertIn('get("selftest") !== "prime-bbd-delay"', merged_text)
        self.assertIn("activeProcessorIndices.length !== 79", merged_text)
        self.assertIn("activeProcessorIndices.at(-1) !== 115", merged_text)

        parity_diff = """diff --git a/web/app.js b/web/app.js
--- a/web/app.js
+++ b/web/app.js
@@ -10,3 +10,6 @@ async function runBrowserSelfTest() {
""" + "\n".join(
            [*("-" + line for line in base_lines), *("+" + line for line in selected_lines)],
        ) + "\n"
        span, hunk_header = isolated.prime_bbd_atomic_parity_span(parity_diff)
        self.assertEqual(hunk_header, "@@ -10,3 +10,6 @@ async function runBrowserSelfTest() {")
        selected_diff = selectors.select_exact_line_operations(parity_diff, (span,))
        selected_lines_diff = [
            line for line in selected_diff.splitlines()
            if line.startswith(("+", "-")) and not line.startswith(("+++", "---"))
        ]
        self.assertEqual(
            selected_lines_diff,
            [*("-" + line for line in base_lines), *("+" + line for line in selected_lines)],
        )

    def test_mixed_path_selectors_exclude_neighboring_effect_fragments(self):
        mapping = selectors.PARTIAL_CHECKPOINT_LINE_SELECTORS["prime-bbd-delay"]
        self.assertEqual(
            set(mapping),
            {"web/app.js", "src/web/wasm_chain.cpp", "scripts/web.py"},
        )

        def flatten(operations):
            result = []
            for operation in operations:
                if isinstance(operation, str):
                    result.append(operation)
                elif isinstance(operation, dict):
                    result.append(str(operation))
            return "\n".join(result)

        app_operations = flatten(mapping["web/app.js"])
        wasm_operations = flatten(mapping["src/web/wasm_chain.cpp"])
        web_operations = flatten(mapping["scripts/web.py"])
        self.assertIn('"Prime BBD Delay · project-authored"', app_operations)
        self.assertIn("primeBbdDelay", app_operations)
        self.assertNotIn("focusedEffectOnly", app_operations)
        self.assertNotIn("Custom Shifter", app_operations)
        delay_spans = [
            operation["span"] for operation in mapping["web/app.js"]
            if isinstance(operation, dict)
            and operation.get("span", {}).get("start") == "-" + BASE_DELAY_CONDITION
        ]
        self.assertEqual(len(delay_spans), 1)
        delay_category_spans = [
            operation["span"]
            for operation in selectors.PARTIAL_CHECKPOINT_LINE_SELECTORS["prime-bbd-delay"]["web/app.js"]
            if isinstance(operation, dict)
            and "span" in operation
            and (
                "delayIds" in operation["span"]["start"]
                or "Delay category check failed" in operation["span"]["start"]
            )
        ]
        self.assertEqual(
            [(span["start"], span["line_count"]) for span in delay_category_spans],
            [
                (
                    '-    if (delayIds.join(",") !== "21,38,39,40,41,42,54,55,62,64,66,68,72,75,76,84,91,92,117,118,123,125,134,136" || effectCount.value !== `24 of ${effectRows.length}` ||',
                    2,
                ),
                (
                    '-      throw new Error(`Delay category check failed: expected 26 IDs including Ratchet 134, Heliosphere-Inspired Delay 136, Crisscross Delay 139, and Tesselator Delay 140; actual=${delayIds.join(",")}, count=${effectCount.value}; the chain state must remain unchanged.`);',
                    2,
                ),
            ],
        )
        delay_diff = """diff --git a/web/app.js b/web/app.js
--- a/web/app.js
+++ b/web/app.js
@@ -10 +10 @@ async function runBrowserSelfTest() {
""" + "\n".join(("-" + BASE_DELAY_CONDITION, "+" + CURRENT_DELAY_CONDITION)) + "\n" + """@@ -20 +20 @@ async function runBrowserSelfTest() {
""" + "\n".join(("-" + BASE_DELAY_ERROR, "+" + CURRENT_DELAY_ERROR)) + "\n"
        category_selector_ops = tuple(
            operation for operation in mapping["web/app.js"]
            if isinstance(operation, dict)
            and operation.get("span", {}).get("start") in (
                "-" + BASE_DELAY_CONDITION,
                "-" + BASE_DELAY_ERROR,
            )
        )
        selected_delay_diff = selectors.select_exact_line_operations(
            delay_diff, category_selector_ops,
        )
        self.assertEqual(
            sum(line.startswith(("+", "-")) and not line.startswith(("+++", "---"))
                for line in selected_delay_diff.splitlines()),
            4,
        )
        selected_delay_lines = [
            line for line in selected_delay_diff.splitlines()
            if line.startswith(("+", "-")) and not line.startswith(("+++", "---"))
        ]
        self.assertEqual(
            selected_delay_lines,
            [
                "-" + BASE_DELAY_CONDITION,
                "+" + CURRENT_DELAY_CONDITION,
                "-" + BASE_DELAY_ERROR,
                "+" + CURRENT_DELAY_ERROR,
            ],
        )
        parity_selectors = tuple(
            operation
            for operation in selectors.PARTIAL_CHECKPOINT_LINE_SELECTORS["prime-bbd-delay"]["web/app.js"]
            if operation == '+        if (new URLSearchParams(location.search).get("selftest") !== "prime-bbd-delay" &&'
            or (
                isinstance(operation, dict)
                and "replace" in operation
                and (
                    "activeProcessorIndices" in operation["replace"]["before"]
                    or "The all-effect chain" in operation["replace"]["before"]
                )
            )
        )
        parity_diff = """diff --git a/web/app.js b/web/app.js
--- a/web/app.js
+++ b/web/app.js
@@ -28491,3 +29891,4 @@ async function runBrowserSelfTest() {
""" + "\n".join((
            '-     if (parityEnabled.length !== EFFECT_NAMES.length || activeProcessorIndices.length !== 79 ||',
            '-             activeProcessorIndices[0] !== 1 || activeProcessorIndices.at(-1) !== 115) {',
            '-               throw new Error("The all-effect chain must contain 79 optional processors between input trim and output utilities.");',
            '+        if (new URLSearchParams(location.search).get("selftest") !== "prime-bbd-delay" &&',
            '+            (parityEnabled.length !== EFFECT_NAMES.length || activeProcessorIndices.length !== 82 ||',
            '+             activeProcessorIndices[0] !== 1 || activeProcessorIndices.at(-1) !== 143)) {',
            '+           throw new Error("The all-effect chain must contain 82 optional processors between input trim and output utilities.");',
        )) + "\n"
        selected_parity_diff = selectors.select_exact_line_operations(parity_diff, parity_selectors)
        selected_parity_lines = [
            line for line in selected_parity_diff.splitlines()
            if line.startswith(("+", "-")) and not line.startswith(("+++", "---"))
        ]
        self.assertEqual(
            selected_parity_lines,
            [
                '-     if (parityEnabled.length !== EFFECT_NAMES.length || activeProcessorIndices.length !== 79 ||',
                '-             activeProcessorIndices[0] !== 1 || activeProcessorIndices.at(-1) !== 115) {',
                '-               throw new Error("The all-effect chain must contain 79 optional processors between input trim and output utilities.");',
                '+        if (new URLSearchParams(location.search).get("selftest") !== "prime-bbd-delay" &&',
                '+            (parityEnabled.length !== EFFECT_NAMES.length || activeProcessorIndices.length !== 79 ||',
                '+             activeProcessorIndices[0] !== 1 || activeProcessorIndices.at(-1) !== 115)) {',
                '+           throw new Error("The all-effect chain must contain 79 optional processors between input trim and output utilities.");',
            ],
        )
        self.assertNotIn("82", "\n".join(selected_parity_lines))
        self.assertNotIn("143", "\n".join(selected_parity_lines))
        app_text = (Path(__file__).resolve().parents[1] / "web" / "app.js").read_text(
            encoding="utf-8",
        )
        current_delay_condition = next(
            (
                line.strip() for line in app_text.splitlines()
                if "if (delayIds.join" in line and "27 of ${effectRows.length}" in line
            ),
        )
        current_delay_error = next(
            (line.strip() for line in app_text.splitlines() if "Delay category check failed" in line),
        )
        self.assertIn(f'!== "{EXPECTED_DELAY_IDS}"', current_delay_condition)
        self.assertIn("27 of ${effectRows.length}", current_delay_condition)
        for required in ("expected 27 IDs", "Crisscross Delay 139", "Tesselator Delay 140", "Prime BBD Delay 147"):
            self.assertIn(required, current_delay_error)
        smoke_start = app_text.index("async function runPrimeBbdDelayBrowserSmokeTest(")
        smoke_end = app_text.index("function runDelayTrailsWasmSelfTest(", smoke_start)
        bbd_smoke = app_text[smoke_start:smoke_end]
        self.assertIn(f'delayIds.join(",") !== "{EXPECTED_DELAY_IDS}"', bbd_smoke)
        self.assertIn("effectCount.value !== `27 of ${effectRows.length}`", bbd_smoke)
        self.assertIn(
            "JSON.stringify(enabledEffects()) !== JSON.stringify(previousEffectState)",
            bbd_smoke,
        )
        self.assertIn("Prime BBD Delay Delay-category check failed", bbd_smoke)
        expected_id_replacements = [
            operation["replace"] for operation in mapping["web/app.js"]
            if isinstance(operation, dict) and "replace" in operation
            and "expectedEffectIds" in operation["replace"].get("current", "")
        ]
        self.assertEqual(len(expected_id_replacements), 1)
        expected_id_replacement = expected_id_replacements[0]
        self.assertEqual(expected_id_replacement["before"], "-" + BASE_EXPECTED_IDS)
        self.assertEqual(expected_id_replacement["current"], "+" + WORKTREE_EXPECTED_IDS)
        self.assertEqual(expected_id_replacement["selected"], "+" + SELECTED_EXPECTED_IDS)
        self.assertEqual(
            expected_id_replacement["hunk_header"],
            "@@ -26410,2 +27776,2 @@ async function runBrowserSelfTest() {",
        )
        self.assertTrue(expected_id_replacement["allow_intervening_changes"])
        self.assertTrue(expected_id_replacement["allow_cross_hunk_staged"])
        parity_hunk_header = "@@ -28491,3 +29891,4 @@ async function runBrowserSelfTest() {"
        parity_replacements = [
            operation["replace"] for operation in mapping["web/app.js"]
            if isinstance(operation, dict) and "replace" in operation
            and operation["replace"].get("hunk_header") == parity_hunk_header
        ]
        self.assertEqual(len(parity_replacements), 3)
        self.assertTrue(all(replacement["allow_intervening_changes"] for replacement in parity_replacements))
        self.assertTrue(all(replacement["allow_cross_hunk_staged"] for replacement in parity_replacements))
        self.assertNotIn(
            "@@ -",
            app_operations.replace(expected_id_replacement["hunk_header"], "").replace(parity_hunk_header, ""),
        )
        self.assertIn("case 147U", wasm_operations)
        self.assertNotIn("case 146U", wasm_operations)
        self.assertNotIn("@@ -", wasm_operations)
        self.assertIn("tf_chain_set_prime_bbd_delay", web_operations)
        self.assertNotIn("poly_sustain", web_operations)
        self.assertNotIn("@@ -", web_operations)

        checkpoint_paths = tuple(isolated.ISOLATED_CHECKPOINT_PATHS["prime-bbd-delay"])
        self.assertEqual(
            set(checkpoint_paths),
            set(publisher.PRIME_BBD_DELAY_CHECKPOINT_PATHS),
        )
        self.assertIn("IMPLEMENTATION_CHECKLIST.md", checkpoint_paths)
        self.assertIn("EFFECTS_MATRIX.md", checkpoint_paths)
        self.assertIn("FLAGSHIP_EFFECT_COMPARISON.md", checkpoint_paths)
        self.assertIn("LATENCY_AND_QUALITY.md", checkpoint_paths)
        self.assertIn("RESEARCH.md", checkpoint_paths)
        self.assertIn("research-state.json", checkpoint_paths)
        self.assertFalse(any(
            path == ".github/workflows" or path.startswith(".github/workflows/")
            for path in checkpoint_paths
        ))

        staged_mapping = selectors.STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "prime-bbd-delay"
        ]
        self.assertEqual(
            set(staged_mapping),
            {"web/app.js", "scripts/web.py", "src/web/wasm_chain.cpp"},
        )
        app_header_spans = [
            operation["span"] for operation in staged_mapping["web/app.js"]
            if isinstance(operation, dict)
            and "span" in operation
            and operation["span"].get("start") == "-" + BASE_EXPECTED_IDS
        ]
        self.assertEqual(len(app_header_spans), 1)
        self.assertEqual(app_header_spans[0]["start"], "-" + BASE_EXPECTED_IDS)
        self.assertEqual(app_header_spans[0]["line_count"], 4)
        self.assertNotIn("hunk_context", app_header_spans[0])
        self.assertIn("prime_bbd_delay_only", flatten(staged_mapping["scripts/web.py"]))
        self.assertNotIn("@@ -", flatten(staged_mapping["scripts/web.py"]))
        self.assertIn("case 147U", flatten(staged_mapping["src/web/wasm_chain.cpp"]))
        self.assertNotIn("case 146U", flatten(staged_mapping["src/web/wasm_chain.cpp"]))
        self.assertNotIn("@@ -", flatten(staged_mapping["src/web/wasm_chain.cpp"]))
        partial_repeated_enable_tokens = [
            item for item in mapping["src/web/wasm_chain.cpp"]
            if isinstance(item, dict)
            and item.get("line", {}).get("operation") == "+        if (index == 147U) {"
        ]
        self.assertEqual(len(partial_repeated_enable_tokens), 1)
        self.assertEqual(partial_repeated_enable_tokens[0]["line"]["expected_count"], 2)
        self.assertEqual(partial_repeated_enable_tokens[0]["line"]["hunk_context"], "public:")
        repeated_enable_tokens = [
            item for item in staged_mapping["src/web/wasm_chain.cpp"]
            if isinstance(item, dict)
            and item.get("line", {}).get("operation") == "+        if (index == 147U) {"
        ]
        self.assertEqual(len(repeated_enable_tokens), 1)
        self.assertEqual(repeated_enable_tokens[0]["line"]["expected_count"], 2)
        self.assertEqual(repeated_enable_tokens[0]["line"]["hunk_context"], "public:")

    def test_ref_guard_rejects_non_primary_and_wrong_repository(self):
        class FakePublisher:
            def __init__(self, branch, remote):
                self.branch = branch
                self.remote = remote

            def inspect(self, checkpoint):
                return ((), None, self.branch, self.remote)

        with self.assertRaisesRegex(SystemExit, "refusing non-primary branch"):
            isolated._prepare(
                FakePublisher("codex/review", "https://github.com/kokizzu/multifx"),
                "prime-bbd-delay", "plan",
            )
        with self.assertRaisesRegex(SystemExit, "unexpected repository"):
            isolated._prepare(
                FakePublisher("main", "https://github.com/another-owner/multifx"),
                "prime-bbd-delay", "plan",
            )

    def test_merges_only_bbd_token_from_noisy_worktree_line(self):
        base = "const EFFECT_NAMES = [\n  \"A\",\n];\n" + BASE_LINE + "\n  next();\n"
        worktree = "const EFFECT_NAMES = [\n  \"A\",\n];\n" + WORKTREE_LINE + "\n  next();\n"
        merged = isolated.merge_prime_bbd_focused_only_line(base, base, worktree)
        self.assertIn(MERGED_LINE, merged)
        self.assertNotIn("unrelated-effect", merged)
        self.assertEqual(merged.replace(MERGED_LINE, BASE_LINE, 1), base)

    def test_atomic_selftest_header_keeps_148_ids_and_declaration_order(self):
        base = (
            effect_registry(147)
            + KNOWN_CATEGORIES_LINE + "\n"
            + BASE_EXPECTED_IDS + "\n"
            + BASE_LINE + "\n"
            + SELFTEST_QUERY_LINE + "\n"
            + SELFTEST_CLOSE_LINE + "\n"
            + MULTIBAND_MARKER + "\n"
        )
        staged = (
            effect_registry(147, include_bbd=True)
            + KNOWN_CATEGORIES_LINE + "\n"
            + WORKTREE_EXPECTED_IDS + "\n"
            + BASE_LINE + "\n"
            + SELFTEST_QUERY_LINE + "\n"
            + SELECTED_EXPECTED_IDS + "\n"
            + SELFTEST_CLOSE_LINE + "\n"
            + MULTIBAND_MARKER + "\n"
        )
        worktree = staged.replace(BASE_LINE, WORKTREE_LINE, 1)
        focused = isolated.merge_prime_bbd_focused_only_line(base, staged, worktree)
        focused_line = next(
            line for line in focused.splitlines() if "const focusedEffectOnly =" in line
        )
        result = isolated.merge_prime_bbd_selftest_header(base, focused, focused_line)
        self.assertIn(SELECTED_EXPECTED_IDS + "\n" + MERGED_LINE, result)
        self.assertLess(result.index(SELECTED_EXPECTED_IDS), result.index(MERGED_LINE))
        self.assertEqual(result.count("const expectedEffectIds ="), 1)
        self.assertEqual(result.count('"Prime BBD Delay · project-authored"'), 1)
        self.assertNotIn("unrelated-effect", result)

    def test_rejects_missing_head_tokens_or_ambiguous_lines(self):
        base = BASE_LINE + "\n"
        missing = 'const focusedEffectOnly = ["prime-bbd-delay"].includes(\n'
        with self.assertRaisesRegex(SystemExit, "complete HEAD list"):
            isolated.merge_prime_bbd_focused_only_line(base, base, missing)
        with self.assertRaisesRegex(SystemExit, "found 2"):
            isolated.merge_prime_bbd_focused_only_line(
                base + BASE_LINE + "\n", base + BASE_LINE + "\n", WORKTREE_LINE + "\n",
            )

    def test_private_index_gets_only_bbd_token_and_preserves_worktree_and_real_index(self):
        with tempfile.TemporaryDirectory(prefix="prime-bbd-private-index-test-") as temp:
            repo = Path(temp)
            run_git(repo, "init", "-q")
            run_git(repo, "config", "user.name", "Private Index Test")
            run_git(repo, "config", "user.email", "private-index-test@example.invalid")
            (repo / "web").mkdir()
            app_path = repo / "web" / "app.js"
            base = (
                effect_registry(147)
                + KNOWN_CATEGORIES_LINE + "\n"
                + BASE_EXPECTED_IDS + "\n"
                + BASE_LINE + "\n"
                + SELFTEST_QUERY_LINE + "\n"
                + SELFTEST_CLOSE_LINE + "\n"
                + MULTIBAND_MARKER + "\n"
            )
            worktree = (
                effect_registry(147, include_bbd=True)
                + KNOWN_CATEGORIES_LINE + "\n"
                + WORKTREE_EXPECTED_IDS + "\n"
                + WORKTREE_LINE + "\n"
                + SELFTEST_QUERY_LINE + "\n"
                + SELECTED_EXPECTED_IDS + "\n"
                + SELFTEST_CLOSE_LINE + "\n"
                + MULTIBAND_MARKER + "\n"
            )
            app_path.write_text(base, encoding="utf-8")
            (repo / "staged.txt").write_text("base\n", encoding="utf-8")
            run_git(repo, "add", "--all")
            run_git(repo, "commit", "-m", "base")

            (repo / "staged.txt").write_text("staged user work\n", encoding="utf-8")
            run_git(repo, "add", "--", "staged.txt")
            app_path.write_text(worktree, encoding="utf-8")
            worktree_hash = hashlib.sha256(app_path.read_bytes()).hexdigest()
            real_index = repo / ".git" / "index"
            real_index_hash = hashlib.sha256(real_index.read_bytes()).hexdigest()

            private_index = repo / "private-index"
            environment = os.environ.copy()
            environment["GIT_INDEX_FILE"] = str(private_index)
            run_git(repo, "read-tree", "HEAD", env=environment)
            base = run_git(repo, "show", "HEAD:web/app.js")
            indexed = (
                effect_registry(147, include_bbd=True)
                + KNOWN_CATEGORIES_LINE + "\n"
                + WORKTREE_EXPECTED_IDS + "\n"
                + BASE_LINE + "\n"
                + SELFTEST_QUERY_LINE + "\n"
                + SELECTED_EXPECTED_IDS + "\n"
                + SELFTEST_CLOSE_LINE + "\n"
                + MULTIBAND_MARKER + "\n"
            )
            worktree = app_path.read_text(encoding="utf-8")
            merged = isolated.merge_prime_bbd_focused_only_line(base, indexed, worktree)
            focused_line = next(
                line for line in merged.splitlines() if "const focusedEffectOnly =" in line
            )
            merged = isolated.merge_prime_bbd_selftest_header(base, merged, focused_line)

            previous_index = os.environ.get("GIT_INDEX_FILE")
            os.environ["GIT_INDEX_FILE"] = str(private_index)
            try:
                isolated.write_private_index_blob(repo, "web/app.js", merged)
            finally:
                if previous_index is None:
                    os.environ.pop("GIT_INDEX_FILE", None)
                else:
                    os.environ["GIT_INDEX_FILE"] = previous_index

            private_app = run_git(repo, "show", ":web/app.js", env=environment)
            self.assertEqual(private_app, merged)
            self.assertIn(SELECTED_EXPECTED_IDS, private_app)
            focused_lines = [
                line for line in private_app.splitlines()
                if "const focusedEffectOnly =" in line
            ]
            self.assertEqual(focused_lines, [MERGED_LINE])
            self.assertLess(
                private_app.index(SELECTED_EXPECTED_IDS),
                private_app.index(MERGED_LINE),
                "expectedEffectIds must precede focusedEffectOnly in the isolated candidate",
            )
            self.assertNotIn(BASE_LINE, private_app)
            self.assertNotIn("unrelated-effect", private_app)
            self.assertNotIn('"essex-vibe"', private_app)
            self.assertNotIn('"deluxe-looper"', private_app)
            private_diff = run_git(
                repo, "diff", "--cached", "--no-ext-diff", "--unified=0", "--", "web/app.js",
                env=environment,
            )
            atomic_span, exact_header = isolated.prime_bbd_atomic_header_span(
                private_diff, BASE_EXPECTED_IDS, BASE_LINE,
                SELECTED_EXPECTED_IDS, MERGED_LINE,
            )
            exact_span_patch = selectors.select_exact_line_operations(
                private_diff, (atomic_span,),
            )
            self.assertEqual(atomic_span["span"]["line_count"], 4)
            self.assertEqual(private_diff.count(exact_header), 1)
            self.assertEqual(
                sum(line.startswith(("+", "-")) and not line.startswith(("+++", "---"))
                    for line in exact_span_patch.splitlines()),
                4,
            )
            self.assertEqual(run_git(repo, "diff", "--cached", "--name-only", env=environment).splitlines(), ["web/app.js"])
            self.assertEqual(run_git(repo, "diff", "--cached", "--name-only").splitlines(), ["staged.txt"])
            self.assertEqual(hashlib.sha256(app_path.read_bytes()).hexdigest(), worktree_hash)
            self.assertEqual(hashlib.sha256(real_index.read_bytes()).hexdigest(), real_index_hash)

    def test_bbd_base_guard_requires_published_id_146_slot(self):
        base_with_146_names = "const EFFECT_NAMES = [\n" + "\n".join(
            f'  "Effect {index}",' for index in range(146)
        ) + "\n];\n"
        with self.assertRaisesRegex(SystemExit, "requires IDs 0–146 in HEAD"):
            isolated._require_prime_bbd_predecessor(base_with_146_names)
        base_with_147_names = "const EFFECT_NAMES = [\n" + "\n".join(
            f'  "Effect {index}",' for index in range(147)
        ) + "\n];\n"
        isolated._require_prime_bbd_predecessor(base_with_147_names)


if __name__ == "__main__":
    unittest.main(verbosity=2)
