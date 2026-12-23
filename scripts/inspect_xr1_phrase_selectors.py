from pathlib import Path


queries = {
    "scripts/checkpoint_line_selectors.py": (
        "XR1_PHRASE_LOOPER_DOUBLE_CUT_SELECTORS",
        'PARTIAL_CHECKPOINT_LINE_SELECTORS["xr1-phrase-looper-double-cut"]',
    ),
    "scripts/test_xr1_phrase_looper_double_cut_checkpoint.py": (
        "PhraseLooperDoubleCutCheckpointTests",
        "test_update_appends_checkpoint_and_preserves_independent_queues",
        "test_implementation_commit_is_found_below_later_docs_commits",
    ),
    "scripts/publish_checkpoint.py": (
        'CHECKPOINTS["xr1-phrase-looper-double-cut"]',
        "xr1-phrase-looper-double-cut",
    ),
    "scripts/publish_isolated_checkpoint.py": (
        "DOC_ONLY_CHECKPOINT_PATHS",
        'ISOLATED_CHECKPOINT_PATHS["xr1-phrase-looper-double-cut"]',
        "xr1-phrase-looper-double-cut",
    ),
}

for name, needles in queries.items():
    lines = Path(name).read_text(encoding="utf-8").splitlines()
    print(f"=== {name} ===")
    seen = set()
    for needle in needles:
        for index, line in enumerate(lines):
            if needle in line and index not in seen:
                seen.add(index)
                start = max(0, index - 4)
                end = min(len(lines), index + 42)
                print(f"--- {needle} at {index + 1} ---")
                for number in range(start, end):
                    print(f"{number + 1}: {lines[number]}")
