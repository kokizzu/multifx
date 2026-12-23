from pathlib import Path

root = Path(__file__).resolve().parents[1]
fixture = root / "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/directinput/directinput_01.wav"
print(f"Guitar-TECHS fixture: {fixture}")
print(f"exists={fixture.exists()} is_file={fixture.is_file()} is_symlink={fixture.is_symlink()}")
if fixture.is_file():
    print(f"size_bytes={fixture.stat().st_size}")
elif fixture.is_symlink():
    print(f"symlink_target={fixture.resolve(strict=False)}")
queries = {
    "src/effects.cpp": ("float Delay::read_delay(", "const bool routed_path"),
    "src/web/wasm_chain.cpp": ("configure_delay_ping_pong", "configure_delay_dual", "configure_delay_multitap", "configure_delay_tape_echo", "configure_delay_tape_heads"),
}
for relative, terms in queries.items():
    path = root / relative
    lines = path.read_text().splitlines()
    print(f"===== {relative} =====")
    for term in terms:
        matches = [i for i, line in enumerate(lines) if term in line]
        print(f"--- {term} ({len(matches)} matches) ---")
        if not matches:
            continue
        for index in matches[:4]:
            first = max(0, index - 5)
            last = min(len(lines), index + (120 if relative == "web/app.js" else 25))
            print("\n".join(f"{i + 1}: {lines[i]}" for i in range(first, last)))
