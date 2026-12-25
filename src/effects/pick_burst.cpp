#include "tabletfx/effects/pick_burst.hpp"

#include <algorithm>
#include <cmath>

namespace tabletfx {
namespace {

constexpr float kDefaultSampleRate = 48000.0F;
constexpr float kMaximumSampleRate = 384000.0F;
constexpr float kRearmThresholdRatio = 0.35F;
constexpr float kRearmQuietMs = 12.0F;
constexpr float kMaximumInput = 16.0F;
constexpr float kMaximumOutput = 8.0F;

float finite_or(float value, float fallback) noexcept {
    return std::isfinite(value) ? value : fallback;
}

float db_to_linear(float decibels) noexcept {
    return std::pow(10.0F, decibels / 20.0F);
}

} // namespace

PickBurst::PickBurst(float sample_rate, PickBurstParameters parameters) noexcept {
    configure(sample_rate, parameters);
}

void PickBurst::configure(float sample_rate,
                          PickBurstParameters parameters) noexcept {
    sample_rate_ = std::isfinite(sample_rate) && sample_rate >= 8000.0F &&
                           sample_rate <= kMaximumSampleRate
                       ? sample_rate
                       : kDefaultSampleRate;
    parameters_ = sanitize(parameters);
    update_coefficients();
    reset();
}

void PickBurst::set_parameters(PickBurstParameters parameters) noexcept {
    parameters_ = sanitize(parameters);
    update_coefficients();
}

void PickBurst::process(std::span<float> interleaved,
                        std::uint16_t channels) noexcept {
    if ((channels != 1U && channels != 2U) ||
        interleaved.size() % channels != 0U) {
        return;
    }

    const std::size_t channel_count = static_cast<std::size_t>(channels);
    const std::size_t frames = interleaved.size() / channel_count;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const std::size_t offset = frame * channel_count;
        float peak = 0.0F;
        for (std::size_t channel = 0U; channel < channel_count; ++channel) {
            const float sample = interleaved[offset + channel];
            if (std::isfinite(sample)) {
                peak = std::max(peak, std::abs(sample));
            }
        }

        if (armed_ && peak >= threshold_) {
            armed_ = false;
            quiet_samples_ = 0U;
            burst_envelope_ = 1.0F;
            tone_state_ = 0.0F;
        } else if (!armed_) {
            if (peak <= rearm_threshold_) {
                quiet_samples_ = std::min(quiet_samples_ + 1U, rearm_samples_);
                if (quiet_samples_ >= rearm_samples_) {
                    armed_ = true;
                    quiet_samples_ = 0U;
                }
            } else {
                quiet_samples_ = 0U;
            }
        }

        float burst = 0.0F;
        if (burst_envelope_ > 1.0e-5F && parameters_.power > 0.0F) {
            tone_state_ += tone_coefficient_ *
                           (next_noise() - tone_state_);
            burst = tone_state_ * burst_envelope_ * parameters_.power * wet_gain_;
            burst_envelope_ *= decay_coefficient_;
        } else {
            burst_envelope_ = 0.0F;
            tone_state_ = 0.0F;
        }

        for (std::size_t channel = 0U; channel < channel_count; ++channel) {
            const std::size_t index = offset + channel;
            const float raw = interleaved[index];
            if (!std::isfinite(raw)) {
                interleaved[index] = 0.0F;
                continue;
            }
            const float input = std::clamp(raw, -kMaximumInput, kMaximumInput);
            const float output = input + parameters_.mix * burst;
            interleaved[index] = std::isfinite(output)
                                     ? std::clamp(output, -kMaximumOutput,
                                                  kMaximumOutput)
                                     : input;
        }
    }
}

void PickBurst::reset() noexcept {
    burst_envelope_ = 0.0F;
    tone_state_ = 0.0F;
    quiet_samples_ = 0U;
    random_state_ = 0x6D2B79F5U;
    armed_ = true;
}

PickBurstParameters PickBurst::sanitize(
    PickBurstParameters parameters) const noexcept {
    const PickBurstParameters defaults{};
    const float tone_maximum = std::min(12000.0F, sample_rate_ * 0.45F);
    const auto bounded = [](float value, float fallback, float minimum,
                            float maximum) noexcept {
        return std::clamp(finite_or(value, fallback), minimum, maximum);
    };
    parameters.threshold_db = bounded(parameters.threshold_db,
                                      defaults.threshold_db, -48.0F, -6.0F);
    parameters.decay_ms = bounded(parameters.decay_ms, defaults.decay_ms,
                                  80.0F, 1200.0F);
    parameters.power = bounded(parameters.power, defaults.power, 0.0F, 1.0F);
    parameters.tone_hz = bounded(parameters.tone_hz, defaults.tone_hz,
                                 300.0F, tone_maximum);
    parameters.mix = bounded(parameters.mix, defaults.mix, 0.0F, 1.0F);
    parameters.level_db = bounded(parameters.level_db, defaults.level_db,
                                  -24.0F, 12.0F);
    return parameters;
}

void PickBurst::update_coefficients() noexcept {
    threshold_ = db_to_linear(parameters_.threshold_db);
    rearm_threshold_ = threshold_ * kRearmThresholdRatio;
    const float decay_samples =
        parameters_.decay_ms * 0.001F * sample_rate_;
    decay_coefficient_ = std::exp(-1.0F / std::max(decay_samples, 1.0F));
    tone_coefficient_ = 1.0F - std::exp(
        -6.2831853071795864769F * parameters_.tone_hz / sample_rate_);
    wet_gain_ = db_to_linear(parameters_.level_db);
    rearm_samples_ = static_cast<std::uint32_t>(std::clamp(
        std::lround(kRearmQuietMs * 0.001F * sample_rate_), 1L,
        static_cast<long>(kMaximumSampleRate * kRearmQuietMs * 0.001F)));
    quiet_samples_ = std::min(quiet_samples_, rearm_samples_);
}

float PickBurst::next_noise() noexcept {
    std::uint32_t value = random_state_;
    value ^= value << 13U;
    value ^= value >> 17U;
    value ^= value << 5U;
    random_state_ = value;
    return static_cast<float>(value >> 8U) * (2.0F / 16777215.0F) - 1.0F;
}

} // namespace tabletfx
