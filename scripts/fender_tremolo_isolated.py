#!/usr/bin/env python3
"""Private-index publisher for the Fender Tremolo control checkpoint.

The reviewed plan is stored under .git so it has a deterministic location and
never becomes a worktree file. Only exact changed-line operations declared in
SELECTED_OPERATIONS can enter the temporary index. The research-state merge is
structural and byte-preserving outside the target queue status and top-level
updated date.
"""

from __future__ import annotations

import difflib
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
from typing import Iterable


EXPECTED_ORIGIN = "ssh://git@github.com/kokizzu/multifx.git"
PRIMARY_BRANCH = "main"
PLAN_RELATIVE_PATH = ".git/fender-tremolo-controls-reviewed-plan.json"
COMMIT_MESSAGE = "feat: add project-authored Fender tremolo controls"
CHECKPOINT_DEVICE = "Fender Tone Master Pro"
CHECKPOINT_FEATURE = "Tremolo LFO Clip, Duty Cycle, and Tap Division control mapping"
INSPECT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "apps/fractal_tremolo_ducking_bench.cpp",
    "include/tabletfx/effects/tremolo.hpp",
    "make/effects.mk",
    "make/research.mk",
    "research-state.json",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/tremolo.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_tremolo.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
INSPECT_MARKERS_BY_PATH = {
    "CMakeLists.txt": ("fender_tremolo", "fender-tremolo"),
    "EFFECTS_MATRIX.md": ("Tone Master Pro Standard Tremolo", "Tremolo controls"),
    "FLAGSHIP_EFFECT_COMPARISON.md": ("Tone Master Pro Standard Tremolo", "Tremolo ID 15 exposes"),
    "IMPLEMENTATION_CHECKLIST.md": ("Fender Tone Master Pro Standard Tremolo", "Tremolo LFO Clip"),
    "LATENCY_AND_QUALITY.md": ("Tone Master Pro Standard Tremolo", "Fender Tremolo controls"),
    "RESEARCH.md": ("Tone Master Pro Standard Tremolo", "Tremolo LFO Clip"),
    "apps/fractal_tremolo_ducking_bench.cpp": ("LFO Clip", "Duty Cycle", "Shape"),
    "include/tabletfx/effects/tremolo.hpp": ("shape_percent", "set_shape_percent", "shape_bend_"),
    "make/effects.mk": ("fender-tremolo-controls", "fender-tremolo-lfo-clip", "fender-tremolo-duty-cycle"),
    "make/research.mk": ("fender-tremolo-controls", "research-queue-item"),
    "scripts/run_cmake.py": ("fender-tremolo", "bench-fender-tremolo"),
    "scripts/web.py": ("fender_tremolo_controls_only", "test-fender-tremolo-controls", "fender-tremolo-controls"),
    "src/effects/tremolo.cpp": ("shape_percent", "shape_bend_", "const float shaped"),
    "src/web/wasm_chain.cpp": ("tremolo[11]", "shape_percent", "Tremolo"),
    "tests/test_tremolo.cpp": ("shape_percent", "neutral_shape", "Shape"),
    "web/app.js": ("tremolo-shape", "fender-tremolo-controls", "runFenderTremoloLfoClipBrowserSmokeTest"),
    "web/audio-worklet.js": ("tremolo[11]", "Number(tremolo[11]"),
    "web/index.html": ("tremolo-shape", "Tap Division", "Duty Cycle · project choice", "LFO Clip · project choice"),
}

# Each operation is (exact base lines, exact working-tree lines[, selected
# replacement]). Three-item entries can preserve a shared file while selecting
# only the Fender subset of a mixed edit. Every selector must match once.
SELECTED_OPERATIONS: dict[str, tuple[tuple, ...]] = {
    "EFFECTS_MATRIX.md": (((), (
        "**Current Fender Tone Master Pro Standard Tremolo checkpoint (2026-12-02):** Model Guide v1.1.100 / Rev. A p. 34 names Rate, Intensity, Tap Division, Duty Cycle, Shape, and LFO Clip but publishes no numeric bounds/defaults or curves. TabletFX's existing Modulation Tremolo ID 15 now exposes those roles with project-authored mappings: Shape 0–100% (50% neutral), Duty 5–95% (50% default), 11 beat divisions, and LFO Clip 0–100% (0% default). Native tests, local guitar-DI browser/WASM Play, and Windows MinGW build pass; native/browser storage is 160/136 B, fixed added latency is zero, callback processing allocates no memory, and isolated Ryzen 9 5950X maximum is 1.5964% of the 2.6667 ms budget. No Fender settings/DSP/sound parity is claimed; manual listening and device measurements remain open. [Fender Model Guide](https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf) · [Firmware history](https://support.fender.com/hc/en-gb/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates)\n",
    )),),
    "IMPLEMENTATION_CHECKLIST.md": (((), (
        "\n",
        "## Fender Tone Master Pro Standard Tremolo controls (2026-12-02)\n",
        "\n",
        "- [x] Add categorized Shape, Duty Cycle, Tap Division, and LFO Clip controls to the existing Modulation Tremolo at ID 15. The Model Guide v1.1.100 / Rev. A p. 34 names Rate, Intensity, Tap Division, Duty Cycle, Shape, and LFO Clip but publishes no ranges/defaults/curves. Native tests and local prerecorded guitar-DI browser Play verify neutral defaults, distinct Shape/Clip/Duty output, tap tempo mapping, repeat reset, exact bypass, zero fixed latency, and effect memory. Windows MinGW cross-build passes; the Ryzen 9 5950X benchmark's highest sampled maximum is 1.5964% of the 2.667 ms callback budget. All mappings, bounds, defaults, and DSP are project-authored; no Fender parity is claimed.\n",
        "- [ ] Human listening, hardware comparison, installed firmware, and target-device timing remain open. Step Tremolo at ID 97 is a separate effect and remains a distinct control-table gap.\n",
    )),),
    "apps/fractal_tremolo_ducking_bench.cpp": (
        (("void run_profile(std::string_view name, float ducking_amount) {\n",), (
            "void run_profile(std::string_view name, float ducking_amount,\n",
            "                 bool start_phase_on_engage = false,\n",
            "                 tabletfx::TremoloWaveform waveform =\n",
            "                     tabletfx::TremoloWaveform::Sine,\n",
            "                 float lfo_clip_percent = 0.0F,\n",
            "                 float duty_cycle_percent = 50.0F,\n",
            "                 float shape_percent = 50.0F) {\n",
        ), (
            "void run_profile(std::string_view name, float ducking_amount,\n",
            "                 tabletfx::TremoloWaveform waveform =\n",
            "                     tabletfx::TremoloWaveform::Sine,\n",
            "                 float lfo_clip_percent = 0.0F,\n",
            "                 float duty_cycle_percent = 50.0F,\n",
            "                 float shape_percent = 50.0F) {\n",
        )),
        ((), (
            "    parameters.waveform = waveform;\n",
            "    parameters.lfo_clip_percent = lfo_clip_percent;\n",
            "    parameters.duty_cycle_percent = duty_cycle_percent;\n",
            "    parameters.shape_percent = shape_percent;\n",
            "    parameters.start_phase_degrees = 180.0F;\n",
            "    parameters.start_phase_on_engage = start_phase_on_engage;\n",
        ), (
            "    parameters.waveform = waveform;\n",
            "    parameters.lfo_clip_percent = lfo_clip_percent;\n",
            "    parameters.duty_cycle_percent = duty_cycle_percent;\n",
            "    parameters.shape_percent = shape_percent;\n",
        )),
        ((), (
            '    run_profile("Start Phase", 0.0F, true);\n',
            '    run_profile("Sine LFO Clip 0%", 0.0F, false,\n',
            "                tabletfx::TremoloWaveform::Sine, 0.0F);\n",
            '    run_profile("LFO Clip 100%", 0.0F, false,\n',
            "                 tabletfx::TremoloWaveform::Sine, 100.0F);\n",
            '    run_profile("Square Duty Cycle 50%", 0.0F, false,\n',
            "                tabletfx::TremoloWaveform::Square, 0.0F, 50.0F);\n",
            '    run_profile("Square Duty Cycle 95%", 0.0F, false,\n',
            "                 tabletfx::TremoloWaveform::Square, 0.0F, 95.0F);\n",
            '    run_profile("Sine Shape 50%", 0.0F, false,\n',
            "                 tabletfx::TremoloWaveform::Sine, 0.0F, 50.0F, 50.0F);\n",
            '    run_profile("Sine Shape 0%", 0.0F, false,\n',
            "                 tabletfx::TremoloWaveform::Sine, 0.0F, 50.0F, 0.0F);\n",
            '    run_profile("Sine Shape 100%", 0.0F, false,\n',
            "                 tabletfx::TremoloWaveform::Sine, 0.0F, 50.0F, 100.0F);\n",
        ), (
            '    run_profile("Sine LFO Clip 0%", 0.0F,\n',
            "                tabletfx::TremoloWaveform::Sine, 0.0F);\n",
            '    run_profile("LFO Clip 100%", 0.0F,\n',
            "                 tabletfx::TremoloWaveform::Sine, 100.0F);\n",
            '    run_profile("Square Duty Cycle 50%", 0.0F,\n',
            "                tabletfx::TremoloWaveform::Square, 0.0F, 50.0F);\n",
            '    run_profile("Square Duty Cycle 95%", 0.0F,\n',
            "                 tabletfx::TremoloWaveform::Square, 0.0F, 95.0F);\n",
            '    run_profile("Sine Shape 50%", 0.0F,\n',
            "                 tabletfx::TremoloWaveform::Sine, 0.0F, 50.0F, 50.0F);\n",
            '    run_profile("Sine Shape 0%", 0.0F,\n',
            "                 tabletfx::TremoloWaveform::Sine, 0.0F, 50.0F, 0.0F);\n",
            '    run_profile("Sine Shape 100%", 0.0F,\n',
            "                 tabletfx::TremoloWaveform::Sine, 0.0F, 50.0F, 100.0F);\n",
        )),
    ),
    "make/effects.mk": (((), (
        "\n", ".PHONY: web-test-fender-tremolo-controls\n",
        "web-test-fender-tremolo-controls: web-build\n",
        "\t$(PYTHON) scripts/web.py test-fender-tremolo-controls\n", "\n",
        ".PHONY: web-test-pitch-sequence-glide\n",
        "web-test-pitch-sequence-glide: web-build\n",
        "\t$(PYTHON) scripts/web.py test-pitch-sequence-glide\n", "\n",
        ".PHONY: inspect-pitch-sequencer-glide-context\n",
        "inspect-pitch-sequencer-glide-context:\n",
        "\t$(PYTHON) scripts/inspect_effect_context.py 'web/app.js::get(\"selftest\") === \"pitch-sequence-glide\"' 'web/app.js::get(\"selftest\") === \"fender-tremolo-controls\"' 'web/app.js::testResult.dataset.status' 'scripts/web.py::if result.get(\"status\") != \"passed\"'\n",
        "\n", ".PHONY: inspect-fender-tremolo-control-context\n",
        "inspect-fender-tremolo-control-context:\n",
        "\t$(PYTHON) scripts/inspect_effect_context.py 'tests/test_tremolo.cpp::void test_lfo_clip_shape_and_default_identity' 'tests/test_tremolo.cpp::LFO clip' 'tests/test_tremolo.cpp::clipped_samples'\n",
    ), (
        "\n", ".PHONY: web-test-fender-tremolo-controls\n",
        "web-test-fender-tremolo-controls: web-build\n",
        "\t$(PYTHON) scripts/web.py test-fender-tremolo-controls\n", "\n",
        ".PHONY: inspect-fender-tremolo-control-context\n",
        "inspect-fender-tremolo-control-context:\n",
        "\t$(PYTHON) scripts/inspect_effect_context.py 'tests/test_tremolo.cpp::void test_lfo_clip_shape_and_default_identity' 'tests/test_tremolo.cpp::LFO clip' 'tests/test_tremolo.cpp::clipped_samples'\n",
    )),),
    "make/research.mk": (((), (
        "## Verify, preview, and apply byte-preserving research-state queue updates.\n",
        ".PHONY: plan-tremolo-research-queue apply-tremolo-research-queue test-research-queue-item\n",
        "plan-tremolo-research-queue:\n",
        "\t$(PYTHON) scripts/update_research_queue_item.py plan\n", "\n",
        "apply-tremolo-research-queue:\n",
        "\t$(PYTHON) scripts/update_research_queue_item.py apply\n", "\n",
        "test-research-queue-item:\n",
        "\t$(PYTHON) scripts/test_research_queue_item.py\n", "\n",
        ".PHONY: inspect-fender-tremolo-isolated-inputs inspect-fender-tremolo-metrics plan-fender-tremolo-controls publish-fender-tremolo-controls test-fender-tremolo-isolated-publisher\n",
        "inspect-fender-tremolo-isolated-inputs:\n",
        "\t$(PYTHON) scripts/fender_tremolo_isolated.py inspect\n", "\n",
        "inspect-fender-tremolo-metrics:\n",
        "\t$(PYTHON) scripts/fender_tremolo_isolated.py metrics\n", "\n",
        "plan-fender-tremolo-controls:\n",
        "\t$(PYTHON) scripts/fender_tremolo_isolated.py plan\n", "\n",
        "publish-fender-tremolo-controls:\n",
        "\t$(PYTHON) scripts/fender_tremolo_isolated.py publish\n", "\n",
        "test-fender-tremolo-isolated-publisher:\n",
        "\t$(PYTHON) scripts/test_fender_tremolo_isolated.py\n",
    ), (
        "## Verify, preview, and apply byte-preserving research-state queue updates.\n",
        ".PHONY: plan-tremolo-research-queue apply-tremolo-research-queue test-research-queue-item\n",
        "plan-tremolo-research-queue:\n",
        "\t$(PYTHON) scripts/update_research_queue_item.py plan\n", "\n",
        "apply-tremolo-research-queue:\n",
        "\t$(PYTHON) scripts/update_research_queue_item.py apply\n", "\n",
        "test-research-queue-item:\n",
        "\t$(PYTHON) scripts/test_research_queue_item.py\n", "\n",
        ".PHONY: plan-fender-tremolo-controls publish-fender-tremolo-controls test-fender-tremolo-isolated-publisher\n",
        "plan-fender-tremolo-controls:\n",
        "\t$(PYTHON) scripts/fender_tremolo_isolated.py plan\n", "\n",
        "publish-fender-tremolo-controls:\n",
        "\t$(PYTHON) scripts/fender_tremolo_isolated.py publish\n", "\n",
        "test-fender-tremolo-isolated-publisher:\n",
        "\t$(PYTHON) scripts/test_fender_tremolo_isolated.py\n",
    )),),
    "scripts/web.py": (
        (("                 fender_tremolo_lfo_clip_only: bool = False,\n",), (
            "                  pitch_sequence_glide_only: bool = False,\n",
            "                  fender_tremolo_controls_only: bool = False,\n",
            "                  fender_tremolo_lfo_clip_only: bool = False,\n",
        ), (
            "                  fender_tremolo_controls_only: bool = False,\n",
            "                  fender_tremolo_lfo_clip_only: bool = False,\n",
        )),
        ((), (
            "        elif pitch_sequence_glide_only:\n",
            '            url = base_url + "/web/index.html?selftest=pitch-sequence-glide"\n',
            "        elif fender_tremolo_controls_only:\n",
            '            url = base_url + "/web/index.html?selftest=fender-tremolo-controls"\n',
        ), (
            "        elif fender_tremolo_controls_only:\n",
            '            url = base_url + "/web/index.html?selftest=fender-tremolo-controls"\n',
        )),
        ((), (
            '        "test-pitch-sequence-glide",\n',
            '        "test-fender-tremolo-controls",\n',
        ), ('        "test-fender-tremolo-controls",\n',)),
        ((), (
            '    elif action == "test-pitch-sequence-glide":\n',
            "        browser_test(pitch_sequence_glide_only=True)\n",
            '    elif action == "test-fender-tremolo-controls":\n',
            "        browser_test(fender_tremolo_controls_only=True)\n",
        ), (
            '    elif action == "test-fender-tremolo-controls":\n',
            "        browser_test(fender_tremolo_controls_only=True)\n",
        )),
    ),
    "src/effects/tremolo.cpp": (
        ((), ("    parameters.shape_percent = bounded(parameters.shape_percent, 50.0F,\n",
                 "                                        0.0F, 100.0F);\n")),
        ((), ("    shape_bend_ = (parameters_.shape_percent - 50.0F) / 50.0F;\n",)),
        ((), ("}\n", "\n", "void Tremolo::set_shape_percent(float shape_percent) noexcept {\n",
                 "    parameters_.shape_percent = bounded(shape_percent,\n",
                 "                                        parameters_.shape_percent,\n",
                 "                                        0.0F, 100.0F);\n",
                 "    shape_bend_ = (parameters_.shape_percent - 50.0F) / 50.0F;\n")),
        ((), ("        if (shape_bend_ != 0.0F &&\n",
                 "            parameters_.waveform != TremoloWaveform::Square) {\n",
                 "            const float unipolar = 0.5F * (waveform_value + 1.0F);\n",
                 "            const float shaped = unipolar + shape_bend_ * unipolar *\n",
                 "                                                (1.0F - unipolar);\n",
                 "            waveform_value = 2.0F * shaped - 1.0F;\n", "        }\n")),
    ),
    "src/web/wasm_chain.cpp": (
        (("                           std::uint32_t start_phase_on_engage) noexcept {\n",),
         ("                            std::uint32_t start_phase_on_engage,\n",
          "                            float shape_percent) noexcept {\n",)),
        ((), ("        tremolo->set_shape_percent(shape_percent);\n",)),
        (("    std::uint32_t start_phase_on_engage) noexcept {\n",),
         ("    std::uint32_t start_phase_on_engage, float shape_percent) noexcept {\n",)),
        (("                                            start_phase_on_engage);\n",),
         ("                                            start_phase_on_engage,\n",
          "                                            shape_percent);\n",)),
    ),
    "tests/test_tremolo.cpp": (((), (
        "\n", "    tabletfx::Tremolo neutral_shape(8000.0F, parameters);\n",
        "    neutral_shape.set_shape_percent(50.0F);\n",
        "    std::vector<float> neutral_shape_samples(8000, 1.0F);\n",
        "    neutral_shape.process(neutral_shape_samples, 1);\n",
        "    require(neutral_shape_samples == unmodified_samples,\n",
        '            "50 percent Shape changed the existing sine waveform");\n', "\n",
        "    tabletfx::TremoloParameters low_shape_parameters = parameters;\n",
        "    low_shape_parameters.shape_percent = 0.0F;\n",
        "    tabletfx::Tremolo low_shape(8000.0F, low_shape_parameters);\n",
        "    std::vector<float> low_shape_samples(8000, 1.0F);\n",
        "    tabletfx::TremoloParameters high_shape_parameters = parameters;\n",
        "    high_shape_parameters.shape_percent = 100.0F;\n",
        "    tabletfx::Tremolo high_shape(8000.0F, high_shape_parameters);\n",
        "    std::vector<float> high_shape_samples(8000, 1.0F);\n",
        "    const auto allocations_before_shape = allocation_count.load();\n",
        "    low_shape.process(low_shape_samples, 1);\n",
        "    high_shape.process(high_shape_samples, 1);\n",
        "    const auto allocations_after_shape = allocation_count.load();\n",
        "    require(low_shape_samples != unmodified_samples &&\n",
        "                high_shape_samples != unmodified_samples &&\n",
        "                low_shape_samples != high_shape_samples,\n",
        '            "project Shape curve settings did not independently change the sine waveform");\n',
        "    require(allocations_after_shape == allocations_before_shape,\n",
        '            "Tremolo Shape processing allocated memory");\n', "\n",
        "    tabletfx::TremoloParameters bounded_shape_parameters = parameters;\n",
        "    bounded_shape_parameters.shape_percent = 150.0F;\n",
        "    tabletfx::Tremolo bounded_shape(8000.0F, bounded_shape_parameters);\n",
        "    require(bounded_shape.parameters().shape_percent == 100.0F,\n",
        '            "Tremolo constructor did not clamp Shape to 100 percent");\n',
        "    bounded_shape.set_shape_percent(-10.0F);\n",
        "    require(bounded_shape.parameters().shape_percent == 0.0F,\n",
        '            "Tremolo setter did not clamp Shape to zero percent");\n',
        "    bounded_shape.set_shape_percent(std::numeric_limits<float>::quiet_NaN());\n",
        "    require(bounded_shape.parameters().shape_percent == 0.0F,\n",
        '            "non-finite Shape did not retain the last valid setting");\n', "\n",
        "    tabletfx::TremoloParameters square_shape_parameters = parameters;\n",
        "    square_shape_parameters.waveform = tabletfx::TremoloWaveform::Square;\n",
        "    tabletfx::Tremolo square_neutral(8000.0F, square_shape_parameters);\n",
        "    square_shape_parameters.shape_percent = 0.0F;\n",
        "    tabletfx::Tremolo square_bent(8000.0F, square_shape_parameters);\n",
        "    std::vector<float> square_neutral_samples(8000, 1.0F);\n",
        "    std::vector<float> square_bent_samples(8000, 1.0F);\n",
        "    square_neutral.process(square_neutral_samples, 1);\n",
        "    square_bent.process(square_bent_samples, 1);\n",
        "    require(square_neutral_samples == square_bent_samples,\n",
        '            "Shape changed Square tremolo, whose duty is controlled separately");\n',
    )),),
    "web/audio-worklet.js": (
        (("      const tremolo = parameters.tremolo || [5, 0.5, 0, 0, 120, 1, 0, 50, 0, 0, 0];\n",),
         ("      const tremolo = parameters.tremolo || [5, 0.5, 0, 0, 120, 1, 0, 50, 0, 0, 0, 50];\n",)),
        ((), ("        Number(tremolo[11] ?? 50),\n",)),
    ),
    "web/app.js": (
        ((), ("const tremoloShape = document.querySelector(\"#tremolo-shape-percent\");\n",
              "const tremoloShapeValue = document.querySelector(\"#tremolo-shape-value\");\n")),
        ((), (
            '        if (new URLSearchParams(location.search).get("selftest") === "pitch-sequence-glide") {\n',
            '          testResult.textContent = "Checking project-authored Pitch Sequence Glide 0 ms and 80 ms on local guitar audio…";\n',
            '          const focusedReport = await runPitchSequenceGlideBrowserRegressionSmokeTest(\n',
            '            reference, captureView, captureBuffer,\n',
            '          );\n',
            '          testResult.dataset.status = "passed";\n',
            '          testResult.textContent = JSON.stringify(focusedReport);\n',
            '          document.title = "PASS · TabletFX Pitch Sequence Glide browser test";\n',
            '          return;\n',
            '        }\n',
            '        if (new URLSearchParams(location.search).get("selftest") === "fender-tremolo-controls") {\n',
            '          testResult.textContent = "Checking project-authored Tremolo LFO Clip, Square Duty Cycle, and Tap Division with local guitar audio…";\n',
            '          const tremoloLfoClipSmoke = await runFenderTremoloLfoClipBrowserSmokeTest(\n',
            '            reference, captureView, captureBuffer,\n',
            '          );\n',
            '          const tremoloDutyCycleSmoke = await runFenderTremoloDutyCycleBrowserSmokeTest(\n',
            '            reference, captureView, captureBuffer,\n',
            '          );\n',
            '          const focusedReport = {\n',
            '            result: "passed",\n',
            '            browser: navigator.userAgent,\n',
            '            sampleRate: audioContext.sampleRate,\n',
            '            channels: reference.channels,\n',
            '            frames: reference.frames,\n',
            '            tremoloLfoClip: tremoloLfoClipSmoke,\n',
            '            tremoloDutyCycle: tremoloDutyCycleSmoke,\n',
            '          };\n',
            '          testResult.dataset.status = "passed";\n',
            '          testResult.textContent = JSON.stringify(focusedReport);\n',
            '          document.title = "PASS · TabletFX Tremolo controls browser test";\n',
            '          return;\n',
            '        }\n',
        ), (
            '        if (new URLSearchParams(location.search).get("selftest") === "fender-tremolo-controls") {\n',
            '          testResult.textContent = "Checking project-authored Tremolo LFO Clip, Square Duty Cycle, and Tap Division with local guitar audio…";\n',
            '          const tremoloLfoClipSmoke = await runFenderTremoloLfoClipBrowserSmokeTest(\n',
            '            reference, captureView, captureBuffer,\n',
            '          );\n',
            '          const tremoloDutyCycleSmoke = await runFenderTremoloDutyCycleBrowserSmokeTest(\n',
            '            reference, captureView, captureBuffer,\n',
            '          );\n',
            '          const focusedReport = {\n',
            '            result: "passed",\n',
            '            browser: navigator.userAgent,\n',
            '            sampleRate: audioContext.sampleRate,\n',
            '            channels: reference.channels,\n',
            '            frames: reference.frames,\n',
            '            tremoloLfoClip: tremoloLfoClipSmoke,\n',
            '            tremoloDutyCycle: tremoloDutyCycleSmoke,\n',
            '          };\n',
            '          testResult.dataset.status = "passed";\n',
            '          testResult.textContent = JSON.stringify(focusedReport);\n',
            '          document.title = "PASS · TabletFX Tremolo controls browser test";\n',
            '          return;\n',
            '        }\n',
        )),
    ),
    "web/index.html": (
        (("      <p class=\"hint\">The Fender Tone Master Pro Model Guide v1.1.100 / Rev. A, p. 34, lists LFO Clip and describes it as adjusting the tremolo signal's clipping percentage; it does not publish a numeric range, default, or clipping curve. This project-authored control maps 0–100% to symmetric hard clipping of the normalized bipolar LFO, with the threshold moving from 100% to 50% of its peak and the clipped wave normalized back to full range. Zero preserves the existing waveform. The same guide lists Duty Cycle as the percentage of time the signal is on, but gives no bounds, default, or interaction with Shape. TabletFX exposes a separate project-authored 5–95% Duty control, default 50%, on Square waveform only; other shapes ignore it. These are independent project mappings, not claims about Fender's internal behavior or sound.</p>\n",),
         ("      <p class=\"hint\">The Fender Tone Master Pro Model Guide v1.1.100 / Rev. A, p. 34, lists Tap Division (tempo subdivision), Duty Cycle (time on), Shape (tremolo waveform), and LFO Clip (signal clipping percentage). It gives no numeric ranges, defaults, curves, or Shape/Duty interaction. TabletFX's project choices include Tap Division subdivisions, Duty Cycle 5–95% (default 50%, Square only), Shape 0–100% (default 50%, Sine/Triangle only), and LFO Clip 0–100% (default 0%). Shape bends the normalized LFO curve; 50% preserves the current waveform exactly. LFO Clip uses symmetric hard clipping with the threshold moving from 100% to 50% of the peak, then normalizes the clipped wave. These are project mappings, not claims about Fender's internal behavior or sound.</p>\n",)),
        (("          <span>Beats per cycle</span>\n", "          <select id=\"tremolo-beats-per-cycle\"><option value=\"0.25\">1/16 note</option><option value=\"0.5\">1/8 note</option><option value=\"1\" selected>Quarter note</option><option value=\"2\">Half note</option><option value=\"4\">Whole note</option></select>\n"),
         ("          <span>Tap Division · project choices</span>\n", "          <select id=\"tremolo-beats-per-cycle\"><option value=\"0.166667\">1/16 triplet</option><option value=\"0.25\">1/16 note</option><option value=\"0.333333\">1/8 triplet</option><option value=\"0.375\">Dotted 1/16</option><option value=\"0.5\">1/8 note</option><option value=\"0.666667\">1/4 triplet</option><option value=\"0.75\">Dotted 1/8</option><option value=\"1\" selected>Quarter note</option><option value=\"1.5\">Dotted quarter</option><option value=\"2\">Half note</option><option value=\"4\">Whole note</option></select>\n")),
        (("          <span>LFO Clip · project-authored</span>\n",), ("          <span>LFO Clip · project choice 0–100%</span>\n",)),
        (("        <label class=\"mix-control\" for=\"tremolo-duty-percent\">\n", "          <span>Duty Cycle · project range 5–95% · Square only</span>\n"),
         ("        <label class=\"mix-control\" for=\"tremolo-shape-percent\">\n", "          <span>Shape · project choice 0–100% · Sine/Triangle only</span>\n", "          <output id=\"tremolo-shape-value\" for=\"tremolo-shape-percent\">50%</output>\n", "          <input id=\"tremolo-shape-percent\" type=\"range\" min=\"0\" max=\"100\" step=\"1\" value=\"50\">\n", "        </label>\n", "        <label class=\"mix-control\" for=\"tremolo-duty-percent\" hidden>\n", "          <span>Duty Cycle · project choice 5–95% · Square only</span>\n")),
    ),
}

SELECTED_INSERTIONS: dict[str, tuple[tuple[str, tuple[str, ...]], ...]] = {
    "include/tabletfx/effects/tremolo.hpp": (
        ("    float lfo_clip_percent = 0.0F;\n", (
            "    // Project-authored curve bend; 50% preserves the current waveform exactly.\n",
            "    float shape_percent = 50.0F;\n",
        )),
        ("    void set_lfo_clip_percent(float clip_percent) noexcept;\n", (
            "    void set_shape_percent(float shape_percent) noexcept;\n",
        )),
        ("    std::size_t duty_cycle_ramp_remaining_ = 0;\n", (
            "    float shape_bend_ = 0.0F;\n",
        )),
    ),
}

SELECTED_REGIONS: dict[str, tuple[tuple[str, str | None], ...]] = {
    "LATENCY_AND_QUALITY.md": ((
        "## Fender Tone Master Pro Standard Tremolo control coverage (2026-12-02)",
        "__next_heading__",
    ),),
    "RESEARCH.md": ((
        "## Fender Tone Master Pro Standard Tremolo — project-authored control-role coverage (2026-12-02)",
        "Sources: [Tone Master Pro Model Guide v1.1.100 / Rev. A]",
    ),),
}
WHOLE_NEW_FILES: tuple[str, ...] = (
    "scripts/update_research_queue_item.py",
    "scripts/test_research_queue_item.py",
    "scripts/fender_tremolo_isolated.py",
    "scripts/test_fender_tremolo_isolated.py",
)


class PlanError(RuntimeError):
    pass


def run_git(repo: Path, *args: str, env: dict[str, str] | None = None,
            check: bool = True) -> str:
    completed = subprocess.run(
        ["git", *args], cwd=repo, env=env, check=False,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    if check and completed.returncode != 0:
        raise PlanError(
            f"git {' '.join(args)} failed ({completed.returncode}): "
            f"{completed.stderr.decode(errors='replace').strip()}"
        )
    return completed.stdout.decode(errors="surrogateescape")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_json(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def index_path(repo: Path) -> Path:
    git_dir = Path(run_git(repo, "rev-parse", "--absolute-git-dir").strip())
    return git_dir / "index"


def index_hash(repo: Path) -> str:
    path = index_path(repo)
    return sha256_bytes(path.read_bytes()) if path.exists() else "missing"


def verify_repository(repo: Path, expected_origin: str, *, synthetic: bool = False) -> tuple[str, str]:
    branch = run_git(repo, "branch", "--show-current").strip()
    if branch != PRIMARY_BRANCH:
        raise PlanError(f"refusing branch {branch!r}; expected {PRIMARY_BRANCH!r}")
    origin = run_git(repo, "remote", "get-url", "origin").strip()
    if origin != expected_origin:
        raise PlanError(f"origin mismatch: {origin!r}")
    remote_head_lines = run_git(repo, "ls-remote", "--symref", "origin", "HEAD").splitlines()
    remote_head = next((line for line in remote_head_lines if line.startswith("ref: ")), "")
    if remote_head != f"ref: refs/heads/{PRIMARY_BRANCH}\tHEAD":
        raise PlanError(f"origin default branch is {remote_head!r}, not main")
    base = run_git(repo, "rev-parse", "HEAD").strip()
    tracked = run_git(repo, "rev-parse", f"refs/remotes/origin/{PRIMARY_BRANCH}").strip()
    if base != tracked:
        raise PlanError("HEAD does not match origin/main")
    if not synthetic:
        actual = run_git(repo, "ls-remote", "origin", f"refs/heads/{PRIMARY_BRANCH}").split()
        if not actual or actual[0] != base:
            raise PlanError("remote main changed or could not be verified; fetch/review before planning")
    return base, origin


def exact_line_selection(base_text: str, work_text: str,
                         operations: Iterable[tuple]) -> str:
    """Apply only exact SequenceMatcher change operations; reject stale selectors."""
    base_lines = base_text.splitlines(keepends=True)
    work_lines = work_text.splitlines(keepends=True)
    operations = tuple(operations)
    operations = tuple(operations)
    pending = list(operations)
    output: list[str] = []
    for tag, a0, a1, b0, b1 in difflib.SequenceMatcher(
            None, base_lines, work_lines, autojunk=False).get_opcodes():
        if tag == "equal":
            output.extend(base_lines[a0:a1])
            continue
        old = tuple(base_lines[a0:a1])
        new = tuple(work_lines[b0:b1])
        try:
            match = next(index for index, operation in enumerate(pending)
                         if operation[:2] == (old, new))
        except StopIteration:
            if any(operation[:2] == (old, new) for operation in operations):
                raise PlanError("exact line selector matched more than once")
            output.extend(old)
        else:
            operation = pending.pop(match)
            output.extend(operation[2] if len(operation) > 2 else new)
    if pending:
        raise PlanError(f"stale or ambiguous exact line selector(s): {pending!r}")
    return "".join(output)


def apply_exact_insertions(base_text: str, work_text: str,
                           insertions: Iterable[tuple[str, tuple[str, ...]]]) -> str:
    """Insert exact new lines after unique base anchors, validating worktree evidence."""
    additions: list[tuple[int, tuple[str, ...]]] = []
    for anchor, lines in insertions:
        if base_text.count(anchor) != 1 or work_text.count(anchor) != 1:
            raise PlanError(f"insertion anchor is stale or ambiguous: {anchor!r}")
        if any(line not in work_text for line in lines):
            raise PlanError(f"selected insertion line is absent from worktree: {lines!r}")
        if any(base_text.count(line) for line in lines):
            raise PlanError(f"selected insertion already exists at base: {lines!r}")
        additions.append((base_text.index(anchor) + len(anchor), lines))
    result = base_text
    for position, lines in sorted(additions, reverse=True):
        result = result[:position] + "".join(lines) + result[position:]
    return result


def append_exact_regions(base_text: str, work_text: str,
                         regions: Iterable[tuple[str, str | None]]) -> str:
    """Append only named new sections, excluding surrounding mixed edits."""
    result = base_text
    for start_marker, end_marker in regions:
        if any(line.rstrip("\r\n") == start_marker
               for line in base_text.splitlines(keepends=True)):
            raise PlanError(f"document section already exists at base: {start_marker}")
        work_lines = work_text.splitlines(keepends=True)
        offsets = []
        cursor = 0
        for line in work_lines:
            offsets.append(cursor)
            cursor += len(line)
        starts = [offsets[index] for index, line in enumerate(work_lines)
                  if line.rstrip("\r\n") == start_marker]
        if len(starts) != 1:
            raise PlanError(f"document start marker is stale or ambiguous: {start_marker}")
        start = starts[0]
        if end_marker == "__next_heading__":
            start_line = offsets.index(start)
            later = [index for index in range(start_line + 1, len(work_lines))
                     if work_lines[index].startswith("## ")]
            end = len(work_text) if not later else offsets[later[0]]
        elif end_marker is None:
            if work_text.find("\n## ", start + len(start_marker)) >= 0:
                raise PlanError(f"EOF region {start_marker!r} is followed by another heading")
            end = len(work_text)
        else:
            ends = [offsets[index] for index, line in enumerate(work_lines)
                    if offsets[index] > start and line.startswith(end_marker)]
            if len(ends) != 1:
                raise PlanError(f"document end marker is stale or ambiguous: {end_marker}")
            end_line = offsets.index(ends[0])
            end = offsets[end_line] + len(work_lines[end_line])
        block = work_text[start:end]
        if not result.endswith("\n"):
            result += "\n"
        if not result.endswith("\n\n"):
            result += "\n"
        result += block
    return result


def inspect_candidate_operations(repo: Path) -> None:
    base = run_git(repo, "rev-parse", "HEAD").strip()
    print(f"Base: {base}")
    for path in INSPECT_PATHS:
        base_bytes = _base_file(repo, base, path)
        work_path = repo / path
        if base_bytes is None:
            if work_path.is_file():
                print(f"\n===== {path}: new file =====")
                print(f"  bytes={work_path.stat().st_size}")
            continue
        if not work_path.is_file():
            continue
        base_lines = base_bytes.decode("utf-8").splitlines(keepends=True)
        work_lines = work_path.read_text(encoding="utf-8").splitlines(keepends=True)
        selected = []
        markers = INSPECT_MARKERS_BY_PATH.get(path, ())
        for tag, a0, a1, b0, b1 in difflib.SequenceMatcher(
                None, base_lines, work_lines, autojunk=False).get_opcodes():
            if tag == "equal":
                continue
            old, new = tuple(base_lines[a0:a1]), tuple(work_lines[b0:b1])
            combined = "".join(old + new)
            if any(marker.casefold() in combined.casefold() for marker in markers):
                selected.append((old, new))
        if selected:
            print(f"\n===== {path}: candidate operations ({len(selected)}) =====")
            for old, new in selected:
                print(f"OLD={old!r}")
                print(f"NEW={new!r}")
    inspect_metrics(repo)


def inspect_metrics(repo: Path) -> None:
    for path in ("FLAGSHIP_EFFECT_COMPARISON.md", "RESEARCH.md"):
        for number, line in enumerate((repo / path).read_text(encoding="utf-8").splitlines(), 1):
            if "3.062%" in line or "1.5964%" in line:
                print(f"{path}:{number}: {line}")
    for path, regions in SELECTED_REGIONS.items():
        lines = (repo / path).read_text(encoding="utf-8").splitlines()
        if path == "FLAGSHIP_EFFECT_COMPARISON.md":
            print("FLAGSHIP Fender/Tremolo headings:")
            for index, line in enumerate(lines):
                if line.startswith("## ") and "Fender" in line and "Tremolo" in line:
                    print(f"  {index + 1}: {line}")
                    if index + 1 < len(lines):
                        print(f"  next: {lines[index + 1]}")
        for start_marker, _ in regions:
            matches = [(index + 1, line, lines[index + 1] if index + 1 < len(lines) else "")
                       for index, line in enumerate(lines)
                       if line.rstrip("\r") == start_marker]
            print(f"{path}: exact heading matches={len(matches)}")
            for number, line, following in matches:
                print(f"  {number}: {line}")
                print(f"  next: {following}")


def _queue_record(state: object) -> dict[str, object]:
    if not isinstance(state, dict):
        raise PlanError("research-state root must be an object")
    queue = state.get("next_research")
    if not isinstance(queue, list):
        raise PlanError("research-state next_research must be a list")
    found = [
        entry for entry in queue
        if isinstance(entry, dict)
        and entry.get("device") == CHECKPOINT_DEVICE
        and entry.get("feature") == CHECKPOINT_FEATURE
    ]
    if len(found) != 1:
        raise PlanError(f"expected one exact Tone Master queue record, found {len(found)}")
    record = found[0]
    if not isinstance(record.get("status"), str):
        raise PlanError("Tone Master queue record has no string status")
    return record


def merge_research_state(base_text: str, work_text: str) -> str:
    """Copy only the target status and top-level updated date into base bytes."""
    try:
        base = json.loads(base_text)
        work = json.loads(work_text)
    except json.JSONDecodeError as exc:
        raise PlanError(f"invalid research-state JSON: {exc}") from exc
    base_record = _queue_record(base)
    work_record = _queue_record(work)
    old_status = base_record["status"]
    new_status = work_record["status"]
    if old_status == new_status:
        raise PlanError("Tone Master research-state checkpoint has no status change")
    old_literal = json.dumps(old_status, ensure_ascii=False)
    new_literal = json.dumps(new_status, ensure_ascii=False)
    if base_text.count(old_literal) != 1:
        raise PlanError("target research status literal is not unique in base bytes")
    merged = base_text.replace(old_literal, new_literal, 1)
    old_date = base.get("updated")
    new_date = work.get("updated")
    if not isinstance(old_date, str) or not isinstance(new_date, str):
        raise PlanError("research-state top-level updated date must be a string")
    if old_date != new_date:
        old_date_literal = json.dumps(old_date, ensure_ascii=False)
        new_date_literal = json.dumps(new_date, ensure_ascii=False)
        # Scope replacement to the top-level key, not equal nested literals.
        import re
        pattern = re.compile(r'("updated"\s*:\s*)' + re.escape(old_date_literal))
        merged, count = pattern.subn(lambda match: match.group(1) + new_date_literal, merged, count=1)
        if count != 1:
            raise PlanError("top-level updated date could not be uniquely replaced")
    return merged


def _base_file(repo: Path, base: str, path: str) -> bytes | None:
    completed = subprocess.run(
        ["git", "show", f"{base}:{path}"], cwd=repo, check=False,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    return completed.stdout if completed.returncode == 0 else None


def selected_contents(repo: Path, base: str,
                      selectors: dict[str, tuple[tuple, ...]],
                      insertions: dict[str, tuple[tuple[str, tuple[str, ...]], ...]],
                      regions: dict[str, tuple[tuple[str, str | None], ...]],
                      whole_new_files: Iterable[str]) -> dict[str, bytes]:
    paths = set(selectors) | set(insertions) | set(regions) | set(whole_new_files) | {"research-state.json"}
    result: dict[str, bytes] = {}
    for path in sorted(paths):
        base_bytes = _base_file(repo, base, path)
        work_path = repo / path
        if not work_path.is_file():
            raise PlanError(f"selected path is missing: {path}")
        work_bytes = work_path.read_bytes()
        if path == "research-state.json":
            if base_bytes is None:
                raise PlanError("research-state.json is not tracked at the base")
            candidate = merge_research_state(base_bytes.decode("utf-8"),
                                             work_bytes.decode("utf-8")).encode("utf-8")
        elif base_bytes is None:
            if path not in whole_new_files:
                raise PlanError(f"untracked path lacks exact whole-file allowlist: {path}")
            candidate = work_bytes
        else:
            operations = selectors.get(path, ())
            additions = insertions.get(path, ())
            sections = regions.get(path, ())
            if not operations and not additions and not sections:
                raise PlanError(f"tracked path has no exact operations configured: {path}")
            base_text = base_bytes.decode("utf-8")
            work_text = work_bytes.decode("utf-8")
            candidate_text = exact_line_selection(base_text, work_text, operations) if operations else base_text
            if additions:
                candidate_text = apply_exact_insertions(candidate_text, work_text, additions)
            if sections:
                candidate_text = append_exact_regions(candidate_text, work_text, sections)
            candidate = candidate_text.encode("utf-8")
        if candidate != base_bytes:
            result[path] = candidate
    if not result:
        raise PlanError("reviewed selection contains no changes")
    return result


def _mode_for_path(repo: Path, base: str, path: str) -> str:
    entry = run_git(repo, "ls-tree", base, "--", path).strip()
    if entry:
        return entry.split()[0]
    return "100644"


def _temp_index_diff(repo: Path, base: str, contents: dict[str, bytes]) -> tuple[bytes, str]:
    fd, temp_name = tempfile.mkstemp(prefix="fender-tremolo-index-")
    os.close(fd)
    temp_index = Path(temp_name)
    env = dict(os.environ, GIT_INDEX_FILE=str(temp_index))
    try:
        run_git(repo, "read-tree", base, env=env)
        for path, data in sorted(contents.items()):
            completed = subprocess.run(
                ["git", "hash-object", "-w", "--stdin"], cwd=repo, env=env,
                input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            )
            if completed.returncode != 0:
                raise PlanError(completed.stderr.decode(errors="replace"))
            oid = completed.stdout.decode().strip()
            run_git(repo, "update-index", "--add", "--cacheinfo",
                    f"{_mode_for_path(repo, base, path)},{oid},{path}", env=env)
        patch = subprocess.run(
            ["git", "diff", "--cached", "--binary", base], cwd=repo, env=env,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        if patch.returncode != 0:
            raise PlanError(patch.stderr.decode(errors="replace"))
        return patch.stdout, sha256_bytes(temp_index.read_bytes())
    finally:
        temp_index.unlink(missing_ok=True)


def _plan_path(repo: Path) -> Path:
    return repo / PLAN_RELATIVE_PATH


def _review_hash(record: dict[str, object]) -> str:
    unsigned = {key: value for key, value in record.items() if key != "review_hash"}
    return sha256_bytes(canonical_json(unsigned))


def plan_repo(repo: Path, *, expected_origin: str, synthetic: bool = False,
              selectors: dict[str, tuple[tuple, ...]] | None = None,
              insertions: dict[str, tuple[tuple[str, tuple[str, ...]], ...]] | None = None,
              regions: dict[str, tuple[tuple[str, str | None], ...]] | None = None,
              whole_new_files: Iterable[str] | None = None,
              emit_patch: bool = False) -> dict[str, object]:
    real_index_before = index_hash(repo)
    base, origin = verify_repository(repo, expected_origin, synthetic=synthetic)
    use_project_selection = selectors is None
    contents = selected_contents(
        repo, base,
        SELECTED_OPERATIONS if use_project_selection else selectors,
        (SELECTED_INSERTIONS if use_project_selection else {}) if insertions is None else insertions,
        (SELECTED_REGIONS if use_project_selection else {}) if regions is None else regions,
        WHOLE_NEW_FILES if whole_new_files is None else whole_new_files,
    )
    patch, temp_index_hash = _temp_index_diff(repo, base, contents)
    if not patch:
        raise PlanError("temporary index produced an empty patch")
    record: dict[str, object] = {
        "schema": 1,
        "checkpoint": "fender-tremolo-controls",
        "base": base,
        "origin": origin,
        "branch": PRIMARY_BRANCH,
        "remote_main": base,
        "selected_paths": sorted(contents),
        "selected_blob_sha256": {path: sha256_bytes(data) for path, data in sorted(contents.items())},
        "patch_sha256": sha256_bytes(patch),
        "temporary_index_sha256": temp_index_hash,
        "real_index_sha256": real_index_before,
    }
    record["review_hash"] = _review_hash(record)
    path = _plan_path(repo)
    path.write_bytes(canonical_json(record) + b"\n")
    if index_hash(repo) != real_index_before:
        raise PlanError("real Git index changed while preparing plan")
    if emit_patch:
        print("----- BEGIN EXACT SELECTED PATCH -----")
        print(patch.decode("utf-8", errors="replace"), end="")
        print("----- END EXACT SELECTED PATCH -----")
    return record


def publish_repo(repo: Path, *, expected_origin: str, synthetic: bool = False,
                 selectors: dict[str, tuple[tuple, ...]] | None = None,
                 insertions: dict[str, tuple[tuple[str, tuple[str, ...]], ...]] | None = None,
                 regions: dict[str, tuple[tuple[str, str | None], ...]] | None = None,
                 whole_new_files: Iterable[str] | None = None) -> str:
    plan_file = _plan_path(repo)
    if not plan_file.is_file():
        raise PlanError("no deterministic reviewed plan exists; run make plan-fender-tremolo-controls first")
    plan = json.loads(plan_file.read_text(encoding="utf-8"))
    if plan.get("review_hash") != _review_hash(plan):
        raise PlanError("reviewed plan hash does not match")
    real_index_before = index_hash(repo)
    if real_index_before != plan.get("real_index_sha256"):
        raise PlanError("real Git index changed since plan review")
    base, origin = verify_repository(repo, expected_origin, synthetic=synthetic)
    if base != plan.get("base") or origin != plan.get("origin"):
        raise PlanError("base or origin changed since plan review")
    use_project_selection = selectors is None
    contents = selected_contents(
        repo, base,
        SELECTED_OPERATIONS if use_project_selection else selectors,
        (SELECTED_INSERTIONS if use_project_selection else {}) if insertions is None else insertions,
        (SELECTED_REGIONS if use_project_selection else {}) if regions is None else regions,
        WHOLE_NEW_FILES if whole_new_files is None else whole_new_files,
    )
    patch, _ = _temp_index_diff(repo, base, contents)
    if sha256_bytes(patch) != plan.get("patch_sha256"):
        raise PlanError("selected patch changed since review; generate and review a new plan")
    remote_sha = run_git(repo, "ls-remote", "origin", f"refs/heads/{PRIMARY_BRANCH}").split()
    if not remote_sha or remote_sha[0] != base:
        raise PlanError("origin/main changed since plan review")

    fd, temp_name = tempfile.mkstemp(prefix="fender-tremolo-publish-index-")
    os.close(fd)
    temp_index = Path(temp_name)
    env = dict(os.environ, GIT_INDEX_FILE=str(temp_index))
    try:
        run_git(repo, "read-tree", base, env=env)
        for path, data in sorted(contents.items()):
            completed = subprocess.run(
                ["git", "hash-object", "-w", "--stdin"], cwd=repo, env=env,
                input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            )
            if completed.returncode != 0:
                raise PlanError(completed.stderr.decode(errors="replace"))
            oid = completed.stdout.decode().strip()
            run_git(repo, "update-index", "--add", "--cacheinfo",
                    f"{_mode_for_path(repo, base, path)},{oid},{path}", env=env)
        run_git(repo, "-c", "user.name=Codex", "-c", "user.email=codex@openai.com",
                "commit", "-m", COMMIT_MESSAGE, env=env)
        commit = run_git(repo, "rev-parse", "HEAD").strip()
        run_git(repo, "push", "origin", f"HEAD:refs/heads/{PRIMARY_BRANCH}")
        remote_after = run_git(repo, "ls-remote", "origin", f"refs/heads/{PRIMARY_BRANCH}").split()
        if not remote_after or remote_after[0] != commit:
            raise PlanError("push returned without the planned commit at origin/main")
        if index_hash(repo) != real_index_before:
            raise PlanError("real Git index changed during isolated publication")
        return commit
    finally:
        temp_index.unlink(missing_ok=True)


def main() -> int:
    import sys
    if len(sys.argv) != 2 or sys.argv[1] not in {"inspect", "metrics", "plan", "publish"}:
        print("usage: fender_tremolo_isolated.py inspect|metrics|plan|publish", file=sys.stderr)
        return 2
    repo = Path(__file__).resolve().parent.parent
    try:
        if sys.argv[1] == "inspect":
            inspect_candidate_operations(repo)
        elif sys.argv[1] == "metrics":
            inspect_metrics(repo)
        elif sys.argv[1] == "plan":
            plan = plan_repo(repo, expected_origin=EXPECTED_ORIGIN, emit_patch=True)
            print(f"Plan: {_plan_path(repo)}")
            print(f"Review hash: {plan['review_hash']}")
            print(f"Patch SHA-256: {plan['patch_sha256']}")
            print(f"Real index SHA-256 (unchanged): {plan['real_index_sha256']}")
            print("Selected paths:")
            for path in plan["selected_paths"]:
                print(f"  {path}")
        else:
            commit = publish_repo(repo, expected_origin=EXPECTED_ORIGIN)
            print(f"Published {commit} to origin/main; real index unchanged.")
        return 0
    except (PlanError, OSError, ValueError, KeyError) as exc:
        print(f"FAILED CLOSED: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
