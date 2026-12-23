#!/usr/bin/env python3
"""Restore the published Tremolo source, then reapply only Start Phase."""

from __future__ import annotations

import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = "src/effects/tremolo.cpp"


def head_text(path: str) -> str:
    result = subprocess.run(
        ["git", "show", f"HEAD:{path}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def function_end(source: str, signature: str) -> int:
    if source.count(signature) != 1:
        raise SystemExit(f"expected exactly one function {signature!r}")
    start = source.index(signature)
    opening = source.index("{", start + len(signature))
    depth = 0
    for index in range(opening, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return index + 1
    raise SystemExit(f"unclosed function {signature!r}")


def add_method_before(source: str, marker: str, method: str) -> str:
    if source.count(marker) != 1:
        raise SystemExit(f"expected exactly one insertion marker {marker!r}")
    return source.replace(marker, method + marker, 1)


def main() -> None:
    source = head_text(SOURCE)
    if "start_phase_degrees" in source or "Tremolo::engage()" in source:
        raise SystemExit("HEAD already contains Start Phase; refusing to rewrite")

    parameter_assignment = "    parameters_ = parameters;"
    if source.count(parameter_assignment) != 1:
        raise SystemExit("expected one Tremolo parameter assignment")
    source = source.replace(
        parameter_assignment,
        parameter_assignment
        + "\n    parameters_.start_phase_degrees = bounded("
        + "parameters_.start_phase_degrees, 0.0F, 0.0F, 360.0F);",
        1,
    )

    phase_methods = (
        "void Tremolo::set_start_phase_degrees(float degrees) noexcept {\n"
        "    parameters_.start_phase_degrees = bounded(\n"
        "        degrees, parameters_.start_phase_degrees, 0.0F, 360.0F);\n"
        "}\n\n"
        "void Tremolo::set_start_phase_on_engage(bool enabled) noexcept {\n"
        "    parameters_.start_phase_on_engage = enabled;\n"
        "}\n\n"
    )
    source = add_method_before(
        source, "void Tremolo::set_lfo_clip_percent", phase_methods
    )

    reset_signature = "void Tremolo::reset_modulation_phase() noexcept"
    end = function_end(source, reset_signature)
    start = source.index(reset_signature)
    reset_body = (
        "void Tremolo::reset_modulation_phase() noexcept {\n"
        "    set_phase_position(0.0F);\n"
        "}"
    )
    source = source[:start] + reset_body + source[end:]
    end = function_end(source, reset_signature)
    engage_and_phase = (
        "\n\nvoid Tremolo::engage() noexcept {\n"
        "    if (!parameters_.start_phase_on_engage) return;\n"
        "    const float phase = parameters_.start_phase_degrees >= 360.0F\n"
        "        ? 0.0F : parameters_.start_phase_degrees / 360.0F;\n"
        "    set_phase_position(phase);\n"
        "}\n\n"
        "void Tremolo::set_phase_position(float phase) noexcept {\n"
        "    phase_ = phase - std::floor(phase);\n"
        "    const float radians = kTwoPi * phase_;\n"
        "    sine_phase_ = std::sin(radians);\n"
        "    cosine_phase_ = std::cos(radians);\n"
        "    normalization_counter_ = 0;\n"
        "}"
    )
    source = source[:end] + engage_and_phase + source[end:]

    (ROOT / SOURCE).write_text(source, encoding="utf-8")
    print(f"Restored {SOURCE} from HEAD and reapplied Start Phase only.")


if __name__ == "__main__":
    main()
