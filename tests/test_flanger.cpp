#include "tabletfx/effects/flanger.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <new>
#include <span>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

std::atomic<std::size_t> allocation_count{0};

void require(bool condition, const std::string& message) {
    if (!condition) throw std::runtime_error(message);
}

tabletfx::FlangerParameters filter_mode_parameters() {
    tabletfx::FlangerParameters parameters;
    parameters.mode = tabletfx::FlangerMode::Filter;
    parameters.rate_hz = 0.05F;
    parameters.tempo_sync = true;
    parameters.tempo_bpm = 300.0F;
    parameters.tap_division = tabletfx::DelayDivision::whole;
    parameters.base_delay_ms = 10.0F;
    parameters.depth_ms = 4.5F;
    parameters.feedback = 0.9F;
    parameters.feedback_polarity = tabletfx::FlangerFeedbackPolarity::Negative;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;
    parameters.color = 0.0F;
    return parameters;
}

void test_defaults_bounds_and_memory() {
    tabletfx::Flanger flanger;
    const auto defaults = flanger.parameters();
    require(flanger.id() == "flanger", "flanger stable ID changed");
    require(defaults.mode == tabletfx::FlangerMode::Flanger &&
                defaults.color == 0.35F,
            "default Flanger mode or project Color default changed");
    require(defaults.rate_hz == 0.25F && defaults.base_delay_ms == 2.0F &&
                defaults.depth_ms == 1.0F && defaults.feedback == 0.35F &&
                defaults.feedback_polarity == tabletfx::FlangerFeedbackPolarity::Positive &&
                defaults.mix == 0.35F &&
                !defaults.global_mix_enabled && defaults.global_mix_offset == 0.0F &&
                defaults.right_channel_phase_degrees == 180.0F &&
                defaults.smoothing_ms == 10.0F &&
                defaults.auto_depth == tabletfx::FlangerAutoDepth::Off &&
                defaults.lfo_quantize_steps == 0U &&
                defaults.lfo_high_cut_hz == 50.0F &&
                defaults.lfo_waveform == tabletfx::FlangerLfoWaveform::Sine &&
                flanger.effective_depth_ms() == defaults.depth_ms,
            "sane flanger defaults changed");
    require(flanger.memory_bytes() == sizeof(flanger) + 1156U * sizeof(float),
            "stereo flanger storage estimate is inaccurate at 48 kHz");

    tabletfx::FlangerParameters parameters;
    parameters.rate_hz = 100.0F;
    parameters.base_delay_ms = 10.0F;
    parameters.depth_ms = 10.0F;
    parameters.feedback = 2.0F;
    parameters.feedback_polarity = static_cast<tabletfx::FlangerFeedbackPolarity>(99);
    parameters.mix = -1.0F;
    parameters.right_channel_phase_degrees = 720.0F;
    parameters.smoothing_ms = 2000.0F;
    parameters.color = 3.0F;
    parameters.global_mix_enabled = true;
    parameters.global_mix_offset = 2.0F;
    parameters.auto_depth = tabletfx::FlangerAutoDepth::High;
    parameters.lfo_quantize_steps = 17U;
    parameters.lfo_high_cut_hz = 0.5F;
    parameters.lfo_waveform = static_cast<tabletfx::FlangerLfoWaveform>(99);
    flanger.set_parameters(parameters);
    const auto bounds = flanger.parameters();
    require(bounds.rate_hz == 8.0F && bounds.base_delay_ms == 10.0F &&
                bounds.depth_ms == 2.0F && bounds.feedback == 0.9F &&
                bounds.feedback_polarity == tabletfx::FlangerFeedbackPolarity::Positive &&
                bounds.mix == 0.0F &&
                bounds.right_channel_phase_degrees == 360.0F &&
                bounds.smoothing_ms == 1000.0F && bounds.color == 0.9F &&
                bounds.global_mix_enabled && bounds.global_mix_offset == 0.5F &&
                bounds.auto_depth == tabletfx::FlangerAutoDepth::High &&
                bounds.lfo_quantize_steps == 16U &&
                bounds.lfo_high_cut_hz == 1.0F &&
                bounds.lfo_waveform == tabletfx::FlangerLfoWaveform::Sine &&
                flanger.effective_mix() == 0.5F,
            "flanger bounds or invalid polarity fallback changed");

    tabletfx::FlangerParameters output_rate_parameters;
    output_rate_parameters.rate_hz = 9.5F;
    tabletfx::Flanger output_rate(48000.0F, 2, output_rate_parameters, true);
    require(output_rate.parameters().rate_hz == 9.5F,
            "explicit output flanger rate range was not retained");

    parameters.lfo_high_cut_hz = 75.0F;
    flanger.set_parameters(parameters);
    require(flanger.parameters().lfo_high_cut_hz == 50.0F,
            "Flanger LFO High Cut above 50 Hz must clamp to the unfiltered endpoint");

    parameters.lfo_quantize_steps = 1U;
    flanger.set_parameters(parameters);
    require(flanger.parameters().lfo_quantize_steps == 0U,
            "one-step LFO quantize must normalize to Off");

    parameters = {};
    parameters.rate_hz = std::numeric_limits<float>::quiet_NaN();
    parameters.base_delay_ms = std::numeric_limits<float>::infinity();
    parameters.depth_ms = std::numeric_limits<float>::quiet_NaN();
    parameters.feedback = std::numeric_limits<float>::infinity();
    parameters.mix = std::numeric_limits<float>::quiet_NaN();
    parameters.right_channel_phase_degrees =
        std::numeric_limits<float>::quiet_NaN();
    parameters.smoothing_ms = std::numeric_limits<float>::quiet_NaN();
    parameters.color = std::numeric_limits<float>::quiet_NaN();
    parameters.global_mix_offset = std::numeric_limits<float>::quiet_NaN();
    parameters.auto_depth = static_cast<tabletfx::FlangerAutoDepth>(99);
    parameters.mode = static_cast<tabletfx::FlangerMode>(99);
    parameters.lfo_high_cut_hz = std::numeric_limits<float>::quiet_NaN();
    flanger.set_parameters(parameters);
    const auto finite = flanger.parameters();
    require(finite.rate_hz == 0.25F && finite.base_delay_ms == 2.0F &&
                finite.depth_ms == 1.0F && finite.feedback == 0.35F &&
                finite.mix == 0.35F &&
                finite.right_channel_phase_degrees == 180.0F &&
                finite.smoothing_ms == 10.0F &&
                finite.mode == tabletfx::FlangerMode::Flanger &&
                finite.color == 0.35F && finite.global_mix_offset == 0.0F &&
                !finite.global_mix_enabled &&
                finite.auto_depth == tabletfx::FlangerAutoDepth::Off &&
                finite.lfo_high_cut_hz == 50.0F,
            "non-finite flanger parameters did not use safe defaults");
}

void test_square_lfo_is_opt_in_smoothed_and_stereo_aware() {
    tabletfx::FlangerParameters parameters;
    parameters.rate_hz = 4.0F;
    parameters.base_delay_ms = 3.0F;
    parameters.depth_ms = 1.2F;
    parameters.feedback = 0.0F;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;

    constexpr std::size_t frames = 48000U;
    constexpr std::uint16_t channels = 2U;
    std::vector<float> source(frames * channels);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float phase = static_cast<float>(frame) *
            2.0F * 3.14159265358979323846F * 110.0F / 48000.0F;
        const float sample = 0.24F * std::sin(phase) +
                             0.08F * std::sin(phase * 2.0F);
        source[frame * channels] = sample;
        source[frame * channels + 1U] = sample;
    }

    const auto render = [&](tabletfx::FlangerLfoWaveform waveform,
                            float high_cut_hz,
                            float right_phase_degrees = 180.0F) {
        auto selected = parameters;
        selected.lfo_waveform = waveform;
        selected.lfo_high_cut_hz = high_cut_hz;
        selected.right_channel_phase_degrees = right_phase_degrees;
        tabletfx::Flanger flanger(48000.0F, channels, selected);
        auto output = source;
        const std::size_t allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        flanger.process(output, channels);
        const bool no_process_allocations =
            allocation_count.load(std::memory_order_relaxed) == allocations_before;
        require(no_process_allocations,
                "Square LFO Flanger processing must not allocate");
        require(std::all_of(output.begin(), output.end(),
                            [](float sample) { return std::isfinite(sample); }),
                "Square LFO Flanger output must remain finite");
        return output;
    };

    const auto default_sine = render(tabletfx::FlangerLfoWaveform::Sine, 50.0F);
    const auto explicit_sine = render(tabletfx::FlangerLfoWaveform::Sine, 50.0F);
    require(default_sine == explicit_sine,
            "explicit Sine must preserve the Flanger's existing default output");

    const auto square_unfiltered = render(tabletfx::FlangerLfoWaveform::Square,
                                          50.0F);
    const auto square_damped = render(tabletfx::FlangerLfoWaveform::Square, 2.0F);
    const auto sine_vs_square = [&](const std::vector<float>& left,
                                    const std::vector<float>& right) {
        double squared_difference = 0.0;
        for (std::size_t sample = 0U; sample < left.size(); ++sample) {
            const double difference = static_cast<double>(left[sample]) -
                                      static_cast<double>(right[sample]);
            squared_difference += difference * difference;
        }
        return std::sqrt(squared_difference /
                         static_cast<double>(left.size()));
    };
    require(sine_vs_square(default_sine, square_unfiltered) > 1.0e-4,
            "opt-in Square LFO must change the guitar-like stereo output");
    require(sine_vs_square(square_unfiltered, square_damped) > 1.0e-5,
            "lower LFO High Cut must smooth the Square LFO's modulation edges");

    const auto square_mono_phase = render(tabletfx::FlangerLfoWaveform::Square,
                                          2.0F, 0.0F);
    const auto square_stereo_phase = render(tabletfx::FlangerLfoWaveform::Square,
                                            2.0F, 180.0F);
    require(sine_vs_square(square_mono_phase, square_stereo_phase) > 1.0e-5,
            "Square LFO must retain the configured stereo phase offset");
}

void test_saw_lfo_variants_are_opt_in_smoothed_quantized_and_phase_continuous() {
    using tabletfx::Flanger;
    using tabletfx::FlangerLfoWaveform;
    using tabletfx::FlangerParameters;

    FlangerParameters parameters;
    parameters.rate_hz = 4.0F;
    parameters.base_delay_ms = 3.0F;
    parameters.depth_ms = 1.2F;
    parameters.feedback = 0.0F;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;

    constexpr std::size_t frames = 48000U;
    constexpr std::uint16_t channels = 2U;
    std::vector<float> source(frames * channels);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float phase = static_cast<float>(frame) *
            2.0F * 3.14159265358979323846F * 110.0F / 48000.0F;
        const float sample = 0.24F * std::sin(phase) +
                             0.08F * std::sin(phase * 2.0F);
        source[frame * channels] = sample;
        source[frame * channels + 1U] = sample;
    }

    const auto render = [&](FlangerLfoWaveform waveform, float high_cut_hz,
                            std::uint8_t quantize_steps = 0U,
                            float right_phase_degrees = 180.0F) {
        auto selected = parameters;
        selected.lfo_waveform = waveform;
        selected.lfo_high_cut_hz = high_cut_hz;
        selected.lfo_quantize_steps = quantize_steps;
        selected.right_channel_phase_degrees = right_phase_degrees;
        Flanger flanger(48000.0F, channels, selected);
        auto output = source;
        const std::size_t before = allocation_count.load(std::memory_order_relaxed);
        flanger.process(output, channels);
        const std::size_t after = allocation_count.load(std::memory_order_relaxed);
        require(after == before,
                "Saw LFO processing must not allocate");
        require(std::all_of(output.begin(), output.end(),
                            [](float sample) { return std::isfinite(sample); }),
                "Saw LFO output must remain finite");
        return output;
    };
    const auto rms_difference = [](const std::vector<float>& left,
                                   const std::vector<float>& right) {
        double squared = 0.0;
        for (std::size_t sample = 0U; sample < left.size(); ++sample) {
            const double difference = static_cast<double>(left[sample]) -
                                      static_cast<double>(right[sample]);
            squared += difference * difference;
        }
        return std::sqrt(squared / static_cast<double>(left.size()));
    };

    const auto sine = render(FlangerLfoWaveform::Sine, 50.0F);
    const auto saw_up = render(FlangerLfoWaveform::SawUp, 50.0F);
    const auto saw_up_damped = render(FlangerLfoWaveform::SawUp, 2.0F);
    const auto saw_down = render(FlangerLfoWaveform::SawDown, 2.0F);
    const auto saw_up_quantized = render(FlangerLfoWaveform::SawUp, 2.0F, 8U);
    require(rms_difference(sine, saw_up) > 1.0e-4,
            "Saw Up must be an opt-in change from the default Sine");
    require(rms_difference(saw_up, saw_up_damped) > 1.0e-5,
            "LFO High Cut must smooth the Saw Up wrap discontinuity");
    require(rms_difference(saw_up_damped, saw_down) > 1.0e-5,
            "Saw Up and Saw Down must ramp in opposite directions");
    require(rms_difference(saw_up_damped, saw_up_quantized) > 1.0e-5,
            "Saw phase-bin Quantize must produce a distinct stepped output");
    const auto saw_mono_phase = render(FlangerLfoWaveform::SawUp, 2.0F, 0U, 0.0F);
    require(rms_difference(saw_mono_phase, saw_up_damped) > 1.0e-5,
            "Saw LFO must retain the configured stereo phase offset");

    auto switched_parameters = parameters;
    Flanger switched(48000.0F, channels, switched_parameters);
    auto saw_up_parameters = parameters;
    saw_up_parameters.lfo_waveform = FlangerLfoWaveform::SawUp;
    Flanger saw_up_reference(48000.0F, channels, saw_up_parameters);
    auto saw_down_parameters = parameters;
    saw_down_parameters.lfo_waveform = FlangerLfoWaveform::SawDown;
    Flanger saw_down_reference(48000.0F, channels, saw_down_parameters);
    Flanger sine_reference(48000.0F, channels, parameters);
    constexpr std::size_t prefix_frames = 1024U;
    std::vector<float> silence(prefix_frames * channels, 0.0F);
    switched.process(silence, channels);
    saw_up_reference.process(silence, channels);
    saw_down_reference.process(silence, channels);
    sine_reference.process(silence, channels);

    auto make_input = [&](std::size_t start_frame, std::size_t count) {
        std::vector<float> input(count * channels);
        for (std::size_t frame = 0U; frame < count; ++frame) {
            const float phase = static_cast<float>(start_frame + frame) *
                2.0F * 3.14159265358979323846F * 110.0F / 48000.0F;
            const float sample = 0.24F * std::sin(phase) +
                                 0.08F * std::sin(phase * 2.0F);
            input[frame * channels] = sample;
            input[frame * channels + 1U] = sample;
        }
        return input;
    };
    constexpr std::size_t first_transition_frames = 4096U;
    switched_parameters.lfo_waveform = FlangerLfoWaveform::SawUp;
    switched.set_parameters(switched_parameters);
    auto first_block = make_input(prefix_frames, first_transition_frames);
    auto saw_up_block = first_block;
    auto saw_down_advance = first_block;
    auto sine_advance = first_block;
    switched.process(first_block, channels);
    saw_up_reference.process(saw_up_block, channels);
    saw_down_reference.process(saw_down_advance, channels);
    sine_reference.process(sine_advance, channels);
    require(rms_difference(first_block, saw_up_block) < 1.0e-4,
            "switching from Sine to Saw Up must preserve LFO phase");

    switched_parameters.lfo_waveform = FlangerLfoWaveform::SawDown;
    switched.set_parameters(switched_parameters);
    auto second_block = make_input(prefix_frames + first_transition_frames, 2048U);
    auto saw_down_block = second_block;
    auto saw_up_advance = second_block;
    auto sine_advance_two = second_block;
    switched.process(second_block, channels);
    saw_down_reference.process(saw_down_block, channels);
    saw_up_reference.process(saw_up_advance, channels);
    sine_reference.process(sine_advance_two, channels);
    require(rms_difference(second_block, saw_down_block) < 1.0e-4,
            "switching from Saw Up to Saw Down must preserve LFO phase");

    switched_parameters.lfo_waveform = FlangerLfoWaveform::Sine;
    switched.set_parameters(switched_parameters);
    auto third_block = make_input(prefix_frames + first_transition_frames + 2048U,
                                  2048U);
    auto sine_block = third_block;
    switched.process(third_block, channels);
    sine_reference.process(sine_block, channels);
    require(rms_difference(third_block, sine_block) < 1.0e-4,
            "switching from Saw Down to Sine must preserve LFO phase");

    switched_parameters.lfo_waveform = FlangerLfoWaveform::SawDown;
    switched_parameters.lfo_high_cut_hz = 2.0F;
    switched.set_parameters(switched_parameters);
    switched.reset();
    auto reset_output = source;
    switched.process(reset_output, channels);
    const auto reset_reference = render(FlangerLfoWaveform::SawDown, 2.0F);
    require(reset_output == reset_reference,
            "Saw Down reset must restore deterministic initial phase and audio");
}

void test_random_lfo_is_deterministic_sample_hold_phase_independent_and_smoothed() {
    using tabletfx::Flanger;
    using tabletfx::FlangerLfoWaveform;
    using tabletfx::FlangerParameters;
    constexpr auto random_waveform = static_cast<FlangerLfoWaveform>(5);
    constexpr std::uint16_t channels = 2U;
    constexpr std::size_t frames = 60000U;

    FlangerParameters parameters;
    parameters.rate_hz = 1.0F;
    parameters.base_delay_ms = 4.0F;
    parameters.depth_ms = 2.0F;
    parameters.feedback = 0.0F;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;
    std::vector<float> source(frames * channels);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float phase = static_cast<float>(frame) *
            2.0F * 3.14159265358979323846F * 120.0F / 48000.0F;
        source[frame * channels] = 0.22F * std::sin(phase);
        source[frame * channels + 1U] = 0.17F * std::sin(phase + 0.37F);
    }

    const auto render = [&](FlangerLfoWaveform waveform, float high_cut_hz,
                            std::uint8_t quantize_steps = 0U,
                            float right_phase_degrees = 180.0F) {
        auto selected = parameters;
        selected.lfo_waveform = waveform;
        selected.lfo_high_cut_hz = high_cut_hz;
        selected.lfo_quantize_steps = quantize_steps;
        selected.right_channel_phase_degrees = right_phase_degrees;
        Flanger flanger(48000.0F, channels, selected);
        auto output = source;
        const auto allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        flanger.process(output, channels);
        const auto allocations_after =
            allocation_count.load(std::memory_order_relaxed);
        require(allocations_after == allocations_before,
                "Random LFO processing must not allocate");
        require(std::all_of(output.begin(), output.end(),
                            [](float sample) { return std::isfinite(sample); }),
                "Random LFO output must remain finite");
        return output;
    };
    const auto rms_difference = [](const std::vector<float>& left,
                                   const std::vector<float>& right) {
        double squared = 0.0;
        for (std::size_t sample = 0U; sample < left.size(); ++sample) {
            const double difference = static_cast<double>(left[sample]) -
                                      static_cast<double>(right[sample]);
            squared += difference * difference;
        }
        return std::sqrt(squared / static_cast<double>(left.size()));
    };

    const auto sine = render(FlangerLfoWaveform::Sine, 50.0F);
    const auto random = render(random_waveform, 50.0F);
    const auto random_smoothed = render(random_waveform, 2.0F);
    const auto random_quantized = render(random_waveform, 50.0F, 8U);
    const auto random_phase_zero = render(random_waveform, 50.0F, 0U, 0.0F);
    const auto random_phase_opposite = render(random_waveform, 50.0F, 0U, 180.0F);
    require(rms_difference(sine, random) > 1.0e-4,
            "Random LFO must be an opt-in change from the default Sine");
    require(rms_difference(random, random_smoothed) > 1.0e-5,
            "LFO High Cut must smooth Random LFO cycle transitions");
    require(random == random_quantized,
            "Random LFO must ignore phase-bin Quantize");
    require(random_phase_zero == random_phase_opposite,
            "Random LFO must ignore the stereo phase offset");

    auto deterministic = Flanger(48000.0F, channels,
                                 [&] {
                                     auto selected = parameters;
                                     selected.lfo_waveform = random_waveform;
                                     return selected;
                                 }());
    auto first_render = source;
    auto after_reset = source;
    deterministic.process(first_render, channels);
    deterministic.reset();
    deterministic.process(after_reset, channels);
    require(first_render == after_reset,
            "Random LFO reset must restart its deterministic sequence");

    auto random_parameters = parameters;
    random_parameters.lfo_waveform = random_waveform;
    Flanger held(48000.0F, channels, random_parameters);
    auto held_output = source;
    held.process(held_output, channels);
    const auto segment_rms = [&](std::size_t left_start,
                                 std::size_t right_start) {
        double squared = 0.0;
        constexpr std::size_t segment_frames = 4800U;
        for (std::size_t frame = 0U; frame < segment_frames; ++frame) {
            for (std::size_t channel = 0U; channel < channels; ++channel) {
                const float left = held_output[(left_start + frame) * channels + channel];
                const float right = held_output[(right_start + frame) * channels + channel];
                const double difference = static_cast<double>(left) -
                                          static_cast<double>(right);
                squared += difference * difference;
            }
        }
        return std::sqrt(squared /
                         static_cast<double>(segment_frames * channels));
    };
    require(segment_rms(4800U, 16800U) < 1.0e-5 &&
                segment_rms(16800U, 28800U) < 1.0e-5 &&
                segment_rms(28800U, 40800U) < 1.0e-5,
            "Random LFO must hold one value throughout each cycle");
    require(segment_rms(4800U, 52800U) > 1.0e-5,
            "Random LFO must advance to a new held value at a cycle boundary");
}

void test_triangle_lfo_is_opt_in_smoothed_quantized_stereo_aware_and_phase_continuous() {
    using tabletfx::Flanger;
    using tabletfx::FlangerLfoWaveform;
    using tabletfx::FlangerParameters;

    FlangerParameters parameters;
    parameters.rate_hz = 4.0F;
    parameters.base_delay_ms = 3.0F;
    parameters.depth_ms = 1.2F;
    parameters.feedback = 0.0F;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;
    const auto triangle = FlangerLfoWaveform::Triangle;

    constexpr std::size_t frames = 48000U;
    constexpr std::uint16_t channels = 2U;
    std::vector<float> source(frames * channels);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float phase = static_cast<float>(frame) *
            2.0F * 3.14159265358979323846F * 110.0F / 48000.0F;
        const float sample = 0.24F * std::sin(phase) +
                             0.08F * std::sin(phase * 2.0F);
        source[frame * channels] = sample;
        source[frame * channels + 1U] = sample;
    }

    const auto render = [&](FlangerLfoWaveform waveform,
                            float high_cut_hz,
                            std::uint8_t quantize_steps,
                            float right_phase_degrees = 180.0F) {
        auto selected = parameters;
        selected.lfo_waveform = waveform;
        selected.lfo_high_cut_hz = high_cut_hz;
        selected.lfo_quantize_steps = quantize_steps;
        selected.right_channel_phase_degrees = right_phase_degrees;
        Flanger flanger(48000.0F, channels, selected);
        auto output = source;
        const std::size_t allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        flanger.process(output, channels);
        const auto process_allocations =
            allocation_count.load(std::memory_order_relaxed) - allocations_before;
        require(process_allocations == 0U,
                "Triangle LFO processing allocated " +
                    std::to_string(process_allocations) + " times");
        require(std::all_of(output.begin(), output.end(),
                            [](float sample) { return std::isfinite(sample); }),
                "Triangle LFO output must remain finite");
        return output;
    };
    const auto rms_difference = [](const std::vector<float>& left,
                                   const std::vector<float>& right) {
        double squared = 0.0;
        for (std::size_t sample = 0U; sample < left.size(); ++sample) {
            const double difference = static_cast<double>(left[sample]) -
                                      static_cast<double>(right[sample]);
            squared += difference * difference;
        }
        return std::sqrt(squared / static_cast<double>(left.size()));
    };

    const auto sine = render(FlangerLfoWaveform::Sine, 50.0F, 0U);
    const auto triangle_unfiltered = render(triangle, 50.0F, 0U);
    const auto triangle_damped = render(triangle, 2.0F, 0U);
    require(rms_difference(sine, triangle_unfiltered) > 1.0e-4,
            "opt-in Triangle LFO must differ from the default Sine on guitar-like audio");
    require(rms_difference(triangle_unfiltered, triangle_damped) > 1.0e-5,
            "lower LFO High Cut must smooth the Triangle LFO");

    const auto triangle_two_steps = render(triangle, 50.0F, 2U);
    const auto triangle_eight_steps = render(triangle, 50.0F, 8U);
    const auto triangle_sixteen_steps = render(triangle, 50.0F, 16U);
    require(rms_difference(triangle_unfiltered, triangle_two_steps) > 1.0e-5 &&
                rms_difference(triangle_two_steps, triangle_eight_steps) > 1.0e-5 &&
                rms_difference(triangle_eight_steps, triangle_sixteen_steps) > 1.0e-5,
            "Triangle phase-bin choices must produce distinct audio");

    const auto triangle_mono_phase = render(triangle, 2.0F, 0U, 0.0F);
    const auto triangle_stereo_phase = render(triangle, 2.0F, 0U, 180.0F);
    require(rms_difference(triangle_mono_phase, triangle_stereo_phase) > 1.0e-5,
            "Triangle LFO must retain the configured stereo phase offset");

    auto switched_parameters = parameters;
    Flanger switched(48000.0F, channels, switched_parameters);
    auto direct_triangle_parameters = parameters;
    direct_triangle_parameters.lfo_waveform = triangle;
    Flanger direct_triangle(48000.0F, channels, direct_triangle_parameters);
    constexpr std::size_t prefix_frames = 1024U;
    std::vector<float> silence(prefix_frames * channels, 0.0F);
    switched.process(silence, channels);
    direct_triangle.process(silence, channels);
    switched_parameters.lfo_waveform = triangle;
    switched.set_parameters(switched_parameters);

    constexpr std::size_t tail_frames = 4096U;
    std::vector<float> switched_tail(tail_frames * channels);
    for (std::size_t frame = 0U; frame < tail_frames; ++frame) {
        const float phase = static_cast<float>(prefix_frames + frame) *
            2.0F * 3.14159265358979323846F * 110.0F / 48000.0F;
        const float sample = 0.24F * std::sin(phase) +
                             0.08F * std::sin(phase * 2.0F);
        switched_tail[frame * channels] = sample;
        switched_tail[frame * channels + 1U] = sample;
    }
    auto direct_tail = switched_tail;
    const auto phase_test_input = switched_tail;
    switched.process(switched_tail, channels);
    direct_triangle.process(direct_tail, channels);
    require(rms_difference(switched_tail, direct_tail) < 1.0e-4,
            "switching from Sine to Triangle must preserve LFO phase");

    auto square_parameters = parameters;
    square_parameters.lfo_waveform = FlangerLfoWaveform::Square;
    Flanger direct_sine(48000.0F, channels, parameters);
    Flanger direct_square(48000.0F, channels, square_parameters);
    auto phase_prefix_sine = silence;
    auto phase_prefix_square = silence;
    direct_sine.process(phase_prefix_sine, channels);
    direct_square.process(phase_prefix_square, channels);
    auto phase_block_sine = phase_test_input;
    auto phase_block_square = phase_test_input;
    direct_sine.process(phase_block_sine, channels);
    direct_square.process(phase_block_square, channels);

    constexpr std::size_t transition_frames = 2048U;
    std::vector<float> transition_input(transition_frames * channels);
    for (std::size_t frame = 0U; frame < transition_frames; ++frame) {
        const float phase = static_cast<float>(prefix_frames + tail_frames + frame) *
            2.0F * 3.14159265358979323846F * 110.0F / 48000.0F;
        const float sample = 0.24F * std::sin(phase) +
                             0.08F * std::sin(phase * 2.0F);
        transition_input[frame * channels] = sample;
        transition_input[frame * channels + 1U] = sample;
    }
    switched_parameters.lfo_waveform = FlangerLfoWaveform::Sine;
    switched.set_parameters(switched_parameters);
    auto switched_sine = transition_input;
    auto expected_sine = transition_input;
    switched.process(switched_sine, channels);
    direct_sine.process(expected_sine, channels);
    auto square_phase_block = transition_input;
    direct_square.process(square_phase_block, channels);
    require(rms_difference(switched_sine, expected_sine) < 1.0e-4,
            "switching from Triangle to Sine must preserve LFO phase");

    switched_parameters.lfo_waveform = FlangerLfoWaveform::Square;
    switched.set_parameters(switched_parameters);
    auto switched_square = transition_input;
    auto expected_square = transition_input;
    switched.process(switched_square, channels);
    direct_square.process(expected_square, channels);
    require(rms_difference(switched_square, expected_square) < 1.0e-4,
            "switching from Triangle to Square must preserve LFO phase");

    switched_parameters.lfo_waveform = triangle;
    switched.set_parameters(switched_parameters);
    switched.reset();
    auto reset_tail = source;
    switched.process(reset_tail, channels);
    require(reset_tail == triangle_unfiltered,
            "Triangle LFO reset must restore deterministic initial phase and audio");
}

void test_lfo_high_cut_defaults_unfiltered_and_smooths_the_sine_lfo() {
    tabletfx::FlangerParameters parameters;
    parameters.rate_hz = 4.0F;
    parameters.base_delay_ms = 3.0F;
    parameters.depth_ms = 1.2F;
    parameters.feedback = 0.0F;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;

    constexpr std::size_t frames = 48000U;
    constexpr std::uint16_t channels = 2U;
    std::vector<float> source(frames * channels);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float phase = static_cast<float>(frame) *
            2.0F * 3.14159265358979323846F * 110.0F / 48000.0F;
        const float sample = 0.24F * std::sin(phase) +
                             0.08F * std::sin(phase * 2.0F);
        source[frame * channels] = sample;
        source[frame * channels + 1U] = sample * 0.91F;
    }

    const auto render = [&](float high_cut_hz) {
        auto selected = parameters;
        selected.lfo_high_cut_hz = high_cut_hz;
        tabletfx::Flanger flanger(48000.0F, channels, selected);
        auto output = source;
        const std::size_t allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        flanger.process(output, channels);
        const bool no_process_allocations =
            allocation_count.load(std::memory_order_relaxed) == allocations_before;
        require(no_process_allocations,
                "Flanger LFO High Cut must not allocate while processing");
        require(std::all_of(output.begin(), output.end(),
                            [](float sample) { return std::isfinite(sample); }),
                "Flanger LFO High Cut produced non-finite audio");
        return output;
    };

    const auto default_output = render(50.0F);
    const auto explicit_unfiltered = render(50.0F);
    const auto damped = render(2.0F);
    require(default_output == explicit_unfiltered,
            "the 50 Hz Flanger LFO High Cut endpoint must preserve the unfiltered output");
    double squared_difference = 0.0;
    for (std::size_t sample = 0U; sample < default_output.size(); ++sample) {
        const double difference =
            static_cast<double>(default_output[sample]) - damped[sample];
        squared_difference += difference * difference;
    }
    const double rms_difference = std::sqrt(
        squared_difference / static_cast<double>(default_output.size()));
    require(rms_difference > 1.0e-5,
            "a lower Flanger LFO High Cut must change the sine-modulated output");

    auto filter_mode_parameters = parameters;
    filter_mode_parameters.mode = tabletfx::FlangerMode::Filter;
    filter_mode_parameters.lfo_high_cut_hz = 50.0F;
    tabletfx::Flanger filter_unfiltered(48000.0F, channels,
                                        filter_mode_parameters);
    filter_mode_parameters.lfo_high_cut_hz = 2.0F;
    tabletfx::Flanger filter_damped(48000.0F, channels,
                                    filter_mode_parameters);
    auto filter_unfiltered_output = source;
    auto filter_damped_output = source;
    filter_unfiltered.process(filter_unfiltered_output, channels);
    filter_damped.process(filter_damped_output, channels);
    require(filter_unfiltered_output == filter_damped_output,
            "Flanger LFO High Cut must not affect static Filter mode");
}

void test_lfo_quantize_is_off_by_default_and_phase_bins_change_audio() {
    tabletfx::FlangerParameters parameters;
    parameters.rate_hz = 4.0F;
    parameters.base_delay_ms = 3.0F;
    parameters.depth_ms = 1.2F;
    parameters.feedback = 0.0F;
    parameters.mix = 0.5F;
    parameters.smoothing_ms = 0.0F;

    constexpr std::size_t frames = 48000U;
    constexpr std::uint16_t channels = 2U;
    std::vector<float> source(frames * channels);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float phase = static_cast<float>(frame) * 2.0F * 3.14159265358979323846F *
                            220.0F / 48000.0F;
        const float sample = 0.4F * std::sin(phase);
        source[frame * channels] = sample;
        source[frame * channels + 1U] = sample;
    }

    const auto render = [&](std::uint8_t steps) {
        auto selected = parameters;
        selected.lfo_quantize_steps = steps;
        tabletfx::Flanger flanger(48000.0F, channels, selected);
        auto output = source;
        flanger.process(output, channels);
        return output;
    };
    const auto off = render(0U);
    const auto explicit_off = render(0U);
    require(off == explicit_off,
            "LFO Quantize Off must preserve deterministic default output");
    const auto two_steps = render(2U);
    const auto eight_steps = render(8U);
    const auto sixteen_steps = render(16U);
    const auto rms_difference = [](const std::vector<float>& left,
                                   const std::vector<float>& right) {
        double squared = 0.0;
        for (std::size_t i = 0U; i < left.size(); ++i) {
            const double difference = static_cast<double>(left[i]) - right[i];
            squared += difference * difference;
        }
        return std::sqrt(squared / static_cast<double>(left.size()));
    };
    require(rms_difference(off, two_steps) > 1.0e-5 &&
                rms_difference(off, eight_steps) > 1.0e-5 &&
                rms_difference(off, sixteen_steps) > 1.0e-5 &&
                rms_difference(two_steps, eight_steps) > 1.0e-5 &&
                rms_difference(two_steps, sixteen_steps) > 1.0e-5 &&
                rms_difference(eight_steps, sixteen_steps) > 1.0e-5,
            "project LFO phase-bin counts must produce distinct flanger audio");
}

void test_lfo_quantize_runtime_enable_keeps_current_phase() {
    tabletfx::FlangerParameters smooth_parameters;
    smooth_parameters.rate_hz = 4.0F;
    smooth_parameters.base_delay_ms = 3.0F;
    smooth_parameters.depth_ms = 1.2F;
    smooth_parameters.feedback = 0.0F;
    smooth_parameters.mix = 1.0F;
    smooth_parameters.smoothing_ms = 0.0F;

    auto quantized_parameters = smooth_parameters;
    quantized_parameters.lfo_quantize_steps = 2U;
    tabletfx::Flanger activated(48000.0F, 2U, smooth_parameters);
    tabletfx::Flanger reference(48000.0F, 2U, quantized_parameters);

    constexpr std::size_t warmup_frames = 7200U;
    constexpr std::size_t compare_frames = 2048U;
    const auto make_input = [](std::size_t first_frame, std::size_t frames) {
        std::vector<float> input(frames * 2U);
        for (std::size_t frame = 0U; frame < frames; ++frame) {
            const float phase = static_cast<float>(first_frame + frame) *
                2.0F * 3.14159265358979323846F * 220.0F / 48000.0F;
            const float sample = 0.4F * std::sin(phase);
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        return input;
    };

    auto warmup = make_input(0U, warmup_frames);
    activated.process(warmup, 2U);
    warmup = make_input(0U, warmup_frames);
    reference.process(warmup, 2U);

    activated.set_parameters(quantized_parameters);
    auto actual = make_input(warmup_frames, compare_frames);
    auto expected = actual;
    activated.process(actual, 2U);
    reference.process(expected, 2U);

    double squared_error = 0.0;
    double squared_reference = 0.0;
    for (std::size_t sample = 0U; sample < actual.size(); ++sample) {
        const double error = static_cast<double>(actual[sample]) - expected[sample];
        squared_error += error * error;
        squared_reference += static_cast<double>(expected[sample]) * expected[sample];
    }
    const double rms_error = std::sqrt(squared_error / actual.size());
    const double reference_rms = std::sqrt(squared_reference / expected.size());
    require(reference_rms > 1.0e-3 && rms_error < 1.0e-4,
            "enabling LFO Quantize must capture the current oscillator phase");
}

void test_auto_depth_is_off_by_default_and_scales_with_rate() {
    tabletfx::FlangerParameters parameters;
    parameters.rate_hz = 4.0F;
    parameters.base_delay_ms = 3.0F;
    parameters.depth_ms = 1.2F;
    parameters.smoothing_ms = 0.0F;

    tabletfx::Flanger off(48000.0F, 2, parameters);
    auto low_parameters = parameters;
    low_parameters.auto_depth = tabletfx::FlangerAutoDepth::Low;
    tabletfx::Flanger low(48000.0F, 2, low_parameters);
    auto medium_parameters = parameters;
    medium_parameters.auto_depth = tabletfx::FlangerAutoDepth::Medium;
    tabletfx::Flanger medium(48000.0F, 2, medium_parameters);
    auto high_parameters = parameters;
    high_parameters.auto_depth = tabletfx::FlangerAutoDepth::High;
    tabletfx::Flanger high(48000.0F, 2, high_parameters);

    require(off.effective_depth_ms() == parameters.depth_ms &&
                low.effective_depth_ms() < parameters.depth_ms &&
                low.effective_depth_ms() > medium.effective_depth_ms() &&
                medium.effective_depth_ms() > high.effective_depth_ms() &&
                high.effective_depth_ms() > 0.0F,
            "project Auto Depth levels must reduce depth increasingly as Rate rises");

    high_parameters.rate_hz = 0.25F;
    high.set_parameters(high_parameters);
    require(high.effective_depth_ms() > 1.2F,
            "project Auto Depth must increase depth below its one-Hz reference");

    auto filter_parameters = high_parameters;
    filter_parameters.mode = tabletfx::FlangerMode::Filter;
    tabletfx::Flanger filter(48000.0F, 2, filter_parameters);
    require(filter.effective_depth_ms() == 0.0F,
            "Auto Depth must not add modulation depth to static Filter mode");

    parameters.rate_hz = 4.0F;
    std::vector<float> input(8192U);
    for (std::size_t i = 0; i < input.size(); ++i) {
        input[i] = 0.25F * std::sin(2.0F * 3.14159265358979323846F *
                                    311.0F * static_cast<float>(i / 2U) /
                                    48000.0F);
    }
    auto off_output = input;
    auto high_output = input;
    off.process(off_output, 2);
    high_parameters.rate_hz = 4.0F;
    high.set_parameters(high_parameters);
    high.reset();
    high.process(high_output, 2);
    require(off_output != high_output,
            "enabled Auto Depth did not change the modulated delay output");
}

void test_global_mix_offset_is_opt_in_clamped_and_mode_scoped() {
    tabletfx::FlangerParameters base;
    base.mix = 0.3F;
    base.smoothing_ms = 0.0F;
    base.global_mix_offset = 0.2F;
    tabletfx::Flanger disabled(48000.0F, 2, base);
    require(disabled.parameters().mix == 0.3F &&
                !disabled.parameters().global_mix_enabled &&
                disabled.effective_mix() == 0.3F,
            "disabled Global Mix changed the stored or effective base Mix");

    auto enabled_parameters = base;
    enabled_parameters.global_mix_enabled = true;
    tabletfx::Flanger enabled(48000.0F, 2, enabled_parameters);
    require(enabled.parameters().mix == 0.3F &&
                enabled.effective_mix() == 0.5F,
            "enabled Global Mix did not add the project offset to base Mix");

    auto upper_parameters = enabled_parameters;
    upper_parameters.mix = 0.9F;
    upper_parameters.global_mix_offset = 0.5F;
    tabletfx::Flanger upper(48000.0F, 2, upper_parameters);
    require(upper.effective_mix() == 1.0F,
            "Global Mix did not clamp at fully wet");
    auto lower_parameters = enabled_parameters;
    lower_parameters.mix = 0.1F;
    lower_parameters.global_mix_offset = -0.5F;
    tabletfx::Flanger lower(48000.0F, 2, lower_parameters);
    require(lower.effective_mix() == 0.0F,
            "Global Mix did not clamp at fully dry");

    auto filter_parameters = enabled_parameters;
    filter_parameters.mode = tabletfx::FlangerMode::Filter;
    filter_parameters.global_mix_offset = 0.2F;
    tabletfx::Flanger filter(48000.0F, 2, filter_parameters);
    require(filter.effective_mix() == filter_parameters.mix,
            "Fractal Global Mix offset was incorrectly applied to project Filter mode");

    std::vector<float> input(8192U);
    for (std::size_t i = 0; i < input.size(); ++i) {
        input[i] = 0.3F * std::sin(2.0F * 3.14159265358979323846F *
                                   311.0F * static_cast<float>(i / 2U) / 48000.0F);
    }
    auto baseline = input;
    auto offset_disabled = input;
    auto offset_enabled = input;
    tabletfx::FlangerParameters baseline_parameters = base;
    baseline_parameters.global_mix_offset = 0.0F;
    tabletfx::Flanger baseline_flanger(48000.0F, 2, baseline_parameters);
    disabled.process(offset_disabled, 2);
    baseline_flanger.process(baseline, 2);
    enabled.process(offset_enabled, 2);
    require(offset_disabled == baseline,
            "disabled Global Mix offset changed Flanger output");
    float squared_difference = 0.0F;
    for (std::size_t i = 0; i < baseline.size(); ++i) {
        const float difference = offset_enabled[i] - baseline[i];
        squared_difference += difference * difference;
    }
    require(std::sqrt(squared_difference / static_cast<float>(baseline.size())) >
                1.0e-4F,
            "enabled Global Mix offset did not change Flanger output");
}

void test_filter_mode_legacy_identity_and_shared_memory() {
    tabletfx::Flanger defaults(48000.0F, 2);
    tabletfx::FlangerParameters explicit_parameters;
    explicit_parameters.mode = tabletfx::FlangerMode::Flanger;
    tabletfx::Flanger explicit_flanger(48000.0F, 2, explicit_parameters);
    require(defaults.memory_bytes() == explicit_flanger.memory_bytes(),
            "Flanger mode allocated storage beyond the existing delay ring");

    std::vector<float> input(8192U);
    for (std::size_t i = 0; i < input.size(); ++i) {
        input[i] = 0.3F * std::sin(2.0F * 3.14159265358979323846F *
                                   311.0F * static_cast<float>(i / 2U) / 48000.0F);
    }
    auto default_output = input;
    auto explicit_output = input;
    defaults.process(default_output, 2);
    explicit_flanger.process(explicit_output, 2);
    require(default_output == explicit_output,
            "default mode no longer matches explicit legacy Flanger output");

    tabletfx::FlangerParameters filter_parameters = filter_mode_parameters();
    tabletfx::Flanger filter(48000.0F, 2, filter_parameters);
    require(filter.memory_bytes() == defaults.memory_bytes(),
            "Filter mode did not reuse the existing delay ring");
}

void test_filter_mode_rate_tunes_fixed_comb_and_ignores_sync() {
    auto low_rate_parameters = filter_mode_parameters();
    low_rate_parameters.rate_hz = 0.05F;
    tabletfx::Flanger low_rate(8000.0F, 1, low_rate_parameters);
    std::array<float, 128> low_impulse{};
    low_impulse[0] = 1.0F;
    low_rate.process(low_impulse, 1);
    require(std::abs(low_impulse[4] - 1.0F) < 1.0e-6F,
            "Filter-mode minimum Rate did not select the project 0.5 ms comb delay");
    for (std::size_t i = 0; i < low_impulse.size(); ++i) {
        const float expected = i == 4U ? 1.0F : 0.0F;
        require(std::abs(low_impulse[i] - expected) < 1.0e-6F,
                "Filter mode unexpectedly swept its fixed comb delay");
    }

    auto high_rate_parameters = filter_mode_parameters();
    high_rate_parameters.rate_hz = 8.0F;
    tabletfx::Flanger high_rate(8000.0F, 1, high_rate_parameters);
    std::array<float, 128> high_impulse{};
    high_impulse[0] = 1.0F;
    high_rate.process(high_impulse, 1);
    require(std::abs(high_impulse[80] - 1.0F) < 1.0e-6F,
            "Filter-mode maximum Rate did not select the project 10 ms comb delay");

    auto unsynced_parameters = filter_mode_parameters();
    unsynced_parameters.rate_hz = 1.25F;
    unsynced_parameters.tempo_sync = false;
    unsynced_parameters.tap_division = tabletfx::DelayDivision::quarter;
    tabletfx::Flanger unsynced(8000.0F, 1, unsynced_parameters);
    auto other_sync_parameters = unsynced_parameters;
    other_sync_parameters.tempo_sync = true;
    other_sync_parameters.tempo_bpm = 37.0F;
    other_sync_parameters.tap_division = tabletfx::DelayDivision::sixty_fourth;
    tabletfx::Flanger other_sync(8000.0F, 1, other_sync_parameters);
    std::array<float, 512> sync_a{};
    sync_a[0] = 1.0F;
    auto sync_b = sync_a;
    unsynced.process(sync_a, 1);
    other_sync.process(sync_b, 1);
    require(sync_a == sync_b,
            "Filter mode used tempo sync or Tap Division for its static Rate mapping");

    auto varied_modulation = unsynced_parameters;
    varied_modulation.depth_ms = 0.0F;
    tabletfx::Flanger no_modulation_depth(8000.0F, 1, varied_modulation);
    auto high_modulation_depth = unsynced_parameters;
    high_modulation_depth.depth_ms = 4.5F;
    tabletfx::Flanger ignored_modulation_depth(8000.0F, 1,
                                              high_modulation_depth);
    std::array<float, 512> depth_a{};
    depth_a[0] = 1.0F;
    auto depth_b = depth_a;
    no_modulation_depth.process(depth_a, 1);
    ignored_modulation_depth.process(depth_b, 1);
    require(depth_a == depth_b,
            "Filter mode used modulation depth despite its fixed comb response");
}

void test_filter_mode_depth_color_and_stability() {
    auto dry_parameters = filter_mode_parameters();
    dry_parameters.mix = 0.0F;
    tabletfx::Flanger dry(8000.0F, 1, dry_parameters);
    std::array<float, 128> dry_input{};
    dry_input[0] = 1.0F;
    dry_input[19] = -0.25F;
    const auto expected_dry = dry_input;
    dry.process(dry_input, 1);
    require(dry_input == expected_dry,
            "Filter-mode project wet mix at zero did not preserve the dry signal");

    auto neutral_color = filter_mode_parameters();
    neutral_color.mix = 1.0F;
    neutral_color.color = 0.0F;
    tabletfx::Flanger no_color(8000.0F, 1, neutral_color);
    auto colored = neutral_color;
    colored.color = 0.7F;
    tabletfx::Flanger color(8000.0F, 1, colored);
    std::array<float, 128> no_color_impulse{};
    no_color_impulse[0] = 1.0F;
    auto color_impulse = no_color_impulse;
    no_color.process(no_color_impulse, 1);
    color.process(color_impulse, 1);
    require(std::abs(no_color_impulse[8]) < 1.0e-7F &&
                std::abs(color_impulse[8] - 0.7F) < 1.0e-6F,
            "Filter-mode Color did not control bounded comb feedback intensity");

    auto resonant_parameters = filter_mode_parameters();
    resonant_parameters.rate_hz = 0.05F;
    resonant_parameters.color = 0.9F;
    std::vector<float> resonant_input(32000U);
    for (std::size_t i = 0; i < resonant_input.size(); ++i) {
        resonant_input[i] = 0.1F * std::sin(
            2.0F * 3.14159265358979323846F * 2000.0F *
            static_cast<float>(i) / 8000.0F);
    }
    tabletfx::Flanger resonant(8000.0F, 1, resonant_parameters);
    resonant.process(resonant_input, 1);
    require(std::all_of(resonant_input.begin(), resonant_input.end(),
                        [](float sample) {
                            return std::isfinite(sample) && std::abs(sample) < 2.0F;
                        }),
            "Filter-mode high Color became unstable or emitted non-finite audio");
}

void test_filter_mode_stereo_isolation_and_block_continuity() {
    auto parameters = filter_mode_parameters();
    parameters.rate_hz = 0.75F;
    parameters.mix = 0.8F;
    parameters.color = 0.6F;
    tabletfx::Flanger stereo(8000.0F, 2, parameters);
    std::array<float, 1024> stereo_impulse{};
    stereo_impulse[0] = 1.0F;
    stereo.process(stereo_impulse, 2);
    for (std::size_t i = 1; i < stereo_impulse.size(); i += 2U) {
        require(std::abs(stereo_impulse[i]) < 1.0e-7F,
                "Filter-mode feedback leaked the left channel into the right");
    }

    std::vector<float> source(4096U);
    for (std::size_t i = 0; i < source.size(); ++i) {
        source[i] = 0.2F * std::sin(2.0F * 3.14159265358979323846F *
                                    337.0F * static_cast<float>(i / 2U) /
                                    48000.0F);
    }
    auto whole_output = source;
    auto partitioned_output = source;
    tabletfx::Flanger whole(48000.0F, 2, parameters);
    tabletfx::Flanger partitioned(48000.0F, 2, parameters);
    whole.process(whole_output, 2);
    std::size_t offset = 0U;
    for (const std::size_t block_frames : {1U, 17U, 128U, 257U, 64U, 511U}) {
        const std::size_t remaining_frames =
            partitioned_output.size() / 2U - offset;
        const std::size_t frames = std::min(block_frames, remaining_frames);
        partitioned.process(
            std::span<float>(partitioned_output.data() + offset * 2U,
                             frames * 2U),
            2);
        offset += frames;
        if (offset == partitioned_output.size() / 2U) break;
    }
    if (offset < partitioned_output.size() / 2U) {
        partitioned.process(
            std::span<float>(partitioned_output.data() + offset * 2U,
                             partitioned_output.size() - offset * 2U),
            2);
    }
    require(whole_output == partitioned_output,
            "Filter-mode fixed-comb output depends on block partitioning");
}

void test_tempo_sync_divisions() {
    constexpr std::array<float, 14> expected_rates{
        0.5F, 2.0F / 3.0F, 1.0F, 4.0F / 3.0F, 2.0F, 3.0F,
        8.0F / 3.0F, 4.0F, 6.0F, 16.0F / 3.0F, 8.0F, 12.0F,
        16.0F, 32.0F};
    for (std::size_t index = 0; index < expected_rates.size(); ++index) {
        tabletfx::FlangerParameters parameters;
        parameters.tempo_sync = true;
        parameters.tempo_bpm = 120.0F;
        parameters.tap_division = static_cast<tabletfx::DelayDivision>(index);
        tabletfx::Flanger flanger(48000.0F, 1, parameters);
        require(std::abs(flanger.effective_rate_hz() - expected_rates[index]) < 1.0e-5F,
                "tempo-synced Flanger division has the wrong rate");
    }

    tabletfx::FlangerParameters free_rate;
    free_rate.rate_hz = 0.75F;
    free_rate.tempo_bpm = 240.0F;
    free_rate.tap_division = tabletfx::DelayDivision::sixteenth;
    tabletfx::Flanger unsynced(48000.0F, 1, free_rate);
    require(std::abs(unsynced.effective_rate_hz() - 0.75F) < 1.0e-6F,
            "free Flanger rate changed when tempo sync is disabled");

    free_rate.tempo_sync = true;
    free_rate.tempo_bpm = std::numeric_limits<float>::quiet_NaN();
    free_rate.tap_division = static_cast<tabletfx::DelayDivision>(255);
    tabletfx::Flanger invalid(48000.0F, 1, free_rate);
    require(invalid.parameters().tempo_bpm == 120.0F &&
                invalid.parameters().tap_division == tabletfx::DelayDivision::quarter &&
                std::abs(invalid.effective_rate_hz() - 2.0F) < 1.0e-6F,
            "invalid Flanger tempo controls did not use safe defaults");
}

void test_stereo_phase_relationship() {
    tabletfx::FlangerParameters parameters;
    parameters.rate_hz = 1.0F;
    parameters.base_delay_ms = 2.0F;
    parameters.depth_ms = 1.0F;
    parameters.feedback = 0.0F;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;

    std::vector<float> input(8192U * 2U);
    for (std::size_t frame = 0; frame < input.size() / 2U; ++frame) {
        const float sample = 0.4F * std::sin(
            2.0F * 3.14159265358979323846F * 440.0F *
            static_cast<float>(frame) / 48000.0F);
        input[frame * 2U] = sample;
        input[frame * 2U + 1U] = sample;
    }

    auto in_phase_output = input;
    parameters.right_channel_phase_degrees = 0.0F;
    tabletfx::Flanger in_phase(48000.0F, 2, parameters);
    in_phase.process(in_phase_output, 2);
    for (std::size_t frame = 0; frame < in_phase_output.size() / 2U; ++frame) {
        require(std::abs(in_phase_output[frame * 2U] -
                         in_phase_output[frame * 2U + 1U]) < 1.0e-7F,
                "zero L/R phase did not produce matching stereo modulation");
    }

    auto opposite_phase_output = input;
    parameters.right_channel_phase_degrees = 180.0F;
    tabletfx::Flanger opposite_phase(48000.0F, 2, parameters);
    opposite_phase.process(opposite_phase_output, 2);
    double difference_energy = 0.0;
    for (std::size_t frame = 0; frame < opposite_phase_output.size() / 2U; ++frame) {
        const double difference = opposite_phase_output[frame * 2U] -
                                  opposite_phase_output[frame * 2U + 1U];
        difference_energy += difference * difference;
    }
    require(std::sqrt(difference_energy /
                      static_cast<double>(opposite_phase_output.size() / 2U)) > 0.005,
            "default opposite-phase modulation did not separate stereo channels");
}

void test_delay_feedback_and_polarity() {
    tabletfx::FlangerParameters parameters;
    parameters.base_delay_ms = 8.0F;
    parameters.depth_ms = 0.0F;
    parameters.feedback = 0.0F;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;
    tabletfx::Flanger dry_only(8000.0F, 1, parameters);
    std::array<float, 96> impulse{};
    impulse[0] = 1.0F;
    dry_only.process(impulse, 1);
    require(std::all_of(impulse.begin(), impulse.begin() + 64,
                        [](float value) { return std::abs(value) < 1.0e-7F; }) &&
                std::abs(impulse[64] - 1.0F) < 1.0e-6F,
            "flanger wet impulse missed the configured 64-frame delay");

    for (const auto polarity : {tabletfx::FlangerFeedbackPolarity::Positive,
                                tabletfx::FlangerFeedbackPolarity::Negative}) {
        parameters.feedback = 0.5F;
        parameters.feedback_polarity = polarity;
        tabletfx::Flanger with_feedback(8000.0F, 1, parameters);
        std::array<float, 192> repeats{};
        repeats[0] = 1.0F;
        with_feedback.process(repeats, 1);
        const float expected = polarity == tabletfx::FlangerFeedbackPolarity::Positive
                                   ? 0.5F : -0.5F;
        require(std::abs(repeats[64] - 1.0F) < 1.0e-6F &&
                    std::abs(repeats[128] - expected) < 1.0e-6F,
                "flanger feedback polarity or repeat level is incorrect");
    }
}

void test_stereo_isolation_mix_and_modulation() {
    tabletfx::FlangerParameters parameters;
    parameters.base_delay_ms = 2.0F;
    parameters.depth_ms = 0.0F;
    parameters.feedback = 0.0F;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;
    tabletfx::Flanger stereo(8000.0F, 2, parameters);
    std::array<float, 96> stereo_impulse{};
    stereo_impulse[0] = 1.0F;
    stereo.process(stereo_impulse, 2);
    require(std::abs(stereo_impulse[32] - 1.0F) < 1.0e-6F,
            "stereo flanger left delay is incorrect");
    for (std::size_t i = 1; i < stereo_impulse.size(); i += 2) {
        require(std::abs(stereo_impulse[i]) < 1.0e-7F,
                "stereo flanger leaked the left input into the right channel");
    }

    parameters.mix = 0.0F;
    tabletfx::Flanger dry(8000.0F, 1, parameters);
    std::array<float, 128> dry_input{};
    for (std::size_t i = 0; i < dry_input.size(); ++i) {
        dry_input[i] = static_cast<float>(static_cast<int>(i % 17) - 8) / 8.0F;
    }
    const auto expected_dry = dry_input;
    dry.process(dry_input, 1);
    require(dry_input == expected_dry, "zero-mix flanger changed the dry signal");

    parameters.rate_hz = 1.0F;
    parameters.base_delay_ms = 8.0F;
    parameters.depth_ms = 4.0F;
    parameters.mix = 1.0F;
    tabletfx::Flanger modulated(8000.0F, 1, parameters);
    tabletfx::Flanger fixed(8000.0F, 1, tabletfx::FlangerParameters{
        .rate_hz = 1.0F, .base_delay_ms = 8.0F, .depth_ms = 0.0F,
        .feedback = 0.0F, .feedback_polarity = tabletfx::FlangerFeedbackPolarity::Positive,
        .mix = 1.0F, .smoothing_ms = 0.0F});
    std::vector<float> input(8000);
    for (std::size_t i = 0; i < input.size(); ++i) {
        input[i] = 0.5F * std::sin(2.0F * 3.14159265358979323846F *
                                   410.0F * static_cast<float>(i) / 8000.0F);
    }
    auto moving = input;
    auto stationary = input;
    modulated.process(moving, 1);
    fixed.process(stationary, 1);
    double difference_energy = 0.0;
    for (std::size_t i = 128; i < moving.size(); ++i) {
        const double difference = static_cast<double>(moving[i] - stationary[i]);
        difference_energy += difference * difference;
    }
    require(std::sqrt(difference_energy / static_cast<double>(moving.size() - 128)) > 0.01,
            "flanger modulation did not vary the short-delay comb response");

    std::array<float, 4> wrong_layout{0.1F, -0.2F, 0.3F, -0.4F};
    const auto before = wrong_layout;
    stereo.process(wrong_layout, 1);
    require(wrong_layout == before, "flanger modified a mismatched channel layout");
}

void test_smoothing_block_invariance_and_reset() {
    tabletfx::Flanger whole(48000.0F, 2);
    tabletfx::Flanger chunks(48000.0F, 2);
    std::vector<float> input(4096);
    for (std::size_t i = 0; i < input.size(); ++i) {
        input[i] = 0.3F * std::sin(2.0F * 3.14159265358979323846F *
                                   330.0F * static_cast<float>(i / 2) / 48000.0F);
    }
    auto a = input;
    auto b = input;
    whole.process(a, 2);
    for (std::size_t offset = 0; offset < b.size();) {
        const std::size_t count = std::min<std::size_t>(318, b.size() - offset);
        chunks.process(std::span<float>(b.data() + offset, count), 2);
        offset += count;
    }
    require(a == b, "flanger output changed with block partitioning");

    tabletfx::FlangerParameters changed;
    changed.rate_hz = 2.0F;
    changed.base_delay_ms = 4.0F;
    changed.depth_ms = 2.0F;
    changed.feedback = 0.7F;
    changed.feedback_polarity = tabletfx::FlangerFeedbackPolarity::Negative;
    changed.mix = 0.8F;
    changed.right_channel_phase_degrees = 45.0F;
    whole.set_parameters(changed);
    chunks.set_parameters(changed);
    std::array<float, 128> change_a{};
    change_a.fill(0.2F);
    auto change_b = change_a;
    whole.process(change_a, 2);
    chunks.process(change_b, 2);
    require(change_a == change_b, "smoothed flanger retarget differs across blocks");

    whole.reset();
    tabletfx::Flanger fresh(48000.0F, 2, changed);
    std::array<float, 256> after_reset{};
    after_reset[0] = 1.0F;
    auto from_fresh = after_reset;
    whole.process(after_reset, 2);
    fresh.process(from_fresh, 2);
    require(after_reset == from_fresh, "flanger reset does not match fresh state");
}

void test_invalid_samples_and_no_process_allocations() {
    tabletfx::Flanger mono(48000.0F, 1);
    std::array<float, 5> invalid{
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(),
        -std::numeric_limits<float>::infinity(), 0.25F, -0.5F};
    mono.process(invalid, 1);
    require(invalid[0] == 0.0F && invalid[1] == 0.0F && invalid[2] == 0.0F,
            "flanger did not replace non-finite input with silence");

    std::array<float, 4> no_channels{0.1F, -0.2F, 0.3F, -0.4F};
    const auto before = no_channels;
    mono.process(no_channels, 0);
    require(no_channels == before, "zero-channel process should be a no-op");

    std::array<float, 512> block{};
    block.fill(0.25F);
    tabletfx::Flanger stereo;
    const std::size_t before_allocations = allocation_count.load(std::memory_order_relaxed);
    for (int iteration = 0; iteration < 100; ++iteration) stereo.process(block, 2);
    const std::size_t after_allocations = allocation_count.load(std::memory_order_relaxed);
    require(before_allocations == after_allocations, "flanger allocated during process()");
    require(std::all_of(block.begin(), block.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "flanger emitted a non-finite sample");

    auto filter_parameters = filter_mode_parameters();
    filter_parameters.color = 0.7F;
    tabletfx::Flanger filter(48000.0F, 2, filter_parameters);
    std::array<float, 512> filter_block{};
    filter_block.fill(0.25F);
    const std::size_t before_filter_allocations =
        allocation_count.load(std::memory_order_relaxed);
    for (int iteration = 0; iteration < 100; ++iteration) {
        filter.process(filter_block, 2);
    }
    const std::size_t after_filter_allocations =
        allocation_count.load(std::memory_order_relaxed);
    require(before_filter_allocations == after_filter_allocations,
            "Filter mode allocated during process()");
    require(std::all_of(filter_block.begin(), filter_block.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "Filter mode emitted a non-finite sample");
}

void test_invalid_construction() {
    bool bad_rate = false;
    try { tabletfx::Flanger invalid(100.0F, 1); }
    catch (const std::invalid_argument&) { bad_rate = true; }
    require(bad_rate, "flanger accepted an unsupported sample rate");

    bool bad_channels = false;
    try { tabletfx::Flanger invalid(48000.0F, 3); }
    catch (const std::invalid_argument&) { bad_channels = true; }
    require(bad_channels, "flanger accepted an unsupported channel count");
}

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}
void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}
void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_defaults_bounds_and_memory();
        test_lfo_high_cut_defaults_unfiltered_and_smooths_the_sine_lfo();
        test_square_lfo_is_opt_in_smoothed_and_stereo_aware();
        test_saw_lfo_variants_are_opt_in_smoothed_quantized_and_phase_continuous();
        test_random_lfo_is_deterministic_sample_hold_phase_independent_and_smoothed();
        test_triangle_lfo_is_opt_in_smoothed_quantized_stereo_aware_and_phase_continuous();
        test_lfo_quantize_is_off_by_default_and_phase_bins_change_audio();
        test_lfo_quantize_runtime_enable_keeps_current_phase();
        test_auto_depth_is_off_by_default_and_scales_with_rate();
        test_global_mix_offset_is_opt_in_clamped_and_mode_scoped();
        test_filter_mode_legacy_identity_and_shared_memory();
        test_filter_mode_rate_tunes_fixed_comb_and_ignores_sync();
        test_filter_mode_depth_color_and_stability();
        test_filter_mode_stereo_isolation_and_block_continuity();
        test_tempo_sync_divisions();
        test_stereo_phase_relationship();
        test_delay_feedback_and_polarity();
        test_stereo_isolation_mix_and_modulation();
        test_smoothing_block_invariance_and_reset();
        test_invalid_samples_and_no_process_allocations();
        test_invalid_construction();
        std::cout << "All TabletFX flanger tests passed.\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "TEST FAILURE: " << error.what() << '\n';
        return 1;
    }
}
