#!/usr/bin/env python3
"""Generate the checked-in C ABI source for the Goose SweepDelay kernel."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "dsp" / "fractal_sweep_delay.goose"
OUTPUT_DIR = ROOT / "src" / "effects" / "generated"
OUTPUT_C = OUTPUT_DIR / "fractal_sweep_delay_goose.c"
OUTPUT_H = OUTPUT_DIR / "fractal_sweep_delay_goose.h"
EXPECTED_VERSION = "2026.5"


def compiler_candidates() -> list[Path]:
    candidates: list[Path] = []
    configured = os.environ.get("GOOSE_COMPILER")
    if configured:
        candidates.append(Path(configured))
    candidates.extend(Path("/tmp").rglob("goose"))
    unique: dict[str, Path] = {}
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
        except OSError:
            continue
        unique[str(resolved)] = resolved
    return list(unique.values())


def find_compiler() -> tuple[Path, str]:
    errors: list[str] = []
    for candidate in compiler_candidates():
        if not candidate.is_file() or not os.access(candidate, os.X_OK):
            continue
        version = subprocess.run(
            [str(candidate), "version"], capture_output=True, text=True,
            check=False, timeout=10,
        )
        help_result = subprocess.run(
            [str(candidate), "help", "c"], capture_output=True, text=True,
            check=False, timeout=10,
        )
        version_text = (version.stdout + version.stderr).strip()
        help_text = (help_result.stdout + help_result.stderr).lower()
        if version.returncode == 0 and EXPECTED_VERSION in version_text and "standalone" in help_text:
            return candidate, version_text
        errors.append(f"{candidate}: version={version_text!r}")
    detail = "; ".join(errors[:5]) or "no executable candidate found under /tmp"
    raise RuntimeError(f"Goose v{EXPECTED_VERSION} compiler is required: {detail}")


def generate(compiler: Path) -> tuple[bytes, bytes]:
    with tempfile.TemporaryDirectory(prefix="multifx-goose-sweep-generate-") as temp_name:
        temp = Path(temp_name)
        c_path = temp / OUTPUT_C.name
        h_path = temp / OUTPUT_H.name
        command = [
            str(compiler), "--standalone", "--header", str(h_path),
            "-o", str(c_path), str(SOURCE),
        ]
        result = subprocess.run(
            command, cwd=ROOT, capture_output=True, text=True,
            check=False, timeout=60,
        )
        if result.returncode != 0 or not c_path.is_file() or not h_path.is_file():
            raise RuntimeError(
                f"Goose C generation failed ({result.returncode}): "
                f"stdout={result.stdout[-500:]!r}; stderr={result.stderr[-1000:]!r}"
            )
        return c_path.read_bytes(), h_path.read_bytes()


def write_if_new_or_identical(path: Path, content: bytes) -> None:
    if path.exists():
        if path.read_bytes() != content:
            raise RuntimeError(f"refusing to replace existing nonmatching file: {path.relative_to(ROOT)}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def main() -> int:
    if not SOURCE.is_file():
        raise RuntimeError(f"missing Goose source: {SOURCE}")
    compiler, version = find_compiler()
    generated_c, generated_h = generate(compiler)
    write_if_new_or_identical(OUTPUT_C, generated_c)
    write_if_new_or_identical(OUTPUT_H, generated_h)
    print(f"Goose compiler: {version}")
    print(f"C source: {OUTPUT_C.relative_to(ROOT)} ({len(generated_c)} bytes)")
    print(f"C header: {OUTPUT_H.relative_to(ROOT)} ({len(generated_h)} bytes)")
    print("C ABI types:")
    for line in generated_h.decode("utf-8", errors="replace").splitlines()[:32]:
        print(line)
    print("Exported C ABI:")
    for line in generated_h.decode("utf-8", errors="replace").splitlines():
        if "tfx_sweep_delay_" in line:
            print(line)
    print("Generated files are unchanged or newly written; no existing file was replaced.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"generate-sweep-delay-goose: {error}", file=sys.stderr)
        raise SystemExit(1)
