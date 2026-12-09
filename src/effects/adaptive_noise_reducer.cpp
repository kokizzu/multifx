#include "tabletfx/effects/adaptive_noise_reducer.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <numbers>

namespace tabletfx {
namespace {

constexpr float kMinimumSampleRate = 8000.0F;
constexpr float kMaximumSampleRate = 384000.0F;
constexpr float kDefaultSampleRate = 48000.0F;
constexpr float kAdaptationRate = 0.00008F;
constexpr float kMaximumCoefficient = 2.0F;
constexpr float kEnvelopeAttackMs = 1.0F;
constexpr float kEnvelopeReleaseMs = 25.0F;
constexpr float kStrengthSmoothingMs = 10.0F;

float db_to_linear(float value) noexcept {
    return std::pow(10.0F, value * 0.05F);
}

float time_coefficient(float milliseconds, float sample_rate) noexcept {
    const double samples = static_cast<double>(milliseconds) * 0.001 *
                           static_cast<double>(sample_rate);
    return static_cast<float>(std::exp(-1.0 / samples));
}

std::size_t milliseconds_to_samples(float milliseconds,
                                    float sample_rate) noexcept {
    const double samples = static_cast<double>(milliseconds) * 0.001 *
                           static_cast<double>(sample_rate);
    return static_cast<std::size_t>(std::llround(samples));
}

ACLineFrequency bounded_frequency(ACLineFrequency frequency) noexcept {
    switch (frequency) {
    case ACLineFrequency::Hz50:
    case ACLineFrequency::Hz60:
        return frequency;
    default:
        return ACLineFrequency::Hz50;
    }
}

} // namespace

AdaptiveNoiseReducer::AdaptiveNoiseReducer(
    float sample_rate, AdaptiveNoiseReducerParameters parameters) noexcept {
    configure(sample_rate, parameters);
    reset();
}

void AdaptiveNoiseReducer::configure(
    float sample_rate, AdaptiveNoiseReducerParameters parameters) noexcept {
    const float next_sample_rate = std::isfinite(sample_rate) &&
                                           sample_rate >= kMinimumSampleRate &&
                                           sample_rate <= kMaximumSampleRate
                                       ? sample_rate
                                       : kDefaultSampleRate;
    parameters.line_frequency = bounded_frequency(parameters.line_frequency);
    parameters.strength_percent = std::isfinite(parameters.strength_percent)
                                      ? std::clamp(parameters.strength_percent,
                                                   0.0F, 100.0F)
                                      : 75.0F;
    parameters.learn_below_dbfs = std::isfinite(parameters.learn_below_dbfs)
                                      ? std::clamp(parameters.learn_below_dbfs,
                                                   -72.0F, -12.0F)
                                      : -36.0F;
    parameters.quiet_hold_ms = std::isfinite(parameters.quiet_hold_ms)
                                   ? std::clamp(parameters.quiet_hold_ms,
                                                50.0F, 2000.0F)
                                   : 250.0F;

    const bool oscillator_change = sample_rate_ != next_sample_rate ||
                                   parameters_.line_frequency !=
                                       parameters.line_frequency;
    sample_rate_ = next_sample_rate;
    parameters_ = parameters;
    strength_target_ = parameters_.strength_percent * 0.01F;
    strength_smoothing_coefficient_ =
        time_coefficient(kStrengthSmoothingMs, sample_rate_);
    envelope_attack_coefficient_ =
        time_coefficient(kEnvelopeAttackMs, sample_rate_);
    envelope_release_coefficient_ =
        time_coefficient(kEnvelopeReleaseMs, sample_rate_);
    learn_threshold_linear_ = db_to_linear(parameters_.learn_below_dbfs);
    quiet_hold_samples_ = milliseconds_to_samples(parameters_.quiet_hold_ms,
                                                  sample_rate_);

    if (oscillator_change) {
        configure_oscillators();
        coefficients_ = {};
        envelope_ = 0.0F;
        quiet_samples_ = 0U;
    }
}

void AdaptiveNoiseReducer::configure_oscillators() noexcept {
    const double fundamental = parameters_.line_frequency == ACLineFrequency::Hz50
                                   ? 50.0
                                   : 60.0;
    for (std::size_t harmonic = 0; harmonic < kHarmonicCount; ++harmonic) {
        const double frequency = fundamental * static_cast<double>(harmonic + 1U);
        const double angle = 2.0 * std::numbers::pi * frequency /
                             static_cast<double>(sample_rate_);
        oscillator_sine_[harmonic] = 0.0;
        oscillator_cosine_[harmonic] = 1.0;
        sine_step_[harmonic] = std::sin(angle);
        cosine_step_[harmonic] = std::cos(angle);
    }
}

void AdaptiveNoiseReducer::process(std::span<float> interleaved,
                                   std::uint16_t channels) noexcept {
    if (channels == 0U || channels > 2U) return;
    const std::size_t frames = interleaved.size() / channels;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        const std::size_t offset = frame * channels;
        std::array<float, 2> input{};
        float detector = 0.0F;
        for (std::uint16_t channel = 0; channel < channels; ++channel) {
            const float sample = interleaved[offset + channel];
            input[channel] = std::isfinite(sample) ? sample : 0.0F;
            detector = std::max(detector, std::abs(input[channel]));
        }

        const float envelope_coefficient = detector > envelope_
                                               ? envelope_attack_coefficient_
                                               : envelope_release_coefficient_;
        envelope_ = envelope_coefficient * envelope_ +
                    (1.0F - envelope_coefficient) * detector;
        if (envelope_ <= learn_threshold_linear_) {
            if (quiet_samples_ < quiet_hold_samples_) ++quiet_samples_;
        } else {
            quiet_samples_ = 0U;
        }
        const bool learning = quiet_samples_ >= quiet_hold_samples_;
        strength_ = strength_smoothing_coefficient_ * strength_ +
                    (1.0F - strength_smoothing_coefficient_) * strength_target_;

        std::array<double, kHarmonicCount> sine_basis{};
        std::array<double, kHarmonicCount> cosine_basis{};
        std::array<float, 2> predicted{};
        for (std::size_t harmonic = 0; harmonic < kHarmonicCount; ++harmonic) {
            sine_basis[harmonic] = oscillator_sine_[harmonic];
            cosine_basis[harmonic] = oscillator_cosine_[harmonic];
            for (std::uint16_t channel = 0; channel < channels; ++channel) {
                predicted[channel] +=
                    coefficients_[channel].sine[harmonic] *
                        static_cast<float>(sine_basis[harmonic]) +
                    coefficients_[channel].cosine[harmonic] *
                        static_cast<float>(cosine_basis[harmonic]);
            }
        }

        for (std::uint16_t channel = 0; channel < channels; ++channel) {
            const float output = input[channel] - strength_ * predicted[channel];
            interleaved[offset + channel] = std::isfinite(output) ? output : 0.0F;
            if (!learning) continue;

            const float error = input[channel] - predicted[channel];
            for (std::size_t harmonic = 0; harmonic < kHarmonicCount; ++harmonic) {
                auto& sine_weight = coefficients_[channel].sine[harmonic];
                auto& cosine_weight = coefficients_[channel].cosine[harmonic];
                sine_weight = std::clamp(
                    sine_weight + 2.0F * kAdaptationRate * error *
                                      static_cast<float>(sine_basis[harmonic]),
                    -kMaximumCoefficient, kMaximumCoefficient);
                cosine_weight = std::clamp(
                    cosine_weight + 2.0F * kAdaptationRate * error *
                                        static_cast<float>(cosine_basis[harmonic]),
                    -kMaximumCoefficient, kMaximumCoefficient);
            }
        }

        for (std::size_t harmonic = 0; harmonic < kHarmonicCount; ++harmonic) {
            const double sine = oscillator_sine_[harmonic];
            const double cosine = oscillator_cosine_[harmonic];
            oscillator_sine_[harmonic] = sine * cosine_step_[harmonic] +
                                          cosine * sine_step_[harmonic];
            oscillator_cosine_[harmonic] = cosine * cosine_step_[harmonic] -
                                            sine * sine_step_[harmonic];
        }
    }
}

void AdaptiveNoiseReducer::reset() noexcept {
    coefficients_ = {};
    oscillator_sine_.fill(0.0);
    oscillator_cosine_.fill(1.0);
    envelope_ = 0.0F;
    quiet_samples_ = 0U;
    strength_ = strength_target_;
}

} // namespace tabletfx
