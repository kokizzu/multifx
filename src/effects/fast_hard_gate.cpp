#include "tabletfx/effects/fast_hard_gate.hpp"

#include <algorithm>
#include <cmath>
#include <limits>

namespace tabletfx {
namespace {

constexpr float kMinimumSampleRate = 1.0F;
constexpr float kMaximumSampleRate = 384000.0F;
constexpr float kMinimumAttackMs = 0.05F;
constexpr float kMinimumReleaseMs = 0.5F;

float decibels_to_linear(float decibels) noexcept {
    return std::pow(10.0F, decibels * 0.05F);
}

float time_coefficient(float milliseconds, float sample_rate) noexcept {
    const double samples = static_cast<double>(milliseconds) *
                           0.001 * static_cast<double>(sample_rate);
    if (!(samples > 0.0)) return 0.0F;
    return static_cast<float>(std::exp(-1.0 / samples));
}

std::size_t duration_samples(float milliseconds, float sample_rate) noexcept {
    const double samples = static_cast<double>(milliseconds) *
                           0.001 * static_cast<double>(sample_rate);
    const double bounded = std::clamp(
        samples, 0.0,
        static_cast<double>(std::numeric_limits<std::size_t>::max()));
    return static_cast<std::size_t>(std::llround(bounded));
}

} // namespace

FastHardGate::FastHardGate(float sample_rate,
                           FastHardGateParameters parameters) noexcept {
    configure(sample_rate, parameters);
    reset();
}

void FastHardGate::configure(float sample_rate,
                             FastHardGateParameters parameters) noexcept {
    sample_rate_ = std::isfinite(sample_rate) &&
                           sample_rate >= kMinimumSampleRate &&
                           sample_rate <= kMaximumSampleRate
                       ? sample_rate
                       : 48000.0F;

    parameters_.threshold_db = std::isfinite(parameters.threshold_db)
                                   ? std::clamp(parameters.threshold_db,
                                                -120.0F, 0.0F)
                                   : -55.0F;
    parameters_.floor_db = std::isfinite(parameters.floor_db)
                               ? std::clamp(parameters.floor_db, -120.0F,
                                            parameters_.threshold_db)
                               : -96.0F;
    parameters_.hysteresis_db = std::isfinite(parameters.hysteresis_db)
                                    ? std::clamp(parameters.hysteresis_db,
                                                 0.0F, 24.0F)
                                    : 4.0F;
    parameters_.attack_ms = std::isfinite(parameters.attack_ms)
                                ? std::clamp(parameters.attack_ms,
                                             kMinimumAttackMs, 100.0F)
                                : 0.2F;
    parameters_.hold_ms = std::isfinite(parameters.hold_ms)
                              ? std::clamp(parameters.hold_ms, 0.0F, 5000.0F)
                              : 35.0F;
    parameters_.release_ms = std::isfinite(parameters.release_ms)
                                 ? std::clamp(parameters.release_ms,
                                              kMinimumReleaseMs, 1000.0F)
                                 : 30.0F;

    open_threshold_ = decibels_to_linear(parameters_.threshold_db);
    close_threshold_ = decibels_to_linear(
        std::max(-144.0F,
                 parameters_.threshold_db - parameters_.hysteresis_db));
    floor_gain_ = decibels_to_linear(parameters_.floor_db);
    attack_coefficient_ = time_coefficient(parameters_.attack_ms, sample_rate_);
    release_coefficient_ = time_coefficient(parameters_.release_ms, sample_rate_);
    hold_duration_samples_ = duration_samples(parameters_.hold_ms, sample_rate_);
    hold_remaining_samples_ =
        std::min(hold_remaining_samples_, hold_duration_samples_);
    gain_ = std::clamp(gain_, floor_gain_, 1.0F);
}

void FastHardGate::process(std::span<float> interleaved,
                           std::uint16_t channels) noexcept {
    process_impl(interleaved, channels, {}, 0U, false);
}

void FastHardGate::process_with_detector(
    std::span<float> interleaved, std::uint16_t channels,
    std::span<const float> detector,
    std::uint16_t detector_channels) noexcept {
    process_impl(interleaved, channels, detector, detector_channels, true);
}

void FastHardGate::process_impl(
    std::span<float> interleaved, std::uint16_t channels,
    std::span<const float> detector, std::uint16_t detector_channels,
    bool use_external_detector) noexcept {
    if (channels == 0U) return;

    if (use_external_detector &&
        ((channels != 1U && channels != 2U) ||
         interleaved.size() % channels != 0U ||
         (detector_channels != 1U && detector_channels != 2U) ||
         detector.size() % detector_channels != 0U ||
         interleaved.size() / channels !=
             detector.size() / detector_channels)) {
        return;
    }

    const std::size_t frames = interleaved.size() / channels;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        const std::size_t offset = frame * channels;
        float peak = 0.0F;
        if (use_external_detector) {
            const std::size_t detector_offset =
                frame * detector_channels;
            for (std::uint16_t channel = 0U; channel < detector_channels;
                 ++channel) {
                const float sample = detector[detector_offset + channel];
                if (std::isfinite(sample)) {
                    peak = std::max(peak, std::abs(sample));
                }
            }
        } else {
            for (std::uint16_t channel = 0; channel < channels; ++channel) {
                const float sample = interleaved[offset + channel];
                if (std::isfinite(sample)) {
                    peak = std::max(peak, std::abs(sample));
                }
            }
        }

        if (!open_) {
            if (peak >= open_threshold_) {
                open_ = true;
                hold_remaining_samples_ = hold_duration_samples_;
            }
        } else if (peak >= close_threshold_) {
            hold_remaining_samples_ = hold_duration_samples_;
        } else if (hold_remaining_samples_ > 0U) {
            --hold_remaining_samples_;
        } else {
            open_ = false;
        }

        const float target_gain = open_ ? 1.0F : floor_gain_;
        const float coefficient = target_gain > gain_
                                      ? attack_coefficient_
                                      : release_coefficient_;
        gain_ = coefficient * gain_ + (1.0F - coefficient) * target_gain;
        for (std::uint16_t channel = 0; channel < channels; ++channel) {
            const std::size_t index = offset + channel;
            const float sample = interleaved[index];
            interleaved[index] = std::isfinite(sample) ? sample * gain_ : 0.0F;
        }
    }
}

void FastHardGate::reset() noexcept {
    open_ = false;
    hold_remaining_samples_ = 0U;
    gain_ = floor_gain_;
}

} // namespace tabletfx
