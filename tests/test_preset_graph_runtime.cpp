#include "tabletfx/audio/preset_graph_runtime.hpp"
#include "tabletfx/audio/output_dsp.hpp"
#include "tabletfx/audio/preset_tail_budget.hpp"
#include "tabletfx/effects/compressor.hpp"
#include "tabletfx/effects/dattorro_reverb.hpp"
#include "tabletfx/effects/guitar_graphic_eq.hpp"
#include "tabletfx/effects/grunt_boost.hpp"
#include "tabletfx/effects/multiband_compressor.hpp"
#include "tabletfx/effects.hpp"
#include "tabletfx/effects/ten_tap_delay.hpp"
#include "tabletfx/effects/plex_delay.hpp"
#include "tabletfx/effects/multi_delay.hpp"
#include "tabletfx/effects/pitch_sequence.hpp"
#include "tabletfx/effects/porta_preamp.hpp"
#include "tabletfx/effects/vibe.hpp"
#include "tabletfx/effects/pugilist.hpp"
#include "tabletfx/effects/de_esser.hpp"
#include "tabletfx/effects/megatap_delay.hpp"
#include "tabletfx/effects/auto_pan.hpp"
#include "tabletfx/effects/auto_swell_delay.hpp"
#include "tabletfx/effects/harmonic_tremolo.hpp"
#include "tabletfx/effects/resonant_delay.hpp"
#include "tabletfx/effects/enhancer.hpp"
#include "tabletfx/effects/shimmer_reverb.hpp"
#include "tabletfx/effects/feedback_generator.hpp"
#include "tabletfx/effects/pitch_feedback_delay.hpp"
#include "tabletfx/effects/grain_delay.hpp"
#include "tabletfx/effects/note_generator.hpp"
#include "tabletfx/effects/pitch_arpeggiator.hpp"
#include "tabletfx/effects/diatonic_harmonizer.hpp"
#include "tabletfx/effects/four_band_resonator.hpp"
#include "tabletfx/effects/triple_double_chorus.hpp"
#include "tabletfx/effects/dimension_chorus.hpp"
#include "tabletfx/effects/formant_filter.hpp"
#include "tabletfx/effects/high_gain_distortion.hpp"
#include "tabletfx/effects/mid_overdrive.hpp"
#include "tabletfx/effects/overdrive.hpp"
#include "tabletfx/effects/round_fuzz.hpp"
#include "tabletfx/effects/treble_booster.hpp"
#include "tabletfx/effects/manual_thru_zero_flanger.hpp"
#include "tabletfx/effects/chorus.hpp"
#include "tabletfx/effects/flanger.hpp"
#include "tabletfx/effects/phaser.hpp"
#include "tabletfx/effects/tremolo.hpp"
#include "tabletfx/effects/bass_graphic_eq.hpp"
#include "tabletfx/effects/filters.hpp"
#include "tabletfx/effects/five_band_eq.hpp"
#include "tabletfx/effects/auto_swell.hpp"
#include "tabletfx/effects/bit_crusher.hpp"
#include "tabletfx/effects/modulated_delay.hpp"
#include "tabletfx/effects/ducking_delay.hpp"
#include "tabletfx/effects/reverse_delay.hpp"
#include "tabletfx/effects/step_filter.hpp"
#include "tabletfx/effects/rhythmic_slicer.hpp"
#include "tabletfx/effects/ring_modulator.hpp"
#include "tabletfx/effects/rotary_speaker.hpp"
#include "tabletfx/effects/harmonic_resonator.hpp"
#include "tabletfx/effects/notch_filter.hpp"
#include "tabletfx/effects/wah.hpp"
#include "tabletfx/effects/pedal_compressor.hpp"
#include "tabletfx/effects/optical_compressor.hpp"
#include "tabletfx/effects/fet_compressor.hpp"
#include "tabletfx/effects/vibrato.hpp"
#include "tabletfx/effects/am_ring_mod.hpp"
#include "tabletfx/effects/tape_echo.hpp"
#include "tabletfx/effects/three_band_eq.hpp"
#include "tabletfx/effects/shelf_tilt_eq.hpp"
#include "tabletfx/effects/three_band_drive.hpp"
#include "tabletfx/nam/model_inspector.hpp"
#include "tabletfx/nam/model_runtime.hpp"
#include "tabletfx/wav.hpp"
#include "preset_graph_test_support.hpp"
#include "preset_instrument_fixtures.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdlib>
#include <filesystem>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

namespace {

using namespace tabletfx::audio;
using namespace tabletfx::audio::preset;
using tabletfx::MultibandBandParameters;
using tabletfx::MultibandBypassMode;
using tabletfx::MultibandCompressor;
using tabletfx::MultibandCompressorParameters;
using tabletfx::MultibandCrossoverSlope;
using tabletfx::MultibandDetector;
using tabletfx::MultibandHarmonicMode;

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0U};

void require(bool condition, std::string_view message) {
    if (!condition) {
        std::cerr << "FAIL: " << message << '\n';
        throw std::runtime_error("preset graph runtime test failed");
    }
}

Stage stage(std::string id, std::string effect_id, bool enabled,
            std::vector<Parameter> parameters = {}) {
    Stage result;
    result.id = std::move(id);
    result.effect_id = std::move(effect_id);
    result.effect_version = 1U;
    result.enabled = enabled;
    result.parameters = std::move(parameters);
    return result;
}

PresetDocument document(std::string id, std::vector<Stage> stages) {
    PresetDocument result;
    result.id = std::move(id);
    result.name = "Runtime test";
    result.revision = 1U;
    result.routing.input_layout = ChannelLayout::stereo;
    result.routing.output_layout = ChannelLayout::stereo;
    result.tempo = {120.0, false};
    result.quality = {QualityProfile::balanced, 1U};
    result.stages = std::move(stages);
    return result;
}

Parameter number(std::string id, double value) {
    return Parameter{std::move(id), ParameterType::number, value};
}

Parameter choice(std::string id, std::string value) {
    return Parameter{std::move(id), ParameterType::choice, std::move(value)};
}

Parameter boolean(std::string id, bool value) {
    return Parameter{std::move(id), ParameterType::boolean, value};
}

Stage dattorro_stage(bool enabled = true) {
    return stage("stage.dattorro", "dattorro-reverb", enabled, {
        choice("mode", "room"), number("time_seconds", 1.0),
        number("predelay_ms", 0.0), number("color_percent", 40.0),
        number("mix_percent", 100.0)});
}

Stage three_band_drive_stage() {
    return stage("stage.drive", "three-band-drive", true, {
        number("low_mid_crossover_hz", 220.0),
        number("mid_high_crossover_hz", 2800.0),
        number("mid_drive", 1.25), number("high_drive", 2.5),
        number("low_level_db", -6.0), number("mid_level_db", 3.0),
        number("high_level_db", -2.0),
        boolean("low_mute", false), boolean("mid_mute", false),
        boolean("high_mute", false), boolean("low_solo", false),
        boolean("mid_solo", false), boolean("high_solo", false),
        choice("mid_character", "fuzz"), choice("high_character", "fizz"),
        boolean("oversampling_4x", true),
        number("post_eq_80_hz_db", -6.0),
        number("post_eq_180_hz_db", -3.0),
        number("post_eq_400_hz_db", 0.0),
        number("post_eq_800_hz_db", 1.0),
        number("post_eq_1600_hz_db", 2.0),
        number("post_eq_3000_hz_db", 3.0),
        number("post_eq_5000_hz_db", 4.0)});
}

Stage mono_guitar_synth_stage() {
    return stage("stage.mono-synth", "mono-guitar-synth", true, {
        choice("waveform", "pwm"), number("mix", 0.4),
        number("level", 0.7), number("gate_threshold_db", -36.0),
        number("attack_ms", 3.0), number("release_ms", 210.0),
        number("portamento_ms", 24.0), boolean("arpeggiator_enabled", true),
        number("arpeggiator_steps", 5.0), choice("arpeggiator_division", "free"),
        number("arpeggiator_tempo_bpm", 300.0),
        number("arpeggiator_gate_percent", 55.0),
        number("arpeggiator_release_ms", 12.0),
        number("arpeggiator_free_step_ms", 700.0),
        number("arp_step_1_semitones", -3.0),
        number("arp_step_2_semitones", 5.0),
        number("arp_step_3_semitones", 11.0),
        number("arp_step_4_semitones", 12.0),
        number("arp_step_5_semitones", 0.0),
        number("arp_step_6_semitones", 0.0),
        number("arp_step_7_semitones", 0.0),
        number("arp_step_8_semitones", 0.0),
        number("arp_step_9_semitones", 0.0),
        number("arp_step_10_semitones", 0.0),
        number("arp_step_11_semitones", 0.0),
        number("arp_step_12_semitones", 0.0),
        number("arp_step_13_semitones", 0.0),
        number("arp_step_14_semitones", 0.0),
        number("arp_step_15_semitones", 0.0),
        number("arp_step_16_semitones", 24.0)});
}

Stage bass_attack_softener_stage(bool enabled) {
    return stage("stage.bass-softener", "bass-attack-softener", enabled, {
        number("sensitivity", 1.5), number("softening", 0.45),
        number("tone_hz", 4500.0), number("mix", 0.5),
        number("level_db", 0.0), number("smoothing_ms", 10.0)});
}

Stage pick_burst_stage(bool enabled) {
    return stage("stage.pick-burst", "pick-burst", enabled, {
        number("threshold_db", -24.0), number("decay_ms", 260.0),
        number("power", 0.35), number("tone_hz", 3000.0),
        number("mix", 0.2), number("level_db", -6.0)});
}

void test_bass_attack_softener_saved_scene_switch_is_gapless() {
    auto preset = document("preset.bass-attack-softener", {
        bass_attack_softener_stage(false)});
    Scene scene;
    scene.id = "scene.bass-attack";
    scene.name = "Attack";
    scene.overrides.push_back(SceneOverride{
        "stage.bass-softener", true,
        {number("sensitivity", 3.75), number("softening", 0.8),
         number("tone_hz", 3200.0), number("mix", 1.0),
         number("level_db", -1.5), number("smoothing_ms", 20.0)}});
    preset.scenes.push_back(scene);

    std::string error;
    require(validate(preset, error),
            "Bass Attack Softener saved base and scene state validates");
    PresetGraphRuntime runtime;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(preset, {}, error),
            "saved Bass Attack Softener builds in the native graph");
    require(runtime.active_graph_memory_bytes() > 0U,
            "Bass Attack Softener graph reports prepared effect memory");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto guitar = tabletfx::read_wav(
        root / "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
              "directinput/directinput_01.wav");
    require(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                guitar.frames() >= 4096U,
            "Bass Attack Softener graph test requires local prerecorded stereo guitar");
    std::size_t cursor = 48000U * 4U * 2U;
    const auto fill_input = [&]() {
        if (cursor + input.size() > guitar.interleaved.size()) cursor = 0U;
        std::copy_n(guitar.interleaved.data() + cursor, input.size(),
                    input.data());
        cursor += input.size();
    };
    for (std::size_t block = 0U; block < 8U; ++block) {
        fill_input();
        require(runtime.process(input, output),
                "disabled Bass Attack Softener stage preserves the native Float32 route");
    }
    require(runtime.request(preset, scene.id, GraphTailPolicy::cut(), error),
            "Bass Attack Softener scene is prepared off the audio callback");

    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callback_ok = true;
    bool finite = true;
    bool every_block_audible = true;
    float largest_step = 0.0F;
    float previous = 0.0F;
    bool have_previous = false;
    double output_energy = 0.0;
    double changed_energy = 0.0;
    for (std::size_t block = 0U; block < 32U; ++block) {
        fill_input();
        callback_ok = runtime.process(input, output) && callback_ok;
        double block_energy = 0.0;
        for (std::size_t index = 0U; index < output.size(); ++index) {
            const float sample = output[index];
            finite = finite && std::isfinite(sample);
            const double energy = static_cast<double>(sample) * sample;
            output_energy += energy;
            block_energy += energy;
            changed_energy += std::abs(static_cast<double>(sample) - input[index]);
            if (have_previous) {
                largest_step = std::max(largest_step,
                                        std::abs(sample - previous));
            }
            previous = sample;
            have_previous = true;
        }
        every_block_audible = every_block_audible && block_energy > 1.0e-9;
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok && finite && every_block_audible && output_energy > 0.01,
            "Bass Attack Softener scene handoff stays finite and has no silent blocks");
    require(changed_energy > 1.0e-5,
            "Bass Attack Softener scene applies saved processing parameters");
    require(largest_step < 0.75F,
            "Bass Attack Softener scene handoff keeps adjacent guitar samples bounded");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "Bass Attack Softener scene callback performs no allocations");
    require(runtime.active_scene_id() == scene.id && runtime.reclaim_retired(),
            "Bass Attack Softener scene activates and retires the prior graph");
}

void test_poly_pitch_preset_scenes_restore_without_silent_blocks() {
    auto preset = document("preset.poly-pitch", {
        stage("stage.poly-pitch", "poly-pitch", false, {
            number("mode", 0.0), number("pitch_semitones", 0.0),
            number("expression_target_semitones", 12.0),
            number("expression_position_percent", 0.0),
            number("mix", 1.0), number("level_db", 0.0),
            number("global_mix_enabled", 0.0),
            number("global_mix_offset_pp", 0.0),
            number("pre_drop_pitch_semitones", 0.0),
            number("pre_drop_mix", 1.0),
        })});
    Scene pedal;
    pedal.id = "scene.poly-pedal";
    pedal.name = "Pedal";
    pedal.overrides.push_back(SceneOverride{
        "stage.poly-pitch", true,
        {number("mode", 1.0), number("expression_target_semitones", -7.5),
         number("expression_position_percent", 62.0), number("mix", 0.35),
         number("level_db", -3.2), number("global_mix_enabled", 1.0),
         number("global_mix_offset_pp", 20.0),
         number("pre_drop_pitch_semitones", -3.5),
         number("pre_drop_mix", 0.4)}});
    Scene drop;
    drop.id = "scene.poly-drop";
    drop.name = "Drop";
    drop.overrides.push_back(SceneOverride{
        "stage.poly-pitch", true,
        {number("mode", 2.0), number("pitch_semitones", -7.0),
         number("mix", 1.0), number("global_mix_enabled", 1.0),
         number("global_mix_offset_pp", -50.0),
         number("pre_drop_pitch_semitones", -3.5),
         number("pre_drop_mix", 0.4)}});
    preset.scenes = {pedal, drop};

    std::string error;
    require(validate(preset, error),
            "Poly Pitch static, pedal, and Drop Tune preset states validate: " + error);
    std::string json;
    PresetDocument restored;
    require(serialize(preset, json, error) && parse(json, restored, error) &&
                restored == preset,
            "Poly Pitch schema-v13 preset round trips all saved modes: " + error);

    auto invalid = preset;
    invalid.scenes[1].overrides[0].parameters[1] = number("pitch_semitones", -7.5);
    require(!validate(invalid, error),
            "Drop Tune rejects fractional semitones");
    invalid = preset;
    invalid.scenes[1].overrides[0].parameters[2] = number("mix", 0.99);
    require(!validate(invalid, error),
            "Drop Tune requires fully shifted mix");
    invalid = preset;
    invalid.scenes[1].overrides[0].parameters[3] = number("global_mix_enabled", 1.0);
    require(validate(invalid, error),
            "Drop Tune preserves the remembered global mix toggle");

    PresetGraphRuntime runtime;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(restored, {}, error),
            "Poly Pitch preset creates its prepared native processor: " + error);
    require(runtime.active_graph_memory_bytes() > 0U,
            "Poly Pitch graph reports its prepared processor memory");
    const auto guitar = tabletfx::read_wav(
        std::filesystem::path(TABLETFX_SOURCE_DIR) /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav");
    require(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                guitar.frames() >= 48000U * 2U,
            "Poly Pitch preset test requires local prerecorded stereo guitar");
    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    std::size_t cursor = 48000U * 4U * 2U;
    bool finite = true;
    bool every_block_audible = true;
    double changed_energy = 0.0;
    for (std::size_t block = 0U; block < 22U; ++block) {
        if (cursor + input.size() > guitar.interleaved.size()) cursor = 0U;
        std::copy_n(guitar.interleaved.data() + cursor, input.size(),
                    input.data());
        cursor += input.size();
        if (block == 4U || block == 12U || block == 18U) {
            const std::string_view scene_id = block == 4U ? pedal.id
                : block == 12U ? drop.id : std::string_view{};
            require(runtime.request(restored, scene_id,
                                    GraphTailPolicy::cut(), error),
                    "Poly Pitch preset scene prepares before callback: " + error);
        }
        const std::size_t allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        count_allocations.store(true, std::memory_order_release);
        const bool processed = runtime.process(input, output);
        count_allocations.store(false, std::memory_order_release);
        require(processed && allocation_count.load(std::memory_order_relaxed) ==
                                 allocations_before,
                "Poly Pitch preset switching stays allocation-free in callback");
        double block_energy = 0.0;
        for (std::size_t index = 0U; index < output.size(); ++index) {
            finite = finite && std::isfinite(output[index]);
            block_energy += static_cast<double>(output[index]) * output[index];
            if (block >= 6U && block < 18U) {
                changed_energy += std::abs(
                    static_cast<double>(output[index]) - input[index]);
            }
        }
        every_block_audible = every_block_audible && block_energy > 1.0e-9;
        if (block == 6U || block == 14U || block == 20U) {
            require(runtime.reclaim_retired(),
                    "Poly Pitch preset scene retires after its crossfade");
        }
    }
    require(finite && every_block_audible && changed_energy > 1.0e-4,
            "Poly Pitch scene recall stays finite, audible, and changes guitar audio");
    require(runtime.active_scene_id().empty(),
            "Poly Pitch base preset returns after Drop Tune scene");
}

template<class Drive>
void check_drive_preset(Stage base, Parameter edit, Drive&& reference, std::size_t dry_blocks = 0,
                        std::size_t release_block = 10) {
    auto preset = document("preset.drive", {base});
    Scene lead;
    lead.id = "scene.lead";
    lead.name = "Lead";
    lead.overrides.push_back(SceneOverride{"stage.drive", true, {edit}});
    preset.scenes.push_back(lead);
    std::string error;
    std::string json;
    PresetDocument restored;
    const bool serialized = serialize(preset, json, error);
    require(serialized, "drive preset serialization: " + error);
    const bool parsed = parse(json, restored, error);
    require(parsed, "drive preset parsing: " + error);
    require(restored == preset, "drive preset round trip");
    PresetGraphRuntime runtime;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
            runtime.load_initial(restored, {}, error), "Build drive");
    const auto guitar = tabletfx::read_wav(std::filesystem::path(TABLETFX_SOURCE_DIR) /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav");
    constexpr std::size_t offset = 48000U * 4U * 2U;
    require(guitar.channels == 2 && guitar.sample_rate == 48000 &&
            guitar.interleaved.size() >= offset + (release_block + 6) * 256, "Stereo drive fixture");
    std::array<float, 256> input{}, output{};
    for (std::size_t block = 0; block < release_block + 6; ++block) {
        std::copy_n(guitar.interleaved.data() + offset + block * input.size(),
                    input.size(), input.data());
        if (block == 2 || block == release_block) {
            require(runtime.request(restored, block == 2 ? lead.id : "",
                                    GraphTailPolicy::cut(), error), "Request drive scene");
        }
        const auto before = allocation_count.load();
        count_allocations.store(true);
        const bool ok = runtime.process(input, output);
        count_allocations.store(false);
        require(ok && allocation_count.load() == before, "Allocation-free drive switch");
        auto wet = input;
        if (block >= 2) {
            reference.process(wet, 2);
            if (block < 2 + dry_blocks) require(wet == input, "Live pitch startup bridges dry input");
            else require(wet != input, "Non-silent drive reference");
        }
        for (std::size_t i = 0; i < input.size(); ++i) {
            const bool fading = (block >= 2 && block < 4) || (block >= release_block && block < release_block + 2);
            const float target = block >= 4 && block < release_block ? wet[i] : input[i];
            if (fading) {
                require(output[i] >= std::min(input[i], wet[i]) - 1e-6F &&
                        output[i] <= std::max(input[i], wet[i]) + 1e-6F,
                        "No dropout during drive handoff");
            } else {
                require(std::abs(output[i] - target) < 1e-6F, "Sample-aligned drive or bypass");
            }
        }
        if (block == 4 || block == release_block + 2) require(runtime.reclaim_retired(), "Retire drive graph");
    }
    auto bad = preset;
    bad.stages[0].parameters.pop_back();
    require(!validate(bad, error), "Reject incomplete drive");
    bad = preset;
    bad.stages[0].parameters[0] = number(edit.id, 50000.0);
    require(!validate(bad, error), "Reject excessive drive level");
    bad = preset;
    bad.scenes[0].overrides[0].parameters[0] = number(edit.id, 50000.0);
    require(!validate(bad, error), "Reject excessive scene drive");
    bad.scenes[0].overrides[0].parameters[0] = boolean(edit.id, true);
    require(!validate(bad, error), "Reject nonnumeric scene drive");
}

template<class Compressor>
void check_external_right(Stage block, Compressor reference) {
    block.enabled = true;
    block.parameters.back() = number("external_right", 1);
    const auto preset = document("preset.external", {block});
    PresetGraphRuntime mono, stereo;
    std::string error;
    require(mono.configure(48000, 1, 128, error) && !mono.load_initial(preset, {}, error),
            "Reject mono external detector");
    require(stereo.configure(48000, 2, 128, error) && stereo.load_initial(preset, {}, error),
            "Build external right detector");
    std::array<float, 256> input{}, output{}, expected{};
    std::array<float, 128> key{};
    for (int n = 0; n < 32; ++n) {
        for (std::size_t i = 0; i < key.size(); ++i) {
            key[i] = n < 8 ? 0.0F : 0.8F;
            input[2*i] = expected[2*i] = expected[2*i+1] = 0.01F;
            input[2*i+1] = key[i];
        }
        reference.process_with_detector(expected, 2, key, 1);
        const auto before = allocation_count.load();
        count_allocations.store(true);
        const bool ok = stereo.process(input, output);
        count_allocations.store(false);
        require(ok && allocation_count.load() == before, "Allocation-free external detector");
        for (std::size_t i = 0; i < output.size(); ++i)
            require(std::abs(output[i] - expected[i]) < 1e-6F, "Key leaked or wrong detector");
    }
    if (block.effect_id == "auto-swell")
        require(std::abs(output.back() - 0.0082F) < 1e-6F, "Right key opens swell at saved volume");
    else if (block.effect_id == "noise-gate")
        require(output.back() > 0.009F, "Key opens gate on quiet left input");
    else
        require(output.back() < 0.009F, "Key compresses quiet left input");
}

void test_multi_delay_preset() {
    auto base = stage("stage.drive", "multi-delay", false, {
        number("topology", 0), number("tempo", 120), number("series_feedback", -32),
        number("series_send", 3), number("series_return", 0),
        number("diffusor_master_time", 100), number("diffusor_master_feedback", 50),
        number("diffusor_frequency_left", 1000), number("diffusor_frequency_right", 1000),
        number("diffusor_q_left", 1), number("diffusor_q_right", 0),
        number("diffusor_master_frequency", 1), number("diffusor_master_q", 1),
        number("diffusor_stereo_spread", 0), number("diff_lfo_waveform", 0),
        number("diff_lfo_phase_degrees", 90), number("diff_lfo_rate_mode", 0),
        number("diff_lfo_rate_hz", 0.5), number("diff_lfo_division", 4),
        number("diff_lfo_depth_octaves", 0), number("diffusor_swell_enabled", 0),
        number("diffusor_swell_threshold", -70), number("diffusor_swell_attack", 400),
        number("diffusor_swell_release", 15), number("motor_speed", 0.8), number("mix", 60),
        number("level", 0), number("kill_dry_enabled", 0), number("global_mix_enabled", 1),
        number("global_mix_offset", 10), number("input_select", 0), number("input_gain", 0),
        number("echo_drive_enabled", 1), number("echo_drive_db", 6),
        number("ducker_threshold", -30), number("ducker_attenuation", 0),
        number("ducker_release", 250), number("low_cut", 20), number("low_cut_slope", 18),
        number("high_cut", 20000), number("high_cut_slope", 6),
        number("bandpass_master_frequency", 1), number("bandpass_master_q", 1),
        number("band_lfo_waveform", 0), number("band_lfo_phase_degrees", 90),
        number("band_lfo_rate_mode", 0), number("band_lfo_rate_hz", 0.5),
        number("band_lfo_division", 4), number("band_lfo_depth_octaves", 0),
        number("lfo1_waveform", 0), number("lfo1_phase_degrees", 90),
        number("lfo1_rate_mode", 0), number("lfo1_rate_hz", 0.5), number("lfo1_division", 4),
        number("lfo1_depth_ms", 0), number("lfo2_waveform", 0),
        number("lfo2_phase_degrees", 90), number("lfo2_rate_mode", 0),
        number("lfo2_rate_hz", 0.5), number("lfo2_division", 4), number("lfo2_depth_ms", 0),
        number("chorus_master_rate", 1), number("chorus_master_depth", 1),
        number("ring_mod_master_frequency", 1), number("ring_mod_master_mix", 50),
        number("comb_type", 0), number("comb_master_time", 1), number("comb_master_depth", 30),
        number("line1_time_mode", 0), number("line1_time_ms", 3), number("line1_division", 4),
        number("line1_feedback", 32), number("line1_cross_feedback", 0),
        number("line1_level", 100), number("line1_pan", 10),
        number("line1_ring_mod_frequency_hz", 440), number("line1_ring_mod_mix", 80),
        number("line1_bandpass_frequency_hz", 1000), number("line1_bandpass_q", 1),
        number("line1_chorus_rate_hz", 0.5), number("line1_chorus_depth_ms", 0),
        number("line1_comb_time_ms", 2), number("line1_comb_feedback", 50),
        number("line2_time_mode", 0), number("line2_time_ms", 5), number("line2_division", 3),
        number("line2_feedback", 0), number("line2_cross_feedback", -20),
        number("line2_level", -50), number("line2_pan", 35),
        number("line2_ring_mod_frequency_hz", 440), number("line2_ring_mod_mix", 0),
        number("line2_bandpass_frequency_hz", 1000), number("line2_bandpass_q", 1),
        number("line2_chorus_rate_hz", 0.5), number("line2_chorus_depth_ms", 0),
        number("line2_comb_time_ms", 2), number("line2_comb_feedback", 50),
        number("line3_time_mode", 0), number("line3_time_ms", 7), number("line3_division", 2),
        number("line3_feedback", 0), number("line3_cross_feedback", 0),
        number("line3_level", 100), number("line3_pan", 65),
        number("line3_ring_mod_frequency_hz", 440), number("line3_ring_mod_mix", 0),
        number("line3_bandpass_frequency_hz", 1000), number("line3_bandpass_q", 1),
        number("line3_chorus_rate_hz", 0.5), number("line3_chorus_depth_ms", 0),
        number("line3_comb_time_ms", 2), number("line3_comb_feedback", 50),
        number("line4_time_mode", 0), number("line4_time_ms", 11), number("line4_division", 0),
        number("line4_feedback", 0), number("line4_cross_feedback", 0),
        number("line4_level", 100), number("line4_pan", 100),
        number("line4_ring_mod_frequency_hz", 440), number("line4_ring_mod_mix", 0),
        number("line4_bandpass_frequency_hz", 1000), number("line4_bandpass_q", 1),
        number("line4_chorus_rate_hz", 0.5), number("line4_chorus_depth_ms", 0),
        number("line4_comb_time_ms", 2), number("line4_comb_feedback", 50),
    });
    tabletfx::MultiDelayParameters p;
    p.time_ms = {3, 5, 7, 11};
    p.input_select = tabletfx::MultiDelayInputSelect::left;
    p.feedback[0] = 0.32F;
    p.cross_feedback[1] = -0.2F;
    p.level[1] = -0.5F;
    p.pan[3] = 1;
    p.series_feedback = -0.32F;
    p.master_filter_q_scale = 1;
    p.diffusor_filter_q[0] = 1;
    p.motor_speed = 0.8F;
    p.low_cut_slope_db_per_octave = 18;
    p.mix = 0.6F;
    p.global_mix_enabled = true;
    p.global_mix_offset = 0.1F;
    p.echo_drive_enabled = true;
    p.master_ring_mod_mix = 0.5F;
    p.ring_mod_mix[0] = 0.8F;
    p.master_comb_depth = 0.3F;
    for (unsigned mode = 0; mode < 6; ++mode) {
        p.topology = static_cast<tabletfx::MultiDelayTopology>(mode);
        check_drive_preset(base, number("topology", mode),
                           tabletfx::MultiDelay(48000, 2000, p), 0, 60);
    }

    // Series accumulates all four times. A longest-line-only guard cuts it short.
    base.enabled = true;
    base.parameters.front() = number("topology", 1);
    for (auto& param : base.parameters)
        if (param.id == "comb_master_depth") param.value = 0.0;
    PresetGraphRuntime runtime;
    std::string error;
    const auto source = document("preset.series", {base});
    require(runtime.configure(48000, 2, 128, error) && runtime.load_initial(source, {}, error),
            "Load series delay");
    constexpr auto minimum = 2 * 26 * 48 + 128 + RealtimeEffectGraphSwitcher::kTailRampFrames;
    require(!runtime.request(source, {}, GraphTailPolicy::drain(minimum - 1, 128), error),
            "Reject a short series drain");
    require(runtime.request(source, {}, GraphTailPolicy::drain(minimum, 128), error),
            "Accept a complete series drain");
}

void test_shuffle_preset() {
    using Command = PresetGraphRuntime::ShuffleCommand;
    auto preset = document("preset.shuffle", {stage("stage.loop", "shuffling-looper", true, {
        number("slices", 6), number("sequence_length", 12), number("shuffle", 0.65),
        number("pitch_probability", 0.35), number("reverse_probability", 0.2),
        number("repeat_probability", 0.3), number("smoothing", 0), number("sequence_drift", 0.1),
        number("playback", 0.75), number("low_cut_hz", 0), number("high_cut_hz", 0),
        number("interval1_semitones", -7), number("interval2_semitones", 5),
        number("quantize_recording", 0), number("tempo_bpm", 108),
    })});
    Scene quiet;
    quiet.id = "scene.quiet";
    quiet.name = "Quiet";
    quiet.overrides.push_back(SceneOverride{"stage.loop", true, {number("playback", 0.25)}});
    preset.scenes.push_back(quiet);
    auto invalid = preset;
    invalid.scenes[0].overrides[0].parameters = {number("low_cut_hz", 19)};
    std::string json, error;
    require(!serialize(invalid, json, error), "Reject clamped scene cut");
    invalid = preset;
    invalid.stages.push_back(preset.stages.front());
    invalid.stages.back().id = "stage.second";
    require(!serialize(invalid, json, error), "Single shuffle transport per graph");
    PresetGraphRuntime runtime;
    require(runtime.configure(48000, 2, 128, error) &&
            runtime.load_initial(preset, {}, error), "Load shuffle preset");
    std::array<float, 256> input{}, output{};
    for (const float level : {0.75F, 0.25F}) {
        if (level < 0.5F) {
            require(runtime.request(preset, quiet.id, GraphTailPolicy::cut(), error) &&
                    !runtime.shuffle_transport(Command::Record), "Guard shuffle during handoff");
            for (int i = 0; i < 4; ++i) require(runtime.process(input, output), "Switch shuffle");
            require(runtime.reclaim_retired(), "Release old shuffle graph");
        }
        input.fill(0.25F);
        const auto before = allocation_count.load();
        count_allocations.store(true);
        bool ok = !runtime.shuffle_transport(Command::Play) &&
            runtime.shuffle_transport(Command::Record) && runtime.process(input, output) &&
            input == output && runtime.shuffle_transport(Command::Finish) &&
            runtime.shuffle_transport(Command::Randomize) && runtime.shuffle_transport(Command::Stop) &&
            runtime.shuffle_transport(Command::Play);
        input.fill(0);
        ok = ok && runtime.process(input, output) && runtime.shuffle_transport(Command::Stop);
        count_allocations.store(false);
        require(ok && before == allocation_count.load(), "Allocation-free shuffle transport");
        require(std::abs(output.back() - 0.25F * level) < 1e-5F, "Shuffle scene level");
    }
    require(runtime.shuffle_transport(Command::Clear) && !runtime.shuffle_transport(Command::Play),
            "Explicit shuffle clear");
}

void test_phrase_preset() {
    using Command = PresetGraphRuntime::PhraseCommand;
    auto preset = document("preset.loop", {stage("stage.loop", "phrase-looper", true, {
        number("reverse", 0), number("speed", 0), number("overdub", 0.75),
        number("doubler_db", -5), number("playback_db", 0), number("high_pass_hz", 0),
        number("low_pass_hz", 0), number("threshold_db", -36), number("quantize", 0),
        number("tempo_bpm", 108), number("subdivision", 2), number("speed_sync", 0),
        number("quantize_speed", 0),
    })});
    Scene quiet;
    quiet.id = "scene.quiet";
    quiet.name = "Quiet";
    quiet.overrides.push_back(SceneOverride{"stage.loop", true, {number("playback_db", -20)}});
    preset.scenes.push_back(quiet);
    auto duplicate = preset;
    duplicate.stages.push_back(preset.stages.front());
    duplicate.stages.back().id = "stage.second";
    std::string json, reason;
    require(!serialize(duplicate, json, reason), "Single phrase transport per graph");
    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(48000, 2, 128, error) &&
            runtime.load_initial(preset, {}, error), "Load phrase preset");
    std::array<float, 256> input{}, output{};
    for (const float level : {1.0F, 0.1F}) {
        if (level < 1) {
            require(runtime.request(preset, quiet.id, GraphTailPolicy::cut(), error) &&
                    !runtime.phrase_transport(Command::Record), "Guard transport during handoff");
            for (int i = 0; i < 4; ++i) require(runtime.process(input, output), "Switch loop");
            require(runtime.reclaim_retired(), "Release old loop");
        }
        input.fill(0.25F);
        const auto before = allocation_count.load();
        count_allocations.store(true);
        bool ok = !runtime.phrase_transport(Command::Play) &&
            runtime.phrase_transport(Command::Record) && runtime.process(input, output) &&
            input == output && runtime.phrase_transport(Command::Stop) &&
            runtime.phrase_transport(Command::Play);
        input.fill(0);
        ok = ok && runtime.process(input, output);
        count_allocations.store(false);
        require(ok && before == allocation_count.load(), "Allocation-free loop transport");
        require(std::abs(output.back() - 0.25F * level) < 1e-5F, "Loop scene level");
    }
}


void test_drive_presets() {
    {
        auto bank = stage("stage.drive", "harmonic-resonator", true, {
            number("root_frequency_hz", 713), number("decay_seconds", 6.25),
            number("brightness", 0.64), number("mix", 0.72)});
        PresetGraphRuntime low_rate;
        std::string reason;
        require(low_rate.configure(8000, 2, 128, reason) &&
                !low_rate.load_initial(document("preset.bank", {bank}), {}, reason) &&
                reason.find("resonator root") != std::string::npos, "Reject silently retuned resonator");
    }
    check_drive_preset(stage("stage.drive", "harmonic-resonator", false, {
        number("root_frequency_hz", 110), number("decay_seconds", 6.25),
        number("brightness", 0.64), number("mix", 0.72)}),
        number("root_frequency_hz", 713), tabletfx::HarmonicResonator(48000, {713, 6.25F, 0.64F, 0.72F}));
    check_drive_preset(stage("stage.drive", "bit-crusher", false, {
        number("bit_depth", 16), number("sample_rate_divisor", 4), number("mix", 0.65)}),
        number("bit_depth", 8), tabletfx::BitCrusher(48000, 2, {8, 4, 0.65F}));
    check_drive_preset(stage("stage.drive", "notch-filter", false, {
        number("frequency_hz", 1000), number("q", 6.25), number("mix", 0.72)}),
        number("frequency_hz", 713), tabletfx::NotchFilter(48000, {713, 6.25F, 0.72F}));
    for (const unsigned solo : {0U, 3U}) {
        tabletfx::FiveBandParametricEQ reference(48000, 2);
        auto bands = reference.parameters();
        bands[0].shape = tabletfx::FiveBandEQShape::LowCut;
        bands[0].slope_db_per_octave = 24;
        bands[2] = {850, 6, 1.25F, tabletfx::FiveBandEQShape::Peaking, 12, false};
        bands[4] = {8000, -3, 0.825F, tabletfx::FiveBandEQShape::HighShelf2};
        reference.configure(bands);
        reference.set_solo_band(solo);
        auto eq = stage("stage.drive", "five-band-parametric-eq", false, {number("solo_band", solo ? 0 : 3)});
        for (std::size_t i = 0; i < bands.size(); ++i) {
            const auto key = "band_" + std::to_string(i + 1);
            const auto& b = bands[i];
            eq.parameters.push_back(number(key + "_hz", b.frequency_hz));
            eq.parameters.push_back(number(key + "_db", b.gain_db));
            eq.parameters.push_back(number(key + "_q", std::round(b.q * 1000) / 1000.0));
            eq.parameters.push_back(number(key + "_shape", static_cast<unsigned>(b.shape)));
            eq.parameters.push_back(number(key + "_slope", b.slope_db_per_octave));
            eq.parameters.push_back(number(key + "_enabled", b.enabled ? 1 : 0));
        }
        check_drive_preset(eq, number("solo_band", solo), reference);
    }
    for (const bool seven : {false, true}) {
        auto bass = stage("stage.drive", "bass-graphic-eq", false, {
            number("layout", seven ? 0 : 1), number("band_1_db", 0), number("band_2_db", 2.5),
            number("band_3_db", 0), number("band_4_db", 0), number("band_5_db", -6),
            number("band_6_db", 0), number("band_7_db", 0)});
        tabletfx::BassGraphicEQ reference(48000, 2, seven ? tabletfx::BassGraphicEQLayout::SevenBand
                                                        : tabletfx::BassGraphicEQLayout::FourBand);
        require(reference.set_band_gain_db(1, 2.5F), "Set bass EQ second slot");
        if (seven) require(reference.set_band_gain_db(4, -6), "Restore hidden bass gain");
        check_drive_preset(bass, number("layout", seven ? 1 : 0), reference);
    }
    check_drive_preset(stage("stage.drive", "wah", false, {
        number("position", 0.5), number("minimum_hz", 280), number("maximum_hz", 3175),
        number("resonance_q", 5.2), number("level_db", -2.5)}), number("position", 0.73),
        tabletfx::Wah(48000, 2, {0.73F, 280, 3175, 5.2F, -2.5F}));
    check_drive_preset(stage("stage.drive", "high-pass", false, {number("cutoff_hz", 80)}),
        number("cutoff_hz", 317), tabletfx::HighPassFilter(48000, 2, 317));
    check_drive_preset(stage("stage.drive", "low-pass", false, {number("cutoff_hz", 12000)}),
        number("cutoff_hz", 1357), tabletfx::LowPassFilter(48000, 2, 1357));
    auto rhythm = stage("stage.drive", "rhythm-tap-delay", false, {
        number("tap_count", 2), number("tempo_bpm", 150), number("quantize", 0),
        number("feedback_percent", 25), number("decay_percent", 0), number("spread_percent", 50),
        number("pan_shape", 1), number("pan_alpha_percent", 100), number("low_cut_hz", 0),
        number("high_cut_hz", 20000), number("mix", 0.5), number("level_db", 0),
        number("mono", 0), number("input_gain_db", -3), number("global_mix_enabled", 0),
        number("global_mix_offset", 0), number("balance_percent", 15), number("bypass_mode", 0),
    });
    tabletfx::RhythmTapDelayParameters tapPattern;
    tapPattern.common.tap_count = 2;
    tapPattern.common.tempo_bpm = 150;
    tapPattern.common.mix = 0.5F;
    tapPattern.common.low_cut_hz = 0;
    tapPattern.common.decay_percent = 0;
    tapPattern.input_gain_db = -3;
    tapPattern.balance_percent = 15;
    for (int i = 1; i <= 10; ++i) {
        rhythm.parameters.push_back(number("interval_" + std::to_string(i), i));
        rhythm.parameters.push_back(number("tap_" + std::to_string(i) + "_db", i == 2 ? -6 : 0));
        tapPattern.tap_time_values[i - 1] = static_cast<float>(i);
    }
    tapPattern.common.tap_level_db[1] = -6;
    for (auto division : {tabletfx::TenTapDivision::free, tabletfx::TenTapDivision::sixteenth}) {
        tapPattern.quantize = division;
        check_drive_preset(rhythm, number("quantize", static_cast<int>(division)),
                           tabletfx::RhythmTapDelay(48000, 2, tapPattern), 0, 160);
    }
    tabletfx::PlexDelayParameters plexPattern;
    plexPattern.bypass_mode = tabletfx::PlexDelayBypassMode::thru;
    plexPattern.active_lines = 8;
    plexPattern.input_select = tabletfx::PlexDelayInputSelect::right;
    plexPattern.tempo_bpm = 147;
    plexPattern.master_time = 1.25F;
    plexPattern.master_level = 0.9F;
    plexPattern.master_pan = 1.2F;
    plexPattern.decay_seconds = 4.5F;
    plexPattern.diffusion = 0.35F;
    plexPattern.input_diffusion_mix = 0.25F;
    plexPattern.input_diffusion_time_ms = 13.2F;
    plexPattern.low_cut_hz = 120;
    plexPattern.high_cut_hz = 16000;
    plexPattern.pre_delay_ms = 18;
    plexPattern.stack_mode = tabletfx::PlexDelayStackMode::stack;
    plexPattern.pitch_shift_enabled = true;
    plexPattern.master_pitch = 1.2F;
    plexPattern.master_detune = 0.75F;
    plexPattern.pitch_direction = tabletfx::PlexPitchDirection::reverse;
    plexPattern.pitch_granule_length_ms = 6.125F;
    plexPattern.input_gain_db = -3.5F;
    plexPattern.mix = 0.45F;
    plexPattern.global_mix_enabled = true;
    plexPattern.global_mix_offset_percentage_points = -7;
    plexPattern.level_db = -2.5F;
    plexPattern.balance = -0.2F;
    plexPattern.wet_filter_type = tabletfx::PlexWetFilterType::peaking;
    plexPattern.wet_filter_frequency_hz = 850;
    plexPattern.wet_filter_q = 1.25F;
    plexPattern.wet_filter_gain_db = 3.5F;
    plexPattern.filter_lfo_enabled = true;
    plexPattern.filter_lfo_type = tabletfx::PlexFilterLfoType::triangle;
    plexPattern.filter_lfo_rate_hz = 0.77F;
    plexPattern.filter_mod_frequency_hz = 850;
    plexPattern.delay_lfo_enabled = true;
    plexPattern.delay_lfo_rate_hz = 0.75F;
    plexPattern.delay_lfo_depth_ms = 1.5F;
    plexPattern.delay_lfo_tempo_sync = true;
    plexPattern.delay_lfo_division = tabletfx::DelayDivision::eighth;
    plexPattern.envelope_enabled = true;
    plexPattern.envelope_threshold_db = -30;
    plexPattern.envelope_attack_ms = 33;
    plexPattern.envelope_release_ms = 120;
    plexPattern.ducker_attenuation_db = 6.5F;
    plexPattern.ducker_threshold_db = -33;
    plexPattern.ducker_release_ms = 230;
    plexPattern.stereo_spread = 1.25F;
    plexPattern.time_mode[0] = tabletfx::DelayTimeMode::tempo_sync;
    plexPattern.division[0] = tabletfx::DelayDivision::eighth;
    plexPattern.line_level[0] = 0.7F;
    plexPattern.time_ms[7] = 1500;
    plexPattern.line_pan[7] = 1;
    plexPattern.pitch_shift_semitones[7] = 7;
    plexPattern.pitch_detune_cents[7] = 23;
    auto plex = stage("stage.drive", "plex-delay", false, {});
    const auto plexNumber = [&plex](std::string key, double value) {
        plex.parameters.push_back(number(std::move(key), value));
    };
    plexNumber("pitch_mode", 2);
    plexNumber("bypass_mode", 0);
    plexNumber("pitch_granule_length_ms", plexPattern.pitch_granule_length_ms);
    plexNumber("active_lines", plexPattern.active_lines);
    plexNumber("input_select", static_cast<unsigned>(plexPattern.input_select));
    plexNumber("tempo_bpm", plexPattern.tempo_bpm);
    plexNumber("master_time", plexPattern.master_time);
    plexNumber("master_level_percent", 90);
    plexNumber("master_pan_percent", 120);
    plexNumber("decay_seconds", plexPattern.decay_seconds);
    plexNumber("diffusion_percent", 35);
    plexNumber("input_diffusion_mix_percent", 25);
    plexNumber("input_diffusion_time_ms", 13.2);
    plexNumber("low_cut_hz", plexPattern.low_cut_hz);
    plexNumber("high_cut_hz", plexPattern.high_cut_hz);
    plexNumber("pre_delay_ms", plexPattern.pre_delay_ms);
    plexNumber("stack_mode", static_cast<unsigned>(plexPattern.stack_mode));
    plexNumber("master_pitch_percent", 120);
    plexNumber("master_detune_percent", 75);
    plexNumber("pitch_direction", static_cast<unsigned>(plexPattern.pitch_direction));
    plexNumber("input_gain_db", plexPattern.input_gain_db);
    plexNumber("mix_percent", 45);
    plexNumber("global_mix_enabled", 1);
    plexNumber("global_mix_offset_pp", plexPattern.global_mix_offset_percentage_points);
    plexNumber("kill_dry", 0);
    plexNumber("level_db", plexPattern.level_db);
    plexNumber("balance_percent", -20);
    plexNumber("wet_filter_type", static_cast<unsigned>(plexPattern.wet_filter_type));
    plexNumber("wet_filter_frequency_hz", plexPattern.wet_filter_frequency_hz);
    plexNumber("wet_filter_q", plexPattern.wet_filter_q);
    plexNumber("wet_filter_gain_db", plexPattern.wet_filter_gain_db);
    plexNumber("filter_lfo_enabled", 1);
    plexNumber("filter_lfo_type", static_cast<unsigned>(plexPattern.filter_lfo_type));
    plexNumber("filter_lfo_rate_hz", 0.77);
    plexNumber("filter_mod_frequency_hz", plexPattern.filter_mod_frequency_hz);
    plexNumber("delay_lfo_enabled", 1);
    plexNumber("delay_lfo_rate_hz", plexPattern.delay_lfo_rate_hz);
    plexNumber("delay_lfo_depth_ms", plexPattern.delay_lfo_depth_ms);
    plexNumber("delay_lfo_tempo_sync", 1);
    plexNumber("delay_lfo_division", static_cast<unsigned>(plexPattern.delay_lfo_division));
    plexNumber("envelope_enabled", 1);
    plexNumber("envelope_threshold_db", plexPattern.envelope_threshold_db);
    plexNumber("envelope_attack_ms", plexPattern.envelope_attack_ms);
    plexNumber("envelope_release_ms", plexPattern.envelope_release_ms);
    plexNumber("ducker_attenuation_db", plexPattern.ducker_attenuation_db);
    plexNumber("ducker_threshold_db", plexPattern.ducker_threshold_db);
    plexNumber("ducker_release_ms", plexPattern.ducker_release_ms);
    plexNumber("stereo_spread_percent", 125);
    for (std::size_t i = 0; i < 8; ++i) {
        const auto line = "line_" + std::to_string(i + 1);
        plexNumber(line + "_time_ms", plexPattern.time_ms[i]);
        plexNumber(line + "_time_mode", static_cast<unsigned>(plexPattern.time_mode[i]));
        plexNumber(line + "_division", static_cast<unsigned>(plexPattern.division[i]));
        plexNumber(line + "_level_percent", std::round(plexPattern.line_level[i] * 100));
        plexNumber(line + "_pan_percent", std::round(plexPattern.line_pan[i] * 100));
        plexNumber(line + "_pitch_shift_semitones", plexPattern.pitch_shift_semitones[i]);
        plexNumber(line + "_pitch_detune_cents", plexPattern.pitch_detune_cents[i]);
    }
    require(plex.parameters.size() == kPlexDelayParameters,
            "Plex stage contains all 104 controls");
    auto scenePlex = plexPattern;
    scenePlex.pitch_shift_semitones[7] = -12;
    check_drive_preset(plex, number("line_8_pitch_shift_semitones", -12),
                       tabletfx::PlexDelay(48000, 2000, scenePlex), 0, 120);
    auto sequence = stage("stage.drive", "pitch-sequence", false, {
        number("steps", 4), number("run", 0), number("time_mode", 0), number("division", 7),
        number("free_step_ms", 20), number("tempo_bpm", 150), number("glide_ms", 15),
        number("glitch_depth_semitones", 3), number("glitch_interval_ms", 25),
        number("freeze_window_ms", 60), number("mix", 0.75), number("level", 1),
    });
    tabletfx::effects::PitchSequenceParameters seq;
    seq.run = true;
    seq.free_step_ms = 20;
    seq.tempo_bpm = 150;
    seq.division = tabletfx::DelayDivision::eighth;
    seq.glitch_depth_semitones = 3;
    seq.glitch_interval_ms = 25;
    seq.freeze_window_ms = 60;
    seq.mix = 0.75F;
    seq.mode[1] = tabletfx::effects::PitchSequenceStepMode::Glitch;
    seq.mode[2] = seq.mode[15] = tabletfx::effects::PitchSequenceStepMode::Freeze;
    seq.semitones[15] = -12;
    for (std::size_t i = 0; i < seq.semitones.size(); ++i) {
        const auto key = std::to_string(i + 1);
        sequence.parameters.push_back(number("shift_" + key, seq.semitones[i]));
        sequence.parameters.push_back(number("mode_" + key, static_cast<int>(seq.mode[i])));
    }
    tabletfx::effects::PitchSequence reference_sequence(48000, 2, seq);
    reference_sequence.begin_live_activation();
    check_drive_preset(sequence, number("run", 1), reference_sequence, 2, 90);

    const auto porta = stage("stage.drive", "porta-preamp", false, {
        number("gain_1_db", 21.5), number("gain_2_db", 9), number("bass_db", 3.5),
        number("treble_db", -2), number("level_db", -7.5),
    });
    for (const float trim : {-7.5F, -24.0F}) {
        check_drive_preset(porta, number("level_db", trim),
                           tabletfx::PortaPreamp(48000, {21.5F, 9, 3.5F, -2, trim}));
    }

    const auto vibe = stage("stage.drive", "vibe", false, {
        number("rate_hz", 4), number("depth", 0.65), number("trem", 0.8), number("stages", 1),
        number("spread", 1), number("level", 0.9), number("rate_mode", 0),
        number("note_division", 7), number("tempo_bpm", 180),
    });
    for (const bool sync : {false, true}) {
        using Rate = tabletfx::VibeRateMode;
        tabletfx::VibeParameters p{4, 0.65F, 0.8F, 1, 1, 0.9F,
            sync ? Rate::TempoNote : Rate::Free, tabletfx::VibeNoteDivision::Eighth, 180};
        check_drive_preset(vibe, number("rate_mode", sync ? 1 : 0),
                           tabletfx::Vibe(48000, 2, p), 0, 120);
    }

    const auto dual = stage("stage.drive", "dual-engine-distortion", false, {
        number("gain_a", 0.2), number("tone_a", 0.4), number("gain_b", 0.8), number("tone_b", 0.6),
        number("blend", 0.3), number("mode", 0), number("bass_boost", 1), number("level_db", -6.5),
    });
    for (const bool series : {false, true}) {
        using Mode = tabletfx::DualEngineDistortionMode;
        tabletfx::DualEngineDistortionParameters p{0.2F, 0.4F, 0.8F, 0.6F, 0.3F,
            series ? Mode::Series : Mode::Blend, true, -6.5F};
        check_drive_preset(dual, number("mode", series ? 1 : 0),
                           tabletfx::DualEngineDistortion(48000, p));
    }

    const auto de_esser = stage("stage.drive", "de-esser", false, {
        number("detector_frequency_hz", 2400), number("detector_q", 0.8),
        number("threshold_dbfs", -68), number("max_reduction_db", 0),
        number("attack_ms", 0), number("release_ms", 50),
    });
    check_drive_preset(de_esser, number("max_reduction_db", 15.5),
                       tabletfx::effects::DeEsser(48000, 2, {2400, 0.8F, -68, 15.5F, 0, 50}));

    const auto mega = stage("stage.drive", "megatap-delay", false, {
        number("delay_time_ms", 200), number("tap_count", 2), number("time_alpha", 1),
        number("time_randomize_percent", 0), number("amplitude_shape", 0), number("amplitude_alpha", 1),
        number("amplitude_randomize_percent", 0), number("pan_shape", 1), number("pan_alpha_percent", 100),
        number("stereo_spread_percent", -35), number("predelay_ms", 25), number("feedback", 0.35),
        number("feedback_tap", 1), number("low_cut_hz", 0), number("high_cut_hz", 20000),
        number("diffusion_mix", 0.4), number("diffusion_time_ms", 8), number("diffusion_lfo_rate_hz", 0.5),
        number("diffusion_lfo_depth_ms", 0.1), number("envelope_threshold_db", -70),
        number("envelope_attack_ms", 125), number("envelope_release_ms", 15), number("input_gain_db", 1.5),
        number("mix", 0.35), number("level_db", -0.5), number("input_select", 1),
        number("envelope_enabled", 1), number("global_mix_enabled", 1), number("global_mix_offset", 0.15),
    });
    auto invalid_mega = document("preset.mega", {mega});
    invalid_mega.stages[0].parameters[12] = number("feedback_tap", 3);
    std::string mega_json, mega_error;
    require(!serialize(invalid_mega, mega_json, mega_error), "Reject unavailable feedback tap");
    for (const int taps : {2, 64}) {
        tabletfx::MegatapDelayParameters p{200, static_cast<std::uint8_t>(taps), 1, 0,
            tabletfx::MegatapAmplitudeShape::constant, 1, 0, tabletfx::MegatapPanShape::increasing,
            100, -35, 25, 0.35F, 1, 0, 20000, 0.4F, 8, 0.5F, 0.1F, -70, 125, 15, 1.5F,
            0.35F, true, 0.15F, -0.5F, tabletfx::MegatapInputSelect::left, true};
        check_drive_preset(mega, number("tap_count", taps), tabletfx::MegatapDelay(48000, 5000, p), 0, 240);
    }

    const auto pan = stage("stage.drive", "auto-pan", false, {
        number("rate_hz", 1.75), number("depth", 0.85), number("waveform", 2),
        number("tempo_sync", 0), number("tempo_bpm", 120), number("division", 8),
    });
    for (const bool sync : {false, true}) {
        tabletfx::AutoPanParameters p{1.75F, 0.85F, tabletfx::AutoPanWaveform::Triangle,
                                     sync, 120, tabletfx::AutoPanDivision::Eighth};
        check_drive_preset(pan, number("tempo_sync", sync ? 1 : 0),
                           tabletfx::AutoPan(48000, p), 0, 240);
    }

    const auto ten_tap = stage("stage.drive", "ten-tap-delay", false, {
        number("tap_count", 10), number("delay_time_ms", 25), number("tempo_bpm", 120),
        number("division", 11), number("decay_percent", 5), number("shuffle_percent", 50),
        number("spread_percent", 65), number("ratio_percent", 80), number("pan_shape", 3),
        number("pan_alpha_percent", 90), number("low_cut_hz", 80), number("high_cut_hz", 8500),
        number("mix", 0.5), number("level_db", -0.5), number("mono", 0),
        number("tap_1_db", 0), number("tap_2_db", -6), number("tap_3_db", 0),
        number("tap_4_db", 0), number("tap_5_db", 0), number("tap_6_db", 0),
        number("tap_7_db", 0), number("tap_8_db", 0), number("tap_9_db", 0),
        number("tap_10_db", -12), number("global_mix_enabled", 1), number("global_mix_offset", 25),
    });
    for (const bool sync : {false, true}) {
        tabletfx::TenTapDelayParameters p{10, 25, 120,
            sync ? tabletfx::TenTapDivision::sixteenth : tabletfx::TenTapDivision::free,
            5, 50, 65, 80, tabletfx::TenTapPanShape::sine, 90, 80, 8500, 0.5F, -0.5F, false,
            {0, -6, 0, 0, 0, 0, 0, 0, 0, -12}, true, 25};
        check_drive_preset(ten_tap, number("division", sync ? 11 : 0),
                           tabletfx::TenTapDelay(48000, 2, 2000, p), 0, 520);
    }

    const auto swell_delay = stage("stage.drive", "auto-swell-delay", false, {
        number("time_ms", 280), number("feedback", 0.45), number("mix", 0.65),
        number("time_mode", 1), number("tap_division", 7), number("tempo_bpm", 150),
        number("swell_ms", 120), number("mod", 0.22), number("tone", 0.8),
        number("sense_db", -60), number("taper", 2), number("dry", 0), number("spillover", 1),
    });
    for (const bool sync : {false, true}) {
        tabletfx::AutoSwellDelayParameters p{280, 0.45F, 0.65F,
            sync ? tabletfx::DelayTimeMode::tempo_sync : tabletfx::DelayTimeMode::milliseconds,
            tabletfx::DelayDivision::eighth, 150, 120, 0.22F, 0.8F, -60,
            tabletfx::AutoSwellDelayTaper::fast, false, true};
        check_drive_preset(swell_delay, number("time_mode", sync ? 1 : 0),
                           tabletfx::AutoSwellDelay(48000, 2, 2000, p), 0, 250);
    }

    const auto harmonic = stage("stage.drive", "harmonic-tremolo", false, {
        number("rate_hz", 4.25), number("depth", 0.8), number("crossover_hz", 950),
        number("waveform", 1), number("tempo_sync", 1), number("tempo_bpm", 96),
        number("division_index", 3), number("stereo_alternation", 1),
        number("smoothing_ms", 15), number("mode", 1),
    });
    for (const bool sync : {false, true}) {
        tabletfx::HarmonicTremoloParameters p{4.25F, 0.8F, 950,
            tabletfx::HarmonicTremoloMode::SixG4A, tabletfx::HarmonicTremoloWaveform::Triangle,
            sync, 96, 0.5F, true, 15};
        check_drive_preset(harmonic, number("tempo_sync", sync ? 1 : 0),
                           tabletfx::HarmonicTremolo(48000, p), 0, 160);
    }

    const auto resonant_delay = stage("stage.drive", "resonant-delay", false, {
        number("time_ms", 125), number("feedback", 0.45), number("center_hz", 1200),
        number("resonance_q", 3.5), number("mix", 0.65),
    });
    for (const double feedback : {0.0, 0.45}) {
        tabletfx::ResonantDelayParameters p{125, static_cast<float>(feedback), 1200, 3.5F, 0.65F};
        check_drive_preset(resonant_delay, number("feedback", feedback),
                           tabletfx::ResonantDelay(48000, 2, 2000, p), 0, 160);
    }

    const auto enhancer = stage("stage.drive", "enhancer", false, {
        number("mode", 0), number("width", 1.25), number("depth", 0.4),
        number("low_cut_hz", 1500), number("high_cut_hz", 1000), number("classic_delay_ms", 9.5),
        number("phase_invert", 2), number("pan_left", 0.15), number("pan_right", 0.85),
        number("balance", -0.2), number("mix", 0.65), number("adt_spread_offset_ms", -12.5),
        number("adt_spread_wobble_percent", 35), number("adt_spread_crossover_hz", 180),
        number("adt_spread_wobble_enabled", 1), number("adt_spread_crossover_enabled", 1),
        number("adt_spread_diffuse_enabled", 0),
    });
    for (int mode = 0; mode < 4; ++mode) {
        tabletfx::EnhancerParameters p{static_cast<tabletfx::EnhancerMode>(mode),
            1.25F, 0.4F, 1500, 1000, 9.5F, tabletfx::EnhancerPhaseInvert::Right,
            0.15F, 0.85F, -0.2F, 0.65F, -12.5F, 35, 180, true, true, false};
        check_drive_preset(enhancer, number("mode", mode), tabletfx::Enhancer(48000, 2, p), 0, 28);
    }

    const auto shimmer = stage("stage.drive", "shimmer-reverb", false, {
        number("decay_seconds", 4.5), number("damping_hz", 7200), number("diffusion", 0.72),
        number("feedback", 0.4), number("high_pass_hz", 160), number("pitch_semitones", 7.5),
        number("shimmer_intensity", 0.6), number("mix", 0.65), number("level_db", -3),
        number("spillover", 1),
    });
    for (double intensity : {0.0, 0.6}) {
        tabletfx::ShimmerReverbParameters p{4.5F, 7200, 0.72F, 0.4F, 160, 7.5F, static_cast<float>(intensity), 0.65F, -3, true};
        check_drive_preset(shimmer, number("shimmer_intensity", intensity),
                           tabletfx::ShimmerReverb(48000, 2, p), 0, 160);
    }

    const auto celestial = stage("stage.drive", "celestial-reverb", false, {
        number("mix", 0.55), number("decay_seconds", 4.35),
        number("pitch_1_semitones", -11.5), number("pitch_2_semitones", 7.5),
        number("pitch_decay_seconds", 3.65), number("high_cut_hz", 7300),
        number("blend", 0.6), number("spillover", 1),
    });
    for (const double pitch : {0.0, -8.5}) {
        tabletfx::CelestialReverbParameters p;
        p.mix = 0.55F;
        p.decay_seconds = 4.35F;
        p.pitch_1_semitones = static_cast<float>(pitch);
        p.pitch_2_semitones = 7.5F;
        p.pitch_decay_seconds = 3.65F;
        p.high_cut_hz = 7300.0F;
        p.blend = 0.6F;
        p.spillover = true;
        check_drive_preset(celestial, number("pitch_1_semitones", pitch),
                           tabletfx::CelestialReverb(48000, 2, p), 0, 160);
    }

    const auto sustain = stage("stage.drive", "feedback-generator", false, {
        number("interval_type", 2), number("feedback_gain", 0.65), number("attack_ms", 25),
        number("release_ms", 750), number("dry_kill", 1), number("dry_level", 0.8),
        number("silence_threshold_db", -65),
    });
    for (unsigned kill : {0U, 1U}) {
        tabletfx::effects::FeedbackGeneratorParameters p{
            tabletfx::effects::FeedbackGeneratorType::OctaveUp, 0.65F, 25, 750,
            static_cast<tabletfx::effects::FeedbackGeneratorDryKill>(kill), 0.8F, -65};
        check_drive_preset(sustain, number("dry_kill", kill),
                           tabletfx::effects::FeedbackGenerator(48000, 2, p), 0, 100);
    }

    const auto pitch_delay = stage("stage.drive", "pitch-feedback-delay", false, {
        number("time_ms", 6000), number("feedback", 0.95), number("mix", 0.65),
        number("pitch_semitones", -4.5),
    });
    // Run beyond the third echo before switching back to the bypassed six-second stage.
    tabletfx::PitchFeedbackDelayParameters repeats{40, 0.95F, 0.65F, -4.5F};
    check_drive_preset(pitch_delay, number("time_ms", 40),
                       tabletfx::PitchFeedbackDelay(48000, 2, 6000, repeats), 0, 100);
    // An accepted time must not silently clamp to the default two-second buffer.
    repeats.time_ms = 6000;
    check_drive_preset(pitch_delay, number("time_ms", 6000),
                       tabletfx::PitchFeedbackDelay(48000, 2, 6000, repeats), 0, 2350);

    const auto grain = stage("stage.drive", "grain-delay", false, {
        number("time_ms", 20), number("feedback", 0.35), number("mix", 0.65),
        number("grain_size_ms", 120), number("overlap", 4), number("pitch_semitones", -7.5),
        number("spray_ms", 30),
    });
    for (float pitch : {-7.5F, 24.0F}) {
        tabletfx::GrainDelayParameters p{20, 0.35F, 0.65F, 120, 4, pitch, 30};
        check_drive_preset(grain, number("pitch_semitones", pitch), tabletfx::GrainDelay(48000, 2, p), 0, 100);
    }

    const auto generator = stage("stage.drive", "note-generator", false, {
        number("voice_count", 2), number("output_level", 0.4),
        number("voice_1_waveform", 0), number("voice_1_note_number", 57),
        number("voice_1_octave", 1), number("voice_1_level", 0.5),
        number("voice_2_waveform", 1), number("voice_2_note_number", 47),
        number("voice_2_octave", 1), number("voice_2_level", 0.4),
        number("voice_3_waveform", 3), number("voice_3_note_number", 52),
        number("voice_3_octave", 0), number("voice_3_level", 0.25)});
    for (unsigned voices : {1U, 3U}) {
        tabletfx::effects::NoteGeneratorParameters p;
        p.voice_count = static_cast<std::uint8_t>(voices);
        p.output_level = 0.4F;
        using Wave = tabletfx::effects::NoteGeneratorWaveform;
        p.voices[0] = {Wave::Sine, 57, 1, 0.5F};
        p.voices[1] = {Wave::Triangle, 47, 1, 0.4F};
        p.voices[2] = {Wave::Square, 52, 0, 0.25F};
        check_drive_preset(generator, number("voice_count", voices), tabletfx::effects::NoteGenerator(48000, p));
    }
    auto arp_stage = stage("stage.drive", "pitch-arpeggiator", false, {
        number("run", 1), number("mix", 0.65), number("output_level", 0.9),
        number("key", 7), number("scale", 2), number("steps", 4), number("repeats", 0),
        number("step_division", 7), number("tempo_bpm", 100), number("free_step_ms", 10),
        number("amplitude_shape", 3), number("amplitude_alpha", 0.4),
        number("pan_shape", 3), number("pan_alpha", 0.7), number("trigger_threshold_dbfs", -90)});
    tabletfx::effects::PitchArpeggiatorParameters arp;
    arp.run = true;
    arp.mix = 0.65F;
    arp.output_level = 0.9F;
    arp.key = 7;
    arp.scale = tabletfx::effects::DiatonicScale::Dorian;
    arp.step_division = tabletfx::effects::PitchArpeggiatorDivision::Free;
    arp.tempo_bpm = 100;
    arp.free_step_ms = 10;
    arp.amplitude_shape = tabletfx::effects::PitchArpeggiatorAmplitudeShape::Triangle;
    arp.amplitude_alpha = 0.4F;
    arp.pan_shape = tabletfx::effects::PitchArpeggiatorPanShape::PingPong;
    arp.pan_alpha = 0.7F;
    arp.stage_shift_scale_degrees[15] = -24;
    for (std::size_t i = 0; i < 16; ++i)
        arp_stage.parameters.push_back(number("step_" + std::to_string(i + 1), arp.stage_shift_scale_degrees[i]));
    auto reference_arp = std::make_unique<tabletfx::effects::PitchArpeggiator>(48000, arp);
    reference_arp->begin_live_activation();
    check_drive_preset(arp_stage, number("step_division", 0), *reference_arp, 2);
    const auto harmony = stage("stage.drive", "diatonic-harmonizer", false, {
        number("mix", 0.65), number("pitch_interval", 14), number("key", 7),
        number("scale", 13), number("tone_hz", 6500), number("delay_ms", 0),
        number("feedback", 0.3), number("tap_division", 0), number("tempo_bpm", 100),
        number("note_count", 6), number("note_1", 0), number("note_2", 2),
        number("note_3", 4), number("note_4", 5), number("note_5", 7),
        number("note_6", 10), number("note_7", 0), number("note_8", 0)});
    auto reference_harmony = std::make_unique<tabletfx::effects::DiatonicHarmonizer>(48000, 14);
    tabletfx::effects::DiatonicHarmonizerConfig scale_config;
    scale_config.mix = 0.65F;
    scale_config.pitch_interval = 14;
    scale_config.key = 7;
    scale_config.scale = tabletfx::effects::DiatonicScale::Custom;
    scale_config.tone_hz = 6500;
    scale_config.feedback = 0.3F;
    scale_config.tempo_bpm = 100;
    scale_config.custom_scale_note_count = 6;
    scale_config.custom_scale_notes = {0, 2, 4, 5, 7, 10, 0, 0};
    reference_harmony->configure(scale_config);
    reference_harmony->begin_live_activation();
    check_drive_preset(harmony, number("scale", 13), *reference_harmony, 2);
    auto invalid_harmony = document("preset.scale", {harmony});
    invalid_harmony.stages[0].parameters[11] = number("note_2", 0);
    std::string scale_error;
    require(!validate(invalid_harmony, scale_error), "Reject repeated scale offsets");
    const auto resonator = stage("stage.drive", "four-band-resonator", false, {
        number("mode", 0), number("chord", 6), number("master_frequency", 1.25),
        number("band_1_frequency_hz", 110), number("band_2_frequency_hz", 330), number("band_3_frequency_hz", 220),
        number("band_4_frequency_hz", 329.63), number("chord_root_frequency_hz", 196), number("band_1_feedback", 0.75),
        number("band_2_feedback", 0.75), number("band_3_feedback", 0.75), number("band_4_feedback", 0.75),
        number("band_1_q", 2), number("band_2_q", 2), number("band_3_q", 2),
        number("band_4_q", 2), number("band_1_level", 0.5), number("band_2_level", 0.5),
        number("band_3_level", 0.5), number("band_4_level", 0.5), number("band_1_pan", -0.75),
        number("band_2_pan", -0.25), number("band_3_pan", 0.25), number("band_4_pan", 0.75),
        number("band_1_filter_location", 0), number("band_2_filter_location", 1), number("band_3_filter_location", 1),
        number("band_4_filter_location", 1), number("input_mode", 0), number("master_level", 1),
        number("master_pan", -0.5), number("master_feedback", 1), number("master_q", 1),
        number("mix", 0.65), number("input_gain_db", 0), number("bypass_mode", 0),
        number("output_level_db", -3), number("balance_percent", 0), number("global_mix_enabled", 1),
        number("global_mix_offset_pp", -15)});
    for (bool chordMode : {false, true}) {
        tabletfx::FourBandResonatorParameters p;
        if (chordMode) p.mode = tabletfx::FourBandResonatorMode::Chord;
        p.chord = tabletfx::FourBandResonatorChord::Minor7;
        p.master_frequency = 1.25F;
        p.manual_frequency_hz[1] = 330;
        p.chord_root_frequency_hz = 196;
        p.filter_location[0] = tabletfx::FourBandResonatorFilterLocation::Pre;
        p.master_pan = -0.5F;
        p.mix = 0.65F;
        p.output_level_db = -3;
        p.global_mix_enabled = true;
        p.global_mix_offset_percentage_points = -15;
        check_drive_preset(resonator, number("mode", chordMode), tabletfx::FourBandResonator(48000, p));
    }
    for (bool stereo : {false, true}) {
        tabletfx::effects::TripleDoubleChorus reference(48000);
        reference.configure({true, true, 1.25F, 10, 6, 14, -0.2F, 0.65F, stereo});
        reference.reset();
        check_drive_preset(stage("stage.drive", "triple-double-chorus", false, {
            number("preset_switch", 1), number("manual_switch", 0), number("rate_hz", 1.25),
            number("left_depth_ms", 10), number("center_depth_ms", 6), number("right_depth_ms", 14),
            number("feedback", -0.2), number("sparkle", 0.65), number("stereo_switch", stereo)}),
            number("manual_switch", 1), std::move(reference));
    }
    for (unsigned version : {0U, 1U}) {
        const auto dimension = stage("stage.drive", "dimension-chorus", false, {
            number("version", version), number("mode", 0), number("mix", 0.65), number("level_db", -3.5)});
        for (unsigned mode : {2U, 9U}) {
            check_drive_preset(dimension, number("mode", mode),
                tabletfx::DimensionChorus(48000, 2, {static_cast<tabletfx::DimensionChorusVersion>(version),
                    static_cast<tabletfx::DimensionChorusMode>(mode), 0.65F, -3.5F}));
        }
    }
    auto formant = stage("stage.drive", "formant-filter", false, {
        number("vowel_position", 1.5), number("resonance_q", 5.5), number("mix", 0.78),
        number("level_db", -2), number("three_vowel_morph", 1), number("start_vowel", 0),
        number("middle_vowel", 2), number("end_vowel", 7), number("control_percent", 65),
        number("balance_percent", -25), number("control_source", 0), number("control_lfo_waveform", 1),
        number("control_lfo_rate_hz", 1.25), number("control_lfo_min_percent", 12),
        number("control_lfo_max_percent", 86), number("bypass_mode", 0), number("control_expression_position", 0.72)});
    for (unsigned source : {0U, 1U, 2U}) {
        check_drive_preset(formant, number("control_source", source),
            tabletfx::FormantFilter(48000, {1.5F, 5.5F, 0.78F, -2, true, tabletfx::FormantVowel::aaa,
                tabletfx::FormantVowel::iii, tabletfx::FormantVowel::aww, 65, -25, source == 1,
                tabletfx::FormantControlLfoWaveform::triangle, 1.25F, 12, 86, source == 2, 0.72F}));
    }
    {
        PresetGraphRuntime muted;
        std::string reason;
        formant.parameters[15] = number("bypass_mode", 1);
        std::array<float, 256> input{}, output{};
        input.fill(0.25F);
        require(muted.configure(48000, 2, 128, reason) &&
                muted.load_initial(document("preset.mute", {formant}), {}, reason) &&
                muted.process(input, output) && output == std::array<float, 256>{}, "Formant mute bypass");
    }
    auto sweep = stage("stage.drive", "sweep-delay", false, {
        number("time_ms", 5), number("feedback", 0.25), number("mix", 0.35),
        number("start_hz", 4800), number("stop_hz", 300), number("resonance_q", 2.5),
        number("rate_hz", 1.25), number("waveform", 1), number("phase_degrees", 180),
        number("filter_type", 2), number("sweep_rate_mode", 0), number("sweep_tempo_bpm", 300),
        number("sweep_tempo_division", 13)});
    for (unsigned mode : {0U, 1U}) {
        check_drive_preset(sweep, number("sweep_rate_mode", mode),
            tabletfx::SweepDelay(48000, 2, 2000, {5, 0.25F, 0.35F, 4800, 300, 2.5F, 1.25F,
                tabletfx::SweepDelayWaveform::triangle, 180, tabletfx::SweepDelayFilterType::highpass,
                static_cast<tabletfx::DelayTimeMode>(mode), 300, tabletfx::DelayDivision::sixty_fourth}));
    }
    {
        PresetGraphRuntime low_rate;
        std::string reason;
        sweep.enabled = true;
        require(low_rate.configure(8000, 2, 128, reason) &&
                !low_rate.load_initial(document("preset.sweep", {sweep}), {}, reason) &&
                reason.find("Sweep Delay cutoff") != std::string::npos, "Reject out-of-band sweep start");
    }
    auto filtered = stage("stage.drive", "filtered-delay", false, {
        number("time_ms", 5), number("feedback", 0.42), number("mix", 0.35),
        number("low_cut_hz", 240), number("high_cut_hz", 4500), number("time_mode", 0),
        number("tempo_bpm", 300), number("division", 13)});
    for (unsigned mode : {0U, 1U}) {
        check_drive_preset(filtered, number("time_mode", mode),
            tabletfx::FilteredDelay(48000, 2, 2000, {5, 0.42F, 0.35F, 240, 4500,
                static_cast<tabletfx::DelayTimeMode>(mode), 300, tabletfx::DelayDivision::sixty_fourth}));
    }
    {
        PresetGraphRuntime low_rate;
        std::string reason;
        filtered.enabled = true;
        require(low_rate.configure(8000, 2, 128, reason) &&
                !low_rate.load_initial(document("preset.filtered", {filtered}), {}, reason) &&
                reason.find("Filtered Delay high cut") != std::string::npos, "Reject out-of-band repeat filter");
    }
    const auto modulated = stage("stage.drive", "modulated-delay", false, {
        number("time_ms", 10), number("feedback", 0.38), number("mix", 0.54),
        number("rate_hz", 1.25), number("depth_ms", 14), number("waveform", 0),
        number("stereo_spread_degrees", 120), number("trigger_threshold_db", -32)});
    for (unsigned mode = 0; mode < 4; ++mode) {
        check_drive_preset(modulated, number("waveform", mode),
            tabletfx::ModulatedDelay(48000, 2, 2000, {10, 0.38F, 0.54F, 1.25F, 14,
                static_cast<tabletfx::ModulatedDelayWaveform>(mode), 120, -32}));
    }
    auto duck = stage("stage.drive", "ducking-delay", false, {
        number("time_ms", 430), number("feedback", 0.25), number("mix", 0.57),
        number("threshold_db", -36), number("attenuation_db", 0), number("release_ms", 375),
        number("spillover", 1), number("time_mode", 1), number("tempo_bpm", 300),
        number("tap_division", 13), number("low_cut_hz", 150), number("high_cut_hz", 7000),
        number("mod_rate_hz", 1.25), number("mod_depth_ms", 18), number("modulation_mode", 3)});
    for (float attenuation : {0.0F, 16.0F}) {
        check_drive_preset(duck, number("attenuation_db", attenuation),
            tabletfx::DuckingDelay(48000, 2, 2000, {430, 0.25F, 0.57F, -36, attenuation, 375, true,
                tabletfx::DuckingDelayTimeMode::tempo_sync, 300, tabletfx::DuckingDelayTapDivision::sixty_fourth,
                150, 7000, 1.25F, 18, tabletfx::DuckingDelayModulationMode::triggered_ramp}));
    }
    duck.parameters[10] = number("low_cut_hz", 10);
    std::string duck_error;
    require(!validate(document("preset.duck", {duck}), duck_error), "Reject inaudible filter setting");
    auto reverse = stage("stage.drive", "reverse-delay", false, {
        number("time_ms", 5), number("feedback", 0.25), number("mix", 0.35),
        number("crossfade_ms", 1), number("time_mode", 0), number("division", 6),
        number("tempo_bpm", 100), number("low_cut_hz", 180), number("high_cut_hz", 6200),
        number("forward_level", 0.22), number("spillover", 1), number("run", 0)});
    for (int run : {0, 1}) {
        tabletfx::ReverseDelay reference(48000, 2, 2000, {5, 0.25F, 0.35F, 1,
            tabletfx::DelayTimeMode::milliseconds, tabletfx::DelayDivision::dotted_eighth,
            100, 180, 6200, 0.22F, true});
        reference.set_running(run != 0);
        check_drive_preset(reverse, number("run", run), std::move(reference));
    }
    reverse.parameters[3] = number("crossfade_ms", 2.6);
    std::string reverse_error;
    require(!validate(document("preset.reverse", {reverse}), reverse_error), "Reject long crossfade");
    auto step_filter = stage("stage.drive", "step-filter", false, {
        number("tempo_sync", 1), number("tempo_bpm", 120), number("division", 8),
        number("rate_hz", 8), number("mode", 1), number("minimum_cutoff_hz", 180),
        number("maximum_cutoff_hz", 4750), number("resonance_q", 0.707),
        number("depth", 1), number("shape", 0.15), number("smoothing_ms", 4),
        number("mix", 0.65), number("phase", 0.95)});
    tabletfx::StepFilterParameters filter;
    filter.mode = tabletfx::StepFilterMode::BandPass;
    filter.minimum_cutoff_hz = 180;
    filter.maximum_cutoff_hz = 4750;
    filter.mix = 0.65F;
    filter.phase = 0.95F;
    for (unsigned i = 0; i < 16; ++i)
        step_filter.parameters.push_back(number("step_" + std::to_string(i + 1), i % 2));
    for (unsigned i = 0; i < 16; ++i) filter.steps[i] = static_cast<float>(i % 2);
    filter.steps[15] = 0.63F;
    check_drive_preset(step_filter, number("step_16", 0.63), tabletfx::StepFilter(48000, filter));
    {
        PresetGraphRuntime low_rate;
        std::string reason;
        step_filter.enabled = true;
        require(low_rate.configure(8000, 2, 128, reason) &&
                !low_rate.load_initial(document("preset.filter", {step_filter}), {}, reason) &&
                reason.find("Step Filter cutoff") != std::string::npos, "Reject out-of-band cutoff");
        step_filter.parameters[5] = number("minimum_cutoff_hz", 4800);
        require(!validate(document("preset.filter", {step_filter}), reason), "Reject reversed cutoffs");
    }
    auto slicer = stage("stage.drive", "rhythmic-slicer", false, {
        number("tempo_sync", 1), number("tempo_bpm", 126), number("division", 5),
        number("rate_hz", 7.25), number("depth", 0.45), number("shape", 0.24),
        number("attack_ms", 3.2), number("release_ms", 5.4), number("phase", 0.95)});
    tabletfx::RhythmicSlicerParameters pattern;
    pattern.tempo_bpm = 126;
    pattern.division = tabletfx::RhythmicDivision::Eighth;
    pattern.rate_hz = 7.25F;
    pattern.depth = 0.45F;
    pattern.shape = 0.24F;
    pattern.attack_ms = 3.2F;
    pattern.release_ms = 5.4F;
    pattern.phase = 0.95F; // Start within step 16 to exercise its scene override immediately.
    for (std::size_t i = 0; i < pattern.steps.size(); ++i)
        slicer.parameters.push_back(number("step_" + std::to_string(i + 1), pattern.steps[i]));
    pattern.steps[15] = 0.63F;
    check_drive_preset(slicer, number("step_16", 0.63), tabletfx::RhythmicSlicer(48000, pattern));
    for (unsigned mode = 0; mode < 3; ++mode) {
        tabletfx::RingModulatorParameters ring;
        ring.type = static_cast<tabletfx::RingModulatorType>(mode);
        ring.frequency_hz = 713;
        ring.frequency_multiplier = 1.25F;
        ring.high_cut_hz = 8200;
        ring.mix = 0.64F;
        ring.pitch_tracking = mode == 2;
        ring.tracking_mode = tabletfx::RingModulatorTrackingMode::bass;
        tabletfx::RingModulator reference(48000, 2, ring);
        require(reference.latency_samples() == (mode ? 31U : 0U), "Ring mode latency");
        check_drive_preset(stage("stage.drive", "ring-mod", false, {
            number("type", 0), number("frequency_hz", 713), number("frequency_multiplier", 1.25),
            number("high_cut_hz", 8200), number("mix", 0.64),
            number("pitch_tracking", mode == 2 ? 1 : 0), number("tracking_mode", 1)}),
            number("type", mode), reference);
    }
    tabletfx::RotarySpeakerParameters rotary;
    rotary.tempo_sync = true;
    rotary.tempo_bpm = 132;
    rotary.beats_per_rotation = 0.75F;
    rotary.speed = tabletfx::RotarySpeed::fast;
    rotary.drive = 0.18F;
    rotary.hi_depth = 0.61F;
    rotary.mic_distance = 0.45F;
    rotary.stereo_spread = -0.75F;
    rotary.mix = 0.72F;
    rotary.input_select = tabletfx::RotaryInputSelect::sum;
    rotary.tone_db = -2.3F;
    check_drive_preset(stage("stage.drive", "rotary-speaker", false, {
        number("rate_hz", 6), number("tempo_sync", 1),
        number("tempo_bpm", 132), number("beats_per_rotation", 0.75),
        number("speed", 0), number("slow_speed_multiplier", 0.12),
        number("drive", 0.18), number("hi_depth", 0.61),
        number("high_level", 1), number("low_depth", 0.55),
        number("rotor_length", 0.5), number("low_rate_multi", 0.72),
        number("low_time_constant_ms", 800), number("hi_time_constant_ms", 450),
        number("low_mic_spacing", 0), number("high_mic_spacing", 0),
        number("mic_distance", 0.45), number("stereo_spread", -0.75),
        number("mix", 0.72), number("level", 1),
        number("balance", 0), number("input_select", 3),
        number("tone_db", -2.3)}),
        number("speed", 1), tabletfx::RotarySpeaker(48000, 2, rotary));
    const auto swell = stage("stage.drive", "auto-swell", false, {
        number("threshold_db", -24), number("attack_ms", 5), number("release_ms", 375),
        number("hysteresis_db", 4.5), number("taper", 2), number("volume", 0.82), number("external_right", 0)});
    check_drive_preset(swell, number("threshold_db", -48),
        tabletfx::AutoSwell(48000, {-48, 5, 375, 4.5F, tabletfx::AutoSwellTaper::Log20A, 0.82F}));
    check_external_right(swell,
        tabletfx::AutoSwell(48000, {-24, 5, 375, 4.5F, tabletfx::AutoSwellTaper::Log20A, 0.82F}));
    const auto gate = stage("stage.drive", "noise-gate", false, {
        number("threshold_db", -60), number("attenuation_db", -96), number("hysteresis_db", 4.5),
        number("attack_ms", 0), number("hold_ms", 40), number("release_ms", 0), number("external_right", 0)});
    check_drive_preset(gate, number("threshold_db", 0),
        tabletfx::NoiseGate(48000, {0, -96, 4.5F, 0, 40, 0}));
    check_external_right(gate, tabletfx::NoiseGate(48000, {-60, -96, 4.5F, 0, 40, 0}));
    const auto pedal = stage("stage.drive", "pedal-compressor", false, {
        number("sensitivity", 0.42), number("sustain", 0.6), number("attack", 0.35),
        number("level_db", 0), number("external_right", 0)});
    check_drive_preset(pedal, number("level_db", -2.5),
        tabletfx::PedalCompressor(48000, {0.42F, 0.6F, 0.35F, -2.5F}));
    check_external_right(pedal, tabletfx::PedalCompressor(48000, {0.42F, 0.6F, 0.35F, 0}));
    const auto optical = stage("stage.drive", "optical-compressor", false, {
        number("threshold_db", -29.5), number("ratio", 3), number("knee_db", 6),
        number("attack_ms", 12.3), number("release_ms", 95), number("program_release_ms", 735),
        number("rms_window_ms", 10), number("makeup_db", 0), number("external_right", 0)});
    check_drive_preset(optical, number("makeup_db", 3),
        tabletfx::OpticalCompressor(48000, {-29.5F, 3, 6, 12.3F, 95, 735, 10, 3}));
    check_external_right(optical, tabletfx::OpticalCompressor(48000, {-29.5F, 3, 6, 12.3F, 95, 735, 10, 0}));
    const auto fet = stage("stage.drive", "fet-compressor", false, {
        number("threshold_db", -29.5), number("ratio", 8), number("knee_db", 2),
        number("attack_ms", 0.4), number("release_ms", 73), number("makeup_db", -2.5),
        number("external_right", 0)});
    check_drive_preset(fet, number("makeup_db", 3),
        tabletfx::FetCompressor(48000, {-29.5F, 8, 2, 0.4F, 73, 3}));
    check_external_right(fet, tabletfx::FetCompressor(48000, {-29.5F, 8, 2, 0.4F, 73, -2.5F}));

    tabletfx::TremoloParameters pulse;
    pulse.rate_hz = 4.25F;
    pulse.depth = 0.6F;
    pulse.waveform = tabletfx::TremoloWaveform::Square;
    pulse.tempo_sync = true;
    pulse.tempo_bpm = 150;
    pulse.beats_per_cycle = 0.25F;
    pulse.lfo_clip_percent = 15;
    pulse.duty_cycle_percent = 40;
    pulse.ducking_amount = 0.3F;
    pulse.start_phase_degrees = 180;
    pulse.start_phase_on_engage = true;
    pulse.shape_percent = 65;
    tabletfx::Tremolo engaged(48000.0F, pulse);
    engaged.engage();
    check_drive_preset(stage("stage.drive", "tremolo", false, {
        number("rate_hz", 4.25), number("depth", 0.6),
        number("waveform", 0), number("tempo_sync", 1),
        number("tempo_bpm", 150), number("division_index", 1),
        number("lfo_clip_percent", 15), number("duty_cycle_percent", 40),
        number("ducking_amount", 0.3), number("start_phase_degrees", 180),
        number("start_phase_on_engage", 1), number("shape_percent", 65)}),
        number("waveform", 2), engaged);

    tabletfx::PhaserParameters phase;
    phase.rate_hz = 1.25F;
    phase.tempo_sync = true;
    phase.tap_division = tabletfx::DelayDivision::dotted_quarter;
    phase.tempo_bpm = 135;
    phase.maximum_hz = 900;
    phase.feedback = -0.25F;
    phase.stages = 6;
    phase.mix = 0.4F;
    phase.global_mix_enabled = true;
    phase.global_mix_offset = 15;
    const auto phaser = stage("stage.drive", "phaser", false, {
        number("rate_hz", 1.25), number("tap_division", -1),
        number("tempo_bpm", 135), number("stereo", 1),
        number("minimum_hz", 250), number("maximum_hz", 900),
        number("feedback", -0.25), number("stages", 6),
        number("mix", 0.4), number("global_mix_enabled", 1),
        number("global_mix_offset_pp", 15)});
    check_drive_preset(phaser, number("tap_division", 3), tabletfx::Phaser(48000.0F, 2U, phase));
    phase.tempo_sync = false;
    phase.stereo = false;
    check_drive_preset(phaser, number("stereo", 0), tabletfx::Phaser(48000.0F, 2U, phase));

    tabletfx::FlangerParameters flange;
    flange.rate_hz = 0.05F;
    flange.base_delay_ms = 3;
    flange.depth_ms = 2;
    flange.feedback = 0.4F;
    flange.feedback_polarity = tabletfx::FlangerFeedbackPolarity::Negative;
    flange.right_channel_phase_degrees = 90;
    flange.mix = 0.4F;
    flange.tempo_sync = true;
    flange.tap_division = tabletfx::DelayDivision::eighth;
    flange.tempo_bpm = 135;
    flange.global_mix_enabled = true;
    flange.global_mix_offset = 0.15F;
    flange.auto_depth = tabletfx::FlangerAutoDepth::Medium;
    flange.lfo_waveform = tabletfx::FlangerLfoWaveform::Triangle;
    flange.lfo_quantize_steps = 6;
    flange.lfo_high_cut_hz = 12;
    flange.color = 0;
    const auto flanger = stage("stage.drive", "flanger", false, {
        number("mode", 1), number("rate_hz", 0.05),
        number("base_delay_ms", 3), number("depth_ms", 2),
        number("feedback", 0.4), number("feedback_polarity", 1),
        number("right_channel_phase_degrees", 90), number("mix", 0.4),
        number("tap_division", 7), number("tempo_bpm", 135),
        number("color", 0), number("global_mix_enabled", 1),
        number("global_mix_offset", 0.15), number("auto_depth", 2),
        number("lfo_waveform", 2), number("lfo_quantize_steps", 6),
        number("lfo_high_cut_hz", 12)});
    check_drive_preset(flanger, number("mode", 0), tabletfx::Flanger(48000.0F, 2U, flange));
    flange.mode = tabletfx::FlangerMode::Filter;
    flange.tempo_sync = false;
    check_drive_preset(flanger, number("mode", 1), tabletfx::Flanger(48000.0F, 2U, flange));

    tabletfx::ChorusParameters chorus;
    chorus.rate_hz = 1.37F;
    chorus.minimum_delay_ms = 6;
    chorus.delay_range_ms = 16;
    chorus.mix = 0.35F;
    chorus.number_of_voices = 3;
    chorus.low_cut_hz = 120;
    chorus.high_cut_hz = 8000;
    chorus.stereo_width = 1.25F;
    chorus.phase_reverse = tabletfx::ChorusPhaseReverse::Right;
    chorus.global_mix_enabled = true;
    chorus.global_mix_offset = 0.15F;
    chorus.lfo_phase_degrees = 90;
    chorus.right_delay_width_percent = 25;
    check_drive_preset(stage("stage.drive", "chorus", false, {
        number("rate_hz", 1.25), number("minimum_delay_ms", 6),
        number("delay_range_ms", 16), number("mix", 0.35),
        number("rate_mode", 0), number("tempo_bpm", 150),
        number("voices", 3), number("low_cut_hz", 120),
        number("high_cut_hz", 8000), number("stereo_width", 1.25),
        number("phase_reverse", 2), number("global_mix_enabled", 1),
        number("global_mix_offset", 0.15), number("lfo_phase_degrees", 90),
        number("right_delay_width_percent", 25), number("lfo1_rate_hz", 1.37)}),
        number("rate_mode", 2), tabletfx::Chorus(48000.0F, 2U, chorus));
    check_drive_preset(stage("stage.drive", "vibrato", false, {
        number("rate_hz", 6.2), number("depth_ms", 0.42), number("mix", 1)}),
        number("mix", 0.65), tabletfx::Vibrato(48000.0F, 2U, {6.2F, 0.42F, 0.65F}));
    check_drive_preset(stage("stage.drive", "mice-distortion", false, {
        number("distortion", 0.6), number("filter", 0.4), number("volume_db", -6),
        number("mix", 1), number("smoothing_ms", 15)}),
        number("mix", 0.65), tabletfx::MiceDistortion(48000.0F, {0.6F, 0.4F, -6, 0.65F, 15}));
    tabletfx::MercatorDistParameters mercator;
    mercator.drive = 0.62F;
    mercator.drive_2 = 0.71F;
    mercator.bass_db = -2.0F;
    mercator.mid_db = 4.5F;
    mercator.treble_db = 1.2F;
    mercator.bright_1 = true;
    mercator.bright_2 = false;
    mercator.level_db = -3.5F;
    const auto mercator_stage = stage("stage.drive", "three-stage-distortion", false, {
        number("drive", 0.62), number("drive_2", 0.71),
        number("bass_db", -2.0), number("mid_db", -1.0),
        number("treble_db", 1.2), number("bright_1", 1),
        number("bright_2", 0), number("level_db", -3.5)});
    check_drive_preset(mercator_stage,
        number("mid_db", 4.5),
        tabletfx::MercatorDistortion(48000.0F, mercator));
    auto invalid_mercator = document("preset.invalid-mercator", {mercator_stage});
    invalid_mercator.stages.front().parameters.front().value = 0.625;
    std::string mercator_error;
    require(!validate(invalid_mercator, mercator_error),
            "Three-Stage Distortion rejects off-grid saved controls");
    tabletfx::ManualThruZeroFlangerParameters thru_zero;
    thru_zero.minimum_time_ms = 0.34F;
    thru_zero.maximum_time_ms = 8.0F;
    thru_zero.manual = 8.5F;
    thru_zero.dry_delay_position = 0.35F;
    thru_zero.feedback_percent = -25.0F;
    thru_zero.phase_reverse = tabletfx::FlangerPhaseReverse::Right;
    thru_zero.mix = 0.65F;
    thru_zero.smoothing_ms = 15.0F;
    thru_zero.mode = tabletfx::ThruZeroMode::Auto;
    thru_zero.lfo_rate_hz = 1.25F;
    thru_zero.lfo_depth = 7.5F;
    thru_zero.lfo_waveform = tabletfx::ThruZeroLfoWaveform::Triangle;
    thru_zero.lfo_phase_degrees = 90.0F;
    thru_zero.vco_response = tabletfx::FlangerVcoResponse::SquareLaw;
    thru_zero.vco_exponent = 1.5F;
    thru_zero.lfo_high_cut_hz = 25.0F;
    thru_zero.lfo_bypass_reset = true;
    thru_zero.auto_depth = tabletfx::FlangerAutoDepth::Medium;
    thru_zero.bass_focus_amount = 0.35F;
    thru_zero.lfo_quantize_steps = 8U;
    thru_zero.tempo_sync = true;
    thru_zero.tempo_bpm = 90.0F;
    thru_zero.tap_division = static_cast<tabletfx::DelayDivision>(7U);
    const auto thru_zero_stage = stage("stage.drive", "manual-thru-zero-flanger", false, {
        number("minimum_time_ms", 0.34), number("maximum_time_ms", 8.0),
        number("manual", 6.25), number("dry_delay_position", 0.35),
        number("feedback_percent", -25), number("phase_reverse", 2),
        number("mix", 0.65), number("smoothing_ms", 15), number("mode", 1),
        number("lfo_rate_hz", 1.25), number("lfo_depth", 7.5),
        number("lfo_waveform", 1), number("lfo_phase_degrees", 90),
        number("vco_response", 2), number("vco_exponent", 1.5),
        number("lfo_high_cut_hz", 25), number("lfo_bypass_reset", 1),
        number("auto_depth", 2), number("bass_focus_amount", 0.35),
        number("lfo_quantize_steps", 8), number("tempo_sync", 1),
        number("tempo_bpm", 90), number("tap_division", 7),
        number("lfo1_sync", 0)});
    check_drive_preset(thru_zero_stage, number("manual", 8.5),
        tabletfx::ManualThruZeroFlanger(48000.0F, 2U, thru_zero));
    auto invalid_thru_zero = document("preset.invalid-thru-zero", {thru_zero_stage});
    invalid_thru_zero.stages.front().parameters[0].value = 0.35;
    invalid_thru_zero.stages.front().parameters[1].value = 0.35;
    std::string thru_zero_error;
    require(!validate(invalid_thru_zero, thru_zero_error),
            "Through-Zero Flanger rejects a zero-span delay preset");
    auto octobot_parameters = tabletfx::effects::OctobotParameters{};
    octobot_parameters.down = 0.42F;
    check_drive_preset(stage("stage.drive", "octobot", false, {
        number("direct", 0.65), number("down", 0.20), number("sizzle", 0.25)}),
        number("down", 0.42),
        tabletfx::effects::Octobot(48000.0F, 2U, octobot_parameters));
    check_drive_preset(stage("stage.drive", "treble-booster", false, {
        number("cutoff_hz", 850), number("boost_db", 9), number("level_db", -4),
        number("mix", 1), number("smoothing_ms", 15)}),
        number("mix", 0.65), tabletfx::TrebleBooster(48000.0F, {850, 9, -4, 0.65F, 15}));
    check_drive_preset(stage("stage.drive", "am-ring-mod", false, {
        number("rate_hz", 1000), number("depth", 0.8), number("mix", 0.75), number("level_db", 0)}),
        number("level_db", -6),
        tabletfx::effects::AmRingMod(48000.0F, 2U, {1000, 0.8F, 0.75F, -6}));
    tabletfx::TapeEchoParameters tape;
    tape.time_mode = tabletfx::DelayTimeMode::tempo_sync;
    tape.time_ms = 523.0F;
    tape.tempo_bpm = 137.0F;
    tape.tap_division = tabletfx::DelayDivision::eighth;
    tape.feedback = 0.43F;
    tape.mix = 0.61F;
    tape.record_level = 0.47F;
    tape.tape_bias = 0.62F;
    tape.tape_noise = 0.13F;
    tape.wow_flutter = 0.38F;
    tape.spillover = false;
    tape.independent_stereo_times = true;
    tape.left_time_ms = 411.0F;
    tape.right_time_ms = 733.0F;
    tape.left_tap_division = tabletfx::DelayDivision::dotted_eighth;
    tape.right_tap_division = tabletfx::DelayDivision::dotted_sixteenth;
    auto edited_tape = tape;
    edited_tape.right_time_ms = 899.0F;
    check_drive_preset(stage("stage.drive", "tape-echo", false, {
        number("time_mode", 1), number("time_ms", 523),
        number("tempo_bpm", 137), number("tap_division", 7),
        number("feedback", 0.43), number("mix", 0.61),
        number("record_level", 0.47), number("tape_bias", 0.62),
        number("tape_noise", 0.13), number("wow_flutter", 0.38),
        number("spillover", 0), number("independent_stereo_times", 1),
        number("left_time_ms", 411), number("right_time_ms", 733),
        number("left_tap_division", 6), number("right_tap_division", 9)}),
        number("right_time_ms", 899),
        tabletfx::TapeEcho(48000.0F, 2U, 2000.0F, edited_tape));
    tabletfx::effects::OctaveFuzzParameters octave_fuzz;
    octave_fuzz.boost = 0.67F;
    octave_fuzz.volume = 1.35F;
    octave_fuzz.octave_switch = false;
    auto edited_octave_fuzz = octave_fuzz;
    edited_octave_fuzz.boost = 0.82F;
    check_drive_preset(stage("stage.drive", "octave-fuzz", false, {
        number("boost", 0.67), number("volume", 1.35),
        number("octave_switch", 0)}),
        number("boost", 0.82),
        tabletfx::effects::OctaveFuzz(48000.0F, 2U, edited_octave_fuzz));
    tabletfx::ThreeBandParametricEQ eq(48000.0F, 2U);
    eq.configure(110, -2, 0.7F, 900, 6, 1.25F, 4500, 1, 2);
    check_drive_preset(stage("stage.drive", "three-band-parametric-eq", false, {
        number("band_1_hz", 110), number("band_1_db", -2), number("band_1_q", 0.7),
        number("band_2_hz", 900), number("band_2_db", 0), number("band_2_q", 1.25),
        number("band_3_hz", 4500), number("band_3_db", 1), number("band_3_q", 2)}),
        number("band_2_db", 6), eq);
    check_drive_preset(stage("stage.drive", "transparent-overdrive", false, {
        number("drive", 0.15),
        number("level_db", -3),
        number("mix", 0.35)}),
        number("drive", 0.5), tabletfx::TransparentOverdrive(48000.0F, {0.50F, -3.00F, 0.35F}));
    check_drive_preset(stage("stage.drive", "mid-focused-overdrive", false, {
        number("drive", 0.18),
        number("mid_boost_db", 6),
        number("level_db", -4),
        number("mix", 0.4)}),
        number("drive", 0.48), tabletfx::MidFocusedOverdrive(48000.0F, {0.48F, 6.00F, -4.00F, 0.40F}));
    check_drive_preset(stage("stage.drive", "high-gain-distortion", false, {
        number("drive", 0.75),
        number("pre_low_cut_hz", 100),
        number("pre_high_cut_hz", 9000),
        number("post_tone_hz", 5200),
        number("level_db", -9),
        number("mix", 1)}),
        number("drive", 0.8), tabletfx::HighGainDistortion(48000.0F, {0.80F, 100.00F, 9000.00F, 5200.00F, -9.00F, 1.00F}));
    check_drive_preset(stage("stage.drive", "round-fuzz", false, {
        number("fuzz", 0.55),
        number("level_db", -6),
        number("mix", 0.85)}),
        number("fuzz", 0.7), tabletfx::RoundFuzz(48000.0F, {0.70F, -6.00F, 0.85F}));
    check_drive_preset(stage("stage.drive", "soft-drive", false, {
        number("drive", 3)}),
        number("drive", 4), tabletfx::SoftDrive(4.0F));
    auto bad = document("preset.cuts", {
        stage("stage.drive", "high-gain-distortion", true, {
            number("drive", 0.75), number("pre_low_cut_hz", 100),
            number("pre_high_cut_hz", 1200), number("post_tone_hz", 5200),
            number("level_db", -9), number("mix", 1)})});
    Scene scene;
    scene.id = "scene.bad";
    scene.name = "Invalid cuts";
    scene.overrides.push_back({"stage.drive", true, {number("pre_low_cut_hz", 900)}});
    bad.scenes.push_back(scene);
    std::string error;
    require(!validate(bad, error), "Reject conflicting merged drive cuts");
}

void test_pick_burst_saved_scene_switch_is_gapless() {
    auto preset = document("preset.pick-burst", {pick_burst_stage(false)});
    Scene scene;
    scene.id = "scene.pick-burst";
    scene.name = "Pick Burst";
    scene.overrides.push_back(SceneOverride{
        "stage.pick-burst", true,
        {number("threshold_db", -40.0), number("decay_ms", 820.0),
         number("power", 0.6), number("tone_hz", 4100.0),
         number("mix", 0.5), number("level_db", -6.0)}});
    preset.scenes.push_back(scene);

    std::string error;
    std::string serialized;
    require(validate(preset, error) && serialize(preset, serialized, error),
            "Pick Burst saved preset and enabled scene validate and serialize");
    PresetDocument restored;
    require(parse(serialized, restored, error) && restored == preset,
            "Pick Burst saved scene restores the enabled state and all controls");

    PresetGraphRuntime runtime;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(restored, {}, error),
            "saved Pick Burst builds in the native Float32 graph");
    require(runtime.active_graph_memory_bytes() > 0U,
            "Pick Burst graph reports prepared effect memory");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto guitar = tabletfx::read_wav(
        root / "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
              "directinput/directinput_01.wav");
    require(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                guitar.frames() >= 4096U,
            "Pick Burst graph test requires local prerecorded stereo guitar");
    std::size_t cursor = 48000U * 4U * 2U;
    const auto fill_input = [&]() {
        if (cursor + input.size() > guitar.interleaved.size()) cursor = 0U;
        std::copy_n(guitar.interleaved.data() + cursor, input.size(),
                    input.data());
        cursor += input.size();
    };
    bool disabled_route_is_unchanged = true;
    for (std::size_t block = 0U; block < 8U; ++block) {
        fill_input();
        const auto original = input;
        require(runtime.process(input, output),
                "disabled Pick Burst preserves the shared Float32 signal route");
        disabled_route_is_unchanged = disabled_route_is_unchanged &&
            output == original;
    }
    require(disabled_route_is_unchanged,
            "Pick Burst defaults disabled and does not alter audio");
    require(runtime.request(restored, scene.id, GraphTailPolicy::cut(), error),
            "Pick Burst scene graph is prepared off the audio callback");

    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callback_ok = true;
    bool finite = true;
    bool every_block_audible = true;
    float largest_step = 0.0F;
    float previous = 0.0F;
    bool have_previous = false;
    double output_energy = 0.0;
    double changed_energy = 0.0;
    for (std::size_t block = 0U; block < 32U; ++block) {
        fill_input();
        callback_ok = runtime.process(input, output) && callback_ok;
        double block_energy = 0.0;
        for (std::size_t index = 0U; index < output.size(); ++index) {
            const float sample = output[index];
            finite = finite && std::isfinite(sample);
            const double energy = static_cast<double>(sample) * sample;
            output_energy += energy;
            block_energy += energy;
            changed_energy +=
                std::abs(static_cast<double>(sample) - input[index]);
            if (have_previous) {
                largest_step = std::max(largest_step,
                                        std::abs(sample - previous));
            }
            previous = sample;
            have_previous = true;
        }
        every_block_audible = every_block_audible && block_energy > 1.0e-9;
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok && finite && every_block_audible && output_energy > 0.01,
            "Pick Burst scene handoff stays finite and has no silent blocks");
    require(changed_energy > 1.0e-5,
            "Pick Burst scene applies the saved processing parameters");
    require(largest_step < 0.75F,
            "Pick Burst scene handoff keeps adjacent guitar samples bounded");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "Pick Burst scene callback performs no allocations");
    require(runtime.active_scene_id() == scene.id && runtime.reclaim_retired(),
            "Pick Burst scene activates and retires the prior graph");
}

void test_mono_guitar_synth_preset_scene_round_trip_and_gapless_switch() {
    auto preset = document("preset.mono-guitar-synth", {
        mono_guitar_synth_stage()});
    Scene scene;
    scene.id = "scene.square-arp";
    scene.name = "Square Arp";
    scene.overrides.push_back(SceneOverride{
        "stage.mono-synth", true,
        {choice("waveform", "square"),
         number("arp_step_16_semitones", 24.0)}});
    preset.scenes.push_back(scene);

    std::string error;
    std::string serialized;
    require(serialize(preset, serialized, error),
            "Mono Guitar Synth base and scene serialize");
    PresetDocument imported;
    require(parse(serialized, imported, error) && imported == preset,
            "all Mono Guitar Synth values round-trip through the preset document");

    PresetGraphRuntime runtime;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(imported, {}, error),
            "saved Mono Guitar Synth stage builds in the native graph");
    require(runtime.active_graph_memory_bytes() > 0U,
            "Mono Guitar Synth graph reports prepared effect memory");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto guitar = tabletfx::read_wav(
        root / "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
              "directinput/directinput_01.wav");
    require(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                guitar.frames() >= 4096U,
            "Mono Guitar Synth graph test requires local prerecorded stereo guitar");
    std::size_t cursor = 48000U * 4U * 2U;
    const auto fill_input = [&]() {
        if (cursor + input.size() > guitar.interleaved.size()) cursor = 0U;
        std::copy_n(guitar.interleaved.data() + cursor, input.size(),
                    input.data());
        cursor += input.size();
    };
    for (std::size_t block = 0U; block < 8U; ++block) {
        fill_input();
        require(runtime.process(input, output),
                "base Mono Guitar Synth preset processes guitar-range input");
    }
    require(runtime.request(imported, scene.id, GraphTailPolicy::cut(), error),
            "Mono Guitar Synth scene is prepared off the audio callback");

    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callback_ok = true;
    bool finite = true;
    bool every_block_audible = true;
    float largest_step = 0.0F;
    float previous = 0.0F;
    bool have_previous = false;
    double output_energy = 0.0;
    for (std::size_t block = 0U; block < 32U; ++block) {
        fill_input();
        callback_ok = runtime.process(input, output) && callback_ok;
        double block_energy = 0.0;
        for (const float sample : output) {
            finite = finite && std::isfinite(sample);
            const double energy = static_cast<double>(sample) * sample;
            output_energy += energy;
            block_energy += energy;
            if (have_previous) {
                largest_step = std::max(largest_step,
                                        std::abs(sample - previous));
            }
            previous = sample;
            have_previous = true;
        }
        every_block_audible = every_block_audible && block_energy > 1.0e-9;
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok && finite && every_block_audible && output_energy > 0.01,
            "Mono Guitar Synth scene handoff stays finite and has no silent blocks");
    require(largest_step < 0.5F,
            "Mono Guitar Synth scene handoff keeps adjacent guitar samples bounded");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "Mono Guitar Synth scene callback performs no allocations");
    require(runtime.active_scene_id() == scene.id && runtime.reclaim_retired(),
            "Mono Guitar Synth scene activates and retires its prior graph");

    auto organ_preset = imported;
    organ_preset.id = "preset.mono-guitar-synth-organ-v2";
    organ_preset.stages.front().effect_version = 2U;
    organ_preset.stages.front().parameters.front().value = std::string("organ");
    organ_preset.scenes.front().id = "scene.organ-v2";
    organ_preset.scenes.front().name = "Organ";
    organ_preset.scenes.front().overrides.front().parameters.front().value =
        std::string("organ");
    PresetGraphRuntime organ_runtime;
    require(validate(organ_preset, error) &&
                organ_runtime.configure(48000.0F, 2U, 128U, error) &&
                organ_runtime.load_initial(organ_preset, "scene.organ-v2", error),
            "versioned organ preset and scene load in the native graph");
    for (const auto* voice : {"fm-keys", "fm-bass", "fm-bell"}) {
        organ_preset.scenes.front().overrides.front().parameters.front().value =
            std::string(voice);
        PresetGraphRuntime fm;
        require(fm.configure(48000.0F, 2U, 128U, error) &&
                fm.load_initial(organ_preset, "scene.organ-v2", error),
                "four-operator FM voice loads in a native synth scene");
    }

    auto four_operator = document("preset.mono-guitar-synth-v3", {
        tabletfx::audio::preset::fixtures::mono_guitar_synth_v3_stage()});
    Scene fm_scene;
    fm_scene.id = "scene.fm-bell-feedback";
    fm_scene.name = "FM Bell Feedback";
    fm_scene.overrides.push_back(SceneOverride{
        "stage.mono-synth", true,
        {choice("fm_algorithm", "routing-11"), number("fm_index", 1.5),
         number("fm_op4_feedback", 0.4)}});
    four_operator.scenes.push_back(fm_scene);
    PresetGraphRuntime fm_runtime;
    require(validate(four_operator, error) &&
                fm_runtime.configure(48000.0F, 2U, 128U, error) &&
                fm_runtime.load_initial(four_operator,
                                        "scene.fm-bell-feedback", error),
            "Mono Guitar Synth v3 routing and feedback scene loads natively");
    double fm_output_energy = 0.0;
    bool fm_output_finite = true;
    for (std::size_t block = 0U; block < 32U; ++block) {
        fill_input();
        require(fm_runtime.process(input, output),
                "Mono Guitar Synth v3 processes prerecorded guitar");
        for (const float sample : output) {
            fm_output_finite = fm_output_finite && std::isfinite(sample);
            fm_output_energy += static_cast<double>(sample) * sample;
        }
    }
    require(fm_output_finite && fm_output_energy > 0.01,
            "Mono Guitar Synth v3 scene produces finite audible guitar output");
}

void test_clean_boost_controller_assignment_loads() {
    auto preset = document("preset.controller", {
        stage("stage.boost", "clean-boost", true,
              {number("gain_db", 0.0)})});
    preset.controllers.push_back(ControllerAssignment{
        "controller.volume", "expression.1", "stage.boost", "gain_db",
        0.0, 12.0, ControllerCurve::linear, false});

    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(48000.0F, 2U, 128U, error),
            "controller graph configures");
    require(runtime.load_initial(preset, {}, error),
            "supported Clean Boost controller assignment loads");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    input.fill(0.1F);
    const std::size_t graph_memory_before = runtime.active_graph_memory_bytes();
    require(runtime.set_controller_value("expression.1", 1.0F),
            "controller position is published for the bound source");
    require(!runtime.set_controller_value("unassigned.source", 0.5F) &&
                !runtime.set_controller_value("expression.1", -0.01F) &&
                !runtime.set_controller_value("expression.1", 1.01F) &&
                !runtime.set_controller_value(
                    "expression.1", std::numeric_limits<float>::quiet_NaN()),
            "unknown and invalid controller positions are rejected");

    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callback_ok = true;
    bool all_samples_audible = true;
    float largest_step = 0.0F;
    float previous = 0.0F;
    bool have_previous = false;
    for (std::size_t block = 0U; block < 8U; ++block) {
        callback_ok = runtime.process(input, output) && callback_ok;
        for (const float sample : output) {
            callback_ok = callback_ok && std::isfinite(sample);
            all_samples_audible = all_samples_audible &&
                std::abs(sample) > 0.09F;
            if (have_previous) {
                largest_step = std::max(largest_step,
                                        std::abs(sample - previous));
            }
            previous = sample;
            have_previous = true;
        }
    }
    count_allocations.store(false, std::memory_order_release);
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    require(callback_ok && all_samples_audible && largest_step < 0.02F,
            "controller gain reaches the target smoothly without a silent gap");
    require(std::abs(output.back() - 0.1F * std::pow(10.0F, 12.0F / 20.0F)) <
                0.002F,
            "controller position maps linearly into the saved Clean Boost range");
    require(allocations_after == allocations_before,
            "controller-driven audio callbacks perform no allocations");
    require(runtime.state() == RealtimeEffectGraphSwitcher::State::Idle &&
                runtime.active_preset_id() == preset.id &&
                runtime.active_graph_memory_bytes() == graph_memory_before,
            "controller change does not build or switch the active graph");

    auto replacement = preset;
    replacement.id = "preset.controller.next";
    replacement.stages.front().parameters.front().value = 0.0;
    require(runtime.request(replacement, {}, GraphTailPolicy::cut(), error) &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Pending,
            "controller preset replacement starts the prepared graph handoff");
    require(runtime.set_controller_value("expression.1", 0.5F),
            "controller position updates both graphs during handoff");
    count_allocations.store(true, std::memory_order_release);
    bool transition_ok = true;
    bool transition_audible = true;
    for (std::size_t block = 0U; block < 8U; ++block) {
        transition_ok = runtime.process(input, output) && transition_ok;
        for (const float sample : output) {
            transition_audible = transition_audible &&
                std::isfinite(sample) && std::abs(sample) > 0.09F;
        }
    }
    count_allocations.store(false, std::memory_order_release);
    require(transition_ok && transition_audible,
            "controller change during preset handoff remains finite and audible");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "controller-driven graph handoff performs no callback allocations");
    require(runtime.active_preset_id() == replacement.id &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Retired &&
                runtime.reclaim_retired(),
            "controller graph replacement retires and reclaims without rebuilding for control");
    require(std::abs(output.back() - 0.1F * std::pow(10.0F, 6.0F / 20.0F)) <
                0.002F,
            "pending graph receives the current mapped controller position");
}

void test_grunt_boost_controller_assignment_maps_inverted_range() {
    auto preset = document("preset.grunt-controller", {
        stage("stage.grunt", std::string(tabletfx::GruntBoost::kStableId), true,
              {number("gain_db", 0.0)})});
    preset.controllers.push_back(ControllerAssignment{
        "controller.grunt", "expression.1", "stage.grunt", "gain_db",
        8.0, 20.0, ControllerCurve::linear, true});

    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(preset, {}, error),
            "supported Grunt Boost controller assignment loads");
    require(runtime.set_controller_value("expression.1", 0.0F),
            "inverted controller position is accepted");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    double last_input_square = 0.0;
    double last_output_square = 0.0;
    bool callback_ok = true;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t block = 0U; block < 8U; ++block) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const double time = static_cast<double>(block * 128U + frame) /
                48000.0;
            const float sample = static_cast<float>(0.02 * std::sin(
                2.0 * 3.14159265358979323846 * 1000.0 * time));
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        callback_ok = runtime.process(input, output) && callback_ok;
        if (block == 7U) {
            for (std::size_t frame = 0U; frame < 128U; ++frame) {
                last_input_square += input[frame * 2U] * input[frame * 2U];
                last_output_square += output[frame * 2U] * output[frame * 2U];
            }
        }
    }
    count_allocations.store(false, std::memory_order_release);
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double input_rms = std::sqrt(last_input_square / 128.0);
    const double output_rms = std::sqrt(last_output_square / 128.0);
    require(callback_ok && input_rms > 0.0 &&
                output_rms / input_rms > 8.5 && output_rms / input_rms < 10.5,
            "inverted controller position maps to the Grunt Boost maximum gain");
    require(allocations_after == allocations_before,
            "Grunt controller updates perform no callback allocations");
    require(runtime.state() == RealtimeEffectGraphSwitcher::State::Idle,
            "Grunt controller updates do not request a graph handoff");
}

std::vector<Parameter> multiband_compressor_parameters(
    const MultibandCompressorParameters& value) {
    std::vector<Parameter> parameters;
    parameters.reserve(38U);
    parameters.push_back(number("low_mid_crossover_hz",
                                value.low_mid_crossover_hz));
    parameters.push_back(number("mid_high_crossover_hz",
                                value.mid_high_crossover_hz));
    parameters.push_back(choice(
        "crossover_slope",
        value.crossover_slope == MultibandCrossoverSlope::TwelveDbPerOctave
            ? "12db-per-octave" : "24db-per-octave"));
    parameters.push_back(boolean("auto_attack_release",
                                 value.auto_attack_release));
    constexpr std::array<std::string_view, 3U> band_names{
        "low", "mid", "high"};
    for (std::size_t band = 0U; band < band_names.size(); ++band) {
        const std::string prefix{band_names[band]};
        const auto& settings = value.bands[band];
        parameters.push_back(number(prefix + "_threshold_db",
                                    settings.threshold_db));
        parameters.push_back(number(prefix + "_ratio", settings.ratio));
        parameters.push_back(number(prefix + "_knee_db", settings.knee_db));
        parameters.push_back(number(prefix + "_attack_ms", settings.attack_ms));
        parameters.push_back(number(prefix + "_release_ms", settings.release_ms));
        parameters.push_back(number(prefix + "_level_db", settings.level_db));
        parameters.push_back(choice(prefix + "_detector",
                                    settings.detector == MultibandDetector::Peak
                                        ? "peak" : "rms"));
        parameters.push_back(boolean(prefix + "_muted", settings.muted));
    }
    parameters.push_back(number("output_level_db", value.output_level_db));
    parameters.push_back(number("balance_percent", value.balance_percent));
    parameters.push_back(choice(
        "bypass_mode",
        value.bypass_mode == MultibandBypassMode::Mute ? "mute" : "thru"));
    parameters.push_back(number("cross_band_link", value.cross_band_link));
    parameters.push_back(boolean("low_band_audio_high_pass",
                                 value.low_band_audio_high_pass));
    parameters.push_back(boolean("peak_maximize", value.peak_maximize));
    parameters.push_back(number("mix", value.mix));
    constexpr std::array<std::string_view, 3U> harmonic_ids{
        "low_harmonic_mode", "mid_harmonic_mode", "high_harmonic_mode"};
    for (std::size_t band = 0U; band < harmonic_ids.size(); ++band) {
        const auto mode = value.bands[band].harmonic_mode;
        parameters.push_back(choice(
            std::string(harmonic_ids[band]),
            mode == MultibandHarmonicMode::Dist2 ? "dist2" :
            mode == MultibandHarmonicMode::Dist3 ? "dist3" : "clean"));
    }
    return parameters;
}

Stage multiband_compressor_stage(
    const MultibandCompressorParameters& parameters = {}, bool enabled = true) {
    Stage result = stage("stage.mbc", "multiband-compressor", enabled,
                         multiband_compressor_parameters(parameters));
    result.effect_version = 2U;
    return result;
}

void test_scene_mapping_and_gapless_switch() {
    auto base = document("preset.base", {
        stage("stage.boost", "clean-boost", false,
              {number("gain_db", 0.0)})});
    Scene scene;
    scene.id = "scene.lift";
    scene.name = "Lift";
    scene.overrides.push_back(SceneOverride{
        "stage.boost", true, {number("gain_db", 6.0)}});
    base.scenes.push_back(scene);

    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(48000.0F, 2U, 128U, error),
            "runtime configures stereo 48 kHz blocks");
    require(runtime.load_initial(base, {}, error),
            "base preset builds before playback");
    require(runtime.active_preset_id() == "preset.base" &&
                runtime.active_scene_id().empty(),
            "base preset identity is reported before a switch");

    auto next = base;
    next.id = "preset.next";
    next.scenes.clear();
    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    input.fill(0.1F);
    require(runtime.request(next, {}, GraphTailPolicy::cut(), error),
            "valid replacement graph is prepared off callback");
    require(runtime.pending_graph_memory_bytes() > 0U &&
                runtime.memory_bytes() >= runtime.active_graph_memory_bytes() +
                                           runtime.pending_graph_memory_bytes(),
            "overlap memory reports both prepared graphs and workspaces");

    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callback_ok = true;
    bool every_sample_audible = true;
    for (std::size_t block = 0U; block < 5U; ++block) {
        callback_ok = runtime.process(input, output) && callback_ok;
        for (float sample : output) {
            every_sample_audible = every_sample_audible &&
                std::isfinite(sample) && std::abs(sample) > 0.05F;
        }
    }
    count_allocations.store(false, std::memory_order_release);
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    require(callback_ok, "replacement graph processes every callback block");
    require(every_sample_audible,
            "preset crossfade has no silent samples on a sustained input");
    require(allocations_after == allocations_before,
            "preset preparation and crossfade allocate nothing in callbacks");
    require(runtime.active_preset_id() == "preset.next",
            "active preset identity follows the graph after its crossfade");
    require(runtime.state() == RealtimeEffectGraphSwitcher::State::Retired,
            "old graph remains retained until control-thread reclamation");
    require(runtime.reclaim_retired(),
            "control thread reclaims the old graph after the handoff");
    require(runtime.active_preset_id() == "preset.next" &&
                runtime.pending_graph_memory_bytes() == 0U,
            "reclamation leaves the replacement graph active");

    require(runtime.request(base, "scene.lift", GraphTailPolicy::cut(), error),
            "scene overrides prepare a new graph");
    for (std::size_t block = 0U; block < 12U; ++block) {
        require(runtime.process(input, output),
                "scene replacement remains processable");
    }
    require(runtime.active_preset_id() == "preset.base" &&
                runtime.active_scene_id() == "scene.lift",
            "active scene identity is visible after crossfade");
    require(output.back() > 0.18F,
            "scene enable and gain parameters map to the clean boost");
    require(runtime.reclaim_retired(),
            "scene's prior graph is reclaimed off callback");
}

void test_grunt_boost_scene_mapping_and_gapless_handoff() {
    auto base = document("preset.grunt-scene", {
        stage("stage.grunt", std::string(tabletfx::GruntBoost::kStableId), true,
              {number("gain_db", 6.0)})});
    Scene lift;
    lift.id = "scene.lift";
    lift.name = "Lift";
    lift.overrides.push_back(SceneOverride{
        "stage.grunt", true, {number("gain_db", 12.0)}});
    base.scenes.push_back(lift);

    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(base, {}, error),
            "Grunt Boost v1 base stage builds with its gain_db parameter");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    std::size_t frame_position = 0U;
    const auto fill_sine_block = [&]() {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const float phase = 6.2831853071795864769F * 997.0F *
                static_cast<float>(frame_position + frame) / 48000.0F;
            const float sample = 0.2F * std::sin(phase);
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        frame_position += 128U;
    };
    const auto render_steady_rms = [&](bool track_continuity) {
        double square_sum = 0.0;
        std::size_t sample_count = 0U;
        bool callback_ok = true;
        float previous_sample = 0.0F;
        bool has_previous_sample = false;
        float maximum_step = 0.0F;
        const std::size_t allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        count_allocations.store(true, std::memory_order_release);
        for (std::size_t block = 0U; block < 8U; ++block) {
            fill_sine_block();
            callback_ok = runtime.process(input, output) && callback_ok;
            for (const float sample : output) {
                if (!std::isfinite(sample)) callback_ok = false;
                if (track_continuity && has_previous_sample) {
                    maximum_step = std::max(maximum_step,
                                            std::abs(sample - previous_sample));
                }
                previous_sample = sample;
                has_previous_sample = true;
                if (block >= 4U) {
                    square_sum += static_cast<double>(sample) * sample;
                    ++sample_count;
                }
            }
        }
        count_allocations.store(false, std::memory_order_release);
        require(callback_ok, "Grunt Boost graph callbacks remain finite");
        require(allocation_count.load(std::memory_order_relaxed) ==
                    allocations_before,
                "Grunt Boost scene handoff performs no callback allocations");
        if (track_continuity) {
            require(maximum_step < 0.25F,
                    "Grunt Boost 256-frame graph handoff has no output gap or jump");
        }
        return std::sqrt(square_sum / static_cast<double>(sample_count));
    };

    const double base_rms = render_steady_rms(false);
    require(base_rms > 0.25 && base_rms < 0.32,
            "base-stage gain_db=6 maps to the Grunt Boost processor");
    require(runtime.request(base, "scene.lift", GraphTailPolicy::cut(), error),
            "Grunt Boost scene gain override prepares off callback");
    const double lift_rms = render_steady_rms(true);
    require(lift_rms / base_rms > 1.9 && lift_rms / base_rms < 2.1,
            "scene gain_db=12 overrides base gain_db=6");
    require(runtime.active_preset_id() == "preset.grunt-scene" &&
                runtime.active_scene_id() == "scene.lift",
            "Grunt Boost scene identity is active after the crossfade");
    require(runtime.reclaim_retired(),
            "Grunt Boost scene's old graph is reclaimed off callback");
}

void test_grunt_boost_validation_preserves_active_graph() {
    auto valid = document("preset.grunt-valid", {
        stage("stage.grunt", std::string(tabletfx::GruntBoost::kStableId), true,
              {number("gain_db", 6.0)})});
    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(valid, {}, error),
            "valid Grunt Boost preset loads before invalid edits");

    auto out_of_range = valid;
    out_of_range.id = "preset.grunt-too-high";
    out_of_range.stages.front().parameters.front().value = 20.01;
    require(!runtime.request(out_of_range, {}, GraphTailPolicy::cut(), error),
            "Grunt Boost gain_db above 20 dB is rejected");

    auto unknown_parameter = valid;
    unknown_parameter.id = "preset.grunt-unknown-parameter";
    unknown_parameter.stages.front().parameters.push_back(
        number("tone", 0.5));
    require(!runtime.request(unknown_parameter, {}, GraphTailPolicy::cut(), error),
            "Grunt Boost rejects parameters outside its gain_db-only schema");

    auto wrong_type = valid;
    wrong_type.id = "preset.grunt-wrong-type";
    wrong_type.stages.front().parameters.front().type = ParameterType::integer;
    wrong_type.stages.front().parameters.front().value = std::int64_t{6};
    require(!runtime.request(wrong_type, {}, GraphTailPolicy::cut(), error),
            "Grunt Boost gain_db requires the numeric parameter type");

    require(runtime.active_preset_id() == "preset.grunt-valid" &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Idle,
            "invalid Grunt Boost documents leave the active graph unchanged");
}

void test_grunt_boost_memory_and_neutral_default() {
    auto baseline_document = document("preset.grunt-memory", {
        stage("stage.existing", "clean-boost", false,
              {number("gain_db", 0.0)})});
    auto grunt_document = baseline_document;
    grunt_document.stages.push_back(
        stage("stage.grunt", std::string(tabletfx::GruntBoost::kStableId), true));

    PresetGraphRuntime baseline_runtime;
    PresetGraphRuntime grunt_runtime;
    std::string error;
    require(baseline_runtime.configure(48000.0F, 2U, 128U, error) &&
                grunt_runtime.configure(48000.0F, 2U, 128U, error) &&
                baseline_runtime.load_initial(baseline_document, {}, error) &&
                grunt_runtime.load_initial(grunt_document, {}, error),
            "base and Grunt Boost graphs build for state accounting");
    const std::size_t baseline_bytes =
        baseline_runtime.active_graph_memory_bytes();
    const std::size_t grunt_bytes = grunt_runtime.active_graph_memory_bytes();
    require(grunt_bytes - baseline_bytes == sizeof(tabletfx::GruntBoost),
            "Grunt Boost adds exactly its fixed processor state to the graph");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    input.fill(0.25F);
    require(grunt_runtime.process(input, output),
            "neutral-default Grunt Boost stage processes a callback");
    for (const float sample : output) {
        require(sample == 0.25F,
                "omitted gain_db defaults to exact unity and bypassed filtering");
    }
}

void test_reordered_graph_handoff_is_gapless() {
    auto current = document("preset.order", {
        stage("stage.boost", "clean-boost", true,
              {number("gain_db", 6.0)}),
        stage("stage.delay", "delay", true,
              {number("time_ms", 350.0), number("feedback", 0.25),
               number("mix", 0.25)})});
    auto reordered = current;
    std::string error;
    require(move_stage(reordered, "stage.boost", 1U, error),
            "stage order can be prepared for a graph handoff");
    require(reordered.stages[0].id == "stage.delay" &&
                reordered.stages[1].id == "stage.boost",
            "reordered preset keeps the requested serial order");

    PresetGraphRuntime runtime;
    require(runtime.configure(48000.0F, 2U, 128U, error),
            "runtime configures for stage reorder");
    require(runtime.load_initial(current, {}, error),
            "initial ordered graph loads before playback");
    require(runtime.request(reordered, {}, GraphTailPolicy::cut(), error),
            "reordered graph prepares off callback");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    input.fill(0.1F);
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callback_ok = true;
    bool every_sample_audible = true;
    for (std::size_t block = 0U; block < 5U; ++block) {
        callback_ok = runtime.process(input, output) && callback_ok;
        for (const float sample : output) {
            every_sample_audible = every_sample_audible &&
                std::isfinite(sample) && std::abs(sample) > 0.01F;
        }
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok, "reordered graph processes every callback block");
    require(every_sample_audible,
            "stage reorder handoff has no silent crossfade samples");
    require(allocation_count.load(std::memory_order_relaxed) ==
                allocations_before,
            "stage reorder handoff allocates nothing in callbacks");
    require(runtime.reclaim_retired(),
            "old ordered graph is reclaimed off callback");
}

void test_inserted_stage_handoff_is_gapless_and_allocation_free() {
    auto initial = document("preset.insert-stage", {});
    auto edited = initial;
    std::string error;
    require(insert_stage(
                edited,
                stage("stage.boost", "clean-boost", true,
                      {number("gain_db", 6.0)}),
                0U, error),
            "a newly inserted supported stage validates in the preset graph");

    PresetGraphRuntime runtime;
    require(runtime.configure(48000.0F, 2U, 128U, error),
            "runtime configures before an inserted-stage handoff");
    require(runtime.load_initial(initial, {}, error),
            "empty base graph loads before playback");
    require(runtime.request(edited, {}, GraphTailPolicy::cut(), error),
            "runtime prepares the inserted stage away from the callback");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    input.fill(0.1F);
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callback_ok = true;
    bool every_sample_audible = true;
    for (std::size_t block = 0U; block < 5U; ++block) {
        callback_ok = runtime.process(input, output) && callback_ok;
        for (const float sample_value : output) {
            every_sample_audible = every_sample_audible &&
                std::isfinite(sample_value) && std::abs(sample_value) > 0.01F;
        }
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok,
            "inserted-stage graph processes every callback block");
    require(every_sample_audible,
            "inserted-stage graph handoff has no silent samples");
    require(allocation_count.load(std::memory_order_relaxed) ==
                allocations_before,
            "inserted-stage handoff allocates nothing in callbacks");
    require(runtime.reclaim_retired(),
            "the replaced graph is reclaimed away from the callback");
    require(runtime.active_graph_memory_bytes() > 0U,
            "the inserted stage is owned by the active graph after handoff");
}

void test_removed_stage_handoff_is_gapless_and_allocation_free() {
    auto current = document("preset.remove-stage", {
        stage("stage.boost", "clean-boost", true,
              {number("gain_db", 3.0)}),
        stage("stage.delay", "delay", true,
              {number("time_ms", 350.0), number("feedback", 0.25),
               number("mix", 0.25)})});
    auto edited = current;
    std::string error;
    require(remove_stage(edited, "stage.delay", error),
            "document can remove a stage before graph preparation");
    require(edited.stages.size() == 1U &&
                edited.stages.front().id == "stage.boost",
            "removed stage is absent from the candidate graph");

    PresetGraphRuntime runtime;
    require(runtime.configure(48000.0F, 2U, 128U, error),
            "runtime configures before a removed-stage handoff");
    require(runtime.load_initial(current, {}, error),
            "initial graph with delay loads before playback");
    require(runtime.request(edited, {}, GraphTailPolicy::cut(), error),
            "runtime prepares the graph without the selected stage");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    input.fill(0.1F);
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callback_ok = true;
    bool every_sample_audible = true;
    for (std::size_t block = 0U; block < 5U; ++block) {
        callback_ok = runtime.process(input, output) && callback_ok;
        for (const float sample_value : output) {
            every_sample_audible = every_sample_audible &&
                std::isfinite(sample_value) && std::abs(sample_value) > 0.01F;
        }
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok,
            "removed-stage graph processes every callback block");
    require(every_sample_audible,
            "stage removal handoff has no silent samples");
    require(allocation_count.load(std::memory_order_relaxed) ==
                allocations_before,
            "stage removal handoff allocates nothing in callbacks");
    require(runtime.reclaim_retired(),
            "the graph with the removed stage is reclaimed off callback");
    require(runtime.active_graph_memory_bytes() > 0U,
            "remaining stage is owned by the active graph after handoff");
}

void test_maximum_capacity_guitar_preset_and_effect_switches_are_gapless() {
    using namespace maximum_graph_test;
    const auto guitar = read_reference_guitar();
    require(guitar.sample_rate == 48000U && guitar.channels == kChannels,
            "maximum graph test reads the local 48 kHz stereo guitar DI");
    constexpr std::size_t kTransitionBlocks = 4U;
    constexpr std::size_t kTransitions = 3U;
    const std::size_t source_start = find_active_window(
        guitar, 1U + kTransitionBlocks * kTransitions);
    require(source_start < guitar.frames(),
            "local guitar DI has a continuous active window for all switch cases");

    auto first = make_document("preset.max-graph-a", 3.0);
    auto second = make_document("preset.max-graph-b", 3.5);
    std::string error;
    require(first.stages.size() == tabletfx::audio::preset::kMaxStages &&
                second.stages.size() == tabletfx::audio::preset::kMaxStages,
            "both documents use all 18 supported graph slots");
    require(validate(first, error) && validate(second, error),
            "maximum supported graph documents pass preset validation");

    PresetGraphRuntime runtime;
    require(runtime.configure(48000.0F, 2U, kBlockFrames, error) &&
                runtime.load_initial(first, {}, error),
            "18-stage preset graph is prepared before callback processing");
    std::array<float, kBlockSamples> input{};
    std::array<float, kBlockSamples> output{};
    std::size_t source_cursor = source_start;
    const auto next_input = [&]() {
        std::copy_n(guitar.interleaved.data() + source_cursor * kChannels,
                    kBlockSamples, input.data());
        source_cursor += kBlockFrames;
    };
    next_input();
    require(runtime.process(input, output),
            "maximum graph produces its initial prerecorded-guitar block");
    std::array<float, kChannels> previous{
        output[kChannels * (kBlockFrames - 1U)],
        output[kChannels * (kBlockFrames - 1U) + 1U]};
    double initial_energy = 0.0;
    for (const float sample : output) {
        require(std::isfinite(sample), "initial maximum graph output is finite");
        initial_energy += static_cast<double>(sample) * sample;
    }
    require(initial_energy > 1.0e-8,
            "maximum graph has audible output before switching");

    std::size_t maximum_overlap_bytes = 0U;
    const auto exercise_transition = [&](const PresetDocument& target,
                                        const std::string_view scene_id,
                                        const std::string_view label) {
        require(runtime.request(target, scene_id, GraphTailPolicy::cut(), error),
                label);
        const std::size_t overlap_bytes = runtime.memory_bytes();
        maximum_overlap_bytes = std::max(maximum_overlap_bytes, overlap_bytes);
        require(runtime.active_graph_memory_bytes() > 0U &&
                    runtime.pending_graph_memory_bytes() > 0U &&
                    overlap_bytes >= runtime.active_graph_memory_bytes() +
                                        runtime.pending_graph_memory_bytes(),
                "handoff memory accounts for both maximum-size graphs");

        const std::size_t allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        count_allocations.store(true, std::memory_order_release);
        bool callback_ok = true;
        bool finite_output = true;
        bool no_silent_blocks = true;
        std::size_t active_blocks = 0U;
        double output_energy = 0.0;
        float largest_adjacent_step = 0.0F;
        for (std::size_t block = 0U; block < kTransitionBlocks; ++block) {
            const double input_rms = block_rms(guitar, source_cursor,
                                               kBlockFrames);
            next_input();
            callback_ok = runtime.process(input, output) && callback_ok;
            double block_energy = 0.0;
            for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
                for (std::size_t channel = 0U; channel < kChannels; ++channel) {
                    const float sample = output[frame * kChannels + channel];
                    finite_output = finite_output && std::isfinite(sample);
                    block_energy += static_cast<double>(sample) * sample;
                    largest_adjacent_step = std::max(
                        largest_adjacent_step,
                        std::abs(sample - previous[channel]));
                    previous[channel] = sample;
                }
            }
            output_energy += block_energy;
            if (input_rms >= 0.0005) {
                ++active_blocks;
                no_silent_blocks = no_silent_blocks &&
                    std::sqrt(block_energy /
                              static_cast<double>(kBlockSamples)) > 1.0e-6;
            }
        }
        count_allocations.store(false, std::memory_order_release);
        require(callback_ok && finite_output,
                "maximum graph transition returns finite audio blocks");
        require(active_blocks == kTransitionBlocks && no_silent_blocks &&
                    output_energy > 1.0e-8,
                "18-stage preset/effect handoff has no silent guitar blocks");
        require(largest_adjacent_step < 0.75F,
                "18-stage preset/effect handoff stays within its sample-step bound");
        require(allocation_count.load(std::memory_order_relaxed) ==
                    allocations_before,
                "18-stage handoff callback performs zero allocations");
        require(runtime.state() == RealtimeEffectGraphSwitcher::State::Retired &&
                    runtime.active_preset_id() == target.id &&
                    runtime.active_scene_id() == scene_id,
                "target preset/scene becomes active after its crossfade");
        require(runtime.reclaim_retired(),
                "retired maximum-size graph is reclaimed on the control thread");
        require(runtime.memory_bytes() < overlap_bytes,
                "reclamation releases the outgoing graph after the handoff");
    };

    exercise_transition(second, {},
                        "second 18-stage preset prepares off callback");
    exercise_transition(first, kEffectOffScene,
                        "Dattorro effect-off scene prepares off callback");
    exercise_transition(first, {},
                        "Dattorro effect-on preset prepares off callback");
    require(maximum_overlap_bytes > runtime.active_graph_memory_bytes(),
            "peak overlap includes both active and pending graph state");
}

void test_delay_tail_and_bounded_memory() {
    auto short_delay = document("preset.short-delay", {
        stage("stage.delay", "delay", true,
              {number("time_ms", 10.0), number("feedback", 0.5),
               number("mix", 0.5)})});
    auto long_delay = short_delay;
    long_delay.id = "preset.long-delay";
    long_delay.stages.front().parameters.front().value = 2000.0;

    PresetGraphRuntime short_runtime;
    PresetGraphRuntime long_runtime;
    std::string error;
    require(short_runtime.configure(48000.0F, 2U, 128U, error) &&
                long_runtime.configure(48000.0F, 2U, 128U, error),
            "short and long delay runtimes configure");
    require(short_runtime.load_initial(short_delay, {}, error) &&
                long_runtime.load_initial(long_delay, {}, error),
            "short and long delays build");
    const std::size_t short_bytes = short_runtime.active_graph_memory_bytes();
    const std::size_t long_bytes = long_runtime.active_graph_memory_bytes();
    require(short_bytes > 0U && long_bytes > short_bytes + 700000U,
            "short delay reserves less memory than a two-second delay");

    auto too_short_drain = document("preset.too-short-drain", {
        stage("stage.boost", "clean-boost", true,
              {number("gain_db", 0.0)})});
    require(!long_runtime.request(
                too_short_drain, {}, GraphTailPolicy::drain(1024U, 128U), error),
            "drain request rejects a bound shorter than its outgoing delay path");
    require(long_runtime.active_preset_id() == "preset.long-delay" &&
                long_runtime.state() == RealtimeEffectGraphSwitcher::State::Idle,
            "undersized tail budget leaves the outgoing graph active");

    auto tail_source = document("preset.tail-source", {
        stage("stage.delay", "delay", true,
              {number("time_ms", 1.0), number("feedback", 0.8),
               number("mix", 1.0)})});
    auto tail_destination = document("preset.tail-destination", {
        stage("stage.boost", "clean-boost", true,
              {number("gain_db", 0.0)})});
    PresetGraphRuntime runtime;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(tail_source, {}, error),
            "tail test starts with a configured delay graph");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    input[0] = 0.5F;
    require(runtime.process(input, output), "delay records an impulse");
    input.fill(0.0F);
    require(runtime.request(tail_destination, {},
                            GraphTailPolicy::drain(1024U, 128U), error),
            "replacement requests a bounded old-delay tail drain");

    float tail_peak = 0.0F;
    for (std::size_t block = 0U; block < 16U &&
         runtime.state() != RealtimeEffectGraphSwitcher::State::Retired; ++block) {
        require(runtime.process(input, output),
                "tail drain processes without stopping the graph");
        for (float sample : output) {
            require(std::isfinite(sample), "tail output remains finite");
            tail_peak = std::max(tail_peak, std::abs(sample));
        }
    }
    require(tail_peak > 1.0e-3F,
            "old delay tail remains audible during the graph handoff");
    require(runtime.state() == RealtimeEffectGraphSwitcher::State::Retired,
            "tail drain retires within its configured frame bound");
    require(runtime.reclaim_retired(),
            "old delay graph is destroyed only on the control thread");

    auto longer_tail_source = document("preset.long-tail-source", {
        stage("stage.delay", "delay", true,
              {number("time_ms", 100.0), number("feedback", 0.8),
               number("mix", 1.0)})});
    PresetGraphRuntime longer_tail_runtime;
    require(longer_tail_runtime.configure(48000.0F, 2U, 128U, error) &&
                longer_tail_runtime.load_initial(longer_tail_source, {}, error),
            "long-delay tail test configures");
    input.fill(0.0F);
    input[0] = 0.5F;
    require(longer_tail_runtime.process(input, output),
            "long delay captures the test impulse");
    input.fill(0.0F);
    for (std::size_t block = 0U; block < 10U; ++block) {
        require(longer_tail_runtime.process(input, output),
                "long delay advances before the saved-graph switch");
    }
    require(!longer_tail_runtime.request(
                tail_destination, {}, GraphTailPolicy::drain(8192U, 128U), error),
            "tail bound that reaches only the first echo rejects repeat truncation");
    require(longer_tail_runtime.state() == RealtimeEffectGraphSwitcher::State::Idle &&
                longer_tail_runtime.active_preset_id() == "preset.long-tail-source",
            "insufficient repeat window preserves the active delay graph");
    require(longer_tail_runtime.request(
                tail_destination, {}, GraphTailPolicy::drain(16384U, 128U), error),
            "long-delay switch allows the initial echo and a complete repeat interval");
    float first_echo_peak = 0.0F;
    float second_echo_peak = 0.0F;
    std::size_t frames_since_request = 0U;
    for (std::size_t block = 0U; block < 140U &&
         longer_tail_runtime.state() != RealtimeEffectGraphSwitcher::State::Retired;
         ++block) {
        require(longer_tail_runtime.process(input, output),
                "long-delay tail drain keeps the callback active");
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const std::size_t elapsed = frames_since_request + frame;
            for (std::size_t channel = 0U; channel < 2U; ++channel) {
                const float sample = output[frame * 2U + channel];
                const std::size_t first_echo_start = 50U * 48U;
                const std::size_t first_echo_end = 100U * 48U;
                const std::size_t second_echo_start = 150U * 48U;
                const std::size_t second_echo_end = 200U * 48U;
                if (elapsed >= first_echo_start && elapsed < first_echo_end) {
                    first_echo_peak = std::max(first_echo_peak, std::abs(sample));
                }
                if (elapsed >= second_echo_start && elapsed < second_echo_end) {
                    second_echo_peak = std::max(second_echo_peak, std::abs(sample));
                }
            }
        }
        frames_since_request += 128U;
    }
    require(first_echo_peak > 0.1F,
            "tail drain waits for and emits the first delayed impulse");
    require(second_echo_peak > 0.05F,
            "tail drain waits through the quiet gap and emits a feedback repeat");
    require(longer_tail_runtime.state() == RealtimeEffectGraphSwitcher::State::Retired,
            "long-delay tail retires within the accepted bound");
    require(longer_tail_runtime.reclaim_retired(),
            "long-delay graph is reclaimed after its delayed echo");
}

void test_stereo_wet_width_is_versioned_and_applied_by_saved_graph() {
    auto preset = document("preset.delay-width", {
        stage("stage.delay", "delay", true,
              {number("time_ms", 1.0), number("feedback", 0.0),
               number("mix", 1.0), number("stereo_wet_width", 0.0)})});
    preset.stages.front().effect_version = 2U;

    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(preset, {}, error),
            "version 2 delay stage with wet-width parameter loads");
    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    for (std::size_t block = 0U; block < 5U; ++block) {
        require(runtime.process(input, output),
                "delay width finishes its initial parameter ramp");
    }
    input[0] = 1.0F;
    require(runtime.process(input, output),
            "version 2 delay processes an asymmetric stereo impulse");
    require(std::abs(output[96U] - 0.5F) < 1.0e-5F &&
                std::abs(output[97U] - 0.5F) < 1.0e-5F,
            "saved version 2 width centers wet-only delayed stereo output");

    auto invalid_v1 = preset;
    invalid_v1.id = "preset.delay-width-v1";
    invalid_v1.stages.front().effect_version = 1U;
    require(!runtime.request(invalid_v1, {}, GraphTailPolicy::cut(), error),
            "version 1 delay rejects a version 2 width parameter");
    require(runtime.active_preset_id() == "preset.delay-width",
            "invalid version 1 delay leaves the active graph unchanged");
}

void test_dattorro_scene_choice_memory_and_validation() {
    auto preset = document("preset.dattorro", {dattorro_stage()});
    Scene plate;
    plate.id = "scene.plate";
    plate.name = "Plate";
    plate.overrides.push_back(SceneOverride{
        "stage.dattorro", true, {choice("mode", "plate"),
                                 number("time_seconds", 2.0)}});
    preset.scenes.push_back(plate);
    Scene large;
    large.id = "scene.large";
    large.name = "Large";
    large.overrides.push_back(SceneOverride{
        "stage.dattorro", true, {choice("mode", "large"),
                                 number("time_seconds", 4.0),
                                 number("predelay_ms", 100.0)}});
    preset.scenes.push_back(large);

    std::string serialized;
    std::string error;
    require(serialize(preset, serialized, error),
            "Dattorro base and typed scenes export as native v2");
    PresetDocument imported;
    require(parse(serialized, imported, error),
            "Dattorro base and typed scenes import from native v2");
    require(imported == preset,
            "Dattorro native-v2 round-trip preserves every typed scene value");
    preset = std::move(imported);

    PresetGraphRuntime room_runtime;
    PresetGraphRuntime plate_runtime;
    PresetGraphRuntime large_runtime;
    PresetGraphRuntime clean_runtime;
    require(room_runtime.configure(48000.0F, 2U, 128U, error) &&
                plate_runtime.configure(48000.0F, 2U, 128U, error) &&
                large_runtime.configure(48000.0F, 2U, 128U, error) &&
                clean_runtime.configure(48000.0F, 2U, 128U, error),
            "Dattorro graph runtimes configure for stereo 48 kHz");
    require(room_runtime.load_initial(preset, {}, error) &&
                plate_runtime.load_initial(preset, "scene.plate", error) &&
                large_runtime.load_initial(preset, "scene.large", error),
            "Dattorro Room defaults and typed Plate/Large scene overrides load");
    const auto clean = document("preset.clean-memory", {
        stage("stage.boost", "clean-boost", true,
              {number("gain_db", 0.0)})});
    require(clean_runtime.load_initial(clean, {}, error),
            "reference Clean Boost graph loads for memory comparison");
    const tabletfx::DattorroReverb memory_reference(48000.0F, 2U);
    require(memory_reference.memory_bytes() == 165296U,
            "Dattorro preallocated stereo state reports the measured 165,296 B");
    require(room_runtime.active_graph_memory_bytes() >
                clean_runtime.active_graph_memory_bytes() + 160000U,
            "Dattorro graph memory includes its preallocated delay state");

    std::array<float, 256U> input{};
    std::array<float, 256U> room_output{};
    std::array<float, 256U> plate_output{};
    std::array<float, 256U> large_output{};
    input[0] = 0.8F;
    input[1] = 0.6F;
    double difference = 0.0;
    for (std::size_t block = 0U; block < 400U; ++block) {
        if (block != 0U) input.fill(0.0F);
        require(room_runtime.process(input, room_output) &&
                    plate_runtime.process(input, plate_output) &&
                    large_runtime.process(input, large_output),
                "Dattorro Room, Plate, and Large graphs process float32 blocks");
        for (std::size_t index = 0U; index < input.size(); ++index) {
            require(std::isfinite(room_output[index]) &&
                        std::isfinite(plate_output[index]) &&
                        std::isfinite(large_output[index]),
                    "Dattorro scene output remains finite");
            difference += std::abs(room_output[index] - plate_output[index]);
            difference += std::abs(room_output[index] - large_output[index]);
        }
    }
    require(difference > 0.01,
            "typed Dattorro scene modes select distinct algorithm modes");

    auto invalid_mode = preset;
    invalid_mode.id = "preset.dattorro-invalid-mode";
    invalid_mode.scenes.clear();
    invalid_mode.stages.front().parameters.front() = choice("mode", "space");
    require(!room_runtime.request(invalid_mode, {}, GraphTailPolicy::cut(), error),
            "unknown Dattorro mode is rejected");
    require(room_runtime.active_preset_id() == "preset.dattorro" &&
                room_runtime.state() == RealtimeEffectGraphSwitcher::State::Idle,
            "invalid Dattorro choice does not replace the active graph");

    auto invalid_time = preset;
    invalid_time.id = "preset.dattorro-invalid-time";
    invalid_time.scenes.clear();
    invalid_time.stages.front().parameters[1] = number("time_seconds", 10.01);
    require(!room_runtime.request(invalid_time, {}, GraphTailPolicy::cut(), error),
            "out-of-range Dattorro decay is rejected");

    auto wrong_mode_type = preset;
    wrong_mode_type.id = "preset.dattorro-wrong-mode-type";
    wrong_mode_type.scenes.clear();
    wrong_mode_type.stages.front().parameters.front() =
        Parameter{"mode", ParameterType::string, std::string{"plate"}};
    require(!room_runtime.request(
                wrong_mode_type, {}, GraphTailPolicy::cut(), error),
            "Dattorro mode requires a typed choice parameter");
}

void test_host_tail_budget_matches_runtime_float_values() {
    const auto destination = document("preset.tail-budget-destination", {
        stage("stage.boost", "clean-boost", true,
              {number("gain_db", 0.0)})});
    const std::size_t ramp_frames =
        RealtimeEffectGraphSwitcher::kTailRampFrames;

    const double reverb_time_seconds =
        tabletfx::audio::preset::canonical_runtime_number(0.2);
    const double reverb_predelay_ms =
        tabletfx::audio::preset::canonical_runtime_number(1.0);
    const std::size_t unrounded_reverb_lead_frames =
        static_cast<std::size_t>(std::ceil(
            48000.0 * (0.2 + 1.0 / 1000.0)));
    const std::size_t reverb_lead_frames = static_cast<std::size_t>(std::ceil(
        48000.0 * (reverb_time_seconds + reverb_predelay_ms / 1000.0)));
    require(unrounded_reverb_lead_frames == 9648U &&
                reverb_lead_frames == 9649U,
            "float-canonicalized Dattorro time raises the 0.2-second lead by one frame");
    const std::size_t reverb_quiet_frames = 4800U;
    const std::size_t unrounded_reverb_minimum_frames =
        unrounded_reverb_lead_frames + reverb_quiet_frames + ramp_frames;
    const std::size_t reverb_minimum_frames =
        reverb_lead_frames + reverb_quiet_frames + ramp_frames;
    require(unrounded_reverb_minimum_frames == 14704U &&
                reverb_minimum_frames == 14705U,
            "host Dattorro minimum policy matches the exact runtime frame bound");

    const auto reverb_preset = document("preset.tail-budget-reverb", {
        stage("stage.dattorro", "dattorro-reverb", true, {
            choice("mode", "room"), number("time_seconds", 0.2),
            number("predelay_ms", 1.0), number("color_percent", 40.0),
            number("mix_percent", 100.0)})});
    PresetGraphRuntime reverb_runtime;
    std::string error;
    require(reverb_runtime.configure(48000.0F, 2U, 128U, error) &&
                reverb_runtime.load_initial(reverb_preset, {}, error),
            "Dattorro boundary preset loads for host/runtime parity check");
    require(!reverb_runtime.request(
                destination, {},
                GraphTailPolicy::drain(reverb_minimum_frames - 1U,
                                       reverb_quiet_frames), error),
            "runtime rejects the Dattorro policy computed from the unrounded 0.2 value");
    require(reverb_runtime.request(
                destination, {},
                GraphTailPolicy::drain(reverb_minimum_frames,
                                       reverb_quiet_frames), error),
            "runtime accepts the host's float-canonicalized Dattorro minimum");

    const double delay_time_ms =
        tabletfx::audio::preset::canonical_runtime_number(130.839);
    const std::size_t unrounded_delay_lead_frames =
        static_cast<std::size_t>(std::ceil(44100.0 * 130.839 / 1000.0));
    const std::size_t delay_lead_frames = static_cast<std::size_t>(std::ceil(
        44100.0 * delay_time_ms / 1000.0));
    require(unrounded_delay_lead_frames == 5770U &&
                delay_lead_frames == 5771U,
            "float-canonicalized Delay time raises the 44.1-kHz lead by one frame");
    const std::size_t delay_quiet_frames = 4410U;
    const std::size_t unrounded_delay_minimum_frames =
        2U * unrounded_delay_lead_frames + delay_quiet_frames + ramp_frames;
    const std::size_t delay_minimum_frames =
        2U * delay_lead_frames + delay_quiet_frames + ramp_frames;
    require(unrounded_delay_minimum_frames == 16206U &&
                delay_minimum_frames == 16208U,
            "host Delay repeat bound includes both canonicalized repeat windows");

    const auto delay_preset = document("preset.tail-budget-delay", {
        stage("stage.delay", "delay", true, {
            number("time_ms", 130.839), number("feedback", 0.25),
            number("mix", 0.25)})});
    PresetGraphRuntime delay_runtime;
    require(delay_runtime.configure(44100.0F, 2U, 128U, error) &&
                delay_runtime.load_initial(delay_preset, {}, error),
            "44.1-kHz Delay boundary preset loads for host/runtime parity check");
    require(!delay_runtime.request(
                destination, {},
                GraphTailPolicy::drain(delay_minimum_frames - 1U,
                                       delay_quiet_frames), error),
            "runtime rejects the Delay policy computed from the unrounded value");
    require(delay_runtime.request(
                destination, {},
                GraphTailPolicy::drain(delay_minimum_frames,
                                       delay_quiet_frames), error),
            "runtime accepts the host's float-canonicalized Delay minimum");
}

void test_dattorro_gapless_tail_aware_graph_switch() {
    auto source = document("preset.dattorro-tail", {
        dattorro_stage(),
        stage("stage.short-reverb", "dattorro-reverb", true,
              {number("time_seconds", 0.2), number("predelay_ms", 0.0)})});
    Scene large;
    large.id = "scene.large-tail";
    large.name = "Long Large";
    large.overrides.push_back(SceneOverride{
        "stage.dattorro", true, {choice("mode", "large"),
                                 number("time_seconds", 4.0),
                                 number("predelay_ms", 100.0)}});
    source.scenes.push_back(large);
    const auto destination = document("preset.after-dattorro", {
        stage("stage.boost", "clean-boost", true,
              {number("gain_db", 0.0)})});
    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(48000.0F, 2U, 128U, error),
            "Dattorro tail runtime configures for stereo 48 kHz");
    const bool loaded = runtime.load_initial(source, "scene.large-tail", error);
    require(loaded, error);

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    std::size_t frame_position = 0U;
    const auto fill_guitar = [&]() {
        for (std::size_t frame = 0U; frame < input.size() / 2U; ++frame) {
            const float phase = 6.28318530718F * 110.0F *
                static_cast<float>(frame_position + frame) / 48000.0F;
            const float sample = 0.25F * std::sin(phase) +
                0.05F * std::sin(6.28318530718F * 329.63F *
                    static_cast<float>(frame_position + frame) / 48000.0F);
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample * 0.87F;
        }
        frame_position += input.size() / 2U;
    };
    for (std::size_t block = 0U; block < 190U; ++block) {
        fill_guitar();
        require(runtime.process(input, output),
                "Dattorro source graph warms with recorded-style guitar input");
    }

    require(!runtime.request(destination, {},
                             GraphTailPolicy::drain(249856U, 4800U), error),
            "serial Large and Room tails reject a one-frame-short drain");
    require(runtime.state() == RealtimeEffectGraphSwitcher::State::Idle &&
                runtime.active_preset_id() == "preset.dattorro-tail",
            "short Dattorro drain rejection leaves the active graph untouched");
    const bool switch_requested = runtime.request(
        destination, {}, GraphTailPolicy::drain(249857U, 4800U), error);
    require(switch_requested, error);

    input.fill(0.0F);
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callback_ok = true;
    bool finite_output = true;
    double first_transition_energy = 0.0;
    double drained_tail_energy = 0.0;
    std::size_t blocks = 0U;
    for (; blocks < 2500U &&
           runtime.state() != RealtimeEffectGraphSwitcher::State::Retired;
         ++blocks) {
        callback_ok = runtime.process(input, output) && callback_ok;
        double block_energy = 0.0;
        for (const float sample : output) {
            finite_output = finite_output && std::isfinite(sample);
            block_energy += static_cast<double>(sample) * sample;
        }
        if (blocks < 2U) first_transition_energy += block_energy;
        if (runtime.state() == RealtimeEffectGraphSwitcher::State::DrainingTail) {
            drained_tail_energy += block_energy;
        }
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok && finite_output,
            "Dattorro graph transition and tail drain remain finite and processable");
    require(first_transition_energy > 1.0e-8,
            "Dattorro outgoing tail remains audible through the 256-frame handoff");
    require(drained_tail_energy > 1.0e-8,
            "Dattorro outgoing tail remains audible while the replacement graph is active");
    require(runtime.state() == RealtimeEffectGraphSwitcher::State::Retired,
            "Dattorro graph tail retires within its bounded drain window");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "Dattorro graph handoff and tail processing allocate nothing in callbacks");
    require(runtime.active_preset_id() == "preset.after-dattorro" &&
                runtime.reclaim_retired(),
            "Dattorro outgoing graph is reclaimed after the crossfade and drain");
}

void test_envelope_wah_named_voice_scene_switch_on_prerecorded_guitar() {
    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto guitar_path = root /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    const auto guitar = tabletfx::read_wav(guitar_path);
    require(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                guitar.frames() >= 4096U,
            "Envelope Wah graph integration requires the local stereo guitar DI");

    const auto make_voice_stage = [](std::string voicing) {
        return stage("stage.wah", "envelope-wah", true, {
            number("sensitivity", 0.5), number("minimum_hz", 350.0),
            number("maximum_hz", 2200.0), number("resonance_q", 4.0),
            number("level_db", 0.0), number("attack_ms", 5.0),
            number("release_ms", 80.0), number("smoothing_ms", 5.0),
            choice("direction", "up"), choice("filter_mode", "bandpass"),
            choice("voicing", std::move(voicing))});
    };
    auto preset = document("preset.envelope-wah", {
        make_voice_stage("custom")});
    Scene scene;
    scene.id = "scene.reverse-funk";
    scene.name = "Reverse Funk";
    scene.overrides.push_back(SceneOverride{
        "stage.wah", true,
        {choice("voicing", "reverse-funk")}});
    preset.scenes.push_back(scene);

    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(preset, {}, error),
            "Custom Envelope Wah v1 stage loads in the native preset graph");
    const auto invalid_voice = [&]() {
        auto invalid = preset;
        invalid.id = "preset.envelope-wah-invalid";
        invalid.stages.front().parameters.back().value = std::string("unsupported");
        require(!runtime.request(invalid, {}, GraphTailPolicy::cut(), error),
                "unsupported Envelope Wah voices are rejected before graph handoff");
        require(runtime.active_preset_id() == "preset.envelope-wah" &&
                    runtime.state() == RealtimeEffectGraphSwitcher::State::Idle,
                "invalid Envelope Wah voice leaves the active graph unchanged");
    };
    invalid_voice();

    require(runtime.request(preset, "scene.reverse-funk",
                            GraphTailPolicy::cut(), error),
            "Reverse Funk scene prepares an Envelope Wah graph off callback");
    const std::size_t memory_during_handoff = runtime.memory_bytes();
    require(memory_during_handoff >= runtime.active_graph_memory_bytes() +
                                      runtime.pending_graph_memory_bytes() &&
                runtime.pending_graph_memory_bytes() > 0U,
            "Envelope Wah overlap reports both graphs and prepared workspaces");

    constexpr std::size_t block_frames = 128U;
    constexpr std::size_t block_samples = block_frames * 2U;
    std::array<float, block_samples> input{};
    std::array<float, block_samples> output{};
    const std::size_t source_start = 48000U * 4U * 2U;
    std::size_t source_cursor = source_start;
    const auto fill_input = [&]() {
        if (source_cursor + block_samples > guitar.interleaved.size()) {
            source_cursor = source_start;
        }
        std::copy_n(guitar.interleaved.data() + source_cursor,
                    block_samples, input.data());
        source_cursor += block_samples;
    };
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callback_ok = true;
    bool finite = true;
    double output_energy = 0.0;
    float previous_sample = 0.0F;
    bool has_previous = false;
    float largest_step = 0.0F;
    for (std::size_t block = 0U; block < 16U; ++block) {
        fill_input();
        callback_ok = runtime.process(input, output) && callback_ok;
        for (const float sample : output) {
            finite = finite && std::isfinite(sample);
            output_energy += static_cast<double>(sample) * sample;
            if (has_previous) {
                largest_step = std::max(largest_step,
                                        std::abs(sample - previous_sample));
            }
            previous_sample = sample;
            has_previous = true;
        }
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok && finite && output_energy > 1.0e-7,
            "prerecorded guitar remains audible and finite through the voice scene fade");
    require(largest_step < 0.5F,
            "256-frame Envelope Wah voice scene switch has no large sample discontinuity");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "Envelope Wah graph processing and scene fade allocate nothing on callback");
    require(runtime.active_scene_id() == "scene.reverse-funk" &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Retired,
            "Reverse Funk becomes active after the 256-frame graph transition");
    require(runtime.reclaim_retired(),
            "prior Envelope Wah graph is reclaimed off callback");
}

void test_studio_compressor_preset_scene_switch_on_prerecorded_guitar() {
    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto guitar_path = root /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    const auto guitar = tabletfx::read_wav(guitar_path);
    require(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                guitar.frames() >= 4096U,
            "Studio Compressor graph integration requires the local stereo guitar DI");

    const auto gentle = stage("stage.compressor", "compressor", true, {
        number("threshold_db", -18.0), number("ratio", 2.0),
        number("knee_db", 6.0), number("attack_ms", 25.0),
        number("release_ms", 150.0), number("makeup_db", 2.0),
        number("mix", 1.0)});
    auto preset = document("preset.studio-compressor", {gentle});
    Scene scene;
    scene.id = "scene.parallel";
    scene.name = "Parallel";
    scene.overrides.push_back(SceneOverride{
        "stage.compressor", true,
        {number("threshold_db", -32.0), number("ratio", 8.0),
         number("knee_db", 6.0), number("attack_ms", 5.0),
         number("release_ms", 160.0), number("makeup_db", 3.0),
         number("mix", 0.4)}});
    preset.scenes.push_back(scene);

    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(preset, {}, error),
            "Studio Compressor source-comparison values load into the native preset graph");

    auto invalid = preset;
    invalid.id = "preset.studio-compressor-invalid";
    invalid.stages.front().parameters.back().value = 1.01;
    require(!runtime.request(invalid, {}, GraphTailPolicy::cut(), error) &&
                runtime.active_preset_id() == "preset.studio-compressor" &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Idle,
            "invalid compressor mix is rejected before changing the active graph");

    constexpr std::size_t block_samples = 128U * 2U;
    std::array<float, block_samples> input{};
    std::array<float, block_samples> output{};
    std::size_t cursor = 48000U * 4U * 2U;
    const auto fill_input = [&]() {
        if (cursor + block_samples > guitar.interleaved.size()) cursor = 0U;
        std::copy_n(guitar.interleaved.data() + cursor, block_samples, input.data());
        cursor += block_samples;
    };
    fill_input();
    auto expected = input;
    tabletfx::Compressor expected_compressor(48000.0F, {
        -18.0F, 2.0F, 6.0F, 25.0F, 150.0F, 2.0F, 1.0F});
    expected_compressor.process(expected, 2U);
    require(runtime.process(input, output),
            "the saved compressor preset processes prerecorded guitar");
    for (std::size_t index = 0U; index < output.size(); ++index) {
        require(std::abs(output[index] - expected[index]) <= 1.0e-6F,
                "native preset graph applies the serialized compressor tuple");
    }

    require(runtime.request(preset, "scene.parallel", GraphTailPolicy::cut(), error),
            "Parallel compressor scene prepares off callback");
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callback_ok = true;
    bool audible_blocks = true;
    double output_energy = 0.0;
    for (std::size_t block = 0U; block < 8U; ++block) {
        fill_input();
        callback_ok = runtime.process(input, output) && callback_ok;
        double block_energy = 0.0;
        for (const float sample : output) {
            block_energy += static_cast<double>(sample) * sample;
        }
        audible_blocks = audible_blocks && block_energy > 1.0e-9;
        output_energy += block_energy;
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok && audible_blocks && output_energy > 1.0e-8,
            "compressor parameter-scene crossfade remains audible without gaps");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "compressor scene preparation and callback processing allocate nothing live");
    require(runtime.active_scene_id() == "scene.parallel" && runtime.reclaim_retired(),
            "Parallel compressor scene becomes active and old graph is reclaimed safely");
}

void test_mbc_mix_and_peak_maximize_saved_preset_and_gapless_switch() {
    const auto guitar = maximum_graph_test::read_reference_guitar();
    require(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                guitar.frames() >= 4096U,
            "MBC preset integration requires the local stereo guitar DI");

    auto preset = document("preset.mbc-peak-maximize", {
        multiband_compressor_stage(MultibandCompressorParameters{}, false)});
    Scene scene;
    scene.id = "scene.maximized";
    scene.name = "Maximized";
    scene.overrides.push_back(SceneOverride{
        "stage.mbc", true,
        {boolean("peak_maximize", true), number("mix", 0.0),
         choice("mid_harmonic_mode", "dist2")}});
    preset.scenes.push_back(scene);

    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(preset, {}, error),
            "saved MBC preset loads with Mix 100% and Peak Maximize Off");

    constexpr std::size_t block_samples = 128U * 2U;
    std::array<float, block_samples> input{};
    std::array<float, block_samples> output{};
    std::size_t cursor = guitar.interleaved.size() / 2U;
    const auto fill_input = [&]() {
        if (cursor + block_samples > guitar.interleaved.size()) cursor = 0U;
        std::copy_n(guitar.interleaved.data() + cursor, block_samples,
                    input.data());
        cursor += block_samples;
    };
    fill_input();
    require(runtime.process(input, output),
            "saved MBC base preset processes local guitar before switching");

    const auto before_on = output;
    require(runtime.request(preset, "scene.maximized", GraphTailPolicy::cut(), error),
            "MBC Mix and Peak Maximize scene is prepared before the audio callback");
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    float largest_step = 0.0F;
    float previous = before_on.back();
    bool finite_output = true;
    bool audible_blocks = true;
    bool callback_ok = true;
    double total_energy = 0.0;
    for (std::size_t block = 0U; block < 4U; ++block) {
        fill_input();
        callback_ok = runtime.process(input, output) && callback_ok;
        double energy = 0.0;
        for (const float sample : output) {
            finite_output = finite_output && std::isfinite(sample);
            energy += static_cast<double>(sample) * sample;
            largest_step = std::max(largest_step, std::abs(sample - previous));
            previous = sample;
        }
        audible_blocks = audible_blocks && energy > 1.0e-9;
        total_energy += energy;
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok && finite_output && audible_blocks && total_energy > 1.0e-8,
            "enabling the saved MBC scene keeps prerecorded guitar audible");
    require(largest_step < 0.75F,
            "MBC preset transition stays below the established sample-step bound");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "MBC graph processing and saved-preset transition allocate nothing live");
    require(runtime.active_scene_id() == "scene.maximized" &&
                runtime.reclaim_retired(),
            "MBC scene activates and retires the old graph off callback");

    auto disabled = preset;
    disabled.id = "preset.mbc-peak-maximize-off";
    disabled.scenes.clear();
    require(runtime.request(disabled, {}, GraphTailPolicy::cut(), error),
            "saved MBC preset can switch Peak Maximize and the stage back off");
    bool no_silent_blocks = true;
    for (std::size_t block = 0U; block < 4U; ++block) {
        fill_input();
        require(runtime.process(input, output),
                "MBC disable preset transition processes its guitar block");
        double energy = 0.0;
        for (const float sample : output) energy += static_cast<double>(sample) * sample;
        no_silent_blocks = no_silent_blocks && energy > 1.0e-9;
    }
    require(no_silent_blocks && runtime.reclaim_retired(),
            "disabling the MBC preset remains gapless and safely retires its graph");
}

void test_mbc_v2_full_state_matches_processor_parameters() {
    MultibandCompressorParameters parameters;
    parameters.low_mid_crossover_hz = 210.0F;
    parameters.mid_high_crossover_hz = 2400.0F;
    parameters.crossover_slope =
        MultibandCrossoverSlope::TwelveDbPerOctave;
    parameters.auto_attack_release = true;
    parameters.bands[0] = MultibandBandParameters{
        -42.0F, 3.5F, 4.5F, 250.0F, -3.0F, 9.0F,
        MultibandDetector::Peak, MultibandHarmonicMode::Dist2, false};
    parameters.bands[1] = MultibandBandParameters{
        -31.0F, 5.0F, 14.0F, 170.0F, 2.0F, 4.0F,
        MultibandDetector::Rms, MultibandHarmonicMode::Clean, false};
    parameters.bands[2] = MultibandBandParameters{
        -24.0F, 6.5F, 6.0F, 80.0F, -1.5F, 2.0F,
        MultibandDetector::Peak, MultibandHarmonicMode::Dist3, true};
    parameters.output_level_db = -2.0F;
    parameters.balance_percent = 20.0F;
    parameters.bypass_mode = MultibandBypassMode::Mute;
    parameters.cross_band_link = 0.7F;
    parameters.low_band_audio_high_pass = true;
    parameters.peak_maximize = true;
    parameters.mix = 0.72F;

    auto preset = document("preset.mbc-v2-full-state",
                           {multiband_compressor_stage(parameters)});
    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(48000.0F, 2U, 256U, error) &&
                runtime.load_initial(preset, {}, error),
            "native graph accepts a complete MBC v2 parameter document");

    MultibandCompressor reference(48000.0F, 2U, parameters);
    std::array<float, 512U> input{};
    std::array<float, 512U> expected{};
    std::array<float, 512U> actual{};
    float largest_difference = 0.0F;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t block = 0U; block < 16U; ++block) {
        for (std::size_t frame = 0U; frame < 256U; ++frame) {
            const float phase = static_cast<float>(block * 256U + frame);
            const float left = 0.15F * std::sin(phase * 0.011F) +
                               0.07F * std::sin(phase * 0.043F);
            const float right = 0.13F * std::sin(phase * 0.017F) -
                                0.05F * std::cos(phase * 0.037F);
            input[frame * 2U] = left;
            input[frame * 2U + 1U] = right;
        }
        expected = input;
        reference.process(expected, 2U);
        require(runtime.process(input, actual),
                "full-state MBC graph processes a native audio block");
        for (std::size_t sample = 0U; sample < actual.size(); ++sample) {
            largest_difference = std::max(
                largest_difference, std::abs(actual[sample] - expected[sample]));
        }
    }
    count_allocations.store(false, std::memory_order_release);
    require(largest_difference < 1.0e-6F,
            "native runtime maps all 38 saved MBC fields into the effect state");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "full-state MBC processing adds no callback allocations");

    auto bypassed = document(
        "preset.mbc-v2-muted-bypass",
        {multiband_compressor_stage(parameters, false)});
    require(runtime.request(bypassed, {}, GraphTailPolicy::cut(), error),
            "saved MBC mute-bypass state prepares off callback");
    bool silent_after_switch = false;
    for (std::size_t block = 0U; block < 4U; ++block) {
        require(runtime.process(input, actual),
                "saved MBC bypass state processes a native audio block");
        if (block == 3U) {
            silent_after_switch = std::all_of(
                actual.begin(), actual.end(), [](float sample) {
                    return sample == 0.0F;
                });
        }
    }
    require(silent_after_switch && runtime.reclaim_retired(),
            "native runtime applies saved MBC mute-bypass mode after a gapless switch");
}

void test_guitar_graphic_eq_stage_round_trip_and_gapless_switch() {
    constexpr std::array<float, 10U> mid_push_gains{
        -2.0F, -1.0F, 1.0F, 4.0F, 2.0F, 0.0F, -1.0F, 0.0F, 0.0F, 0.0F};
    constexpr std::array<float, 10U> scoop_gains{
        2.0F, 1.0F, -2.0F, -4.0F, -2.0F, 1.0F, 2.0F, 0.0F, 0.0F, 0.0F};
    const auto make_eq_stage = [](const std::array<float, 10U>& gains) {
        std::vector<Parameter> parameters{
            choice("layout", "seven"), choice("bandwidth_mode", "constant"),
            choice("outer_band_mode", "peaking"), number("master_q", 1.0)};
        for (std::size_t band = 0U; band < gains.size(); ++band) {
            parameters.push_back(number("band_" + std::to_string(band + 1U) +
                                        "_db", gains[band]));
        }
        return stage("stage.guitar-eq", "guitar-graphic-eq", true,
                     std::move(parameters));
    };
    auto preset = document("preset.guitar-graphic-eq", {
        make_eq_stage(mid_push_gains)});
    Scene scene;
    scene.id = "scene.scoop";
    scene.name = "Scoop";
    std::vector<Parameter> scoop_parameters;
    for (std::size_t band = 0U; band < scoop_gains.size(); ++band) {
        scoop_parameters.push_back(number(
            "band_" + std::to_string(band + 1U) + "_db", scoop_gains[band]));
    }
    scene.overrides.push_back(SceneOverride{
        "stage.guitar-eq", true, std::move(scoop_parameters)});
    preset.scenes.push_back(scene);

    std::string serialized;
    std::string error;
    require(serialize(preset, serialized, error),
            "Guitar Graphic EQ base and scene settings serialize as native v2");
    PresetDocument imported;
    require(parse(serialized, imported, error) && imported == preset,
            "Guitar Graphic EQ typed choices, numeric gains and scene round-trip through native v2");
    preset = std::move(imported);

    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto guitar_path = root /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    const auto guitar = tabletfx::read_wav(guitar_path);
    require(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                guitar.frames() >= 4096U,
            "Guitar Graphic EQ graph integration requires the local stereo guitar DI");

    PresetGraphRuntime runtime;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(preset, {}, error),
            "Guitar Graphic EQ stage builds in the native preset graph");
    const std::size_t active_memory = runtime.active_graph_memory_bytes();
    require(active_memory > 0U && runtime.memory_bytes() >= active_memory,
            "active Guitar Graphic EQ graph reports its prepared processor memory");

    const auto reject_without_replacing = [&](std::string id,
                                              const std::size_t parameter_index,
                                              Parameter invalid,
                                              std::string_view message) {
        auto candidate = preset;
        candidate.id = std::move(id);
        candidate.scenes.clear();
        candidate.stages.front().parameters[parameter_index] = std::move(invalid);
        require(!runtime.request(candidate, {}, GraphTailPolicy::cut(), error),
                message);
        require(runtime.active_preset_id() == "preset.guitar-graphic-eq" &&
                    runtime.state() == RealtimeEffectGraphSwitcher::State::Idle,
                "invalid Guitar Graphic EQ parameters leave the active graph intact");
    };
    reject_without_replacing("preset.bad-eq-layout", 0U,
        choice("layout", "eight"),
        "unsupported Guitar Graphic EQ layout is rejected before handoff");
    reject_without_replacing("preset.bad-eq-q", 3U,
        number("master_q", 4.01),
        "out-of-range Guitar Graphic EQ Master Q is rejected before handoff");
    reject_without_replacing("preset.bad-eq-gain", 13U,
        number("band_10_db", 12.5),
        "out-of-range inactive Guitar Graphic EQ band is rejected before handoff");
    reject_without_replacing("preset.bad-eq-type", 4U,
        choice("band_1_db", "six"),
        "Guitar Graphic EQ numeric gains reject an incorrect parameter type");

    constexpr std::size_t block_frames = 128U;
    constexpr std::size_t block_samples = block_frames * 2U;
    std::array<float, block_samples> input{};
    std::array<float, block_samples> output{};
    std::size_t cursor = 48000U * 4U * 2U;
    const auto fill_input = [&]() {
        if (cursor + block_samples > guitar.interleaved.size()) cursor = 0U;
        std::copy_n(guitar.interleaved.data() + cursor, block_samples, input.data());
        cursor += block_samples;
    };
    double output_difference_energy = 0.0;
    for (std::size_t block = 0U; block < 8U; ++block) {
        fill_input();
        require(runtime.process(input, output),
                "Guitar Graphic EQ base preset processes the local guitar DI");
        for (std::size_t sample = 0U; sample < block_samples; ++sample) {
            const double difference = output[sample] - input[sample];
            output_difference_energy += difference * difference;
        }
    }
    require(output_difference_energy > 1.0e-7,
            "Guitar Graphic EQ base voice changes the prerecorded guitar signal");

    require(runtime.request(preset, "scene.scoop", GraphTailPolicy::cut(), error),
            "Guitar Graphic EQ scene graph prepares off callback");
    require(runtime.pending_graph_memory_bytes() > 0U &&
                runtime.memory_bytes() >= runtime.active_graph_memory_bytes() +
                                          runtime.pending_graph_memory_bytes(),
            "Guitar Graphic EQ overlap accounts for both prepared graph memories");
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callback_ok = true;
    bool finite = true;
    bool every_block_audible = true;
    double scene_difference_energy = 0.0;
    float previous_sample = 0.0F;
    bool has_previous = false;
    float largest_step = 0.0F;
    for (std::size_t block = 0U; block < 12U; ++block) {
        fill_input();
        callback_ok = runtime.process(input, output) && callback_ok;
        double block_energy = 0.0;
        for (std::size_t sample = 0U; sample < block_samples; ++sample) {
            finite = finite && std::isfinite(output[sample]);
            block_energy += static_cast<double>(output[sample]) * output[sample];
            const double difference = output[sample] - input[sample];
            scene_difference_energy += difference * difference;
            if (has_previous) {
                largest_step = std::max(largest_step,
                    std::abs(output[sample] - previous_sample));
            }
            previous_sample = output[sample];
            has_previous = true;
        }
        every_block_audible = every_block_audible && block_energy > 1.0e-9;
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok && finite && every_block_audible &&
                scene_difference_energy > 1.0e-7,
            "Scoop scene changes local guitar audio without a silent block");
    require(largest_step < 0.5F,
            "Guitar Graphic EQ preset graph crossfade avoids a large sample discontinuity");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "Guitar Graphic EQ graph crossfade performs no callback allocations");
    require(runtime.active_scene_id() == "scene.scoop" &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Retired &&
                runtime.reclaim_retired(),
            "Scoop scene becomes active and its outgoing graph is reclaimed off callback");
}

void test_tone_tilt_preset_stage_round_trip_and_gapless_switch() {
    auto preset = document("preset.tone-tilt", {
        stage("stage.tone-tilt", "tone-tilt", true,
              {number("gain_db", 6.0)})});
    Scene scene;
    scene.id = "scene.tone-tilt-warm";
    scene.name = "Warm";
    scene.overrides.push_back(SceneOverride{
        "stage.tone-tilt", true, {number("gain_db", -6.0)}});
    preset.scenes.push_back(scene);
    std::string error;
    std::string serialized;
    require(serialize(preset, serialized, error),
            "Tone Tilt parameters serialize in a versioned preset");
    PresetDocument imported;
    require(parse(serialized, imported, error) && imported == preset,
            "Tone Tilt parameters round-trip through native preset JSON");

    PresetGraphRuntime runtime;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(imported, {}, error),
            "Tone Tilt builds in the prepared preset graph");
    require(runtime.active_graph_memory_bytes() >= sizeof(tabletfx::ShelfTiltEQ),
            "Tone Tilt graph accounts for its fixed processor state");

    auto invalid = imported;
    invalid.id = "preset.tone-tilt-invalid";
    invalid.scenes.clear();
    invalid.stages.front().parameters.front() = number("gain_db", 6.01);
    require(!runtime.request(invalid, {}, GraphTailPolicy::cut(), error) &&
                runtime.active_preset_id() == imported.id &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Idle,
            "out-of-range Tone Tilt preset leaves the active graph unchanged");

    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto guitar_path = root /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    const auto guitar = tabletfx::read_wav(guitar_path);
    require(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                guitar.frames() >= 4096U,
            "Tone Tilt graph test requires local stereo prerecorded guitar");

    constexpr std::size_t block_frames = 128U;
    constexpr std::size_t block_samples = block_frames * 2U;
    std::array<float, block_samples> input{};
    std::array<float, block_samples> output{};
    std::size_t cursor = 48000U * 4U * 2U;
    const auto fill_input = [&]() {
        if (cursor + block_samples > guitar.interleaved.size()) cursor = 0U;
        std::copy_n(guitar.interleaved.data() + cursor, block_samples,
                    input.data());
        cursor += block_samples;
    };
    double base_difference_energy = 0.0;
    for (std::size_t block = 0U; block < 12U; ++block) {
        fill_input();
        require(runtime.process(input, output),
                "Tone Tilt base preset processes local guitar audio");
        for (std::size_t sample = 0U; sample < block_samples; ++sample) {
            const double difference = output[sample] - input[sample];
            base_difference_energy += difference * difference;
        }
    }
    require(base_difference_energy > 1.0e-7,
            "Tone Tilt +6 dB preset changes the prerecorded guitar signal");

    require(runtime.request(imported, scene.id, GraphTailPolicy::cut(), error),
            "Tone Tilt scene prepares off the realtime callback");
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callback_ok = true;
    bool finite = true;
    bool every_block_audible = true;
    float previous_sample = 0.0F;
    bool has_previous = false;
    float largest_step = 0.0F;
    double scene_difference_energy = 0.0;
    for (std::size_t block = 0U; block < 14U; ++block) {
        fill_input();
        callback_ok = runtime.process(input, output) && callback_ok;
        double block_energy = 0.0;
        for (std::size_t sample = 0U; sample < block_samples; ++sample) {
            finite = finite && std::isfinite(output[sample]);
            block_energy += static_cast<double>(output[sample]) * output[sample];
            const double difference = output[sample] - input[sample];
            scene_difference_energy += difference * difference;
            if (has_previous) {
                largest_step = std::max(largest_step,
                    std::abs(output[sample] - previous_sample));
            }
            previous_sample = output[sample];
            has_previous = true;
        }
        every_block_audible = every_block_audible && block_energy > 1.0e-9;
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok && finite && every_block_audible &&
                scene_difference_energy > 1.0e-7 && largest_step < 0.5F,
            "Tone Tilt scene switch stays audible, finite, and bounded");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "Tone Tilt scene callback performs no allocations");
    require(runtime.active_scene_id() == scene.id && runtime.reclaim_retired(),
            "Tone Tilt scene becomes active and old graph retires off callback");
}

void test_three_band_drive_preset_stage_round_trip_and_gapless_switch() {
    auto preset = document("preset.three-band-drive", {
        three_band_drive_stage()});
    Scene scene;
    scene.id = "scene.drive-bright";
    scene.name = "Bright Drive";
    scene.overrides.push_back(SceneOverride{
        "stage.drive", true,
        {number("mid_drive", 2.25),
         choice("mid_character", "tube"),
         boolean("oversampling_4x", false),
         number("post_eq_800_hz_db", -4.0)}});
    preset.scenes.push_back(scene);

    std::string error;
    std::string serialized;
    require(serialize(preset, serialized, error),
            "all ThreeBandDrive v1 controls serialize in the current preset schema");
    PresetDocument imported;
    require(parse(serialized, imported, error) && imported == preset,
            "all ThreeBandDrive controls and scene overrides round-trip natively");

    PresetGraphRuntime runtime;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(imported, {}, error),
            "ThreeBandDrive builds in the prepared preset graph");
    require(runtime.active_graph_memory_bytes() >=
                sizeof(tabletfx::ThreeBandDrive),
            "ThreeBandDrive graph reports the prepared effect state");

    auto invalid = imported;
    invalid.id = "preset.three-band-drive-invalid";
    invalid.stages.front().parameters[2] = number("mid_drive", 4.01);
    require(!runtime.request(invalid, {}, GraphTailPolicy::cut(), error) &&
                runtime.active_preset_id() == imported.id &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Idle,
            "invalid ThreeBandDrive settings leave the active graph unchanged");

    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto guitar_path = root /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    const auto guitar = tabletfx::read_wav(guitar_path);
    require(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                guitar.frames() >= 4096U,
            "ThreeBandDrive graph test requires local stereo prerecorded guitar");

    constexpr std::size_t block_frames = 128U;
    constexpr std::size_t block_samples = block_frames * 2U;
    std::array<float, block_samples> input{};
    std::array<float, block_samples> output{};
    std::size_t cursor = 48000U * 4U * 2U;
    const auto fill_input = [&]() {
        if (cursor + block_samples > guitar.interleaved.size()) cursor = 0U;
        std::copy_n(guitar.interleaved.data() + cursor, block_samples,
                    input.data());
        cursor += block_samples;
    };
    double base_difference_energy = 0.0;
    for (std::size_t block = 0U; block < 12U; ++block) {
        fill_input();
        require(runtime.process(input, output),
                "ThreeBandDrive base preset processes local guitar audio");
        for (std::size_t sample = 0U; sample < block_samples; ++sample) {
            const double difference = output[sample] - input[sample];
            base_difference_energy += difference * difference;
        }
    }
    require(base_difference_energy > 1.0e-7,
            "ThreeBandDrive settings change the prerecorded guitar signal");

    require(runtime.request(preset, scene.id, GraphTailPolicy::cut(), error),
            "ThreeBandDrive scene prepares off the realtime callback");
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callback_ok = true;
    bool finite = true;
    bool every_block_audible = true;
    float previous_sample = 0.0F;
    bool has_previous = false;
    float largest_step = 0.0F;
    double scene_difference_energy = 0.0;
    for (std::size_t block = 0U; block < 14U; ++block) {
        fill_input();
        callback_ok = runtime.process(input, output) && callback_ok;
        double block_energy = 0.0;
        for (std::size_t sample = 0U; sample < block_samples; ++sample) {
            finite = finite && std::isfinite(output[sample]);
            block_energy += static_cast<double>(output[sample]) * output[sample];
            const double difference = output[sample] - input[sample];
            scene_difference_energy += difference * difference;
            if (has_previous) {
                largest_step = std::max(
                    largest_step, std::abs(output[sample] - previous_sample));
            }
            previous_sample = output[sample];
            has_previous = true;
        }
        every_block_audible = every_block_audible && block_energy > 1.0e-9;
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok && finite && every_block_audible &&
                scene_difference_energy > 1.0e-7 && largest_step < 0.5F,
            "ThreeBandDrive scene switch stays audible, finite, and bounded");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "ThreeBandDrive scene callback performs no allocations");
    require(runtime.active_scene_id() == scene.id && runtime.reclaim_retired(),
            "ThreeBandDrive scene becomes active and retires its old graph off callback");
}

void test_three_band_drive_custom_fir_loads_from_preset_and_scene() {
    auto preset = document("preset.three-band-drive-fir", {
        three_band_drive_stage()});
    Stage& drive = preset.stages.front();
    drive.effect_version = 2U;
    drive.parameters.push_back(boolean("custom_cabinet_ir_enabled", false));
    drive.cabinet_fir_coefficients = {0.72F, -0.19F, 0.11F, 0.035F, -0.015F};
    drive.cabinet_fir_sample_rate_hz = 48000U;
    Scene scene;
    scene.id = "scene.drive-fir-on";
    scene.name = "Cabinet FIR On";
    scene.overrides.push_back(SceneOverride{
        "stage.drive", std::nullopt,
        {boolean("custom_cabinet_ir_enabled", true)}});
    preset.scenes.push_back(scene);

    std::string error;
    std::string serialized;
    require(serialize(preset, serialized, error),
            "ThreeBandDrive v2 cabinet FIR serializes before graph preparation");
    PresetDocument imported;
    require(parse(serialized, imported, error) && imported == preset,
            "ThreeBandDrive cabinet FIR survives preset serialization and parse");

    PresetGraphRuntime runtime;
    require(runtime.configure(48000.0F, 2U, 128U, error),
            "ThreeBandDrive FIR graph runtime configures");
    const bool loaded_fir_preset = runtime.load_initial(imported, {}, error);
    if (!loaded_fir_preset) std::cerr << "FIR preset load error: " << error << '\n';
    require(loaded_fir_preset,
            "native graph loads a preset with a disabled stored cabinet FIR");
    const std::size_t fir_memory = runtime.active_graph_memory_bytes();
    auto no_fir = imported;
    no_fir.stages.front().cabinet_fir_coefficients.clear();
    no_fir.stages.front().cabinet_fir_sample_rate_hz = 0U;
    no_fir.scenes.clear();
    PresetGraphRuntime no_fir_runtime;
    require(no_fir_runtime.configure(48000.0F, 2U, 128U, error) &&
                no_fir_runtime.load_initial(no_fir, {}, error),
            "ThreeBandDrive without stored cabinet FIR also prepares");
    require(fir_memory > no_fir_runtime.active_graph_memory_bytes(),
            "stored cabinet FIR prepares the required delay/alignment state off callback");

    PresetGraphRuntime mismatched_rate_runtime;
    require(mismatched_rate_runtime.configure(44100.0F, 2U, 128U, error),
            "ThreeBandDrive FIR mismatch test runtime configures");
    require(!mismatched_rate_runtime.load_initial(imported, {}, error) &&
                error.find("sample rate does not match") != std::string::npos,
            "native graph rejects stored FIR coefficients at a different rate");

    PresetGraphRuntime fractional_rate_runtime;
    require(fractional_rate_runtime.configure(48000.25F, 2U, 128U, error),
            "ThreeBandDrive fractional-rate mismatch test runtime configures");
    require(!fractional_rate_runtime.load_initial(imported, {}, error) &&
                error.find("sample rate does not match") != std::string::npos,
            "native graph rejects a fractional rate even when it rounds to the stored rate");

    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto guitar_path = root /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    const auto guitar = tabletfx::read_wav(guitar_path);
    require(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                guitar.frames() >= 4096U,
            "ThreeBandDrive FIR scene test requires local prerecorded guitar");

    constexpr std::size_t block_samples = 128U * 2U;
    std::array<float, block_samples> input{};
    std::array<float, block_samples> output{};
    std::size_t cursor = 48000U * 4U * 2U;
    const auto fill_input = [&]() {
        if (cursor + block_samples > guitar.interleaved.size()) cursor = 0U;
        std::copy_n(guitar.interleaved.data() + cursor, block_samples,
                    input.data());
        cursor += block_samples;
    };
    for (std::size_t block = 0U; block < 4U; ++block) {
        fill_input();
        require(runtime.process(input, output),
                "ThreeBandDrive base scene processes local guitar before FIR scene");
    }
    require(runtime.request(imported, scene.id, GraphTailPolicy::cut(), error),
            "saved scene prepares the persisted cabinet FIR off the callback");
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callback_ok = true;
    bool finite = true;
    bool every_block_audible = true;
    float largest_step = 0.0F;
    float previous_sample = 0.0F;
    bool has_previous = false;
    for (std::size_t block = 0U; block < 10U; ++block) {
        fill_input();
        callback_ok = runtime.process(input, output) && callback_ok;
        double block_energy = 0.0;
        for (const float sample : output) {
            finite = finite && std::isfinite(sample);
            block_energy += static_cast<double>(sample) * sample;
            if (has_previous) {
                largest_step = std::max(largest_step,
                                        std::abs(sample - previous_sample));
            }
            previous_sample = sample;
            has_previous = true;
        }
        every_block_audible = every_block_audible && block_energy > 1.0e-9;
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok && finite && every_block_audible && largest_step < 0.5F,
            "persisted cabinet FIR scene switch stays finite, audible, and bounded");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "persisted cabinet FIR scene callback performs no allocations");
    require(runtime.active_scene_id() == scene.id && runtime.reclaim_retired(),
            "persisted cabinet FIR scene becomes active and retires off callback");
}

void test_unsupported_graph_leaves_active_graph_unchanged() {
    auto valid = document("preset.valid", {
        stage("stage.boost", "clean-boost", true,
              {number("gain_db", 0.0)})});
    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(valid, {}, error),
            "valid preset loads before rejection checks");

    auto unsupported = document("preset.unsupported", {
        stage("stage.unknown", "unknown-effect", true)});
    require(!runtime.request(unsupported, {}, GraphTailPolicy::cut(), error),
            "unknown effect is rejected");
    require(runtime.state() == RealtimeEffectGraphSwitcher::State::Idle &&
                runtime.active_preset_id() == "preset.valid",
            "unknown effect leaves the active graph untouched");

    auto out_of_range = valid;
    out_of_range.id = "preset.bad-range";
    out_of_range.stages.front().parameters.front().value = 25.0;
    require(!runtime.request(out_of_range, {}, GraphTailPolicy::cut(), error),
            "out-of-range boost parameter is rejected");

    auto unknown_parameter = valid;
    unknown_parameter.id = "preset.bad-parameter";
    unknown_parameter.stages.front().parameters.push_back(
        number("hidden", 0.0));
    require(!runtime.request(unknown_parameter, {}, GraphTailPolicy::cut(), error),
            "unsupported stage parameter is rejected");

    auto unsupported_version = valid;
    unsupported_version.id = "preset.bad-version";
    unsupported_version.stages.front().effect_version = 2U;
    require(!runtime.request(unsupported_version, {}, GraphTailPolicy::cut(), error),
            "unsupported effect version is rejected");

    auto wrong_type = valid;
    wrong_type.id = "preset.integer-parameter";
    wrong_type.stages.front().parameters.front().type = ParameterType::integer;
    wrong_type.stages.front().parameters.front().value = std::int64_t{6};
    require(!runtime.request(wrong_type, {}, GraphTailPolicy::cut(), error),
            "continuous effect parameters require their declared number type");

    auto controller = valid;
    controller.id = "preset.controller";
    controller.controllers.push_back(ControllerAssignment{
        "controller.1", "expression.1", "stage.boost", "gain_db",
        0.0, 25.0, ControllerCurve::linear, false});
    require(!runtime.request(controller, {}, GraphTailPolicy::cut(), error),
            "controller range outside the Clean Boost bounds is rejected");

    auto synchronized = valid;
    synchronized.id = "preset.sync";
    synchronized.tempo.sync = true;
    require(!runtime.request(synchronized, {}, GraphTailPolicy::cut(), error),
            "tempo-synchronized graph is rejected until its effects support it");

    auto mismatched_layout = valid;
    mismatched_layout.id = "preset.layout";
    mismatched_layout.routing.input_layout = ChannelLayout::mono;
    require(!runtime.request(mismatched_layout, {}, GraphTailPolicy::cut(), error),
            "input/output routing that differs from the host is rejected");

    auto assets = valid;
    assets.id = "preset.asset";
    assets.assets.push_back(AssetRef{
        "asset.user", AssetKind::loop_audio, "Models/loop.wav",
        std::string(64U, 'a'),
        AssetProvenance{"user", "user supplied", "user supplied"}});
    require(!runtime.request(assets, {}, GraphTailPolicy::cut(), error),
            "unsupported loop-audio assets are rejected by the graph runtime");

    require(!runtime.request(valid, "scene.missing", GraphTailPolicy::cut(), error),
            "unknown scene is rejected");

    std::array<float, 256U> input{};
    std::array<float, 255U> short_output{};
    require(!runtime.process(input, short_output),
            "runtime rejects mismatched input/output span lengths");
    std::array<float, 255U> partial_frame{};
    std::array<float, 255U> partial_output{};
    require(!runtime.process(partial_frame, partial_output),
            "runtime rejects partial interleaved frames");

    require(runtime.active_preset_id() == "preset.valid" &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Idle,
            "every failed graph preparation preserves active playback");
}

void test_workspace_and_channel_limits() {
    PresetGraphRuntime runtime;
    std::string error;
    require(!runtime.configure(192000.1F, 2U, 128U, error),
            "rates above the documented 192 kHz bound are rejected");
    require(!runtime.configure(48000.0F, 3U, 128U, error),
            "layouts other than mono/stereo are rejected");
    require(!runtime.configure(48000.0F, 2U, 8193U, error),
            "blocks larger than the preallocation bound are rejected");
    require(runtime.configure(48000.0F, 1U, 8192U, error),
            "maximum-size mono workspace configures successfully");
}

void test_output_dsp_normalized_controls_and_off_callback_state() {
    std::string error;
    OutputDspSettings settings;
    require(!settings.modulation.enabled && !settings.delay.enabled &&
                !settings.reverb.enabled && !settings.spread.enabled,
            "post-chain modulation, delay, reverb, and spread default off");
    require(settings.modulation.voices[output_modulation_index(
                OutputModulationType::Chorus)] ==
                OutputModulationVoiceSettings{1.0F, 35.0F, 35.0F} &&
                settings.modulation.voices[output_modulation_index(
                    OutputModulationType::Tremolo)] ==
                    OutputModulationVoiceSettings{4.0F, 55.0F, 100.0F} &&
                settings.modulation.voices[output_modulation_index(
                    OutputModulationType::Phaser)] ==
                    OutputModulationVoiceSettings{0.6F, 55.0F, 65.0F} &&
                settings.modulation.voices[output_modulation_index(
                    OutputModulationType::Flanger)] ==
                    OutputModulationVoiceSettings{0.25F, 35.0F, 35.0F},
            "each output modulator keeps its distinct source-referenced defaults");

    OutputDspProcessor processor;
    require(processor.configure(48000.0F, 2U, settings, error),
            "disabled output DSP configures at 48 kHz stereo");
    require(processor.memory_bytes() == sizeof(OutputDspProcessor),
            "disabled output DSP allocates no processor or delay state");

    constexpr std::size_t block_frames = 128U;
    constexpr std::size_t block_samples = block_frames * 2U;
    std::array<float, block_samples> input{};
    std::array<float, block_samples> work{};
    double frame_position = 0.0;
    const auto fill_guitar = [&]() {
        for (std::size_t frame = 0U; frame < block_frames; ++frame) {
            const double time = (frame_position + static_cast<double>(frame)) /
                48000.0;
            const float left = static_cast<float>(
                0.25 * std::sin(2.0 * 3.141592653589793 * 110.0 * time) +
                0.06 * std::sin(2.0 * 3.141592653589793 * 329.63 * time));
            input[frame * 2U] = left;
            input[frame * 2U + 1U] = left * 0.83F;
        }
        frame_position += static_cast<double>(block_frames);
    };

    bool exact_passthrough = true;
    bool finite_guitar = true;
    for (std::size_t block = 0U; block < 4U; ++block) {
        fill_guitar();
        work = input;
        require(processor.process(work, 2U),
                "disabled output DSP accepts aligned stereo float blocks");
        for (std::size_t sample = 0U; sample < block_samples; ++sample) {
            exact_passthrough = exact_passthrough && work[sample] == input[sample];
            finite_guitar = finite_guitar && std::isfinite(work[sample]);
        }
    }
    require(exact_passthrough && finite_guitar,
            "disabled output DSP is bit-identical and finite");

    constexpr std::array<OutputModulationType, 4U> types{
        OutputModulationType::Chorus, OutputModulationType::Tremolo,
        OutputModulationType::Phaser, OutputModulationType::Flanger};
    for (const auto type : types) {
        settings = {};
        settings.modulation.enabled = true;
        settings.modulation.type = type;
        auto& voice = settings.modulation.voices[
            output_modulation_index(type)];
        voice.rate_hz = 1.0F;
        voice.depth_percent = 55.0F;
        voice.level_percent = 100.0F;
        require(processor.configure(48000.0F, 2U, settings, error),
                "each supported output modulator prepares off callback");
        const std::size_t memory = processor.memory_bytes();
        require(memory > sizeof(OutputDspProcessor),
                "enabled modulation reports its allocated processor state");
        bool changed = false;
        bool finite = true;
        for (std::size_t block = 0U; block < 96U; ++block) {
            fill_guitar();
            work = input;
            const std::size_t allocations_before =
                allocation_count.load(std::memory_order_relaxed);
            count_allocations.store(true, std::memory_order_release);
            const bool processed = processor.process(work, 2U);
            count_allocations.store(false, std::memory_order_release);
            require(processed, "enabled output modulation processes float32 blocks");
            require(allocation_count.load(std::memory_order_relaxed) ==
                        allocations_before,
                    "output modulation processing performs no callback allocations");
            for (std::size_t sample = 0U; sample < block_samples; ++sample) {
                changed = changed || std::abs(work[sample] - input[sample]) > 1.0e-6F;
                finite = finite && std::isfinite(work[sample]);
            }
        }
        require(changed && finite && processor.memory_bytes() == memory,
                "output modulation is audible, finite, and memory-stable");
    }

    settings = {};
    settings.modulation.enabled = true;
    settings.modulation.type = OutputModulationType::Tremolo;
    settings.modulation.voices[output_modulation_index(
        OutputModulationType::Tremolo)].level_percent = 0.0F;
    require(processor.configure(48000.0F, 2U, settings, error),
            "zero-level output modulation prepares");
    fill_guitar();
    work = input;
    require(processor.process(work, 2U), "zero-level modulation processes");
    require(std::all_of(work.begin(), work.end(), [](float sample) {
                return std::abs(sample) < 1.0e-7F;
            }),
            "normalized modulation Level is separate from wet/dry Mix");

    settings = {};
    settings.delay.enabled = true;
    settings.delay.time_ms = 320.0F;
    settings.delay.feedback_percent = 25.0F;
    settings.delay.mix_percent = 18.0F;
    require(processor.configure(48000.0F, 2U, settings, error),
            "post-chain 320 ms delay prepares independently from picker Delay");
    require(processor.memory_bytes() >= 768008U &&
                processor.delay_tail_lead_frames() == 15360U,
            "2-second stereo delay state and exact 320 ms tail lead are reported");
    settings.delay.feedback_percent = 95.1F;
    require(!processor.configure(48000.0F, 2U, settings, error),
            "output delay rejects feedback beyond its documented bound");

    settings = {};
    settings.reverb.enabled = true;
    settings.reverb.mode = OutputReverbMode::Plate;
    settings.reverb.time_seconds = 2.25F;
    settings.reverb.predelay_ms = 24.0F;
    settings.reverb.color_percent = 61.0F;
    settings.reverb.mix_percent = 42.0F;
    require(processor.configure(48000.0F, 2U, settings, error),
            "post-chain Dattorro reverb prepares off callback");
    const auto reverb_memory = processor.memory_bytes();
    require(reverb_memory > sizeof(OutputDspProcessor) &&
                processor.reverb_tail_lead_frames() == 109152U,
            "enabled post-chain reverb reports its prepared memory and exact tail lead");
    bool reverb_changed = false;
    bool reverb_finite = true;
    for (std::size_t block = 0U; block < 96U; ++block) {
        fill_guitar();
        work = input;
        const std::size_t allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        count_allocations.store(true, std::memory_order_release);
        const bool processed = processor.process(work, 2U);
        count_allocations.store(false, std::memory_order_release);
        require(processed, "post-chain reverb processes shared Float32 guitar blocks");
        require(allocation_count.load(std::memory_order_relaxed) ==
                    allocations_before,
                "post-chain reverb processing performs no callback allocations");
        for (std::size_t sample = 0U; sample < block_samples; ++sample) {
            reverb_changed = reverb_changed ||
                std::abs(work[sample] - input[sample]) > 1.0e-6F;
            reverb_finite = reverb_finite && std::isfinite(work[sample]);
        }
    }
    require(reverb_changed && reverb_finite &&
                processor.memory_bytes() == reverb_memory,
            "post-chain reverb is audible, finite, and memory-stable");

    settings.reverb.mode = OutputReverbMode::Spring;
    settings.reverb.time_seconds = 10.0F;
    settings.reverb.predelay_ms = 100.0F;
    settings.reverb.color_percent = 40.0F;
    settings.reverb.mix_percent = 15.0F;
    require(processor.configure(48000.0F, 2U, settings, error),
            "project-authored Spring output reverb prepares off callback");
    const auto spring_memory = processor.memory_bytes();
    require(spring_memory > sizeof(OutputDspProcessor) &&
                processor.reverb_tail_lead_frames() == 484800U,
            "Spring output reports its prepared state and 10.1 second tail lead");
    bool spring_changed = false;
    bool spring_finite = true;
    for (std::size_t block = 0U; block < 96U; ++block) {
        fill_guitar();
        work = input;
        const std::size_t allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        count_allocations.store(true, std::memory_order_release);
        const bool processed = processor.process(work, 2U);
        count_allocations.store(false, std::memory_order_release);
        require(processed, "post-chain Spring processes shared Float32 guitar blocks");
        require(allocation_count.load(std::memory_order_relaxed) ==
                    allocations_before,
                "post-chain Spring processing performs no callback allocations");
        for (std::size_t sample = 0U; sample < block_samples; ++sample) {
            spring_changed = spring_changed ||
                std::abs(work[sample] - input[sample]) > 1.0e-6F;
            spring_finite = spring_finite && std::isfinite(work[sample]);
        }
    }
    require(spring_changed && spring_finite &&
                processor.memory_bytes() == spring_memory,
            "post-chain Spring is audible, finite, and memory-stable");

    settings = {};
    settings.spread.enabled = true;
    settings.spread.offset_ms = 15.0F;
    settings.spread.wobble_percent = 25.0F;
    settings.spread.crossover_hz = 130.0F;
    settings.spread.mix_percent = 100.0F;
    require(processor.configure(48000.0F, 2U, settings, error),
            "separate output ADT Spread prepares off callback");
    const auto spread_memory = processor.memory_bytes();
    require(spread_memory > sizeof(OutputDspProcessor) &&
                processor.spread_tail_lead_frames() == 3610U,
            "ADT Spread reports its prepared state and conservative 75.2 ms tail lead");
    bool spread_changed = false;
    bool spread_finite = true;
    for (std::size_t block = 0U; block < 96U; ++block) {
        fill_guitar();
        work = input;
        const std::size_t allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        count_allocations.store(true, std::memory_order_release);
        const bool processed = processor.process(work, 2U);
        count_allocations.store(false, std::memory_order_release);
        require(processed, "output ADT Spread processes shared Float32 guitar blocks");
        require(allocation_count.load(std::memory_order_relaxed) ==
                    allocations_before,
                "output ADT Spread processing performs no callback allocations");
        for (std::size_t sample = 0U; sample < block_samples; ++sample) {
            spread_changed = spread_changed ||
                std::abs(work[sample] - input[sample]) > 1.0e-6F;
            spread_finite = spread_finite && std::isfinite(work[sample]);
        }
    }
    require(spread_changed && spread_finite &&
                processor.memory_bytes() == spread_memory,
            "output ADT Spread is audible, finite, and memory-stable");

    settings.spread.offset_ms = 24.1F;
    require(!processor.configure(48000.0F, 2U, settings, error),
            "output ADT Spread rejects offset outside the documented project bound");
    settings.spread.offset_ms = 15.0F;
    require(!processor.configure(48000.0F, 1U, settings, error),
            "output ADT Spread rejects mono routing rather than silently no-op");

    settings.reverb.time_seconds = 10.01F;
    require(!processor.configure(48000.0F, 2U, settings, error),
            "post-chain reverb rejects decay outside its documented range");
}

void test_output_dsp_scene_handoff_is_gapless_and_drains_delay() {
    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto guitar_path = root /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    const auto guitar = tabletfx::read_wav(guitar_path);
    require(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                guitar.frames() >= 48000U,
            "output DSP scene test uses the local stereo guitar DI");

    auto source = document("preset.output-dsp", {});
    source.output_dsp.modulation.enabled = true;
    source.output_dsp.modulation.type = OutputModulationType::Tremolo;
    source.output_dsp.delay.enabled = true;
    source.output_dsp.delay.time_ms = 320.0F;
    source.output_dsp.delay.feedback_percent = 25.0F;
    source.output_dsp.delay.mix_percent = 18.0F;
    source.output_dsp.reverb.enabled = true;
    source.output_dsp.reverb.time_seconds = 1.5F;
    source.output_dsp.reverb.predelay_ms = 12.0F;
    source.output_dsp.spread.enabled = true;
    Scene alternate;
    alternate.id = "scene.output-alt";
    alternate.name = "Alternate Output";
    auto replacement_settings = source.output_dsp;
    replacement_settings.modulation.enabled = false;
    replacement_settings.modulation.type = OutputModulationType::Flanger;
    replacement_settings.delay.enabled = false;
    replacement_settings.spread.enabled = false;
    replacement_settings.reverb.mode = OutputReverbMode::Spring;
    alternate.output_dsp = replacement_settings;
    source.scenes.push_back(alternate);

    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(source, {}, error),
            "post-chain modulation, delay, and reverb are prepared inside the initial graph");
    require(runtime.active_graph_memory_bytes() > 800000U,
            "active graph memory includes the two-second delay and prepared reverb tank");

    constexpr std::size_t block_frames = 128U;
    constexpr std::size_t block_samples = block_frames * 2U;
    std::array<float, block_samples> input{};
    std::array<float, block_samples> output{};
    std::size_t source_cursor = 48000U * 4U * 2U;
    const auto fill_guitar = [&]() {
        if (source_cursor + block_samples > guitar.interleaved.size()) {
            source_cursor = 48000U * 4U * 2U;
        }
        std::copy_n(guitar.interleaved.data() + source_cursor,
                    block_samples, input.data());
        source_cursor += block_samples;
    };
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callback_ok = true;
    bool finite = true;
    for (std::size_t block = 0U; block < 160U; ++block) {
        fill_guitar();
        callback_ok = runtime.process(input, output) && callback_ok;
        for (const float sample : output) finite = finite && std::isfinite(sample);
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok && finite &&
                allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "active post-chain processors run on prerecorded guitar without allocation");

    constexpr std::size_t delay_lead_frames = 15360U;
    constexpr std::size_t reverb_lead_frames = 72576U;
    constexpr std::size_t spread_lead_frames = 3610U;
    constexpr std::size_t quiet_frames = 4800U;
    constexpr std::size_t ramp_frames =
        RealtimeEffectGraphSwitcher::kTailRampFrames;
    constexpr std::size_t minimum_frames =
        2U * delay_lead_frames + reverb_lead_frames +
        spread_lead_frames + quiet_frames + ramp_frames;
    require(!runtime.request(
                source, "scene.output-alt",
                GraphTailPolicy::drain(minimum_frames - 1U, quiet_frames), error),
            "combined post-chain delay/reverb/spread tail rejects a one-frame-short drain");
    require(runtime.state() == RealtimeEffectGraphSwitcher::State::Idle,
            "short output-tail rejection preserves the active graph");
    require(runtime.request(
                source, "scene.output-alt",
                GraphTailPolicy::drain(210000U, quiet_frames), error),
            "scene output DSP is prepared off callback and queued for switching");
    require(runtime.memory_bytes() >= runtime.active_graph_memory_bytes() +
                                      runtime.pending_graph_memory_bytes(),
            "output DSP transition memory includes both prepared graph routes");

    input.fill(0.0F);
    double transition_energy = 0.0;
    double drained_tail_energy = 0.0;
    bool every_transition_block_audible = true;
    float maximum_adjacent_step = 0.0F;
    float previous = 0.0F;
    bool have_previous = false;
    const std::size_t allocations_before_transition =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    std::size_t blocks = 0U;
    for (; blocks < 1800U &&
           runtime.state() != RealtimeEffectGraphSwitcher::State::Retired;
         ++blocks) {
        if (blocks < 2U) fill_guitar();
        else input.fill(0.0F);
        callback_ok = runtime.process(input, output) && callback_ok;
        double block_energy = 0.0;
        for (const float sample : output) {
            finite = finite && std::isfinite(sample);
            block_energy += static_cast<double>(sample) * sample;
            if (blocks < 2U && have_previous) {
                maximum_adjacent_step = std::max(
                    maximum_adjacent_step, std::abs(sample - previous));
            }
            previous = sample;
            have_previous = true;
        }
        if (blocks < 2U) {
            transition_energy += block_energy;
            every_transition_block_audible =
                every_transition_block_audible && block_energy > 1.0e-9;
        }
        if (runtime.state() == RealtimeEffectGraphSwitcher::State::DrainingTail) {
            drained_tail_energy += block_energy;
        }
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok && finite,
            "post-chain preset/scene switching produces only finite audio");
    require(transition_energy > 1.0e-7 && every_transition_block_audible &&
                maximum_adjacent_step < 0.1F,
            "every 128-frame block in the output-DSP crossfade stays audible and bounded");
    require(drained_tail_energy > 1.0e-8,
            "outgoing post-chain delay/reverb tail remains audible after the switch");
    require(allocation_count.load(std::memory_order_relaxed) ==
                allocations_before_transition,
            "post-chain graph fade and delay/reverb tail drain allocate nothing in callbacks");
    require(runtime.state() == RealtimeEffectGraphSwitcher::State::Retired &&
                runtime.active_scene_id() == "scene.output-alt" &&
                runtime.reclaim_retired(),
            "outgoing output DSP route is reclaimed on the control thread");

    require(runtime.request(source, "", GraphTailPolicy::cut(), error),
            "post-chain modulation and delay can be switched back on");
    input.fill(0.0F);
    double activation_energy = 0.0;
    float activation_maximum_step = 0.0F;
    previous = 0.0F;
    have_previous = false;
    const std::size_t allocations_before_activation =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t block = 0U; block < 4U; ++block) {
        fill_guitar();
        callback_ok = runtime.process(input, output) && callback_ok;
        double block_energy = 0.0;
        for (const float sample : output) {
            finite = finite && std::isfinite(sample);
            block_energy += static_cast<double>(sample) * sample;
            if (have_previous) {
                activation_maximum_step = std::max(
                    activation_maximum_step, std::abs(sample - previous));
            }
            previous = sample;
            have_previous = true;
        }
        activation_energy += block_energy;
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok && finite && activation_energy > 1.0e-7 &&
                activation_maximum_step < 0.1F,
            "256-frame output-DSP activation stays audible without a gap");
    require(allocation_count.load(std::memory_order_relaxed) ==
                allocations_before_activation,
            "output-DSP activation crossfade allocates nothing in callbacks");
}

void test_output_spread_tail_has_a_bounded_drain_budget() {
    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto guitar_path = root /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    const auto guitar = tabletfx::read_wav(guitar_path);
    require(guitar.sample_rate == 48000U && guitar.channels == 2U,
            "spread tail test uses the local stereo guitar DI");

    auto source = document("preset.spread-tail", {});
    source.output_dsp.spread.enabled = true;
    Scene off;
    off.id = "scene.spread-off";
    off.name = "Spread Off";
    off.output_dsp = source.output_dsp;
    off.output_dsp->spread.enabled = false;
    source.scenes.push_back(off);

    PresetGraphRuntime runtime;
    std::string error;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(source, {}, error),
            "separate output spread graph prepares for tail testing");

    constexpr std::size_t block_frames = 128U;
    constexpr std::size_t block_samples = block_frames * 2U;
    std::array<float, block_samples> input{};
    std::array<float, block_samples> output{};
    std::size_t cursor = 0U;
    const auto fill_guitar = [&]() {
        if (cursor + block_samples > guitar.interleaved.size()) cursor = 0U;
        std::copy_n(guitar.interleaved.data() + cursor, block_samples,
                    input.data());
        cursor += block_samples;
    };
    bool finite = true;
    const std::size_t allocations_before_warmup =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t block = 0U; block < 96U; ++block) {
        fill_guitar();
        require(runtime.process(input, output),
                "output spread warms on local guitar before tail switching");
        for (const float sample : output) finite = finite && std::isfinite(sample);
    }
    count_allocations.store(false, std::memory_order_release);
    require(finite && allocation_count.load(std::memory_order_relaxed) ==
                          allocations_before_warmup,
            "warmed output spread remains finite without callback allocations");

    constexpr std::size_t spread_lead_frames = 3610U;
    constexpr std::size_t quiet_frames = 4800U;
    constexpr std::size_t ramp_frames =
        RealtimeEffectGraphSwitcher::kTailRampFrames;
    constexpr std::size_t required_frames =
        spread_lead_frames + quiet_frames + ramp_frames;
    require(!runtime.request(
                source, "scene.spread-off",
                GraphTailPolicy::drain(required_frames - 1U, quiet_frames), error),
            "spread tail drain rejects a bound one frame too short");
    require(runtime.state() == RealtimeEffectGraphSwitcher::State::Idle,
            "short spread-tail budget preserves the active graph");
    require(runtime.request(
                source, "scene.spread-off",
                GraphTailPolicy::drain(required_frames, quiet_frames), error),
            "the exact spread tail bound is accepted");

    input.fill(0.0F);
    double tail_energy = 0.0;
    double transition_energy = 0.0;
    bool every_transition_block_audible = true;
    float maximum_transition_adjacent_step = 0.0F;
    float previous = 0.0F;
    bool have_previous = false;
    std::size_t blocks = 0U;
    const std::size_t allocations_before_drain =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (; blocks < 200U &&
           runtime.state() != RealtimeEffectGraphSwitcher::State::Retired;
         ++blocks) {
        if (blocks < 2U) fill_guitar();
        else input.fill(0.0F);
        require(runtime.process(input, output),
                "spread tail drain continues processing the outgoing graph");
        double block_energy = 0.0;
        for (const float sample : output) {
            finite = finite && std::isfinite(sample);
            block_energy += static_cast<double>(sample) * sample;
            if (blocks < 2U && have_previous) {
                maximum_transition_adjacent_step = std::max(
                    maximum_transition_adjacent_step,
                    std::abs(sample - previous));
            }
            previous = sample;
            have_previous = true;
        }
        if (blocks < 2U) {
            transition_energy += block_energy;
            every_transition_block_audible =
                every_transition_block_audible && block_energy > 1.0e-9;
        }
        if (runtime.state() == RealtimeEffectGraphSwitcher::State::DrainingTail) {
            tail_energy += block_energy;
        }
    }
    count_allocations.store(false, std::memory_order_release);
    require(finite, "Stereo Spread switching produces finite samples");
    require(transition_energy > 1.0e-9,
            "Stereo Spread transition has audible aggregate energy");
    require(every_transition_block_audible,
            "each Stereo Spread crossfade block remains audible");
    require(maximum_transition_adjacent_step < 0.1F,
            "Stereo Spread crossfade sample steps stay bounded");
    require(tail_energy > 1.0e-10,
            "outgoing Stereo Spread delay/diffuser tail remains audible while draining");
    require(allocation_count.load(std::memory_order_relaxed) ==
                allocations_before_drain,
            "Stereo Spread graph switch and tail drain allocate nothing in callbacks");
    require(runtime.state() == RealtimeEffectGraphSwitcher::State::Retired &&
                runtime.reclaim_retired(),
            "spread tail graph retires and is reclaimed off callback");
}

PresetDocument make_nam_graph_document(const std::filesystem::path& model_path,
                                       std::string id, bool enabled) {
    PresetDocument result = document(std::move(id), {
        stage("stage.nam", "nam-amp", enabled,
              {Parameter{"model", ParameterType::asset,
                         std::string{"asset.capture"}},
               number("input_compensation_db", 0.0),
               number("tone_tilt_gain_db", 0.0),
               Parameter{"normalization_enabled", ParameterType::boolean, false},
               number("normalization_trim_db", 0.0),
               Parameter{"amp_eq_enabled", ParameterType::boolean, false}})});
    const auto inspection = tabletfx::nam::inspect_nam_file(model_path);
    result.assets.push_back(AssetRef{
        "asset.capture", AssetKind::nam_model, "A2.nam",
        inspection.file_sha256,
        AssetProvenance{"existing third-party test fixture",
                         "fixture terms remain external to this project",
                         "NeuralAmpModelerCore example_models/A2.nam"}});
    return result;
}

void test_preset_graph_applies_persisted_nam_quality_choice() {
    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto model_root = root /
        "third_party/NeuralAmpModelerCore/example_models";
    const auto model_path = model_root / "A2.nam";
    const auto guitar_path = root /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    const auto guitar = tabletfx::read_wav(guitar_path);

    auto full_document = make_nam_graph_document(
        model_path, "preset.nam-quality-full", true);
    auto lite_document = make_nam_graph_document(
        model_path, "preset.nam-quality-lite", true);
    auto& lite_stage = lite_document.stages.front();
    lite_stage.effect_version = 2U;
    lite_stage.parameters.push_back(
        choice("model_quality", "lite"));
    lite_stage.parameters.push_back(Parameter{
        "model_quality_sha256", ParameterType::string,
        lite_document.assets.front().sha256});
    std::string error;
    require(validate(full_document, error) && validate(lite_document, error),
            "NAM Full and identity-bound Lite stage documents validate");

    PresetGraphRuntime full_runtime;
    PresetGraphRuntime lite_runtime;
    require(full_runtime.configure(48000.0F, 2U, 128U, error) &&
                lite_runtime.configure(48000.0F, 2U, 128U, error) &&
                full_runtime.load_initial(full_document, {}, model_root, error) &&
                lite_runtime.load_initial(lite_document, {}, model_root, error),
            "native preset graph prepares both A2 quality choices before publication");

    constexpr std::size_t block_samples = 128U * 2U;
    std::array<float, block_samples> full_input{};
    std::array<float, block_samples> lite_input{};
    std::array<float, block_samples> full_output{};
    std::array<float, block_samples> lite_output{};
    bool finite_output = true;
    bool quality_output_differs = false;
    for (std::size_t block = 0U; block < 16U; ++block) {
        const auto source = guitar.interleaved.begin() +
            static_cast<std::ptrdiff_t>(block * block_samples);
        std::copy_n(source, block_samples, full_input.begin());
        lite_input = full_input;
        require(full_runtime.process(full_input, full_output) &&
                    lite_runtime.process(lite_input, lite_output),
                "NAM Full and Lite native graphs process prerecorded guitar");
        finite_output = finite_output &&
            std::all_of(lite_output.begin(), lite_output.end(),
                        [](float sample) { return std::isfinite(sample); });
        quality_output_differs = quality_output_differs ||
            full_output != lite_output;
    }
    require(finite_output && quality_output_differs,
            "saved Lite choice selects the reduced A2 model through graph construction");

    auto changed_identity = lite_document;
    changed_identity.stages.front().parameters.back().value =
        std::string(64U, '0');
    require(!validate(changed_identity, error) &&
                error.find("exact NAM AssetRef") != std::string::npos,
            "native graph rejects a Lite preference copied to a different model identity");
}

void test_per_nam_tone_tilt_scene_update_reuses_live_model() {
    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto model_path = root /
        "third_party/NeuralAmpModelerCore/example_models/A2.nam";
    const auto model_root = model_path.parent_path();
    const auto guitar_path = root /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    const auto guitar = tabletfx::read_wav(guitar_path);
    require(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                guitar.frames() >= 4096U,
            "per-NAM Tone Tilt test requires local prerecorded guitar DI");

    auto preset = make_nam_graph_document(
        model_path, "preset.per-nam-tone-tilt", true);
    Scene warm;
    warm.id = "scene.per-nam-tone-tilt-warm";
    warm.name = "Per-NAM warm";
    warm.overrides.push_back(SceneOverride{
        "stage.nam", true, {number("tone_tilt_gain_db", 6.0)}});
    preset.scenes.push_back(warm);

    std::string error;
    PresetGraphRuntime runtime;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(preset, {}, model_root, error),
            "base NAM graph loads with neutral per-NAM Tone Tilt");
    tabletfx::nam::NamAmpModel reference =
        tabletfx::nam::NamAmpModel::load_file(model_path);

    constexpr std::size_t block_samples = 256U;
    std::array<float, block_samples> target_input{};
    std::array<float, block_samples> reference_input{};
    std::array<float, block_samples> target_output{};
    std::size_t cursor = 48000U * 3U * 2U;
    const auto next_guitar_block = [&](std::array<float, block_samples>& block) {
        if (cursor + block_samples > guitar.interleaved.size()) cursor = 0U;
        std::copy_n(guitar.interleaved.data() + cursor, block_samples,
                    block.data());
        cursor += block_samples;
    };
    double neutral_difference_energy = 0.0;
    for (std::size_t block = 0U; block < 8U; ++block) {
        next_guitar_block(target_input);
        reference_input = target_input;
        require(runtime.process(target_input, target_output),
                "neutral NAM preset processes prerecorded guitar");
        reference.process(reference_input, 2U);
        for (std::size_t sample = 0U; sample < block_samples; ++sample) {
            const double difference = target_output[sample] - reference_input[sample];
            neutral_difference_energy += difference * difference;
        }
    }
    require(neutral_difference_energy < 1.0e-10,
            "neutral per-NAM Tone Tilt matches the unchanged NAM signal");

    const std::size_t memory_before = runtime.memory_bytes();
    require(runtime.request(preset, warm.id, GraphTailPolicy::cut(),
                            model_root, error),
            "per-NAM Tone Tilt scene is accepted");
    require(runtime.state() == RealtimeEffectGraphSwitcher::State::Idle &&
                runtime.pending_graph_memory_bytes() == 0U &&
                runtime.memory_bytes() == memory_before &&
                runtime.active_scene_id() == warm.id,
            "Tone Tilt scene updates the existing model without a second graph");

    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callback_ok = true;
    bool finite = true;
    bool every_block_audible = true;
    float previous_sample = 0.0F;
    bool has_previous = false;
    float largest_step = 0.0F;
    double tilted_difference_energy = 0.0;
    for (std::size_t block = 0U; block < 14U; ++block) {
        next_guitar_block(target_input);
        reference_input = target_input;
        callback_ok = runtime.process(target_input, target_output) && callback_ok;
        reference.process(reference_input, 2U);
        double block_energy = 0.0;
        for (std::size_t sample = 0U; sample < block_samples; ++sample) {
            finite = finite && std::isfinite(target_output[sample]);
            block_energy += static_cast<double>(target_output[sample]) *
                target_output[sample];
            const double difference = target_output[sample] - reference_input[sample];
            tilted_difference_energy += difference * difference;
            if (has_previous) {
                largest_step = std::max(largest_step,
                    std::abs(target_output[sample] - previous_sample));
            }
            previous_sample = target_output[sample];
            has_previous = true;
        }
        every_block_audible = every_block_audible && block_energy > 1.0e-10;
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok && finite && every_block_audible &&
                tilted_difference_energy > 1.0e-8 && largest_step < 0.5F,
            "per-NAM Tone Tilt ramps audibly without a silent or abrupt block");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "per-NAM Tone Tilt update and callback processing allocate nothing");
    require(runtime.memory_bytes() == memory_before &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Idle &&
                runtime.active_scene_id() == warm.id,
            "live Tone Tilt keeps prepared memory and graph identity stable");
}

void test_preset_graph_applies_interface_calibration_per_nam_model() {
    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto model_path = root /
        "third_party/NeuralAmpModelerCore/example_models/A2.nam";
    const auto model_root = model_path.parent_path();
    const auto guitar_path = root /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    const auto guitar = tabletfx::read_wav(guitar_path);

    auto calibrated_document = make_nam_graph_document(
        model_path, "preset.calibrated", true);
    auto compensated_document = calibrated_document;
    for (auto& parameter : compensated_document.stages.front().parameters) {
        if (parameter.id == "input_compensation_db") parameter.value = 6.0;
    }
    std::string error;
    require(validate(calibrated_document, error) &&
                validate(compensated_document, error),
            "both NAM calibration-equivalence presets are valid");

    PresetGraphRuntime calibrated;
    PresetGraphRuntime explicit_compensation;
    require(calibrated.configure(
                48000.0F, 2U, 128U, error, 20.76) &&
                explicit_compensation.configure(48000.0F, 2U, 128U, error),
            "NAM graph accepts a validated session calibration reference");
    require(calibrated.load_initial(calibrated_document, {}, model_root, error) &&
                explicit_compensation.load_initial(
                    compensated_document, {}, model_root, error),
            "calibrated and explicit-compensation NAM graphs prepare off callback");
    require(calibrated.active_graph_memory_bytes() ==
                explicit_compensation.active_graph_memory_bytes(),
            "interface calibration adds no graph processor or scratch memory");

    std::array<float, 256U> input{};
    std::array<float, 256U> calibrated_output{};
    std::array<float, 256U> explicit_output{};
    bool callback_ok = true;
    bool audible = true;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t block = 0U; block < 8U; ++block) {
        const std::size_t start = block * input.size();
        std::copy_n(guitar.interleaved.data() + start, input.size(), input.data());
        callback_ok = calibrated.process(input, calibrated_output) && callback_ok;
        callback_ok = explicit_compensation.process(input, explicit_output) &&
            callback_ok;
        audible = audible &&
            std::any_of(calibrated_output.begin(), calibrated_output.end(),
                        [](const float sample) { return std::abs(sample) > 1.0e-7F; });
        require(calibrated_output == explicit_output,
                "session calibration matches the equivalent per-model compensation");
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok && audible &&
                allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "calibrated NAM graph stays audible and allocation-free on prerecorded guitar");

    auto next_calibrated_document = make_nam_graph_document(
        model_path, "preset.calibrated.next", true);
    auto next_compensated_document = next_calibrated_document;
    for (auto& parameter : next_compensated_document.stages.front().parameters) {
        if (parameter.id == "input_compensation_db") parameter.value = 6.0;
    }
    require(calibrated.request(next_calibrated_document, {},
                               tabletfx::audio::GraphTailPolicy::cut(),
                               model_root, error) &&
                explicit_compensation.request(
                    next_compensated_document, {},
                    tabletfx::audio::GraphTailPolicy::cut(), model_root, error),
            "all replacement NAM presets inherit the resolved session calibration");
    double minimum_transition_energy = std::numeric_limits<double>::infinity();
    bool replacement_ok = true;
    for (std::size_t block = 0U; block < 2U; ++block) {
        const std::size_t start = 8U * input.size() + block * input.size();
        std::copy_n(guitar.interleaved.data() + start, input.size(), input.data());
        replacement_ok = calibrated.process(input, calibrated_output) && replacement_ok;
        replacement_ok = explicit_compensation.process(input, explicit_output) &&
            replacement_ok;
        require(calibrated_output == explicit_output,
                "replacement graph preserves interface calibration without preset edits");
        double transition_energy = 0.0;
        for (const float sample : calibrated_output) {
            transition_energy += static_cast<double>(sample) * sample;
        }
        minimum_transition_energy =
            std::min(minimum_transition_energy, transition_energy);
    }
    require(replacement_ok && minimum_transition_energy > 1.0e-8 &&
                calibrated.active_preset_id() == "preset.calibrated.next" &&
                explicit_compensation.active_preset_id() == "preset.calibrated.next" &&
                calibrated.reclaim_retired() &&
                explicit_compensation.reclaim_retired(),
            "calibrated preset replacement completes through the gapless graph handoff");

    PresetGraphRuntime invalid;
    require(!invalid.configure(48000.0F, 2U, 128U, error, 40.01) &&
                error.find("calibration") != std::string::npos,
            "preset runtime rejects an out-of-range interface reference");
}

void test_user_supplied_nam_stage_in_versioned_graph() {
    const std::filesystem::path root(TABLETFX_SOURCE_DIR);
    const auto model_root = root /
        "third_party/NeuralAmpModelerCore/example_models";
    const auto model_path = model_root / "A2.nam";
    const auto guitar_path = root /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    const auto guitar = tabletfx::read_wav(guitar_path);
    require(guitar.sample_rate == 48000U && guitar.channels == 2U &&
                guitar.frames() >= 1024U,
            "NAM graph integration requires local 48 kHz stereo guitar DI");

    std::string error;
    auto bypassed = make_nam_graph_document(model_path, "preset.nam-off", false);
    require(validate(bypassed, error),
            "NAM preset records model asset path, hash, and provenance");
    {
        PresetGraphRuntime runtime;
        require(runtime.configure(48000.0F, 2U, 128U, error),
                "NAM bypass graph configures for stereo 48 kHz callbacks");
        require(runtime.load_initial(bypassed, {}, error),
                "disabled NAM slot avoids file loading and works without an asset root");
        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        std::copy_n(guitar.interleaved.begin(), input.size(), input.begin());
        const std::size_t allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        count_allocations.store(true, std::memory_order_release);
        const bool callback_ok = runtime.process(input, output);
        count_allocations.store(false, std::memory_order_release);
        require(callback_ok && output == input,
                "disabled NAM stage defaults to exact dry bypass");
        require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
                "disabled NAM slot uses no callback allocation or inference work");
    }

    PresetGraphRuntime runtime;
    require(runtime.configure(48000.0F, 2U, 128U, error),
            "NAM graph runtime configures for the integration handoff");
    auto clean = document("preset.clean", {
        stage("stage.boost", "clean-boost", true,
              {number("gain_db", 0.0)})});
    require(runtime.load_initial(clean, {}, error),
            "neutral clean graph loads before user model preparation");

    auto active = make_nam_graph_document(model_path, "preset.nam-on", true);
    active.stages.front().parameters.push_back(
        number("amp_eq_bass_db", 3.0));
    active.stages.front().parameters.push_back(
        Parameter{"amp_eq_low_cut_enabled", ParameterType::boolean, true});
    active.stages.front().parameters.push_back(
        number("amp_eq_low_cut_hz", 80.0));
    for (auto& parameter : active.stages.front().parameters) {
        if (parameter.id == "normalization_enabled") parameter.value = true;
        if (parameter.id == "amp_eq_enabled") parameter.value = true;
    }
    require(validate(active, error),
            "NAM stage accepts model-attached normalization and EQ settings");
    require(runtime.request(active, {}, GraphTailPolicy::cut(), model_root, error),
            "NAM graph and model are prepared off callback and queued for handoff");
    const std::size_t overlap_bytes = runtime.memory_bytes();
    require(runtime.pending_graph_memory_bytes() > 0U &&
                overlap_bytes >= runtime.active_graph_memory_bytes() +
                                     runtime.pending_graph_memory_bytes(),
            "overlap memory counts both the active and prepared model graph");

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    bool callback_ok = true;
    bool finite_output = true;
    double output_energy = 0.0;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t block = 0U; block < 8U; ++block) {
        const std::size_t start = (block * input.size()) %
            (guitar.interleaved.size() - input.size());
        std::copy_n(guitar.interleaved.data() + start, input.size(), input.data());
        callback_ok = runtime.process(input, output) && callback_ok;
        for (const float sample : output) {
            finite_output = finite_output && std::isfinite(sample);
            output_energy += static_cast<double>(sample) * sample;
        }
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok && finite_output && output_energy > 1.0e-8,
            "NAM graph processes prerecorded guitar without a silent route");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "NAM graph handoff and processing allocate nothing in callbacks");
    require(runtime.active_preset_id() == "preset.nam-on" &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Retired,
            "NAM preset activates after the 256-frame graph crossfade");
    require(runtime.reclaim_retired(),
            "old graph is reclaimed off callback after the NAM handoff");

    clean.id = "preset.after-nam";
    require(runtime.request(clean, {}, GraphTailPolicy::drain(2048U, 128U), error),
            "NAM outgoing state accepts an explicit bounded zero-input drain");
    input.fill(0.0F);
    callback_ok = true;
    finite_output = true;
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t block = 0U; block < 20U &&
         runtime.state() != RealtimeEffectGraphSwitcher::State::Retired; ++block) {
        callback_ok = runtime.process(input, output) && callback_ok;
        for (const float sample : output) {
            finite_output = finite_output && std::isfinite(sample);
        }
    }
    count_allocations.store(false, std::memory_order_release);
    require(callback_ok && finite_output &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Retired,
            "NAM model drains zero input within the caller-selected bound");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "NAM bounded tail drain allocates nothing in callbacks");
    require(runtime.reclaim_retired(),
            "old NAM state is destroyed after the explicit drain completes");

    auto bad_hash = active;
    bad_hash.id = "preset.nam-bad-hash";
    bad_hash.assets.front().sha256 = std::string(64U, '0');
    require(!runtime.request(bad_hash, {}, GraphTailPolicy::cut(), model_root, error),
            "NAM graph rejects a mismatch against the exact-file asset digest");
    require(runtime.active_preset_id() == "preset.after-nam" &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Idle,
            "bad NAM asset does not mutate active preset playback");

    auto nine_slots = maximum_graph_test::make_nine_nam_slot_document(
        "preset.tonegrid-thirteen-slots", model_path);
    require(nine_slots.stages.size() == 13U &&
                validate(nine_slots, error),
            "the 13-stage graph validates nine NAM slots and four pedal slots");
    require(runtime.request(nine_slots, {}, GraphTailPolicy::cut(),
                            model_root, error),
            "nine user-supplied NAM slots prepare one active model off callback");
    const std::size_t nam_slot_overlap_bytes = runtime.memory_bytes();
    const std::size_t nam_slot_pending_bytes =
        runtime.pending_graph_memory_bytes();
    require(nam_slot_pending_bytes > 0U &&
                nam_slot_overlap_bytes >= runtime.active_graph_memory_bytes() +
                                              nam_slot_pending_bytes,
            "one model graph is prepared beside the outgoing graph");
    double nam_slot_minimum_block_energy =
        std::numeric_limits<double>::infinity();
    bool nam_slot_transition_finite = true;
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t block = 0U; block < 8U; ++block) {
        const std::size_t start = block * input.size() %
            (guitar.interleaved.size() - input.size());
        std::copy_n(guitar.interleaved.data() + start, input.size(), input.data());
        require(runtime.process(input, output),
                "13-stage NAM-slot handoff processes the existing guitar input");
        double block_energy = 0.0;
        for (const float sample : output) {
            nam_slot_transition_finite =
                nam_slot_transition_finite && std::isfinite(sample);
            block_energy += static_cast<double>(sample) * sample;
        }
        nam_slot_minimum_block_energy = std::min(
            nam_slot_minimum_block_energy, block_energy);
    }
    count_allocations.store(false, std::memory_order_release);
    require(nam_slot_transition_finite && nam_slot_minimum_block_energy > 1.0e-12 &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Retired,
            "nine-slot NAM graph switches without a silent or non-finite block");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "nine-slot NAM graph handoff allocates nothing in callbacks");
    require(runtime.reclaim_retired(),
            "outgoing single-model graph is reclaimed off callback");

    for (std::size_t slot = 2U; slot <= 9U; ++slot) {
        const std::string scene_id = "scene.nam.slot." + std::to_string(slot);
        require(runtime.request(nine_slots, scene_id, GraphTailPolicy::cut(),
                                model_root, error),
                "a scene can prepare any one of the nine model slots");
        bool transition_finite = true;
        double minimum_block_energy = std::numeric_limits<double>::infinity();
        count_allocations.store(true, std::memory_order_release);
        for (std::size_t block = 0U; block < 2U; ++block) {
            const std::size_t start = block * input.size() %
                (guitar.interleaved.size() - input.size());
            std::copy_n(guitar.interleaved.data() + start, input.size(), input.data());
            require(runtime.process(input, output),
                    "NAM model-slot scene transition processes guitar audio");
            double block_energy = 0.0;
            for (const float sample : output) {
                transition_finite = transition_finite && std::isfinite(sample);
                block_energy += static_cast<double>(sample) * sample;
            }
            minimum_block_energy = std::min(minimum_block_energy, block_energy);
        }
        count_allocations.store(false, std::memory_order_release);
        require(transition_finite && minimum_block_energy > 1.0e-12 &&
                    runtime.state() == RealtimeEffectGraphSwitcher::State::Retired &&
                    runtime.active_scene_id() == scene_id,
                "256-frame NAM-slot scene transition is audible and gapless");
        require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
                "NAM-slot scene transition allocates nothing in callbacks");
        require(runtime.reclaim_retired(),
                "outgoing NAM slot is reclaimed off callback after its transition");
    }

    auto multiple_enabled = nine_slots;
    Scene two_nam_slots;
    two_nam_slots.id = "scene.two-nam-slots";
    two_nam_slots.name = "Two active NAM models";
    two_nam_slots.overrides.push_back(
        SceneOverride{"stage.nam.slot.9", true, {}});
    multiple_enabled.scenes.push_back(two_nam_slots);
    require(runtime.request(multiple_enabled, two_nam_slots.id,
                            GraphTailPolicy::cut(), model_root, error),
            "a scene can prepare two independent active NAM pedal positions");
    const std::size_t two_nam_pending_bytes =
        runtime.pending_graph_memory_bytes();
    require(two_nam_pending_bytes > nam_slot_pending_bytes,
            "two active NAM positions account for both model runtimes");
    bool two_nam_transition_finite = true;
    double two_nam_minimum_block_energy =
        std::numeric_limits<double>::infinity();
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t block = 0U; block < 8U; ++block) {
        const std::size_t start = block * input.size() %
            (guitar.interleaved.size() - input.size());
        std::copy_n(guitar.interleaved.data() + start, input.size(), input.data());
        require(runtime.process(input, output),
                "two active NAM positions process through the shared Float32 graph");
        double block_energy = 0.0;
        for (const float sample : output) {
            two_nam_transition_finite =
                two_nam_transition_finite && std::isfinite(sample);
            block_energy += static_cast<double>(sample) * sample;
        }
        two_nam_minimum_block_energy = std::min(
            two_nam_minimum_block_energy, block_energy);
    }
    count_allocations.store(false, std::memory_order_release);
    require(two_nam_transition_finite && two_nam_minimum_block_energy > 1.0e-12 &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Retired &&
                runtime.active_scene_id() == two_nam_slots.id,
            "two active NAM positions switch in without a silent or non-finite block");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "two active NAM processing and handoff allocate nothing in callbacks");
    require(runtime.reclaim_retired(),
            "outgoing NAM graph is reclaimed off callback after the two-model handoff");

    Scene four_nam_slots;
    four_nam_slots.id = "scene.four-nam-slots";
    four_nam_slots.name = "Four active NAM models";
    four_nam_slots.overrides.push_back(
        SceneOverride{"stage.nam.slot.2", true, {}});
    four_nam_slots.overrides.push_back(
        SceneOverride{"stage.nam.slot.3", true, {}});
    four_nam_slots.overrides.push_back(
        SceneOverride{"stage.nam.slot.9", true, {}});
    multiple_enabled.scenes.push_back(four_nam_slots);
    require(runtime.request(multiple_enabled, four_nam_slots.id,
                            GraphTailPolicy::cut(), model_root, error),
            "a scene can prepare four independent active NAM pedal positions");
    require(runtime.pending_graph_memory_bytes() > two_nam_pending_bytes,
            "four active NAM positions account for four model runtimes");
    bool four_nam_transition_finite = true;
    double four_nam_minimum_block_energy =
        std::numeric_limits<double>::infinity();
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t block = 0U; block < 8U; ++block) {
        const std::size_t start = block * input.size() %
            (guitar.interleaved.size() - input.size());
        std::copy_n(guitar.interleaved.data() + start, input.size(), input.data());
        require(runtime.process(input, output),
                "four active NAM positions process through the shared Float32 graph");
        double block_energy = 0.0;
        for (const float sample : output) {
            four_nam_transition_finite =
                four_nam_transition_finite && std::isfinite(sample);
            block_energy += static_cast<double>(sample) * sample;
        }
        four_nam_minimum_block_energy = std::min(
            four_nam_minimum_block_energy, block_energy);
    }
    count_allocations.store(false, std::memory_order_release);
    require(four_nam_transition_finite && four_nam_minimum_block_energy > 1.0e-12 &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Retired &&
                runtime.active_scene_id() == four_nam_slots.id,
            "four active NAM positions switch without a silent or non-finite block");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "four active NAM processing and handoff allocate nothing in callbacks");
    require(runtime.reclaim_retired(),
            "outgoing NAM graph is reclaimed off callback after the four-model handoff");

    Scene five_nam_slots;
    five_nam_slots.id = "scene.five-nam-slots";
    five_nam_slots.name = "Five active NAM models";
    five_nam_slots.overrides = four_nam_slots.overrides;
    five_nam_slots.overrides.push_back(
        SceneOverride{"stage.nam.slot.4", true, {}});
    multiple_enabled.scenes.push_back(five_nam_slots);
    require(!runtime.request(multiple_enabled, five_nam_slots.id,
                             GraphTailPolicy::cut(), model_root, error),
            "a scene rejects more active NAM engines than its measured safe limit");
    require(runtime.active_preset_id() == nine_slots.id &&
                runtime.active_scene_id() == four_nam_slots.id &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Idle,
            "an over-limit NAM scene leaves four-model playback unchanged");

    auto ten_slots = nine_slots;
    ten_slots.id = "preset.ten-nam-slots";
    ten_slots.stages.pop_back();
    ten_slots.stages.push_back(stage(
        "stage.nam.slot.10", "nam-amp", false,
        {Parameter{"model", ParameterType::asset,
                   std::string{"asset.capture"}},
         number("tone_tilt_gain_db", 0.0)}));
    require(ten_slots.stages.size() == 13U && validate(ten_slots, error),
            "a 13-stage document can carry a negative ten-model-slot fixture");
    require(!runtime.request(ten_slots, {}, GraphTailPolicy::cut(),
                             model_root, error),
            "the preset graph rejects more than nine NAM slots");
    require(runtime.active_preset_id() == nine_slots.id &&
                runtime.active_scene_id() == four_nam_slots.id &&
                runtime.state() == RealtimeEffectGraphSwitcher::State::Idle,
            "an invalid NAM-slot graph leaves four-model playback unchanged");
}

void test_global_input_output_gain_is_smoothed_bounded_and_gapless() {
    PresetGraphRuntime unconfigured;
    require(!unconfigured.set_input_gain_db(0.0F) &&
                !unconfigured.set_output_gain_db(0.0F),
            "global level targets reject writes before runtime configuration");

    PresetGraphRuntime runtime;
    std::string error;
    const auto preset = document("preset.global-gain", {
        stage("stage.global-gain.effect", "clean-boost", true,
              {number("gain_db", 0.0)})});
    require(runtime.configure(48000.0F, 2U, 128U, error),
            "global-gain graph configures");
    require(runtime.load_initial(preset, {}, error),
            "global-gain graph loads before playback");
    require(runtime.input_gain_db() == 0.0F &&
                runtime.output_gain_db() == 0.0F,
            "global input/output gain defaults to unity");

    const std::size_t prepared_memory = runtime.memory_bytes();
    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    input.fill(0.1F);
    require(runtime.process(input, output),
            "unity global levels process the shared Float32 graph");
    require(output == input,
            "unity global input/output levels preserve neutral samples exactly");

    require(runtime.set_input_gain_db(-6.0F),
            "global input trim accepts a finite dB level");
    for (std::size_t block = 0U; block < 4U; ++block) {
        require(runtime.process(input, output),
                "smoothed input trim processes a normal block");
    }
    const float minus_six_db = std::pow(10.0F, -6.0F / 20.0F);
    require(std::abs(output.back() - 0.1F * minus_six_db) < 2.0e-6F,
            "input trim settles to its requested dB gain");

    require(runtime.set_input_gain_db(0.0F) &&
                runtime.set_output_gain_db(6.0F),
            "global input and output levels can be retargeted independently");
    float previous = output.back();
    float largest_step = 0.0F;
    for (std::size_t block = 0U; block < 4U; ++block) {
        require(runtime.process(input, output),
                "global input/output ramp processes a normal block");
        for (const float sample : output) {
            largest_step = std::max(largest_step, std::abs(sample - previous));
            previous = sample;
        }
    }
    const float plus_six_db = std::pow(10.0F, 6.0F / 20.0F);
    require(std::abs(output.back() - 0.1F * plus_six_db) < 2.0e-6F,
            "output level settles to its requested dB gain");
    require(largest_step < 0.002F,
            "retargeted global levels ramp without a click-sized jump");
    require(runtime.memory_bytes() == prepared_memory,
            "global level changes use no additional sample workspace");

    require(runtime.set_input_gain_db(100.0F) &&
                std::abs(runtime.input_gain_db() - 12.0F) < 1.0e-3F &&
                runtime.set_output_gain_db(-100.0F) &&
                std::abs(runtime.output_gain_db() + 24.0F) < 1.0e-3F,
            "global levels clamp to the shared host range");
    require(!runtime.set_input_gain_db(
                std::numeric_limits<float>::quiet_NaN()) &&
                std::abs(runtime.input_gain_db() - 12.0F) < 1.0e-3F,
            "non-finite global gain is rejected without changing the target");

    std::array<float, 257U> overlap{};
    overlap.fill(0.1F);
    const auto before_overlap = overlap;
    require(!runtime.process(std::span<const float>(overlap.data(), 256U),
                             std::span<float>(overlap.data() + 1U, 256U)) &&
                overlap == before_overlap,
            "gain processing rejects partial input/output overlap before mutation");

    require(runtime.set_input_gain_db(0.0F) &&
                runtime.set_output_gain_db(6.0F),
            "global levels can return to a live playback target");
    for (std::size_t block = 0U; block < 4U; ++block) {
        require(runtime.process(input, output),
                "global level ramp settles before the graph handoff");
    }
    auto next = preset;
    next.id = "preset.global-gain.next";
    Scene scene;
    scene.id = "scene.global-gain.next";
    scene.name = "Next scene";
    scene.overrides.push_back(SceneOverride{
        "stage.global-gain.effect", false, {}});
    next.scenes.push_back(scene);
    require(runtime.request(next, scene.id, GraphTailPolicy::cut(), error),
            "a replacement scene prepares while global levels are active");
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool audible = true;
    for (std::size_t block = 0U; block < 2U; ++block) {
        audible = runtime.process(input, output) && audible;
        for (const float sample : output) {
            audible = audible && std::isfinite(sample) && sample > 0.15F;
        }
    }
    count_allocations.store(false, std::memory_order_release);
    require(audible && runtime.state() == RealtimeEffectGraphSwitcher::State::Retired,
            "global levels remain audible through the effect-off graph crossfade");
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "global level and scene callbacks allocate no memory");
    require(std::abs(runtime.output_gain_db() - 6.0F) < 1.0e-3F &&
                runtime.reclaim_retired(),
            "global output level survives preset-scene graph replacement");
}

void test_global_input_gate_and_peak_holds_are_gapless() {
    PresetGraphRuntime unconfigured;
    require(!unconfigured.set_input_gate_enabled(true) &&
                !unconfigured.set_input_gate_threshold_db(-62.0F),
            "global input gate controls reject writes before configuration");

    PresetGraphRuntime runtime;
    std::string error;
    const auto preset = document("preset.global-input-stage", {});
    require(runtime.configure(48000.0F, 2U, 128U, error),
            "global input-stage graph configures");
    require(runtime.load_initial(preset, {}, error),
            "global input-stage graph loads before playback");
    require(!runtime.input_gate_enabled() &&
                std::abs(runtime.input_gate_threshold_db() + 62.0F) < 1.0e-4F,
            "global input gate defaults off at the documented threshold");

    const std::size_t prepared_memory = runtime.memory_bytes();
    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    input.fill(0.25F);
    require(runtime.process(input, output),
            "global peak hold processes the shared Float32 graph");
    input.fill(0.125F);
    require(runtime.process(input, output),
            "global peak hold tracks consecutive lower-level callbacks");
    require(std::abs(runtime.take_input_peak() - 0.25F) < 1.0e-6F &&
                std::abs(runtime.take_output_peak() - 0.25F) < 1.0e-6F,
            "input and final-output peaks are held until consumed");
    require(std::abs(runtime.output_correlation() - 1.0F) < 1.0e-6F,
            "final shared-Float32 output meter reports dual-mono correlation");
    require(runtime.take_input_peak() == 0.0F &&
                runtime.take_output_peak() == 0.0F,
            "taking a global peak clears only its held value");

    require(runtime.set_input_gate_threshold_db(-40.0F) &&
                runtime.input_gate_threshold_db() == -40.0F &&
                runtime.set_input_gate_threshold_db(-100.0F) &&
                runtime.input_gate_threshold_db() == -80.0F &&
                runtime.set_input_gate_threshold_db(0.0F) &&
                runtime.input_gate_threshold_db() == -20.0F &&
                !runtime.set_input_gate_threshold_db(
                    std::numeric_limits<float>::quiet_NaN()) &&
                runtime.input_gate_threshold_db() == -20.0F,
            "global input-gate threshold is bounded and rejects non-finite values");
    require(runtime.set_input_gate_threshold_db(-40.0F) &&
                runtime.set_input_gate_enabled(true),
            "global input gate accepts a live threshold and enable change");
    input.fill(0.0005F);
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    bool callbacks_ok = true;
    for (std::size_t block = 0U; block < 150U; ++block) {
        callbacks_ok = runtime.process(input, output) && callbacks_ok;
    }
    count_allocations.store(false, std::memory_order_release);
    require(callbacks_ok &&
                allocation_count.load(std::memory_order_relaxed) ==
                    allocations_before,
            "global input-gate processing succeeds without callback allocations");
    require(std::abs(output.back()) < 1.0e-5F,
            "below-threshold input fades to the configured closed gate state");
    require(std::abs(runtime.take_input_peak() - 0.0005F) < 1.0e-6F,
            "input peak is measured after trim and before gate attenuation");

    input.fill(0.5F);
    for (std::size_t block = 0U; block < 8U; ++block) {
        require(runtime.process(input, output),
                "above-threshold input opens the global gate smoothly");
    }
    require(output.back() > 0.49F,
            "open gate preserves above-threshold input after its attack ramp");
    const float held_output_peak = runtime.take_output_peak();
    require(std::abs(held_output_peak - 0.5F) < 2.0e-5F,
            "output peak sees the post-gate signal");
    require(runtime.memory_bytes() == prepared_memory,
            "global gate and peak updates use no sample workspace");

    auto next = preset;
    next.id = "preset.global-input-stage.next";
    require(runtime.request(next, {}, GraphTailPolicy::cut(), error),
            "replacement graph prepares with global input-stage settings active");
    bool audible = true;
    for (std::size_t block = 0U; block < 2U; ++block) {
        audible = runtime.process(input, output) && audible;
        for (const float sample : output) {
            audible = audible && std::isfinite(sample) && sample > 0.49F;
        }
    }
    require(audible && runtime.input_gate_enabled() && runtime.reclaim_retired(),
            "global gate settings survive an audible preset graph replacement");
}

void test_poly_pitch_preset_stage_builds_in_native_graph() {
    const auto pitch = stage("stage.poly-pitch", "poly-pitch", true, {
        number("mode", 0.0), number("pitch_semitones", 0.0),
        number("expression_target_semitones", 12.0),
        number("expression_position_percent", 0.0), number("mix", 1.0),
        number("level_db", 0.0), number("global_mix_enabled", 0.0),
        number("global_mix_offset_pp", 0.0),
        number("pre_drop_pitch_semitones", 0.0),
        number("pre_drop_mix", 1.0),
    });
    const auto preset = document("preset.poly-pitch", {pitch});
    std::string error;
    require(validate(preset, error),
            "Poly Pitch preset controls validate: " + error);
    PresetGraphRuntime runtime;
    require(runtime.configure(48000.0F, 2U, 128U, error) &&
                runtime.load_initial(preset, {}, error),
            "Poly Pitch creates in the native preset graph: " + error);
    require(runtime.active_graph_memory_bytes() > 0U,
            "Poly Pitch preset graph reports allocated shifter state");
}

} // namespace

void* operator new(std::size_t size) {
    if (count_allocations.load(std::memory_order_acquire)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}
void* operator new[](std::size_t size) { return ::operator new(size); }
void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_scene_mapping_and_gapless_switch();
        test_clean_boost_controller_assignment_loads();
        test_grunt_boost_controller_assignment_maps_inverted_range();
        test_grunt_boost_scene_mapping_and_gapless_handoff();
        test_grunt_boost_validation_preserves_active_graph();
        test_grunt_boost_memory_and_neutral_default();
        test_reordered_graph_handoff_is_gapless();
        test_inserted_stage_handoff_is_gapless_and_allocation_free();
        test_removed_stage_handoff_is_gapless_and_allocation_free();
        test_maximum_capacity_guitar_preset_and_effect_switches_are_gapless();
        test_delay_tail_and_bounded_memory();
        test_stereo_wet_width_is_versioned_and_applied_by_saved_graph();
        test_dattorro_scene_choice_memory_and_validation();
        test_host_tail_budget_matches_runtime_float_values();
        test_dattorro_gapless_tail_aware_graph_switch();
        test_envelope_wah_named_voice_scene_switch_on_prerecorded_guitar();
        test_studio_compressor_preset_scene_switch_on_prerecorded_guitar();
        test_mbc_mix_and_peak_maximize_saved_preset_and_gapless_switch();
        test_mbc_v2_full_state_matches_processor_parameters();
        test_guitar_graphic_eq_stage_round_trip_and_gapless_switch();
        test_tone_tilt_preset_stage_round_trip_and_gapless_switch();
        test_three_band_drive_preset_stage_round_trip_and_gapless_switch();
        test_three_band_drive_custom_fir_loads_from_preset_and_scene();
        test_bass_attack_softener_saved_scene_switch_is_gapless();
        test_poly_pitch_preset_scenes_restore_without_silent_blocks();
        test_multi_delay_preset();
        test_shuffle_preset();
        test_phrase_preset();
        test_drive_presets();
        test_poly_pitch_preset_stage_builds_in_native_graph();
        test_pick_burst_saved_scene_switch_is_gapless();
        test_mono_guitar_synth_preset_scene_round_trip_and_gapless_switch();
        test_unsupported_graph_leaves_active_graph_unchanged();
        test_workspace_and_channel_limits();
        test_output_dsp_normalized_controls_and_off_callback_state();
        test_output_dsp_scene_handoff_is_gapless_and_drains_delay();
        test_output_spread_tail_has_a_bounded_drain_budget();
        test_preset_graph_applies_interface_calibration_per_nam_model();
        test_per_nam_tone_tilt_scene_update_reuses_live_model();
        test_preset_graph_applies_persisted_nam_quality_choice();
        test_user_supplied_nam_stage_in_versioned_graph();
        test_global_input_output_gain_is_smoothed_bounded_and_gapless();
        test_global_input_gate_and_peak_holds_are_gapless();
    } catch (const std::exception& error) {
        count_allocations.store(false, std::memory_order_release);
        std::cerr << error.what() << '\n';
        return 1;
    }
    std::cout << "Preset graph runtime tests passed\n";
    return 0;
}
