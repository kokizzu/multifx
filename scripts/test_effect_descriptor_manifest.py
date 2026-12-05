#!/usr/bin/env python3
"""Unit tests for the native effect descriptor manifest contract."""

from __future__ import annotations

import copy
import unittest

from effect_descriptor_manifest import validate_manifest


def sample_manifest() -> dict:
    return {
        "schemaVersion": 2,
        "effects": [
            {
                "id": "fast-hard-gate",
                "name": "Fast Hard Gate",
                "categoryKey": "dynamics",
                "categoryLabel": "Dynamics",
                "channelSupport": "mono-and-stereo",
                "fixedLatencyFrames": 0,
                "nativeStateBytes": 88,
                "defaultParameterSmoothingMs": 0,
                "processAllocates": False,
                "processUsesLocks": False,
                "parameters": [
                    {
                        "key": "threshold_db",
                        "label": "Threshold",
                        "unit": "dB",
                        "kind": "continuous",
                        "default": -55,
                        "minimum": -120,
                        "maximum": 0,
                        "step": 0.1,
                        "smoothing": "immediate",
                        "maximumRule": "fixed",
                        "sampleRateMaximumFraction": 0,
                        "maximumParameterKey": "",
                        "editorVisible": True,
                        "rangeCaveat": "",
                    },
                    {
                        "key": "floor_db",
                        "label": "Closed floor",
                        "unit": "dB",
                        "kind": "continuous",
                        "default": -96,
                        "minimum": -120,
                        "maximum": 0,
                        "step": 0.1,
                        "smoothing": "effect-controlled",
                        "maximumRule": "minimum-of-fixed-and-parameter",
                        "sampleRateMaximumFraction": 0,
                        "maximumParameterKey": "threshold_db",
                        "editorVisible": True,
                        "rangeCaveat": "Effective maximum is the Threshold value.",
                    },
                ],
            },
            {
                "id": "stereo-harmonic-tremolo",
                "name": "Stereo Harmonic Tremolo",
                "categoryKey": "modulation",
                "categoryLabel": "Modulation",
                "channelSupport": "mono-and-stereo",
                "fixedLatencyFrames": 0,
                "nativeStateBytes": 136,
                "defaultParameterSmoothingMs": 10,
                "processAllocates": False,
                "processUsesLocks": False,
                "parameters": [
                    {
                        "key": "crossover_hz",
                        "label": "Crossover",
                        "unit": "Hz",
                        "kind": "continuous",
                        "default": 800,
                        "minimum": 80,
                        "maximum": 6000,
                        "step": 1,
                        "smoothing": "effect-controlled",
                        "maximumRule": "minimum-of-fixed-and-sample-rate-fraction",
                        "sampleRateMaximumFraction": 0.45,
                        "maximumParameterKey": "",
                        "editorVisible": True,
                        "rangeCaveat": "",
                    }
                ],
            },
        ],
    }


class EffectDescriptorManifestTests(unittest.TestCase):
    def test_accepts_fixed_dependent_and_sample_rate_ranges(self) -> None:
        validate_manifest(sample_manifest())

    def test_rejects_duplicate_effect_ids(self) -> None:
        manifest = sample_manifest()
        manifest["effects"].append(copy.deepcopy(manifest["effects"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate effect ID"):
            validate_manifest(manifest)

    def test_rejects_out_of_range_default(self) -> None:
        manifest = sample_manifest()
        manifest["effects"][0]["parameters"][0]["default"] = -121
        with self.assertRaisesRegex(ValueError, "outside its range"):
            validate_manifest(manifest)

    def test_rejects_missing_dynamic_range_dependency(self) -> None:
        manifest = sample_manifest()
        manifest["effects"][0]["parameters"][1]["maximumParameterKey"] = "missing"
        with self.assertRaisesRegex(ValueError, "missing maximum dependency"):
            validate_manifest(manifest)

    def test_rejects_invalid_sample_rate_fraction(self) -> None:
        manifest = sample_manifest()
        manifest["effects"][1]["parameters"][0]["sampleRateMaximumFraction"] = 0
        with self.assertRaisesRegex(ValueError, "sample-rate fraction"):
            validate_manifest(manifest)

    def test_rejects_duplicate_parameter_keys(self) -> None:
        manifest = sample_manifest()
        duplicate = copy.deepcopy(manifest["effects"][0]["parameters"][0])
        manifest["effects"][0]["parameters"].append(duplicate)
        with self.assertRaisesRegex(ValueError, "duplicate parameter key"):
            validate_manifest(manifest)


if __name__ == "__main__":
    unittest.main(verbosity=2)
