"""Temporary Make-backed inspection of the exact-line checkpoint selector."""

from __future__ import annotations

import inspect

import checkpoint_line_selectors as selectors


def main() -> None:
    for name, value in inspect.getmembers(selectors):
        if name.startswith("_") or name == "inspect":
            continue
        if inspect.isfunction(value) or inspect.isclass(value):
            print(f"===== {name} =====")
            print(inspect.getsource(value))
    print("===== PARTIAL_CHECKPOINT_LINE_SELECTORS =====")
    print(repr(selectors.PARTIAL_CHECKPOINT_LINE_SELECTORS))


if __name__ == "__main__":
    main()
