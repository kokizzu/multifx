#!/usr/bin/env python3
"""Print bounded source examples for implementing an effect in this project."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = (
    ("include/tabletfx/effect.hpp", 180),
    ("include/tabletfx/effects/tremolo.hpp", 180),
    ("src/effects/tremolo.cpp", 220),
    ("tests/test_tremolo.cpp", 220),
)


def main() -> None:
    for relative, limit in EXAMPLES:
        path = ROOT / relative
        print(f"===== {relative} =====")
        lines = path.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines[:limit], start=1):
            print(f"{number:4}: {line}")
        if len(lines) > limit:
            print(f"... truncated after {limit} of {len(lines)} lines")


if __name__ == "__main__":
    main()

# The Stereo Filter checkpoint is intentionally included in the shared bounded
# API examples so integration code can map its project-authored controls.
from pathlib import Path as _Path

_stereo_filter_header = _Path(__file__).resolve().parents[1] / "include/tabletfx/effects/stereo_filter.hpp"
if _stereo_filter_header.is_file():
    print("===== include/tabletfx/effects/stereo_filter.hpp (bounded API example) =====")
    for _line_number, _line in enumerate(_stereo_filter_header.read_text().splitlines()[:180], 1):
        print(f"{_line_number:4}: {_line}")

_stereo_filter_source = _Path(__file__).resolve().parents[1] / "src/effects/stereo_filter.cpp"
if _stereo_filter_source.is_file():
    _source_lines = _stereo_filter_source.read_text().splitlines()
    _selected = set()
    for _index, _line in enumerate(_source_lines):
        if any(_term in _line for _term in ("parameters.", "kMinimum", "kMaximum", "bounded(")):
            _selected.update(range(max(0, _index - 1), min(len(_source_lines), _index + 2)))
    print("===== src/effects/stereo_filter.cpp (parameter bounds) =====")
    for _index in sorted(_selected):
        print(f"{_index + 1:4}: {_source_lines[_index]}")

_stereo_filter_test = _Path(__file__).resolve().parents[1] / "tests/test_stereo_filter.cpp"
if _stereo_filter_test.is_file():
    _test_lines = _stereo_filter_test.read_text().splitlines()
    print("===== tests/test_stereo_filter.cpp (test names) =====")
    for _line_number, _line in enumerate(_test_lines, 1):
        if "void test_" in _line:
            print(f"{_line_number:4}: {_line}")

_wasm_source = _Path(__file__).resolve().parents[1] / "src/web/wasm_chain.cpp"
if _wasm_source.is_file():
    _wasm_lines = _wasm_source.read_text().splitlines()
    for _label, _needle in (
        ("enable routing", "if (index == 96U)"),
        ("effect processing", "void process_effect(std::uint32_t index)"),
        ("Filter then Step Tremolo post-chain processing order", "stereo_filter_->process("),
        ("Stereo Filter configuration", "void configure_stereo_filter("),
        ("Step Tremolo enable routing", "if (index == 97U)"),
        ("Step Tremolo configuration", "void configure_step_tremolo("),
        ("Step Tremolo member", "std::unique_ptr<tabletfx::StepTremolo> step_tremolo_"),
        ("C ABI Step Tremolo export", "tf_chain_set_step_tremolo("),
        ("C ABI enable export", "tf_chain_set_enabled(void* opaque"),
        ("C ABI Stereo Filter export", "tf_chain_set_stereo_filter("),
        ("effect count", "std::size_t effect_count() const noexcept"),
    ):
        _index = next((i for i, _line in enumerate(_wasm_lines) if _needle in _line), -1)
        if _index >= 0:
            print(f"===== src/web/wasm_chain.cpp ({_label}) =====")
            for _line_index in range(max(0, _index - 4), min(len(_wasm_lines), _index + 30)):
                print(f"{_line_index + 1:4}: {_wasm_lines[_line_index]}")

_worklet_source = _Path(__file__).resolve().parents[1] / "web/audio-worklet.js"
if _worklet_source.is_file():
    _worklet_lines = _worklet_source.read_text().splitlines()
    _index = next((i for i, _line in enumerate(_worklet_lines)
                   if "_tf_chain_process_effect(this.chain, effect)" in _line), -1)
    if _index >= 0:
        print("===== web/audio-worklet.js (filter/output processing order) =====")
        for _line_index in range(max(0, _index - 4), min(len(_worklet_lines), _index + 24)):
            print(f"{_line_index + 1:4}: {_worklet_lines[_line_index]}")
from pathlib import Path as _MultiDelayPath
import re as _multi_delay_re


def _emit_multi_delay_api_context() -> None:
    """Print bounded exact Multi-Delay symbols and their call-site context."""
    for _source_name, _start, _end in (
        ("include/tabletfx/effects/multi_delay.hpp", 1, 280),
        ("src/effects/multi_delay.cpp", 125, 290),
    ):
        _source_path = _MultiDelayPath(_source_name)
        if _source_path.is_file():
            print(f"===== {_source_name} lines {_start}–{_end} =====")
            for _line_number, _source_line in enumerate(
                _source_path.read_text(encoding="utf-8").splitlines(), 1
            ):
                if _start <= _line_number <= _end:
                    print(f"{_line_number:4}: {_source_line}")
    _make_target_re = _multi_delay_re.compile(r"^([A-Za-z0-9_.-]+):(?:\s|$)")
    _makefiles = [_MultiDelayPath("Makefile"), *_MultiDelayPath("make").glob("*.mk")]
    print("===== Existing Make targets =====")
    for _makefile in _makefiles:
        if not _makefile.is_file():
            continue
        for _source_line in _makefile.read_text(encoding="utf-8").splitlines():
            _target_match = _make_target_re.match(_source_line)
            if _target_match:
                print(f"{_makefile}:{_target_match.group(1)}")
    roots = tuple(
        _MultiDelayPath(name)
        for name in ("include", "src", "web", "vendor", "third_party", "apps", "scripts", "tests")
    )
    exact = _multi_delay_re.compile(
        r"multi_delay|multi-delay|MultiDelay|MultiTapDelay|time_lfo|low_cut|tf_chain_set_multi_delay",
        _multi_delay_re.IGNORECASE,
    )
    suffixes = {
        ".h", ".hh", ".hpp", ".hxx", ".c", ".cc", ".cpp", ".cxx", ".inc", ".ipp",
        ".tpp", ".rs", ".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".html",
        ".json", ".xml", ".cmake", ".txt", ".in", ".def",
    }
    ignored = {
        ".git", "node_modules", "vendor-cache", "build", "build-web", "dist", "target",
        "cmake-build-debug", "cmake-build-release", "web-build", "out", ".cache",
    }
    candidates = []
    visited = set()
    for root in roots:
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*")):
            if path in visited or path.suffix.lower() not in suffixes:
                continue
            visited.add(path)
            if any(part in ignored for part in path.parts):
                continue
            try:
                lines = path.read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeError):
                continue
            matches = [(i, line) for i, line in enumerate(lines) if exact.search(line)]
            if matches:
                candidates.append((path, lines, matches))

    print("===== Multi-Delay exact-symbol scan (bounded) =====")
    if not candidates:
        print("No exact Multi-Delay tokens found in scanned source/resource roots.")
        return
    for path, lines, matches in candidates:
        print(f"--- {path}: {len(matches)} matching lines ---")
        # Show the whole small public header; retain every native ABI/test match
        # with tight context, while keeping large UI files to a small sample.
        selected = set()
        if path.suffix.lower() in {".h", ".hh", ".hpp", ".hxx"} and len(lines) <= 300:
            selected.update(range(len(lines)))
        else:
            limit = 50 if path.name in {"multi_delay.cpp", "wasm_chain.cpp", "test_multi_delay.cpp"} else 8
            before, after = (4, 7) if limit == 50 else (3, 4)
            for index, _ in matches[:limit]:
                selected.update(range(max(0, index - before), min(len(lines), index + after)))
        ordered = sorted(selected)[:220]
        previous = -2
        for index in ordered:
            if index > previous + 1:
                print("  …")
            print(f"  {index + 1:4}: {lines[index]}")
            previous = index

    timing_path = _MultiDelayPath("include/tabletfx/effects/delay_timing.hpp")
    if timing_path.is_file():
        timing_lines = timing_path.read_text(encoding="utf-8").splitlines()
        print("===== Multi-Delay tempo division enum/mapping =====")
        for index, line in enumerate(timing_lines):
            print(f"  {index + 1:4}: {line}")

    core_path = _MultiDelayPath("src/effects/multi_delay.cpp")
    if core_path.is_file():
        core_lines = core_path.read_text(encoding="utf-8").splitlines()
        print("===== Multi-Delay processing/read-head methods =====")
        method_windows = (
            (r"^void MultiDelay::process\b", 180),
            (r"^void MultiDelay::update_line_times\b", 55),
            (r"^float MultiDelay::read_interpolated\b", 24),
        )
        for expression, limit in method_windows:
            matcher = _multi_delay_re.compile(expression)
            for index, line in enumerate(core_lines):
                if matcher.search(line):
                    end = min(len(core_lines), index + limit)
                    print(f"--- {core_path}:{index + 1}-{end} ---")
                    for line_index in range(index, end):
                        print(f"  {line_index + 1:4}: {core_lines[line_index]}")
                    break


_emit_multi_delay_api_context()
