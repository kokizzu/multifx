#!/usr/bin/env python3
"""Show only exact Prime v5.2 documentation changes for publication review."""

import re
import subprocess


FILTERS = {
    "brand/HEADRUSH.md": re.compile(
        r"The exact v5\.2\.0 PDF was downloaded|The exact v5\.2\.0 guide was text-extracted|"
        r"The extracted v5\.2\.0 guide|full-text search found no|occurrence of “Splicer”|"
        r"occurrence of these model names|HeadRush Prime User Guide v5\.2\.0"
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": re.compile(
        r"Prime effect page names Kill Seq and Splicer|The full guide's parameter tables could not be inspected|"
        r"The v5\.2\.0 User Guide was text-extracted on 2026-12-04; its pp\. 22–30 contain generic block-editing guidance and no Reso Delay entry"
    ),
    "IMPLEMENTATION_CHECKLIST.md": re.compile(
        r"Checked the Prime product catalog, official v5\.1/v5\.2 firmware notes|"
        r"Audited the official Prime v3\.2\.0/v4\.0\.0 notes|"
        r"Completed the current-guide source check|"
        r"^- \[~\] \*\*HeadRush Prime — Reverb / Spring Guru|"
        r"INS-01.*v5\.2 guide was text-extracted|"
        r"VOC-06.*v5\.2 guide text is now accessible"
    ),
}
PATHS = tuple(FILTERS)


def main() -> int:
    result = subprocess.run(
        ["git", "diff", "HEAD", "--no-ext-diff", "--unified=0", "--", *PATHS],
        check=True,
        capture_output=True,
        text=True,
    )
    active_path = ""
    count = 0
    for line in result.stdout.splitlines():
        if line.startswith("+++ b/"):
            active_path = line[6:]
            print(f"===== {active_path} =====")
        elif line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
            if active_path == "brand/HEADRUSH.md" and "C-Verb" in line:
                continue
            if FILTERS[active_path].search(line[1:]):
                print(line)
                count += 1
    print(f"Prime v5.2 changed operations printed: {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
