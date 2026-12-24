#include "tabletfx/effects/three_band_drive.hpp"
#include "tabletfx/audio/realtime_effect_chain.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cassert>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <limits>
#include <new>
#include <span>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

std::atomic<bool> g_count_allocations{false};
std::atomic<std::size_t> g_allocation_count{0U};

void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

bool near(float actual, float expected, float tolerance = 1.0e-5F) {
    return std::abs(actual - expected) <= tolerance;
}

std::vector<float> sine(float sample_rate, float frequency, std::size_t frames,
                        float amplitude = 0.2F) {
    std::vector<float> result(frames);
    constexpr double kTwoPi = 6.28318530717958647692;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        result[frame] = amplitude * static_cast<float>(std::sin(
            kTwoPi * frequency * static_cast<double>(frame) /
            static_cast<double>(sample_rate)));
    }
    return result;
}

float rms(std::span<const float> samples, std::size_t begin) {
    double square_sum = 0.0;
    std::size_t count = 0U;
    for (std::size_t index = begin; index < samples.size(); ++index) {
        square_sum += static_cast<double>(samples[index]) * samples[index];
        ++count;
    }
    return count == 0U ? 0.0F : static_cast<float>(std::sqrt(
        square_sum / static_cast<double>(count)));
}

float sine_amplitude(std::span<const float> samples, float sample_rate,
                     float frequency, std::size_t begin) {
    constexpr double kTwoPi = 6.28318530717958647692;
    double real = 0.0;
    double imaginary = 0.0;
    std::size_t count = 0U;
    for (std::size_t index = begin; index < samples.size(); ++index) {
        const double phase = kTwoPi * static_cast<double>(frequency) *
                             static_cast<double>(index) /
                             static_cast<double>(sample_rate);
        real += static_cast<double>(samples[index]) * std::cos(phase);
        imaginary -= static_cast<double>(samples[index]) * std::sin(phase);
        ++count;
    }
    return count == 0U ? 0.0F : static_cast<float>(2.0 *
        std::sqrt(real * real + imaginary * imaginary) /
        static_cast<double>(count));
}

double sine_phase(std::span<const float> samples, float sample_rate,
                  float frequency, std::size_t begin, std::size_t end) {
    constexpr double kTwoPi = 6.28318530717958647692;
    double real = 0.0;
    double imaginary = 0.0;
    for (std::size_t index = begin; index < end; ++index) {
        const double phase = kTwoPi * static_cast<double>(frequency) *
                             static_cast<double>(index) /
                             static_cast<double>(sample_rate);
        real += static_cast<double>(samples[index]) * std::cos(phase);
        imaginary -= static_cast<double>(samples[index]) * std::sin(phase);
    }
    return std::atan2(imaginary, real);
}

double wrap_phase(double phase) {
    constexpr double kPi = 3.14159265358979323846;
    constexpr double kTwoPi = 2.0 * kPi;
    while (phase > kPi) phase -= kTwoPi;
    while (phase < -kPi) phase += kTwoPi;
    return phase;
}

struct FirPhaseResponse {
    double phase_radians = 0.0;
    double group_delay_samples = 0.0;
};

FirPhaseResponse fir_phase_response(std::span<const float> coefficients,
                                    double frequency_hz,
                                    double sample_rate_hz) {
    constexpr double kTwoPi = 6.283185307179586476925286766559;
    const double angular_frequency =
        kTwoPi * frequency_hz / sample_rate_hz;
    double response_real = 0.0;
    double response_imaginary = 0.0;
    double weighted_real = 0.0;
    double weighted_imaginary = 0.0;
    for (std::size_t tap = 0U; tap < coefficients.size(); ++tap) {
        const double angle = angular_frequency * static_cast<double>(tap);
        const double coefficient = static_cast<double>(coefficients[tap]);
        const double real = coefficient * std::cos(angle);
        const double imaginary = -coefficient * std::sin(angle);
        response_real += real;
        response_imaginary += imaginary;
        weighted_real += static_cast<double>(tap) * real;
        weighted_imaginary += static_cast<double>(tap) * imaginary;
    }
    const double magnitude_squared = response_real * response_real +
                                     response_imaginary * response_imaginary;
    return {
        std::atan2(response_imaginary, response_real),
        (weighted_real * response_real +
         weighted_imaginary * response_imaginary) / magnitude_squared,
    };
}

double phase_error_degrees(double fir_phase_radians, double delay_frames,
                           double frequency_hz, double sample_rate_hz) {
    constexpr double kTwoPi = 6.283185307179586476925286766559;
    constexpr double kRadiansToDegrees = 57.2957795130823208768;
    const double relative_phase = fir_phase_radians +
        kTwoPi * frequency_hz * delay_frames / sample_rate_hz;
    return wrap_phase(relative_phase) * kRadiansToDegrees;
}

void test_defaults_bounds_and_memory() {
    tabletfx::ThreeBandDrive drive;
    const auto defaults = drive.parameters();
    require(drive.id() == "three-band-drive", "effect ID changed");
    require(drive.memory_bytes() == sizeof(drive), "memory report must include inline state");
    require(defaults.low_mid_crossover_hz == 180.0F &&
                defaults.mid_high_crossover_hz == 2500.0F &&
                defaults.mid_drive == 0.0F && defaults.high_drive == 0.0F &&
                defaults.low_level_db == 0.0F && defaults.mid_level_db == 0.0F &&
                defaults.high_level_db == 0.0F && !defaults.low_mute &&
                !defaults.mid_mute && !defaults.high_mute &&
                !defaults.low_solo && !defaults.mid_solo && !defaults.high_solo &&
                !defaults.custom_cabinet_ir_enabled,
            "default settings must be neutral and all bands active");

    auto bounded = defaults;
    bounded.low_mid_crossover_hz = 100000.0F;
    bounded.mid_high_crossover_hz = -100.0F;
    bounded.mid_drive = std::numeric_limits<float>::infinity();
    bounded.high_drive = -2.0F;
    bounded.low_level_db = 100.0F;
    bounded.mid_level_db = -100.0F;
    drive.set_parameters(bounded);
    const auto sanitized = drive.parameters();
    require(sanitized.low_mid_crossover_hz == 1000.0F &&
                sanitized.mid_high_crossover_hz == 1100.0F &&
                sanitized.mid_drive == 0.0F && sanitized.high_drive == 0.0F &&
                sanitized.low_level_db == 12.0F &&
                sanitized.mid_level_db == -24.0F,
            "invalid controls must clamp to ordered safe bounds");

    bounded.low_mid_crossover_hz = std::numeric_limits<float>::quiet_NaN();
    bounded.mid_high_crossover_hz = std::numeric_limits<float>::infinity();
    bounded.high_drive = 100.0F;
    drive.set_parameters(bounded);
    const auto repaired = drive.parameters();
    require(repaired.low_mid_crossover_hz == 180.0F &&
                repaired.mid_high_crossover_hz == 2500.0F &&
                repaired.high_drive == 4.0F,
            "non-finite controls must fall back to documented defaults");

    bool rejected = false;
    try {
        tabletfx::ThreeBandDrive invalid_rate(0.0F, 1U);
    } catch (const std::invalid_argument&) {
        rejected = true;
    }
    require(rejected, "invalid sample rate should be rejected");
    rejected = false;
    try {
        tabletfx::ThreeBandDrive invalid_channels(48000.0F, 3U);
    } catch (const std::invalid_argument&) {
        rejected = true;
    }
    require(rejected, "unsupported channel count should be rejected");
}

void test_neutral_exact_recombination_and_bad_samples() {
    constexpr float kSampleRate = 48000.0F;
    tabletfx::ThreeBandDrive drive(kSampleRate, 2U);
    std::vector<float> audio(4096U);
    for (std::size_t index = 0U; index < audio.size(); ++index) {
        audio[index] = 0.48F * std::sin(static_cast<float>(index) * 0.043F) +
                       0.17F * std::sin(static_cast<float>(index) * 0.91F);
    }
    const auto original = audio;
    drive.process(audio, 2U);
    require(audio == original,
            "zero-drive neutral defaults must reconstruct without combing or latency");

    auto split_only = drive.parameters();
    split_only.low_mid_crossover_hz = 240.0F;
    split_only.mid_high_crossover_hz = 3200.0F;
    drive.set_parameters(split_only);
    auto crossover_change = original;
    drive.process(crossover_change, 2U);
    require(crossover_change == original,
            "moving neutral split points must preserve exact unity recombination");

    const float before = audio[0];
    drive.process(audio, 1U);
    require(audio[0] == before, "mismatched channels must leave input untouched");

    std::vector<float> malformed{
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(),
        -std::numeric_limits<float>::infinity(), 123.0F, 0.25F, 0.2F,
        std::numeric_limits<float>::quiet_NaN(), 0.6F, 0.7F, 0.8F,
        std::numeric_limits<float>::infinity(), 0.9F, 0.45F};
    drive.process(malformed, 2U);
    require(malformed[0] == 0.0F && malformed[1] == 0.0F &&
                malformed[2] == 0.0F && malformed[3] == 123.0F &&
                malformed[4] == 0.25F && malformed[5] == 0.2F &&
                malformed[6] == 0.0F && malformed[10] == 0.0F &&
                malformed[11] == 0.9F && malformed[12] == 0.45F,
            "non-finite samples across later frames should be zeroed while trailing data is preserved");
}

float solo_rms(float sample_rate, float frequency, bool low, bool mid,
               bool high) {
    tabletfx::ThreeBandDrive effect(sample_rate, 1U);
    auto parameters = effect.parameters();
    parameters.low_mid_crossover_hz = 250.0F;
    parameters.mid_high_crossover_hz = 3000.0F;
    parameters.low_solo = low;
    parameters.mid_solo = mid;
    parameters.high_solo = high;
    effect.set_parameters(parameters);
    auto audio = sine(sample_rate, frequency,
                      static_cast<std::size_t>(sample_rate * 0.25F));
    effect.process(audio, 1U);
    const auto discard = static_cast<std::size_t>(sample_rate * 0.05F);
    return rms(audio, discard);
}

void test_band_isolation_and_controls() {
    const float low_at_35 = solo_rms(48000.0F, 35.0F, true, false, false);
    const float mid_at_35 = solo_rms(48000.0F, 35.0F, false, true, false);
    const float high_at_35 = solo_rms(48000.0F, 35.0F, false, false, true);
    const float low_at_8000 = solo_rms(48000.0F, 8000.0F, true, false, false);
    const float mid_at_1000 = solo_rms(48000.0F, 1000.0F, false, true, false);
    const float high_at_8000 = solo_rms(48000.0F, 8000.0F, false, false, true);
    require(low_at_35 > 0.12F && low_at_35 > mid_at_35 * 3.0F &&
                low_at_35 > high_at_35 * 3.0F,
            "low solo must isolate low-frequency energy");
    require(mid_at_1000 > 0.10F,
            "mid solo should pass the center of the mid band");
    require(high_at_8000 > 0.10F && high_at_8000 > low_at_8000 * 8.0F,
            "high solo must isolate high-frequency energy");

    tabletfx::ThreeBandDrive muted(48000.0F, 1U);
    auto mute_parameters = muted.parameters();
    mute_parameters.low_mute = true;
    mute_parameters.mid_mute = true;
    mute_parameters.high_mute = true;
    muted.set_parameters(mute_parameters);
    std::vector<float> silence(1024U, 0.3F);
    muted.process(silence, 1U);
    require(std::all_of(silence.begin(), silence.end(), [](float sample) {
                return std::isfinite(sample);
            }), "mute ramp must remain finite");
    muted.process(silence, 1U);
    require(rms(silence, 500U) < 1.0e-7F,
            "all muted bands must produce silence after their ramp");

    tabletfx::ThreeBandDrive solo_mute(48000.0F, 1U);
    auto conflicting = solo_mute.parameters();
    conflicting.low_solo = true;
    conflicting.low_mute = true;
    solo_mute.set_parameters(conflicting);
    std::vector<float> conflict_audio(1024U, 0.3F);
    solo_mute.process(conflict_audio, 1U);
    solo_mute.process(conflict_audio, 1U);
    require(rms(conflict_audio, 500U) < 1.0e-7F,
            "mute should override solo for that band");
}

void test_rates_and_finite_saturated_spectrum() {
    for (const float sample_rate : {44100.0F, 48000.0F, 96000.0F}) {
        tabletfx::ThreeBandDrive effect(sample_rate, 2U);
        auto parameters = effect.parameters();
        parameters.low_mid_crossover_hz = 280.0F;
        parameters.mid_high_crossover_hz = 3800.0F;
        parameters.mid_drive = 3.2F;
        parameters.high_drive = 2.7F;
        effect.set_parameters(parameters);
        std::vector<float> audio(8192U, 0.0F);
        for (std::size_t frame = 0U; frame < audio.size() / 2U; ++frame) {
            const float phase = static_cast<float>(frame) * 0.41F;
            audio[frame * 2U] = 7.5F * std::sin(phase);
            audio[frame * 2U + 1U] = 6.0F * std::sin(phase * 1.7F);
        }
        effect.process(audio, 2U);
        require(std::all_of(audio.begin(), audio.end(), [](float sample) {
                    return std::isfinite(sample) && std::abs(sample) <= 32.0F;
                }), "saturated output must be finite and bounded at all rates");
    }

    tabletfx::ThreeBandDrive saturated(48000.0F, 1U);
    auto parameters = saturated.parameters();
    parameters.low_mid_crossover_hz = 100.0F;
    parameters.mid_high_crossover_hz = 4000.0F;
    parameters.mid_drive = 3.5F;
    parameters.mid_solo = true;
    saturated.set_parameters(parameters);
    auto tone = sine(48000.0F, 1000.0F, 48000U, 0.8F);
    saturated.process(tone, 1U);
    const float fundamental = sine_amplitude(tone, 48000.0F, 1000.0F, 4800U);
    const float third_harmonic = sine_amplitude(tone, 48000.0F, 3000.0F, 4800U);
    require(fundamental > 0.05F && third_harmonic > 0.005F,
            "driven band should generate measurable nonlinear harmonics");
}

std::vector<float> render_mid_character(
    tabletfx::ThreeBandDriveCharacter character) {
    tabletfx::ThreeBandDrive effect(48000.0F, 1U);
    auto parameters = effect.parameters();
    parameters.mid_drive = 2.8F;
    parameters.high_drive = 0.0F;
    parameters.mid_solo = true;
    parameters.mid_character = character;
    effect.set_parameters(parameters);
    std::vector<float> audio(8192U);
    for (std::size_t index = 0U; index < audio.size(); ++index) {
        const float frame = static_cast<float>(index);
        audio[index] = 0.28F * std::sin(frame * 0.117F) +
                       0.14F * std::sin(frame * 0.291F) +
                       0.08F * std::sin(frame * 0.763F);
    }
    effect.process(audio, 1U);
    return audio;
}

std::vector<float> render_high_character(
    tabletfx::ThreeBandDriveCharacter character) {
    tabletfx::ThreeBandDrive effect(48000.0F, 1U);
    auto parameters = effect.parameters();
    parameters.mid_drive = 0.0F;
    parameters.high_drive = 2.8F;
    parameters.high_solo = true;
    parameters.high_character = character;
    effect.set_parameters(parameters);
    auto audio = sine(48000.0F, 8000.0F, 8192U, 0.6F);
    effect.process(audio, 1U);
    return audio;
}

float rms_difference(std::span<const float> left,
                     std::span<const float> right) {
    require(left.size() == right.size(), "mode renders must have equal lengths");
    double square_sum = 0.0;
    for (std::size_t index = 0U; index < left.size(); ++index) {
        const double delta = static_cast<double>(left[index]) - right[index];
        square_sum += delta * delta;
    }
    return static_cast<float>(std::sqrt(square_sum /
                                        static_cast<double>(left.size())));
}

void test_independent_mid_and_high_characters() {
    using tabletfx::ThreeBandDriveCharacter;
    const auto soft_mid = render_mid_character(ThreeBandDriveCharacter::Soft);
    const auto tube_mid = render_mid_character(ThreeBandDriveCharacter::Tube);
    const auto grind_mid = render_mid_character(ThreeBandDriveCharacter::Grind);
    const auto fuzz_mid = render_mid_character(ThreeBandDriveCharacter::Fuzz);
    require(rms_difference(soft_mid, tube_mid) > 0.005F &&
                rms_difference(soft_mid, grind_mid) > 0.005F &&
                rms_difference(grind_mid, fuzz_mid) > 0.005F,
            "Mid Soft, Tube, Grind, and Fuzz voices must be independently audible");

    const auto soft_high = render_high_character(ThreeBandDriveCharacter::Soft);
    const auto tube_high = render_high_character(ThreeBandDriveCharacter::Tube);
    const auto fizz_high = render_high_character(ThreeBandDriveCharacter::Fizz);
    require(rms_difference(soft_high, tube_high) > 0.005F &&
                rms_difference(soft_high, fizz_high) > 0.005F &&
                std::all_of(fizz_high.begin(), fizz_high.end(), [](float value) {
                    return std::isfinite(value) && std::abs(value) <= 32.0F;
                }),
            "High Soft, Tube, and Fizz voices must be distinct and bounded");

    tabletfx::ThreeBandDrive bounded;
    auto invalid = bounded.parameters();
    invalid.mid_character = ThreeBandDriveCharacter::Fizz;
    invalid.high_character = ThreeBandDriveCharacter::Grind;
    bounded.set_parameters(invalid);
    require(bounded.parameters().mid_character == ThreeBandDriveCharacter::Soft &&
                bounded.parameters().high_character == ThreeBandDriveCharacter::Soft,
            "unsupported band/character pairs must fall back to Soft");
}

void test_oversampling_quality_is_opt_in_and_reports_latency() {
    tabletfx::ThreeBandDrive drive(48000.0F, 1U);
    auto parameters = drive.parameters();
    require(!parameters.oversampling_4x && drive.fixed_latency_frames() == 0U &&
                drive.target_latency_frames() == 0U,
            "the default path must stay base-rate with zero added latency");

    parameters.oversampling_4x = true;
    drive.set_parameters(parameters);
    require(drive.target_latency_frames() ==
                tabletfx::ThreeBandDrive::kOversamplingLatencyFrames,
            "the configured 4x path must report its target latency immediately");
    std::vector<float> warmup(1024U, 0.0F);
    drive.process(warmup, 1U);
    require(drive.fixed_latency_frames() ==
                tabletfx::ThreeBandDrive::kOversamplingLatencyFrames,
            "the 4x path must report its measured fixed latency");

    drive.reset();
    std::vector<float> impulse(96U, 0.0F);
    impulse[0] = 1.0F;
    drive.process(impulse, 1U);
    const auto peak = static_cast<std::size_t>(std::distance(
        impulse.begin(), std::max_element(impulse.begin(), impulse.end(),
            [](float left, float right) {
                return std::abs(left) < std::abs(right);
            })));
    require(peak == tabletfx::ThreeBandDrive::kOversamplingLatencyFrames,
            "the Low/Mid/High sum must peak at the documented 4x latency");
}

void test_oversampling_aligns_all_bands() {
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t frame_count = 48000U;
    constexpr std::size_t analysis_begin = 6000U;
    constexpr std::size_t analysis_end = 42000U;
    constexpr double kTwoPi = 6.28318530717958647692;
    struct BandTone {
        float frequency;
        bool low;
        bool mid;
        bool high;
    };
    const std::array<BandTone, 3U> tones{{
        {90.0F, true, false, false},
        {1000.0F, false, true, false},
        {5000.0F, false, false, true},
    }};

    for (const BandTone& tone : tones) {
        tabletfx::ThreeBandDrive base(sample_rate, 1U);
        tabletfx::ThreeBandDrive oversampled(sample_rate, 1U);
        auto base_parameters = base.parameters();
        base_parameters.low_solo = tone.low;
        base_parameters.mid_solo = tone.mid;
        base_parameters.high_solo = tone.high;
        auto oversampled_parameters = base_parameters;
        oversampled_parameters.oversampling_4x = true;
        base.set_parameters(base_parameters);
        oversampled.set_parameters(oversampled_parameters);
        base.reset();
        oversampled.reset();

        std::vector<float> input(frame_count);
        for (std::size_t frame = 0U; frame < frame_count; ++frame) {
            input[frame] = 0.3F * static_cast<float>(std::sin(
                kTwoPi * static_cast<double>(tone.frequency) *
                static_cast<double>(frame) / static_cast<double>(sample_rate)));
        }
        auto base_output = input;
        auto oversampled_output = input;
        base.process(base_output, 1U);
        oversampled.process(oversampled_output, 1U);

        const double base_phase = sine_phase(base_output, sample_rate,
                                             tone.frequency, analysis_begin,
                                             analysis_end);
        const double oversampled_phase = sine_phase(
            oversampled_output, sample_rate, tone.frequency, analysis_begin,
            analysis_end);
        const double expected_phase = -kTwoPi * tone.frequency *
                                      static_cast<double>(
                                          tabletfx::ThreeBandDrive::
                                              kOversamplingLatencyFrames) /
                                      static_cast<double>(sample_rate);
        const double error = wrap_phase(oversampled_phase - base_phase -
                                        expected_phase);
        require(std::abs(error) < 0.04,
                "Low, Mid, and High must share the same measured 4x delay");
    }
}

void test_oversampling_reduces_high_band_alias_products() {
    constexpr float sample_rate = 48000.0F;
    constexpr float input_frequency = 7000.0F;
    constexpr std::size_t frame_count = 48000U;
    tabletfx::ThreeBandDrive base(sample_rate, 1U);
    tabletfx::ThreeBandDrive oversampled(sample_rate, 1U);
    auto base_parameters = base.parameters();
    base_parameters.high_drive = 4.0F;
    base_parameters.high_character = tabletfx::ThreeBandDriveCharacter::Fizz;
    auto oversampled_parameters = base_parameters;
    oversampled_parameters.oversampling_4x = true;
    base.set_parameters(base_parameters);
    oversampled.set_parameters(oversampled_parameters);
    base.reset();
    oversampled.reset();

    auto input = sine(sample_rate, input_frequency, frame_count, 0.65F);
    auto base_output = input;
    auto oversampled_output = input;
    base.process(base_output, 1U);
    oversampled.process(oversampled_output, 1U);
    const float base_alias = sine_amplitude(base_output, sample_rate, 13000.0F,
                                            6000U);
    const float oversampled_alias = sine_amplitude(
        oversampled_output, sample_rate, 13000.0F, 6000U);
    require(base_alias > 1.0e-4F && oversampled_alias < base_alias * 0.5F,
            "4x Mid/High processing must reduce the measured 13 kHz alias");
}

void test_oversampling_quality_switch_has_no_audio_gap() {
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t segment_frames = 1024U;
    tabletfx::ThreeBandDrive effect(sample_rate, 1U);
    auto parameters = effect.parameters();
    parameters.mid_drive = 2.2F;
    parameters.high_drive = 1.7F;
    parameters.mid_character = tabletfx::ThreeBandDriveCharacter::Tube;
    parameters.high_character = tabletfx::ThreeBandDriveCharacter::Fizz;
    effect.set_parameters(parameters);

    auto audio = sine(sample_rate, 440.0F, segment_frames * 3U, 0.45F);
    effect.process(std::span<float>(audio).subspan(0U, segment_frames), 1U);
    parameters.oversampling_4x = true;
    effect.set_parameters(parameters);
    effect.process(std::span<float>(audio).subspan(segment_frames,
                                                   segment_frames), 1U);
    parameters.oversampling_4x = false;
    effect.set_parameters(parameters);
    effect.process(std::span<float>(audio).subspan(segment_frames * 2U,
                                                   segment_frames), 1U);

    float maximum_step = 0.0F;
    for (std::size_t frame = 513U; frame < audio.size(); ++frame) {
        maximum_step = std::max(maximum_step,
                               std::abs(audio[frame] - audio[frame - 1U]));
    }
    float minimum_window_rms = std::numeric_limits<float>::max();
    for (std::size_t begin = 512U; begin + 64U <= audio.size(); ++begin) {
        minimum_window_rms = std::min(minimum_window_rms,
                                      rms(std::span<const float>(audio).subspan(
                                          begin, 64U), 0U));
    }
    require(maximum_step < 0.10F && minimum_window_rms > 0.02F &&
                effect.fixed_latency_frames() == 0U,
            "1x/4x quality transitions must be ramped, audible, and return to zero added latency");
}

void test_character_switch_is_smooth_and_partition_invariant() {
    using tabletfx::ThreeBandDrive;
    using tabletfx::ThreeBandDriveCharacter;
    ThreeBandDrive whole(48000.0F, 1U);
    ThreeBandDrive chunked(48000.0F, 1U);
    auto initial = whole.parameters();
    initial.mid_drive = 2.4F;
    initial.mid_character = ThreeBandDriveCharacter::Tube;
    whole.set_parameters(initial);
    chunked.set_parameters(initial);
    std::vector<float> warmup(1024U);
    for (std::size_t index = 0U; index < warmup.size(); ++index) {
        warmup[index] = 0.35F * std::sin(static_cast<float>(index) * 0.071F);
    }
    auto warmup_copy = warmup;
    whole.process(warmup, 1U);
    chunked.process(warmup_copy, 1U);

    auto changed = initial;
    changed.mid_character = ThreeBandDriveCharacter::Fuzz;
    whole.set_parameters(changed);
    chunked.set_parameters(changed);
    std::vector<float> next(2048U);
    for (std::size_t index = 0U; index < next.size(); ++index) {
        next[index] = 0.35F * std::sin(static_cast<float>(index + 1024U) * 0.071F);
    }
    auto chunked_output = next;
    whole.process(next, 1U);
    for (std::size_t offset = 0U; offset < chunked_output.size();) {
        const std::size_t count = std::min<std::size_t>(chunked_output.size() - offset,
                                                        (offset % 73U) + 1U);
        chunked.process(std::span<float>(chunked_output).subspan(offset, count), 1U);
        offset += count;
    }
    for (std::size_t index = 0U; index < next.size(); ++index) {
        require(near(next[index], chunked_output[index], 2.0e-6F),
                "mode-transition output must not depend on callback partitioning");
        require(std::isfinite(next[index]), "mode transition must stay finite");
    }
    const float first_switch_step = std::abs(next.front() - warmup.back());
    require(first_switch_step < 0.20F && rms(next, 512U) > 0.02F,
            "mode changes must crossfade without a click or silent block");
}

void test_ramp_reset_and_chunk_invariance() {
    constexpr float kSampleRate = 44100.0F;
    tabletfx::ThreeBandDrive whole(kSampleRate, 2U);
    tabletfx::ThreeBandDrive chunked(kSampleRate, 2U);
    auto parameters = whole.parameters();
    parameters.low_mid_crossover_hz = 220.0F;
    parameters.mid_high_crossover_hz = 3100.0F;
    parameters.mid_drive = 2.3F;
    parameters.high_drive = 1.4F;
    parameters.mid_level_db = -1.0F;
    whole.set_parameters(parameters);
    chunked.set_parameters(parameters);

    std::vector<float> first(8192U);
    for (std::size_t index = 0U; index < first.size(); ++index) {
        first[index] = 0.3F * std::sin(static_cast<float>(index) * 0.17F);
    }
    auto second = first;
    whole.process(first, 2U);
    for (std::size_t offset = 0U; offset < second.size();) {
        const std::size_t remaining = second.size() - offset;
        const std::size_t count = std::min<std::size_t>(remaining,
                                                        ((offset / 2U) % 37U + 1U) * 2U);
        chunked.process(std::span<float>(second).subspan(offset, count), 2U);
        offset += count;
    }
    for (std::size_t index = 0U; index < first.size(); ++index) {
        require(near(first[index], second[index], 2.0e-6F),
                "processing chunk boundaries must not change output");
    }

    whole.reset();
    chunked.reset();
    std::vector<float> after_reset_a(4096U, 0.17F);
    std::vector<float> after_reset_b = after_reset_a;
    whole.process(after_reset_a, 2U);
    chunked.process(after_reset_b, 2U);
    require(after_reset_a == after_reset_b,
            "reset should clear filter state deterministically");

    tabletfx::ThreeBandDrive changing(48000.0F, 1U);
    auto changed = changing.parameters();
    changed.mid_drive = 3.0F;
    changing.set_parameters(changed);
    std::vector<float> ramp(48000U, 0.25F);
    changing.process(ramp, 1U);
    float maximum_step = 0.0F;
    for (std::size_t index = 1U; index < ramp.size(); ++index) {
        maximum_step = std::max(maximum_step,
                                std::abs(ramp[index] - ramp[index - 1U]));
    }
    require(maximum_step < 0.10F,
            "drive updates should ramp instead of switching abruptly");
}

void test_oversampling_chunk_invariance() {
    constexpr float sample_rate = 48000.0F;
    tabletfx::ThreeBandDrive whole(sample_rate, 2U);
    tabletfx::ThreeBandDrive chunked(sample_rate, 2U);
    auto parameters = whole.parameters();
    parameters.mid_drive = 2.4F;
    parameters.high_drive = 1.7F;
    parameters.mid_character = tabletfx::ThreeBandDriveCharacter::Fuzz;
    parameters.high_character = tabletfx::ThreeBandDriveCharacter::Fizz;
    parameters.oversampling_4x = true;
    whole.set_parameters(parameters);
    chunked.set_parameters(parameters);
    whole.reset();
    chunked.reset();

    std::vector<float> whole_audio(8192U);
    for (std::size_t index = 0U; index < whole_audio.size(); ++index) {
        whole_audio[index] = 0.3F * std::sin(static_cast<float>(index) * 0.093F);
    }
    std::vector<float> chunked_audio = whole_audio;
    whole.process(whole_audio, 2U);
    for (std::size_t offset = 0U; offset < chunked_audio.size();) {
        const std::size_t remaining = chunked_audio.size() - offset;
        const std::size_t frames =
            std::min<std::size_t>(remaining / 2U, (offset / 2U) % 31U + 1U);
        const std::size_t samples = frames * 2U;
        chunked.process(std::span<float>(chunked_audio).subspan(offset, samples),
                        2U);
        offset += samples;
    }
    require(whole_audio == chunked_audio,
            "4x FIR state and output must be invariant to callback partitioning");
}

void test_oversampling_block_mix_aligns_dry_path() {
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t frame_count = 4096U;
    constexpr std::size_t latency_frames =
        tabletfx::ThreeBandDrive::kOversamplingLatencyFrames;

    tabletfx::ThreeBandDrive reference(sample_rate, 1U);
    auto parameters = reference.parameters();
    parameters.oversampling_4x = true;
    reference.set_parameters(parameters);
    reference.reset();

    tabletfx::ThreeBandDrive chained(sample_rate, 1U);
    chained.set_parameters(parameters);
    chained.reset();
    tabletfx::audio::RealtimeEffectChain chain;
    require(chain.add(chained, true) && chain.set_block_mix_percent(0U, 50U),
            "the 4x drive must support the chain's 50% block mix");

    const auto input = sine(sample_rate, 1000.0F, frame_count, 0.3F);
    auto wet = input;
    reference.process(wet, 1U);
    auto actual = input;
    std::vector<float> dry_scratch(frame_count, 0.0F);
    require(chain.process(actual, 1U, dry_scratch),
            "the 4x drive chain must process its block-mixed input");

    float maximum_error = 0.0F;
    for (std::size_t frame = 1024U; frame < frame_count; ++frame) {
        const float delayed_dry = input[frame - latency_frames];
        const float expected = 0.5F * delayed_dry + 0.5F * wet[frame];
        maximum_error = std::max(maximum_error,
                                 std::abs(actual[frame] - expected));
    }
    require(maximum_error < 1.0e-5F,
            "the 4x block-mix dry path must align to the measured wet latency");
}

void test_oversampling_block_mix_transition_has_no_gap() {
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t block_frames = 128U;
    constexpr std::size_t frame_count = 4096U;

    tabletfx::ThreeBandDrive effect(sample_rate, 1U);
    auto parameters = effect.parameters();
    parameters.mid_drive = 2.5F;
    parameters.high_drive = 2.0F;
    parameters.mid_character = tabletfx::ThreeBandDriveCharacter::Fuzz;
    parameters.high_character = tabletfx::ThreeBandDriveCharacter::Fizz;
    effect.set_parameters(parameters);

    tabletfx::audio::RealtimeEffectChain chain;
    require(chain.add(effect, true) && chain.set_block_mix_percent(0U, 50U),
            "quality transitions must retain the selected 50% block Mix");

    const auto input = sine(sample_rate, 440.0F, frame_count, 0.35F);
    auto output = input;
    std::vector<float> dry_scratch(block_frames, 0.0F);
    const auto process_range = [&](const std::size_t first_frame,
                                   const std::size_t end_frame) {
        for (std::size_t frame = first_frame; frame < end_frame;
             frame += block_frames) {
            const std::size_t count = std::min(block_frames, end_frame - frame);
            require(chain.process(
                        std::span<float>(output).subspan(frame, count), 1U,
                        std::span<float>(dry_scratch).first(count)),
                    "50% Mix processing must remain valid during quality changes");
        }
    };

    process_range(0U, 1024U);
    float baseline_step = 0.0F;
    for (std::size_t frame = 513U; frame < 1024U; ++frame) {
        baseline_step = std::max(
            baseline_step, std::abs(output[frame] - output[frame - 1U]));
    }

    parameters.oversampling_4x = true;
    effect.set_parameters(parameters);
    require(effect.fixed_latency_frames() ==
                tabletfx::ThreeBandDrive::kOversamplingLatencyFrames,
            "the 4x latency must be reported as soon as its crossfade starts");
    process_range(1024U, 2048U);

    parameters.oversampling_4x = false;
    effect.set_parameters(parameters);
    process_range(2048U, frame_count);

    float transition_step = 0.0F;
    for (const std::size_t boundary : {1024U, 2048U}) {
        const std::size_t first = boundary - 128U;
        const std::size_t last = boundary + 640U;
        for (std::size_t frame = first + 1U; frame < last; ++frame) {
            transition_step = std::max(
                transition_step,
                std::abs(output[frame] - output[frame - 1U]));
        }
    }
    float minimum_window_rms = std::numeric_limits<float>::max();
    for (std::size_t first = 512U; first + 64U <= frame_count; ++first) {
        minimum_window_rms = std::min(
            minimum_window_rms,
            rms(std::span<const float>(output).subspan(first, 64U), 0U));
    }
    require(std::all_of(output.begin(), output.end(),
                        [](const float sample) { return std::isfinite(sample); }) &&
                transition_step < baseline_step + 0.12F &&
                minimum_window_rms > 0.02F &&
                effect.fixed_latency_frames() == 0U,
            "50% block Mix must remain audible and click-free across 1x/4x/1x transitions");
}

void test_custom_cabinet_ir_validation_default_off_and_clear() {
    using tabletfx::ThreeBandDrive;
    ThreeBandDrive dry(48000.0F, 2U);
    ThreeBandDrive loaded(48000.0F, 2U);
    const std::array<float, 3U> coefficients{{0.7F, -0.2F, 0.05F}};
    require(!loaded.set_custom_cabinet_ir({}) &&
                loaded.custom_cabinet_ir_tap_count() == 0U,
            "an empty custom IR must be rejected without loading state");
    std::array<float, ThreeBandDrive::kMaximumCustomCabinetIrTaps + 1U>
        oversized{};
    require(!loaded.set_custom_cabinet_ir(oversized),
            "custom IRs above the fixed 512 tap capacity must be rejected");
    const std::array<float, 2U> nonfinite{{0.5F,
        std::numeric_limits<float>::quiet_NaN()}};
    require(!loaded.set_custom_cabinet_ir(nonfinite) &&
                loaded.custom_cabinet_ir_tap_count() == 0U,
            "nonfinite custom IR coefficients must be rejected");
    const std::array<float, 2U> infinite{{0.5F,
        std::numeric_limits<float>::infinity()}};
    require(!loaded.set_custom_cabinet_ir(infinite),
            "infinite custom IR coefficients must be rejected");
    const std::array<float, 2U> oversized_finite{{0.5F, 16.1F}};
    require(!loaded.set_custom_cabinet_ir(oversized_finite) &&
                loaded.custom_cabinet_ir_tap_count() == 0U,
            "finite coefficients outside the documented magnitude bound must be rejected");
    require(loaded.set_custom_cabinet_ir(coefficients) &&
                loaded.custom_cabinet_ir_tap_count() == coefficients.size(),
            "a finite custom IR within the fixed capacity must load");
    const std::array<float, 2U> negative_group_delay{{1.0F, -0.5F}};
    require(!loaded.set_custom_cabinet_ir(negative_group_delay) &&
                loaded.custom_cabinet_ir_tap_count() == coefficients.size(),
            "an IR with negative group delay at the alignment reference must be rejected without replacing the active coefficients");
    constexpr double kTwoPi = 6.283185307179586476925286766559;
    const double alignment_omega = kTwoPi * 180.0 / 48000.0;
    const std::array<float, 3U> notch_at_alignment{{
        1.0F, static_cast<float>(-2.0 * std::cos(alignment_omega)), 1.0F}};
    require(!loaded.set_custom_cabinet_ir(notch_at_alignment) &&
                loaded.custom_cabinet_ir_tap_count() == coefficients.size(),
            "an IR with an undefined group delay at the alignment reference must be rejected without replacing the active coefficients");

    std::vector<float> input(2048U);
    for (std::size_t index = 0U; index < input.size(); ++index) {
        input[index] = 0.6F * std::sin(static_cast<float>(index) * 0.073F);
    }
    auto dry_output = input;
    auto loaded_output = input;
    dry.process(dry_output, 2U);
    loaded.process(loaded_output, 2U);
    const std::size_t loaded_latency = loaded.fixed_latency_frames();
    for (std::size_t frame = 0U; frame < input.size() / 2U; ++frame) {
        for (std::uint16_t channel = 0U; channel < 2U; ++channel) {
            const float expected = frame >= loaded_latency
                ? dry_output[(frame - loaded_latency) * 2U + channel]
                : 0.0F;
            require(near(loaded_output[frame * 2U + channel], expected,
                         2.0e-6F),
                    "a loaded but disabled IR must preserve neutral output at its reported latency");
        }
    }
    require(loaded.clear_custom_cabinet_ir() &&
                loaded.custom_cabinet_ir_tap_count() == 0U &&
                loaded.fixed_latency_frames() == 0U,
            "a disabled IR must be removable after its fade has completed");
}

void test_custom_cabinet_ir_matches_scalar_impulse_reference() {
    using tabletfx::ThreeBandDrive;
    constexpr float sample_rate = 48000.0F;
    const std::array<float, 5U> coefficients{{0.72F, -0.19F, 0.11F,
                                              0.035F, -0.015F}};
    ThreeBandDrive reference(sample_rate, 2U);
    ThreeBandDrive filtered(sample_rate, 2U);
    require(filtered.set_custom_cabinet_ir(coefficients),
            "the scalar reference fixture must load its finite FIR");
    const std::array<float, 2U> out_of_range{{0.3F, 16.1F}};
    require(!filtered.set_custom_cabinet_ir(out_of_range) &&
                filtered.custom_cabinet_ir_tap_count() == coefficients.size(),
            "an out-of-range replacement must preserve the previously loaded IR");
    auto parameters = reference.parameters();
    parameters.low_mute = true;
    auto filtered_parameters = parameters;
    filtered_parameters.custom_cabinet_ir_enabled = true;
    reference.set_parameters(parameters);
    filtered.set_parameters(filtered_parameters);
    reference.reset();
    filtered.reset();

    constexpr std::size_t frame_count = 1800U;
    std::vector<float> input(frame_count * 2U, 0.0F);
    input[0] = 0.8F;
    input[1] = -0.55F;
    auto unfiltered = input;
    auto actual = input;
    reference.process(unfiltered, 2U);
    filtered.process(actual, 2U);

    for (std::size_t frame = 0U; frame < frame_count; ++frame) {
        for (std::uint16_t channel = 0U; channel < 2U; ++channel) {
            float expected = 0.0F;
            for (std::size_t tap = 0U;
                 tap < coefficients.size() && tap <= frame; ++tap) {
                expected += coefficients[tap] *
                    unfiltered[(frame - tap) * 2U + channel];
            }
            require(near(actual[frame * 2U + channel], expected, 3.0e-5F),
                    "custom FIR output must match scalar convolution independently per channel");
        }
    }
}

void test_custom_cabinet_ir_aligns_low_dry_and_bypass_latency() {
    using tabletfx::ThreeBandDrive;
    constexpr float sample_rate = 48000.0F;
    constexpr std::array<float, 5U> coefficients{
        0.05F, 0.20F, 0.50F, 0.20F, 0.05F};
    constexpr std::size_t frames = 1024U;

    ThreeBandDrive effect(sample_rate, 1U);
    require(effect.set_custom_cabinet_ir(coefficients),
            "phase-alignment fixture must load a symmetric FIR");
    require(effect.fixed_latency_frames() == 2U,
            "a loaded five-tap linear-phase FIR must report its two-frame group delay before enable");

    std::array<float, frames> input{};
    input[0U] = 0.8F;
    input[1U] = -0.35F;
    input[29U] = 0.22F;

    auto disabled_output = input;
    effect.process(disabled_output, 1U);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float expected = frame >= 2U ? input[frame - 2U] : 0.0F;
        require(near(disabled_output[frame], expected, 2.0e-6F),
                "a loaded but disabled IR must keep its stable group-delay alignment");
    }

    auto parameters = effect.parameters();
    parameters.custom_cabinet_ir_enabled = true;
    effect.set_parameters(parameters);
    effect.reset();
    require(effect.fixed_latency_frames() == 2U,
            "a five-tap linear-phase FIR must report its two-frame group delay");

    ThreeBandDrive low_reference(sample_rate, 1U);
    auto low_parameters = low_reference.parameters();
    low_parameters.low_solo = true;
    low_reference.set_parameters(low_parameters);
    low_reference.reset();
    ThreeBandDrive mid_high_reference(sample_rate, 1U);
    auto mid_high_parameters = mid_high_reference.parameters();
    mid_high_parameters.low_mute = true;
    mid_high_reference.set_parameters(mid_high_parameters);
    mid_high_reference.reset();

    auto low_output = input;
    auto mid_high_output = input;
    low_reference.process(low_output, 1U);
    mid_high_reference.process(mid_high_output, 1U);

    auto output = input;
    effect.process(output, 1U);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        float expected = frame >= 2U ? low_output[frame - 2U] : 0.0F;
        for (std::size_t tap = 0U; tap < coefficients.size(); ++tap) {
            if (tap <= frame) {
                expected += coefficients[tap] * mid_high_output[frame - tap];
            }
        }
        require(near(output[frame], expected, 2.0e-5F),
                "the Low band must align with the Mid/High FIR at the crossover");
    }

    effect.reset();
    auto dry = input;
    effect.process(output, 1U);
    require(effect.align_block_mix_dry(dry, 1U, 50U),
            "custom FIR block Mix must provide an aligned dry path");
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float expected = frame >= 2U ? input[frame - 2U] : 0.0F;
        require(near(dry[frame], expected, 1.0e-6F),
                "block-Mix dry audio must use the custom FIR group delay");
    }

    effect.reset();
    auto bypass = input;
    effect.process_bypassed(bypass, 1U);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float expected = frame >= 2U ? input[frame - 2U] : 0.0F;
        require(near(bypass[frame], expected, 1.0e-6F),
                "bypass must retain the loaded FIR latency without a time jump");
    }

    parameters.oversampling_4x = true;
    effect.set_parameters(parameters);
    require(effect.target_latency_frames() ==
                2U + ThreeBandDrive::kOversamplingLatencyFrames,
            "custom FIR and 4x target latency must add before the quality ramp");
    effect.reset();
    require(effect.fixed_latency_frames() ==
                2U + ThreeBandDrive::kOversamplingLatencyFrames,
            "custom FIR and 4x oversampling latency must add without changing the default path");

    auto oversampled_dry = input;
    effect.process(output, 1U);
    require(effect.align_block_mix_dry(oversampled_dry, 1U, 50U),
            "combined FIR and 4x block Mix must align its dry path");
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        constexpr std::size_t delay =
            2U + ThreeBandDrive::kOversamplingLatencyFrames;
        const float expected = frame >= delay ? input[frame - delay] : 0.0F;
        require(near(oversampled_dry[frame], expected, 1.0e-6F),
                "combined FIR and 4x dry audio must use the summed fixed latency");
    }

    effect.reset();
    auto oversampled_bypass = input;
    effect.process_bypassed(oversampled_bypass, 1U);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        constexpr std::size_t delay =
            2U + ThreeBandDrive::kOversamplingLatencyFrames;
        const float expected = frame >= delay ? input[frame - delay] : 0.0F;
        require(near(oversampled_bypass[frame], expected, 1.0e-6F),
                "combined FIR and 4x bypass must keep the summed fixed latency");
    }
}

void test_custom_cabinet_ir_reference_alignment_is_not_full_band() {
    constexpr double sample_rate_hz = 48000.0;
    constexpr std::array<float, 4U> asymmetric_coefficients{
        0.8F, 0.4F, 0.1F, 0.2F};
    const FirPhaseResponse asymmetric_reference = fir_phase_response(
        asymmetric_coefficients, 180.0, sample_rate_hz);
    const FirPhaseResponse asymmetric_high = fir_phase_response(
        asymmetric_coefficients, 5000.0, sample_rate_hz);
    require(std::abs(asymmetric_reference.group_delay_samples -
                     0.7996490462) < 1.0e-6 &&
                std::abs(asymmetric_high.group_delay_samples -
                         0.4733250187) < 1.0e-6,
            "the asymmetric FIR fixture must have frequency-dependent group delay");

    tabletfx::ThreeBandDrive asymmetric_effect(
        static_cast<float>(sample_rate_hz), 1U);
    require(asymmetric_effect.set_custom_cabinet_ir(asymmetric_coefficients) &&
                asymmetric_effect.fixed_latency_frames() == 1U,
            "the current alignment must round only the 180 Hz reference to one frame");
    const double reference_error = phase_error_degrees(
        asymmetric_reference.phase_radians, 1.0, 180.0, sample_rate_hz);
    const double high_error = phase_error_degrees(
        asymmetric_high.phase_radians, 1.0, 5000.0, sample_rate_hz);
    require(std::abs(reference_error - 0.2701579131) < 1.0e-5 &&
                std::abs(high_error - 11.3000775939) < 1.0e-5 &&
                high_error > reference_error + 10.0,
            "one rounded reference delay must not claim full-band phase alignment");

    constexpr std::array<float, 4U> even_symmetric_coefficients{
        0.1F, 0.4F, 0.4F, 0.1F};
    const FirPhaseResponse even_reference = fir_phase_response(
        even_symmetric_coefficients, 180.0, sample_rate_hz);
    const FirPhaseResponse even_high = fir_phase_response(
        even_symmetric_coefficients, 5000.0, sample_rate_hz);
    tabletfx::ThreeBandDrive even_effect(static_cast<float>(sample_rate_hz), 1U);
    require(even_effect.set_custom_cabinet_ir(even_symmetric_coefficients) &&
                even_effect.fixed_latency_frames() == 2U &&
                std::abs(even_reference.group_delay_samples - 1.5) < 1.0e-12 &&
                std::abs(even_high.group_delay_samples - 1.5) < 1.0e-12,
            "a four-tap linear-phase FIR has a half-sample group delay that rounds to two");
    const double half_sample_error = phase_error_degrees(
        even_high.phase_radians, 2.0, 5000.0, sample_rate_hz);
    require(std::abs(half_sample_error - 18.75) < 1.0e-10,
            "rounding a half-sample delay must leave a half-sample phase offset");
}

void test_custom_cabinet_ir_chunking_and_bypass_reenable_continuity() {
    using tabletfx::ThreeBandDrive;
    using tabletfx::ThreeBandDriveCharacter;
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t frame_count = 4096U;
    const std::array<float, 9U> coefficients{{0.74F, 0.16F, 0.08F,
        0.04F, 0.025F, 0.016F, 0.01F, 0.006F, 0.003F}};
    const std::array<float, 3U> switch_coefficients{{0.25F, 0.5F, 0.25F}};
    ThreeBandDrive whole(sample_rate, 2U);
    ThreeBandDrive chunked(sample_rate, 2U);
    require(whole.set_custom_cabinet_ir(coefficients) &&
                chunked.set_custom_cabinet_ir(coefficients),
            "chunk invariance fixtures must load the same custom FIR");
    auto parameters = whole.parameters();
    parameters.mid_drive = 1.6F;
    parameters.high_drive = 1.1F;
    parameters.mid_character = ThreeBandDriveCharacter::Tube;
    parameters.high_character = ThreeBandDriveCharacter::Fizz;
    parameters.custom_cabinet_ir_enabled = true;
    whole.set_parameters(parameters);
    chunked.set_parameters(parameters);
    whole.reset();
    chunked.reset();

    std::vector<float> input(frame_count * 2U);
    for (std::size_t frame = 0U; frame < frame_count; ++frame) {
        input[frame * 2U] = 0.31F * std::sin(static_cast<float>(frame) * 0.071F);
        input[frame * 2U + 1U] = 0.23F * std::sin(
            static_cast<float>(frame) * 0.113F + 0.4F);
    }
    auto whole_output = input;
    auto chunked_output = input;
    whole.process(whole_output, 2U);
    for (std::size_t offset = 0U; offset < chunked_output.size();) {
        const std::size_t remaining_frames =
            (chunked_output.size() - offset) / 2U;
        const std::size_t frames = std::min<std::size_t>(
            remaining_frames, ((offset / 2U) % 67U) + 1U);
        chunked.process(std::span<float>(chunked_output).subspan(
                            offset, frames * 2U), 2U);
        offset += frames * 2U;
    }
    require(whole_output == chunked_output,
            "stereo FIR state must be invariant to callback partitioning");

    ThreeBandDrive switching(sample_rate, 1U);
    require(switching.set_custom_cabinet_ir(switch_coefficients),
            "switching fixture must load its custom FIR");
    auto switching_parameters = switching.parameters();
    switching_parameters.custom_cabinet_ir_enabled = true;
    switching.set_parameters(switching_parameters);
    switching.reset();
    require(switching.fixed_latency_frames() == 1U,
            "the switch regression must exercise a one-frame aligned FIR path");

    ThreeBandDrive active_reference(sample_rate, 1U);
    require(active_reference.set_custom_cabinet_ir(switch_coefficients),
            "active switch reference must load its custom FIR");
    auto active_parameters = active_reference.parameters();
    active_parameters.custom_cabinet_ir_enabled = true;
    active_reference.set_parameters(active_parameters);
    active_reference.reset();
    ThreeBandDrive bypass_reference(sample_rate, 1U);
    require(bypass_reference.set_custom_cabinet_ir(switch_coefficients),
            "bypass switch reference must load its custom FIR");
    bypass_reference.set_parameters(active_parameters);
    bypass_reference.reset();
    auto active_audio = sine(sample_rate, 440.0F, frame_count, 0.32F);
    auto bypass_audio = active_audio;
    active_reference.process(active_audio, 1U);
    bypass_reference.process_bypassed(bypass_audio, 1U);

    tabletfx::audio::RealtimeEffectChain chain;
    require(chain.add(switching, true),
            "switching fixture must enter the real-time chain");
    auto audio = sine(sample_rate, 440.0F, frame_count, 0.32F);
    std::array<float, 128U> dry_scratch{};
    const auto process_blocks = [&](const std::size_t begin,
                                    const std::size_t end) {
        for (std::size_t first = begin; first < end; first += 128U) {
            const std::size_t count = std::min<std::size_t>(128U, end - first);
            require(chain.process(std::span<float>(audio).subspan(first, count),
                                  1U, std::span<float>(dry_scratch).first(count)),
                    "custom FIR chain must process each transition block");
        }
    };
    process_blocks(0U, 1024U);
    require(chain.set_enabled(0U, false), "the chain must bypass the IR stage");
    process_blocks(1024U, 1536U);
    require(chain.set_enabled(0U, true), "the chain must re-enable the IR stage");
    process_blocks(1536U, frame_count);

    float maximum_step = 0.0F;
    std::size_t maximum_step_frame = 0U;
    for (std::size_t frame = 513U; frame < audio.size(); ++frame) {
        const float step = std::abs(audio[frame] - audio[frame - 1U]);
        if (step > maximum_step) {
            maximum_step = step;
            maximum_step_frame = frame;
        }
    }
    float minimum_window_rms = std::numeric_limits<float>::max();
    for (std::size_t first = 512U; first + 64U <= audio.size(); ++first) {
        minimum_window_rms = std::min(minimum_window_rms,
            rms(std::span<const float>(audio).subspan(first, 64U), 0U));
    }
    if (maximum_step >= 0.12F) {
        throw std::runtime_error(
            "bypass and re-enable must not create a large output step: " +
            std::to_string(maximum_step) + " at frame " +
            std::to_string(maximum_step_frame) + " (1023=" +
            std::to_string(audio[1023U]) + ", 1024=" +
            std::to_string(audio[1024U]) + ", 1025=" +
            std::to_string(audio[1025U]) + ", 1026=" +
            std::to_string(audio[1026U]) + ")");
    }
    require(minimum_window_rms > 0.02F,
            "bypass and re-enable must not create a silent output gap");
    require(std::all_of(audio.begin(), audio.end(), [](const float sample) {
                return std::isfinite(sample);
            }),
            "bypass and re-enable output must remain finite");

    const auto maximum_step_in = [](std::span<const float> samples,
                                    const std::size_t first,
                                    const std::size_t last) {
        float maximum = 0.0F;
        for (std::size_t frame = std::max<std::size_t>(1U, first);
             frame < std::min(samples.size(), last); ++frame) {
            maximum = std::max(maximum,
                std::abs(samples[frame] - samples[frame - 1U]));
        }
        return maximum;
    };
    for (const std::size_t boundary : {1024U, 1536U}) {
        const float reference_step = std::max(
            maximum_step_in(active_audio, boundary - 128U, boundary + 128U),
            maximum_step_in(bypass_audio, boundary - 128U, boundary + 128U));
        const float switched_step = maximum_step_in(
            audio, boundary - 128U, boundary + 128U);
        require(switched_step <= reference_step + 0.02F,
                "custom FIR enable and bypass must not add a switching click over the aligned reference paths");
    }
}

void test_custom_cabinet_ir_oversampled_switch_stays_gapless() {
    using tabletfx::ThreeBandDrive;
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t frame_count = 4096U;
    constexpr std::array<float, 3U> coefficients{{0.25F, 0.5F, 0.25F}};

    ThreeBandDrive switching(sample_rate, 1U);
    require(switching.set_custom_cabinet_ir(coefficients),
            "4x switch fixture must load its FIR");
    auto parameters = switching.parameters();
    parameters.custom_cabinet_ir_enabled = true;
    parameters.oversampling_4x = true;
    switching.set_parameters(parameters);
    switching.reset();
    require(switching.fixed_latency_frames() == 13U,
            "4x switch fixture must use the FIR plus oversampling latency");

    ThreeBandDrive active_reference(sample_rate, 1U);
    require(active_reference.set_custom_cabinet_ir(coefficients),
            "4x active reference must load its FIR");
    auto active_parameters = active_reference.parameters();
    active_parameters.custom_cabinet_ir_enabled = true;
    active_parameters.oversampling_4x = true;
    active_reference.set_parameters(active_parameters);
    auto active_audio = sine(sample_rate, 440.0F, frame_count, 0.32F);
    active_reference.process(active_audio, 1U);

    ThreeBandDrive bypass_reference(sample_rate, 1U);
    require(bypass_reference.set_custom_cabinet_ir(coefficients),
            "4x bypass reference must load its FIR");
    bypass_reference.set_parameters(active_parameters);
    auto bypass_audio = sine(sample_rate, 440.0F, frame_count, 0.32F);
    bypass_reference.process_bypassed(bypass_audio, 1U);

    tabletfx::audio::RealtimeEffectChain chain;
    require(chain.add(switching, false),
            "4x switch fixture must enter the chain bypassed");
    auto audio = sine(sample_rate, 440.0F, frame_count, 0.32F);
    std::array<float, 128U> dry_scratch{};
    const auto process_blocks = [&](const std::size_t begin,
                                    const std::size_t end) {
        for (std::size_t first = begin; first < end; first += 128U) {
            require(chain.process(
                        std::span<float>(audio).subspan(first, 128U), 1U,
                        dry_scratch),
                    "4x switch fixture must process each callback");
        }
    };
    process_blocks(0U, 1024U);
    require(chain.set_enabled(0U, true), "4x path must enable");
    process_blocks(1024U, 2048U);
    require(chain.set_enabled(0U, false), "4x path must bypass");
    process_blocks(2048U, 3072U);
    require(chain.set_enabled(0U, true), "4x path must re-enable");
    process_blocks(3072U, frame_count);

    const auto maximum_step_in = [](std::span<const float> samples,
                                    const std::size_t first,
                                    const std::size_t last) {
        float maximum = 0.0F;
        for (std::size_t frame = std::max<std::size_t>(1U, first);
             frame < std::min(samples.size(), last); ++frame) {
            maximum = std::max(maximum,
                std::abs(samples[frame] - samples[frame - 1U]));
        }
        return maximum;
    };
    for (const std::size_t boundary : {1024U, 2048U, 3072U}) {
        const float reference_step = std::max(
            maximum_step_in(active_audio, boundary - 128U, boundary + 128U),
            maximum_step_in(bypass_audio, boundary - 128U, boundary + 128U));
        const float switched_step = maximum_step_in(
            audio, boundary - 128U, boundary + 128U);
        if (switched_step > reference_step + 0.02F) {
            throw std::runtime_error(
                "oversampled custom FIR switch exceeded its aligned reference at " +
                std::to_string(boundary) + ": switched=" +
                std::to_string(switched_step) + ", reference=" +
                std::to_string(reference_step));
        }
    }
    require(std::all_of(audio.begin(), audio.end(), [](const float sample) {
                return std::isfinite(sample);
            }),
            "oversampled custom FIR switching output must remain finite");
}

void test_post_eq_is_flat_by_default_and_boosts_all_source_centers() {
    using tabletfx::ThreeBandDrive;
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t frame_count = 48000U;
    constexpr std::array<float, 7U> centers{{
        80.0F, 180.0F, 400.0F, 800.0F, 1600.0F, 3000.0F, 5000.0F}};

    ThreeBandDrive neutral(sample_rate, 1U);
    auto neutral_audio = sine(sample_rate, 800.0F, 4096U, 0.1F);
    const auto original = neutral_audio;
    neutral.process(neutral_audio, 1U);
    require(neutral_audio == original && neutral.fixed_latency_frames() == 0U,
            "flat post-EQ defaults must preserve the existing zero-latency output exactly");

    for (std::size_t band = 0U; band < centers.size(); ++band) {
        ThreeBandDrive effect(sample_rate, 1U);
        auto parameters = effect.parameters();
        parameters.post_eq_gain_db[band] = 6.0F;
        effect.set_parameters(parameters);
        auto audio = sine(sample_rate, centers[band], frame_count, 0.1F);
        const float input_amplitude = sine_amplitude(
            audio, sample_rate, centers[band], frame_count / 4U);
        effect.process(audio, 1U);
        const float output_amplitude = sine_amplitude(
            audio, sample_rate, centers[band], frame_count / 4U);
        require(output_amplitude > input_amplitude * 1.7F &&
                    effect.fixed_latency_frames() == 0U,
                "each integrated post-EQ center must boost with no added fixed latency");
    }
}

void test_post_eq_bounds_chunking_and_stereo_isolation() {
    using tabletfx::ThreeBandDrive;
    constexpr float sample_rate = 48000.0F;
    ThreeBandDrive whole(sample_rate, 2U);
    ThreeBandDrive chunked(sample_rate, 2U);
    auto parameters = whole.parameters();
    parameters.post_eq_gain_db = {{-12.0F, -6.0F, -3.0F, 0.0F,
                                   3.0F, 6.0F, 12.0F}};
    whole.set_parameters(parameters);
    chunked.set_parameters(parameters);

    auto invalid = parameters;
    invalid.post_eq_gain_db[0] = -100.0F;
    invalid.post_eq_gain_db[1] = std::numeric_limits<float>::quiet_NaN();
    invalid.post_eq_gain_db[2] = std::numeric_limits<float>::infinity();
    whole.set_parameters(invalid);
    const auto sanitized = whole.parameters().post_eq_gain_db;
    require(sanitized[0] == -12.0F && sanitized[1] == 0.0F &&
                sanitized[2] == 0.0F && sanitized[3] == 0.0F,
            "post-EQ gains must clamp to ±12 dB and replace nonfinite values with flat");
    whole.set_parameters(parameters);

    constexpr std::size_t frame_count = 4096U;
    std::vector<float> input(frame_count * 2U, 0.0F);
    for (std::size_t frame = 0U; frame < frame_count; ++frame) {
        input[frame * 2U + 1U] = 0.2F * std::sin(
            static_cast<float>(frame) * 0.113F);
    }
    auto output_whole = input;
    auto output_chunked = input;
    whole.process(output_whole, 2U);
    for (std::size_t offset = 0U; offset < output_chunked.size();) {
        const std::size_t remaining_frames =
            (output_chunked.size() - offset) / 2U;
        const std::size_t frames = std::min<std::size_t>(
            remaining_frames, ((offset / 2U) % 71U) + 1U);
        chunked.process(std::span<float>(output_chunked).subspan(
                            offset, frames * 2U), 2U);
        offset += frames * 2U;
    }
    require(output_whole == output_chunked,
            "seven-band post-EQ state and control ramps must be block-partition invariant");
    require(std::all_of(output_whole.begin(), output_whole.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "post-EQ must remain finite across the full ±12 dB control range");
    for (std::size_t frame = 0U; frame < frame_count; ++frame) {
        require(output_whole[frame * 2U] == 0.0F,
                "right-channel post-EQ state must not leak into the left channel");
    }
}

void test_post_eq_bypass_switch_is_gapless() {
    using tabletfx::ThreeBandDrive;
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t frame_count = 8192U;
    ThreeBandDrive effect(sample_rate, 1U);
    auto parameters = effect.parameters();
    parameters.post_eq_gain_db[3] = 9.0F;
    effect.set_parameters(parameters);
    tabletfx::audio::RealtimeEffectChain chain;
    require(chain.add(effect, true),
            "post-EQ transition fixture must enter the real-time chain");
    auto audio = sine(sample_rate, 800.0F, frame_count, 0.25F);
    std::array<float, 128U> dry_scratch{};
    const auto process_blocks = [&](const std::size_t begin,
                                    const std::size_t end) {
        for (std::size_t first = begin; first < end; first += 128U) {
            const std::size_t count = std::min<std::size_t>(128U, end - first);
            require(chain.process(std::span<float>(audio).subspan(first, count),
                                  1U,
                                  std::span<float>(dry_scratch).first(count)),
                    "post-EQ transition chain must process every block");
        }
    };
    process_blocks(0U, 2048U);
    require(chain.set_enabled(0U, false), "post-EQ must bypass in the chain");
    process_blocks(2048U, 4096U);
    require(chain.set_enabled(0U, true), "post-EQ must re-enable in the chain");
    process_blocks(4096U, frame_count);

    float maximum_step = 0.0F;
    for (std::size_t frame = 513U; frame < audio.size(); ++frame) {
        maximum_step = std::max(
            maximum_step, std::abs(audio[frame] - audio[frame - 1U]));
    }
    float minimum_window_rms = std::numeric_limits<float>::max();
    for (std::size_t first = 512U; first + 64U <= audio.size(); ++first) {
        minimum_window_rms = std::min(
            minimum_window_rms,
            rms(std::span<const float>(audio).subspan(first, 64U), 0U));
    }
    require(maximum_step < 0.16F && minimum_window_rms > 0.08F &&
                std::all_of(audio.begin(), audio.end(), [](float sample) {
                    return std::isfinite(sample);
                }),
            "post-EQ bypass and re-enable must remain finite, audible, and gapless");
}

void test_no_process_allocations() {
    tabletfx::ThreeBandDrive effect(48000.0F, 2U);
    auto parameters = effect.parameters();
    parameters.mid_drive = 2.0F;
    parameters.high_drive = 1.5F;
    parameters.post_eq_gain_db = {{-6.0F, -3.0F, 0.0F, 3.0F,
                                   6.0F, 9.0F, 12.0F}};
    parameters.mid_character = tabletfx::ThreeBandDriveCharacter::Tube;
    parameters.high_character = tabletfx::ThreeBandDriveCharacter::Fizz;
    effect.set_parameters(parameters);
    std::vector<float> audio(128U * 2U, 0.15F);

    g_allocation_count.store(0U, std::memory_order_relaxed);
    g_count_allocations.store(true, std::memory_order_relaxed);
    parameters.mid_character = tabletfx::ThreeBandDriveCharacter::Fuzz;
    effect.set_parameters(parameters);
    for (std::size_t callback = 0U; callback < 100U; ++callback) {
        effect.process(audio, 2U);
    }
    g_count_allocations.store(false, std::memory_order_relaxed);
    require(g_allocation_count.load(std::memory_order_relaxed) == 0U,
            "process must not allocate");

    tabletfx::ThreeBandDrive oversampled_effect(48000.0F, 2U);
    parameters = oversampled_effect.parameters();
    parameters.mid_drive = 2.0F;
    parameters.high_drive = 1.5F;
    parameters.mid_character = tabletfx::ThreeBandDriveCharacter::Tube;
    parameters.high_character = tabletfx::ThreeBandDriveCharacter::Fizz;
    parameters.oversampling_4x = true;
    oversampled_effect.set_parameters(parameters);
    std::vector<float> oversampled_audio(128U * 2U, 0.15F);
    g_allocation_count.store(0U, std::memory_order_relaxed);
    g_count_allocations.store(true, std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 100U; ++callback) {
        oversampled_effect.process(oversampled_audio, 2U);
    }
    g_count_allocations.store(false, std::memory_order_relaxed);
    require(g_allocation_count.load(std::memory_order_relaxed) == 0U,
            "4x processing must not allocate");

    tabletfx::ThreeBandDrive cabinet_effect(48000.0F, 2U);
    std::array<float, tabletfx::ThreeBandDrive::kMaximumCustomCabinetIrTaps>
        coefficients{};
    for (std::size_t tap = 0U; tap < coefficients.size(); ++tap) {
        coefficients[tap] = 0.001F * std::exp(-static_cast<float>(tap) / 90.0F);
    }
    require(cabinet_effect.set_custom_cabinet_ir(coefficients),
            "allocation fixture must load a full-size custom FIR");
    parameters = cabinet_effect.parameters();
    parameters.custom_cabinet_ir_enabled = true;
    cabinet_effect.set_parameters(parameters);
    cabinet_effect.reset();
    std::vector<float> cabinet_audio(128U * 2U, 0.15F);
    g_allocation_count.store(0U, std::memory_order_relaxed);
    g_count_allocations.store(true, std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 100U; ++callback) {
        cabinet_effect.process(cabinet_audio, 2U);
    }
    g_count_allocations.store(false, std::memory_order_relaxed);
    require(g_allocation_count.load(std::memory_order_relaxed) == 0U,
            "active 512 tap custom FIR processing must not allocate");
}

} // namespace

void* operator new(std::size_t size) {
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        if (g_count_allocations.load(std::memory_order_relaxed)) {
            g_allocation_count.fetch_add(1U, std::memory_order_relaxed);
        }
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        if (g_count_allocations.load(std::memory_order_relaxed)) {
            g_allocation_count.fetch_add(1U, std::memory_order_relaxed);
        }
        return memory;
    }
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    test_defaults_bounds_and_memory();
    test_neutral_exact_recombination_and_bad_samples();
    test_band_isolation_and_controls();
    test_rates_and_finite_saturated_spectrum();
    test_independent_mid_and_high_characters();
    test_oversampling_quality_is_opt_in_and_reports_latency();
    test_oversampling_aligns_all_bands();
    test_oversampling_reduces_high_band_alias_products();
    test_oversampling_quality_switch_has_no_audio_gap();
    test_character_switch_is_smooth_and_partition_invariant();
    test_ramp_reset_and_chunk_invariance();
    test_oversampling_chunk_invariance();
    test_oversampling_block_mix_aligns_dry_path();
    test_oversampling_block_mix_transition_has_no_gap();
    test_custom_cabinet_ir_validation_default_off_and_clear();
    test_custom_cabinet_ir_matches_scalar_impulse_reference();
    test_custom_cabinet_ir_aligns_low_dry_and_bypass_latency();
    test_custom_cabinet_ir_reference_alignment_is_not_full_band();
    test_custom_cabinet_ir_chunking_and_bypass_reenable_continuity();
    test_custom_cabinet_ir_oversampled_switch_stays_gapless();
    test_post_eq_is_flat_by_default_and_boosts_all_source_centers();
    test_post_eq_bounds_chunking_and_stereo_isolation();
    test_post_eq_bypass_switch_is_gapless();
    test_no_process_allocations();
}
