#include "tabletfx/effects/manual_thru_zero_flanger.hpp"
#include "tabletfx/audio/lfo1_controller.hpp"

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
#include <utility>
#include <vector>

namespace {

static_assert(static_cast<unsigned int>(tabletfx::FlangerAutoDepth::Off) == 0U);
static_assert(static_cast<unsigned int>(tabletfx::FlangerAutoDepth::Low) == 1U);
static_assert(static_cast<unsigned int>(tabletfx::FlangerAutoDepth::Medium) == 2U);
static_assert(static_cast<unsigned int>(tabletfx::FlangerAutoDepth::High) == 3U);

std::atomic<std::size_t> allocation_count{0};

void require(bool condition, const std::string& message) {
    if (!condition) throw std::runtime_error(message);
}

float expected_auto_depth_scale(tabletfx::FlangerAutoDepth profile,
                                float rate_hz) {
    float exponent = 0.0F;
    switch (profile) {
    case tabletfx::FlangerAutoDepth::Off:
        return 1.0F;
    case tabletfx::FlangerAutoDepth::Low:
        exponent = 0.15F;
        break;
    case tabletfx::FlangerAutoDepth::Medium:
        exponent = 0.30F;
        break;
    case tabletfx::FlangerAutoDepth::High:
        exponent = 0.45F;
        break;
    default:
        return 1.0F;
    }
    const float rate = std::clamp(rate_hz, 0.05F, 80.0F);
    return std::clamp(std::exp2(exponent * std::log2(1.0F / rate)),
                      0.125F, 2.0F);
}

void test_auto_depth_profiles() {
    constexpr std::array rates{0.05F, 0.2F, 1.25F, 8.0F};
    constexpr std::array profiles{
        tabletfx::FlangerAutoDepth::Off,
        tabletfx::FlangerAutoDepth::Low,
        tabletfx::FlangerAutoDepth::Medium,
        tabletfx::FlangerAutoDepth::High,
    };
    for (float rate_hz : rates) {
        for (auto profile : profiles) {
            tabletfx::ManualThruZeroFlangerParameters parameters;
            parameters.mode = tabletfx::ThruZeroMode::Auto;
            parameters.lfo_waveform = tabletfx::ThruZeroLfoWaveform::Triangle;
            parameters.lfo_rate_hz = rate_hz;
            parameters.lfo_depth = 8.0F;
            parameters.auto_depth = profile;
            parameters.mix = 1.0F;
            parameters.smoothing_ms = 0.0F;

            auto equivalent = parameters;
            equivalent.auto_depth = tabletfx::FlangerAutoDepth::Off;
            equivalent.lfo_depth = std::min(
                equivalent.lfo_depth * expected_auto_depth_scale(profile, rate_hz),
                10.0F);

            tabletfx::ManualThruZeroFlanger actual(48000.0F, 2, parameters);
            tabletfx::ManualThruZeroFlanger reference(48000.0F, 2, equivalent);
            std::array<float, 2048> source{};
            for (std::size_t frame = 0; frame < source.size() / 2; ++frame) {
                const float sample = 0.3F * std::sin(
                    6.28318530717958647692F * 337.0F *
                    static_cast<float>(frame) / 48000.0F);
                source[frame * 2] = sample;
                source[frame * 2 + 1] = sample * 0.83F;
            }
            auto actual_output = source;
            auto reference_output = source;
            actual.process(actual_output, 2);
            reference.process(reference_output, 2);
            require(actual_output == reference_output,
                    "Auto Depth profile did not apply its documented project scaling");
        }
    }

    tabletfx::ManualThruZeroFlangerParameters parameters;
    parameters.mode = tabletfx::ThruZeroMode::Auto;
    parameters.lfo_waveform = tabletfx::ThruZeroLfoWaveform::Triangle;
    parameters.lfo_rate_hz = 8.0F;
    parameters.lfo_depth = 10.0F;
    parameters.auto_depth = tabletfx::FlangerAutoDepth::High;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;
    auto off_parameters = parameters;
    off_parameters.auto_depth = tabletfx::FlangerAutoDepth::Off;
    tabletfx::ManualThruZeroFlanger adjusted(48000.0F, 2, parameters);
    tabletfx::ManualThruZeroFlanger unadjusted(48000.0F, 2, off_parameters);
    std::array<float, 4096> source{};
    for (std::size_t frame = 0; frame < source.size() / 2; ++frame) {
        const float sample = 0.3F * std::sin(
            6.28318530717958647692F * 221.0F *
            static_cast<float>(frame) / 48000.0F);
        source[frame * 2] = sample;
        source[frame * 2 + 1] = sample;
    }
    auto adjusted_output = source;
    auto unadjusted_output = source;
    adjusted.process(adjusted_output, 2);
    unadjusted.process(unadjusted_output, 2);
    double profile_difference = 0.0;
    for (std::size_t sample = 0; sample < source.size(); ++sample) {
        const double difference = adjusted_output[sample] - unadjusted_output[sample];
        profile_difference += difference * difference;
    }
    require(profile_difference > 1.0e-6,
            "High Auto Depth should alter the maximum-rate modulation depth");

    tabletfx::ManualThruZeroFlanger whole(48000.0F, 2, parameters);
    tabletfx::ManualThruZeroFlanger chunks(48000.0F, 2, parameters);
    auto whole_output = source;
    auto chunks_output = source;
    whole.process(whole_output, 2);
    for (std::size_t offset = 0; offset < chunks_output.size();) {
        const std::size_t count = std::min<std::size_t>(126, chunks_output.size() - offset);
        chunks.process(std::span<float>(chunks_output.data() + offset, count), 2);
        offset += count;
    }
    require(whole_output == chunks_output,
            "Auto Depth output changed with callback partitioning");
}

void test_tempo_sync_uses_project_tap_divisions() {
    using tabletfx::DelayDivision;
    constexpr std::array divisions{
        std::pair{DelayDivision::whole, 0.5F},
        std::pair{DelayDivision::dotted_quarter, 4.0F / 3.0F},
        std::pair{DelayDivision::quarter, 2.0F},
        std::pair{DelayDivision::eighth, 4.0F},
        std::pair{DelayDivision::sixteenth, 8.0F},
    };

    std::array<float, 4096> source{};
    for (std::size_t frame = 0; frame < source.size() / 2; ++frame) {
        const float sample = 0.3F * std::sin(
            6.28318530717958647692F * 337.0F *
            static_cast<float>(frame) / 48000.0F);
        source[frame * 2] = sample;
        source[frame * 2 + 1] = sample * 0.83F;
    }

    for (const auto [division, expected_rate_hz] : divisions) {
        tabletfx::ManualThruZeroFlangerParameters synchronized;
        synchronized.mode = tabletfx::ThruZeroMode::Auto;
        synchronized.lfo_waveform = tabletfx::ThruZeroLfoWaveform::Triangle;
        synchronized.lfo_rate_hz = 0.25F;
        synchronized.tempo_sync = true;
        synchronized.tempo_bpm = 120.0F;
        synchronized.tap_division = division;
        synchronized.lfo_depth = 7.0F;
        synchronized.auto_depth = tabletfx::FlangerAutoDepth::High;
        synchronized.mix = 1.0F;
        synchronized.smoothing_ms = 0.0F;

        auto free_rate = synchronized;
        free_rate.tempo_sync = false;
        free_rate.lfo_rate_hz = expected_rate_hz;

        tabletfx::ManualThruZeroFlanger synced(48000.0F, 2, synchronized);
        tabletfx::ManualThruZeroFlanger manual(48000.0F, 2, free_rate);
        auto synced_output = source;
        auto manual_output = source;
        synced.process(synced_output, 2);
        manual.process(manual_output, 2);
        float maximum_difference = 0.0F;
        for (std::size_t sample = 0; sample < synced_output.size(); ++sample) {
            maximum_difference = std::max(
                maximum_difference,
                std::abs(synced_output[sample] - manual_output[sample]));
        }
        require(maximum_difference < 1.0e-5F,
                "tempo division did not produce the equivalent free LFO rate");
    }

    tabletfx::ManualThruZeroFlangerParameters invalid;
    invalid.mode = tabletfx::ThruZeroMode::Auto;
    invalid.tempo_sync = true;
    invalid.tempo_bpm = std::numeric_limits<float>::quiet_NaN();
    invalid.tap_division = static_cast<DelayDivision>(255);
    invalid.smoothing_ms = 0.0F;
    auto safe_default = invalid;
    safe_default.tempo_bpm = 120.0F;
    safe_default.tap_division = DelayDivision::quarter;
    tabletfx::ManualThruZeroFlanger sanitized(48000.0F, 2, invalid);
    tabletfx::ManualThruZeroFlanger reference(48000.0F, 2, safe_default);
    auto sanitized_output = source;
    auto reference_output = source;
    sanitized.process(sanitized_output, 2);
    reference.process(reference_output, 2);
    require(sanitized_output == reference_output,
            "invalid synced tempo/division did not fall back to safe defaults");
}

void test_documented_controls_and_project_bounds() {
    tabletfx::ManualThruZeroFlanger flanger;
    const auto defaults = flanger.parameters();
    require(flanger.id() == "manual-thru-zero-flanger",
            "manual through-zero flanger ID changed");
    require(defaults.minimum_time_ms == 0.34F && defaults.maximum_time_ms == 8.0F &&
                defaults.manual == 5.0F && defaults.dry_delay_position == 0.5F &&
                defaults.feedback_percent == 0.0F &&
                defaults.phase_reverse == tabletfx::FlangerPhaseReverse::Both &&
                defaults.mode == tabletfx::ThruZeroMode::Manual &&
                defaults.lfo_rate_hz == 0.25F && defaults.lfo_depth == 5.0F &&
                !defaults.tempo_sync && defaults.tempo_bpm == 120.0F &&
                defaults.tap_division == tabletfx::DelayDivision::quarter &&
                defaults.lfo_quantize_steps == 0U &&
                defaults.auto_depth == tabletfx::FlangerAutoDepth::Off &&
                defaults.lfo_waveform == tabletfx::ThruZeroLfoWaveform::Sine &&
                defaults.lfo_high_cut_hz == 50.0F &&
                !defaults.lfo_bypass_reset &&
                defaults.lfo_phase_degrees == 180.0F &&
                defaults.vco_response == tabletfx::FlangerVcoResponse::Linear &&
                defaults.vco_exponent == 1.0F &&
                defaults.mix == 0.5F && defaults.smoothing_ms == 10.0F &&
                defaults.bass_focus_amount == 0.0F,
            "project-authored through-zero defaults changed");
    require(flanger.current_wet_time_ms() == flanger.current_dry_time_ms(),
            "default Manual and Dry Delay positions should meet at the zero point");
    require(flanger.maximum_path_latency_frames() == 384U,
            "reported 8 ms maximum path delay is inaccurate at 48 kHz");

    tabletfx::ManualThruZeroFlangerParameters parameters;
    parameters.minimum_time_ms = -1.0F;
    parameters.maximum_time_ms = 200.0F;
    parameters.manual = 100.0F;
    parameters.dry_delay_position = -2.0F;
    parameters.feedback_percent = 200.0F;
    parameters.phase_reverse = static_cast<tabletfx::FlangerPhaseReverse>(99);
    parameters.mode = static_cast<tabletfx::ThruZeroMode>(99);
    parameters.lfo_waveform = static_cast<tabletfx::ThruZeroLfoWaveform>(99);
    parameters.lfo_rate_hz = 99.0F;
    parameters.lfo_depth = -1.0F;
    parameters.lfo_high_cut_hz = 99.0F;
    parameters.lfo_phase_degrees = 400.0F;
    parameters.vco_response = static_cast<tabletfx::FlangerVcoResponse>(99);
    parameters.auto_depth = static_cast<tabletfx::FlangerAutoDepth>(99);
    parameters.vco_exponent = 99.0F;
    parameters.mix = -1.0F;
    parameters.smoothing_ms = 2000.0F;
    parameters.bass_focus_amount = 2.0F;
    flanger.set_parameters(parameters);
    const auto bounded = flanger.parameters();
    require(bounded.minimum_time_ms == 0.34F && bounded.maximum_time_ms == 20.0F &&
                bounded.manual == 10.0F && bounded.dry_delay_position == 0.0F &&
                bounded.feedback_percent == 100.0F &&
                bounded.phase_reverse == tabletfx::FlangerPhaseReverse::Both &&
                bounded.mode == tabletfx::ThruZeroMode::Manual &&
                bounded.lfo_waveform == tabletfx::ThruZeroLfoWaveform::Sine &&
                bounded.lfo_rate_hz == 8.0F && bounded.lfo_depth == 0.0F &&
                bounded.lfo_high_cut_hz == 50.0F &&
                bounded.lfo_phase_degrees == 360.0F &&
                bounded.vco_response == tabletfx::FlangerVcoResponse::Linear &&
                bounded.auto_depth == tabletfx::FlangerAutoDepth::Off &&
                bounded.vco_exponent == 4.0F &&
                bounded.mix == 0.0F && bounded.smoothing_ms == 1000.0F &&
                bounded.bass_focus_amount == 1.0F,
            "through-zero parameter bounds or invalid enum fallback changed");

    parameters = {};
    parameters.lfo_waveform = tabletfx::ThruZeroLfoWaveform::Square;
    flanger.set_parameters(parameters);
    require(flanger.parameters().lfo_waveform ==
                tabletfx::ThruZeroLfoWaveform::Square,
            "project-authored Square LFO waveform should be accepted");

    parameters = {};
    parameters.minimum_time_ms = 19.999F;
    parameters.maximum_time_ms = 0.34F;
    parameters.manual = std::numeric_limits<float>::quiet_NaN();
    parameters.dry_delay_position = std::numeric_limits<float>::infinity();
    parameters.feedback_percent = -std::numeric_limits<float>::infinity();
    parameters.mode = tabletfx::ThruZeroMode::Auto;
    parameters.lfo_rate_hz = std::numeric_limits<float>::quiet_NaN();
    parameters.lfo_depth = std::numeric_limits<float>::infinity();
    parameters.lfo_quantize_steps = 1U;
    parameters.lfo_high_cut_hz = std::numeric_limits<float>::quiet_NaN();
    parameters.lfo_phase_degrees = -std::numeric_limits<float>::infinity();
    parameters.vco_response = tabletfx::FlangerVcoResponse::Exponential;
    parameters.vco_exponent = std::numeric_limits<float>::quiet_NaN();
    parameters.mix = std::numeric_limits<float>::quiet_NaN();
    parameters.smoothing_ms = std::numeric_limits<float>::quiet_NaN();
    parameters.bass_focus_amount = std::numeric_limits<float>::quiet_NaN();
    flanger.set_parameters(parameters);
    const auto finite = flanger.parameters();
    require(finite.minimum_time_ms == 19.99F && finite.maximum_time_ms == 20.0F &&
                finite.manual == 5.0F && finite.dry_delay_position == 0.5F &&
                finite.feedback_percent == 0.0F &&
                finite.mode == tabletfx::ThruZeroMode::Auto &&
                finite.lfo_rate_hz == 0.25F && finite.lfo_depth == 5.0F &&
                finite.lfo_quantize_steps == 0U &&
                finite.lfo_high_cut_hz == 50.0F &&
                finite.lfo_phase_degrees == 180.0F && finite.mix == 0.5F &&
                finite.vco_response == tabletfx::FlangerVcoResponse::Exponential &&
                finite.auto_depth == tabletfx::FlangerAutoDepth::Off &&
                finite.vco_exponent == 1.0F &&
                finite.smoothing_ms == 10.0F &&
                finite.bass_focus_amount == 0.0F,
            "invalid through-zero parameters did not fall back to bounded values");

    parameters.vco_exponent = 0.0F;
    parameters.lfo_high_cut_hz = 0.0F;
    flanger.set_parameters(parameters);
    require(flanger.parameters().vco_exponent == 0.25F &&
                flanger.parameters().lfo_high_cut_hz == 1.0F,
            "project-authored VCO or LFO High Cut lower bound changed");
    parameters.lfo_quantize_steps = 255U;
    flanger.set_parameters(parameters);
    require(flanger.parameters().lfo_quantize_steps == 16U,
            "LFO Quantize Steps must cap at the project-authored maximum of 16");
    test_auto_depth_profiles();
}

void test_vco_response_curves_and_neutral_exponent() {
    const auto sweep_time = [](tabletfx::FlangerVcoResponse response,
                               float exponent) {
        tabletfx::ManualThruZeroFlangerParameters parameters;
        parameters.minimum_time_ms = 2.0F;
        parameters.maximum_time_ms = 6.0F;
        parameters.manual = 5.0F;
        parameters.mode = tabletfx::ThruZeroMode::Auto;
        parameters.lfo_rate_hz = 1.0F;
        parameters.lfo_depth = 10.0F;
        parameters.lfo_waveform = tabletfx::ThruZeroLfoWaveform::Sine;
        parameters.vco_response = response;
        parameters.vco_exponent = exponent;
        parameters.mix = 0.0F;
        parameters.smoothing_ms = 0.0F;
        tabletfx::ManualThruZeroFlanger flanger(8000.0F, 1, parameters);
        std::array<float, 1000> phase_advance{};
        flanger.process(phase_advance, 1);
        return flanger.current_wet_time_ms();
    };

    constexpr float kPi = 3.14159265358979323846F;
    const float linear_position = 0.5F + 0.5F * std::sin(kPi * 0.25F);
    const float linear_time = 2.0F + 4.0F * linear_position;
    const float square_time = 2.0F + 4.0F * linear_position * linear_position;
    const float exponential_lower_time = 2.0F + 4.0F * std::sqrt(linear_position);
    require(std::abs(sweep_time(tabletfx::FlangerVcoResponse::Linear, 1.0F) -
                     linear_time) < 1.0e-4F,
            "Linear VCO response changed the normalized sweep mapping");
    require(std::abs(sweep_time(tabletfx::FlangerVcoResponse::Exponential, 2.0F) -
                     square_time) < 1.0e-4F,
            "Exponential VCO response does not apply the project exponent");
    require(std::abs(sweep_time(tabletfx::FlangerVcoResponse::Exponential, 0.5F) -
                     exponential_lower_time) < 1.0e-4F,
            "Exponent below one should favor longer-delay sweep positions");
    require(std::abs(sweep_time(tabletfx::FlangerVcoResponse::SquareLaw, 1.0F) -
                     square_time) < 1.0e-4F &&
                std::abs(sweep_time(tabletfx::FlangerVcoResponse::SquareLaw, 4.0F) -
                         square_time) < 1.0e-4F,
            "Square-Law must square the sweep position and ignore Exponent");

    tabletfx::ManualThruZeroFlangerParameters linear_parameters;
    linear_parameters.mode = tabletfx::ThruZeroMode::Auto;
    linear_parameters.lfo_rate_hz = 1.3F;
    linear_parameters.lfo_depth = 8.0F;
    linear_parameters.vco_response = tabletfx::FlangerVcoResponse::Linear;
    tabletfx::ManualThruZeroFlangerParameters neutral_parameters = linear_parameters;
    neutral_parameters.vco_response = tabletfx::FlangerVcoResponse::Exponential;
    neutral_parameters.vco_exponent = 1.0F;
    tabletfx::ManualThruZeroFlanger linear(48000.0F, 1, linear_parameters);
    tabletfx::ManualThruZeroFlanger neutral(48000.0F, 1, neutral_parameters);
    std::array<float, 2048> source{};
    for (std::size_t frame = 0; frame < source.size(); ++frame) {
        source[frame] = 0.3F * std::sin(
            6.28318530717958647692F * 317.0F * static_cast<float>(frame) / 48000.0F);
    }
    auto linear_output = source;
    auto neutral_output = source;
    linear.process(linear_output, 1);
    neutral.process(neutral_output, 1);
    require(linear_output == neutral_output,
            "Exponential Exponent=1.0 must preserve the linear samples exactly");
}

void test_off_auto_and_lfo_waveforms() {
    tabletfx::ManualThruZeroFlangerParameters parameters;
    parameters.minimum_time_ms = 2.0F;
    parameters.maximum_time_ms = 6.0F;
    parameters.manual = 5.0F;
    parameters.dry_delay_position = 0.5F;
    parameters.phase_reverse = tabletfx::FlangerPhaseReverse::None;
    parameters.mix = 0.5F;
    parameters.smoothing_ms = 0.0F;

    parameters.mode = tabletfx::ThruZeroMode::Off;
    tabletfx::ManualThruZeroFlanger normal_flanger(8000.0F, 1, parameters);
    std::array<float, 96> immediate_dry{};
    immediate_dry[0] = 1.0F;
    normal_flanger.process(immediate_dry, 1);
    require(std::abs(immediate_dry[0] - 0.5F) < 1.0e-6F &&
                std::abs(immediate_dry[16]) < 1.0e-6F &&
                std::abs(immediate_dry[32] - 0.5F) < 0.03F,
            "Off mode should use an immediate dry path and retain the wet flanger delay; got " +
                std::to_string(immediate_dry[0]) + "/" +
                std::to_string(immediate_dry[16]) + "/" +
                std::to_string(immediate_dry[32]));

    parameters.mode = tabletfx::ThruZeroMode::Auto;
    parameters.lfo_rate_hz = 1.0F;
    parameters.lfo_depth = 10.0F;
    parameters.mix = 1.0F;
    parameters.phase_reverse = tabletfx::FlangerPhaseReverse::Both;
    tabletfx::ManualThruZeroFlanger auto_sine(8000.0F, 1, parameters);
    parameters.mode = tabletfx::ThruZeroMode::Manual;
    tabletfx::ManualThruZeroFlanger manual(8000.0F, 1, parameters);
    std::array<float, 8192> source{};
    for (std::size_t frame = 0; frame < source.size(); ++frame) {
        source[frame] = 0.4F * std::sin(
            6.28318530717958647692F * 713.0F * static_cast<float>(frame) / 8000.0F);
    }
    auto auto_output = source;
    auto manual_output = source;
    auto_sine.process(auto_output, 1);
    manual.process(manual_output, 1);
    const auto sine_output = auto_output;
    double auto_manual_difference = 0.0;
    for (std::size_t frame = 0; frame < source.size(); ++frame) {
        const double difference = auto_output[frame] - manual_output[frame];
        auto_manual_difference += difference * difference;
    }
    require(auto_manual_difference > 1.0,
            "Auto mode must sweep the wet delay across the manual position");

    parameters.lfo_waveform = tabletfx::ThruZeroLfoWaveform::Triangle;
    parameters.mode = tabletfx::ThruZeroMode::Auto;
    tabletfx::ManualThruZeroFlanger auto_triangle(8000.0F, 1, parameters);
    auto_output = source;
    auto_triangle.process(auto_output, 1);
    double waveform_difference = 0.0;
    for (std::size_t frame = 0; frame < source.size(); ++frame) {
        const double difference = auto_output[frame] - sine_output[frame];
        waveform_difference += difference * difference;
    }
    require(waveform_difference > 1.0,
            "Sine and Triangle waveforms should produce distinct Auto sweeps");

    parameters.lfo_waveform = tabletfx::ThruZeroLfoWaveform::Square;
    tabletfx::ManualThruZeroFlanger auto_square(8000.0F, 1, parameters);
    auto_output = source;
    auto_square.process(auto_output, 1);
    double square_difference = 0.0;
    for (std::size_t frame = 0; frame < source.size(); ++frame) {
        require(std::isfinite(auto_output[frame]),
                "Square LFO output must remain finite");
        const double difference = auto_output[frame] - sine_output[frame];
        square_difference += difference * difference;
    }
    require(square_difference > 1.0,
            "Square and Sine waveforms should produce distinct Auto sweeps");

    tabletfx::ManualThruZeroFlangerParameters stereo_parameters = parameters;
    stereo_parameters.lfo_waveform = tabletfx::ThruZeroLfoWaveform::Sine;
    stereo_parameters.lfo_phase_degrees = 0.0F;
    stereo_parameters.vco_response = tabletfx::FlangerVcoResponse::Exponential;
    stereo_parameters.vco_exponent = 2.0F;
    tabletfx::ManualThruZeroFlanger in_phase(8000.0F, 2, stereo_parameters);
    stereo_parameters.lfo_phase_degrees = 180.0F;
    tabletfx::ManualThruZeroFlanger opposite_phase(8000.0F, 2, stereo_parameters);
    std::array<float, 8192> stereo_source{};
    for (std::size_t frame = 0; frame < stereo_source.size() / 2; ++frame) {
        const float sample = 0.4F * std::sin(
            6.28318530717958647692F * 713.0F * static_cast<float>(frame) / 8000.0F);
        stereo_source[frame * 2] = sample;
        stereo_source[frame * 2 + 1] = sample;
    }
    auto in_phase_output = stereo_source;
    auto opposite_phase_output = stereo_source;
    in_phase.process(in_phase_output, 2);
    opposite_phase.process(opposite_phase_output, 2);
    double stereo_phase_difference = 0.0;
    for (std::size_t sample = 0; sample < stereo_source.size(); sample += 2) {
        const double difference =
            (in_phase_output[sample] - in_phase_output[sample + 1]) -
            (opposite_phase_output[sample] - opposite_phase_output[sample + 1]);
        stereo_phase_difference += difference * difference;
    }
    require(stereo_phase_difference > 0.1,
            "LFO phase should alter the relative stereo sweep");
}

void test_lfo_high_cut_smoothing_and_reset() {
    const auto sweep_excursion = [](tabletfx::ThruZeroLfoWaveform waveform,
                                    float high_cut_hz) {
        tabletfx::ManualThruZeroFlangerParameters parameters;
        parameters.minimum_time_ms = 2.0F;
        parameters.maximum_time_ms = 6.0F;
        parameters.mode = tabletfx::ThruZeroMode::Auto;
        parameters.lfo_rate_hz = 2.0F;
        parameters.lfo_depth = 10.0F;
        parameters.lfo_waveform = waveform;
        parameters.lfo_high_cut_hz = high_cut_hz;
        parameters.smoothing_ms = 0.0F;
        tabletfx::ManualThruZeroFlanger flanger(8000.0F, 1, parameters);
        std::array<float, 1> sample{};
        float minimum = std::numeric_limits<float>::infinity();
        float maximum = -std::numeric_limits<float>::infinity();
        for (std::size_t frame = 0; frame < 8000; ++frame) {
            flanger.process(sample, 1);
            const float wet_time = flanger.current_wet_time_ms();
            minimum = std::min(minimum, wet_time);
            maximum = std::max(maximum, wet_time);
        }
        return maximum - minimum;
    };

    const float unfiltered_excursion = sweep_excursion(
        tabletfx::ThruZeroLfoWaveform::Triangle, 50.0F);
    const float filtered_excursion = sweep_excursion(
        tabletfx::ThruZeroLfoWaveform::Triangle, 1.0F);
    require(filtered_excursion < unfiltered_excursion * 0.7F,
            "lower LFO High Cut should smooth the Triangle sweep excursion");
    const float square_unfiltered_excursion = sweep_excursion(
        tabletfx::ThruZeroLfoWaveform::Square, 50.0F);
    const float square_filtered_excursion = sweep_excursion(
        tabletfx::ThruZeroLfoWaveform::Square, 1.0F);
    require(square_filtered_excursion < square_unfiltered_excursion * 0.95F,
            "lower LFO High Cut should damp sharp Square transitions (" +
                std::to_string(square_filtered_excursion) + " vs " +
                std::to_string(square_unfiltered_excursion) + ")");

    tabletfx::ManualThruZeroFlangerParameters parameters;
    parameters.mode = tabletfx::ThruZeroMode::Auto;
    parameters.lfo_rate_hz = 2.0F;
    parameters.lfo_depth = 10.0F;
    parameters.lfo_waveform = tabletfx::ThruZeroLfoWaveform::Triangle;
    parameters.lfo_high_cut_hz = 1.0F;
    parameters.smoothing_ms = 0.0F;
    tabletfx::ManualThruZeroFlanger resettable(8000.0F, 1, parameters);
    std::array<float, 512> warmup{};
    warmup.fill(0.2F);
    resettable.process(warmup, 1);
    resettable.reset();

    tabletfx::ManualThruZeroFlanger fresh(8000.0F, 1, parameters);
    std::array<float, 512> after_reset{};
    for (std::size_t frame = 0; frame < after_reset.size(); ++frame) {
        after_reset[frame] = 0.3F * std::sin(
            6.28318530717958647692F * 317.0F * static_cast<float>(frame) / 8000.0F);
    }
    auto from_fresh = after_reset;
    resettable.process(after_reset, 1);
    fresh.process(from_fresh, 1);
    require(after_reset == from_fresh,
            "reset LFO High Cut state differs from a fresh instance");
}

void test_lfo_bypass_free_run_and_reset_on_enable() {
    tabletfx::ManualThruZeroFlangerParameters parameters;
    parameters.minimum_time_ms = 2.0F;
    parameters.maximum_time_ms = 6.0F;
    parameters.mode = tabletfx::ThruZeroMode::Auto;
    parameters.lfo_rate_hz = 2.0F;
    parameters.lfo_depth = 10.0F;
    parameters.lfo_waveform = tabletfx::ThruZeroLfoWaveform::Sine;
    parameters.lfo_high_cut_hz = 50.0F;
    parameters.lfo_phase_degrees = 0.0F;
    parameters.smoothing_ms = 0.0F;

    tabletfx::ManualThruZeroFlanger free_running(8000.0F, 1, parameters);
    tabletfx::ManualThruZeroFlanger fresh(8000.0F, 1, parameters);
    require(!free_running.parameters().lfo_bypass_reset,
            "LFO Bypass Reset must default off");
    const float initial_wet_time = free_running.current_wet_time_ms();
    const std::size_t path_latency = free_running.maximum_path_latency_frames();

    std::array<float, 1000> bypass_audio{};
    for (std::size_t frame = 0; frame < bypass_audio.size(); ++frame) {
        bypass_audio[frame] = 0.2F * std::sin(
            6.28318530717958647692F * 317.0F *
            static_cast<float>(frame) / 8000.0F);
    }
    const auto original_bypass_audio = bypass_audio;
    free_running.process_bypassed(bypass_audio, 1);
    require(bypass_audio == original_bypass_audio,
            "bypassed LFO processing must pass audio through without added latency");
    require(std::abs(free_running.current_wet_time_ms() - initial_wet_time) > 1.0F,
            "default-off LFO Bypass Reset should free-run during bypass");
    require(free_running.maximum_path_latency_frames() == path_latency,
            "bypass LFO phase advancement changed the configured audio path latency");

    std::array<float, 512> resumed_input{};
    for (std::size_t frame = 0; frame < resumed_input.size(); ++frame) {
        resumed_input[frame] = 0.2F * std::sin(
            6.28318530717958647692F * 317.0F *
            static_cast<float>(frame) / 8000.0F);
    }
    auto resumed_output = resumed_input;
    auto fresh_output = resumed_input;
    free_running.process(resumed_output, 1);
    fresh.process(fresh_output, 1);
    require(resumed_output != fresh_output,
            "default-off LFO Bypass Reset should retain the free-running phase on enable");

    free_running.process_bypassed(bypass_audio, 1);
    free_running.reset();
    tabletfx::ManualThruZeroFlanger reset_reference(8000.0F, 1, parameters);
    auto after_reset = resumed_input;
    auto fresh_after_reset = resumed_input;
    free_running.process(after_reset, 1);
    reset_reference.process(fresh_after_reset, 1);
    require(after_reset == fresh_after_reset,
            "full reset must clear bypass history and restore the initial LFO phase");

    parameters.lfo_bypass_reset = true;
    tabletfx::ManualThruZeroFlanger reset_on_enable(8000.0F, 1, parameters);
    tabletfx::ManualThruZeroFlanger enabled_reference(8000.0F, 1, parameters);
    const float reset_option_start = reset_on_enable.current_wet_time_ms();
    bypass_audio = original_bypass_audio;
    reset_on_enable.process_bypassed(bypass_audio, 1);
    require(bypass_audio == original_bypass_audio &&
                std::abs(reset_on_enable.current_wet_time_ms() - reset_option_start) >
                    1.0F,
            "enabled LFO Bypass Reset should still free-run while bypassed");
    auto enabled_output = resumed_input;
    auto reference_output = resumed_input;
    reset_on_enable.process(enabled_output, 1);
    enabled_reference.process(reference_output, 1);
    require(enabled_output == reference_output,
            "LFO Bypass Reset should restart at the project-selected 0-degree phase on enable");
}

void test_lfo_quantize_steps() {
    tabletfx::ManualThruZeroFlangerParameters parameters;
    parameters.minimum_time_ms = 1.0F;
    parameters.maximum_time_ms = 5.0F;
    parameters.manual = 5.0F;
    parameters.phase_reverse = tabletfx::FlangerPhaseReverse::None;
    parameters.mode = tabletfx::ThruZeroMode::Auto;
    parameters.lfo_rate_hz = 1.0F;
    parameters.lfo_depth = 10.0F;
    parameters.lfo_waveform = tabletfx::ThruZeroLfoWaveform::Sine;
    parameters.lfo_high_cut_hz = 50.0F;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;

    std::array<float, 4096> source{};
    for (std::size_t frame = 0; frame < source.size(); ++frame) {
        source[frame] = 0.35F * std::sin(
            6.28318530717958647692F * 317.0F *
            static_cast<float>(frame) / 8000.0F);
    }

    tabletfx::ManualThruZeroFlanger smooth(8000.0F, 1, parameters);
    auto smooth_output = source;
    smooth.process(smooth_output, 1);
    constexpr std::array<std::uint8_t, 4U> quantize_steps{2U, 4U, 8U, 16U};
    for (std::uint8_t steps : quantize_steps) {
        auto stepped_parameters = parameters;
        stepped_parameters.lfo_quantize_steps = steps;
        tabletfx::ManualThruZeroFlanger stepped(8000.0F, 1, stepped_parameters);
        auto stepped_output = source;
        stepped.process(stepped_output, 1);
        double difference = 0.0;
        for (std::size_t sample = 0; sample < source.size(); ++sample) {
            const double delta = stepped_output[sample] - smooth_output[sample];
            difference += delta * delta;
        }
        require(difference > 0.01,
                "nonzero LFO Quantize Steps should create a stepped sweep");
    }

    auto explicit_off_parameters = parameters;
    explicit_off_parameters.lfo_quantize_steps = 0U;
    tabletfx::ManualThruZeroFlanger explicit_off(8000.0F, 1,
                                                  explicit_off_parameters);
    auto explicit_off_output = source;
    explicit_off.process(explicit_off_output, 1);
    require(explicit_off_output == smooth_output,
            "Quantize Steps Off must preserve the smooth LFO output exactly");

    auto manual_smooth_parameters = parameters;
    manual_smooth_parameters.mode = tabletfx::ThruZeroMode::Manual;
    auto manual_stepped_parameters = manual_smooth_parameters;
    manual_stepped_parameters.lfo_quantize_steps = 16U;
    tabletfx::ManualThruZeroFlanger manual_smooth(8000.0F, 1,
                                                   manual_smooth_parameters);
    tabletfx::ManualThruZeroFlanger manual_stepped(8000.0F, 1,
                                                   manual_stepped_parameters);
    auto manual_smooth_output = source;
    auto manual_stepped_output = source;
    manual_smooth.process(manual_smooth_output, 1);
    manual_stepped.process(manual_stepped_output, 1);
    require(manual_smooth_output == manual_stepped_output,
            "LFO quantization must not alter the Manual position mode");

    std::array<float, 8192> stereo_source{};
    for (std::size_t frame = 0; frame < stereo_source.size() / 2U; ++frame) {
        const float sample = 0.35F * std::sin(
            6.28318530717958647692F * 317.0F *
            static_cast<float>(frame) / 8000.0F);
        stereo_source[frame * 2U] = sample;
        stereo_source[frame * 2U + 1U] = sample;
    }
    auto stereo_parameters = parameters;
    stereo_parameters.lfo_quantize_steps = 8U;
    stereo_parameters.lfo_phase_degrees = 180.0F;
    tabletfx::ManualThruZeroFlanger sine_stereo(8000.0F, 2,
                                                 stereo_parameters);
    auto sine_output = stereo_source;
    sine_stereo.process(sine_output, 2);
    double channel_difference = 0.0;
    for (std::size_t frame = 0; frame < stereo_source.size(); frame += 2U) {
        const double delta = sine_output[frame] - sine_output[frame + 1U];
        channel_difference += delta * delta;
    }
    require(channel_difference > 0.01,
            "stereo phase offsets should maintain independent quantized LFO bins");

    stereo_parameters.lfo_waveform = tabletfx::ThruZeroLfoWaveform::Triangle;
    tabletfx::ManualThruZeroFlanger triangle_stereo(8000.0F, 2,
                                                     stereo_parameters);
    auto triangle_output = stereo_source;
    triangle_stereo.process(triangle_output, 2);
    double waveform_difference = 0.0;
    for (std::size_t sample = 0; sample < stereo_source.size(); ++sample) {
        const double delta = triangle_output[sample] - sine_output[sample];
        waveform_difference += delta * delta;
    }
    require(waveform_difference > 0.01,
            "quantized Sine and Triangle waveforms should produce distinct sweeps");

    auto chunked_parameters = parameters;
    chunked_parameters.lfo_quantize_steps = 4U;
    tabletfx::ManualThruZeroFlanger whole(8000.0F, 2, chunked_parameters);
    tabletfx::ManualThruZeroFlanger chunks(8000.0F, 2, chunked_parameters);
    auto whole_output = stereo_source;
    auto chunks_output = stereo_source;
    whole.process(whole_output, 2);
    for (std::size_t offset = 0; offset < chunks_output.size();) {
        const std::size_t count =
            std::min<std::size_t>(126U, chunks_output.size() - offset);
        chunks.process(std::span<float>(chunks_output.data() + offset, count), 2);
        offset += count;
    }
    require(whole_output == chunks_output,
            "quantized LFO output changed with callback partitioning");

    tabletfx::ManualThruZeroFlanger resettable(8000.0F, 2, chunked_parameters);
    std::array<float, 1024> advance{};
    resettable.process(advance, 2);
    resettable.reset();
    tabletfx::ManualThruZeroFlanger reset_reference(8000.0F, 2,
                                                    chunked_parameters);
    auto reset_output = stereo_source;
    auto reference_output = stereo_source;
    resettable.process(reset_output, 2);
    reset_reference.process(reference_output, 2);
    require(reset_output == reference_output,
            "reset must clear quantized LFO phase and per-channel bins");

    auto free_running_parameters = chunked_parameters;
    free_running_parameters.lfo_rate_hz = 4.0F;
    free_running_parameters.lfo_bypass_reset = false;
    tabletfx::ManualThruZeroFlanger free_running(8000.0F, 1,
                                                 free_running_parameters);
    const float initial_position = free_running.current_wet_time_ms();
    std::array<float, 1500> bypassed{};
    const auto unchanged_bypass = bypassed;
    free_running.process_bypassed(bypassed, 1);
    require(bypassed == unchanged_bypass,
            "bypassed quantized flanger must pass audio through unchanged");
    require(std::abs(free_running.current_wet_time_ms() - initial_position) > 0.1F,
            "quantized LFO phase should continue through bypass when reset is off: " +
                std::to_string(initial_position) + " -> " +
                std::to_string(free_running.current_wet_time_ms()));

    std::array<float, 1024> non_finite_source{};
    non_finite_source[0] = std::numeric_limits<float>::quiet_NaN();
    non_finite_source[1] = std::numeric_limits<float>::infinity();
    auto finite_parameters = parameters;
    finite_parameters.lfo_quantize_steps = 16U;
    tabletfx::ManualThruZeroFlanger finite_flanger(8000.0F, 1,
                                                   finite_parameters);
    finite_flanger.process(non_finite_source, 1);
    for (float sample : non_finite_source) {
        require(std::isfinite(sample),
                "quantized LFO processing must retain finite output recovery");
    }
}

void test_manual_sweep_crosses_delayed_dry_path() {
    tabletfx::ManualThruZeroFlangerParameters parameters;
    parameters.minimum_time_ms = 2.0F;
    parameters.maximum_time_ms = 6.0F;
    parameters.manual = 0.0F;
    parameters.dry_delay_position = 0.5F;
    parameters.feedback_percent = 0.0F;
    parameters.phase_reverse = tabletfx::FlangerPhaseReverse::Both;
    parameters.mix = 0.5F;
    parameters.smoothing_ms = 0.0F;

    tabletfx::ManualThruZeroFlanger wet_leads(8000.0F, 1, parameters);
    std::array<float, 96> lead_impulse{};
    lead_impulse[0] = 1.0F;
    wet_leads.process(lead_impulse, 1);
    require(std::abs(lead_impulse[16] + 0.5F) < 1.0e-6F &&
                std::abs(lead_impulse[32] - 0.5F) < 1.0e-6F,
            "Manual endpoint should put the wet tap before the delayed dry tap");

    parameters.manual = 10.0F;
    tabletfx::ManualThruZeroFlanger wet_trails(8000.0F, 1, parameters);
    std::array<float, 96> trail_impulse{};
    trail_impulse[0] = 1.0F;
    wet_trails.process(trail_impulse, 1);
    require(std::abs(trail_impulse[32] - 0.5F) < 1.0e-6F &&
                std::abs(trail_impulse[48] + 0.5F) < 1.0e-6F,
            "Manual endpoint should put the wet tap after the delayed dry tap");
}

void test_zero_point_cancellation_and_phase_choices() {
    tabletfx::ManualThruZeroFlangerParameters parameters;
    parameters.minimum_time_ms = 2.0F;
    parameters.maximum_time_ms = 6.0F;
    parameters.manual = 5.0F;
    parameters.dry_delay_position = 0.5F;
    parameters.feedback_percent = 0.0F;
    parameters.phase_reverse = tabletfx::FlangerPhaseReverse::Both;
    parameters.mix = 0.5F;
    parameters.smoothing_ms = 0.0F;
    tabletfx::ManualThruZeroFlanger cancelling(8000.0F, 1, parameters);
    std::array<float, 256> steady{};
    steady.fill(0.25F);
    cancelling.process(steady, 1);
    require(std::all_of(steady.begin() + 64, steady.end(),
                        [](float value) { return std::abs(value) < 1.0e-7F; }),
            "matched delayed paths with opposite phase should cancel at the zero point");

    parameters.phase_reverse = tabletfx::FlangerPhaseReverse::None;
    tabletfx::ManualThruZeroFlanger reinforcing(8000.0F, 1, parameters);
    steady.fill(0.25F);
    reinforcing.process(steady, 1);
    require(std::all_of(steady.begin() + 64, steady.end(),
                        [](float value) { return std::abs(value - 0.25F) < 1.0e-7F; }),
            "matched delayed paths without phase reversal should reinforce");
}

void test_feedback_is_bounded_and_polarity_controlled() {
    for (const float polarity : {100.0F, -100.0F}) {
        tabletfx::ManualThruZeroFlangerParameters parameters;
        parameters.minimum_time_ms = 2.0F;
        parameters.maximum_time_ms = 6.0F;
        parameters.manual = 0.0F;
        parameters.dry_delay_position = 0.5F;
        parameters.feedback_percent = polarity;
        parameters.phase_reverse = tabletfx::FlangerPhaseReverse::None;
        parameters.mix = 1.0F;
        parameters.smoothing_ms = 0.0F;
        tabletfx::ManualThruZeroFlanger flanger(8000.0F, 1, parameters);
        std::array<float, 80> impulse{};
        impulse[0] = 1.0F;
        flanger.process(impulse, 1);
        const float expected_repeat = polarity > 0.0F ? 0.9F : -0.9F;
        require(std::abs(impulse[16] - 1.0F) < 1.0e-6F &&
                    std::abs(impulse[32] - expected_repeat) < 1.0e-6F,
                "feedback polarity or project stability cap changed");
    }
}

void test_stereo_isolation_smoothing_and_reset() {
    tabletfx::ManualThruZeroFlanger whole(48000.0F, 2);
    tabletfx::ManualThruZeroFlanger chunks(48000.0F, 2);
    std::vector<float> input(8192);
    for (std::size_t i = 0; i < input.size(); ++i) {
        input[i] = 0.3F * std::sin(2.0F * 3.14159265358979323846F *
                                   330.0F * static_cast<float>(i / 2) / 48000.0F);
    }
    auto whole_output = input;
    auto chunks_output = input;
    whole.process(whole_output, 2);
    for (std::size_t offset = 0; offset < chunks_output.size();) {
        const std::size_t count = std::min<std::size_t>(318, chunks_output.size() - offset);
        chunks.process(std::span<float>(chunks_output.data() + offset, count), 2);
        offset += count;
    }
    require(whole_output == chunks_output,
            "manual through-zero output changed with block partitioning");

    tabletfx::ManualThruZeroFlangerParameters changed;
    changed.minimum_time_ms = 1.0F;
    changed.maximum_time_ms = 12.0F;
    changed.manual = 2.0F;
    changed.dry_delay_position = 0.8F;
    changed.feedback_percent = -55.0F;
    changed.phase_reverse = tabletfx::FlangerPhaseReverse::Right;
    changed.mode = tabletfx::ThruZeroMode::Auto;
    changed.lfo_rate_hz = 2.0F;
    changed.lfo_depth = 7.0F;
    changed.lfo_waveform = tabletfx::ThruZeroLfoWaveform::Triangle;
    changed.lfo_phase_degrees = 95.0F;
    changed.mix = 0.8F;
    whole.set_parameters(changed);
    chunks.set_parameters(changed);
    std::array<float, 128> change_a{};
    change_a.fill(0.2F);
    auto change_b = change_a;
    whole.process(change_a, 2);
    chunks.process(change_b, 2);
    require(change_a == change_b,
            "smoothed parameter changes differ across block partitions");

    whole.reset();
    tabletfx::ManualThruZeroFlanger fresh(48000.0F, 2, changed);
    std::array<float, 512> after_reset{};
    after_reset[0] = 1.0F;
    auto from_fresh = after_reset;
    whole.process(after_reset, 2);
    fresh.process(from_fresh, 2);
    require(after_reset == from_fresh,
            "reset manual through-zero state differs from a fresh instance");

    tabletfx::ManualThruZeroFlanger stereo(8000.0F, 2);
    std::array<float, 96> left_only{};
    left_only[0] = 1.0F;
    stereo.process(left_only, 2);
    for (std::size_t i = 1; i < left_only.size(); i += 2) {
        require(std::abs(left_only[i]) < 1.0e-7F,
                "manual through-zero left input leaked to the right channel");
    }
}

void test_bass_focus_path_mix_boundaries_stereo_and_reset() {
    constexpr std::size_t kSamples = 8192;
    constexpr float kPi = 3.14159265358979323846F;
    const auto render_mono = [=](float mix, float amount, float frequency_hz) {
        tabletfx::ManualThruZeroFlangerParameters parameters;
        parameters.minimum_time_ms = 1.0F;
        parameters.maximum_time_ms = 1.01F;
        parameters.manual = 0.0F;
        parameters.dry_delay_position = 0.0F;
        parameters.phase_reverse = tabletfx::FlangerPhaseReverse::None;
        parameters.lfo_depth = 0.0F;
        parameters.smoothing_ms = 0.0F;
        parameters.mix = mix;
        parameters.bass_focus_amount = amount;
        tabletfx::ManualThruZeroFlanger flanger(48000.0F, 1, parameters);
        std::array<float, kSamples> output{};
        for (std::size_t i = 0; i < output.size(); ++i) {
            output[i] = 0.25F * std::sin(
                2.0F * kPi * frequency_hz * static_cast<float>(i) / 48000.0F);
        }
        flanger.process(output, 1);
        return output;
    };
    const auto rms_tail = [](const auto& samples) {
        double squares = 0.0;
        for (std::size_t i = 4096; i < samples.size(); ++i) {
            squares += static_cast<double>(samples[i]) * samples[i];
        }
        return static_cast<float>(std::sqrt(squares / (samples.size() - 4096)));
    };
    const auto max_difference = [](const auto& left, const auto& right) {
        float maximum = 0.0F;
        for (std::size_t i = 0; i < left.size(); ++i) {
            maximum = std::max(maximum, std::abs(left[i] - right[i]));
        }
        return maximum;
    };
    const auto rms_tail_stereo = [](const auto& samples) {
        double squares = 0.0;
        for (std::size_t i = 4096U * 2U; i < samples.size(); ++i) {
            squares += static_cast<double>(samples[i]) * samples[i];
        }
        return static_cast<float>(std::sqrt(squares / (samples.size() - 8192U)));
    };
    const auto peak = [](const auto& samples) {
        float maximum = 0.0F;
        for (float sample : samples) {
            maximum = std::max(maximum, std::abs(sample));
        }
        return maximum;
    };
    const auto render_stereo = [=](float mix, float amount,
                                   tabletfx::FlangerPhaseReverse phase_reverse) {
        tabletfx::ManualThruZeroFlangerParameters parameters;
        parameters.minimum_time_ms = 1.0F;
        parameters.maximum_time_ms = 1.01F;
        parameters.manual = 0.0F;
        parameters.dry_delay_position = 0.0F;
        parameters.phase_reverse = phase_reverse;
        parameters.lfo_depth = 0.0F;
        parameters.smoothing_ms = 0.0F;
        parameters.mix = mix;
        parameters.bass_focus_amount = amount;
        tabletfx::ManualThruZeroFlanger flanger(48000.0F, 2, parameters);
        std::array<float, kSamples * 2U> output{};
        for (std::size_t frame = 0; frame < kSamples; ++frame) {
            const float phase = 2.0F * kPi * 80.0F *
                                static_cast<float>(frame) / 48000.0F;
            output[frame * 2U] = 0.25F * std::sin(phase);
            output[frame * 2U + 1U] = 0.20F * std::sin(phase + 0.31F);
        }
        flanger.process(output, 2);
        return output;
    };

    const auto dry_default = render_mono(0.0F, 0.0F, 80.0F);
    const auto dry_focused = render_mono(0.0F, 1.0F, 80.0F);
    require(dry_default == dry_focused,
            "Bass Focus must be inaudible at Mix 0");

    const auto balanced_default = render_mono(0.5F, 0.0F, 80.0F);
    const auto balanced_focused = render_mono(0.5F, 1.0F, 80.0F);
    require(max_difference(balanced_default, balanced_focused) < 2.0e-5F,
            "50% Mix compensation should keep aligned low-frequency paths nominally unity");

    for (const auto phase_reverse : {
             tabletfx::FlangerPhaseReverse::None,
             tabletfx::FlangerPhaseReverse::Left,
             tabletfx::FlangerPhaseReverse::Right,
             tabletfx::FlangerPhaseReverse::Both,
         }) {
        const auto stereo_dry = render_stereo(0.0F, 0.0F, phase_reverse);
        const auto stereo_dry_focused = render_stereo(0.0F, 1.0F, phase_reverse);
        require(stereo_dry == stereo_dry_focused,
                "Bass Focus must stay bit-exact at Mix 0 for every wet polarity");
        const auto stereo_normal = render_stereo(0.5F, 0.0F, phase_reverse);
        const auto stereo_focused = render_stereo(0.5F, 1.0F, phase_reverse);
        require(std::abs(rms_tail_stereo(stereo_normal) -
                         rms_tail_stereo(stereo_focused)) < 2.0e-5F,
                "50% Mix Bass Focus must preserve aligned-path RMS across wet polarity modes");
        require(std::abs(peak(stereo_normal) - peak(stereo_focused)) < 2.0e-5F,
                "50% Mix Bass Focus must preserve aligned-path peak across wet polarity modes");
    }

    const auto wet_default_low = render_mono(1.0F, 0.0F, 80.0F);
    const auto wet_focused_low = render_mono(1.0F, 1.0F, 80.0F);
    require(rms_tail(wet_focused_low) < rms_tail(wet_default_low) * 0.75F,
            "100% wet Bass Focus must cut the low band without dry compensation");
    const auto wet_default_high = render_mono(1.0F, 0.0F, 1200.0F);
    const auto wet_focused_high = render_mono(1.0F, 1.0F, 1200.0F);
    require(rms_tail(wet_focused_high) > rms_tail(wet_default_high) * 0.94F,
            "project-authored 120 Hz Bass Focus should preserve upper guitar frequencies");

    tabletfx::ManualThruZeroFlangerParameters stereo_parameters;
    stereo_parameters.minimum_time_ms = 1.0F;
    stereo_parameters.maximum_time_ms = 1.01F;
    stereo_parameters.manual = 0.0F;
    stereo_parameters.dry_delay_position = 0.0F;
    stereo_parameters.phase_reverse = tabletfx::FlangerPhaseReverse::None;
    stereo_parameters.lfo_depth = 0.0F;
    stereo_parameters.smoothing_ms = 0.0F;
    stereo_parameters.mix = 1.0F;
    stereo_parameters.bass_focus_amount = 1.0F;
    tabletfx::ManualThruZeroFlanger stereo(48000.0F, 2, stereo_parameters);
    std::array<float, kSamples * 2U> stereo_output{};
    for (std::size_t frame = 0; frame < kSamples; ++frame) {
        stereo_output[frame * 2U] = 0.25F * std::sin(
            2.0F * kPi * 80.0F * static_cast<float>(frame) / 48000.0F);
        stereo_output[frame * 2U + 1U] = 0.25F * std::sin(
            2.0F * kPi * 1200.0F * static_cast<float>(frame) / 48000.0F);
    }
    stereo.process(stereo_output, 2);
    double left_squares = 0.0;
    double right_squares = 0.0;
    for (std::size_t frame = 4096; frame < kSamples; ++frame) {
        left_squares += static_cast<double>(stereo_output[frame * 2U]) *
                        stereo_output[frame * 2U];
        right_squares += static_cast<double>(stereo_output[frame * 2U + 1U]) *
                         stereo_output[frame * 2U + 1U];
    }
    require(std::sqrt(left_squares) < std::sqrt(right_squares) * 1.1,
            "stereo Bass Focus states must remain independent per channel");
    require(std::all_of(stereo_output.begin(), stereo_output.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "stereo Bass Focus emitted a non-finite sample");

    tabletfx::ManualThruZeroFlangerParameters reset_parameters;
    reset_parameters.bass_focus_amount = 1.0F;
    reset_parameters.lfo_depth = 0.0F;
    tabletfx::ManualThruZeroFlanger bypassed(48000.0F, 1, reset_parameters);
    std::array<float, 128> bypass_audio{};
    for (std::size_t i = 0; i < bypass_audio.size(); ++i) {
        bypass_audio[i] = 0.2F * std::sin(
            2.0F * kPi * 90.0F * static_cast<float>(i) / 48000.0F);
    }
    const auto original_bypass_audio = bypass_audio;
    bypassed.process_bypassed(bypass_audio, 1);
    require(bypass_audio == original_bypass_audio,
            "Bass Focus block bypass must remain exact dry with no latency");
    std::array<float, 512> reset_output{};
    for (std::size_t i = 0; i < reset_output.size(); ++i) {
        reset_output[i] = 0.2F * std::sin(
            2.0F * kPi * 90.0F * static_cast<float>(i) / 48000.0F);
    }
    auto reset_reference = reset_output;
    tabletfx::ManualThruZeroFlanger reset_reference_effect(
        48000.0F, 1, reset_parameters);
    bypassed.reset();
    reset_reference_effect.reset();
    bypassed.process(reset_output, 1);
    reset_reference_effect.process(reset_reference, 1);
    require(reset_output == reset_reference,
            "reset must clear Bass Focus filter state without fixed latency");
}

void test_finite_recovery_layout_and_no_process_allocations() {
    tabletfx::ManualThruZeroFlanger mono(48000.0F, 1);
    std::array<float, 5> invalid{
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(),
        -std::numeric_limits<float>::infinity(), 0.25F, -0.5F};
    mono.process(invalid, 1);
    require(std::all_of(invalid.begin(), invalid.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "manual through-zero emitted non-finite output");

    std::array<float, 4> wrong_layout{0.1F, -0.2F, 0.3F, -0.4F};
    const auto before = wrong_layout;
    mono.process(wrong_layout, 2);
    require(wrong_layout == before,
            "manual through-zero modified a mismatched channel layout");

    std::array<float, 512> block{};
    block.fill(0.25F);
    tabletfx::ManualThruZeroFlangerParameters auto_parameters;
    auto_parameters.mode = tabletfx::ThruZeroMode::Auto;
    auto_parameters.lfo_waveform = tabletfx::ThruZeroLfoWaveform::Square;
    auto_parameters.lfo_high_cut_hz = 1.0F;
    auto_parameters.vco_response = tabletfx::FlangerVcoResponse::Exponential;
    auto_parameters.vco_exponent = 2.0F;
    auto_parameters.bass_focus_amount = 1.0F;
    tabletfx::ManualThruZeroFlanger auto_flanger(48000.0F, 1, auto_parameters);
    const std::size_t before_allocations = allocation_count.load(std::memory_order_relaxed);
    for (int iteration = 0; iteration < 100; ++iteration) {
        mono.process(block, 1);
    }
    for (int iteration = 0; iteration < 100; ++iteration) {
        auto_flanger.process(block, 1);
    }
    auto_parameters.lfo_bypass_reset = true;
    auto_parameters.lfo_quantize_steps = 16U;
    auto_flanger.set_parameters(auto_parameters);
    const auto before_bypass_allocations = allocation_count.load(std::memory_order_relaxed);
    for (int iteration = 0; iteration < 100; ++iteration) {
        auto_flanger.process_bypassed(block, 1);
    }
    auto_flanger.process(block, 1);
    const auto after_bypass_allocations = allocation_count.load(std::memory_order_relaxed);
    const std::size_t after_allocations = allocation_count.load(std::memory_order_relaxed);
    require(before_allocations == after_allocations &&
                before_bypass_allocations == after_bypass_allocations,
            "manual through-zero process() or process_bypassed() allocated memory");
}

void test_lfo1_sync_uses_shared_phase_and_is_opt_in() {
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t frames = 4096U;
    constexpr float shared_rate_hz = 3.0F;
    tabletfx::ManualThruZeroFlangerParameters routed_parameters;
    routed_parameters.mode = tabletfx::ThruZeroMode::Auto;
    routed_parameters.lfo1_sync = true;
    routed_parameters.lfo_rate_hz = 0.25F;
    routed_parameters.lfo_waveform = tabletfx::ThruZeroLfoWaveform::Triangle;
    routed_parameters.lfo_depth = 10.0F;
    routed_parameters.auto_depth = tabletfx::FlangerAutoDepth::High;
    routed_parameters.lfo_high_cut_hz = 50.0F;
    routed_parameters.smoothing_ms = 0.0F;
    routed_parameters.mix = 1.0F;

    tabletfx::ManualThruZeroFlanger at_zero_phase(
        sample_rate, 1U, routed_parameters);
    tabletfx::ManualThruZeroFlanger at_quarter_phase(
        sample_rate, 1U, routed_parameters);
    const tabletfx::Lfo1Block zero_phase{
        0.0, static_cast<double>(shared_rate_hz) / sample_rate,
        shared_rate_hz, frames};
    const tabletfx::Lfo1Block quarter_phase{
        0.25, static_cast<double>(shared_rate_hz) / sample_rate,
        shared_rate_hz, frames};
    std::array<float, frames> input{};
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        input[frame] = 0.4F * std::sin(
            6.28318530717958647692F * 220.0F *
            static_cast<float>(frame) / sample_rate);
    }
    auto zero_output = input;
    auto quarter_output = input;
    const std::size_t before_allocations =
        allocation_count.load(std::memory_order_relaxed);
    at_zero_phase.process_with_lfo1(zero_output, 1U, zero_phase);
    at_quarter_phase.process_with_lfo1(quarter_output, 1U, quarter_phase);
    const std::size_t after_allocations =
        allocation_count.load(std::memory_order_relaxed);
    require(before_allocations == after_allocations,
            "Manual through-zero shared LFO1 processing allocated memory");
    require(zero_output != quarter_output,
            "Manual through-zero ignored the shared LFO1 starting phase");

    auto shared_rate_auto_depth_reference = routed_parameters;
    shared_rate_auto_depth_reference.auto_depth =
        tabletfx::FlangerAutoDepth::Off;
    shared_rate_auto_depth_reference.lfo_depth *=
        expected_auto_depth_scale(tabletfx::FlangerAutoDepth::High,
                                  shared_rate_hz);
    tabletfx::ManualThruZeroFlanger shared_rate_auto_depth(
        sample_rate, 1U, routed_parameters);
    tabletfx::ManualThruZeroFlanger shared_rate_auto_depth_expected(
        sample_rate, 1U, shared_rate_auto_depth_reference);
    auto shared_rate_auto_depth_output = input;
    auto shared_rate_auto_depth_expected_output = input;
    shared_rate_auto_depth.process_with_lfo1(
        shared_rate_auto_depth_output, 1U, zero_phase);
    shared_rate_auto_depth_expected.process_with_lfo1(
        shared_rate_auto_depth_expected_output, 1U, zero_phase);
    require(shared_rate_auto_depth_output ==
                shared_rate_auto_depth_expected_output,
            "Manual through-zero Auto Depth did not follow the shared LFO1 rate");

    auto local_parameters = routed_parameters;
    local_parameters.lfo1_sync = false;
    tabletfx::ManualThruZeroFlanger local(sample_rate, 1U, local_parameters);
    tabletfx::ManualThruZeroFlanger ignored_context(
        sample_rate, 1U, local_parameters);
    auto local_output = input;
    auto ignored_output = input;
    local.process(local_output, 1U);
    ignored_context.process_with_lfo1(ignored_output, 1U, quarter_phase);
    require(local_output == ignored_output,
            "Manual through-zero used LFO1 while its routing switch was off");

    auto manual_parameters = routed_parameters;
    manual_parameters.mode = tabletfx::ThruZeroMode::Manual;
    tabletfx::ManualThruZeroFlanger manual_local(
        sample_rate, 1U, manual_parameters);
    tabletfx::ManualThruZeroFlanger manual_ignored_context(
        sample_rate, 1U, manual_parameters);
    auto manual_local_output = input;
    auto manual_context_output = input;
    manual_local.process(manual_local_output, 1U);
    manual_ignored_context.process_with_lfo1(
        manual_context_output, 1U, quarter_phase);
    require(manual_local_output == manual_context_output,
            "Manual mode moved when the shared LFO1 switch was set");
}

void test_invalid_construction() {
    bool bad_rate = false;
    try { tabletfx::ManualThruZeroFlanger invalid(100.0F, 1); }
    catch (const std::invalid_argument&) { bad_rate = true; }
    require(bad_rate, "manual through-zero accepted an unsupported sample rate");

    bool bad_channels = false;
    try { tabletfx::ManualThruZeroFlanger invalid(48000.0F, 3); }
    catch (const std::invalid_argument&) { bad_channels = true; }
    require(bad_channels, "manual through-zero accepted an unsupported channel count");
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
        test_documented_controls_and_project_bounds();
        test_tempo_sync_uses_project_tap_divisions();
        test_vco_response_curves_and_neutral_exponent();
        test_off_auto_and_lfo_waveforms();
        test_lfo_high_cut_smoothing_and_reset();
        test_lfo_bypass_free_run_and_reset_on_enable();
        test_lfo_quantize_steps();
        test_manual_sweep_crosses_delayed_dry_path();
        test_zero_point_cancellation_and_phase_choices();
        test_feedback_is_bounded_and_polarity_controlled();
        test_bass_focus_path_mix_boundaries_stereo_and_reset();
        test_stereo_isolation_smoothing_and_reset();
        test_finite_recovery_layout_and_no_process_allocations();
        test_lfo1_sync_uses_shared_phase_and_is_opt_in();
        test_invalid_construction();
        std::cout << "All TabletFX manual through-zero flanger tests passed.\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "TEST FAILURE: " << error.what() << '\n';
        return 1;
    }
}
