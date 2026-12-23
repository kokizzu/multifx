import json
import subprocess
from pathlib import Path


def print_function(name: str) -> None:
    lines = Path("scripts/publish_checkpoint.py").read_text(encoding="utf-8").splitlines()
    start = next((index for index, line in enumerate(lines) if line.startswith(f"def {name}(") or line.startswith(f"def {name}:") ), None)
    if start is None:
        print(f"Function not found: {name}")
        return
    end = next((index for index in range(start + 1, len(lines)) if lines[index].startswith("def ") or lines[index].startswith("class ")), len(lines))
    print(f"{name} ({start + 1}-{end}):")
    for index in range(start, end):
        print(f"{index + 1}: {lines[index]}")
    print()


def state_summary(label: str, serialized: str) -> None:
    data = json.loads(serialized)
    print(f"{label} top-level keys: {list(data)}")
    for key in ("updated", "previous_checkpoint_commit"):
        if key in data:
            print(f"{label} {key}: {data[key]}")
    for key in ("latest_audit", "previous_checkpoint", "current_checkpoint"):
        value = data.get(key)
        if isinstance(value, dict):
            print(f"{label} {key}: {json.dumps({k: value.get(k) for k in ("name", "date", "category", "picker_index", "display_number", "status") if k in value}, ensure_ascii=False)}")
    if "continuation_cursor" in data:
        print(f"{label} continuation_cursor: {json.dumps(data["continuation_cursor"], ensure_ascii=False)}")
    completed = data.get("completed_checkpoints", [])
    print(f"{label} completed_checkpoints count: {len(completed) if isinstance(completed, list) else 'malformed'}")
    if isinstance(completed, list):
        for item in completed:
            if isinstance(item, dict) and any(token in json.dumps(item, ensure_ascii=False).lower() for token in ("glooper", "fuzz")):
                print(f"{label} relevant completed: {json.dumps({k: item.get(k) for k in ("name", "date", "category", "picker_index", "display_number", "status") if k in item}, ensure_ascii=False)}")


for function in (
    "stage_checkpoint_paths",
    "verify_partial_staging",
):
    print_function(function)

source_lines = Path("scripts/publish_checkpoint.py").read_text(encoding="utf-8").splitlines()
print("Publisher imports:")
for index, line in enumerate(source_lines[:180]):
    print(f"{index + 1}: {line}")
for index, line in enumerate(source_lines):
    if "stage_checkpoint" in line and not line.startswith("def stage_checkpoint"):
        print(f"stage_checkpoint reference context at {index + 1}:")
        for offset in range(max(0, index - 4), min(len(source_lines), index + 18)):
            print(f"{offset + 1}: {source_lines[offset]}")
for script_path in Path("scripts").glob("*.py"):
    lines = script_path.read_text(encoding="utf-8").splitlines()
    for index, line in enumerate(lines):
        if "stage_checkpoint_paths" in line:
            print(f"{script_path} stage_checkpoint_paths reference at {index + 1}:")
            for offset in range(max(0, index - 3), min(len(lines), index + 8)):
                print(f"{offset + 1}: {lines[offset]}")

test_lines = Path("scripts/test_checkpoint_line_selectors.py").read_text(encoding="utf-8").splitlines()
for class_name in ("MuffFuzzResearchStateMergeTests", "MuffFuzzBrowserInsertionGuardTests"):
    start = next((index for index, line in enumerate(test_lines) if line.startswith(f"class {class_name}")), None)
    if start is None:
        continue
    end = next((index for index in range(start + 1, len(test_lines)) if test_lines[index].startswith("class ")), len(test_lines))
    print(f"{class_name} test context:")
    for index in range(start, end):
        print(f"{index + 1}: {test_lines[index]}")

base = subprocess.run(
    ["git", "show", "HEAD:research-state.json"],
    check=True,
    capture_output=True,
    text=True,
).stdout
local = Path("research-state.json").read_text(encoding="utf-8")
state_summary("BASE", base)
state_summary("LOCAL", local)
