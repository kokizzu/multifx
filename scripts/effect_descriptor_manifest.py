#!/usr/bin/env python3
"""Generate or verify the browser manifest from the native descriptors."""

import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BUILD_DIR = ROOT / "build" / "effect-descriptor-manifest"
PROGRAM = BUILD_DIR / "tools" / "tabletfx_effect_descriptor_manifest"
MANIFEST = ROOT / "web" / "effect-descriptors.json"
SCHEMA_VERSION = 2


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _finite_number(value: object, field: str) -> float:
    _require(
        isinstance(value, (int, float)) and not isinstance(value, bool),
        f"{field} must be numeric",
    )
    number = float(value)
    _require(math.isfinite(number), f"{field} must be finite")
    return number


def _nonempty_string(value: object, field: str) -> str:
    _require(isinstance(value, str) and bool(value.strip()), f"{field} must be a non-empty string")
    return value


def validate_manifest(manifest: object) -> None:
    _require(isinstance(manifest, dict), "manifest must be an object")
    _require(manifest.get("schemaVersion") == SCHEMA_VERSION,
             f"manifest schemaVersion must be {SCHEMA_VERSION}")
    effects = manifest.get("effects")
    _require(isinstance(effects, list) and bool(effects), "manifest effects must be a non-empty array")

    effect_ids: set[str] = set()
    for effect in effects:
        _require(isinstance(effect, dict), "each effect must be an object")
        effect_id = _nonempty_string(effect.get("id"), "effect id")
        _require(effect_id not in effect_ids, f"duplicate effect ID: {effect_id}")
        effect_ids.add(effect_id)
        for field in ("name", "categoryKey", "categoryLabel"):
            _nonempty_string(effect.get(field), f"{effect_id}.{field}")
        _require(
            effect.get("channelSupport") in {"mono-only", "stereo-only", "mono-and-stereo"},
            f"{effect_id}.channelSupport is invalid",
        )
        for field in ("fixedLatencyFrames", "nativeStateBytes"):
            value = effect.get(field)
            _require(type(value) is int and value >= 0, f"{effect_id}.{field} must be a non-negative integer")
        smoothing_ms = _finite_number(
            effect.get("defaultParameterSmoothingMs"), f"{effect_id}.defaultParameterSmoothingMs"
        )
        _require(smoothing_ms >= 0, f"{effect_id}.defaultParameterSmoothingMs must be non-negative")
        _require(type(effect.get("processAllocates")) is bool,
                 f"{effect_id}.processAllocates must be boolean")
        _require(type(effect.get("processUsesLocks")) is bool,
                 f"{effect_id}.processUsesLocks must be boolean")

        parameters = effect.get("parameters")
        _require(isinstance(parameters, list), f"{effect_id}.parameters must be an array")
        parameter_by_key: dict[str, dict] = {}
        for parameter in parameters:
            _require(isinstance(parameter, dict), f"{effect_id} parameters must be objects")
            key = _nonempty_string(parameter.get("key"), f"{effect_id} parameter key")
            _require(key not in parameter_by_key, f"{effect_id} duplicate parameter key: {key}")
            parameter_by_key[key] = parameter
            for field in ("label", "unit"):
                _require(isinstance(parameter.get(field), str), f"{effect_id}.{key}.{field} must be a string")
            _require(parameter.get("kind") in {"continuous", "integer", "toggle", "choice"},
                     f"{effect_id}.{key}.kind is invalid")
            values = {
                field: _finite_number(parameter.get(field), f"{effect_id}.{key}.{field}")
                for field in ("default", "minimum", "maximum", "step")
            }
            _require(values["minimum"] <= values["maximum"],
                     f"{effect_id}.{key} minimum exceeds maximum")
            _require(values["minimum"] <= values["default"] <= values["maximum"],
                     f"{effect_id}.{key} default is outside its range")
            _require(values["step"] > 0, f"{effect_id}.{key}.step must be positive")
            _require(parameter.get("smoothing") in {"immediate", "effect-controlled"},
                     f"{effect_id}.{key}.smoothing is invalid")
            _require(type(parameter.get("editorVisible")) is bool,
                     f"{effect_id}.{key}.editorVisible must be boolean")
            _require(isinstance(parameter.get("rangeCaveat"), str),
                     f"{effect_id}.{key}.rangeCaveat must be a string")

            rule = parameter.get("maximumRule")
            fraction = _finite_number(
                parameter.get("sampleRateMaximumFraction"),
                f"{effect_id}.{key}.sampleRateMaximumFraction",
            )
            dependency = parameter.get("maximumParameterKey")
            _require(isinstance(dependency, str),
                     f"{effect_id}.{key}.maximumParameterKey must be a string")
            if rule == "fixed":
                _require(fraction == 0 and dependency == "",
                         f"{effect_id}.{key} fixed maximum has dynamic metadata")
            elif rule == "minimum-of-fixed-and-sample-rate-fraction":
                _require(0 < fraction <= 1 and dependency == "",
                         f"{effect_id}.{key} sample-rate fraction is invalid")
            elif rule == "minimum-of-fixed-and-parameter":
                _require(fraction == 0 and bool(dependency),
                         f"{effect_id}.{key} dependent maximum metadata is invalid")
            else:
                raise ValueError(f"{effect_id}.{key}.maximumRule is invalid")

        for key, parameter in parameter_by_key.items():
            if parameter["maximumRule"] != "minimum-of-fixed-and-parameter":
                continue
            dependency_key = parameter["maximumParameterKey"]
            dependency = parameter_by_key.get(dependency_key)
            _require(dependency is not None,
                     f"{effect_id}.{key} has missing maximum dependency {dependency_key}")
            _require(dependency["kind"] in {"continuous", "integer"},
                     f"{effect_id}.{key} maximum dependency must be numeric")


def cmake_executable() -> str:
    candidates = [shutil.which("cmake")]
    candidates.extend(shutil.which("cmake", path=path)
                      for path in ("/usr/bin:/bin", "/usr/local/bin"))
    for candidate in dict.fromkeys(value for value in candidates if value):
        result = subprocess.run([candidate, "--version"], capture_output=True, text=True)
        if result.returncode == 0:
            return candidate
    raise SystemExit("A working CMake executable was not found on the system PATH.")


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in {"update", "verify"}:
        raise SystemExit("usage: effect_descriptor_manifest.py update|verify")
    mode = sys.argv[1]
    cmake = cmake_executable()
    configure = [
        cmake, "-S", str(ROOT), "-B", str(BUILD_DIR),
        "-DCMAKE_BUILD_TYPE=Release",
    ]
    subprocess.run(configure, cwd=ROOT, check=True)
    subprocess.run([
        cmake, "--build", str(BUILD_DIR), "--config", "Release",
        "--target", "tabletfx_effect_descriptor_manifest",
    ], cwd=ROOT, check=True)
    executable = PROGRAM.with_suffix(".exe") if os.name == "nt" else PROGRAM
    generated = subprocess.run([str(executable)], cwd=ROOT, check=True,
                               capture_output=True, text=True).stdout
    try:
        parsed = json.loads(generated)
        validate_manifest(parsed)
    except (json.JSONDecodeError, ValueError) as error:
        raise SystemExit(f"native descriptor generator produced an invalid manifest: {error}")
    if mode == "update":
        temporary = MANIFEST.with_suffix(".json.tmp")
        temporary.write_text(generated, encoding="utf-8", newline="\n")
        temporary.replace(MANIFEST)
        print(f"Updated {MANIFEST.relative_to(ROOT)} from native descriptors")
        return 0
    existing = MANIFEST.read_text(encoding="utf-8")
    if existing != generated:
        raise SystemExit(
            f"{MANIFEST.relative_to(ROOT)} is stale; run `make effect-descriptor-manifest-update`"
        )
    print(f"Verified {len(parsed['effects'])} native effect descriptors against browser manifest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
