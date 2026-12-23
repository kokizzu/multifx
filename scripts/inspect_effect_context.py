#!/usr/bin/env python3
"""Print numbered repository source files for implementation review."""

from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: inspect_effect_context.py REPOSITORY_PATH[::SUBSTRING]...", file=sys.stderr)
        return 2
    for argument in sys.argv[1:]:
        relative, separator, needle = argument.partition("::")
        path = (ROOT / relative).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file():
            print(f"Refusing non-file or out-of-repository path: {argument}", file=sys.stderr)
            return 2
        print(f"===== {path.relative_to(ROOT)} =====")
        lines = path.read_text(encoding="utf-8").splitlines()
        if not separator:
            for line_number, line in enumerate(lines, 1):
                print(f"{line_number:5}: {line}")
            continue
        matches = [index for index, line in enumerate(lines) if needle.casefold() in line.casefold()]
        print(f"substring {needle!r}: {len(matches)} matching lines")
        windows: list[tuple[int, int]] = []
        for index in matches:
            start, end = max(0, index - 4), min(len(lines), index + 11)
            if windows and start <= windows[-1][1]:
                windows[-1] = (windows[-1][0], max(windows[-1][1], end))
            else:
                windows.append((start, end))
        printed = 0
        for start, end in windows:
            for index in range(start, end):
                print(f"{index + 1:5}: {lines[index]}")
                printed += 1
                if printed >= 260:
                    print("... truncated after 260 context lines")
                    break
            if printed >= 260:
                break
    return 0


if "src/effects/tremolo.cpp::void Tremolo::configure" in __import__("sys").argv:
    from pathlib import Path as _Path
    for _path, _needles, _radius in (
        ("include/tabletfx/effects/tremolo.hpp", ("set_start_phase_degrees", "void engage() noexcept"), 3),
        ("src/web/wasm_chain.cpp", ("start_phase_on_engage",), 10),
        ("web/app.js", ('selftest") === "fractal-tremolo-start-phase',), 24),
    ):
        _lines = _Path(_path).read_text(encoding="utf-8").splitlines()
        print(f"===== {_path} current context =====")
        _seen = set()
        for _index, _line in enumerate(_lines):
            if any(_needle in _line for _needle in _needles):
                _start = max(0, _index - _radius)
                _end = min(len(_lines), _index + _radius + 1)
                for _line_number in range(_start, _end):
                    print(f"{_line_number + 1:6}: {_lines[_line_number]}")

if __name__ == "__main__":
    raise SystemExit(main())
if __name__ == "__main__" and any(
    "void Tremolo::configure" in argument for argument in __import__("sys").argv[1:]
):
    from pathlib import Path as _Path

    for _path, _needles, _radius in (
        ("include/tabletfx/effects/tremolo.hpp", ("set_start_phase_degrees", "void engage() noexcept"), 4),
        ("src/web/wasm_chain.cpp", ("start_phase_on_engage",), 5),
        ("web/app.js", ("selftest") , 4),
    ):
        _lines = _Path(_path).read_text(encoding="utf-8").splitlines()
        print(f"===== {_path} current context =====")
        _seen = set()
        for _index, _line in enumerate(_lines):
            if any(_needle in _line for _needle in _needles):
                _start = max(0, _index - _radius)
                _end = min(len(_lines), _index + _radius + 1)
                if any(_previous in _seen for _previous in range(_start, _end)):
                    continue
                _seen.update(range(_start, _end))
                for _line_number in range(_start, _end):
                    print(f"{_line_number + 1:6}: {_lines[_line_number]}")
