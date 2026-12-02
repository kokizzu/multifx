#!/usr/bin/env python3
"""Fail-closed coverage for the mixed Custom Shifter AudioWorklet hunk."""

from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from checkpoint_line_selectors import (  # noqa: E402
    PARTIAL_CHECKPOINT_LINE_SELECTORS,
    select_exact_line_operations,
)
from publish_checkpoint import (  # noqa: E402
    FRACTAL_CUSTOM_SHIFTER_NAME,
    merge_fractal_custom_shifter_research_state,
)


class FractalCustomShifterPublishSelectorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.diff = (
            """diff --git a/web/audio-worklet.js b/web/audio-worklet.js
index 0000000..1111111 100644
--- a/web/audio-worklet.js
"""
            "+++ b/web/audio-worklet.js\n"
            """@@ -69,0 +70 @@ EFFECTS.push("acoustic-simulator");
+  EFFECTS.push("fractal-custom-shifter");
@@ -1548 +1595,3 @@ class TabletFxProcessor extends AudioWorkletProcessor {
-                   index === EFFECTS.indexOf("fractal-diatonic-harmonizer")) {
+                   index === EFFECTS.indexOf("fractal-chromatic-pitch") ||
+                   index === EFFECTS.indexOf("fractal-diatonic-harmonizer") ||
+                   index === EFFECTS.indexOf("fractal-custom-shifter")) {
@@ -2065,0 +2121,16 @@ class TabletFxProcessor extends AudioWorkletProcessor {
+    } else if (message.type === "fractal-custom-shifter" && this.ready) {
+      const values = message.value;
+      if (!Array.isArray(values) || values.length !== 36 ||
+          values.some((value) => !Number.isFinite(value))) {
+        throw new Error("Custom Shifter expects 36 finite control values.");
+      }
+      const pointer = this.module._malloc(values.length * Float32Array.BYTES_PER_ELEMENT);
+      if (!pointer) throw new Error("Custom Shifter WASM parameter allocation failed.");
+      try {
+        this.module.HEAPF32.set(values, pointer >>> 2);
+        this.module._tf_chain_set_fractal_custom_shifter(
+          this.chain, pointer, values.length,
+        );
+      } finally {
+        this.module._free(pointer);
+      }
"""
        )

    def select(self, diff: str | None = None) -> str:
        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS[
            "fractal-custom-shifter"
        ]["web/audio-worklet.js"]
        return select_exact_line_operations(diff or self.diff, operations)

    def test_selects_custom_lines_and_excludes_unrelated_pitch_rename(self) -> None:
        selected = self.select()
        changed = [
            line for line in selected.splitlines()
            if (line.startswith("+") and not line.startswith("+++"))
            or (line.startswith("-") and not line.startswith("---"))
        ]
        self.assertEqual(len(changed), 20)
        self.assertIn('+  EFFECTS.push("fractal-custom-shifter");', changed)
        self.assertIn(
            '-                   index === EFFECTS.indexOf("fractal-diatonic-harmonizer")) {',
            changed,
        )
        self.assertIn(
            '+                   index === EFFECTS.indexOf("fractal-diatonic-harmonizer") ||',
            changed,
        )
        self.assertIn(
            '+                   index === EFFECTS.indexOf("fractal-custom-shifter")) {',
            changed,
        )
        self.assertNotIn(
            '+                   index === EFFECTS.indexOf("fractal-chromatic-pitch") ||',
            changed,
        )

    def test_range_digest_fails_closed_when_selected_line_changes(self) -> None:
        changed = self.diff.replace(
            'index === EFFECTS.indexOf("fractal-custom-shifter")) {',
            'index === EFFECTS.indexOf("fractal-custom-shifter")) { // altered',
        )
        with self.assertRaises(ValueError):
            self.select(changed)


class FractalCustomShifterResearchStateMergeTests(unittest.TestCase):
    @staticmethod
    def root_value_text(text: str, key: str) -> str:
        match = re.search(rf'(?m)^  "{re.escape(key)}":\s*', text)
        if match is None:
            raise AssertionError(f"missing root field {key!r}")
        _, end = json.JSONDecoder().raw_decode(text, match.end())
        return text[match.start():end]

    def test_merges_only_this_checkpoint_and_preserves_independent_queue(self) -> None:
        previous = {
            "name": "Line 6 Helix Stadium Tesselator — project-authored captured-sequence delay",
            "date": "2026-12-02",
        }
        current = {"name": FRACTAL_CUSTOM_SHIFTER_NAME, "date": "2026-12-02"}
        completed_entry = {"name": FRACTAL_CUSTOM_SHIFTER_NAME, "detail": "complete"}
        active_entry = {"name": FRACTAL_CUSTOM_SHIFTER_NAME, "status": "verified"}
        base = {
            "updated": "2026-12-01",
            "previous_checkpoint_commit": "old-commit",
            "latest_audit": {"name": "old"},
            "current_checkpoint": {"name": "old"},
            "previous_checkpoint": {"name": "older"},
            "completed_checkpoints": [{"name": "older completed"}],
            "active_goal_checkpoints": [{"name": "older active"}],
            "continuation_cursor": {"next_device": "older device"},
            "next_research": [{"device": "independent queue", "feature": "retain"}],
            "unrelated": {"keep": True},
        }
        local = {
            **base,
            "updated": "2026-12-02",
            "latest_audit": current,
            "current_checkpoint": current,
            "previous_checkpoint": previous,
            "completed_checkpoints": [completed_entry, {"name": "unrelated local completion"}],
            "active_goal_checkpoints": [active_entry, {"name": "unrelated local active"}],
            "continuation_cursor": {"task": "categorized flagship effects", "next_device": "HeadRush Prime"},
            "capability_audit_cursor": {"task": "Fractal pitch", "next_feature": "Dual Chromatic"},
            "next_research": [{"device": "incorrect local overwrite"}],
        }
        base_text = json.dumps(base, ensure_ascii=False, indent=2) + "\n"
        local_text = json.dumps(local, ensure_ascii=False, indent=2) + "\n"
        merged_text = merge_fractal_custom_shifter_research_state(
            base_text, local_text, "base-commit",
        )
        merged = json.loads(merged_text)

        self.assertEqual(
            self.root_value_text(merged_text, "next_research"),
            self.root_value_text(base_text, "next_research"),
        )
        self.assertEqual(
            self.root_value_text(merged_text, "unrelated"),
            self.root_value_text(base_text, "unrelated"),
        )
        self.assertEqual(merged["next_research"], base["next_research"])
        self.assertEqual(merged["unrelated"], base["unrelated"])
        self.assertEqual(merged["completed_checkpoints"], base["completed_checkpoints"] + [completed_entry])
        self.assertEqual(merged["active_goal_checkpoints"], base["active_goal_checkpoints"] + [active_entry])
        self.assertEqual(merged["current_checkpoint"], current)
        self.assertEqual(merged["previous_checkpoint"], previous)
        self.assertEqual(merged["continuation_cursor"]["next_device"], "HeadRush Prime")
        self.assertEqual(merged["capability_audit_cursor"]["next_feature"], "Dual Chromatic")
        self.assertEqual(merged["previous_checkpoint_commit"], "base-commit")
        self.assertNotIn("unrelated local completion", [
            row["name"] for row in merged["completed_checkpoints"]
        ])
        self.assertNotIn("unrelated local active", [
            row["name"] for row in merged["active_goal_checkpoints"]
        ])

    def test_refuses_duplicate_base_checkpoint(self) -> None:
        base = {
            "completed_checkpoints": [{"name": FRACTAL_CUSTOM_SHIFTER_NAME}],
            "active_goal_checkpoints": [],
        }
        local = {
            "updated": "2026-12-02",
            "latest_audit": {"name": FRACTAL_CUSTOM_SHIFTER_NAME},
            "current_checkpoint": {"name": FRACTAL_CUSTOM_SHIFTER_NAME},
            "previous_checkpoint": {
                "name": "Line 6 Helix Stadium Tesselator — project-authored captured-sequence delay"
            },
            "completed_checkpoints": [{"name": FRACTAL_CUSTOM_SHIFTER_NAME}],
            "active_goal_checkpoints": [{"name": FRACTAL_CUSTOM_SHIFTER_NAME}],
            "continuation_cursor": {},
            "capability_audit_cursor": {},
        }
        with self.assertRaises(SystemExit):
            merge_fractal_custom_shifter_research_state(
                json.dumps(base, indent=2), json.dumps(local, indent=2), "base-commit",
            )


if __name__ == "__main__":
    unittest.main()
