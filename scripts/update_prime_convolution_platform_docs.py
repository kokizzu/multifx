#!/usr/bin/env python3
"""Synchronize current Prime C-Verb platform coverage across project docs."""

from __future__ import annotations

import argparse
import os
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

REPLACEMENTS = {
    "brand/HEADRUSH.md": [
        (
            (
                "compressed AIFF-C and OPUS are unsupported.",
                "compressed AIFF-C remains unsupported; bounded single-stream Ogg Opus "
                "is available only in browser/WASM (mapping family 0 or 1, one to eight "
                "channels, at most 8 MiB and 10 seconds). Native/offline and Windows live "
                "Opus decoding remain unsupported.",
            ),
            "compressed AIFF-C remains unsupported; bounded single-stream\n"
            "Ogg Opus is available only in browser/WASM (mapping family 0 or 1, one to eight\n"
            "channels, at most 8 MiB and 10 seconds). Native/offline and Windows live Opus\n"
            "decoding remain unsupported. The native",
        ),
        (
            "\nSources:\n\n- [Prime model catalogue]",
            "\nWindows live WASAPI coverage is separately limited to WAV and uncompressed "
            "AIFF/AIF IRs up to two seconds and endpoint rates up to 48 kHz. The unrestricted "
            "10-second stereo profile used 15,888,856 B and missed the 2.666667 ms deadline "
            "twice in 20,000 calls, so the shorter live cap is project-specific. The dense "
            "supported two-second stereo profile uses 3,565,080 B. Four repeated Linux Release "
            "runs had zero misses and callback allocations (p95 2.9408–3.3439%; maximum "
            "66.5268–83.5459%). These processor-call results do not guarantee Windows endpoint "
            "timing; host tests and MinGW build pass, while physical endpoint playback and "
            "listening remain manual.\n\nSources:\n\n- [Prime model catalogue]",
        ),
        (
            "runs had zero misses and callback allocations",
            "runs had zero deadline misses and zero callback allocations",
        ),
    ],
    "FLAGSHIP_EFFECT_COMPARISON.md": [
        (
            ", and HeadRush Prime BBD Delay ID 147, and Fractal Formant Filter ID 43",
            ", HeadRush Prime BBD Delay ID 147, Convolution Reverb ID 58 (two-second IRs, "
            "endpoints up to 48 kHz), and Fractal Formant Filter ID 43",
        ),
        (
            "## Remaining source and routing prerequisites (rechecked 2026-12-12)\n",
            "**Prime C-Verb live-host route (2026-12-13):** The Windows host accepts WAV or "
            "uncompressed AIFF/AIF IRs up to two seconds and endpoint rates up to 48 kHz. A "
            "10-second stereo profile used 15,888,856 B and missed two callbacks in 20,000; "
            "the dense two-second stereo route uses 3,565,080 B. Four repeated 20,000-call "
            "Linux Release runs had zero misses/allocations, with p95 at 2.9408–3.3439% and "
            "maximum at 66.5268–83.5459% of the 2.666667 ms budget. This does not verify "
            "physical Windows endpoint behavior. Browser/WASM Ogg Opus is separate; native, "
            "offline, and Windows live Opus decoding remain unsupported.\n\n"
            "## Remaining source and routing prerequisites (rechecked 2026-12-12)\n",
        ),
        (
            "OPUS, compressed AIFF-C, factory IRs, and HeadRush DSP, control, and routing "
            "parity are not implemented.",
            "Browser/WASM supports bounded Ogg Opus, while native/offline and Windows live "
            "Opus decoding remain unsupported. Compressed AIFF-C, factory IRs, and HeadRush "
            "DSP, control, and routing parity are not implemented.",
        ),
        (
            "OPUS and compressed AIFF-C import, vendor DSP, and rig-switch behavior remain "
            "distinct gaps.",
            "Bounded Ogg Opus import is browser/WASM-only; native/offline and Windows live "
            "Opus decoding remain unsupported. Compressed AIFF-C import, vendor DSP, and "
            "rig-switch behavior remain distinct gaps. Windows live WAV/AIFF/AIF is capped at "
            "two-second IRs and 48 kHz endpoints; four recent processor runs had no deadline "
            "misses or callback allocations.",
        ),
        (
            "had zero misses/allocations, with p95 at",
            "had zero deadline misses and zero callback allocations, with p95 at",
        ),
        (
            "recorded zero misses/allocations across four repeated runs.",
            "recorded zero deadline misses and zero callback allocations across four repeated runs.",
        ),
        (
            "had zero misses/allocations in four repeated Linux processor runs;",
            "had zero deadline misses and zero callback allocations in four repeated Linux processor runs;",
        ),
        (
            "OPUS and compressed AIFF-C, factory IRs, and rig-switch spillover are unsupported.",
            "Bounded Ogg Opus is supported in browser/WASM only; native/offline and Windows "
            "live Opus decoding remain unsupported. Compressed AIFF-C, factory IRs, and "
            "rig-switch spillover remain unsupported. The separate Windows live WAV/AIFF/AIF "
            "route is capped at two seconds and 48 kHz endpoints.",
        ),
        (
            "Compressed AIFF-C, OPUS, and Prime IR assets are not imported.",
            "Compressed AIFF-C and Prime IR assets are not imported. Browser/WASM accepts "
            "bounded single-stream Ogg Opus (mapping family 0 or 1, one to eight channels, "
            "at most 8 MiB and 10 seconds); native/offline rejects Opus, and Windows live "
            "Opus decoding remains unsupported.",
        ),
        (
            (
                "Convolution Reverb ID 58 accepts supported one-to-eight-channel WAV and "
                "uncompressed AIFF/AIF IRs up to 10 seconds, selecting the first two channels "
                "for stereo; compressed AIFF-C and OPUS remain unsupported.",
                "Convolution Reverb ID 58 accepts supported one-to-eight-channel WAV and "
                "uncompressed AIFF/AIF IRs up to 10 seconds, selecting the first two channels "
                "for stereo; compressed AIFF-C remains unsupported; bounded Ogg Opus is "
                "supported by the browser/WASM importer only, while native/offline and Windows "
                "live Opus decoding remain unsupported. The Windows live WAV/AIFF/AIF route is "
                "capped at two seconds and 48 kHz endpoints, uses 3,565,080 B at the dense "
                "stereo maximum, and had zero misses/allocations in four repeated Linux "
                "processor runs; physical playback is unverified.",
            ),
            "Convolution Reverb ID 58 accepts supported one-to-eight-channel WAV and "
            "uncompressed AIFF/AIF IRs up to 10 seconds, selecting the first two channels "
            "for stereo; compressed AIFF-C remains unsupported; bounded Ogg Opus is "
            "supported by the "
            "browser/WASM importer only, while native/offline and Windows live Opus decoding "
            "remain unsupported. The Windows live WAV/AIFF/AIF route is capped at two seconds "
            "and 48 kHz endpoints, uses 3,565,080 B at the dense stereo maximum, and had zero "
            "deadline misses and zero callback allocations in four repeated Linux processor "
            "runs; physical playback is "
            "unverified.",
        ),
        (
            "\n\n**Evidence:** The official Downloads page lists Prime firmware/User Guide v5.2.0;",
            "\n\n**Prime C-Verb platform update (2026-12-13):** The browser/WASM importer now "
            "supports bounded single-stream Ogg Opus; this is browser decoding, not a portable "
            "native or Windows codec. The Windows WASAPI host separately accepts WAV or "
            "uncompressed AIFF/AIF IRs up to two seconds and endpoint rates up to 48 kHz. The "
            "10-second unrestricted profile used 15,888,856 B and missed two of 20,000 calls; "
            "the live cap uses 3,565,080 B for a dense two-second stereo IR and recorded zero "
            "misses/allocations across four repeated runs. Physical Windows endpoint playback "
            "remains unverified.\n\n**Evidence:** The official Downloads page lists Prime firmware/User Guide v5.2.0;",
        ),
    ],
    "EFFECTS_MATRIX.md": [
        (
            "# Effects matrix\n\n",
            "# Effects matrix\n\n"
            "**Prime C-Verb Windows live-host checkpoint (2026-12-13):** Windows WASAPI "
            "accepts local WAV or uncompressed AIFF/AIF IRs up to two seconds and endpoint "
            "rates up to 48 kHz. The unrestricted 10-second stereo profile used 15,888,856 B "
            "and missed two of 20,000 callbacks; the dense supported two-second stereo IR "
            "uses 3,565,080 B. Four repeated Linux Release runs at 48 kHz stereo/128 frames "
            "had zero deadline misses and zero callback allocations (p95 2.9408–3.3439%; "
            "maximum 66.5268–83.5459% of the 2.666667 ms budget). Browser/WASM Ogg Opus "
            "import is bounded and separate from native/offline and Windows live WAV/AIFF "
            "paths. These processor-call checks do not verify physical endpoint playback or "
            "listening.\n\n",
        ),
        (
            "The AIFF/AIF reader supports signed PCM 8/16/24/32-bit, rejects compressed AIFF-C, "
            "and bounds source duration to 10 seconds. Mono IR duplicates",
            "The AIFF/AIF reader supports signed PCM 8/16/24/32-bit, rejects compressed AIFF-C, "
            "and bounds source duration to 10 seconds. Browser/WASM separately accepts bounded "
            "single-stream Ogg Opus (mapping family 0 or 1, one to eight channels, at most 8 MiB "
            "and 10 seconds); native/offline and Windows live Opus decoding are unsupported. "
            "Windows WASAPI accepts WAV and uncompressed AIFF/AIF IRs up to two seconds and "
            "endpoint rates up to 48 kHz. Mono IR duplicates",
        ),
    ],
}


def transform(path: Path, content: str) -> tuple[str, int]:
    total = 0
    for old, new in REPLACEMENTS[path.relative_to(ROOT).as_posix()]:
        old_anchors = (old,) if isinstance(old, str) else old
        old_count = sum(content.count(anchor) for anchor in old_anchors)
        new_count = content.count(new)
        if new_count == 1 and (
            old_count == 0 or any(anchor in new for anchor in old_anchors)
        ):
            continue
        if old_count == 1 and new_count == 0 and any(
            anchor in new
            and new.split(anchor, 1)[0][:80] in content
            for anchor in old_anchors
        ):
            continue
        if old_count != 1 or new_count != 0:
            raise ValueError(
                f"{path.relative_to(ROOT)} expected one old or one updated exact anchor, "
                f"found old={old_count}, updated={new_count}: {str(old)[:90]!r}"
            )
        matching_old = next(anchor for anchor in old_anchors if content.count(anchor) == 1)
        content = content.replace(matching_old, new, 1)
        total += 1
    return content, total


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}.", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply", "verify"))
    mode = parser.parse_args().mode
    prepared: list[tuple[Path, str, int]] = []
    for relative in REPLACEMENTS:
        path = ROOT / relative
        original = path.read_text(encoding="utf-8")
        updated, count = transform(path, original)
        prepared.append((path, updated, count))
        changed = original != updated
        print(f"{relative}: {count} exact edits; {'pending' if changed else 'already applied'}")
        if mode == "verify" and changed:
            raise ValueError(f"{relative} is not synchronized to the Windows C-Verb checkpoint")
    if mode == "plan":
        print("Plan only; canonical and comparison documents are unchanged.")
        return 0
    if mode == "apply":
        for path, updated, _ in prepared:
            original = path.read_text(encoding="utf-8")
            if original != updated:
                write_atomic(path, updated)
        print("Prime C-Verb platform coverage synchronized; vendor limits remain qualified.")
    else:
        print("Prime C-Verb platform documentation is synchronized.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
