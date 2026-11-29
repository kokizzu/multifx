import unittest

from publish_checkpoint import rebase_zero_context_patch


class ZeroContextPatchRebaseTests(unittest.TestCase):
    def test_insertion_ignores_unselected_worktree_line_offset(self):
        patch = """diff --git a/example.py b/example.py
index 1234567..7654321 100644
--- a/example.py
+++ b/example.py
@@ -10,0 +20,2 @@
+first
+second
"""
        rebased = rebase_zero_context_patch(patch)
        self.assertIn("@@ -10,0 +11,2 @@", rebased)

    def test_multiple_hunks_account_for_selected_changes_only(self):
        patch = """diff --git a/example.py b/example.py
index 1234567..7654321 100644
--- a/example.py
+++ b/example.py
@@ -10,0 +20,2 @@
+first
+second
@@ -40,2 +52 @@
-old first
-old second
+replacement
@@ -70 +81,0 @@
-removed
"""
        rebased = rebase_zero_context_patch(patch)
        self.assertIn("@@ -10,0 +11,2 @@", rebased)
        self.assertIn("@@ -40,2 +42 @@", rebased)
        self.assertIn("@@ -70 +70,0 @@", rebased)


if __name__ == "__main__":
    unittest.main()
