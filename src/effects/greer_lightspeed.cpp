#include "tabletfx/effects/greer_lightspeed.hpp"

#include <algorithm>
#include <cmath>

namespace tabletfx {
namespace {

constexpr float kPi = 3.14159265358979323846F;
constexpr float kMinimumSampleRate = 8000.0F;
constexpr float kMaximumSampleRate = 384000.0F;

float soft_clip(float sample) noexcept {
    const float magnitude = std::abs(sample);
    if (magnitude >= 3.0F) return std::copysign(1.0F, sample);
    const float squared = sample * sample;
    return sample * (27.0F + squared) / (27.0F + 9.0F * squared);
}

} // namespace

GreerLightspeed::GreerLightspeed(
    float sample_rate, GreerLightspeedParameters parameters) noexcept {
    configure(sample_rate, parameters);
}

void GreerLightspeed::configure(
    float sample_rate, GreerLightspeedParameters parameters) noexcept {
    sample_rate_ = std::isfinite(sample_rate) &&
                           sample_rate >= kMinimumSampleRate &&
                           sample_rate <= kMaximumSampleRate
                       ? sample_rate
                       : 48000.0F;
    parameters_ = sanitize(parameters);
    update_targets();
    reset();
}

void GreerLightspeed::set_parameters(
    GreerLightspeedParameters parameters) noexcept {
    parameters_ = sanitize(parameters);
    update_targets();
}

void GreerLightspeed::process(std::span<float> interleaved,
                              std::uint16_t channels) noexcept {
    if (channels == 0U || channels > lowpass_state_.size()) return;
    const std::size_t channel_count = channels;
    const std::size_t complete_samples =
        interleaved.size() - interleaved.size() % channel_count;
    for (std::size_t offset = 0U; offset < complete_samples;
         offset += channel_count) {
        for (std::size_t control = 0U; control < current_controls_.size();
             ++control) {
            current_controls_[control] +=
                (target_controls_[control] - current_controls_[control]) *
                smoothing_alpha_;
        }
        const float drive_amount = std::clamp(
            (current_controls_[0U] - 1.0F) / 11.0F, 0.0F, 1.0F);
        for (std::size_t channel = 0U; channel < channel_count; ++channel) {
            float& sample = interleaved[offset + channel];
            float& low = lowpass_state_[channel];
            if (!std::isfinite(sample)) {
                sample = 0.0F;
                low = 0.0F;
                continue;
            }

            const float input = std::clamp(sample, -16.0F, 16.0F);
            const float saturated = soft_clip(input * current_controls_[0U]);
            const float driven = input + drive_amount * (saturated - input);
            low += current_controls_[3U] * (driven - low);
            const float high = driven - low;
            sample = std::clamp(
                (low + high * current_controls_[1U]) * current_controls_[2U],
                -8.0F, 8.0F);
        }
    }
}

void GreerLightspeed::reset() noexcept {
    lowpass_state_.fill(0.0F);
    current_controls_[0U] = target_controls_[0U];
    current_controls_[1U] = target_controls_[1U];
    current_controls_[2U] = target_controls_[2U];
    current_controls_[3U] = target_controls_[3U];
}

GreerLightspeedParameters GreerLightspeed::sanitize(
    GreerLightspeedParameters parameters) noexcept {
    const auto bounded = [](float value, float fallback, float minimum,
                            float maximum) noexcept {
        if (!std::isfinite(value)) value = fallback;
        return std::clamp(value, minimum, maximum);
    };
    const auto& descriptors = kGreerLightspeedParameterDescriptors;
    parameters.drive = bounded(parameters.drive,
                               descriptors[0U].default_value,
                               descriptors[0U].minimum,
                               descriptors[0U].maximum);
    parameters.freq = bounded(parameters.freq,
                              descriptors[1U].default_value,
                              descriptors[1U].minimum,
                              descriptors[1U].maximum);
    parameters.loudness_db = bounded(parameters.loudness_db,
                                     descriptors[2U].default_value,
                                     descriptors[2U].minimum,
                                     descriptors[2U].maximum);
    parameters.smoothing_ms = bounded(parameters.smoothing_ms,
                                      descriptors[3U].default_value,
                                      descriptors[3U].minimum,
                                      descriptors[3U].maximum);
    return parameters;
}

void GreerLightspeed::update_targets() noexcept {
    target_controls_[0U] = 1.0F + 11.0F * parameters_.drive;
    target_controls_[1U] = std::pow(
        10.0F, ((parameters_.freq - 0.5F) * 12.0F) / 20.0F);
    target_controls_[2U] = std::pow(
        10.0F, parameters_.loudness_db / 20.0F);
    target_controls_[3U] = 1.0F - std::exp(
        -2.0F * kPi * 1000.0F / sample_rate_);
    const float milliseconds = parameters_.smoothing_ms;
    const double samples = static_cast<double>(sample_rate_) *
                           static_cast<double>(milliseconds) / 1000.0;
    smoothing_alpha_ = samples <= 0.0
                           ? 1.0F
                           : static_cast<float>(1.0 - std::exp(-1.0 / samples));
}

} // namespace tabletfx
