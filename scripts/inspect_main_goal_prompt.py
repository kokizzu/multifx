#!/usr/bin/env python3
"""Print the repository's active project requirements."""

from pathlib import Path


PROMPT = Path(__file__).resolve().parents[1] / "PROJECT_REQUIREMENTS.md"
MAX_CHARS = 30_000


def main() -> None:
    if not PROMPT.is_file():
        print(f"Prompt not found: {PROMPT}")
        return

    content = PROMPT.read_text(encoding="utf-8")
    if len(content) > MAX_CHARS:
        content = content[:MAX_CHARS]
        print(f"Showing first {MAX_CHARS} characters of {PROMPT}:")
    else:
        print(f"Contents of {PROMPT}:")
    for line_number, line in enumerate(content.splitlines(), start=1):
        print(f"{line_number:4}: {line}")


if __name__ == "__main__":
    main()
