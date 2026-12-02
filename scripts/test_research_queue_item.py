#!/usr/bin/env python3
"""Regression tests for byte-preserving research queue updates."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import update_research_queue_item as updater


class ResearchQueueUpdateTests(unittest.TestCase):
    def fixture(self, selected_status: str | None = None) -> str:
        selected_status = selected_status or "old status with unchanged source qualification"
        state = {
            "updated": "2026-12-02",
            "continuation_cursor": {"name": "HeadRush Prime", "preserve": True},
            "current_checkpoint": {"name": "Tesselator", "preserve": True},
            "next_research": [
                {"device": "unrelated device", "feature": "other", "status": "untouched"},
                {
                    "device": updater.TARGET_DEVICE,
                    "feature": updater.TARGET_FEATURE,
                    "source": "official manual",
                    "source_urls": ["https://example.invalid/manual"],
                    "known_controls": "keep these notes",
                    "qualification": "keep this qualification",
                    "status": selected_status,
                },
                {"device": "another device", "feature": "more research", "status": "untouched"},
            ],
            "other": {"preserve": True},
        }
        return json.dumps(state, ensure_ascii=False, indent=2) + "\n"

    def test_only_selected_string_bytes_change(self) -> None:
        source = self.fixture()
        state = json.loads(source)
        old = state["next_research"][1]["status"]
        expected = source.replace(
            json.dumps(old, ensure_ascii=False),
            json.dumps(updater.REPLACEMENT, ensure_ascii=False),
            1,
        )
        changed, index, selected = updater.updated_text(source)
        self.assertEqual(index, 1)
        self.assertEqual(selected, old)
        self.assertEqual(changed, expected)
        result = json.loads(changed)
        self.assertEqual(result["current_checkpoint"], {"name": "Tesselator", "preserve": True})
        self.assertEqual(result["continuation_cursor"], {"name": "HeadRush Prime", "preserve": True})
        self.assertEqual(result["updated"], "2026-12-02")
        self.assertEqual(result["next_research"][0]["status"], "untouched")
        self.assertEqual(result["next_research"][2]["status"], "untouched")
        target = result["next_research"][1]
        self.assertEqual(target["known_controls"], "keep these notes")
        self.assertEqual(target["qualification"], "keep this qualification")

    def test_duplicate_matches_fail_closed(self) -> None:
        source = self.fixture()
        state = json.loads(source)
        state["next_research"].append(dict(state["next_research"][1]))
        with self.assertRaisesRegex(ValueError, "found 2"):
            updater.updated_text(json.dumps(state, ensure_ascii=False))

    def test_completed_item_is_idempotent(self) -> None:
        source = self.fixture(selected_status=updater.REPLACEMENT)
        changed, index, selected = updater.updated_text(source)
        self.assertEqual(index, 1)
        self.assertEqual(selected, updater.REPLACEMENT)
        self.assertEqual(changed, source)


if __name__ == "__main__":
    unittest.main()
