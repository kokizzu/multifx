#!/usr/bin/env python3
"""Regression tests for Chrome DevTools startup-file readiness."""

from __future__ import annotations

import tempfile
import threading
import unittest
from pathlib import Path

from web import wait_for_devtools_port


class RunningProcess:
    def poll(self) -> None:
        return None


class ChromeStartupTests(unittest.TestCase):
    def test_waits_for_port_file_to_become_nonempty(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            active_port = Path(temporary_directory) / "DevToolsActivePort"
            active_port.write_text("", encoding="utf-8")

            def finish_port_file() -> None:
                active_port.write_text("9222\n/devtools/browser/test\n", encoding="utf-8")

            writer = threading.Timer(0.02, finish_port_file)
            writer.start()
            self.addCleanup(writer.join)

            self.assertEqual(wait_for_devtools_port(active_port, RunningProcess(), 1), 9222)


if __name__ == "__main__":
    unittest.main()
