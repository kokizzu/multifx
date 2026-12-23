#!/usr/bin/env python3
"""Refresh current HeadRush Prime v5.2 documentation references only."""

from pathlib import Path
import tempfile


ROOT = Path(__file__).resolve().parents[1]


def replace_once(path: Path, old: str, new: str) -> bool:
    original = path.read_text(encoding="utf-8")
    count = original.count(old)
    if count == 0:
        if new in original:
            return False
        raise SystemExit(
            f"expected source text missing in {path.relative_to(ROOT)}: {old[:120]}"
        )
    if count != 1:
        raise SystemExit(
            f"expected one source occurrence in {path.relative_to(ROOT)}, found {count}"
        )
    updated = original.replace(old, new, 1)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent, delete=False
    ) as staged:
        staged.write(updated)
        temporary = Path(staged.name)
    temporary.replace(path)
    return True


def main() -> int:
    comparison = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
    checklist = ROOT / "IMPLEMENTATION_CHECKLIST.md"

    changes = 0
    changes += replace_once(
        comparison,
        "| HeadRush Prime | The Prime effect page names Kill Seq and Splicer; the downloads page lists the v5.2.0 guide. | The full guide's parameter tables could not be inspected, so Prime-specific step counts, timing, and control ranges remain unknown. |",
        "| HeadRush Prime | Prime v4.0 notes name Kill Seq and Splicer; the v5.2.0 guide is listed. | The guide was text-extracted, but its generic pp. 22–30 contain no named model entries or parameter tables. Prime-specific step counts, timing, and control ranges remain unknown. |",
    )
    changes += replace_once(
        checklist,
        "- [ ] **HeadRush Prime — Reverb / Spring Guru; Rhythmic / Kill Seq and Splicer; Synth / named instruments and arpeggiator.**",
        "- [~] **HeadRush Prime — Reverb / Spring Guru; Rhythmic / Kill Seq and Splicer; Synth / named instruments and arpeggiator.**",
    )
    changes += replace_once(
        checklist,
        "and the linked v5.2 guide could not be inspected.",
        "the v5.2 guide was text-extracted but contains no model-specific Acoustic Sim table",
    )
    changes += replace_once(
        checklist,
        "the linked v5.2 manual was not text-readable in this source pass; no model parity is claimed.",
        "the v5.2 guide text is now accessible, but this source pass did not verify its De-Esser table; no model parity is claimed.",
    )
    print(f"Refreshed current Prime v5.2 documentation references ({changes} edits).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
