from pathlib import Path
import json
import subprocess


path = Path("scripts/checkpoint_line_selectors.py")
lines = path.read_text(encoding="utf-8").splitlines()
begin = next(i for i, line in enumerate(lines) if 'PARTIAL_CHECKPOINT_LINE_SELECTORS["glooper"] = {' in line)
finish = max(i for i, line in enumerate(lines) if 'STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["glooper"]' in line)
for key in (
    '"scripts/web.py": (',
    '"src/web/wasm_chain.cpp": (',
    '"web/index.html": (',
):
    start = next(i for i in range(begin, finish + 1) if key in lines[i])
    end = next(i for i in range(start + 1, finish + 1) if lines[i].strip() == "),")
    print(key)
    for i in range(start, end + 1):
        print(f"{i + 1}: {lines[i]}")
for name in ("LATENCY_AND_QUALITY.md", "IMPLEMENTATION_CHECKLIST.md"):
    print(name)
    document = Path(name).read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(document) if "glooper" in line.lower() and line.startswith("## "))
    end = next((i for i in range(start + 1, len(document)) if document[i].startswith("## ")), len(document))
    for i in range(start, end):
        print(f"{i + 1}: {document[i]}")
state = json.loads(Path("research-state.json").read_text(encoding="utf-8"))
print("EFFECTS_MATRIX Glooper row repr:")
print(repr(next(line for line in Path("EFFECTS_MATRIX.md").read_text(encoding="utf-8").splitlines() if "glooper" in line.lower() and line.startswith("|"))))
print("Glooper research-state records:")
for key in ("latest_audit", "current_checkpoint", "continuation_cursor"):
    print(key)
    print(json.dumps(state.get(key), indent=2, ensure_ascii=False))
for record in state.get("completed_checkpoints", []):
    if "glooper" in json.dumps(record, ensure_ascii=False).lower():
        print("completed Glooper entry")
        print(json.dumps(record, indent=2, ensure_ascii=False))
for name in ("EFFECTS_MATRIX.md", "FLAGSHIP_EFFECT_COMPARISON.md", "IMPLEMENTATION_CHECKLIST.md", "LATENCY_AND_QUALITY.md"):
    result = subprocess.run(
        ["git", "diff", "--unified=0", "--", name],
        check=True,
        capture_output=True,
        text=True,
    )
    diff_lines = result.stdout.splitlines()
    hunks: list[list[str]] = []
    current: list[str] = []
    header: list[str] = []
    for line in diff_lines:
        if line.startswith("@@"):
            if current:
                hunks.append([*header, *current])
            header = [line]
            current = []
        elif header:
            current.append(line)
    if current:
        hunks.append([*header, *current])
    print(f"Full Glooper-related hunks: {name}")
    for hunk in hunks:
        if any("glooper" in line.lower() for line in hunk):
            print("\n".join(hunk))
