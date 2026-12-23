from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def around(relative: str, needles: tuple[str, ...], before: int = 6, after: int = 55) -> None:
    lines = (ROOT / relative).read_text(encoding="utf-8").splitlines()
    for needle in needles:
        found = [index for index, line in enumerate(lines) if needle in line]
        print(f"===== {relative}: {needle} ({len(found)} matches) =====")
        for location in found:
            start = max(0, location - before)
            end = min(len(lines), location + after)
            print("\n".join(f"{index + 1}: {lines[index]}" for index in range(start, end)))


def main() -> None:
    around("web/app.js", ("async function runPrimeBbdDelayBrowserSmokeTest",), 0, 205)
    around("web/app.js", ('playButton.addEventListener("click"',), 15, 70)


if __name__ == "__main__":
    main()
