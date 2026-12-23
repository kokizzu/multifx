from pathlib import Path
lines = Path("scripts/publish_checkpoint.py").read_text().splitlines()
for index, line in enumerate(lines[4280:4370], 4281):
    print(f"{index}: {line}")
from pathlib import Path as _Path

_publisher = _Path(__file__).resolve().with_name("publish_checkpoint.py")
_publisher_lines = _publisher.read_text(encoding="utf-8").splitlines()
_context_ranges = []
for _index, _line in enumerate(_publisher_lines):
    if (
        _line.lstrip().startswith("def plan")
        or _line.lstrip().startswith("def stage")
        or "stage_partial_path(" in _line
        or "PARTIAL_CHECKPOINT_HUNKS" in _line
    ):
        _context_ranges.append((max(0, _index - 3), min(len(_publisher_lines), _index + 10)))
_merged_ranges = []
for _start, _end in _context_ranges:
    if _merged_ranges and _start <= _merged_ranges[-1][1]:
        _merged_ranges[-1] = (_merged_ranges[-1][0], max(_merged_ranges[-1][1], _end))
    else:
        _merged_ranges.append((_start, _end))
print("===== publish_checkpoint.py selector dispatch diagnostics =====")
for _start, _end in _merged_ranges:
    print(f"--- lines {_start + 1}-{_end} ---")
    for _line_number in range(_start, _end):
        print(f"{_line_number + 1:5d}: {_publisher_lines[_line_number]}")
