import json
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import publish_checkpoint as publisher  # noqa: E402


def _record(name: str, index: int, *, glooper: bool = False) -> dict:
    if not glooper:
        return {
            "name": name,
            "date": "2026-11-30",
            "category": "Drive & fuzz" if index == 130 else "Reverb",
            "picker_index": index,
            "display_number": index + 1,
            "status": "Reviewed checkpoint",
        }
    return {
        "name": publisher.GLOOPER_NAME,
        "date": "2026-11-30",
        "category": "Loop & performance",
        "picker_index": 131,
        "display_number": 132,
        "official_source": {
            "title": "Tone Master Pro Glooper feature article and firmware history",
            "revision": "Glooper is listed as introduced in v1.4.71; checked 2026-11-30.",
            "urls": ["https://www.fender.com/articles/instruments/tone-master-pro-firmware-update", "https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates"],
            "qualification": "Fender qualitatively documents Glooper behavior and no numeric control table.",
        },
        "documented_controls": "Fender documents qualitative Glooper behavior and omits exact controls.",
        "project_controls": "Project-authored Two-Lane Glooper-Inspired Looper at ID 131, playback rate 0.25–4×; no Fender parity claim.",
        "verification": {
            "native": "make test-glooper passed.",
            "browser": "make web-test-glooper passed.",
            "benchmark": "make bench-glooper passed.",
            "windows": "make windows-cross-build passed.",
        },
        "status": "Automated implementation checks passed; manual listening remains.",
        "remaining": ["Human listening", "Physical device comparison"],
    }


def _base_text() -> tuple[str, dict, dict, dict]:
    fuzz = _record(publisher.GLOOPER_PREDECESSOR, 130)
    plex = _record("Fractal FM9-family Plex Verb role coverage", 129)
    cursor = {
        "task": "categorized flagship effects",
        "next_device": "Fractal FM9 Mark II Turbo",
        "next_feature": "Verify Tremolo Trigger Threshold semantics.",
        "qualification": "Preserve separate queues.",
    }
    pairs = [
        ("updated", "2026-11-30"),
        ("previous_checkpoint_commit", publisher.MUFF_FUZZ_BASE_COMMIT),
        ("latest_audit", fuzz),
        ("continuation_cursor", cursor),
        ("completed_checkpoints", [plex, fuzz]),
        ("previous_checkpoint", plex),
        ("current_checkpoint", {"name": "legacy reviewed duplicate", "picker_index": 1}),
        ("current_checkpoint", fuzz),
        ("independent_queues", {"expression_volume": "unchanged", "footswitch_display": "unchanged"}),
    ]
    encoded = []
    for key, value in pairs:
        fragment = publisher._glooper_json_fragment(value, root_indent=2)
        encoded.append(f"  {json.dumps(key)}: {fragment}")
    return "{\n" + ",\n".join(encoded) + "\n}\n", plex, fuzz, cursor


def _local_text(glooper: dict, cursor: dict) -> str:
    local_fuzz = _record(publisher.GLOOPER_PREDECESSOR, 130)
    local_fuzz["local_only_refresh"] = "must not replace the base history"
    local = {
        "updated": "2026-11-30",
        "previous_checkpoint_commit": "local-worktree-value",
        "latest_audit": glooper,
        "current_checkpoint": glooper,
        "continuation_cursor": cursor,
        "completed_checkpoints": [local_fuzz, glooper],
        "unrelated_local_queue": {"should_not_copy": True},
    }
    return json.dumps(local, ensure_ascii=False, indent=2) + "\n"


class GlooperResearchStateMergeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.base_text, self.plex, self.fuzz, self.base_cursor = _base_text()
        self.glooper = _record(publisher.GLOOPER_NAME, 131, glooper=True)
        self.cursor = {
            "task": "categorized flagship effects",
            "next_device": "HeadRush Prime",
            "next_feature": "Audit official HeadRush Prime Acoustic Sim controls.",
            "qualification": "Keep the remaining model qualifications.",
        }
        self.local_text = _local_text(self.glooper, self.cursor)

    def test_merge_adds_only_glooper_and_preserves_base_history_and_queues(self) -> None:
        merged_text = publisher.merge_glooper_research_state(
            self.base_text, self.local_text, publisher.GLOOPER_BASE_COMMIT,
        )
        merged = json.loads(merged_text)
        expected_history = [self.plex, self.fuzz, self.glooper]
        self.assertEqual(merged["completed_checkpoints"], expected_history)
        self.assertEqual(merged["latest_audit"], self.glooper)
        self.assertEqual(merged["current_checkpoint"], self.glooper)
        self.assertEqual(merged["previous_checkpoint"]["name"], publisher.GLOOPER_PREDECESSOR)
        self.assertEqual(merged["previous_checkpoint_commit"], publisher.GLOOPER_BASE_COMMIT)
        self.assertEqual(merged["continuation_cursor"], self.cursor)
        self.assertEqual(merged["independent_queues"], {"expression_volume": "unchanged", "footswitch_display": "unchanged"})
        self.assertNotIn("unrelated_local_queue", merged)
        self.assertNotIn("local_only_refresh", merged["completed_checkpoints"][1])

        base_members = publisher._root_json_members(self.base_text)
        merged_members = publisher._root_json_members(merged_text)
        base_currents = [member["value"] for member in base_members if member["key"] == "current_checkpoint"]
        merged_currents = [member["value"] for member in merged_members if member["key"] == "current_checkpoint"]
        self.assertEqual(merged_currents, [base_currents[0], self.glooper])

        patch = publisher.glooper_research_state_patch(
            self.base_text, self.local_text, publisher.GLOOPER_BASE_COMMIT,
        )
        self.assertIn("diff --git a/research-state.json b/research-state.json", patch)
        self.assertIn(publisher.GLOOPER_NAME, patch)
        self.assertNotIn("local_only_refresh", patch)

    def test_merge_rejects_unexpected_base_commit_and_cursor(self) -> None:
        with self.assertRaisesRegex(ValueError, "unexpected Glooper base commit"):
            publisher.merge_glooper_research_state(
                self.base_text, self.local_text, "0000000000000000000000000000000000000000",
            )

        wrong_cursor = dict(self.cursor, next_device="Fractal FM9 Mark II Turbo")
        with self.assertRaisesRegex(ValueError, "HeadRush Prime Acoustic Sim"):
            publisher.merge_glooper_research_state(
                self.base_text,
                _local_text(self.glooper, wrong_cursor),
                publisher.GLOOPER_BASE_COMMIT,
            )

    def test_staged_state_verifier_rejects_unrelated_mutation(self) -> None:
        merged_text = publisher.merge_glooper_research_state(
            self.base_text, self.local_text, publisher.GLOOPER_BASE_COMMIT,
        )
        mutated = json.loads(merged_text)
        mutated["independent_queues"]["expression_volume"] = "overwritten"
        with self.assertRaisesRegex(SystemExit, "deterministic Glooper merge"):
            publisher.verify_glooper_staged_research_state(
                json.dumps(mutated, ensure_ascii=False, indent=2) + "\n",
                self.base_text,
                self.local_text,
                publisher.GLOOPER_BASE_COMMIT,
            )

    def test_current_worktree_merges_against_primary_base_without_losing_history(self) -> None:
        base_commit = publisher.GLOOPER_BASE_COMMIT
        base_text = subprocess.run(
            ["git", "show", f"{base_commit}:research-state.json"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        local = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
        local_glooper = next(
            record for record in local["completed_checkpoints"]
            if record.get("name") == publisher.GLOOPER_NAME
        )
        local["latest_audit"] = dict(local_glooper)
        local["current_checkpoint"] = dict(local_glooper)
        local["continuation_cursor"] = {
            "task": "categorized flagship effects",
            "next_device": "HeadRush Prime",
            "next_feature": "Audit official HeadRush Prime Acoustic Sim controls.",
            "qualification": "Keep the remaining model qualifications.",
        }
        local_text = json.dumps(local, ensure_ascii=False, indent=2) + "\n"
        merged_text = publisher.merge_glooper_research_state(
            base_text, local_text, base_commit,
        )
        base = json.loads(base_text)
        local = json.loads(local_text)
        merged = json.loads(merged_text)
        local_glooper = [
            record for record in local["completed_checkpoints"]
            if record.get("name") == publisher.GLOOPER_NAME
        ]
        self.assertEqual(len(local_glooper), 1)
        self.assertEqual(merged["completed_checkpoints"][:-1], base["completed_checkpoints"])
        self.assertEqual(merged["completed_checkpoints"][-1], local_glooper[0])
        self.assertEqual(merged["current_checkpoint"], local["current_checkpoint"])
        self.assertEqual(merged["continuation_cursor"], local["continuation_cursor"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
